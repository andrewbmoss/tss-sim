"""Layer: scripts
WP: WP7
Claims: C2
Status: exploratory
Requirements: SCI-01

Run the one-change experiments of ``hmf2_miss_experiments`` on the misses of the pinned sweep and on matched controls (1 January 2027).

    python scripts/hmf2_miss_batch.py --out data/exploratory/hmf2_misses [--workers 10] [--miss-km 30] [--controls 100]

The scenes are the in-band 10 m scenes at 500 and 700 km of ``wp7_p3_sweep_defaults2`` whose stored hmF2 error is over ``--miss-km`` in
magnitude, plus ``--controls`` of the rest drawn with a fixed seed, so that an effect on the good scenes is seen as well as on the
misses.  The scene, seed and settings of each are the pinned ones; the base row is compared with the stored row and the run stops if
they differ.  Output: ``experiments.csv`` (one row per scene and experiment) and ``experiments.json``.  Exploratory, not pinned.
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))

from hmf2_miss_common import load  # noqa: E402


def select(miss_km: float, n_controls: int, seed: int) -> pd.DataFrame:
    d = load()
    d = d[d.ok].copy()
    miss = d[d.abs_err_km > miss_km]
    rest = d[d.abs_err_km <= miss_km]
    rng = np.random.default_rng(seed)
    pick = rng.choice(len(rest), size=min(n_controls, len(rest)), replace=False)
    ctrl = rest.iloc[np.sort(pick)]
    return pd.concat([miss.assign(role="miss"), ctrl.assign(role="control")], ignore_index=True)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--out", type=Path, default=Path("data/exploratory/hmf2_misses"))
    ap.add_argument("--workers", type=int, default=10)
    ap.add_argument("--miss-km", type=float, default=30.0)
    ap.add_argument("--controls", type=int, default=100)
    ap.add_argument("--seed", type=int, default=20270101)
    ap.add_argument("--limit", type=int, default=0, help="run only the first N scenes (a smoke run)")
    a = ap.parse_args(argv)
    import hmf2_miss_experiments as ex

    sel = select(a.miss_km, a.controls, a.seed)
    if a.limit:
        sel = sel.iloc[: a.limit]
    a.out.mkdir(parents=True, exist_ok=True)
    jobs = [(r.cell, int(r["index"])) for _, r in sel.iterrows()]
    role = {(r.cell, int(r["index"])): r.role for _, r in sel.iterrows()}
    stored = {(r.cell, int(r["index"])): float(r.hmf2_error_m) for _, r in sel.iterrows()}
    log_path = a.out / "batch.log"
    t0 = time.time()

    def log(msg: str) -> None:
        with log_path.open("a", encoding="utf-8") as fh:
            fh.write(f"{time.strftime('%H:%M:%S')} {msg}\n")

    log(f"start: {len(jobs)} scenes ({(sel.role == 'miss').sum()} misses, {(sel.role == 'control').sum()} controls), {a.workers} workers")
    res = ex.run_experiments(jobs, workers=a.workers, log=log)
    rows = []
    bad = []
    for o in res:
        key = (o["cell"], o["index"])
        b = o["base"]
        if abs(float(b["hmf2_error_m"]) - stored[key]) > 1.0:
            bad.append((key, float(b["hmf2_error_m"]), stored[key]))
        for name, e in [("base", b)] + list(o["exp"].items()):
            rows.append({"cell": o["cell"], "index": o["index"], "role": role[key], "exp": name, "fo_true_hz": o["fo_true_hz"], **e})
    pd.DataFrame(rows).to_csv(a.out / "experiments.csv", index=False)
    (a.out / "experiments.json").write_text(json.dumps(
        [{k: v for k, v in o.items()} for o in res], default=lambda x: float(x) if isinstance(x, (np.floating, np.integer)) else str(x)), encoding="utf-8")
    log(f"done in {(time.time() - t0) / 60:.1f} min; base rows differing from the stored row: {len(bad)}")
    if bad:
        print("base rows differ from the pinned rows:", bad[:10])
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
