# wp6_mc

WP6 Phase 1b: the full-chain Monte Carlo of the height sigma and the route-two consequence

Status: **implemented**.  Work packages: WP6.  Claims: C2.  Requirements: SCI-18.

1200 chain runs (0 failed): 6 Chapman profiles, clutter off, on, 100 noise seeds each (seeds 101 to 200), 20.5 min wall on 18 workers.

## (A) The spread of the retrieved height over the draws, against the range term of the model

Height at 12 plasma frequencies spanning the levels most draws reach.  Ratio is the empirical spread over the model sigma (median over the levels); within 20 % is the share of levels.  The models: `calibrated` is the one `with_uncertainty` reports (the tracker's sigma times the calibration table, with the lag-1 band); `no band` the same without the band; `tracker` the tracker's sigma as it is.

| Profile | Clutter | Draws | Empirical spread, median (m) | Calibrated model (m) | Ratio | Within 20 % | No band: ratio | Tracker: ratio | Start error, mean over draws (steps) | Start error, spread over draws (steps) | Error repeated in every draw, rms (m) | Error that changes between draws, rms (m) | Total error, rms (m) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| mid_day_max | off | 100 | 96 | 110 | 0.99 | 83 % | 0.99 | 1.88 | -0.19 | 0.11 | 325 | 163 | 363 |
| mid_day_max | on | 100 | 513 | 191 | 2.54 | 0 % | 2.54 | 10.11 | 0.32 | 0.00 | 1080 | 494 | 1186 |
| mid_day_min | off | 100 | 39 | 112 | 0.32 | 0 % | 0.32 | 0.50 | -0.46 | 0.00 | 1077 | 62 | 1079 |
| mid_day_min | on | 100 | 1301 | 799 | 1.64 | 18 % | 1.64 | 16.03 | 0.05 | 0.00 | 1260 | 1433 | 1903 |
| mid_night_min | off | 100 | 238 | 3277 | 0.07 | 0 % | 0.07 | 2.82 | -0.51 | 0.00 | 5192 | 274 | 5199 |
| mid_night_min | on | 100 | 383 | 428 | 0.96 | 91 % | 0.96 | 4.24 | 0.00 | 0.00 | 340 | 404 | 526 |
| eq_evening_max | off | 100 | 1396 | 837 | 1.49 | 8 % | 1.49 | 38.23 | -0.49 | 0.16 | 1649 | 1487 | 2216 |
| eq_evening_max | on | 100 | 916 | 359 | 2.47 | 0 % | 2.47 | 27.57 | 0.03 | 0.00 | 800 | 1501 | 1691 |
| high_night | off | 100 | 1069 | 754 | 1.42 | 0 % | 1.42 | 10.49 | 0.33 | 0.28 | 2080 | 1291 | 2445 |
| high_night | on | 100 | 18 | 101 | 0.19 | 0 % | 0.19 | 0.17 | -0.09 | 0.00 | 824 | 219 | 852 |
| smoke | off | 100 | 135 | 181 | 0.68 | 17 % | 0.68 | 1.75 | -0.15 | 0.12 | 425 | 251 | 493 |
| smoke | on | 100 | 2164 | 957 | 2.23 | 18 % | 2.23 | 24.99 | 0.37 | 0.00 | 1908 | 2182 | 2890 |

## (B) What it means for route two

Sigma of the height of a reflection level at the calibrated range sigma (587 m per sounding: the tracker's typical 435 m times the clean scale 1.35), the median over a Chapman profile's levels, then the median over the six profiles (range in brackets).  `vertical drift error` is sqrt(2) sigma_z / dt for two independent passes dt apart.  Start: `true` exact; `0.5%` a normal of 0.5 % of f0; `uniform_bound` the tracker's half-step bound as a uniform distribution; `half_step_sigma` that bound as one normal sigma; the last two cut off at the first sounding, by quadrature.

| Start | Range band (lag-1) | sigma_z (m), median of profiles | range | sigma_w at 1.0 min (m/s) | sigma_w at 2.0 min (m/s) | sigma_w at 4.4 min (m/s) | sigma_w at 8.7 min (m/s) |
|---|---|---|---|---|---|---|---|
| true | none | 89 | 58 to 102 | 2.11 | 1.05 | 0.48 | 0.24 |
| true | none | 89 | 58 to 102 | 2.11 | 1.05 | 0.48 | 0.24 |
| 0.5% | none | 110 | 95 to 538 | 2.60 | 1.30 | 0.59 | 0.30 |
| 0.5% | none | 110 | 95 to 538 | 2.60 | 1.30 | 0.59 | 0.30 |
| uniform_bound | none | 126 | 84 to 1290 | 2.96 | 1.48 | 0.67 | 0.34 |
| uniform_bound | none | 126 | 84 to 1290 | 2.96 | 1.48 | 0.67 | 0.34 |
| half_step_sigma | none | 172 | 102 to 1966 | 4.04 | 2.02 | 0.92 | 0.46 |
| half_step_sigma | none | 172 | 102 to 1966 | 4.04 | 2.02 | 0.92 | 0.46 |

---

Run 2026-12-26T01:58:27+00:00.  Provenance is in `manifest.json` next to this file.  Rerunning `tss study wp6_mc` from the same commit and the same configuration reproduces it.
