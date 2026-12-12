# wp6_coverage

WP6 Phase 1b: the share of retrieved heights within their reported 1 sigma, for the harness cases

Status: **implemented**.  Work packages: WP6.  Claims: C2.  Requirements: SCI-18, SCI-07.

860 chain runs (0 failed), 24.1 min wall on 18 workers; uncertainty switch on with the calibration, the bias budget and the starting value by quadrature.

Share of retrieved points whose height error at matched density is within one (two) of their reported total sigma (range, starting value and every bias term in quadrature), for each treatment of the starting value, the share beyond three, and the share of the points outside one sigma that lie too high (SCI-18 states these, with no band).  `random` is the share within the random sigma alone; `debiased` the share within the random sigma and the lamina-law magnitude after the signed bias budget is taken off.

### Starting value: `linear_half_step`

| Set / clutter | Points | Within 1 sigma | Within 2 sigma | Beyond 3 sigma | Too high, of those outside 1 sigma | Random only | Debiased | Mean error (m) | Predicted bias (m) | Median total sigma (m) | Median random sigma (m) |
|---|---|---|---|---|---|---|---|---|---|---|---|
| chapman/on | 464 | 0.63 | 0.94 | 0.011 | 0.87 | 0.51 | 0.65 | 916 | 48 | 1551 | 1213 |
| chapman/off | 535 | 0.91 | 0.98 | 0.007 | 0.43 | 0.59 | 0.91 | 74 | 50 | 1048 | 411 |
| isis1/on | 10897 | 0.46 | 0.73 | 0.152 | 0.72 | 0.40 | 0.46 | 6530 | 598 | 2535 | 2308 |
| isis1/off | 10777 | 0.61 | 0.81 | 0.123 | 0.86 | 0.54 | 0.62 | 9000 | 1488 | 3747 | 3488 |
| all | 22673 | 0.55 | 0.78 | 0.132 | 0.78 | 0.47 | 0.55 | 7437 | 997 | 2795 | 2583 |

### Starting value: `quad_half_step`

| Set / clutter | Points | Within 1 sigma | Within 2 sigma | Beyond 3 sigma | Too high, of those outside 1 sigma | Random only | Debiased | Mean error (m) | Predicted bias (m) | Median total sigma (m) | Median random sigma (m) |
|---|---|---|---|---|---|---|---|---|---|---|---|
| chapman/on | 464 | 0.63 | 0.93 | 0.011 | 0.86 | 0.50 | 0.64 | 916 | 48 | 1533 | 1191 |
| chapman/off | 535 | 0.84 | 0.98 | 0.011 | 0.64 | 0.51 | 0.83 | 74 | 50 | 1020 | 329 |
| isis1/on | 10897 | 0.45 | 0.72 | 0.153 | 0.72 | 0.40 | 0.46 | 6530 | 598 | 2499 | 2285 |
| isis1/off | 10777 | 0.59 | 0.80 | 0.127 | 0.86 | 0.49 | 0.59 | 9000 | 1488 | 3377 | 3152 |
| all | 22673 | 0.53 | 0.77 | 0.134 | 0.78 | 0.44 | 0.54 | 7437 | 997 | 2660 | 2438 |

### Starting value: `quad_uniform`

| Set / clutter | Points | Within 1 sigma | Within 2 sigma | Beyond 3 sigma | Too high, of those outside 1 sigma | Random only | Debiased | Mean error (m) | Predicted bias (m) | Median total sigma (m) | Median random sigma (m) |
|---|---|---|---|---|---|---|---|---|---|---|---|
| chapman/on | 464 | 0.56 | 0.90 | 0.015 | 0.87 | 0.37 | 0.56 | 916 | 48 | 1325 | 905 |
| chapman/off | 535 | 0.73 | 0.98 | 0.011 | 0.45 | 0.41 | 0.73 | 74 | 50 | 1001 | 267 |
| isis1/on | 10897 | 0.39 | 0.65 | 0.188 | 0.73 | 0.32 | 0.40 | 6530 | 598 | 2047 | 1795 |
| isis1/off | 10777 | 0.54 | 0.77 | 0.138 | 0.85 | 0.42 | 0.55 | 9000 | 1488 | 2823 | 2586 |
| all | 22673 | 0.47 | 0.72 | 0.157 | 0.78 | 0.37 | 0.48 | 7437 | 997 | 2159 | 1917 |

### Starting value: `linear_0p5pct`

| Set / clutter | Points | Within 1 sigma | Within 2 sigma | Beyond 3 sigma | Too high, of those outside 1 sigma | Random only | Debiased | Mean error (m) | Predicted bias (m) | Median total sigma (m) | Median random sigma (m) |
|---|---|---|---|---|---|---|---|---|---|---|---|
| chapman/on | 464 | 0.53 | 0.88 | 0.024 | 0.87 | 0.31 | 0.53 | 916 | 48 | 1145 | 606 |
| chapman/off | 535 | 0.76 | 0.86 | 0.021 | 0.49 | 0.26 | 0.73 | 74 | 50 | 977 | 154 |
| isis1/on | 10897 | 0.34 | 0.58 | 0.267 | 0.72 | 0.26 | 0.35 | 6530 | 598 | 1637 | 1311 |
| isis1/off | 10777 | 0.48 | 0.70 | 0.189 | 0.84 | 0.32 | 0.49 | 9000 | 1488 | 1759 | 1433 |
| all | 22673 | 0.42 | 0.65 | 0.219 | 0.77 | 0.29 | 0.43 | 7437 | 997 | 1606 | 1265 |

### ISIS-1 by scaling quality index and plasma frequency at the spacecraft (`quad_half_step`, clutter on and off together)

| Group | Points | Within 1 sigma | Random only |
|---|---|---|---|
| quality 4 | 9076 | 0.53 | 0.44 |
| quality 5 | 5718 | 0.52 | 0.44 |
| quality 6 | 3924 | 0.50 | 0.46 |
| quality 7 | 1650 | 0.49 | 0.45 |
| quality 8 | 1056 | 0.48 | 0.42 |
| quality 9 | 250 | 0.46 | 0.44 |
| f_N 0-1.5 MHz | 6250 | 0.46 | 0.43 |
| f_N 1.5-2.5 MHz | 7040 | 0.47 | 0.42 |
| f_N 2.5-4 MHz | 4770 | 0.54 | 0.46 |
| f_N >= 4 MHz | 3614 | 0.68 | 0.49 |

---

Run 2026-12-12T14:21:57+00:00.  Provenance is in `manifest.json` next to this file.  Rerunning `tss study wp6_coverage` from the same commit and the same configuration reproduces it.
