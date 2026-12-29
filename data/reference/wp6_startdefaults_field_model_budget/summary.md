# wp6_field_model_budget

WP6 P3: the coverage with the field-model term off and on, from the pinned coverage runs

Status: **implemented**.  Work packages: WP6.  Claims: C2.  Requirements: SCI-18, SCI-05, SCI-07.

Coverage of the retrieved heights by the total sigma, with the field-model term off and on, recomputed from the pinned `wp6_startdefaults_coverage_terms_off` (starting value `quad_half_step`).  Off must equal the pinned run.

| Cell | Case | Points | Within 1 | Within 2 | Beyond 3 | Too high, of outside 1 | Random | Debiased | Mean error (m) | Pred. bias (m) | Median total sigma (m) |
|---|---|---|---|---|---|---|---|---|---|---|---|
| chapman/off | off | 552 | 0.752 | 0.960 | 0.009 | 0.891 | 0.514 | 0.491 | 659 | -34 | 520 |
| chapman/off | on, one sigma (packaged) | 552 | 0.757 | 0.960 | 0.009 | 0.888 | 0.514 | 0.491 | 659 | -34 | 532 |
| chapman/off | on, 95.4 % | 552 | 0.770 | 0.960 | 0.009 | 0.882 | 0.514 | 0.491 | 659 | -34 | 563 |
| chapman/on | off | 466 | 0.536 | 0.861 | 0.036 | 0.787 | 0.515 | 0.494 | 473 | -213 | 1208 |
| chapman/on | on, one sigma (packaged) | 466 | 0.539 | 0.865 | 0.036 | 0.786 | 0.515 | 0.494 | 473 | -213 | 1215 |
| chapman/on | on, 95.4 % | 466 | 0.547 | 0.867 | 0.034 | 0.787 | 0.515 | 0.494 | 473 | -213 | 1228 |
| isis1/off | off | 11167 | 0.627 | 0.802 | 0.125 | 0.474 | 0.572 | 0.555 | 3560 | 924 | 2381 |
| isis1/off | on, one sigma (packaged) | 11167 | 0.628 | 0.803 | 0.125 | 0.473 | 0.572 | 0.555 | 3560 | 924 | 2383 |
| isis1/off | on, 95.4 % | 11167 | 0.630 | 0.804 | 0.123 | 0.473 | 0.572 | 0.555 | 3560 | 924 | 2387 |
| isis1/on | off | 11424 | 0.436 | 0.659 | 0.204 | 0.377 | 0.413 | 0.430 | 1784 | 80 | 2202 |
| isis1/on | on, one sigma (packaged) | 11424 | 0.437 | 0.660 | 0.203 | 0.376 | 0.413 | 0.430 | 1784 | 80 | 2203 |
| isis1/on | on, 95.4 % | 11424 | 0.438 | 0.661 | 0.202 | 0.376 | 0.413 | 0.430 | 1784 | 80 | 2208 |
| isis1 quality 4 | off | 9430 | 0.516 | 0.720 | 0.166 | 0.353 | 0.463 | 0.455 | 839 | 325 | 1775 |
| isis1 quality 4 | on, one sigma (packaged) | 9430 | 0.517 | 0.720 | 0.165 | 0.352 | 0.463 | 0.455 | 839 | 325 | 1777 |
| isis1 quality 4 | on, 95.4 % | 9430 | 0.519 | 0.722 | 0.163 | 0.351 | 0.463 | 0.455 | 839 | 325 | 1785 |
| isis1 quality 5 | off | 5998 | 0.509 | 0.721 | 0.169 | 0.402 | 0.473 | 0.485 | 1011 | 499 | 2184 |
| isis1 quality 5 | on, one sigma (packaged) | 5998 | 0.510 | 0.721 | 0.168 | 0.402 | 0.473 | 0.485 | 1011 | 499 | 2187 |
| isis1 quality 5 | on, 95.4 % | 5998 | 0.510 | 0.724 | 0.166 | 0.402 | 0.473 | 0.485 | 1011 | 499 | 2192 |
| isis1 quality 6 | off | 4123 | 0.547 | 0.740 | 0.154 | 0.486 | 0.519 | 0.529 | 3761 | 842 | 3145 |
| isis1 quality 6 | on, one sigma (packaged) | 4123 | 0.547 | 0.740 | 0.154 | 0.485 | 0.519 | 0.529 | 3761 | 842 | 3146 |
| isis1 quality 6 | on, 95.4 % | 4123 | 0.548 | 0.741 | 0.153 | 0.484 | 0.519 | 0.529 | 3761 | 842 | 3148 |
| isis1 quality 7 | off | 1682 | 0.612 | 0.791 | 0.151 | 0.491 | 0.598 | 0.593 | 2510 | 450 | 3238 |
| isis1 quality 7 | on, one sigma (packaged) | 1682 | 0.613 | 0.792 | 0.150 | 0.490 | 0.598 | 0.593 | 2510 | 450 | 3239 |
| isis1 quality 7 | on, 95.4 % | 1682 | 0.614 | 0.793 | 0.147 | 0.489 | 0.598 | 0.593 | 2510 | 450 | 3242 |
| isis1 quality 8 | off | 1090 | 0.602 | 0.772 | 0.166 | 0.604 | 0.587 | 0.551 | 22211 | 664 | 3109 |
| isis1 quality 8 | on, one sigma (packaged) | 1090 | 0.602 | 0.772 | 0.166 | 0.604 | 0.587 | 0.551 | 22211 | 664 | 3110 |
| isis1 quality 8 | on, 95.4 % | 1090 | 0.603 | 0.772 | 0.166 | 0.603 | 0.587 | 0.551 | 22211 | 664 | 3112 |
| isis1 quality 9 | off | 268 | 0.485 | 0.590 | 0.287 | 0.826 | 0.478 | 0.481 | 8302 | 827 | 3427 |
| isis1 quality 9 | on, one sigma (packaged) | 268 | 0.485 | 0.590 | 0.287 | 0.826 | 0.478 | 0.481 | 8302 | 827 | 3428 |
| isis1 quality 9 | on, 95.4 % | 268 | 0.485 | 0.590 | 0.287 | 0.826 | 0.478 | 0.481 | 8302 | 827 | 3431 |
| isis1 f_N 0-1.5 MHz | off | 6487 | 0.532 | 0.724 | 0.172 | 0.533 | 0.516 | 0.520 | 9676 | 1030 | 3877 |
| isis1 f_N 0-1.5 MHz | on, one sigma (packaged) | 6487 | 0.532 | 0.725 | 0.172 | 0.533 | 0.516 | 0.520 | 9676 | 1030 | 3878 |
| isis1 f_N 0-1.5 MHz | on, 95.4 % | 6487 | 0.533 | 0.725 | 0.172 | 0.532 | 0.516 | 0.520 | 9676 | 1030 | 3882 |
| isis1 f_N 1.5-2.5 MHz | off | 7467 | 0.519 | 0.711 | 0.178 | 0.344 | 0.495 | 0.502 | -244 | 648 | 2633 |
| isis1 f_N 1.5-2.5 MHz | on, one sigma (packaged) | 7467 | 0.519 | 0.712 | 0.178 | 0.344 | 0.495 | 0.502 | -244 | 648 | 2636 |
| isis1 f_N 1.5-2.5 MHz | on, 95.4 % | 7467 | 0.520 | 0.712 | 0.176 | 0.343 | 0.495 | 0.502 | -244 | 648 | 2640 |
| isis1 f_N 2.5-4 MHz | off | 4916 | 0.515 | 0.739 | 0.149 | 0.401 | 0.482 | 0.500 | 22 | 152 | 1805 |
| isis1 f_N 2.5-4 MHz | on, one sigma (packaged) | 4916 | 0.516 | 0.740 | 0.147 | 0.401 | 0.482 | 0.500 | 22 | 152 | 1809 |
| isis1 f_N 2.5-4 MHz | on, 95.4 % | 4916 | 0.518 | 0.742 | 0.145 | 0.400 | 0.482 | 0.500 | 22 | 152 | 1815 |
| isis1 f_N >= 4 MHz | off | 3721 | 0.572 | 0.765 | 0.147 | 0.371 | 0.456 | 0.410 | -248 | -279 | 988 |
| isis1 f_N >= 4 MHz | on, one sigma (packaged) | 3721 | 0.574 | 0.766 | 0.146 | 0.368 | 0.456 | 0.410 | -248 | -279 | 994 |
| isis1 f_N >= 4 MHz | on, 95.4 % | 3721 | 0.578 | 0.769 | 0.142 | 0.366 | 0.456 | 0.410 | -248 | -279 | 1005 |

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
| chapman/on | 0.5365 | 0.5365 | 0.8605 | 0.8605 |
| isis1/off | 0.6273 | 0.6273 | 0.8022 | 0.8022 |
| isis1/on | 0.4363 | 0.4363 | 0.6594 | 0.6594 |

The term is a magnitude: the predicted bias is the same in every case.  Route two (`tab:wp6routetwo`) uses the random sigma `alt_sigma_m`, which the term never enters, and the field error is common to two passes of one ground track (I5).

---

Run 2026-12-29T17:58:07+00:00.  Provenance is in `manifest.json` next to this file.  Rerunning `tss study wp6_field_model_budget` from the same commit and the same configuration reproduces it.
