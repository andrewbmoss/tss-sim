"""Layer: scripts
WP: WP7
Claims: C2
Status: exploratory
Requirements: SCI-01

Five scenes of the pinned sweep rerun with their tracked samples, true echoes, cusp fit and retrieved profile kept, for the figure of the note (1 January 2027).

    python scripts/hmf2_miss_examples.py --out data/exploratory/hmf2_misses/examples.json

The settings are the pinned ones (the run reproduces the stored row; the check is in the output).  Small, so that the figure can be redrawn without the chain.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))

SCENES = [
    ("wp7_a1_700km_10m_o2_max", 88, "solar-max day, 700 km: trace runs on past the cusp, no cusp fit"),
    ("wp7_a1_700km_10m_o1_max", 59, "solar-max day, 700 km: cusp fitted to the trace beyond foF2"),
    ("wp7_a1_500km_10m_o1_min", 96, "solar-min night, 500 km: the trace follows the ground echo"),
    ("wp7_a1_700km_10m_o1_min", 4, "solar-min night, 700 km: the trace stops before the cusp"),
    ("wp7_a1_700km_10m_o2_max", 0, "solar-max day, 700 km: an accurate scene"),
]


def _j(v):
    if isinstance(v, np.ndarray):
        return [None if not np.isfinite(x) else float(x) for x in v.ravel()] if v.ndim == 1 else [[None if not np.isfinite(x) else float(x) for x in row] for row in v]
    if isinstance(v, (np.floating, np.integer)):
        return float(v)
    if isinstance(v, dict):
        return {k: _j(x) for k, x in v.items()}
    if isinstance(v, (list, tuple)):
        return [_j(x) for x in v]
    return v


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--out", type=Path, default=Path("data/exploratory/hmf2_misses/examples.json"))
    ap.add_argument("--workers", type=int, default=5)
    a = ap.parse_args(argv)
    from hmf2_miss_rerun import PIN, rerun

    out = rerun([(c, k) for c, k, _ in SCENES], workers=a.workers)
    stored = pd.read_csv(PIN / "trade_space_runs.csv", low_memory=False)
    why = {(c, k): t for c, k, t in SCENES}
    rec = []
    for o in out:
        s = stored[(stored.configuration == o["cell"]) & (stored["index"] == o["index"])].iloc[0]
        d = abs(float(o["run"]["hmf2_error_m"]) - float(s.hmf2_error_m))
        print(o["cell"], o["index"], "rerun hmF2 error", round(float(o["run"]["hmf2_error_m"]) / 1e3, 2), "km; stored", round(float(s.hmf2_error_m) / 1e3, 2), "km; difference", d, "m")
        rec.append({"cell": o["cell"], "index": o["index"], "title": why[(o["cell"], o["index"])], "fo_true_hz": float(o["run"]["fo_true_hz"]),
                    "hmf2_true_m": float(o["run"]["hmf2_true_m"]), "hmf2_est_m": float(o["run"]["hmf2_est_m"]), "hmf2_error_m": float(o["run"]["hmf2_error_m"]),
                    "fo_cusp_hz": o["run"].get("fo_cusp_hz"), "sat_alt_m": float(o["run"].get("sat_alt_m", np.nan)) if "sat_alt_m" in o["run"] else None,
                    "freq_hz": _j(o["freq_hz"]), "range_m": _j(o["range_m"]), "snr_db": _j(o["snr_db"]), "quality": _j(o["quality"]),
                    "echo_freq_hz": _j(o["echo_freq_hz"]), "echo_range_m": _j(o["echo_range_m"]), "echo_mode": o["echo_mode"],
                    "cusp": _j(o["tracker"].get("cusp")), "ground": _j({k: v for k, v in (o["tracker"].get("ground") or {}).items() if k != "branches"}),
                    "ret_alt_m": _j(o["ret_alt_m"]), "ret_ne": _j(o["ret_ne"]), "truth_alt_m": _j(o["truth_alt_m"]), "truth_ne": _j(o["truth_ne"]),
                    "peak_completion": _j(o["peak"] or {}), })
    a.out.parent.mkdir(parents=True, exist_ok=True)
    a.out.write_text(json.dumps(rec), encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
