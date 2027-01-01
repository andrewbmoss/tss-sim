"""Layer: scripts
WP: WP7
Claims: C2
Status: exploratory
Requirements: SCI-01

What the tracked O path follows, scene by scene, for the misses of the pinned sweep (1 January 2027).

    python scripts/hmf2_miss_follow.py --out data/exploratory/hmf2_misses [--workers 10] [--miss-km 30]

Each scene is rerun with the pinned settings (``hmf2_miss_rerun``) and every sample of the O path is compared with the true echoes at its
frequency: *on O* (within ``TOL_KM`` of the true O range), *on X* (within it of the true X range and not of the O), or *neither*.  Separately
for samples below and above the true foF2.  ``follow.csv`` has one row per scene.  Exploratory; nothing is written to a pin.
"""

from __future__ import annotations

import argparse
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))

TOL_KM = 15.0
Q_TRACK_ONLY = 1


def follow_stats(o: dict) -> dict:
    f = np.asarray(o["freq_hz"], float)
    r = np.asarray(o["range_m"], float)[:, 0]
    snr = np.asarray(o["snr_db"], float)[:, 0]
    q = np.asarray(o["quality"], float)[:, 0].astype(int)
    em = np.asarray(o["echo_mode"])
    ef, er = np.asarray(o["echo_freq_hz"], float), np.asarray(o["echo_range_m"], float)
    fo = float(o["run"]["fo_true_hz"])
    tol = TOL_KM * 1e3

    def truth(mode: str) -> np.ndarray:
        t = np.full(f.size, np.nan)
        s = em == mode
        for fc, rc in zip(ef[s], er[s], strict=True):
            k = int(np.argmin(np.abs(f - fc)))
            if abs(f[k] - fc) <= 1.0:
                t[k] = rc
        return t

    to, tx = truth("O"), truth("X")
    ok = np.isfinite(r)
    on_o = ok & np.isfinite(to) & (np.abs(r - to) < tol)
    on_x = ok & np.isfinite(tx) & (np.abs(r - tx) < tol) & ~on_o
    none = ok & ~on_o & ~on_x
    below, above = ok & (f <= fo), ok & (f > fo)
    out = {"n_o": int(ok.sum()), "n_below": int(below.sum()), "n_above": int(above.sum()),
           "below_on_o": int((on_o & below).sum()), "below_on_x": int((on_x & below).sum()), "below_none": int((none & below).sum()),
           "above_on_x": int((on_x & above).sum()), "above_none": int((none & above).sum()),
           "above_track_only": int(((q & Q_TRACK_ONLY) > 0)[above].sum()),
           "above_snr_med_db": float(np.median(snr[above])) if above.any() else float("nan"),
           "above_range_med_km": float(np.median(r[above]) / 1e3) if above.any() else float("nan"),
           "last_true_o_mhz": float(ef[em == "O"].max() / 1e6) if (em == "O").any() else float("nan"),
           "f_top_mhz": float(f[ok].max() / 1e6) if ok.any() else float("nan"),
           "fo_true_mhz": fo / 1e6}
    # the highest frequency reached while still on the true O echo, and the first sample of the O path that leaves it for good
    if on_o.any():
        out["last_on_o_mhz"] = float(f[on_o].max() / 1e6)
    else:
        out["last_on_o_mhz"] = float("nan")
    return out


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--out", type=Path, default=Path("data/exploratory/hmf2_misses"))
    ap.add_argument("--workers", type=int, default=10)
    ap.add_argument("--miss-km", type=float, default=30.0)
    ap.add_argument("--limit", type=int, default=0)
    a = ap.parse_args(argv)
    from hmf2_miss_common import load
    from hmf2_miss_rerun import rerun

    d = load()
    d = d[d.ok & (d.abs_err_km > a.miss_km)]
    if a.limit:
        d = d.iloc[: a.limit]
    jobs = [(r.cell, int(r["index"])) for _, r in d.iterrows()]
    t0 = time.time()
    res = rerun(jobs, workers=a.workers)
    rows = [{"cell": o["cell"], "index": o["index"], "hmf2_error_m": o["run"]["hmf2_error_m"], **follow_stats(o)} for o in res]
    pd.DataFrame(rows).to_csv(a.out / "follow.csv", index=False)
    print(f"{len(rows)} scenes in {(time.time() - t0) / 60:.1f} min")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
