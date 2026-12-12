# wp6_coverage

WP6 Phase 1b: the share of retrieved heights within their reported 1 sigma, for the harness cases

Status: **implemented**.  Work packages: WP6.  Claims: C2.  Requirements: SCI-18, SCI-07.

860 chain runs (0 failed), 15.1 min wall on 18 workers; uncertainty switch on with the calibration, the bias budget and the starting value by quadrature.

Share of retrieved points whose height error at matched density is within one (two) of their reported total sigma (range, starting value and every bias term in quadrature), for each treatment of the starting value, the share beyond three, and the share of the points outside one sigma that lie too high (SCI-18 states these, with no band).  `random` is the share within the random sigma alone; `debiased` the share within the random sigma and the lamina-law magnitude after the signed bias budget is taken off.

### Starting value: `linear_half_step`

| Set / clutter | Points | Within 1 sigma | Within 2 sigma | Beyond 3 sigma | Too high, of those outside 1 sigma | Random only | Debiased | Mean error (m) | Predicted bias (m) | Median total sigma (m) | Median random sigma (m) |
|---|---|---|---|---|---|---|---|---|---|---|---|
| chapman/on | 464 | 0.62 | 0.93 | 0.006 | 0.86 | 0.51 | 0.63 | 946 | 47 | 1541 | 1201 |
| chapman/off | 535 | 0.91 | 0.98 | 0.007 | 0.43 | 0.59 | 0.91 | 74 | 49 | 1048 | 411 |
| isis1/on | 10886 | 0.44 | 0.72 | 0.159 | 0.73 | 0.39 | 0.45 | 7896 | 549 | 2496 | 2280 |
| isis1/off | 10777 | 0.61 | 0.81 | 0.121 | 0.86 | 0.54 | 0.62 | 9000 | 1487 | 3766 | 3506 |
| all | 22662 | 0.54 | 0.78 | 0.134 | 0.78 | 0.47 | 0.55 | 8094 | 973 | 2779 | 2565 |

### Starting value: `quad_half_step`

| Set / clutter | Points | Within 1 sigma | Within 2 sigma | Beyond 3 sigma | Too high, of those outside 1 sigma | Random only | Debiased | Mean error (m) | Predicted bias (m) | Median total sigma (m) | Median random sigma (m) |
|---|---|---|---|---|---|---|---|---|---|---|---|
| chapman/on | 464 | 0.61 | 0.92 | 0.006 | 0.85 | 0.50 | 0.62 | 946 | 47 | 1532 | 1189 |
| chapman/off | 535 | 0.84 | 0.98 | 0.011 | 0.64 | 0.51 | 0.83 | 74 | 49 | 1020 | 332 |
| isis1/on | 10886 | 0.44 | 0.71 | 0.161 | 0.73 | 0.38 | 0.44 | 7896 | 549 | 2462 | 2236 |
| isis1/off | 10777 | 0.59 | 0.80 | 0.126 | 0.86 | 0.49 | 0.60 | 9000 | 1487 | 3392 | 3170 |
| all | 22662 | 0.52 | 0.76 | 0.138 | 0.78 | 0.44 | 0.53 | 8094 | 973 | 2635 | 2415 |

### Starting value: `quad_uniform`

| Set / clutter | Points | Within 1 sigma | Within 2 sigma | Beyond 3 sigma | Too high, of those outside 1 sigma | Random only | Debiased | Mean error (m) | Predicted bias (m) | Median total sigma (m) | Median random sigma (m) |
|---|---|---|---|---|---|---|---|---|---|---|---|
| chapman/on | 464 | 0.55 | 0.89 | 0.015 | 0.86 | 0.37 | 0.55 | 946 | 47 | 1325 | 907 |
| chapman/off | 535 | 0.73 | 0.98 | 0.011 | 0.45 | 0.41 | 0.73 | 74 | 49 | 1001 | 268 |
| isis1/on | 10886 | 0.38 | 0.64 | 0.201 | 0.74 | 0.31 | 0.39 | 7896 | 549 | 2034 | 1779 |
| isis1/off | 10777 | 0.54 | 0.77 | 0.137 | 0.85 | 0.42 | 0.55 | 9000 | 1487 | 2835 | 2604 |
| all | 22662 | 0.47 | 0.72 | 0.162 | 0.78 | 0.37 | 0.47 | 8094 | 973 | 2150 | 1904 |

### Starting value: `linear_0p5pct`

| Set / clutter | Points | Within 1 sigma | Within 2 sigma | Beyond 3 sigma | Too high, of those outside 1 sigma | Random only | Debiased | Mean error (m) | Predicted bias (m) | Median total sigma (m) | Median random sigma (m) |
|---|---|---|---|---|---|---|---|---|---|---|---|
| chapman/on | 464 | 0.52 | 0.87 | 0.024 | 0.86 | 0.30 | 0.52 | 946 | 47 | 1146 | 617 |
| chapman/off | 535 | 0.76 | 0.86 | 0.021 | 0.49 | 0.26 | 0.73 | 74 | 49 | 977 | 155 |
| isis1/on | 10886 | 0.33 | 0.57 | 0.283 | 0.73 | 0.25 | 0.34 | 7896 | 549 | 1631 | 1307 |
| isis1/off | 10777 | 0.48 | 0.70 | 0.188 | 0.84 | 0.32 | 0.49 | 9000 | 1487 | 1768 | 1446 |
| all | 22662 | 0.42 | 0.65 | 0.226 | 0.78 | 0.29 | 0.42 | 8094 | 973 | 1603 | 1262 |

### ISIS-1 by scaling quality index and plasma frequency at the spacecraft (`quad_half_step`, clutter on and off together)

| Group | Points | Within 1 sigma | Random only |
|---|---|---|---|
| quality 4 | 9083 | 0.53 | 0.43 |
| quality 5 | 5721 | 0.52 | 0.45 |
| quality 6 | 3945 | 0.50 | 0.46 |
| quality 7 | 1629 | 0.47 | 0.42 |
| quality 8 | 1036 | 0.39 | 0.34 |
| quality 9 | 249 | 0.43 | 0.41 |
| f_N 0-1.5 MHz | 6192 | 0.44 | 0.41 |
| f_N 1.5-2.5 MHz | 7083 | 0.47 | 0.42 |
| f_N 2.5-4 MHz | 4760 | 0.54 | 0.45 |
| f_N >= 4 MHz | 3628 | 0.68 | 0.49 |

---

Run 2026-12-11T15:46:57+00:00.  Provenance is in `manifest.json` next to this file.  Rerunning `tss study wp6_coverage` from the same commit and the same configuration reproduces it.
