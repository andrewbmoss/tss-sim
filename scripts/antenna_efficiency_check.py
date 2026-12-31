"""Size what holding the legacy antenna efficiency at its 1 MHz value does (31 December 2026).

Layer:        script
WP:           WP8
Claims:       C1
Status:       implemented
Requirements: INS-10

The inherited link budget (``tss.l2_instrument.linkbudget.Antenna``) interpolates two reference points in log
frequency and holds the end values outside them, so it gives -11.76 dB below 1 MHz.  This prints, at the band
edge geometry of the WP12 bracket, the SNR with that table, with the table extrapolated along its line (what
MATLAB ``interp1`` with ``'extrap'`` gave) and with the short dipole physical model of 5, 10, 20 and 40 m, which
is what the baseline instrument and the WP7 and WP12 studies use.  Nothing is written and no pin is touched.

    python scripts/antenna_efficiency_check.py
"""

from __future__ import annotations

import numpy as np

from tss.l2_instrument import linkbudget as lb
from tss.l2_instrument.antenna import ShortDipole
from tss.studies.sky_noise_bracket import REFERENCE_GEOMETRY as G


class ExtrapolatedAntenna(lb.Antenna):
    """The legacy table continued along its own line outside the two reference points."""

    def efficiency_db(self, f_mhz):
        x = np.log10(np.asarray(f_mhz, dtype=float))
        x0 = np.log10(np.asarray(self.eff_ref_mhz, dtype=float))
        y0 = np.asarray(self.eff_ref_db, dtype=float)
        return y0[0] + (y0[1] - y0[0]) / (x0[1] - x0[0]) * (x - x0[0])


def snr_db(antenna, f_mhz: float, t_sky_k: float) -> float:
    profile = lb.IonosphereProfile(nmf2=G["nmf2_m3"], hmf2=G["hmf2_m"], plasma_scale_height=G["plasma_scale_height_m"])
    f_hz = f_mhz * 1.0e6
    h = lb.reflection_height(f_hz, profile, G["h_sat_m"])
    if h is None or h == "evanescent":
        return float("nan")
    cfg = lb.SounderConfig(h_sat=G["h_sat_m"], true_range=G["h_sat_m"] - float(h), tx_power=G["tx_power_w"],
                           tx_antenna=antenna, rx_antenna=antenna, ionosphere=profile,
                           sky_temperature_override_k=t_sky_k)
    return float(lb.link_budget(f_hz, cfg).snr_db)


def main() -> None:
    freqs = (0.33, 0.5, 0.7, 1.0)
    cases = {"held": lb.Antenna(), "extrapolated": ExtrapolatedAntenna(),
             **{f"dipole {n} m": ShortDipole(float(n)) for n in (5, 10, 20, 40)}}
    print("efficiency of each antenna, dB, at", freqs, "MHz")
    for name, ant in cases.items():
        print(f"  {name:14s}", np.round(np.asarray(ant.efficiency_db(np.array(freqs))), 2))
    for t_sky in (1.0e7, 4.0e7):
        print(f"SNR in dB, sky {t_sky:.0e} K, {G['h_sat_m'] / 1e3:.0f} km, {G['tx_power_w']} W")
        for name, ant in cases.items():
            print(f"  {name:14s}", [round(snr_db(ant, f, t_sky), 1) for f in freqs])


if __name__ == "__main__":
    main()
