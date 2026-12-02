# wp6_mc

WP6 Phase 1b: the full-chain Monte Carlo of the height sigma and the route-two consequence

Status: **implemented**.  Work packages: WP6.  Claims: C2.  Requirements: SCI-18.

1200 chain runs (0 failed): 6 Chapman profiles, clutter off, on, 100 noise seeds each (seeds 101 to 200), 17.8 min wall on 17 workers.

## (A) The spread of the retrieved height over the draws, against the range term of the model

Height at 12 plasma frequencies spanning the levels most draws reach.  Ratio is the empirical spread over the model sigma (median over the levels); within 20 % is the share of levels.  The models: `calibrated` is the one `with_uncertainty` reports (the tracker's sigma times the calibration table, with the lag-1 band); `no band` the same without the band; `tracker` the tracker's sigma as it is.

| Profile | Clutter | Draws | Empirical spread, median (m) | Calibrated model (m) | Ratio | Within 20 % | No band: ratio | Tracker: ratio | Start error, mean over draws (steps) | Start error, spread over draws (steps) | Error repeated in every draw, rms (m) | Error that changes between draws, rms (m) | Total error, rms (m) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| mid_day_max | off | 100 | 3630 | 291 | 12.75 | 0 % | 16.74 | 65.67 | -7.58 | 51.80 | 847 | 4610 | 4664 |
| mid_day_max | on | 100 | 631 | 578 | 1.10 | 73 % | 1.58 | 12.17 | 0.32 | 0.00 | 2680 | 613 | 2749 |
| mid_day_min | off | 100 | 41 | 579 | 0.07 | 0 % | 0.11 | 0.55 | -0.46 | 0.00 | 2256 | 56 | 2256 |
| mid_day_min | on | 100 | 1115 | 1305 | 0.87 | 55 % | 1.24 | 14.79 | 0.05 | 0.00 | 3790 | 1220 | 3979 |
| mid_night_min | off | 100 | 536 | 768 | 0.81 | 25 % | 1.04 | 7.01 | -0.52 | 0.05 | 2733 | 611 | 2800 |
| mid_night_min | on | 100 | 792 | 733 | 1.08 | 18 % | 1.35 | 9.03 | 0.00 | 0.00 | 2794 | 877 | 2927 |
| eq_evening_max | off | 100 | 658 | 609 | 1.07 | 17 % | 1.15 | 14.74 | -0.48 | 0.07 | 5837 | 632 | 5871 |
| eq_evening_max | on | 100 | 780 | 606 | 1.27 | 27 % | 1.27 | 26.55 | 0.03 | 0.00 | 1119 | 1325 | 1729 |
| high_night | off | 100 | 4562 | 610 | 7.49 | 0 % | 11.09 | 45.19 | -0.33 | 7.17 | 3523 | 5173 | 6237 |
| high_night | on | 100 | 34 | 650 | 0.06 | 9 % | 0.08 | 0.33 | -0.09 | 0.00 | 1494 | 281 | 1520 |
| smoke | off | 100 | 433 | 496 | 1.00 | 42 % | 1.14 | 5.94 | -0.14 | 0.05 | 1785 | 575 | 1874 |
| smoke | on | 100 | 1766 | 1484 | 1.14 | 27 % | 1.57 | 20.57 | 0.37 | 0.00 | 2400 | 1703 | 2938 |

## (B) What it means for route two

Sigma of the height of a reflection level at the calibrated range sigma (2241 m per sounding: the tracker's typical 435 m times the clean scale 5.15), the median over a Chapman profile's levels, then the median over the six profiles (range in brackets).  `vertical drift error` is sqrt(2) sigma_z / dt for two independent passes dt apart.  Start: `true` exact; `0.5%` a normal of 0.5 % of f0; `uniform_bound` the tracker's half-step bound as a uniform distribution; `half_step_sigma` that bound as one normal sigma; the last two cut off at the first sounding, by quadrature.

| Start | Range band (lag-1) | sigma_z (m), median of profiles | range | sigma_w at 1.0 min (m/s) | sigma_w at 2.0 min (m/s) | sigma_w at 4.4 min (m/s) | sigma_w at 8.7 min (m/s) |
|---|---|---|---|---|---|---|---|
| true | none | 336 | 221 to 389 | 7.92 | 3.96 | 1.80 | 0.91 |
| true | rho = 0.47 | 490 | 285 to 586 | 11.54 | 5.77 | 2.62 | 1.33 |
| 0.5% | none | 370 | 262 to 679 | 8.71 | 4.36 | 1.98 | 1.00 |
| 0.5% | rho = 0.47 | 545 | 331 to 764 | 12.84 | 6.42 | 2.92 | 1.48 |
| uniform_bound | none | 381 | 261 to 1726 | 8.98 | 4.49 | 2.04 | 1.03 |
| uniform_bound | rho = 0.47 | 552 | 330 to 1761 | 13.00 | 6.50 | 2.95 | 1.49 |
| half_step_sigma | none | 408 | 279 to 2304 | 9.61 | 4.81 | 2.18 | 1.10 |
| half_step_sigma | rho = 0.47 | 554 | 341 to 2331 | 13.07 | 6.53 | 2.97 | 1.50 |

---

Run 2026-12-02T15:16:11+00:00.  Provenance is in `manifest.json` next to this file.  Rerunning `tss study wp6_mc` from the same commit and the same configuration reproduces it.
