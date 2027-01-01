"""Layer: studies
WP: WP2, WP6, WP7
Claims: C2
Status: partial
Requirements: SCI-01

What the peak errors our own simulated sounder makes would leave of a skywave path's error.

``topside_bottomside_link`` updated the reference ionosphere with a peak whose foF2 and hmF2 errors were fixed steps.  Here the error
of each update is a *pair* (foF2, hmF2) taken from the pinned trade-space runs (``wp7_p3_sweep_defaults2``: one scene of a 10 m antenna
at 500 km or 700 km, the tracker defaults of the M4 freeze): the estimated peak of the scene against its truth, so the correlation
between the two errors (strongly negative) and the heavy tails are kept.  The truths, the references and the oracle are those of the
pinned ``topside_bottomside_link`` run; only the updates are new.  A scene with no peak estimate leaves the reference unchanged.

The foF2 error of a pair is ``sqrt(1 + nmf2_error_fractional) - 1``, hmF2 is the run's ``hmf2_error_m``.  Every result is labelled
simulated: the sounder errors are those of the simulated instrument on IRI scenes, not of ISIS data.

``--set topside_bottomside_link_sim.generate=true`` makes the IRI profiles with MATLAB and PHaRLAP (about 2 minutes); the scoring is about
as long again.  Outputs: ``sim_rows.csv``, ``sim_pairs.csv`` (the pairs drawn), ``topside_bottomside_link_sim.json``, ``summary.md``.
"""

from __future__ import annotations

import csv
import json
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from typing import Any

import numpy as np

from tss.studies import StudyResult, register_study
from tss.studies.topside_bottomside_link import (
    METRICS,
    read_mat,
    read_rows,
    run_matlab,
    score_task,
    stat_block,
    write_rows,
)

DEFAULTS: dict[str, Any] = {
    "pin": "data/reference/topside_bottomside_link",
    "errors": "data/reference/wp7_p3_sweep_defaults2/trade_space_runs.csv",
    "configs": ["500:10", "700:10"],
    "orbits": ["o1_min", "o1_max", "o2_min", "o2_max"],
    "sigma_gates_km": [20.0, 40.0], "n_pairs": 3, "seed": 20261231, "workers": 6, "generate": False, "bridge_dir": None, "ranges_km": [1000.0, 2000.0, 3000.0],
}


def error_pool(path: Path, alt_km: int, antenna_m: int, orbits: list[str]) -> dict[str, Any]:
    """The in-band scenes of one configuration: weights, and for the delivered ones (dfof2 per cent, dhmf2 km)."""
    want = {f"wp7_a1_{alt_km}km_{antenna_m}m_{o}" for o in orbits}
    w, dl, df, dh, sg = [], [], [], [], []
    with open(path, newline="", encoding="utf-8") as fh:
        for r in csv.DictReader(fh):
            if r["configuration"] not in want:
                continue
            try:
                if float(r["scene_band"]) < 1.0:
                    continue
                weight = float(r["scene_weight"])
            except ValueError:
                continue
            ok = r["peak_estimate_delivered"] == "True"
            try:
                e_n, e_h = float(r["nmf2_error_fractional"]), float(r["hmf2_error_m"]) / 1000.0
                sig = float(r["hmf2_sigma_m"]) / 1000.0
            except ValueError:
                ok = False
                e_n = e_h = sig = float("nan")
            ok = ok and np.isfinite(e_n) and np.isfinite(e_h) and e_n > -1.0
            w.append(weight)
            dl.append(ok)
            df.append(100.0 * (float(np.sqrt(1.0 + e_n)) - 1.0) if ok else float("nan"))
            dh.append(e_h if ok else float("nan"))
            sg.append(sig if ok else float("nan"))
    w_arr = np.array(w)
    return {"weight": w_arr / w_arr.sum(), "delivered": np.array(dl), "dfof2_pct": np.array(df), "dhmf2_km": np.array(dh), "sigma_km": np.array(sg), "n_scenes": len(w)}


def run(out_dir: Path, *, config: dict[str, Any], manifest: Any) -> StudyResult:
    from tss.config import repo_root

    opts = {**DEFAULTS, **dict(config.get("topside_bottomside_link_sim", {}) or {})}
    for k in ("configs", "orbits", "ranges_km", "sigma_gates_km"):
        if not isinstance(opts[k], list):
            opts[k] = [opts[k]]
    manifest.seeds["draws"] = int(opts["seed"])
    root = repo_root()
    out_dir.mkdir(parents=True, exist_ok=True)
    pin = root / opts["pin"]
    bridge = Path(opts["bridge_dir"] or root / "data" / "bridge")
    py, mt = bridge / "python", bridge / "matlab"
    py.mkdir(parents=True, exist_ok=True)
    mt.mkdir(parents=True, exist_ok=True)
    generate = str(opts["generate"]).lower() in ("1", "true", "yes")
    t0 = time.time()
    ranges = [float(x) for x in opts["ranges_km"]]

    truths = read_rows(pin / "link_truths.csv")
    tid = {int(t["truth_id"]) for t in truths}
    cases = np.loadtxt(pin / "link_cases.csv", delimiter=",", skiprows=1)
    header = (pin / "link_cases.csv").read_text(encoding="utf-8").splitlines()[0]
    by_id = {int(r[0]): r for r in cases}
    rng = np.random.default_rng(int(opts["seed"]))
    pools = {}
    for c in opts["configs"]:
        alt, ant = (int(x) for x in str(c).split(":"))
        pools[c] = error_pool(root / opts["errors"], alt, ant, opts["orbits"])

    rows_b: list[np.ndarray] = [by_id[i] for i in sorted(tid)]
    meta: dict[int, dict[str, Any]] = {}
    nid = 10_000_000
    for i in sorted(tid):
        t = by_id[i]
        for c, pool in pools.items():
            for k in range(int(opts["n_pairs"])):
                j = int(rng.choice(pool["weight"].size, p=pool["weight"]))
                nid += 1
                if pool["delivered"][j]:
                    row = t.copy()
                    row[0] = nid
                    fo_t, hm_t = float(t[9]), float(t[10])
                    row[9] = float(np.clip(fo_t * (1.0 + pool["dfof2_pct"][j] / 100.0), 1.0, 30.0))
                    row[10] = float(np.clip(hm_t + pool["dhmf2_km"][j], 150.0, 700.0))
                    row[11:] = np.nan
                    row[13:16] = (0, 0, 0)
                    rows_b.append(row)
                meta[nid] = {"truth_id": i, "config": c, "pair": k, "delivered": bool(pool["delivered"][j]),
                             "dfof2_pct": float(pool["dfof2_pct"][j]), "dhmf2_km": float(pool["dhmf2_km"][j]), "sigma_km": float(pool["sigma_km"][j])}
    tag = f"tbl_sim_{int(opts['seed'])}_{len(tid)}_{int(opts['n_pairs'])}"
    cases_b = py / f"{tag}_cases.csv"
    np.savetxt(cases_b, np.array(rows_b, dtype=float), delimiter=",", header=header, comments="", fmt="%.10g")
    mat_b = mt / f"{tag}_cases.mat"
    run_matlab(cases_b, mat_b, generate=generate, root=root)
    prof = read_mat(mat_b)
    if np.any(prof["extra"][:, 5] == 1):
        raise RuntimeError(f"{int((prof['extra'][:, 5] == 1).sum())} case profiles failed in IRI")
    ne_of = {int(i): prof["ne"][k] for k, i in enumerate(prof["id"])}
    alt = prof["alt"]
    t_gen = time.time() - t0

    by_truth: dict[int, list[int]] = {}
    for i, m in meta.items():
        if m["delivered"]:
            by_truth.setdefault(m["truth_id"], []).append(i)
    tasks = []
    for t_id, ups in by_truth.items():
        models = [(f"u{u}", ne_of[u]) for u in ups]
        tasks.append(({"truth_id": t_id}, alt, ne_of[t_id], models, ranges, 0.85))
    with ProcessPoolExecutor(max_workers=max(1, int(opts["workers"]))) as ex:
        scored = [r for part in ex.map(score_task, tasks, chunksize=4) for r in part]
    t_total = time.time() - t0

    # references, the oracle and the fixed-step updates come from the pin, for the same truths
    pin_rows = read_rows(pin / "link_rows.csv")
    keep = {"reference", "upd_f0_h0", "upd_f3_h15", "upd_f10_h15", "upd_f10_h40"}
    base_rows = [r for r in pin_rows if r["scenario"] in keep and int(r["truth_id"]) in tid]
    ref_by = {(int(r["truth_id"]), r["range_km"]): r for r in base_rows if r["scenario"] == "reference"}
    got = {(int(r["scenario"][1:]), r["range_km"]): r for r in scored}
    gates = [None, *[float(g) for g in opts["sigma_gates_km"]]]
    derived = []
    for u, m in meta.items():
        for d in ranges:
            ref = ref_by.get((m["truth_id"], d))
            if ref is None:
                continue
            for g in gates:
                name = f"sim_{m['config']}" + ("" if g is None else f"_sig{g:g}")
                use = m["delivered"] and (g is None or m["sigma_km"] <= g) and (u, d) in got
                derived.append({**(got[(u, d)] if use else ref), "scenario": name})
    scored = derived
    rows = [{k: r[k] for k in ("truth_id", "scenario", "range_km", *METRICS, "miss_el", "miss_delay", "miss_plan")}
            for r in [*base_rows, *scored]]
    p_rows = out_dir / "sim_rows.csv"
    write_rows(p_rows, rows, list(rows[0]))
    p_pairs = out_dir / "sim_pairs.csv"
    pr = [{"pair_id": i, **m} for i, m in meta.items()]
    write_rows(p_pairs, pr, list(pr[0]))

    summ = summarise(rows, pr, pools, ranges)
    p_json = out_dir / "topside_bottomside_link_sim.json"
    p_json.write_text(json.dumps({"options": {k: opts[k] for k in opts if k != "bridge_dir"}, "summary": summ,
                                  "timing_s": {"profiles": t_gen, "total": t_total}}, indent=2, default=str), encoding="utf-8")
    return StudyResult(outputs=[p_rows, p_pairs, p_json], summary=_text(summ, opts),
                       metrics={"n_truths": len(tid), "n_pairs": len(pr)})


def summarise(rows: list[dict[str, Any]], pairs: list[dict[str, Any]], pools: dict[str, Any], ranges: list[float]) -> dict[str, Any]:
    lab = np.array([r["scenario"] for r in rows])
    rg = np.array([r["range_km"] for r in rows], dtype=float)
    col = {k: np.array([r[k] for r in rows], dtype=float) for k in (*METRICS, "miss_el", "miss_delay", "miss_plan")}
    by: dict[str, Any] = {}
    for s in sorted(set(lab)):
        for d in ranges:
            m = (lab == s) & (rg == d)
            by.setdefault(s, {})[f"{d:g}"] = {k: stat_block(col[k][m]) for k in METRICS} | {
                "miss_el": float(np.nanmean(col["miss_el"][m])) if m.any() else float("nan"),
                "miss_delay": float(np.nanmean(col["miss_delay"][m])) if m.any() else float("nan"),
                "miss_plan": float(np.nanmean(col["miss_plan"][m])) if m.any() else float("nan"), "n": int(m.sum())}
    tid_a = np.array([r["truth_id"] for r in rows], dtype=float)
    better: dict[str, Any] = {}
    refmap = {(tid_a[i], rg[i]): i for i in range(len(rows)) if lab[i] == "reference"}
    for s in by:
        if s == "reference":
            continue
        for d in ranges:
            out = {}
            for k in ("muf_pct", "reg_el_km", "skip_km"):
                idx = [i for i in range(len(rows)) if lab[i] == s and rg[i] == d and np.isfinite(col[k][i]) and (tid_a[i], d) in refmap]
                ref_i = [refmap[(tid_a[i], d)] for i in idx]
                a, b = np.abs(col[k][idx]), np.abs(col[k][ref_i])
                ok = np.isfinite(b)
                out[k] = {"better": float(np.mean(a[ok] < b[ok] - 1e-9)), "worse": float(np.mean(a[ok] > b[ok] + 1e-9))}
            better.setdefault(s, {})[f"{d:g}"] = out
    share: dict[str, Any] = {}
    for s in by:
        if s == "reference":
            continue
        for d in ranges:
            for k in METRICS:
                a = by["reference"][f"{d:g}"][k]["rms"]
                b = by[s][f"{d:g}"][k]["rms"]
                share.setdefault(s, {}).setdefault(f"{d:g}", {})[k] = float(1.0 - (b / a) ** 2) if a > 0 else float("nan")
    errs: dict[str, Any] = {}
    for c, p in pools.items():
        d = p["delivered"]
        f, h = p["dfof2_pct"][d], p["dhmf2_km"][d]
        w = p["weight"][d] / p["weight"][d].sum()
        errs[c] = {"n_scenes": int(p["n_scenes"]), "delivered_share": float(p["weight"][d].sum()),
                   "dfof2_pct_rms": float(np.sqrt(np.sum(w * f**2))), "dhmf2_km_rms": float(np.sqrt(np.sum(w * h**2))),
                   "dfof2_pct_median_abs": float(np.median(np.abs(f))), "dhmf2_km_median_abs": float(np.median(np.abs(h))),
                   "pearson": float(np.corrcoef(f, h)[0, 1])}
        sig = p["sigma_km"][d]
        for g in (20.0, 40.0):
            sel = sig <= g
            ww = p["weight"][d][sel]
            errs[c][f"sigma_le_{g:g}"] = {"scene_share": float(ww.sum()), "dfof2_pct_rms": float(np.sqrt(np.sum(ww * f[sel] ** 2) / ww.sum())),
                                          "dhmf2_km_rms": float(np.sqrt(np.sum(ww * h[sel] ** 2) / ww.sum()))}
    n_truth = len({r["truth_id"] for r in rows})
    return {"by_scenario": by, "removed_share_of_variance": share, "pair_errors": errs, "better_than_reference": better, "n_truths": n_truth}


def _text(s: dict[str, Any], opts: dict[str, Any]) -> str:
    out = ["# topside_bottomside_link_sim", "",
           "Skywave error left after updating the reference with the peak errors of the simulated sounder (10 m antenna).  Simulated, not ISIS data.", ""]
    out.append("Peak errors of the simulated sounder (pinned trade-space scenes, in-band):")
    for c, e in s["pair_errors"].items():
        out.append(f"* {c.split(':')[0]} km, {c.split(':')[1]} m: peak delivered {100 * e['delivered_share']:.0f} % of scenes; foF2 rms {e['dfof2_pct_rms']:.1f} % "
                   f"(median abs {e['dfof2_pct_median_abs']:.1f} %), hmF2 rms {e['dhmf2_km_rms']:.1f} km (median abs {e['dhmf2_km_median_abs']:.1f} km), "
                   f"correlation {e['pearson']:.2f}")
    for c, e in s["pair_errors"].items():
        for g in ("20", "40"):
            q = e.get(f"sigma_le_{g}")
            if q:
                out.append(f"* {c.split(':')[0]} km, reported hmF2 sigma at most {g} km: {100 * q['scene_share']:.0f} % of scenes; foF2 rms {q['dfof2_pct_rms']:.1f} %, hmF2 rms {q['dhmf2_km_rms']:.1f} km")
    out.append("")
    for d in sorted(next(iter(s["by_scenario"].values()))):
        out += [f"RMS error at {d} km:", "", "| scenario | MUF % | skip km | registration (elevation) km | registration (delay) km | pointing km |", "|---|---|---|---|---|---|"]
        for name, v in s["by_scenario"].items():
            q = v[d]
            out.append(f"| {name} | {q['muf_pct']['rms']:.1f} | {q['skip_km']['rms']:.0f} | {q['reg_el_km']['rms']:.0f} | {q['reg_delay_km']['rms']:.0f} | {q['plan_km']['rms']:.0f} |")
        out.append("")
    out.append("Share of truths where the update's MUF error is smaller / larger than the reference's (2000 km):")
    for name, v in s["better_than_reference"].items():
        q = v.get("2000")
        if q and name.startswith("sim_"):
            out.append(f"* {name}: MUF better {100 * q['muf_pct']['better']:.0f} %, worse {100 * q['muf_pct']['worse']:.0f} %; registration better {100 * q['reg_el_km']['better']:.0f} %, worse {100 * q['reg_el_km']['worse']:.0f} %")
    out.append("")
    out.append("Share of the reference's squared error removed (negative: worse than leaving the model alone):")
    for name, v in s["removed_share_of_variance"].items():
        for d, q in v.items():
            out.append(f"* {name}, {d} km: MUF {100 * q['muf_pct']:.0f} %, skip {100 * q['skip_km']:.0f} %, registration {100 * q['reg_el_km']:.0f} %, pointing {100 * q['plan_km']:.0f} %")
    return "\n".join(out)


register_study(
    "topside_bottomside_link_sim",
    description="Skywave error left after an F2-peak update with the peak errors of the simulated sounder (paired foF2 and hmF2, 10 m antenna, 500 and 700 km)",
    work_packages=["WP2", "WP6", "WP7"],
    claims=["C2"],
    status="partial",
    requirements=["SCI-01"],
)(run)
