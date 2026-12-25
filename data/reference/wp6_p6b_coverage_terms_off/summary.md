# wp6_coverage

WP6 Phase 1b: the share of retrieved heights within their reported 1 sigma, for the harness cases

Status: **implemented**.  Work packages: WP6.  Claims: C2.  Requirements: SCI-18, SCI-07.

860 chain runs (0 failed), 21.1 min wall on 18 workers; uncertainty switch on with the calibration, the bias budget and the starting value by quadrature.

Share of retrieved points whose height error at matched density is within one (two) of their reported total sigma (range, starting value and every bias term in quadrature), for each treatment of the starting value, the share beyond three, and the share of the points outside one sigma that lie too high (SCI-18 states these, with no band).  `random` is the share within the random sigma alone; `debiased` the share within the random sigma and the lamina-law magnitude after the signed bias budget is taken off.

### Starting value: `linear_half_step`

| Set / clutter | Points | Within 1 sigma | Within 2 sigma | Beyond 3 sigma | Too high, of those outside 1 sigma | Random only | Debiased | Mean error (m) | Predicted bias (m) | Median total sigma (m) | Median random sigma (m) |
|---|---|---|---|---|---|---|---|---|---|---|---|
| chapman/on | 466 | 0.57 | 0.87 | 0.032 | 0.78 | 0.54 | 0.52 | 473 | -213 | 1270 | 1215 |
| chapman/off | 552 | 0.83 | 0.96 | 0.007 | 0.84 | 0.59 | 0.56 | 659 | -14 | 552 | 286 |
| isis1/on | 11499 | 0.44 | 0.66 | 0.202 | 0.37 | 0.42 | 0.44 | 1765 | 84 | 2240 | 2153 |
| isis1/off | 11252 | 0.66 | 0.81 | 0.119 | 0.45 | 0.61 | 0.59 | 3550 | 949 | 2668 | 2532 |
| all | 23769 | 0.56 | 0.74 | 0.155 | 0.41 | 0.52 | 0.52 | 2559 | 485 | 2287 | 2188 |

### Starting value: `quad_half_step`

| Set / clutter | Points | Within 1 sigma | Within 2 sigma | Beyond 3 sigma | Too high, of those outside 1 sigma | Random only | Debiased | Mean error (m) | Predicted bias (m) | Median total sigma (m) | Median random sigma (m) |
|---|---|---|---|---|---|---|---|---|---|---|---|
| chapman/on | 466 | 0.55 | 0.87 | 0.034 | 0.78 | 0.54 | 0.52 | 473 | -213 | 1248 | 1188 |
| chapman/off | 552 | 0.83 | 0.97 | 0.007 | 0.84 | 0.60 | 0.58 | 659 | -14 | 597 | 339 |
| isis1/on | 11499 | 0.46 | 0.68 | 0.193 | 0.36 | 0.43 | 0.45 | 1765 | 84 | 2359 | 2267 |
| isis1/off | 11252 | 0.66 | 0.81 | 0.119 | 0.44 | 0.61 | 0.59 | 3550 | 949 | 2733 | 2606 |
| all | 23769 | 0.56 | 0.75 | 0.151 | 0.40 | 0.53 | 0.52 | 2559 | 485 | 2392 | 2298 |

### Starting value: `quad_uniform`

| Set / clutter | Points | Within 1 sigma | Within 2 sigma | Beyond 3 sigma | Too high, of those outside 1 sigma | Random only | Debiased | Mean error (m) | Predicted bias (m) | Median total sigma (m) | Median random sigma (m) |
|---|---|---|---|---|---|---|---|---|---|---|---|
| chapman/on | 466 | 0.43 | 0.81 | 0.041 | 0.78 | 0.39 | 0.39 | 473 | -213 | 1003 | 911 |
| chapman/off | 552 | 0.73 | 0.96 | 0.004 | 0.89 | 0.50 | 0.45 | 659 | -14 | 566 | 267 |
| isis1/on | 11499 | 0.35 | 0.62 | 0.241 | 0.40 | 0.33 | 0.35 | 1765 | 84 | 1871 | 1757 |
| isis1/off | 11252 | 0.60 | 0.80 | 0.131 | 0.49 | 0.54 | 0.53 | 3550 | 949 | 2125 | 1998 |
| all | 23769 | 0.48 | 0.71 | 0.179 | 0.45 | 0.44 | 0.44 | 2559 | 485 | 1866 | 1756 |

### Starting value: `linear_0p5pct`

| Set / clutter | Points | Within 1 sigma | Within 2 sigma | Beyond 3 sigma | Too high, of those outside 1 sigma | Random only | Debiased | Mean error (m) | Predicted bias (m) | Median total sigma (m) | Median random sigma (m) |
|---|---|---|---|---|---|---|---|---|---|---|---|
| chapman/on | 466 | 0.40 | 0.73 | 0.097 | 0.78 | 0.35 | 0.36 | 473 | -213 | 744 | 606 |
| chapman/off | 552 | 0.71 | 0.86 | 0.069 | 0.87 | 0.34 | 0.38 | 659 | -14 | 488 | 125 |
| isis1/on | 11499 | 0.29 | 0.52 | 0.313 | 0.40 | 0.26 | 0.28 | 1765 | 84 | 1495 | 1348 |
| isis1/off | 11252 | 0.51 | 0.72 | 0.165 | 0.53 | 0.40 | 0.42 | 3550 | 949 | 1422 | 1244 |
| all | 23769 | 0.41 | 0.63 | 0.233 | 0.46 | 0.33 | 0.35 | 2559 | 485 | 1408 | 1254 |

### ISIS-1 by scaling quality index and plasma frequency at the spacecraft (`quad_half_step`, clutter on and off together)

| Group | Points | Within 1 sigma | Random only |
|---|---|---|---|
| quality 4 | 9462 | 0.54 | 0.49 |
| quality 5 | 6030 | 0.54 | 0.51 |
| quality 6 | 4166 | 0.58 | 0.55 |
| quality 7 | 1721 | 0.63 | 0.62 |
| quality 8 | 1105 | 0.60 | 0.59 |
| quality 9 | 267 | 0.56 | 0.55 |
| f_N 0-1.5 MHz | 6558 | 0.56 | 0.54 |
| f_N 1.5-2.5 MHz | 7537 | 0.55 | 0.52 |
| f_N 2.5-4 MHz | 4935 | 0.54 | 0.51 |
| f_N >= 4 MHz | 3721 | 0.59 | 0.50 |

---

Run 2026-12-25T06:10:33+00:00.  Provenance is in `manifest.json` next to this file.  Rerunning `tss study wp6_coverage` from the same commit and the same configuration reproduces it.
