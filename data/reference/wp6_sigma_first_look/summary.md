# wp6_uncertainty

WP6 Phase 1a: linear against Monte Carlo sigma of the retrieved heights, at L4 level

Status: **implemented**.  Work packages: WP6.  Claims: C2.  Requirements: SCI-18, INS-05.

L4-level Monte Carlo, 200 draws per setting (seed 20261201), range sigma 300 m per sounding (independent), starting-value rules frac:0.005, half_step.

The linear sigma of the height of each level, in metres, with the share of the variance that is the starting value, at the base setting (range sigma 300 m, rule `frac:0.005`).  Levels run from the lowest sounding frequency (nearest the spacecraft) to the highest (nearest the peak).  `sigma_z/sigma_R` is the range term over the range sigma.

| Case | Levels | f0 sigma (kHz) | Range term, median (min-max) | f0 term, median (min-max) | Total, median (min-max) | First / middle / last level, total | f0 share of variance, median | sigma_z/sigma_R, median |
|---|---|---|---|---|---|---|---|---|
| mid_day_max | 30 | 32.8 | 35 (14-36) | 162 (104-587) | 166 (110-587) | 587 / 162 / 110 | 0.95 | 0.12 |
| mid_day_min | 34 | 9.1 | 51 (20-55) | 27 (15-141) | 61 (49-142) | 142 / 60 / 49 | 0.21 | 0.17 |
| mid_night_min | 10 | 11.1 | 48 (21-53) | 12 (8-26) | 49 (33-53) | 33 / 50 / 53 | 0.06 | 0.16 |
| eq_evening_max | 6 | 55.3 | 30 (17-32) | 162 (115-366) | 165 (120-366) | 366 / 151 / 120 | 0.97 | 0.10 |
| high_night | 13 | 7.9 | 42 (12-50) | 602 (378-1041) | 603 (381-1042) | 1042 / 603 / 381 | 1.00 | 0.14 |
| smoke | 23 | 14.8 | 52 (30-54) | 95 (60-434) | 109 (78-435) | 435 / 109 / 78 | 0.76 | 0.17 |
| exp_theta_5 | 53 | 5.1 | 49 (9-55) | 300 (93-1452) | 304 (108-1452) | 1452 / 304 / 108 | 0.97 | 0.16 |
| exp_theta_10 | 53 | 5.1 | 50 (9-55) | 278 (86-1390) | 282 (102-1390) | 1390 / 282 / 102 | 0.97 | 0.17 |
| exp_theta_30 | 53 | 5.1 | 51 (16-56) | 166 (52-1104) | 174 (76-1104) | 1104 / 174 / 76 | 0.91 | 0.17 |
| exp_theta_50 | 53 | 5.1 | 55 (23-58) | 114 (37-1056) | 126 (69-1056) | 1056 / 126 / 69 | 0.81 | 0.18 |
| exp_theta_70 | 53 | 5.1 | 59 (28-60) | 91 (30-1044) | 108 (68-1044) | 1044 / 108 / 68 | 0.70 | 0.20 |
| exp_theta_90 | 53 | 5.1 | 61 (30-62) | 83 (28-1041) | 103 (68-1042) | 1042 / 103 / 68 | 0.65 | 0.20 |

Median over levels of the linear total sigma (m), by setting; the first row of each group is the Chapman cases (median over cases), the second the exponential cases.

| Range sigma (m) | f0 `frac:0.005` | f0 `half_step` | f0 `uniform` |
|---|---|---|---|
| Chapman, 100 | 129 | 295 | 171 |
| Chapman, 300 | 137 | 297 | 173 |
| Chapman, 1000 | 195 | 315 | 220 |
| exponential, 100 | 141 | 548 | 317 |
| exponential, 300 | 150 | 551 | 321 |
| exponential, 1000 | 229 | 577 | 365 |

Linear sigma against the Monte Carlo: the share of levels within 10 %, the worst ratio (Monte Carlo over linear) and the draws used.

| Case | Term | Setting | Levels within 10 % | Worst ratio | Draws used (rejected) | Failing levels (MHz) |
|---|---|---|---|---|---|---|
| mid_day_max | range | - | 100 % | 0.91 | 200 (0) | - |
| mid_day_max | f0 | frac:0.005 | 100 % | 1.04 | 195 (5) | - |
| mid_day_max | both | frac:0.005 | 100 % | 1.05 | 195 (5) | - |
| mid_day_max | f0 | half_step | 0 % | 0.77 | 165 (35) | 6.64, 6.79, 6.94, 7.09, 7.24, 7.39, ... (30 in all) |
| mid_day_max | both | half_step | 0 % | 0.77 | 165 (35) | 6.64, 6.79, 6.94, 7.09, 7.24, 7.39, ... (30 in all) |
| mid_day_min | range | - | 97 % | 0.88 | 200 (0) | 2.27 |
| mid_day_min | f0 | frac:0.005 | 100 % | 0.96 | 200 (0) | - |
| mid_day_min | both | frac:0.005 | 100 % | 0.90 | 200 (0) | - |
| mid_day_min | f0 | half_step | 0 % | 0.73 | 166 (34) | 1.87, 1.96, 2.06, 2.16, 2.27, 2.38, ... (34 in all) |
| mid_day_min | both | half_step | 0 % | 0.73 | 166 (34) | 1.87, 1.96, 2.06, 2.16, 2.27, 2.38, ... (34 in all) |
| mid_night_min | range | - | 100 % | 0.91 | 200 (0) | - |
| mid_night_min | f0 | frac:0.005 | 100 % | 0.99 | 200 (0) | - |
| mid_night_min | both | frac:0.005 | 100 % | 0.91 | 200 (0) | - |
| mid_night_min | f0 | half_step | 0 % | 0.79 | 168 (32) | 2.27, 2.38, 2.50, 2.63, 2.76, 2.89, ... (10 in all) |
| mid_night_min | both | half_step | 0 % | 0.79 | 168 (32) | 2.27, 2.38, 2.50, 2.63, 2.76, 2.89, ... (10 in all) |
| eq_evening_max | range | - | 100 % | 1.09 | 200 (0) | - |
| eq_evening_max | f0 | frac:0.005 | 0 % | 0.89 | 178 (22) | 11.14, 11.29, 11.44, 11.59, 11.74, 11.89 |
| eq_evening_max | both | frac:0.005 | 17 % | 0.89 | 178 (22) | 11.14, 11.29, 11.44, 11.59, 11.74 |
| eq_evening_max | f0 | half_step | 0 % | 0.78 | 165 (35) | 11.14, 11.29, 11.44, 11.59, 11.74, 11.89 |
| eq_evening_max | both | half_step | 0 % | 0.78 | 165 (35) | 11.14, 11.29, 11.44, 11.59, 11.74, 11.89 |
| high_night | range | - | 92 % | 0.90 | 200 (0) | 2.27 |
| high_night | f0 | frac:0.005 | 100 % | 1.00 | 200 (0) | - |
| high_night | both | frac:0.005 | 100 % | 1.00 | 200 (0) | - |
| high_night | f0 | half_step | 0 % | 0.73 | 174 (26) | 1.61, 1.69, 1.78, 1.87, 1.96, 2.06, ... (13 in all) |
| high_night | both | half_step | 0 % | 0.73 | 174 (26) | 1.61, 1.69, 1.78, 1.87, 1.96, 2.06, ... (13 in all) |
| smoke | range | - | 96 % | 1.11 | 200 (0) | 3.49 |
| smoke | f0 | frac:0.005 | 100 % | 1.02 | 200 (0) | - |
| smoke | both | frac:0.005 | 100 % | 0.91 | 200 (0) | - |
| smoke | f0 | half_step | 0 % | 0.75 | 162 (38) | 3.04, 3.19, 3.34, 3.49, 3.64, 3.79, ... (23 in all) |
| smoke | both | half_step | 0 % | 0.75 | 162 (38) | 3.04, 3.19, 3.34, 3.49, 3.64, 3.79, ... (23 in all) |
| exp_theta_5 | range | - | 98 % | 1.11 | 200 (0) | 4.10 |
| exp_theta_5 | f0 | frac:0.005 | 100 % | 0.99 | 200 (0) | - |
| exp_theta_5 | both | frac:0.005 | 100 % | 0.96 | 200 (0) | - |
| exp_theta_5 | f0 | half_step | 0 % | 0.82 | 177 (23) | 1.04, 1.08, 1.12, 1.17, 1.22, 1.27, ... (53 in all) |
| exp_theta_5 | both | half_step | 0 % | 0.82 | 177 (23) | 1.04, 1.08, 1.12, 1.17, 1.22, 1.27, ... (53 in all) |
| exp_theta_10 | range | - | 92 % | 0.88 | 200 (0) | 1.54, 2.28, 2.37, 7.69 |
| exp_theta_10 | f0 | frac:0.005 | 100 % | 0.98 | 200 (0) | - |
| exp_theta_10 | both | frac:0.005 | 100 % | 1.08 | 200 (0) | - |
| exp_theta_10 | f0 | half_step | 0 % | 0.76 | 166 (34) | 1.04, 1.08, 1.12, 1.17, 1.22, 1.27, ... (53 in all) |
| exp_theta_10 | both | half_step | 0 % | 0.76 | 166 (34) | 1.04, 1.08, 1.12, 1.17, 1.22, 1.27, ... (53 in all) |
| exp_theta_30 | range | - | 100 % | 1.09 | 200 (0) | - |
| exp_theta_30 | f0 | frac:0.005 | 100 % | 1.01 | 200 (0) | - |
| exp_theta_30 | both | frac:0.005 | 100 % | 1.04 | 200 (0) | - |
| exp_theta_30 | f0 | half_step | 0 % | 0.74 | 171 (29) | 1.04, 1.08, 1.12, 1.17, 1.22, 1.27, ... (53 in all) |
| exp_theta_30 | both | half_step | 0 % | 0.74 | 171 (29) | 1.04, 1.08, 1.12, 1.17, 1.22, 1.27, ... (53 in all) |
| exp_theta_50 | range | - | 91 % | 1.12 | 200 (0) | 2.19, 3.12, 3.24, 3.51, 5.19 |
| exp_theta_50 | f0 | frac:0.005 | 100 % | 1.10 | 200 (0) | - |
| exp_theta_50 | both | frac:0.005 | 68 % | 1.14 | 200 (0) | 1.04, 1.73, 1.80, 2.03, 2.11, 2.19, ... (17 in all) |
| exp_theta_50 | f0 | half_step | 0 % | 0.77 | 164 (36) | 1.04, 1.08, 1.12, 1.17, 1.22, 1.27, ... (53 in all) |
| exp_theta_50 | both | half_step | 0 % | 0.77 | 164 (36) | 1.04, 1.08, 1.12, 1.17, 1.22, 1.27, ... (53 in all) |
| exp_theta_70 | range | - | 92 % | 0.87 | 200 (0) | 1.12, 2.56, 4.62, 7.11 |
| exp_theta_70 | f0 | frac:0.005 | 100 % | 1.05 | 200 (0) | - |
| exp_theta_70 | both | frac:0.005 | 98 % | 0.87 | 200 (0) | 7.11 |
| exp_theta_70 | f0 | half_step | 0 % | 0.79 | 168 (32) | 1.04, 1.08, 1.12, 1.17, 1.22, 1.27, ... (53 in all) |
| exp_theta_70 | both | half_step | 0 % | 0.79 | 168 (32) | 1.04, 1.08, 1.12, 1.17, 1.22, 1.27, ... (53 in all) |
| exp_theta_90 | range | - | 92 % | 1.14 | 200 (0) | 3.65, 3.79, 3.95, 4.44 |
| exp_theta_90 | f0 | frac:0.005 | 100 % | 1.01 | 200 (0) | - |
| exp_theta_90 | both | frac:0.005 | 98 % | 0.87 | 200 (0) | 5.40 |
| exp_theta_90 | f0 | half_step | 0 % | 0.80 | 172 (28) | 1.04, 1.08, 1.12, 1.17, 1.22, 1.27, ... (53 in all) |
| exp_theta_90 | both | half_step | 0 % | 0.77 | 172 (28) | 1.04, 1.08, 1.12, 1.17, 1.22, 1.27, ... (53 in all) |

Check: `with_uncertainty` through the L4 tier gives the same sigma as the direct sum, to 1.3e-16 of the largest sigma, over 12 monotone cases.

---

Run 2026-12-01T20:11:52+00:00.  Provenance is in `manifest.json` next to this file.  Rerunning `tss study wp6_uncertainty` from the same commit and the same configuration reproduces it.
