"""Real traces for the peak retune (not used for choosing): each law with its own selected peak setting, and at the baseline.

    python scripts/lamina_law_peak_retune_real.py --topist-fresh <dir> --topist-isr <dir> --names <csv of the 28> --isr-rows <study 2 rows>

(1) The ISIS-2 fresh passes (``files_b``, the selectable ones): hmF2 of the chain against TOPIST's scaled hmF2.
(2) The 28 radar-coincident ionograms: hmF2 against the radar's peak height (study 2's nearest-in-time profile).
Both use ``wp6_scaled_f2`` 'as_scaled' (TOPIST's foF2 as the cusp prior), so NmF2 is pinned and not scored.  The paired
change is jackson (its selected setting) less default (its selected setting) in the absolute hmF2 error, median, with a
bootstrap interval over groups (2000 draws, seed 1): (year, day, station) for the fresh passes, the pass for the 28.
"""

from __future__ import annotations

import argparse
import csv
import json
import math
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from typing import Any

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
SELECTED = Path("results/peak_retune_selected.json")


def one(arg: tuple[str, str, str, dict[str, Any]]) -> dict[str, Any]:
    from lamina_law_isr_study import run_one

    path, law, tag, kw = arg
    try:
        r = run_one(Path(path), law, peak_kw=kw)
        return {"file": Path(path).name, "law": law, "tag": tag, "hm_km": r["hm"], "hm_topist_km": r["hm_topist"], "error": ""}
    except Exception as exc:  # noqa: BLE001
        return {"file": Path(path).name, "law": law, "tag": tag, "error": f"{type(exc).__name__}: {str(exc)[:100]}"}


def boot(d: list[float], g: list[str]) -> tuple[float, float, float, int]:
    v, gg = np.asarray(d, float), np.asarray(g)
    ok = np.isfinite(v)
    v, gg = v[ok], gg[ok]
    ids = np.unique(gg)
    parts = [v[gg == i] for i in ids]
    rng = np.random.default_rng(1)
    meds = np.array([np.median(np.concatenate([parts[j] for j in rng.integers(0, len(parts), len(parts))])) for _ in range(2000)])
    lo, hi = np.percentile(meds, [2.5, 97.5])
    return float(np.median(v)), float(lo), float(hi), len(ids)


def main(argv: list[str]) -> int:
    from tss.data import spdf_topist as tp
    from tss.studies.wp6_scaled_f2 import selectable

    ap = argparse.ArgumentParser()
    ap.add_argument("--topist-fresh", type=Path, required=True)
    ap.add_argument("--topist-isr", type=Path, required=True)
    ap.add_argument("--names", type=Path, required=True)
    ap.add_argument("--isr-rows", type=Path, required=True)
    ap.add_argument("--workers", type=int, default=6)
    a = ap.parse_args(argv)
    sel = json.loads(SELECTED.read_text(encoding="utf-8"))["selected"]
    settings = {"baseline": {"model": "chapman", "n_fit": 8, "fo_step_factor": 0.5}}
    kws = {law: {"model": sel[law]["model"], "n_fit": sel[law]["n_fit"], "fo_step_factor": sel[law]["fo_step_factor"]} for law in sel}
    fresh = []
    for p in sorted(a.topist_fresh.glob("*topist_avg_bin.asc")):
        try:
            if selectable(tp.read_topist(p))[0]:
                fresh.append(p)
        except Exception:  # noqa: BLE001  (a file that does not parse is not selectable, as in lamina_law_topist_sets.py)
            continue
    names = sorted({r["name"] for r in csv.DictReader(open(a.names, encoding="utf-8"))})
    isr_files = [next(a.topist_isr.glob(f"{n}_*.asc")) for n in names]
    radar = {r["name"]: float(r["radar_hmf2_km"]) for r in csv.DictReader(open(a.isr_rows, encoding="utf-8")) if r["law"] == "linear_f"}
    passes = {r["name"]: r["pass"] for r in csv.DictReader(open(a.isr_rows, encoding="utf-8")) if r["law"] == "linear_f"}
    jobs = []
    for grp, files in (("fresh", fresh), ("isr", isr_files)):
        for p in files:
            for law in ("linear_f", "jackson"):
                jobs.append((str(p), law, f"{grp}|baseline", settings["baseline"]))
                jobs.append((str(p), law, f"{grp}|tuned", kws[law]))
    print(f"{len(fresh)} fresh passes, {len(isr_files)} radar-coincident ionograms, {len(jobs)} chain runs", flush=True)
    with ProcessPoolExecutor(max_workers=a.workers) as ex:
        rows = list(ex.map(one, jobs, chunksize=2))
    with open("results/peak_retune_real_rows.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=["file", "law", "tag", "hm_km", "hm_topist_km", "error"])
        w.writeheader()
        w.writerows(rows)
    print(f"{sum(1 for r in rows if r['error'])} errors")
    print(f"\nSelected settings: default {kws['linear_f']}, jackson {kws['jackson']}.\n")
    for grp, ref_name in (("fresh", "TOPIST's scaled hmF2"), ("isr", "the radar's peak height")):
        sub = [r for r in rows if not r["error"] and r["tag"].startswith(grp)]
        files = sorted({r["file"] for r in sub})
        hm = {(r["file"], r["law"], r["tag"].split("|")[1]): r["hm_km"] for r in sub}
        if grp == "fresh":
            refd = {r["file"]: r["hm_topist_km"] for r in sub}
            gl = [f"{f.split('_')[0][:7]}-{f.split('_')[1]}" for f in files]
        else:
            refd = {f: radar[f.split("_")[0]] for f in files}
            gl = [passes[f.split("_")[0]] for f in files]

        def err(f: str, law: str, tag: str, hm: dict = hm, refd: dict = refd) -> float:  # noqa: B006
            return abs(hm.get((f, law, tag), math.nan) - refd[f])

        print(f"### {grp}: hmF2 against {ref_name}: {len(files)} ionograms\n")
        print("| Law | setting | median abs hmF2 error (km) |\n|---|---|---|")
        for law in ("linear_f", "jackson"):
            for tag in ("baseline", "tuned"):
                print(f"| {law} | {tag} | {np.nanmedian([err(f, law, tag) for f in files]):.1f} |")
        print("\n| Comparison | paired median change in abs error (km) [95 % over groups] | groups |\n|---|---|---|")
        for name, (la, ta), (lb, tb) in (("jackson tuned less default tuned", ("linear_f", "tuned"), ("jackson", "tuned")),
                                          ("jackson baseline less default baseline", ("linear_f", "baseline"), ("jackson", "baseline")),
                                          ("default tuned less default baseline", ("linear_f", "baseline"), ("linear_f", "tuned")),
                                          ("jackson tuned less jackson baseline", ("jackson", "baseline"), ("jackson", "tuned"))):
            d = [err(f, lb, tb) - err(f, la, ta) for f in files]
            m, lo, hi, n = boot(d, gl)
            print(f"| {name} | {m:+.2f} [{lo:+.2f}, {hi:+.2f}] | {n} |")
        print()
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
