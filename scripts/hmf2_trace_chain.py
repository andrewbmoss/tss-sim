"""Layer: scripts
WP: WP7
Claims: C2
Status: exploratory
Requirements: SCI-01

Chain-level test of the tracker's ``cusp_end`` switch on whole scene sets (2 January 2027).

    python scripts/hmf2_trace_chain.py --set pinned --variant cusp_end --out data/exploratory/hmf2_misses/chain_pinned_cusp_end.csv [--workers 10]

``--set pinned`` is the 789 in-band 10 m scenes of ``wp7_p3_sweep_defaults2`` (500 and 700 km); ``--set fresh`` the 1579 of the fresh draw
``wp7_p3_flag_fresh``.  The scene, seed, clutter and every setting are the pinned ones; the variant changes only the tracker switch, for
this call only.  ``--variant base`` reruns with no change (it must reproduce the stored rows: the check is written with the output).
Output: one row per scene with the run row's peak columns, the flag, and the stored row beside it.  Exploratory.
"""

from __future__ import annotations

import argparse
import sys
import time
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))

ROOT = Path(__file__).resolve().parents[1]
PINS = {"pinned": ROOT / "data" / "reference" / "wp7_p3_sweep_defaults2", "fresh": ROOT / "data" / "reference" / "wp7_p3_flag_fresh"}
VARIANTS = {"base": None, "cusp_end": {"cusp_end": True}}
KEEP = ("hmf2_est_m", "hmf2_error_m", "nmf2_est", "nmf2_error_fractional", "hmf2_sigma_m", "fo_used_hz", "fo_cusp_hz", "fit_at_bound", "gap_m",
        "lowest_retrieved_alt_m", "n_levels", "n_traced", "sci05", "sci07_m", "peak_status", "peak_estimate_delivered", "f0_hz", "cusp_rms_m",
        "peak_unreliable", "peak_flag_score")


def _init(cell, tracker, pin):
    import hmf2_miss_rerun as rr

    rr.PIN = Path(pin)
    rr._init(cell, tracker, None)


def _job(job):
    import hmf2_miss_rerun as rr

    o = rr.run_scene(job)
    return {"cell": o["cell"], "index": o["index"], **{f"new_{k}": o["run"].get(k) for k in KEEP}, "cusp_end_hz": o["tracker"].get("settings", {}).get("cusp_end")}


def scenes(which: str) -> pd.DataFrame:
    runs = pd.read_csv(PINS[which] / "trade_space_runs.csv", low_memory=False)
    d = runs[runs.configuration.str.contains("_10m_") & ~runs.configuration.str.contains("_p\\d")].copy()
    d["cell"] = d.configuration
    d["alt_km"] = d.cell.str.extract(r"_(\d+)km_")[0].astype(int)
    d = d[d.alt_km.isin([500, 700])]
    d["ok"] = d.peak_estimate_delivered.astype(str).eq("True") & pd.to_numeric(d.hmf2_error_m, errors="coerce").notna() & (d.scene_band >= 1)
    d = d[d.ok].reset_index(drop=True)
    d["index"] = d["index"].astype(int)
    d["old_hmf2_error_m"] = d.hmf2_error_m.astype(float)
    d["old_nmf2_error_fractional"] = d.nmf2_error_fractional.astype(float)
    d["w"] = d.scene_weight.astype(float)
    return d[["cell", "index", "alt_km", "w", "old_hmf2_error_m", "old_nmf2_error_fractional"]]


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--set", choices=sorted(PINS), default="pinned")
    ap.add_argument("--variant", choices=sorted(VARIANTS), default="cusp_end")
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--workers", type=int, default=10)
    ap.add_argument("--limit", type=int, default=0, help="only this many scenes per cell (a smoke check)")
    a = ap.parse_args(argv)
    d = scenes(a.set)
    if a.limit:
        d = d.groupby("cell").head(a.limit)
    t0 = time.time()
    rows = []
    for cell in sorted(d.cell.unique()):
        ks = [int(k) for k in d[d.cell == cell]["index"]]
        with ProcessPoolExecutor(max_workers=min(a.workers, len(ks)), initializer=_init, initargs=(cell, VARIANTS[a.variant], str(PINS[a.set]))) as ex:
            for f in as_completed([ex.submit(_job, (cell, k)) for k in ks]):
                rows.append(f.result())
        print(f"{cell}: {len(ks)} scenes, {(time.time() - t0) / 60:.1f} min", flush=True)
    out = d.merge(pd.DataFrame(rows), on=["cell", "index"])
    out.to_csv(a.out, index=False)
    if a.variant == "base":
        diff = (pd.to_numeric(out.new_hmf2_error_m, errors="coerce") - out.old_hmf2_error_m).abs()
        print(f"base check: max |new - stored| hmF2 error {np.nanmax(diff):.6f} m over {len(out)} scenes")
    print(f"{len(out)} scenes in {(time.time() - t0) / 60:.1f} min")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
