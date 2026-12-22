"""F4: ionogram images of the passes that find nothing, with TOPIST's O trace (red) and the tracked O (white) and X (cyan).
Exploratory; ``--variant`` picks the tracker options (``xo_bridge`` by default)."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import matplotlib
import numpy as np

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

sys.path.insert(0, str(Path(__file__).parent))


def main() -> None:
    import pandas as pd

    from tss.data import cache, isis_os2
    from tss.data import spdf_topist as tp
    from tss.l3_signal import tracker as trk
    from tss.l3_signal.isis_tracking import ISIS_SETTINGS, columns_from_ionogram, track_ionogram
    from tss.studies import wp6_scaled_f2 as sf
    from wp6_f4_diagnose import VARIANTS, _pass_list

    ap = argparse.ArgumentParser()
    ap.add_argument("--passes", required=True, help="the passes csv of wp6_f4_diagnose")
    ap.add_argument("--variant", default="xo_bridge")
    ap.add_argument("--out", required=True)
    ap.add_argument("--max-found", type=float, default=0.03)
    a = ap.parse_args()
    d = pd.read_csv(a.passes)
    d = d[d.variant == a.variant]
    names = set(d[d.found_o_1cell <= a.max_found].file)
    jobs = [(t, o) for t, o in _pass_list(cache.source_dir("spdf_topist") / "os2") if Path(t).name in names]
    s = trk.settings_from(**{**ISIS_SETTINGS, **sf.TRACKER_SETTINGS})
    n = len(jobs)
    fig, axs = plt.subplots((n + 2) // 3, 3, figsize=(15, 4.2 * ((n + 2) // 3)))
    for ax, (t, o) in zip(axs.ravel(), jobs, strict=False):
        rec = tp.read_topist(t)
        ion = isis_os2.read_os2(o)
        spectra, cfars, _ = columns_from_ionogram(ion)
        fl = [float(c.noise_floor_db) for c in cfars]
        img = trk.column_image(spectra, fl, s.grid_m, s.max_range_m)
        freq = np.array([sp.centre_frequency_hz for sp in spectra]) / 1e6
        res = track_ionogram(ion, ion.dipole_field, **{**sf.TRACKER_SETTINGS, **VARIANTS[a.variant]})
        ax.imshow(img.T[:140], origin="lower", aspect="auto", extent=[0, len(freq), 0, 140 * s.grid_m / 1e3], vmin=0, vmax=30)
        ft, rt = rec.o_trace_mhz_km
        ax.plot(np.interp(ft, freq, np.arange(len(freq))), rt, "r.", ms=3)
        idx = np.arange(len(freq))
        ax.plot(idx, res.range_m[:, 0] / 1e3, "w.", ms=2)
        ax.plot(idx, res.range_m[:, 1] / 1e3, ".", color="cyan", ms=2)
        tick = np.arange(0, len(freq), 25)
        ax.set_xticks(tick)
        ax.set_xticklabels([f"{freq[i]:.1f}" for i in tick], fontsize=6)
        ax.set_title(f"{Path(t).name[:14]} fN {rec.f_n_mhz:.2f} prior {res.info['priors']['f_n_hz']/1e6:.2f} {res.info['priors']['f_n_method']}", fontsize=8)
    Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    plt.tight_layout()
    plt.savefig(a.out, dpi=70)
    print(n)


if __name__ == "__main__":
    main()
