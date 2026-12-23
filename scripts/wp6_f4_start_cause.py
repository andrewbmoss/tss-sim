"""F4 blocker 1: where the O search is cut off at the low end (exploratory, nothing is tuned).

For each of the 46 ISIS-2 passes it rebuilds the arrays ``track_traces`` works from and says, for the columns between TOPIST's
first O sample and the tracker's first O sample, why no path point is there: the column is a streak column (removed from the
search), it is below the search region (frequency under the prior f_N), the ground mask covers it, or it was open to the search and
the path did not take it.  The first-O frequencies are in MHz."""

from __future__ import annotations

import argparse
import json
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from typing import Any

import numpy as np

sys.path.insert(0, str(Path(__file__).parent))


def one(args: tuple[str, str]) -> dict[str, Any]:
    from tss.data import isis_os2
    from tss.data import spdf_topist as tp
    from tss.l3_signal import tracker as trk
    from tss.l3_signal.isis_tracking import ISIS_SETTINGS, columns_from_ionogram, track_ionogram
    from tss.studies import wp6_scaled_f2 as sf

    t, o = args
    rec = tp.read_topist(t)
    ion = isis_os2.read_os2(o)
    s = trk.settings_from(**{**ISIS_SETTINGS, **sf.TRACKER_SETTINGS})
    spectra, cfars, _ = columns_from_ionogram(ion)
    freq = np.array([float(sp.centre_frequency_hz) for sp in spectra])
    floors = [float(c.noise_floor_db) for c in cfars]
    img = trk.column_image(spectra, floors, s.grid_m, s.max_range_m)
    streak = trk.streak_columns(img, s.grid_m, s)
    img2 = trk._flatten_background(img, streak)
    f_h = float(np.asarray(ion.dipole_field(np.array([float(ion.alt_km) * 1e3]))[0])[0])
    pri = trk.onboard_priors(freq, img2, streak, f_h, s.grid_m, s)
    res = track_ionogram(ion, ion.dipole_field, **sf.TRACKER_SETTINGS)
    r_o = res.range_m[:, 0]
    fin = np.isfinite(r_o)
    ft = np.asarray(rec.o_trace_mhz_km[0], float)
    f_t0 = float(ft.min())
    f_first = float(freq[fin].min() / 1e6) if fin.any() else float("nan")
    win = (freq / 1e6 >= f_t0 * 0.995) & ((freq / 1e6 < f_first) if fin.any() else True)
    n_win = int(win.sum())
    f_n = float(pri["f_n_hz"])
    out = {"file": Path(t).name, "f_topist_first_mhz": f_t0, "f_tracked_first_mhz": f_first, "n_window": n_win,
           "f_n_prior_mhz": f_n / 1e6, "f_n_method": pri["f_n_method"], "f_n_topist_mhz": rec.f_n_mhz,
           "n_streak": int((streak & win).sum()), "n_below_prior": int((win & (freq < f_n - 1e-3)).sum()),
           "n_open": int((win & ~streak & (freq >= f_n - 1e-3)).sum()),
           "streak_frac_all": float(streak.mean()), "first_col_mhz": float(freq[0] / 1e6)}
    if n_win:
        # brightest cell over 10 dB in an open column of the window, and whether it lies within a cell of TOPIST's range
        rt = np.interp(freq[win] / 1e6, ft[np.argsort(ft)], np.asarray(rec.o_trace_mhz_km[1], float)[np.argsort(ft)])
        r_grid = (np.arange(img.shape[1]) + 0.5) * s.grid_m
        det = 0
        for k, i in enumerate(np.flatnonzero(win)):
            j = np.argmin(np.abs(r_grid - rt[k] * 1e3))
            det += int(np.max(img2[i, max(j - 1, 0): j + 2]) > 10.0)
        out["n_window_topist_cell_over_10db"] = det
    return out


def main() -> None:
    from tss.data import cache

    sys.path.insert(0, str(Path(__file__).parent))
    from wp6_f4_diagnose import _pass_list

    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="results/wp6_f4_start_cause")
    ap.add_argument("--workers", type=int, default=6)
    a = ap.parse_args()
    jobs = _pass_list(cache.source_dir("spdf_topist") / "os2")
    with ProcessPoolExecutor(a.workers) as ex:
        rows = list(ex.map(one, jobs))
    Path(a.out).mkdir(parents=True, exist_ok=True)
    import pandas as pd

    df = pd.DataFrame(rows)
    df.to_csv(Path(a.out) / "wp6_f4_start_cause.csv", index=False)
    print(json.dumps({"passes": len(df)}))


if __name__ == "__main__":
    main()
