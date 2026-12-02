# wp6_coverage

WP6 Phase 1b: the share of retrieved heights within their reported 1 sigma, for the harness cases

Status: **implemented**.  Work packages: WP6.  Claims: C2.  Requirements: SCI-18, SCI-07.

860 chain runs (0 failed), 15.6 min wall on 17 workers; uncertainty switch on with the calibration, the bias budget and the starting value by quadrature.

Share of retrieved points whose height error at matched density is within one (two) of their reported total sigma (range, starting value and every bias term in quadrature), for each treatment of the starting value.  The G1 band is 0.6 to 0.76.  `random` is the share within the random sigma alone; `debiased` the share within the random sigma and the lamina-law magnitude after the signed bias budget is taken off.

### Starting value: `linear_half_step`

| Set / clutter | Points | Within 1 sigma | Within 2 sigma | G1 band | Random only | Debiased | Mean error (m) | Predicted bias (m) | Median total sigma (m) | Median random sigma (m) |
|---|---|---|---|---|---|---|---|---|---|---|
| chapman/on | 463 | 0.44 | 0.96 | below | 0.28 | 0.84 | 2670 | 2294 | 2490 | 1590 |
| chapman/off | 530 | 0.75 | 0.98 | in band | 0.22 | 0.86 | 1684 | 1911 | 1911 | 613 |
| isis1/on | 10747 | 0.40 | 0.74 | below | 0.30 | 0.49 | 10021 | 3053 | 3562 | 2799 |
| isis1/off | 10598 | 0.40 | 0.77 | below | 0.27 | 0.61 | 12492 | 4578 | 4804 | 3909 |
| all | 22338 | 0.41 | 0.76 | below | 0.28 | 0.57 | 10843 | 3734 | 3751 | 2986 |

### Starting value: `quad_half_step`

| Set / clutter | Points | Within 1 sigma | Within 2 sigma | G1 band | Random only | Debiased | Mean error (m) | Predicted bias (m) | Median total sigma (m) | Median random sigma (m) |
|---|---|---|---|---|---|---|---|---|---|---|
| chapman/on | 463 | 0.43 | 0.96 | below | 0.27 | 0.84 | 2670 | 2294 | 2483 | 1574 |
| chapman/off | 530 | 0.73 | 0.98 | in band | 0.20 | 0.78 | 1684 | 1911 | 1897 | 587 |
| isis1/on | 10747 | 0.39 | 0.73 | below | 0.30 | 0.49 | 10021 | 3053 | 3540 | 2760 |
| isis1/off | 10598 | 0.38 | 0.75 | below | 0.26 | 0.59 | 12492 | 4578 | 4524 | 3602 |
| all | 22338 | 0.40 | 0.75 | below | 0.27 | 0.55 | 10843 | 3734 | 3662 | 2876 |

### Starting value: `quad_uniform`

| Set / clutter | Points | Within 1 sigma | Within 2 sigma | G1 band | Random only | Debiased | Mean error (m) | Predicted bias (m) | Median total sigma (m) | Median random sigma (m) |
|---|---|---|---|---|---|---|---|---|---|---|
| chapman/on | 463 | 0.34 | 0.95 | below | 0.18 | 0.80 | 2670 | 2294 | 2176 | 1311 |
| chapman/off | 530 | 0.73 | 0.97 | in band | 0.15 | 0.74 | 1684 | 1911 | 1884 | 552 |
| isis1/on | 10747 | 0.36 | 0.67 | below | 0.25 | 0.44 | 10021 | 3053 | 3207 | 2314 |
| isis1/off | 10598 | 0.36 | 0.72 | below | 0.24 | 0.55 | 12492 | 4578 | 4032 | 2898 |
| all | 22338 | 0.37 | 0.71 | below | 0.24 | 0.51 | 10843 | 3734 | 3280 | 2359 |

### Starting value: `linear_0p5pct`

| Set / clutter | Points | Within 1 sigma | Within 2 sigma | G1 band | Random only | Debiased | Mean error (m) | Predicted bias (m) | Median total sigma (m) | Median random sigma (m) |
|---|---|---|---|---|---|---|---|---|---|---|
| chapman/on | 463 | 0.30 | 0.92 | below | 0.14 | 0.77 | 2670 | 2294 | 2008 | 942 |
| chapman/off | 530 | 0.72 | 0.90 | in band | 0.12 | 0.72 | 1684 | 1911 | 1715 | 509 |
| isis1/on | 10747 | 0.33 | 0.62 | below | 0.22 | 0.40 | 10021 | 3053 | 2919 | 1859 |
| isis1/off | 10598 | 0.34 | 0.66 | below | 0.21 | 0.50 | 12492 | 4578 | 3464 | 1794 |
| all | 22338 | 0.34 | 0.65 | below | 0.21 | 0.46 | 10843 | 3734 | 2950 | 1750 |

### ISIS-1 by scaling quality index and plasma frequency at the spacecraft (`quad_half_step`, clutter on and off together)

| Group | Points | Within 1 sigma | Random only |
|---|---|---|---|
| quality 4 | 8942 | 0.41 | 0.27 |
| quality 5 | 5650 | 0.39 | 0.28 |
| quality 6 | 3869 | 0.38 | 0.31 |
| quality 7 | 1595 | 0.31 | 0.24 |
| quality 8 | 1042 | 0.33 | 0.25 |
| quality 9 | 247 | 0.34 | 0.31 |
| f_N 0-1.5 MHz | 6137 | 0.37 | 0.31 |
| f_N 1.5-2.5 MHz | 6957 | 0.35 | 0.28 |
| f_N 2.5-4 MHz | 4703 | 0.36 | 0.25 |
| f_N >= 4 MHz | 3548 | 0.53 | 0.24 |

---

Run 2026-12-02T14:50:59+00:00.  Provenance is in `manifest.json` next to this file.  Rerunning `tss study wp6_coverage` from the same commit and the same configuration reproduces it.
