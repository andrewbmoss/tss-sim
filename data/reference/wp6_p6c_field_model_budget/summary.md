# wp6_field_model_budget

WP6 P3: the coverage with the field-model term off and on, from the pinned coverage runs

Status: **implemented**.  Work packages: WP6.  Claims: C2.  Requirements: SCI-18, SCI-05, SCI-07.

Coverage of the retrieved heights by the total sigma, with the field-model term off and on, recomputed from the pinned `wp6_p6c_coverage_terms_off` (starting value `quad_half_step`).  Off must equal the pinned run.

| Cell | Case | Points | Within 1 | Within 2 | Beyond 3 | Too high, of outside 1 | Random | Debiased | Mean error (m) | Pred. bias (m) | Median total sigma (m) |
|---|---|---|---|---|---|---|---|---|---|---|---|
| chapman/off | off | 552 | 0.752 | 0.960 | 0.009 | 0.891 | 0.514 | 0.493 | 659 | -33 | 520 |
| chapman/off | on, one sigma (packaged) | 552 | 0.759 | 0.960 | 0.009 | 0.887 | 0.514 | 0.493 | 659 | -33 | 532 |
| chapman/off | on, 95.4 % | 552 | 0.770 | 0.960 | 0.009 | 0.882 | 0.514 | 0.493 | 659 | -33 | 562 |
| chapman/on | off | 466 | 0.539 | 0.861 | 0.036 | 0.786 | 0.515 | 0.491 | 473 | -213 | 1211 |
| chapman/on | on, one sigma (packaged) | 466 | 0.543 | 0.863 | 0.036 | 0.789 | 0.515 | 0.491 | 473 | -213 | 1215 |
| chapman/on | on, 95.4 % | 466 | 0.549 | 0.867 | 0.032 | 0.790 | 0.515 | 0.491 | 473 | -213 | 1230 |
| isis1/off | off | 11252 | 0.627 | 0.800 | 0.127 | 0.473 | 0.572 | 0.556 | 3550 | 931 | 2395 |
| isis1/off | on, one sigma (packaged) | 11252 | 0.628 | 0.801 | 0.126 | 0.471 | 0.572 | 0.556 | 3550 | 931 | 2396 |
| isis1/off | on, 95.4 % | 11252 | 0.629 | 0.802 | 0.125 | 0.471 | 0.572 | 0.556 | 3550 | 931 | 2400 |
| isis1/on | off | 11499 | 0.437 | 0.660 | 0.202 | 0.374 | 0.415 | 0.432 | 1765 | 83 | 2220 |
| isis1/on | on, one sigma (packaged) | 11499 | 0.438 | 0.661 | 0.202 | 0.374 | 0.415 | 0.432 | 1765 | 83 | 2223 |
| isis1/on | on, 95.4 % | 11499 | 0.439 | 0.663 | 0.201 | 0.373 | 0.415 | 0.432 | 1765 | 83 | 2228 |
| isis1 quality 4 | off | 9462 | 0.516 | 0.720 | 0.165 | 0.353 | 0.463 | 0.455 | 830 | 325 | 1789 |
| isis1 quality 4 | on, one sigma (packaged) | 9462 | 0.516 | 0.721 | 0.164 | 0.352 | 0.463 | 0.455 | 830 | 325 | 1791 |
| isis1 quality 4 | on, 95.4 % | 9462 | 0.518 | 0.722 | 0.162 | 0.352 | 0.463 | 0.455 | 830 | 325 | 1797 |
| isis1 quality 5 | off | 6030 | 0.510 | 0.721 | 0.168 | 0.405 | 0.474 | 0.487 | 1016 | 506 | 2200 |
| isis1 quality 5 | on, one sigma (packaged) | 6030 | 0.510 | 0.723 | 0.167 | 0.404 | 0.474 | 0.487 | 1016 | 506 | 2202 |
| isis1 quality 5 | on, 95.4 % | 6030 | 0.511 | 0.725 | 0.165 | 0.403 | 0.474 | 0.487 | 1016 | 506 | 2208 |
| isis1 quality 6 | off | 4166 | 0.545 | 0.738 | 0.157 | 0.473 | 0.517 | 0.532 | 3669 | 850 | 3152 |
| isis1 quality 6 | on, one sigma (packaged) | 4166 | 0.546 | 0.738 | 0.156 | 0.472 | 0.517 | 0.532 | 3669 | 850 | 3153 |
| isis1 quality 6 | on, 95.4 % | 4166 | 0.547 | 0.738 | 0.156 | 0.472 | 0.517 | 0.532 | 3669 | 850 | 3158 |
| isis1 quality 7 | off | 1721 | 0.608 | 0.784 | 0.159 | 0.488 | 0.593 | 0.591 | 2565 | 465 | 3242 |
| isis1 quality 7 | on, one sigma (packaged) | 1721 | 0.609 | 0.784 | 0.158 | 0.487 | 0.593 | 0.591 | 2565 | 465 | 3243 |
| isis1 quality 7 | on, 95.4 % | 1721 | 0.610 | 0.784 | 0.157 | 0.487 | 0.593 | 0.591 | 2565 | 465 | 3245 |
| isis1 quality 8 | off | 1105 | 0.600 | 0.761 | 0.169 | 0.611 | 0.586 | 0.554 | 22119 | 688 | 3139 |
| isis1 quality 8 | on, one sigma (packaged) | 1105 | 0.600 | 0.761 | 0.169 | 0.611 | 0.586 | 0.554 | 22119 | 688 | 3141 |
| isis1 quality 8 | on, 95.4 % | 1105 | 0.602 | 0.761 | 0.169 | 0.609 | 0.586 | 0.554 | 22119 | 688 | 3146 |
| isis1 quality 9 | off | 267 | 0.558 | 0.648 | 0.277 | 0.797 | 0.551 | 0.554 | 7927 | 758 | 3472 |
| isis1 quality 9 | on, one sigma (packaged) | 267 | 0.558 | 0.648 | 0.277 | 0.797 | 0.551 | 0.554 | 7927 | 758 | 3473 |
| isis1 quality 9 | on, 95.4 % | 267 | 0.558 | 0.648 | 0.277 | 0.797 | 0.551 | 0.554 | 7927 | 758 | 3476 |
| isis1 f_N 0-1.5 MHz | off | 6558 | 0.534 | 0.728 | 0.174 | 0.524 | 0.518 | 0.523 | 9559 | 1029 | 3861 |
| isis1 f_N 0-1.5 MHz | on, one sigma (packaged) | 6558 | 0.534 | 0.728 | 0.173 | 0.524 | 0.518 | 0.523 | 9559 | 1029 | 3862 |
| isis1 f_N 0-1.5 MHz | on, 95.4 % | 6558 | 0.534 | 0.728 | 0.173 | 0.524 | 0.518 | 0.523 | 9559 | 1029 | 3863 |
| isis1 f_N 1.5-2.5 MHz | off | 7537 | 0.520 | 0.708 | 0.178 | 0.346 | 0.495 | 0.504 | -193 | 655 | 2654 |
| isis1 f_N 1.5-2.5 MHz | on, one sigma (packaged) | 7537 | 0.520 | 0.709 | 0.177 | 0.346 | 0.495 | 0.504 | -193 | 655 | 2656 |
| isis1 f_N 1.5-2.5 MHz | on, 95.4 % | 7537 | 0.520 | 0.709 | 0.176 | 0.346 | 0.495 | 0.504 | -193 | 655 | 2660 |
| isis1 f_N 2.5-4 MHz | off | 4935 | 0.513 | 0.737 | 0.150 | 0.399 | 0.481 | 0.500 | -15 | 157 | 1822 |
| isis1 f_N 2.5-4 MHz | on, one sigma (packaged) | 4935 | 0.515 | 0.739 | 0.149 | 0.397 | 0.481 | 0.500 | -15 | 157 | 1825 |
| isis1 f_N 2.5-4 MHz | on, 95.4 % | 4935 | 0.517 | 0.741 | 0.148 | 0.397 | 0.481 | 0.500 | -15 | 157 | 1831 |
| isis1 f_N >= 4 MHz | off | 3721 | 0.573 | 0.766 | 0.145 | 0.372 | 0.457 | 0.413 | -248 | -277 | 991 |
| isis1 f_N >= 4 MHz | on, one sigma (packaged) | 3721 | 0.575 | 0.767 | 0.144 | 0.369 | 0.457 | 0.413 | -248 | -277 | 996 |
| isis1 f_N >= 4 MHz | on, 95.4 % | 3721 | 0.578 | 0.770 | 0.141 | 0.367 | 0.457 | 0.413 | -248 | -277 | 1007 |

### The term by set (one sigma)

| Set / clutter | Runs | Angle at the spacecraft (deg) | Term (m) |
|---|---|---|---|
| chapman/off | 30 | 11.4 to 84.0 | 26 to 121 |
| chapman/on | 30 | 11.4 to 84.0 | 26 to 121 |
| isis1/off | 400 | 0.2 to 90.0 | 14 to 121 |
| isis1/on | 400 | 0.2 to 90.0 | 14 to 121 |

### Check: the case `off` against the pinned run's own metrics

| Cell | Within 1, pinned | Within 1, here | Within 2, pinned | Within 2, here |
|---|---|---|---|---|
| chapman/off | 0.7518 | 0.7518 | 0.9601 | 0.9601 |
| chapman/on | 0.5386 | 0.5386 | 0.8605 | 0.8605 |
| isis1/off | 0.6266 | 0.6266 | 0.8001 | 0.8001 |
| isis1/on | 0.4373 | 0.4373 | 0.6604 | 0.6604 |

The term is a magnitude: the predicted bias is the same in every case.  Route two (`tab:wp6routetwo`) uses the random sigma `alt_sigma_m`, which the term never enters, and the field error is common to two passes of one ground track (I5).

---

Run 2026-12-26T02:30:45+00:00.  Provenance is in `manifest.json` next to this file.  Rerunning `tss study wp6_field_model_budget` from the same commit and the same configuration reproduces it.
