# wp6_mc

WP6 Phase 1b: the full-chain Monte Carlo of the height sigma and the route-two consequence

Status: **implemented**.  Work packages: WP6.  Claims: C2.  Requirements: SCI-18.

1200 chain runs (0 failed): 6 Chapman profiles, clutter off, on, 100 noise seeds each (seeds 101 to 200), 18.2 min wall on 18 workers.

## (A) The spread of the retrieved height over the draws, against the range term of the model

Height at 12 plasma frequencies spanning the levels most draws reach.  Ratio is the empirical spread over the model sigma (median over the levels); within 20 % is the share of levels.  The models: `calibrated` is the one `with_uncertainty` reports (the tracker's sigma times the calibration table, with the lag-1 band); `no band` the same without the band; `tracker` the tracker's sigma as it is.

| Profile | Clutter | Draws | Empirical spread, median (m) | Calibrated model (m) | Ratio | Within 20 % | No band: ratio | Tracker: ratio | Start error, mean over draws (steps) | Start error, spread over draws (steps) | Error repeated in every draw, rms (m) | Error that changes between draws, rms (m) | Total error, rms (m) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| mid_day_max | off | 100 | 108 | 86 | 1.31 | 17 % | 1.31 | 2.12 | -0.19 | 0.11 | 479 | 163 | 506 |
| mid_day_max | on | 100 | 484 | 197 | 2.40 | 0 % | 2.40 | 9.59 | 0.32 | 0.00 | 1071 | 467 | 1168 |
| mid_day_min | off | 100 | 38 | 114 | 0.31 | 9 % | 0.31 | 0.49 | -0.46 | 0.00 | 1124 | 63 | 1126 |
| mid_day_min | on | 100 | 1239 | 774 | 1.50 | 9 % | 1.50 | 15.21 | 0.05 | 0.00 | 1792 | 1358 | 2244 |
| mid_night_min | off | 100 | 263 | 3477 | 0.07 | 0 % | 0.07 | 3.43 | -0.51 | 0.00 | 6378 | 539 | 6399 |
| mid_night_min | on | 100 | 242 | 338 | 0.76 | 27 % | 0.76 | 2.86 | 0.00 | 0.00 | 602 | 257 | 654 |
| eq_evening_max | off | 100 | 1173 | 1099 | 0.92 | 67 % | 0.92 | 30.92 | -0.49 | 0.16 | 1376 | 1262 | 1863 |
| eq_evening_max | on | 100 | 856 | 532 | 1.79 | 0 % | 1.79 | 27.57 | 0.03 | 0.00 | 478 | 1697 | 1750 |
| high_night | off | 100 | 1240 | 543 | 2.49 | 0 % | 2.49 | 12.68 | 0.33 | 0.28 | 2577 | 1450 | 2953 |
| high_night | on | 100 | 17 | 97 | 0.19 | 0 % | 0.19 | 0.17 | -0.09 | 0.00 | 1345 | 351 | 1390 |
| smoke | off | 100 | 149 | 147 | 0.90 | 75 % | 0.90 | 1.88 | -0.15 | 0.12 | 490 | 251 | 550 |
| smoke | on | 100 | 2136 | 943 | 2.28 | 18 % | 2.28 | 25.77 | 0.37 | 0.00 | 1868 | 2168 | 2853 |

## (B) What it means for route two

Sigma of the height of a reflection level at the calibrated range sigma (599 m per sounding: the tracker's typical 435 m times the clean scale 1.38), the median over a Chapman profile's levels, then the median over the six profiles (range in brackets).  `vertical drift error` is sqrt(2) sigma_z / dt for two independent passes dt apart.  Start: `true` exact; `0.5%` a normal of 0.5 % of f0; `uniform_bound` the tracker's half-step bound as a uniform distribution; `half_step_sigma` that bound as one normal sigma; the last two cut off at the first sounding, by quadrature.

| Start | Range band (lag-1) | sigma_z (m), median of profiles | range | sigma_w at 1.0 min (m/s) | sigma_w at 2.0 min (m/s) | sigma_w at 4.4 min (m/s) | sigma_w at 8.7 min (m/s) |
|---|---|---|---|---|---|---|---|
| true | none | 90 | 59 to 104 | 2.12 | 1.06 | 0.48 | 0.24 |
| true | none | 90 | 59 to 104 | 2.12 | 1.06 | 0.48 | 0.24 |
| 0.5% | none | 148 | 96 to 607 | 3.49 | 1.74 | 0.79 | 0.40 |
| 0.5% | none | 148 | 96 to 607 | 3.49 | 1.74 | 0.79 | 0.40 |
| uniform_bound | none | 195 | 103 to 1699 | 4.59 | 2.30 | 1.04 | 0.53 |
| uniform_bound | none | 195 | 103 to 1699 | 4.59 | 2.30 | 1.04 | 0.53 |
| half_step_sigma | none | 242 | 108 to 2284 | 5.70 | 2.85 | 1.30 | 0.66 |
| half_step_sigma | none | 242 | 108 to 2284 | 5.70 | 2.85 | 1.30 | 0.66 |

---

Run 2026-12-17T06:16:09+00:00.  Provenance is in `manifest.json` next to this file.  Rerunning `tss study wp6_mc` from the same commit and the same configuration reproduces it.
