"""Layer: scripts
WP: WP6
Claims: C2
Status: exploratory
Requirements: SCI-01

Does our forward model and our field-aware O inversion agree with PHaRLAP for a known profile?

Exploratory, not strict, not citable.  Reads the files of ``scripts/matlab/wif_pharlap_ox.m`` (PHaRLAP ``raytrace_3d`` through a known alpha-Chapman layer
in the IGRF-2020 field, O and X, round-trip group range at the launch height at the spacecraft).  Three things are reported:

1. **Forward model.**  ``forward_range_profile_m`` (O and X, with the field of the profile file) against half the PHaRLAP round-trip group range, by
   ``Y = f_H / f`` at the PHaRLAP reflection height.
2. **Inversion of the PHaRLAP O trace.**  The trace (range = half the round-trip group range) goes through ``MagnetoionicLaminationRetrieval`` with
   the same field and the true plasma frequency at the spacecraft, and through the field-free ``LaminationRetrieval``.  Each retrieved level is compared
   with the true height of its density.  No noise.
3. **Cross-mode.**  The X trace the O-only profile predicts, against the PHaRLAP X trace (:func:`tss.l4_retrieval.cross_mode.cross_mode_check`).

``python scripts/wif_pharlap_check.py --rays R.csv --profile P.csv [--sat-km 1400]``
"""

from __future__ import annotations

import argparse
import csv
import warnings
from pathlib import Path

import numpy as np


def read(path: Path) -> tuple[list[str], np.ndarray]:
    rows = list(csv.reader(open(path)))
    return rows[0], np.array([[float(x) for x in r] for r in rows[1:]])


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--rays", required=True, type=Path)
    ap.add_argument("--profile", required=True, type=Path)
    ap.add_argument("--sat-km", type=float, default=1400.0)
    a = ap.parse_args()
    warnings.filterwarnings("ignore")
    from tss.constants import plasma_frequency
    from tss.interfaces import Ionogram, PlatformState
    from tss.l4_retrieval import LaminationRetrieval, MagnetoionicLaminationRetrieval
    from tss.l4_retrieval import whole_fit as wf
    from tss.l4_retrieval.cross_mode import cross_mode_check

    _, prof = read(a.profile)
    _, rays = read(a.rays)
    alt = prof[:, 0] * 1e3
    ne = prof[:, 1]
    b = prof[:, 2:5]
    bm = np.linalg.norm(b, axis=1)
    fh = 1.602176634e-19 * bm / (2 * np.pi * 9.1093837015e-31)
    th = np.arccos(np.abs(b[:, 2]) / bm)
    h_sat = a.sat_km * 1e3

    def fld(h):
        h = np.asarray(h, float)
        return np.interp(h, alt, fh), np.interp(h, alt, th)

    def ne_of_h(h):
        return np.interp(h, alt, ne)

    ipk = int(np.argmax(ne))
    hm = float(alt[ipk])
    print(f"profile: peak {hm / 1e3:.0f} km, foF2 {float(plasma_frequency(ne[ipk])) / 1e6:.2f} MHz, f_N at {a.sat_km:.0f} km "
          f"{float(plasma_frequency(float(ne_of_h(h_sat)))) / 1e6:.2f} MHz, f_H there {float(fh[np.argmin(abs(alt - h_sat))]) / 1e6:.2f} MHz")
    cols = {}
    for mode_val, mode in ((1, "O"), (-1, "X")):
        s = rays[rays[:, 0] == mode_val]
        f = s[:, 1] * 1e6
        ours = wf.forward_range_profile_m(f, mode, ne_of_h, hm, h_sat, fld) / 1e3
        ph = s[:, 8] / 2.0
        y = s[:, 5]
        d = ph - ours
        print(f"\nForward model, {mode} mode: PHaRLAP (half the round-trip group range) minus ours, km")
        for lo, hi in ((0.0, 0.3), (0.3, 0.4), (0.4, 0.5), (0.5, 0.7), (0.7, 1.0), (1.0, 9.0)):
            m = (y >= lo) & (y < hi) & np.isfinite(d)
            if m.any():
                print(f"  Y in [{lo:.1f},{hi:.1f}): n {int(m.sum()):2d}  median {np.median(d[m]):+6.2f}  max |diff| {np.max(np.abs(d[m])):5.2f}  "
                      f"relative {100 * np.max(np.abs(d[m] / ours[m])):.2f} %")
        cols[mode] = (f, ph * 1e3)
    f_o, r_o = cols["O"]
    f_x, r_x = cols["X"]
    f_all = np.union1d(f_o, f_x)
    vr = np.full((f_all.size, 2), np.nan)
    vr[np.searchsorted(f_all, f_o), 0] = r_o
    vr[np.searchsorted(f_all, f_x), 1] = r_x
    fs = float(plasma_frequency(float(ne_of_h(h_sat))))
    flags = {"range_sigma_m": np.full(f_all.size, 1.0), "tracker": {"priors": {"f_n_hz": fs}}}
    ion = Ionogram(freq_hz=f_all, virtual_range_m=vr, snr_db=np.full(vr.shape, np.nan), modes=("O", "X"), flags=flags)
    ion_o = Ionogram(freq_hz=f_all, virtual_range_m=vr[:, :1], snr_db=np.full((f_all.size, 1), np.nan), modes=("O",), flags=flags)
    plat = PlatformState(alt_m=h_sat, lat_deg=45.0, lon_deg=0.0, epoch="2026-03-21T12:00:00Z")
    print("\nInversion of the PHaRLAP O trace (no noise), retrieved height minus the true height of the density, km")
    for name, ret in (("magnetoionic lamination with the field", MagnetoionicLaminationRetrieval(field=fld)),
                      ("field-free lamination", LaminationRetrieval(magnetoionic=False))):
        p = ret.invert(ion_o, plat)
        al = np.asarray(p.alt_m, float)
        nl = np.asarray(p.ne, float)
        ok = np.isfinite(al) & np.isfinite(nl) & (nl > 0)
        h_true = np.interp(nl[ok], ne[ipk:][::-1], alt[ipk:][::-1])
        e = (al[ok] - h_true) / 1e3
        f_lvl = np.asarray(plasma_frequency(nl[ok])) / 1e6
        print(f"  {name}: {int(ok.sum())} levels, median {np.median(e):+.2f}, median |err| {np.median(np.abs(e)):.2f}, max |err| {np.max(np.abs(e)):.2f}; "
              f"levels with f_N below 1.5 f_N,sat: {np.round(e[f_lvl < 1.5 * fs / 1e6][:6], 1).tolist()}")
        if "magneto" in name:
            cm = cross_mode_check(ion, p, plat, fld)
            print(f"  cross-mode check on this profile (X from PHaRLAP): {cm.verdict}, n {cm.n_compared}, median {cm.median_abs_km:.2f} km, p90 {cm.p90_abs_km:.2f} km")


if __name__ == "__main__":
    main()
