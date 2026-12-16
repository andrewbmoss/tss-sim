"""Score the tracker's two rise-limit switches: off, each alone and both, on the M2 samples.

Layer: scripts
WP: WP5, WP6
Claims: C2, C3
Status: exploratory, not for citing
Requirements: SCI-05, SCI-07

The samples are the 30 Chapman runs of ``wp6_default_m2_chapman_on`` and ``_off``, 200 of the ISIS-1 records of
``wp6_default_m2_isis1`` (clutter on, drawn with seed 1) and the mid-latitude night passes of ``wp5_route_two`` at
which P6a found the fault.  Every run is repeated under each setting, so the comparison is paired.  The pinned
folders are read and not written.  About 35 min on 18 workers::

    python scripts/score_rise_limit.py results/rise_score
"""

import collections
import copy
import csv
import json
import sys
import time
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path

import numpy as np

REPO = Path(__file__).resolve().parents[1].as_posix()
SKIP = {"run_s", "wall_s", "_result", "timing", "elapsed_s"}


# The tracker of before the freeze of 15 December 2026, with 0.45, which was then the default of up_frac_relaxed.
_WAS = {"preset": "pre_freeze"}
SETTINGS = {"off": _WAS, "relaxed": {**_WAS, "rise_relaxed": True, "up_frac_relaxed": 0.45},
            "per_gap": {**_WAS, "rise_per_gap": True},
            "both": {**_WAS, "rise_relaxed": True, "up_frac_relaxed": 0.45, "rise_per_gap": True}}


def _with(cfg, tracker):
    if tracker:
        l3 = cfg["tiers"]["l3"]
        cfg["tiers"]["l3"] = {"name": l3 if isinstance(l3, str) else l3["name"], "tracker": dict(tracker)}
    return cfg


def _config(folder, tracker):
    return _with(copy.deepcopy(json.load(open(f"{REPO}/data/reference/{folder}/manifest.json"))["config"]), tracker)


def _diff(a, b):
    keys = []
    for k in a:
        if k in SKIP or k.startswith("t_"):
            continue
        x, y = a[k], b.get(k)
        if isinstance(x, float) and isinstance(y, float):
            if not (np.isnan(x) and np.isnan(y)) and not np.isclose(x, y, rtol=1e-6, atol=1e-9):
                keys.append(k)
        elif x != y:
            keys.append(k)
    return keys


def _capture():
    from tss.l3_signal.ionogram import BaselineSignalProcessing as B

    store = []
    if not getattr(B, "_probe", False):
        orig = B.form_ionogram

        def wrapped(self, signal, platform=None, *a, **k):
            out = orig(self, signal, platform, *a, **k)
            B._store.append(np.array(out.virtual_range_m, dtype=float))
            return out

        B.form_ionogram, B._probe, B._store = wrapped, True, store
    B._store.clear()
    return B._store


def _moved(a, b):
    n = a.shape[0]
    a, b = a.reshape(n, -1), b.reshape(n, -1)
    fa, fb = np.isfinite(a), np.isfinite(b)
    d = np.where(fa & fb, np.abs(a - b), 0.0)
    rows = np.any((fa != fb) | (d > 2.0e3), axis=1)
    return int(rows.sum()), float(d.max() / 1e3)


def _pack(job, out):
    base_row, base_v = out["off"]
    res = {"job": job, "rows": {}, "moved": {}, "keys": {}}
    for name, (row, v) in out.items():
        res["rows"][name] = {k: x for k, x in row.items() if isinstance(x, (int, float, str)) and k != "run_s"}
        res["moved"][name] = _moved(base_v, v)
        res["keys"][name] = _diff(base_row, row)
    return res


def chapman(job):
    profile, seed, clutter = job
    from tss.pipeline import build_tiers
    from tss.studies import wp4_campaign as w

    out = {}
    for name, tracker in SETTINGS.items():
        cfg = _config(f"wp6_default_m2_chapman_{clutter}", tracker)
        shared = build_tiers({k: v for k, v in cfg["tiers"].items() if k not in ("l0", "l2")})
        store = _capture()
        row = w.run_one(profile, seed, config=cfg, configuration="leo_500km_single",
                        clutter=w._clutter_for(cfg, clutter), shared=shared)
        out[name] = (row, store[-1])
    return _pack(list(job), out)


STATES = {}


def isis_init():
    from tss.studies import isis1_retrieval as s

    for name, tracker in SETTINGS.items():
        cfg = _config("wp6_default_m2_isis1", tracker)
        cfg.setdefault("isis1_retrieval", {}).pop("checkpoint", None)
        s._STATE.clear()
        s._init(cfg, [4, 5, 6, 7, 8, 9], None)
        STATES[name] = dict(s._STATE)


def isis(index):
    from tss.studies import isis1_retrieval as s

    out = {}
    for name, state in STATES.items():
        s._STATE.clear()
        s._STATE.update(state)
        store = _capture()
        row = s.run_record(index, "on")
        out[name] = (row, store[-1] if store else np.zeros((1, 1)))
    return _pack(index, out)


def p6a(job):
    """The sounding P6a found, at 2.625 MHz: its range, with noise (30 seeds) or without (seed 0)."""
    (profile, seed, key), noise = job
    from tss.studies import wp5_route_two as r2

    out = {}
    for name, tracker in SETTINGS.items():
        cfg = _config("wp5_route_two", tracker)
        opts = {**r2.DEFAULTS, **dict(cfg.get("wp5_route_two", {}) or {})}
        rec = r2.run_pass((profile, seed, tuple(key)), cfg, opts, noise=noise)
        f, r = np.asarray(rec["freq_hz"]), np.asarray(rec["range_m"])
        i = int(np.argmin(np.abs(f - 2.625e6))) if f.size else -1
        out[name] = {"f_mhz": float(f[i] / 1e6) if i >= 0 else None, "range_km": float(r[i] / 1e3) if i >= 0 else None,
                     "error": rec["error"]}
    return {"job": [profile, seed, list(key), noise], "out": out}


NAMES = tuple(SETTINGS)


def _same(x, y):
    return (x != x and y != y) or abs(x - y) <= max(5.0e-7, 1.0e-5 * abs(y))


def _column(rows, name, key):
    return np.array([r["rows"][name].get(key, np.nan) for r in rows], float)


def _fewer_more(x, y):
    """How many runs have ``x`` below ``y``, and above it."""
    m = np.isfinite(x) & np.isfinite(y)
    m &= ~np.isclose(x, y, rtol=1.0e-6, atol=1.0e-9)
    return int((x[m] < y[m]).sum()), int((x[m] > y[m]).sum())


def report(out):
    """Print the pinned check and the tables of a finished run."""
    ch, ic, pa = ([json.loads(line) for line in open(out / f"{n}.jsonl")] for n in ("chapman", "isis", "p6a"))
    sets = (("Chapman, clutter on", [r for r in ch if r["job"][2] == "on"],
             "wp6_default_m2_chapman_on/wp4_campaign_runs.csv"),
            ("Chapman, clutter off", [r for r in ch if r["job"][2] == "off"],
             "wp6_default_m2_chapman_off/wp4_campaign_runs.csv"),
            ("ISIS-1, clutter on", ic, "wp6_default_m2_isis1/isis1_retrieval_records.csv"))
    for label, rows, ref in sets:
        with open(f"{REPO}/data/reference/{ref}") as fh:
            pinned = {(r["profile"], int(r["seed"])) if "profile" in r else (int(r["index"]), r["clutter"]): r
                      for r in csv.DictReader(fh)}
        n = bad = 0
        for r in rows:
            job = r["job"]
            b = pinned[(job[0], int(job[1])) if isinstance(job, list) else (int(job), "on")]
            for k, x in r["rows"]["off"].items():
                if k in b and isinstance(x, float):
                    n += 1
                    bad += not _same(x, float(b[k]) if b[k] != "" else float("nan"))
        print(f"pinned, {label}: {len(rows)} runs, {n} values compared with both switches off, {bad} differ")
    for label, rows, _ in sets:
        print(f"\n== {label} ({len(rows)} runs); worse and better are against both off")
        for name in NAMES:
            traces = sum(r["moved"][name][0] > 0 for r in rows)
            s5, s7 = _column(rows, name, "sci05"), _column(rows, name, "sci07_m")
            b5, w5 = _fewer_more(s5, _column(rows, "off", "sci05"))
            b7, w7 = _fewer_more(s7, _column(rows, "off", "sci07_m"))
            d = (_column(rows, name, "coverage_gap_m") - _column(rows, "off", "coverage_gap_m")) / 1.0e3
            d = d[np.isfinite(d)]
            lost, gained = d[d > 0.001], -d[d < -0.001]
            print(f"{name:8s} traces {traces:3d} | SCI-05 median {np.nanmedian(s5):.5f}, better {b5}, worse {w5} "
                  f"| SCI-07 median {np.nanmedian(s7):.0f} m, better {b7}, worse {w7} "
                  f"| coverage lost {lost.sum():.1f} km in {lost.size} runs, gained {gained.sum():.1f} km in "
                  f"{gained.size}")
            change = s5 - _column(rows, "off", "sci05")
            change = change[np.isfinite(change) & (np.abs(change) > 1.0e-7)]
            if change.size:
                rng = np.random.default_rng(0)
                boot = [np.median(rng.choice(change, change.size)) for _ in range(4000)]
                print(f"           paired on {change.size} changed: median d(SCI-05) {np.median(change):+.5f} "
                      f"[{np.percentile(boot, 2.5):+.5f}, {np.percentile(boot, 97.5):+.5f}], mean {change.mean():+.5f}, "
                      f"worst {change.max():+.3f}, best {change.min():+.3f}")
            if label.startswith("ISIS"):
                for k in ("sci05_verdict", "sci07_verdict"):
                    moves = collections.Counter((r["rows"]["off"].get(k), r["rows"][name].get(k)) for r in rows
                                                if r["rows"]["off"].get(k) != r["rows"][name].get(k))
                    if moves:
                        print("          ", k, dict(moves))
    print("\n== P6a sounding: mid-latitude night, 2.625 MHz")
    free = {(str(r["job"][2]), n): r["out"][n]["range_km"] for r in pa if not r["job"][3] for n in NAMES}
    for key in sorted({str(r["job"][2]) for r in pa}):
        rows = [r for r in pa if r["job"][3] and str(r["job"][2]) == key]
        print(key)
        for name in NAMES:
            x = np.array([r["out"][name]["range_km"] for r in rows], float)
            short = int(((free[(key, "off")] - x) > 10.0).sum())
            print(f"   {name:8s} {short} of {len(rows)} seeds more than 10 km short of the noise-free reading")


def main():
    from tss.studies import isis1_retrieval as s
    from tss.studies import wp4_campaign as w
    from tss.studies import wp5_route_two as r2

    out = Path(sys.argv[1])
    out.mkdir(exist_ok=True)
    seeds = [int(x) for x in w.DEFAULT_SEEDS]
    jobs = [(p, sd, c) for c in ("on", "off") for p in w.PROFILES for sd in seeds]
    n = len(s.select_records([4, 5, 6, 7, 8, 9], None))
    pick = sorted(int(i) for i in np.random.default_rng(1).choice(n, 200, replace=False))
    cfg = _config("wp5_route_two", {})
    opts = {**r2.DEFAULTS, **dict(cfg.get("wp5_route_two", {}) or {})}
    keys = r2.pass_jobs([c for c in r2.cases() if c["name"] == "shift"], opts["dts_s"])
    print("route two keys", keys, "seeds", len(opts["seeds"]), flush=True)
    keys = [k for k in keys if k[0] == "p1" or float(k[2]) in (120.0, 264.0)]
    night = [(("mid_night_min", int(sd), k), True) for sd in opts["seeds"] for k in keys]
    night += [(("mid_night_min", 0, k), False) for k in keys]
    for name, fn, todo, init in (("chapman", chapman, jobs, None), ("p6a", p6a, night, None),
                                 ("isis", isis, pick, isis_init)):
        t0 = time.time()
        with ProcessPoolExecutor(18, initializer=init) as ex, open(out / f"{name}.jsonl", "w") as fh:
            for i, fut in enumerate(as_completed([ex.submit(fn, j) for j in todo]), 1):
                fh.write(json.dumps(fut.result(), default=str) + "\n")
                fh.flush()
                if i % 50 == 0:
                    print(name, i, "/", len(todo), flush=True)
        print(name, "done", len(todo), f"{(time.time() - t0) / 60:.1f} min", flush=True)
    report(out)


if __name__ == "__main__":
    main()
