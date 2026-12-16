"""Fit the second trace reading of the depletion screen (``config/depletion/reader.json``).

WHAT IS FITTED, AND ON WHAT
---------------------------
The chain's own synthetic cases of seeds 103 and 104 (``wp6_depletion.draw_cases``, 15 of each profile, depleted and
level).  Neither is a development seed (101, 102) or a test seed.

1. The network of :mod:`tss.l3_signal.second_reading`: per sounding, which candidate is the O echo, or none.  The
   truth's O virtual range says which.
2. The path's settings and the signature thresholds, **cross-fitted**: a network trained on one seed reads the other,
   and the settings are chosen on those readings, the most crossings detected with false alarms at most ``FA_CAP``.
3. The installed network is then trained on both seeds.
4. The flat-stretch threshold alone is then set on the development seeds.  Without ``--tune-dev`` it is the value set
   for the reader of 12 December 2026 (``DEV_SLOPE_M_PER_HZ``).  With it, the development cases are run and the value
   is taken from ``DEV_SLOPE_GRID`` by :func:`choose_slope`.

Run from the repository root: ``python scripts/fit_depletion_reader.py --out config/depletion/reader.json``
(about 15 min on 16 workers).  ``--cache`` keeps the collected features between runs.  ``--simulator rebaseline``
makes the cases with that simulator preset; without it they are made with the configuration's defaults.

For the frozen tracker: ``python scripts/fit_depletion_reader.py --out config/depletion/reader.json --simulator
rebaseline --tune-dev``.
"""

from __future__ import annotations

import argparse
import itertools
import json
import os
import pickle
import time
import warnings
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

SEEDS = (103, 104)
PER_PROFILE = 15
HIDDEN, L2, EPOCHS, BATCH = 12, 1.0e-3, 40, 128
MATCH_M = 6.0e3
FA_CAP = 0.04
DEV_SLOPE_M_PER_HZ = 0.025
"""The flat-stretch threshold installed, set afterwards on the development seeds (101, 102).

The cross-fit picks 0.020.  On the development seeds 0.020 to 0.030 give the same false alarms and detection rises with
the threshold; 0.025 is the middle of that stretch."""
DEV_SEEDS = (101, 102)
DEV_SLOPE_GRID = (0.010, 0.015, 0.020, 0.025, 0.030, 0.035, 0.040)
PATH_GRID = {"lam": (0.0, 0.5, 1.0), "scale_m": (4.0e4,), "cap": (3.0,), "none_cost": (0.0, 1.0, 2.0), "down": (1.0,)}
SIGNATURE_GRID = {"late_hz": (3.5e5, 5.0e5), "slope_m_per_hz": (0.0, 0.005, 0.010, 0.020), "window": (3, 4, 5)}


def collect(case: dict) -> dict:
    """One case: the candidates, their features and which of them is the true O echo."""
    for name in ("OMP_NUM_THREADS", "MKL_NUM_THREADS", "OPENBLAS_NUM_THREADS"):
        os.environ.setdefault(name, "1")
    warnings.filterwarnings("ignore", category=RuntimeWarning)
    from tss.config import apply_simulator_preset, load_yaml, resolve_path
    from tss.l3_signal import second_reading as s
    from tss.studies import wp6_depletion as study

    config = load_yaml(resolve_path("default"))
    if case.get("simulator"):
        config = apply_simulator_preset(config, case["simulator"])
    got = study.run_case(case, config)
    ionogram, profile, echoes = got["ionogram"], got["profile_l4"], got["echoes_truth"]
    f0 = (profile.flags or {}).get("start_plasma_hz")
    inp = s.tracker_inputs(got["l3"], got["signal"], got["platform"], ionogram, f0)
    columns = inp.pop("columns")
    freq = inp["freq_hz"]
    ef = np.asarray(echoes.freq_hz, dtype=float)
    mode = np.asarray(echoes.mode).astype(str)
    er = 299_792_458.0 * np.asarray(echoes.group_delay_s, dtype=float) / 2.0
    cols = {}
    for i in s.sounding_span(freq, inp["o_range_m"], f0):
        cands = s.column_candidates(*columns[i])
        if not cands:
            continue
        ranges = np.array([c.centroid_m for c in cands])
        true = er[(np.abs(ef - freq[i]) < 2.0e3) & (mode == "O")]
        label = len(cands)                                              # "none"
        if true.size:
            miss = np.abs(ranges - true.min())
            if miss.min() < MATCH_M:
                label = int(miss.argmin())
        cols[i] = (s.column_features(i, cands, f0_hz=float(f0), **inp), ranges, label)
    return {"seed": case["seed"], "depleted": case["depleted"], "crossing": got["crossing"], "profile": case["profile"],
            "freq_hz": freq, "f0_hz": f0, "cols": cols}


def train(rows: list, rng_seed: int = 0) -> dict:
    """The network on these rows: softmax over a sounding's candidates and "none", Adam on the cross entropy."""
    columns = [c for r in rows for c in r["cols"].values()]
    n, d = max(len(c[0]) for c in columns), columns[0][0].shape[1]
    x = np.zeros((len(columns), n, d))
    mask = np.zeros((len(columns), n), dtype=bool)
    for k, (features, _, _) in enumerate(columns):
        x[k, : len(features)] = features
        mask[k, : len(features)] = True
    target = np.array([n if label == len(features) else label for features, _, label in columns])
    mu, sd = x[mask].mean(0), x[mask].std(0) + 1.0e-6
    x = np.where(mask[..., None], (x - mu) / sd, 0.0)

    rng = np.random.default_rng(rng_seed)
    p = [rng.standard_normal((d, HIDDEN)) / np.sqrt(d), np.zeros(HIDDEN), rng.standard_normal(HIDDEN) / np.sqrt(HIDDEN),
         np.zeros(1)]
    m, v, t = [np.zeros_like(q) for q in p], [np.zeros_like(q) for q in p], 0
    for _ in range(EPOCHS):
        order = rng.permutation(len(columns))
        for start in range(0, len(columns), BATCH):
            b = order[start : start + BATCH]
            xb, mb = x[b], mask[b]
            h = np.tanh(xb @ p[0] + p[1])
            z = np.concatenate([np.where(mb, h @ p[2], -1.0e9), np.repeat(p[3][None, :], len(b), 0)], 1)
            z -= z.max(1, keepdims=True)
            prob = np.exp(z)
            prob /= prob.sum(1, keepdims=True)
            prob[np.arange(len(b)), target[b]] -= 1.0
            prob /= len(b)
            gz = prob[:, :-1] * mb
            gh = gz[..., None] * p[2] * (1.0 - h**2)
            grad = [np.einsum("bnd,bnh->dh", xb, gh) + L2 * p[0], gh.sum((0, 1)),
                    np.einsum("bnh,bn->h", h, gz) + L2 * p[2], np.array([prob[:, -1].sum()])]
            t += 1
            for k in range(4):
                m[k] = 0.9 * m[k] + 0.1 * grad[k]
                v[k] = 0.999 * v[k] + 0.001 * grad[k] ** 2
                p[k] = p[k] - 0.01 * (m[k] / (1 - 0.9**t)) / (np.sqrt(v[k] / (1 - 0.999**t)) + 1.0e-8)
    return {"mu": mu.tolist(), "sd": sd.tolist(), "w1": p[0].tolist(), "b1": p[1].tolist(), "w2": p[2].tolist(),
            "none": float(p[3][0])}


def readings(rows: list, model: dict, path: dict) -> list:
    from tss.l3_signal import second_reading as s

    out = []
    for r in rows:
        got = np.full(r["freq_hz"].shape, np.nan)
        used = list(r["cols"])
        ranges = [r["cols"][i][1] for i in used]
        scores = [s.network_scores(r["cols"][i][0], model) for i in used]
        for i, rg, j in zip(used, ranges, s.best_path(scores, ranges, **path) if used else [], strict=True):
            if j is not None:
                got[i] = rg[j]
        out.append(got)
    return out


def rates(rows: list, read: list, sig: dict) -> tuple[float, float]:
    """Detection over the crossings and false alarm over the level cases, of those with a reading."""
    from tss.l4_retrieval.depletion import trace_signatures

    hit: dict[bool, list] = {True: [], False: []}
    for r, got in zip(rows, read, strict=True):
        if not np.isfinite(got).any() or (r["depleted"] and not r["crossing"]):
            continue
        hit[r["depleted"]].append(trace_signatures(r["freq_hz"], got, f0_hz=r["f0_hz"], **sig)["detected"])
    return float(np.mean(hit[True])), float(np.mean(hit[False]))


def choose(tried: list) -> tuple:
    """Of ``(detection, false alarm, ...)`` rows: the most detection with false alarms at most ``FA_CAP``, then the fewest
    false alarms, then the first listed.  With no row inside the cap, the fewest false alarms."""
    inside = [t for t in tried if t[1] <= FA_CAP]
    if inside:
        return max(inside, key=lambda t: (t[0], -t[1]))
    return min(tried, key=lambda t: (t[1], -t[0]))


def choose_slope(rows: list, read: list, sig: dict) -> tuple[float, list]:
    """The flat-stretch threshold for these development cases, and what each value of the grid gave.

    The rule is :func:`choose` over ``DEV_SLOPE_GRID``, the smaller threshold first.
    """
    tried = [(*rates(rows, read, {**sig, "slope_m_per_hz": v}), v) for v in DEV_SLOPE_GRID]
    table = [{"slope_m_per_hz": v, "detection": det, "false_alarm": fa} for det, fa, v in tried]
    return choose(tried)[2], table


def collect_all(seeds: tuple, simulator: str | None, workers: int) -> list:
    from tss.studies import wp6_depletion as study

    cases = [{**c, "seed": seed, "simulator": simulator} for seed in seeds for dep in (True, False)
             for c in study.draw_cases(PER_PROFILE, seed=seed, depleted=dep)]
    with ProcessPoolExecutor(max_workers=workers) as ex:
        return list(ex.map(collect, cases))


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--cache", type=Path)
    ap.add_argument("--workers", type=int, default=max((os.cpu_count() or 2) - 2, 1))
    ap.add_argument("--simulator", choices=("legacy", "rebaseline"), help="simulator preset the cases are made with")
    ap.add_argument("--tune-dev", action="store_true", help="set the flat-stretch threshold on the development seeds")
    args = ap.parse_args()
    from tss.l3_signal import second_reading as s

    t0 = time.perf_counter()
    if args.cache and args.cache.exists():
        rows = pickle.loads(args.cache.read_bytes())
    else:
        rows = collect_all(SEEDS, args.simulator, args.workers)
        if args.cache:
            args.cache.write_bytes(pickle.dumps(rows))
    print(f"{len(rows)} cases collected, {(time.perf_counter() - t0) / 60:.1f} min")

    folds = [([r for r in rows if r["seed"] != held], [r for r in rows if r["seed"] == held]) for held in SEEDS]
    models = [(train(fit), judge) for fit, judge in folds]
    judged = [r for _, judge in models for r in judge]
    tried = []
    for values in itertools.product(*PATH_GRID.values()):
        path = dict(zip(PATH_GRID, values, strict=True))
        read = [got for model, judge in models for got in readings(judge, model, path)]
        for sv in itertools.product(*SIGNATURE_GRID.values()):
            sig = dict(zip(SIGNATURE_GRID, sv, strict=True))
            det, fa = rates(judged, read, sig)
            tried.append((det, fa, path, sig))
    det, fa, path, sig = choose(tried)
    print(f"cross-fitted: detection {det:.3f}, false alarm {fa:.3f}; path {path}; signatures {sig}")

    model = {"features": list(s.FEATURES), **train(rows), "path": path,
             "signatures": {**sig, "slope_m_per_hz": DEV_SLOPE_M_PER_HZ},
             "training": {"seeds": list(SEEDS), "per_profile": PER_PROFILE, "cases": len(rows),
                          "cross_fitted_signatures": sig, "cross_fitted_detection": det,
                          "cross_fitted_false_alarm": fa, "false_alarm_cap": FA_CAP}}
    if args.simulator:
        model["training"]["simulator"] = args.simulator
    if args.tune_dev:
        dev = collect_all(DEV_SEEDS, args.simulator, args.workers)
        slope, table = choose_slope(dev, readings(dev, model, path), sig)
        model["signatures"]["slope_m_per_hz"] = slope
        model["training"]["development"] = {"seeds": list(DEV_SEEDS), "cases": len(dev), "slopes": table}
        for row in table:
            print(f"development, slope {row['slope_m_per_hz']:.3f}: detection {row['detection']:.3f}, "
                  f"false alarm {row['false_alarm']:.3f}")
        print(f"flat-stretch threshold {slope:.3f}")

    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(model, indent=1) + "\n", encoding="utf-8")
    print(f"wrote {args.out}, {(time.perf_counter() - t0) / 60:.1f} min")


if __name__ == "__main__":
    main()
