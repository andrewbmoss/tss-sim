"""Layer: scripts
WP: WP6
Claims: C2
Status: exploratory
Requirements: SCI-05, SCI-07

F4, the path-level look: on each of the ISIS-2 passes, where does the tracked O trace leave TOPIST's O trace, and what
does it follow instead?  The tracker is run as built (``wp6_scaled_f2.TRACKER_SETTINGS``) and not changed.

    python scripts/wp6_f4_path.py --out results/wp6_f4_path [--workers 12]

For each TOPIST O sample with a tracked O sample at the same scan line the difference (tracked less TOPIST) is classed:
``match`` (within one cell), ``on_x`` (not a match, but within 1.5 cells of the X trace that TOPIST's own O profile implies,
:func:`tss.l3_signal.tracker.predict_x_range_m`), ``beyond`` (farther than TOPIST's O), ``nearer``, or ``none`` (no tracked O
there).  The same predicted X trace is compared with TOPIST's O to test the tracker's ordering rule (X always nearer than
O) against the forward model.  Exploratory: not pinned, not citable.
"""

from __future__ import annotations

import argparse
import csv
import json
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from typing import Any

import numpy as np

CELL_KM = 15.0


def analyse(args: tuple[str, str, str]) -> dict[str, Any]:
    topist_path, os2_path, variant = args
    from tss.data import isis_os2
    from tss.data import spdf_topist as tp
    from tss.l3_signal.isis_tracking import columns_from_ionogram, track_ionogram
    from tss.l3_signal.tracker import predict_x_range_m
    from tss.studies import wp6_scaled_f2 as sf

    rec = tp.read_topist(topist_path)
    row: dict[str, Any] = {"file": Path(topist_path).name, "error": ""}
    ion = isis_os2.read_os2(os2_path)
    from wp6_f4_diagnose import VARIANTS

    opts = {k: v for k, v in VARIANTS[variant].items() if not k.startswith("_")}
    res = track_ionogram(ion, ion.dipole_field, **{**sf.TRACKER_SETTINGS, **opts})
    spectra, cfars, _ = columns_from_ionogram(ion)
    freq = np.asarray(res.freq_hz, dtype=float)
    tr = np.asarray(res.range_m, dtype=float)
    f_t, r_t = rec.o_trace_mhz_km
    n_t = int(f_t.size)
    row["n_topist_o"] = n_t
    h_sat_m = float(ion.alt_km) * 1e3
    f_start = min(rec.f_n_mhz * 1e6, float(f_t.min()) * 1e6 * 0.999)
    xp = predict_x_range_m(f_t * 1e6, r_t * 1e3, f_start, h_sat_m, ion.dipole_field, f_t * 1e6) / 1e3
    ok = np.isfinite(xp)
    row["n_x_pred"] = int(ok.sum())
    far = ok & (xp > r_t + CELL_KM)
    near = ok & (xp < r_t - CELL_KM)
    row["x_pred_farther_than_o"] = int(far.sum())
    row["x_pred_nearer_than_o"] = int(near.sum())
    for name, lo, hi in (("lt1p5", 0.0, 1.5), ("1p5to2p4", 1.5, 2.4), ("ge2p4", 2.4, 99.0)):
        sel = ok & (f_t >= lo) & (f_t < hi)
        row[f"x_pred_n_{name}"] = int(sel.sum())
        row[f"x_pred_farther_{name}"] = int((sel & far).sum())
    fo = rec.fof2_mhz
    for name, lo, hi in (("under0p6", 0.0, 0.6), ("0p6to0p9", 0.6, 0.9), ("over0p9", 0.9, 9.9)):
        sel = ok & (f_t / fo >= lo) & (f_t / fo < hi)
        row[f"x_pred_n_fo_{name}"] = int(sel.sum())
        row[f"x_pred_farther_fo_{name}"] = int((sel & far).sum())
    idx = sf.nearest_line(freq, f_t * 1e6)
    have = idx >= 0
    idx = np.maximum(idx, 0)
    o_trk = np.where(have, tr[idx, 0] / 1e3, np.nan)
    x_trk = np.where(have, tr[idx, 1] / 1e3, np.nan)
    d = o_trk - r_t
    cls = np.full(n_t, "off_grid", dtype=object)
    for k in range(n_t):
        if not have[k]:
            continue
        if not np.isfinite(d[k]):
            cls[k] = "none"
        elif abs(d[k]) <= CELL_KM:
            cls[k] = "match"
        elif ok[k] and abs(o_trk[k] - xp[k]) <= 1.5 * CELL_KM:
            cls[k] = "on_x"
        elif d[k] > 0:
            cls[k] = "beyond"
        else:
            cls[k] = "nearer"
    for c in ("match", "on_x", "beyond", "nearer", "none", "off_grid"):
        row[f"n_{c}"] = int(np.sum(cls == c))
    # where the samples with no tracked O lie: before the first tracked O sample, after the last, or between (a gap)
    tracked = np.flatnonzero(np.isfinite(tr[:, 0]))
    none = cls == "none"
    if tracked.size:
        f_lo, f_hi = freq[tracked[0]] / 1e6, freq[tracked[-1]] / 1e6
        row["n_none_before_first_tracked"] = int(np.sum(none & (f_t < f_lo)))
        row["n_none_after_last_tracked"] = int(np.sum(none & (f_t > f_hi)))
        row["n_none_in_gaps"] = int(np.sum(none & (f_t >= f_lo) & (f_t <= f_hi)))
    else:
        row["n_none_before_first_tracked"] = int(none.sum())
        row["n_none_after_last_tracked"] = row["n_none_in_gaps"] = 0
    # does the tracked X sit on TOPIST's O, and does the tracked O sit on the X TOPIST's profile implies
    row["n_tracked_x_on_topist_o"] = int(np.sum(have & np.isfinite(x_trk) & (np.abs(x_trk - r_t) <= CELL_KM)))
    # first departure
    bad = np.flatnonzero((cls != "match") & (cls != "off_grid"))
    if bad.size:
        k = int(bad[0])
        row["first_departure_mhz"] = float(f_t[k])
        row["first_departure_over_fof2"] = float(f_t[k] / fo)
        row["first_departure_over_fn"] = float(f_t[k] / rec.f_n_mhz)
        row["first_departure_class"] = str(cls[k])
        row["first_departure_index_share"] = k / n_t
    # the brightest cell of the column at TOPIST's samples
    spec_f = np.array([s.centre_frequency_hz for s in spectra])
    rng_km = np.asarray(spectra[0].range_m) / 1e3
    bright_on_topist = bright_on_tracked = n_col = 0
    for k in range(n_t):
        j = int(np.argmin(np.abs(spec_f - f_t[k] * 1e6)))
        if abs(spec_f[j] - f_t[k] * 1e6) > 1e-3 * f_t[k] * 1e6:
            continue
        col = spectra[j].power_db[0]
        top = rng_km[int(np.argmax(col))]
        n_col += 1
        bright_on_topist += int(abs(top - r_t[k]) <= CELL_KM)
        if np.isfinite(o_trk[k]):
            bright_on_tracked += int(abs(top - o_trk[k]) <= CELL_KM)
    row["n_columns_scored"] = n_col
    row["brightest_on_topist_o"] = bright_on_topist
    row["brightest_on_tracked_o"] = bright_on_tracked
    row["fof2_topist_mhz"] = rec.fof2_mhz
    row["f_n_topist_mhz"] = rec.f_n_mhz
    row["h_sat_km"] = h_sat_m / 1e3
    return row


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", default="results/wp6_f4_path")
    ap.add_argument("--workers", type=int, default=12)
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--variant", default="as_built", help="a name of VARIANTS in wp6_f4_diagnose (options without the oracles)")
    a = ap.parse_args(argv)
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from tss.data import cache
    from wp6_f4_diagnose import _pass_list

    jobs = _pass_list(cache.source_dir("spdf_topist") / "os2")
    if a.limit:
        jobs = jobs[: a.limit]
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    with ProcessPoolExecutor(max_workers=max(1, min(a.workers, len(jobs)))) as ex:
        rows = list(ex.map(analyse, [(t, o, a.variant) for t, o in jobs], chunksize=1))
    cols = sorted({k for r in rows for k in r}, key=lambda k: (k != "file", k))
    with (out / "wp6_f4_path.csv").open("w", newline="", encoding="utf-8") as fh:
        wr = csv.DictWriter(fh, fieldnames=cols)
        wr.writeheader()
        wr.writerows(rows)
    print(json.dumps({"passes": len(rows)}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
