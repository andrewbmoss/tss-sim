"""Layer: scripts
WP: WP7
Claims: C2
Status: exploratory
Requirements: SCI-01

Rerun scenes of the pinned WP7 sweep and keep what the tracker had in hand when it decides where the O trace ends (2 January 2027).

    python scripts/hmf2_trace_capture.py --set pinned --out data/exploratory/hmf2_misses/trace_capture_pinned.pkl [--workers 10]

For each scene: the frequency grid, the tracked O range, SNR, range sigma and quality flags before any cut, the ground-echo branches and path, the
starting value, the true O echoes, the true foF2 and hmF2, and the run row.  Development data for the trace-end rule: the rule is then tried
offline on these arrays, and only the best few variants go through the chain.  Settings are the pinned ones (the run reproduces the stored row).
"""

from __future__ import annotations

import argparse
import pickle
import sys
import time
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))

_CAP: dict = {}


def _patch() -> None:
    from tss.l3_signal import tracker as tk

    orig = tk.trace_end

    def wrapped(freq_hz, range_m, quality, s):
        f = sys._getframe(1).f_locals
        _CAP.clear()
        for k in ("freq", "rng_out", "snr_out", "sig_out", "qual", "conf", "fo_ground", "ground_branches", "ground_path", "r_grid", "pri"):
            if k in f:
                v = f[k]
                _CAP[k] = np.array(v, copy=True) if isinstance(v, np.ndarray) else v
        return orig(freq_hz, range_m, quality, s)

    tk.trace_end = wrapped


def _init(cell, tracker, peak):
    from hmf2_miss_rerun import _init as base

    base(cell, tracker, peak)
    _patch()


def _job(job):
    from hmf2_miss_rerun import run_scene

    o = run_scene(job)
    keep = {k: o[k] for k in ("cell", "index", "run", "freq_hz", "range_m", "snr_db", "quality", "echo_freq_hz", "echo_range_m", "echo_mode", "tracker")}
    keep["cap"] = dict(_CAP)
    return keep


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--set", choices=["pinned", "misses"], default="pinned")
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--workers", type=int, default=10)
    ap.add_argument("--limit", type=int, default=0)
    a = ap.parse_args(argv)
    from hmf2_miss_common import load

    d = load()
    d = d[d.ok]
    if a.set == "misses":
        d = d[d.abs_err_km > 30]
    jobs = [(r.cell, int(r["index"])) for _, r in d.iterrows()]
    if a.limit:
        jobs = jobs[: a.limit]
    t0 = time.time()
    out = []
    for cell in sorted({c for c, _ in jobs}):
        ks = [k for c, k in jobs if c == cell]
        with ProcessPoolExecutor(max_workers=min(a.workers, len(ks)), initializer=_init, initargs=(cell, None, None)) as ex:
            futs = [ex.submit(_job, (cell, k)) for k in ks]
            for f in as_completed(futs):
                out.append(f.result())
        print(f"{cell}: {len(ks)} scenes, {(time.time() - t0) / 60:.1f} min", flush=True)
    pickle.dump(out, open(a.out, "wb"))
    print(f"{len(out)} scenes in {(time.time() - t0) / 60:.1f} min")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
