# wp6_coverage

WP6 Phase 1b: the share of retrieved heights within their reported 1 sigma, for the harness cases

Status: **implemented**.  Work packages: WP6.  Claims: C2.  Requirements: SCI-18, SCI-07.

860 chain runs (0 failed), 15.2 min wall on 18 workers; uncertainty switch on with the calibration, the bias budget and the starting value by quadrature.

Share of retrieved points whose height error at matched density is within one (two) of their reported total sigma (range, starting value and every bias term in quadrature), for each treatment of the starting value, the share beyond three, and the share of the points outside one sigma that lie too high (SCI-18 states these, with no band).  `random` is the share within the random sigma alone; `debiased` the share within the random sigma and the lamina-law magnitude after the signed bias budget is taken off.

### Starting value: `linear_half_step`

| Set / clutter | Points | Within 1 sigma | Within 2 sigma | Beyond 3 sigma | Too high, of those outside 1 sigma | Random only | Debiased | Mean error (m) | Predicted bias (m) | Median total sigma (m) | Median random sigma (m) |
|---|---|---|---|---|---|---|---|---|---|---|---|
| chapman/on | 469 | 0.66 | 0.93 | 0.013 | 0.80 | 0.51 | 0.58 | 712 | -231 | 1605 | 1247 |
| chapman/off | 553 | 0.99 | 1.00 | 0.000 | 0.29 | 0.67 | 0.95 | 474 | -143 | 1126 | 416 |
| isis1/on | 11634 | 0.46 | 0.74 | 0.141 | 0.60 | 0.40 | 0.44 | 4534 | -14 | 2471 | 2201 |
| isis1/off | 11553 | 0.63 | 0.83 | 0.104 | 0.79 | 0.56 | 0.61 | 6208 | 660 | 3222 | 2983 |
| all | 24209 | 0.56 | 0.79 | 0.117 | 0.68 | 0.48 | 0.53 | 5166 | 300 | 2623 | 2369 |

### Starting value: `quad_half_step`

| Set / clutter | Points | Within 1 sigma | Within 2 sigma | Beyond 3 sigma | Too high, of those outside 1 sigma | Random only | Debiased | Mean error (m) | Predicted bias (m) | Median total sigma (m) | Median random sigma (m) |
|---|---|---|---|---|---|---|---|---|---|---|---|
| chapman/on | 469 | 0.65 | 0.92 | 0.013 | 0.79 | 0.50 | 0.57 | 712 | -231 | 1582 | 1238 |
| chapman/off | 553 | 0.91 | 1.00 | 0.000 | 0.79 | 0.59 | 0.90 | 474 | -143 | 1092 | 345 |
| isis1/on | 11634 | 0.45 | 0.74 | 0.142 | 0.61 | 0.39 | 0.44 | 4534 | -14 | 2448 | 2176 |
| isis1/off | 11553 | 0.60 | 0.82 | 0.107 | 0.79 | 0.50 | 0.57 | 6208 | 660 | 2881 | 2641 |
| all | 24209 | 0.54 | 0.79 | 0.120 | 0.69 | 0.45 | 0.51 | 5166 | 300 | 2509 | 2244 |

### Starting value: `quad_uniform`

| Set / clutter | Points | Within 1 sigma | Within 2 sigma | Beyond 3 sigma | Too high, of those outside 1 sigma | Random only | Debiased | Mean error (m) | Predicted bias (m) | Median total sigma (m) | Median random sigma (m) |
|---|---|---|---|---|---|---|---|---|---|---|---|
| chapman/on | 469 | 0.58 | 0.90 | 0.017 | 0.80 | 0.38 | 0.50 | 712 | -231 | 1396 | 970 |
| chapman/off | 553 | 0.90 | 1.00 | 0.000 | 0.82 | 0.57 | 0.88 | 474 | -143 | 1068 | 280 |
| isis1/on | 11634 | 0.39 | 0.68 | 0.175 | 0.62 | 0.32 | 0.37 | 4534 | -14 | 2073 | 1754 |
| isis1/off | 11553 | 0.57 | 0.80 | 0.116 | 0.80 | 0.44 | 0.53 | 6208 | 660 | 2497 | 2245 |
| all | 24209 | 0.49 | 0.74 | 0.140 | 0.70 | 0.38 | 0.46 | 5166 | 300 | 2128 | 1825 |

### Starting value: `linear_0p5pct`

| Set / clutter | Points | Within 1 sigma | Within 2 sigma | Beyond 3 sigma | Too high, of those outside 1 sigma | Random only | Debiased | Mean error (m) | Predicted bias (m) | Median total sigma (m) | Median random sigma (m) |
|---|---|---|---|---|---|---|---|---|---|---|---|
| chapman/on | 469 | 0.56 | 0.89 | 0.028 | 0.80 | 0.31 | 0.43 | 712 | -231 | 1207 | 651 |
| chapman/off | 553 | 0.89 | 0.92 | 0.000 | 0.74 | 0.38 | 0.88 | 474 | -143 | 1047 | 161 |
| isis1/on | 11634 | 0.34 | 0.60 | 0.245 | 0.63 | 0.25 | 0.32 | 4534 | -14 | 1736 | 1322 |
| isis1/off | 11553 | 0.51 | 0.72 | 0.164 | 0.80 | 0.34 | 0.47 | 6208 | 660 | 1705 | 1331 |
| all | 24209 | 0.44 | 0.67 | 0.196 | 0.70 | 0.30 | 0.41 | 5166 | 300 | 1682 | 1263 |

### ISIS-1 by scaling quality index and plasma frequency at the spacecraft (`quad_half_step`, clutter on and off together)

| Group | Points | Within 1 sigma | Random only |
|---|---|---|---|
| quality 4 | 9688 | 0.56 | 0.45 |
| quality 5 | 6132 | 0.54 | 0.45 |
| quality 6 | 4230 | 0.50 | 0.44 |
| quality 7 | 1742 | 0.47 | 0.43 |
| quality 8 | 1126 | 0.50 | 0.44 |
| quality 9 | 269 | 0.37 | 0.36 |
| f_N 0-1.5 MHz | 6652 | 0.49 | 0.45 |
| f_N 1.5-2.5 MHz | 7657 | 0.49 | 0.44 |
| f_N 2.5-4 MHz | 5048 | 0.53 | 0.44 |
| f_N >= 4 MHz | 3830 | 0.66 | 0.48 |

---

Run 2026-12-17T05:57:48+00:00.  Provenance is in `manifest.json` next to this file.  Rerunning `tss study wp6_coverage` from the same commit and the same configuration reproduces it.
