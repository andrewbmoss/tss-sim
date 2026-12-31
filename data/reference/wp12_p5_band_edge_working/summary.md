# wp12_band_edge_working

Band-edge sky dominance and C1 verdict at the working sky bracket, with the P1 bracket beside it

Status: **implemented**.  Work packages: WP12.  Claims: C1.  Requirements: INS-01a, INS-01b, SCI-20.

WORKING BRACKET: the coordinator session's choice of 30 December 2026, not Andrew's decision.  The P1 bracket is kept beside it in every row.

Band edge 0.33 MHz.  Working bracket 1.1e+07 to 3.3e+07 K, most likely 1.45e+07 K; P1 bracket 1e+07 to 4e+07 K; Cane polar 2.57e+07 K; Franklin and MacLean continued 4.37e+07 K.

Sky-dominance margin at 0.33 MHz (dB), 3 dB noise figure, by level:

| length (m) | eta (dB) | p1_low | wp12_working_low | wp12_working_central | fm_extrapolation_low | cane_polar | fm_extrapolation_high | wp12_working_high | p1_high | franklin_continued |
|---|---|---|---|---|---|---|---|---|---|---|
| 5 | -46.1 | -3.7 | -3.3 | -2.1 | -0.7 | +0.4 | +1.1 | +1.5 | +2.3 | +2.7 |
| 10 | -37.6 | +4.8 | +5.2 | +6.4 | +7.8 | +8.9 | +9.6 | +10.0 | +10.8 | +11.2 |
| 20 | -29.0 | +13.4 | +13.8 | +15.0 | +16.4 | +17.5 | +18.1 | +18.5 | +19.4 | +19.8 |
| 40 | -20.4 | +22.0 | +22.4 | +23.6 | +25.0 | +26.1 | +26.7 | +27.1 | +28.0 | +28.4 |

Level of each column (K): p1_low 1e+07, wp12_working_low 1.1e+07, wp12_working_central 1.45e+07, fm_extrapolation_low 2e+07, cane_polar 2.57e+07, fm_extrapolation_high 3e+07, wp12_working_high 3.3e+07, p1_high 4e+07, franklin_continued 4.37e+07.

Verdict at the band edge from the margin at the ends of each bracket:

| length (m) | working bracket | P1 bracket | receive penalty at the most likely level (dB) |
|---|---|---|---|
| 5 | conditional on the bracket | conditional on the bracket | 4.2 |
| 10 | closed | closed | 0.9 |
| 20 | closed | closed | 0.1 |
| 40 | closed | closed | 0.0 |

Lowest frequency at which the dipole clears sky dominance (flat sky, as P1 / along the chain curve), by level:

| length (m) | wp12_working_low | wp12_working_central | wp12_working_high | p1_low | p1_high |
|---|---|---|---|---|---|
| 5 | 0.42 MHz / 0.40 MHz | 0.39 MHz / 0.38 MHz | 0.33 MHz / 0.33 MHz | 0.44 MHz / 0.41 MHz | 0.33 MHz / 0.33 MHz |
| 10 | 0.33 MHz / 0.33 MHz | 0.33 MHz / 0.33 MHz | 0.33 MHz / 0.33 MHz | 0.33 MHz / 0.33 MHz | 0.33 MHz / 0.33 MHz |
| 20 | 0.33 MHz / 0.33 MHz | 0.33 MHz / 0.33 MHz | 0.33 MHz / 0.33 MHz | 0.33 MHz / 0.33 MHz | 0.33 MHz / 0.33 MHz |
| 40 | 0.33 MHz / 0.33 MHz | 0.33 MHz / 0.33 MHz | 0.33 MHz / 0.33 MHz | 0.33 MHz / 0.33 MHz | 0.33 MHz / 0.33 MHz |

Availability term of P3 (separate from the level): at 900 km, 80 degrees, an AKR-like event 10 dB above the working central floor in 0.33 to 0.6 MHz costs 0.04 to 0.16 % of soundings (lower bound).

Absolute SNR is for the reference geometry of sky_noise_bracket only.  Nothing in the default chain changes.

---

Run 2026-12-31T05:08:02+00:00.  Provenance is in `manifest.json` next to this file.  Rerunning `tss study wp12_band_edge_working` from the same commit and the same configuration reproduces it.
