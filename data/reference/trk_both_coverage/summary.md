# wp6_coverage

WP6 Phase 1b: the share of retrieved heights within their reported 1 sigma, for the harness cases

Status: **implemented**.  Work packages: WP6.  Claims: C2.  Requirements: SCI-18, SCI-07.

860 chain runs (0 failed), 15.2 min wall on 18 workers; uncertainty switch on with the calibration, the bias budget and the starting value by quadrature.

Share of retrieved points whose height error at matched density is within one (two) of their reported total sigma (range, starting value and every bias term in quadrature), for each treatment of the starting value.  The G1 band is 0.6 to 0.76.  `random` is the share within the random sigma alone; `debiased` the share within the random sigma and the lamina-law magnitude after the signed bias budget is taken off.

### Starting value: `linear_half_step`

| Set / clutter | Points | Within 1 sigma | Within 2 sigma | G1 band | Random only | Debiased | Mean error (m) | Predicted bias (m) | Median total sigma (m) | Median random sigma (m) |
|---|---|---|---|---|---|---|---|---|---|---|
| chapman/on | 464 | 0.63 | 0.93 | in band | 0.51 | 0.65 | 916 | 48 | 1551 | 1212 |
| chapman/off | 535 | 0.91 | 0.98 | above | 0.59 | 0.91 | 74 | 51 | 1048 | 411 |
| isis1/on | 10855 | 0.45 | 0.73 | below | 0.39 | 0.46 | 7679 | 575 | 2535 | 2313 |
| isis1/off | 10777 | 0.62 | 0.82 | in band | 0.54 | 0.62 | 9000 | 1550 | 3783 | 3515 |
| all | 22631 | 0.54 | 0.78 | below | 0.47 | 0.55 | 7990 | 1016 | 2805 | 2592 |

### Starting value: `quad_half_step`

| Set / clutter | Points | Within 1 sigma | Within 2 sigma | G1 band | Random only | Debiased | Mean error (m) | Predicted bias (m) | Median total sigma (m) | Median random sigma (m) |
|---|---|---|---|---|---|---|---|---|---|---|
| chapman/on | 464 | 0.63 | 0.93 | in band | 0.50 | 0.64 | 916 | 48 | 1533 | 1191 |
| chapman/off | 535 | 0.84 | 0.98 | above | 0.51 | 0.83 | 74 | 51 | 1020 | 329 |
| isis1/on | 10855 | 0.44 | 0.72 | below | 0.39 | 0.45 | 7679 | 575 | 2498 | 2281 |
| isis1/off | 10777 | 0.59 | 0.80 | below | 0.49 | 0.60 | 9000 | 1550 | 3405 | 3174 |
| all | 22631 | 0.53 | 0.77 | below | 0.44 | 0.53 | 7990 | 1016 | 2660 | 2439 |

### Starting value: `quad_uniform`

| Set / clutter | Points | Within 1 sigma | Within 2 sigma | G1 band | Random only | Debiased | Mean error (m) | Predicted bias (m) | Median total sigma (m) | Median random sigma (m) |
|---|---|---|---|---|---|---|---|---|---|---|
| chapman/on | 464 | 0.56 | 0.90 | below | 0.37 | 0.56 | 916 | 48 | 1325 | 905 |
| chapman/off | 535 | 0.73 | 0.98 | in band | 0.41 | 0.73 | 74 | 51 | 1001 | 267 |
| isis1/on | 10855 | 0.38 | 0.64 | below | 0.32 | 0.39 | 7679 | 575 | 2053 | 1799 |
| isis1/off | 10777 | 0.54 | 0.78 | below | 0.42 | 0.55 | 9000 | 1550 | 2835 | 2606 |
| all | 22631 | 0.47 | 0.72 | below | 0.37 | 0.48 | 7990 | 1016 | 2165 | 1924 |

### Starting value: `linear_0p5pct`

| Set / clutter | Points | Within 1 sigma | Within 2 sigma | G1 band | Random only | Debiased | Mean error (m) | Predicted bias (m) | Median total sigma (m) | Median random sigma (m) |
|---|---|---|---|---|---|---|---|---|---|---|
| chapman/on | 464 | 0.53 | 0.88 | below | 0.31 | 0.53 | 916 | 48 | 1144 | 608 |
| chapman/off | 535 | 0.76 | 0.86 | in band | 0.26 | 0.73 | 74 | 51 | 977 | 154 |
| isis1/on | 10855 | 0.34 | 0.57 | below | 0.25 | 0.34 | 7679 | 575 | 1638 | 1310 |
| isis1/off | 10777 | 0.48 | 0.70 | below | 0.32 | 0.49 | 9000 | 1550 | 1765 | 1443 |
| all | 22631 | 0.42 | 0.65 | below | 0.29 | 0.43 | 7990 | 1016 | 1608 | 1267 |

### ISIS-1 by scaling quality index and plasma frequency at the spacecraft (`quad_half_step`, clutter on and off together)

| Group | Points | Within 1 sigma | Random only |
|---|---|---|---|
| quality 4 | 9069 | 0.53 | 0.44 |
| quality 5 | 5721 | 0.52 | 0.45 |
| quality 6 | 3912 | 0.50 | 0.46 |
| quality 7 | 1629 | 0.48 | 0.44 |
| quality 8 | 1051 | 0.43 | 0.38 |
| quality 9 | 250 | 0.46 | 0.44 |
| f_N 0-1.5 MHz | 6212 | 0.46 | 0.43 |
| f_N 1.5-2.5 MHz | 7036 | 0.47 | 0.42 |
| f_N 2.5-4 MHz | 4770 | 0.54 | 0.45 |
| f_N >= 4 MHz | 3614 | 0.68 | 0.49 |

---

Run 2026-12-03T02:18:02+00:00.  Provenance is in `manifest.json` next to this file.  Rerunning `tss study wp6_coverage` from the same commit and the same configuration reproduces it.
