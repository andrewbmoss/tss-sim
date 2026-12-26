# wp6_coverage

WP6 Phase 1b: the share of retrieved heights within their reported 1 sigma, for the harness cases

Status: **implemented**.  Work packages: WP6.  Claims: C2.  Requirements: SCI-18, SCI-07.

860 chain runs (0 failed), 21.2 min wall on 18 workers; uncertainty switch on with the calibration, the bias budget and the starting value by quadrature.

Share of retrieved points whose height error at matched density is within one (two) of their reported total sigma (range, starting value and every bias term in quadrature), for each treatment of the starting value, the share beyond three, and the share of the points outside one sigma that lie too high (SCI-18 states these, with no band).  `random` is the share within the random sigma alone; `debiased` the share within the random sigma and the lamina-law magnitude after the signed bias budget is taken off.

### Starting value: `linear_half_step`

| Set / clutter | Points | Within 1 sigma | Within 2 sigma | Beyond 3 sigma | Too high, of those outside 1 sigma | Random only | Debiased | Mean error (m) | Predicted bias (m) | Median total sigma (m) | Median random sigma (m) |
|---|---|---|---|---|---|---|---|---|---|---|---|
| chapman/on | 466 | 0.57 | 0.88 | 0.032 | 0.78 | 0.54 | 0.52 | 473 | -214 | 1276 | 1215 |
| chapman/off | 552 | 0.83 | 0.96 | 0.009 | 0.84 | 0.59 | 0.54 | 659 | -33 | 560 | 286 |
| isis1/on | 11499 | 0.44 | 0.66 | 0.202 | 0.37 | 0.42 | 0.44 | 1765 | 30 | 2242 | 2153 |
| isis1/off | 11252 | 0.66 | 0.81 | 0.119 | 0.45 | 0.61 | 0.59 | 3550 | 931 | 2659 | 2532 |
| all | 23769 | 0.56 | 0.74 | 0.155 | 0.41 | 0.52 | 0.51 | 2559 | 450 | 2288 | 2188 |

### Starting value: `quad_half_step`

| Set / clutter | Points | Within 1 sigma | Within 2 sigma | Beyond 3 sigma | Too high, of those outside 1 sigma | Random only | Debiased | Mean error (m) | Predicted bias (m) | Median total sigma (m) | Median random sigma (m) |
|---|---|---|---|---|---|---|---|---|---|---|---|
| chapman/on | 466 | 0.54 | 0.86 | 0.036 | 0.79 | 0.52 | 0.49 | 473 | -214 | 1216 | 1147 |
| chapman/off | 552 | 0.76 | 0.96 | 0.009 | 0.89 | 0.51 | 0.49 | 659 | -33 | 534 | 243 |
| isis1/on | 11499 | 0.44 | 0.66 | 0.201 | 0.37 | 0.41 | 0.43 | 1765 | 30 | 2223 | 2133 |
| isis1/off | 11252 | 0.63 | 0.80 | 0.126 | 0.47 | 0.57 | 0.56 | 3550 | 931 | 2396 | 2270 |
| all | 23769 | 0.54 | 0.74 | 0.158 | 0.43 | 0.49 | 0.49 | 2559 | 450 | 2196 | 2098 |

### Starting value: `quad_uniform`

| Set / clutter | Points | Within 1 sigma | Within 2 sigma | Beyond 3 sigma | Too high, of those outside 1 sigma | Random only | Debiased | Mean error (m) | Predicted bias (m) | Median total sigma (m) | Median random sigma (m) |
|---|---|---|---|---|---|---|---|---|---|---|---|
| chapman/on | 466 | 0.43 | 0.82 | 0.039 | 0.78 | 0.39 | 0.39 | 473 | -214 | 1009 | 911 |
| chapman/off | 552 | 0.73 | 0.96 | 0.009 | 0.89 | 0.47 | 0.38 | 659 | -33 | 505 | 167 |
| isis1/on | 11499 | 0.35 | 0.62 | 0.240 | 0.40 | 0.33 | 0.35 | 1765 | 30 | 1868 | 1753 |
| isis1/off | 11252 | 0.58 | 0.79 | 0.134 | 0.50 | 0.51 | 0.50 | 3550 | 931 | 2025 | 1900 |
| all | 23769 | 0.47 | 0.71 | 0.180 | 0.45 | 0.42 | 0.42 | 2559 | 450 | 1839 | 1717 |

### Starting value: `linear_0p5pct`

| Set / clutter | Points | Within 1 sigma | Within 2 sigma | Beyond 3 sigma | Too high, of those outside 1 sigma | Random only | Debiased | Mean error (m) | Predicted bias (m) | Median total sigma (m) | Median random sigma (m) |
|---|---|---|---|---|---|---|---|---|---|---|---|
| chapman/on | 466 | 0.40 | 0.74 | 0.084 | 0.78 | 0.35 | 0.36 | 473 | -214 | 754 | 606 |
| chapman/off | 552 | 0.72 | 0.86 | 0.071 | 0.87 | 0.34 | 0.34 | 659 | -33 | 495 | 125 |
| isis1/on | 11499 | 0.30 | 0.52 | 0.312 | 0.40 | 0.26 | 0.28 | 1765 | 30 | 1500 | 1348 |
| isis1/off | 11252 | 0.51 | 0.72 | 0.166 | 0.53 | 0.40 | 0.41 | 3550 | 931 | 1408 | 1244 |
| all | 23769 | 0.41 | 0.63 | 0.233 | 0.46 | 0.33 | 0.35 | 2559 | 450 | 1406 | 1254 |

### ISIS-1 by scaling quality index and plasma frequency at the spacecraft (`quad_half_step`, clutter on and off together)

| Group | Points | Within 1 sigma | Random only |
|---|---|---|---|
| quality 4 | 9462 | 0.52 | 0.46 |
| quality 5 | 6030 | 0.51 | 0.47 |
| quality 6 | 4166 | 0.55 | 0.52 |
| quality 7 | 1721 | 0.61 | 0.59 |
| quality 8 | 1105 | 0.60 | 0.59 |
| quality 9 | 267 | 0.56 | 0.55 |
| f_N 0-1.5 MHz | 6558 | 0.53 | 0.52 |
| f_N 1.5-2.5 MHz | 7537 | 0.52 | 0.50 |
| f_N 2.5-4 MHz | 4935 | 0.51 | 0.48 |
| f_N >= 4 MHz | 3721 | 0.57 | 0.46 |

---

Run 2026-12-26T01:16:03+00:00.  Provenance is in `manifest.json` next to this file.  Rerunning `tss study wp6_coverage` from the same commit and the same configuration reproduces it.
