# wp6_coverage

WP6 Phase 1b: the share of retrieved heights within their reported 1 sigma, for the harness cases

Status: **implemented**.  Work packages: WP6.  Claims: C2.  Requirements: SCI-18, SCI-07.

860 chain runs (0 failed), 20.6 min wall on 18 workers; uncertainty switch on with the calibration, the bias budget and the starting value by quadrature.

Share of retrieved points whose height error at matched density is within one (two) of their reported total sigma (range, starting value and every bias term in quadrature), for each treatment of the starting value, the share beyond three, and the share of the points outside one sigma that lie too high (SCI-18 states these, with no band).  `random` is the share within the random sigma alone; `debiased` the share within the random sigma and the lamina-law magnitude after the signed bias budget is taken off.

### Starting value: `linear_half_step`

| Set / clutter | Points | Within 1 sigma | Within 2 sigma | Beyond 3 sigma | Too high, of those outside 1 sigma | Random only | Debiased | Mean error (m) | Predicted bias (m) | Median total sigma (m) | Median random sigma (m) |
|---|---|---|---|---|---|---|---|---|---|---|---|
| chapman/on | 466 | 0.56 | 0.87 | 0.032 | 0.78 | 0.54 | 0.52 | 473 | -213 | 1271 | 1206 |
| chapman/off | 552 | 0.82 | 0.96 | 0.009 | 0.85 | 0.59 | 0.54 | 659 | -34 | 546 | 285 |
| isis1/on | 11424 | 0.44 | 0.66 | 0.204 | 0.38 | 0.42 | 0.43 | 1784 | 80 | 2223 | 2127 |
| isis1/off | 11167 | 0.66 | 0.81 | 0.117 | 0.45 | 0.61 | 0.59 | 3560 | 924 | 2644 | 2523 |
| all | 23609 | 0.56 | 0.74 | 0.155 | 0.42 | 0.51 | 0.51 | 2572 | 471 | 2266 | 2167 |

### Starting value: `quad_half_step`

| Set / clutter | Points | Within 1 sigma | Within 2 sigma | Beyond 3 sigma | Too high, of those outside 1 sigma | Random only | Debiased | Mean error (m) | Predicted bias (m) | Median total sigma (m) | Median random sigma (m) |
|---|---|---|---|---|---|---|---|---|---|---|---|
| chapman/on | 466 | 0.54 | 0.86 | 0.036 | 0.79 | 0.52 | 0.49 | 473 | -213 | 1208 | 1144 |
| chapman/off | 552 | 0.75 | 0.96 | 0.009 | 0.89 | 0.51 | 0.49 | 659 | -34 | 520 | 243 |
| isis1/on | 11424 | 0.44 | 0.66 | 0.204 | 0.38 | 0.41 | 0.43 | 1784 | 80 | 2202 | 2110 |
| isis1/off | 11167 | 0.63 | 0.80 | 0.125 | 0.47 | 0.57 | 0.56 | 3560 | 924 | 2381 | 2258 |
| all | 23609 | 0.54 | 0.74 | 0.159 | 0.43 | 0.49 | 0.49 | 2572 | 471 | 2171 | 2075 |

### Starting value: `quad_uniform`

| Set / clutter | Points | Within 1 sigma | Within 2 sigma | Beyond 3 sigma | Too high, of those outside 1 sigma | Random only | Debiased | Mean error (m) | Predicted bias (m) | Median total sigma (m) | Median random sigma (m) |
|---|---|---|---|---|---|---|---|---|---|---|---|
| chapman/on | 466 | 0.43 | 0.81 | 0.041 | 0.78 | 0.39 | 0.39 | 473 | -213 | 994 | 907 |
| chapman/off | 552 | 0.73 | 0.96 | 0.009 | 0.89 | 0.47 | 0.37 | 659 | -34 | 489 | 166 |
| isis1/on | 11424 | 0.35 | 0.61 | 0.243 | 0.40 | 0.32 | 0.35 | 1784 | 80 | 1847 | 1731 |
| isis1/off | 11167 | 0.58 | 0.79 | 0.132 | 0.50 | 0.50 | 0.49 | 3560 | 924 | 2003 | 1882 |
| all | 23609 | 0.47 | 0.71 | 0.181 | 0.45 | 0.41 | 0.42 | 2572 | 471 | 1815 | 1698 |

### Starting value: `linear_0p5pct`

| Set / clutter | Points | Within 1 sigma | Within 2 sigma | Beyond 3 sigma | Too high, of those outside 1 sigma | Random only | Debiased | Mean error (m) | Predicted bias (m) | Median total sigma (m) | Median random sigma (m) |
|---|---|---|---|---|---|---|---|---|---|---|---|
| chapman/on | 466 | 0.40 | 0.73 | 0.097 | 0.78 | 0.35 | 0.35 | 473 | -213 | 744 | 606 |
| chapman/off | 552 | 0.71 | 0.86 | 0.074 | 0.87 | 0.34 | 0.34 | 659 | -34 | 479 | 125 |
| isis1/on | 11424 | 0.29 | 0.52 | 0.317 | 0.40 | 0.26 | 0.28 | 1784 | 80 | 1478 | 1327 |
| isis1/off | 11167 | 0.51 | 0.72 | 0.165 | 0.53 | 0.40 | 0.41 | 3560 | 924 | 1380 | 1227 |
| all | 23609 | 0.41 | 0.63 | 0.235 | 0.47 | 0.33 | 0.35 | 2572 | 471 | 1383 | 1236 |

### ISIS-1 by scaling quality index and plasma frequency at the spacecraft (`quad_half_step`, clutter on and off together)

| Group | Points | Within 1 sigma | Random only |
|---|---|---|---|
| quality 4 | 9430 | 0.52 | 0.46 |
| quality 5 | 5998 | 0.51 | 0.47 |
| quality 6 | 4123 | 0.55 | 0.52 |
| quality 7 | 1682 | 0.61 | 0.60 |
| quality 8 | 1090 | 0.60 | 0.59 |
| quality 9 | 268 | 0.49 | 0.48 |
| f_N 0-1.5 MHz | 6487 | 0.53 | 0.52 |
| f_N 1.5-2.5 MHz | 7467 | 0.52 | 0.49 |
| f_N 2.5-4 MHz | 4916 | 0.52 | 0.48 |
| f_N >= 4 MHz | 3721 | 0.57 | 0.46 |

---

Run 2026-12-29T17:07:22+00:00.  Provenance is in `manifest.json` next to this file.  Rerunning `tss study wp6_coverage` from the same commit and the same configuration reproduces it.
