"""F4, the f_N prior (exploratory): candidate start principles that follow a moving trace, compared offline with TOPIST.

Physics: the O echo of a topside sounder has a group delay that grows with frequency from the plasma frequency up to the cusp, so
its virtual range *rises* from one scan line to the next; a fixed-range spur does not move, a ringing bar fills a column, and
sparse noise cells do not line up.  ``moving_start`` finds the lowest column from which a chain of narrow cells over the threshold
rises step after step.  The constants are the tracker's own: the rise limit of the search (``up_max_m``, ``rise_frac``,
``up_cap_m``), the width of a near-range start cell (``start_max_m``, the widest run of hot cells a trace echo may have) and the
number of steps of the start window (``start_steps``).  Nothing is fitted to the passes.
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).parent))


def narrow_cells_only(hot, max_run):
    """``hot`` with the cells left out whose run of hot cells in their column is longer than ``max_run``."""
    out = hot.copy()
    for i in np.flatnonzero(np.count_nonzero(hot, axis=1) > max_run):
        d = np.diff(np.concatenate([[0], hot[i].astype(np.int8), [0]]))
        for a, b in zip(np.flatnonzero(d == 1), np.flatnonzero(d == -1), strict=True):
            if b - a > max_run:
                out[i, a:b] = False
    return out


def moving_start(img_db, ok_col, s, *, steps=None, min_rise=1, narrow_cells=None, thr_db=None):
    """Index of the first column of the lowest chain of ``steps`` rising steps through narrow hot cells, or ``None``."""
    steps = s.start_steps if steps is None else steps
    thr = s.design_snr_db + 2.0 if thr_db is None else thr_db
    n_c, n_r = img_db.shape
    max_run = max(int(s.start_max_m / s.grid_m), 1) if narrow_cells is None else narrow_cells
    hot = img_db > thr
    hot = narrow_cells_only(hot, max_run)
    rr = np.arange(n_r)
    up = np.minimum(np.maximum(s.up_max_m, s.rise_frac * rr * s.grid_m), s.up_cap_m)
    up_cells = np.round(up / s.grid_m).astype(int)
    prev_len = np.zeros(n_r, dtype=int)
    prev_start = np.full(n_r, -1)
    prev_hot = np.zeros(n_r, dtype=bool)
    for i in range(n_c):
        if not ok_col[i]:
            continue
        cur_len = np.zeros(n_r, dtype=int)
        cur_start = np.full(n_r, -1)
        cells = np.flatnonzero(hot[i])
        pidx = np.flatnonzero(prev_hot)
        for r in cells:
            best, bs = 0, i
            for rp in pidx:
                d = r - rp
                if min_rise <= d <= up_cells[rp] and prev_len[rp] + 1 > best:
                    best, bs = prev_len[rp] + 1, prev_start[rp]
            cur_len[r] = best
            cur_start[r] = bs if best else i
            if best >= steps:
                return int(cur_start[r])
        prev_len, prev_start, prev_hot = cur_len, cur_start, hot[i].copy()
    return None


def main() -> None:
    import pandas as pd

    from tss.data import cache, isis_os2
    from tss.data import spdf_topist as tp
    from tss.l3_signal import tracker as trk
    from tss.l3_signal.isis_tracking import ISIS_SETTINGS, columns_from_ionogram
    from tss.studies import wp6_scaled_f2 as sf
    from wp6_f4_diagnose import _pass_list

    s = trk.settings_from(**{**ISIS_SETTINGS, **sf.TRACKER_SETTINGS})
    rows = []
    for t, o in _pass_list(cache.source_dir("spdf_topist") / "os2"):
        rec = tp.read_topist(t)
        ion = isis_os2.read_os2(o)
        spectra, cfars, _ = columns_from_ionogram(ion)
        freq = np.array([sp.centre_frequency_hz for sp in spectra])
        img = trk.column_image(spectra, [float(c.noise_floor_db) for c in cfars], s.grid_m, s.max_range_m)
        st = trk.streak_columns(img, s.grid_m, s)
        f_h = float(np.asarray(ion.dipole_field(np.array([float(ion.alt_km) * 1e3]))[0])[0])
        half = trk.step_halfwidths(freq)
        gyro = np.zeros(freq.size, dtype=bool)
        for n in (1, 2, 3, 4):
            gyro |= np.abs(freq - n * f_h) <= 2.0 * half + 1.0
        ok = ~st & ~gyro
        row = {"file": Path(t).name, "f_n_topist_mhz": rec.f_n_mhz, "f_first_o_topist_mhz": float(rec.o_trace_mhz_km[0].min())}
        for name, kw in {"a_default": {}, "a_steps8": {"steps": 8}, "a_wide": {"narrow_cells": 1000}}.items():
            i = moving_start(img, ok, s, **kw)
            row[name] = float((freq[i] - half[i]) / 1e6) if i is not None else float("nan")
        rows.append(row)
    d = pd.DataFrame(rows)
    out = Path(sys.argv[1])
    out.mkdir(parents=True, exist_ok=True)
    d.to_csv(out / "wp6_f4_moving_start.csv", index=False)
    for c in ("a_default", "a_steps8", "a_wide"):
        r_fn = d[c] / d.f_n_topist_mhz
        r_f1 = d[c] / d.f_first_o_topist_mhz
        print(f"{c}: found {int(d[c].notna().sum())}; vs f_N median {r_fn.median():.2f}, within10 {int((abs(r_fn-1)<=.1).sum())}, "
              f"within25 {int((abs(r_fn-1)<=.25).sum())}; vs TOPIST first O median {r_f1.median():.2f}, within10 "
              f"{int((abs(r_f1-1)<=.1).sum())}, within25 {int((abs(r_f1-1)<=.25).sum())}, below 0.7 {int((r_f1<.7).sum())}")


if __name__ == "__main__":
    main()
