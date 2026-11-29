# route_one_multifreq

Route one on one facet at several frequencies: drift and tilt error by enhancement

Status: **implemented**.  Work packages: WP5.  Claims: C3.  Requirements: SCI-15.

Route one on one facet at 3 frequencies; plasma frequency at the spacecraft 1.5 MHz, facets where the background is 2.5 and 4 MHz.  Error of one frequency 7 m/s without fading and 32.1 m/s with fading at tau_c 0.5 s.

| enhancement | band f/f_Nf | g lowest / highest | factor in drift | factor in tilt term | drift error, none (m/s) | drift error, fading (m/s) | tilt, none (deg) | tilt, fading (deg) |
|---|---|---|---|---|---|---|---|---|
| 10% | 1.02 to 1.04 | 0.21 to 0.24 / 0.31 to 0.35 | 3.9 to 4.0 | 13.3 to 14.9 | 28 | 126 to 129 | 0.70 to 0.79 | 3.23 to 3.61 |
| 20% | 1.02 to 1.09 | 0.21 to 0.24 / 0.42 to 0.48 | 2.2 to 2.3 | 6.0 to 6.6 | 16 | 72 to 74 | 0.32 to 0.35 | 1.46 to 1.60 |
| 40% | 1.02 to 1.18 | 0.21 to 0.24 / 0.56 to 0.61 | 1.7 to 1.8 | 3.7 to 4.0 | 12 | 55 to 57 | 0.20 to 0.21 | 0.91 to 0.98 |
| 70% | 1.02 to 1.30 | 0.21 to 0.24 / 0.67 to 0.72 | 1.5 to 1.6 | 2.9 to 3.0 | 11 | 49 to 51 | 0.15 to 0.16 | 0.70 to 0.73 |

A screening calculation from the bias law; the forward model has not been run at several frequencies on one facet.  The error of one frequency assumes the sample clock and both chains share one reference (decision (hh), a Rev H item).

---

Run 2026-11-29T20:51:15+00:00.  Provenance is in `manifest.json` next to this file.  Rerunning `tss study route_one_multifreq` from the same commit and the same configuration reproduces it.
