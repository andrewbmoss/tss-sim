"""Layer: scripts
WP: WP6
Claims: C2
Status: exploratory
Requirements: SCI-01

Rescore the checker-on-tracker-output results for the ionograms that hold a full echo.

Exploratory, not strict, not citable.  Reads ``wif_radar_tracker.json`` (``scripts/wif_radar_tracker.py``), the pinned census
(``data/reference/isr_echo_census/census.csv``, one reader's call of whether the echo reaches 0.85 of the radar foF2) and the pinned no-echo
test (``data/reference/isr_no_echo/no_echo.csv``, the ``no_echo_reject`` switch with the F4 settings).  No tracker or checker is run.

Groups (per arm):

``all``       every ionogram with a radar peak within 500 km and a layered estimate.
``reaches``   the census class ``reaches`` (known only from the radar's foF2 and a reader, so not available in flight).
``kept``      not rejected by ``no_echo_reject`` (the F4 run of ``isr_no_echo``; what flight would have).  The flag of the F4 arm is applied to both
              arms, since the switch was only run on the F4 tracker.  Ionograms the no-echo test did not run are left out.
``rejected``  the complement of ``kept``.

Scores as ``wif_radar_tracker.py``: the median over each pass's ionograms, then the median over passes; the interval is the 5th to 95th
percentile of that median over 2000 resamples of the passes (with replacement).

``python scripts/wif_radar_split.py --results R/wif_radar_tracker.json --census data/reference/isr_echo_census/census.csv
--no-echo data/reference/isr_no_echo/no_echo.csv``
"""

from __future__ import annotations

import argparse
import collections
import csv
import json
from pathlib import Path
from typing import Any

import numpy as np

BAD_KM = 60.0


def med(v: Any) -> float:
    a = np.array([x for x in v if x is not None and np.isfinite(x)], float)
    return float(np.median(a)) if a.size else float("nan")


def pass_median(rows: list[dict[str, Any]], f: Any, rng: np.random.Generator) -> tuple[float, float, float, int]:
    by: dict[int, list[float]] = collections.defaultdict(list)
    for r in rows:
        x = f(r)
        if x is not None and np.isfinite(x):
            by[r["pass"]].append(x)
    if not by:
        return float("nan"), float("nan"), float("nan"), 0
    pm = np.array([np.median(v) for v in by.values()])
    boot = [np.median(rng.choice(pm, pm.size, replace=True)) for _ in range(2000)]
    return float(np.median(pm)), float(np.percentile(boot, 5)), float(np.percentile(boot, 95)), len(pm)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--results", required=True, type=Path)
    ap.add_argument("--census", required=True, type=Path)
    ap.add_argument("--no-echo", required=True, type=Path)
    ap.add_argument("--maxdist", type=float, default=500.0)
    a = ap.parse_args()
    rows = json.load(open(a.results))
    census = {r["file"]: r["data_class"] for r in csv.DictReader(open(a.census))}
    rej = {r["file"]: int(r["rejected"]) for r in csv.DictReader(open(a.no_echo)) if r["tracker"] == "f4"}
    rng = np.random.default_rng(1)
    for arm in sorted({r["arm"] for r in rows}):
        rr = [r for r in rows if r["arm"] == arm and r.get("radar") and r["distance_km"] <= a.maxdist and not r["error"]
              and np.isfinite(r.get("layered_hm_km", np.nan)) and np.isfinite(r.get("layered_nm", np.nan))]
        for r in rr:
            r["cls"] = census.get(r["key"], "not in census")
            r["rej"] = rej.get(r["key"])
        groups = {"all": rr, "reaches": [r for r in rr if r["cls"] == "reaches"],
                  "kept": [r for r in rr if r["rej"] == 0], "rejected": [r for r in rr if r["rej"] == 1],
                  "kept, reaches": [r for r in rr if r["rej"] == 0 and r["cls"] == "reaches"],
                  "kept, not reaches": [r for r in rr if r["rej"] == 0 and r["cls"] != "reaches"]}
        print(f"\n=== Arm {arm}: {len(rr)} ionograms ({len({r['pass'] for r in rr})} passes); classes "
              f"{dict(collections.Counter(r['cls'] for r in rr))}; no-echo flag missing on {sum(1 for r in rr if r['rej'] is None)}")
        for g, rs in groups.items():
            if not rs:
                continue
            print(f"\n-- {g}: {len(rs)} ionograms, {len({r['pass'] for r in rs})} passes")
            for lab in ("layered", "whole", "whole_free"):
                hm = pass_median(rs, lambda r, lab=lab: abs(r[f"{lab}_hm_km"] - r["radar"]["hmf2_km"]), rng)
                nm = pass_median(rs, lambda r, lab=lab: 100 * abs(r[f"{lab}_nm"] / r["radar"]["nmf2"] - 1.0), rng)
                print(f"   {lab:10s} hmF2 abs {hm[0]:6.1f} km [{hm[1]:.0f}, {hm[2]:.0f}]  NmF2 abs {nm[0]:5.1f} % [{nm[1]:.0f}, {nm[2]:.0f}]  (passes {hm[3]})")
            wrong = sum(1 for r in rs if abs(r["layered_hm_km"] - r["radar"]["hmf2_km"]) > BAD_KM)
            print(f"   layered peak wrong by over {BAD_KM:.0f} km: {wrong} of {len(rs)}")
            for lab in ("whole", "whole_free"):
                print(f"   verdicts '{lab}': " + ", ".join(f"{k} {v}" for k, v in sorted(collections.Counter(r.get(f'{lab}_verdict', 'none') for r in rs).items())))
            cm = collections.Counter(r["cm_verdict"] for r in rs)
            ins = [r for r in rs if r["cm_verdict"] == "inconsistent" and np.isfinite(r["cm_median_km"])]
            print("   cross-mode: " + ", ".join(f"{k} {v}" for k, v in sorted(cm.items())) +
                  (f"; median X difference {np.median([r['cm_median_km'] for r in ins]):.0f} km, under 35 km on "
                   f"{sum(1 for r in ins if r['cm_median_km'] < 35)}" if ins else ""))
            ok = [r for r in rs if r["cm_verdict"] != "cannot_check" and np.isfinite(r["cm_median_km"])]
            if len(ok) >= 6:
                x = np.array([r["cm_median_km"] for r in ok])
                e = np.array([abs(r["layered_hm_km"] - r["radar"]["hmf2_km"]) for r in ok])
                c = np.corrcoef(np.argsort(np.argsort(x)), np.argsort(np.argsort(e)))[0, 1]
                print(f"   rank correlation of the X difference with the layered hmF2 error: {c:+.2f} (n {len(ok)})")
            whole_ok = [r for r in rs if r.get("whole_verdict") not in ("fit_poor", "no_fit", None)]
            if whole_ok:
                print(f"   whole fit not fit_poor: {len(whole_ok)}; their hmF2 abs {med([abs(r['whole_hm_km'] - r['radar']['hmf2_km']) for r in whole_ok]):.0f} km")


if __name__ == "__main__":
    main()
