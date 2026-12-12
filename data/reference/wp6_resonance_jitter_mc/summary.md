# wp6_mc

WP6 Phase 1b: the full-chain Monte Carlo of the height sigma and the route-two consequence

Status: **implemented**.  Work packages: WP6.  Claims: C2.  Requirements: SCI-18.

1200 chain runs (0 failed): 6 Chapman profiles, clutter off, on, 100 noise seeds each (seeds 101 to 200), 18.0 min wall on 18 workers.

## (A) The spread of the retrieved height over the draws, against the range term of the model

Height at 12 plasma frequencies spanning the levels most draws reach.  Ratio is the empirical spread over the model sigma (median over the levels); within 20 % is the share of levels.  The models: `calibrated` is the one `with_uncertainty` reports (the tracker's sigma times the calibration table, with the lag-1 band); `no band` the same without the band; `tracker` the tracker's sigma as it is.

| Profile | Clutter | Draws | Empirical spread, median (m) | Calibrated model (m) | Ratio | Within 20 % | No band: ratio | Tracker: ratio | Start error, mean over draws (steps) | Start error, spread over draws (steps) | Error repeated in every draw, rms (m) | Error that changes between draws, rms (m) | Total error, rms (m) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| mid_day_max | off | 100 | 106 | 84 | 1.33 | 8 % | 1.33 | 2.06 | -0.19 | 0.11 | 479 | 163 | 506 |
| mid_day_max | on | 100 | 490 | 175 | 2.66 | 0 % | 2.66 | 9.47 | 0.32 | 0.00 | 1095 | 458 | 1186 |
| mid_day_min | off | 100 | 38 | 106 | 0.34 | 9 % | 0.34 | 0.49 | -0.46 | 0.00 | 1124 | 63 | 1126 |
| mid_day_min | on | 100 | 1095 | 706 | 1.53 | 9 % | 1.53 | 14.48 | 0.05 | 0.00 | 1983 | 1226 | 2328 |
| mid_night_min | off | 100 | 838 | 359 | 2.57 | 8 % | 2.57 | 10.13 | -0.52 | 0.12 | 3736 | 1009 | 3869 |
| mid_night_min | on | 100 | 439 | 284 | 1.75 | 9 % | 1.75 | 5.01 | 0.00 | 0.00 | 568 | 492 | 750 |
| eq_evening_max | off | 100 | 783 | 447 | 1.72 | 25 % | 1.72 | 17.42 | -0.49 | 0.16 | 5457 | 812 | 5516 |
| eq_evening_max | on | 100 | 898 | 358 | 3.02 | 0 % | 3.02 | 27.58 | 0.03 | 0.00 | 677 | 2189 | 2272 |
| high_night | off | 100 | 827 | 338 | 2.65 | 8 % | 2.65 | 8.48 | 0.37 | 0.16 | 2786 | 968 | 2947 |
| high_night | on | 100 | 17 | 84 | 0.21 | 9 % | 0.21 | 0.17 | -0.09 | 0.00 | 1345 | 352 | 1389 |
| smoke | off | 100 | 455 | 349 | 1.30 | 33 % | 1.30 | 5.55 | -0.15 | 0.12 | 708 | 585 | 917 |
| smoke | on | 100 | 1876 | 920 | 1.97 | 18 % | 1.97 | 21.53 | 0.37 | 0.00 | 1488 | 1743 | 2285 |

## (B) What it means for route two

Sigma of the height of a reflection level at the calibrated range sigma (507 m per sounding: the tracker's typical 435 m times the clean scale 1.16), the median over a Chapman profile's levels, then the median over the six profiles (range in brackets).  `vertical drift error` is sqrt(2) sigma_z / dt for two independent passes dt apart.  Start: `true` exact; `0.5%` a normal of 0.5 % of f0; `uniform_bound` the tracker's half-step bound as a uniform distribution; `half_step_sigma` that bound as one normal sigma; the last two cut off at the first sounding, by quadrature.

| Start | Range band (lag-1) | sigma_z (m), median of profiles | range | sigma_w at 1.0 min (m/s) | sigma_w at 2.0 min (m/s) | sigma_w at 4.4 min (m/s) | sigma_w at 8.7 min (m/s) |
|---|---|---|---|---|---|---|---|
| true | none | 76 | 50 to 88 | 1.79 | 0.90 | 0.41 | 0.21 |
| true | none | 76 | 50 to 88 | 1.79 | 0.90 | 0.41 | 0.21 |
| 0.5% | none | 140 | 82 to 606 | 3.31 | 1.65 | 0.75 | 0.38 |
| 0.5% | none | 140 | 82 to 606 | 3.31 | 1.65 | 0.75 | 0.38 |
| uniform_bound | none | 192 | 89 to 1698 | 4.52 | 2.26 | 1.03 | 0.52 |
| uniform_bound | none | 192 | 89 to 1698 | 4.52 | 2.26 | 1.03 | 0.52 |
| half_step_sigma | none | 239 | 95 to 2284 | 5.64 | 2.82 | 1.28 | 0.65 |
| half_step_sigma | none | 239 | 95 to 2284 | 5.64 | 2.82 | 1.28 | 0.65 |

---

Run 2026-12-11T16:05:04+00:00.  Provenance is in `manifest.json` next to this file.  Rerunning `tss study wp6_mc` from the same commit and the same configuration reproduces it.
