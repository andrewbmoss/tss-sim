"""Layer: scripts
WP: WP7
Claims: C2
Status: exploratory
Requirements: SCI-01

Chain-level trials of a change that might stop the O trace beyond the cusp, on the scenes of ``hmf2_miss_batch`` (1 January 2027).

    python scripts/hmf2_miss_trials.py --trial max_cut --out data/exploratory/hmf2_misses [--workers 10]

Every trial is a setting of the tracker that exists and is off or at its default in the freeze, or the cusp fit allowed to leave out more
trailing samples; it is passed for this call only (``hmf2_miss_rerun``), never written to a default, a configuration or a pin.  The scenes are
those selected by ``hmf2_miss_batch.select`` (the misses over 30 km and 100 matched controls).  The output ``trial_<name>.csv`` has the
run row of each scene next to the stored one.  Exploratory.
"""

from __future__ import annotations

import argparse
import sys
import time
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))

TRIALS = {
    "max_cut": {"tracker": {"trace_end_max_cut": 0.5}},
    "trim20": {"cusp_max_trim": 20},
    "max_cut_trim20": {"tracker": {"trace_end_max_cut": 0.5}, "cusp_max_trim": 20},
    "peak_stop": {"tracker": {"peak_stop": True}},
    "no_trace_end": {"tracker": {"trace_end": False}},
}
KEEP = ("hmf2_est_m", "hmf2_error_m", "nmf2_est", "nmf2_error_fractional", "hmf2_sigma_m", "fo_used_hz", "fo_cusp_hz", "fit_at_bound",
        "gap_m", "lowest_retrieved_alt_m", "n_levels", "n_traced", "sci05", "sci07_m", "peak_status", "peak_estimate_delivered", "f0_hz")


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--trial", required=True, choices=sorted(TRIALS))
    ap.add_argument("--out", type=Path, default=Path("data/exploratory/hmf2_misses"))
    ap.add_argument("--workers", type=int, default=10)
    ap.add_argument("--limit", type=int, default=0)
    a = ap.parse_args(argv)
    import hmf2_miss_batch as b
    from hmf2_miss_rerun import rerun

    sel = b.select(30.0, 100, 20270101)
    if a.limit:
        sel = sel.iloc[: a.limit]
    jobs = [(r.cell, int(r["index"])) for _, r in sel.iterrows()]
    role = {(r.cell, int(r["index"])): r.role for _, r in sel.iterrows()}
    t0 = time.time()
    out = rerun(jobs, workers=a.workers, **TRIALS[a.trial])
    rows = []
    for o in out:
        rows.append({"cell": o["cell"], "index": o["index"], "role": role[(o["cell"], o["index"])], **{k: o["run"].get(k) for k in KEEP}})
    pd.DataFrame(rows).to_csv(a.out / f"trial_{a.trial}.csv", index=False)
    print(f"{a.trial}: {len(rows)} scenes in {(time.time() - t0) / 60:.1f} min")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
