"""F4, the f_N prior (exploratory): do the resonance lines of an ISIS-2 ionogram sit where physics puts them?

For each of the 46 passes, the ringing lines (runs of columns flagged by ``streak_columns``) are listed and compared with the
frequencies TOPIST's f_N implies: f_N itself, the upper hybrid sqrt(f_N^2 + f_H^2) and the gyroharmonics n f_H (f_H from the
onboard field at the spacecraft).  A line is *at* a frequency when its columns reach within one step of it.  Nothing is tuned.
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).parent))


def main() -> None:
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
        idx = np.flatnonzero(st)
        groups = np.split(idx, np.flatnonzero(np.diff(idx) > 1) + 1) if idx.size else []
        lines = [(float(freq[g[0]] - half[g[0]]) / 1e6, float(freq[g[-1]] + half[g[-1]]) / 1e6) for g in groups]
        f_n = rec.f_n_mhz * 1e6
        f_uh = float(np.hypot(f_n, f_h))

        def at(f: float, lines=lines) -> bool:
            return any(lo * 1e6 - 1.0e4 <= f <= hi * 1e6 + 1.0e4 for lo, hi in lines)

        rows.append({"file": Path(t).name, "f_n_topist_mhz": rec.f_n_mhz, "f_h_mhz": f_h / 1e6, "f_uh_mhz": f_uh / 1e6,
                     "n_lines": len(lines), "line_at_fn": at(f_n), "line_at_fuh": at(f_uh),
                     "f_n_in_sweep": f_n >= freq[0], "f_uh_in_sweep": f_uh >= freq[0],
                     "lines_mhz": ";".join(f"{lo:.2f}-{hi:.2f}" for lo, hi in lines)})
    d = pd.DataFrame(rows)
    Path(sys.argv[1]).mkdir(parents=True, exist_ok=True)
    d.to_csv(Path(sys.argv[1]) / "wp6_f4_fn_lines.csv", index=False)
    print(d[["n_lines", "line_at_fn", "line_at_fuh", "f_n_in_sweep", "f_uh_in_sweep"]].describe().T.to_string())
    print("both lines present", int((d.line_at_fn & d.line_at_fuh).sum()), "fN only", int((d.line_at_fn & ~d.line_at_fuh).sum()),
          "fUH only", int((~d.line_at_fn & d.line_at_fuh).sum()), "neither", int((~d.line_at_fn & ~d.line_at_fuh).sum()))


if __name__ == "__main__":
    main()
