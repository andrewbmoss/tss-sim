# wp6_field_model_budget

WP6 P3: the coverage with the field-model term off and on, from the pinned coverage runs

Status: **implemented**.  Work packages: WP6.  Claims: C2.  Requirements: SCI-18, SCI-05, SCI-07.

Coverage of the retrieved heights by the total sigma, with the field-model term off and on, recomputed from the pinned `wp6_p6b_coverage_terms_off` (starting value `quad_half_step`).  Off must equal the pinned run.

| Cell | Case | Points | Within 1 | Within 2 | Beyond 3 | Too high, of outside 1 | Random | Debiased | Mean error (m) | Pred. bias (m) | Median total sigma (m) |
|---|---|---|---|---|---|---|---|---|---|---|---|
| chapman/off | off | 552 | 0.832 | 0.969 | 0.007 | 0.839 | 0.600 | 0.582 | 659 | -14 | 597 |
| chapman/off | on, one sigma (packaged) | 552 | 0.839 | 0.969 | 0.007 | 0.831 | 0.600 | 0.582 | 659 | -14 | 609 |
| chapman/off | on, 95.4 % | 552 | 0.844 | 0.969 | 0.007 | 0.826 | 0.600 | 0.582 | 659 | -14 | 634 |
| chapman/on | off | 466 | 0.554 | 0.869 | 0.034 | 0.779 | 0.536 | 0.515 | 473 | -213 | 1248 |
| chapman/on | on, one sigma (packaged) | 466 | 0.558 | 0.869 | 0.034 | 0.782 | 0.536 | 0.515 | 473 | -213 | 1253 |
| chapman/on | on, 95.4 % | 466 | 0.569 | 0.871 | 0.032 | 0.781 | 0.536 | 0.515 | 473 | -213 | 1263 |
| isis1/off | off | 11252 | 0.656 | 0.809 | 0.119 | 0.442 | 0.614 | 0.593 | 3550 | 949 | 2733 |
| isis1/off | on, one sigma (packaged) | 11252 | 0.656 | 0.810 | 0.118 | 0.442 | 0.614 | 0.593 | 3550 | 949 | 2735 |
| isis1/off | on, 95.4 % | 11252 | 0.658 | 0.811 | 0.117 | 0.442 | 0.614 | 0.593 | 3550 | 949 | 2738 |
| isis1/on | off | 11499 | 0.457 | 0.676 | 0.193 | 0.361 | 0.434 | 0.453 | 1765 | 84 | 2359 |
| isis1/on | on, one sigma (packaged) | 11499 | 0.457 | 0.676 | 0.193 | 0.361 | 0.434 | 0.453 | 1765 | 84 | 2361 |
| isis1/on | on, 95.4 % | 11499 | 0.458 | 0.677 | 0.192 | 0.360 | 0.434 | 0.453 | 1765 | 84 | 2365 |
| isis1 quality 4 | off | 9462 | 0.536 | 0.732 | 0.157 | 0.334 | 0.494 | 0.485 | 830 | 335 | 1946 |
| isis1 quality 4 | on, one sigma (packaged) | 9462 | 0.537 | 0.733 | 0.157 | 0.334 | 0.494 | 0.485 | 830 | 335 | 1948 |
| isis1 quality 4 | on, 95.4 % | 9462 | 0.538 | 0.734 | 0.155 | 0.334 | 0.494 | 0.485 | 830 | 335 | 1952 |
| isis1 quality 5 | off | 6030 | 0.541 | 0.740 | 0.155 | 0.376 | 0.510 | 0.519 | 1016 | 519 | 2462 |
| isis1 quality 5 | on, one sigma (packaged) | 6030 | 0.542 | 0.741 | 0.155 | 0.376 | 0.510 | 0.519 | 1016 | 519 | 2464 |
| isis1 quality 5 | on, 95.4 % | 6030 | 0.543 | 0.742 | 0.153 | 0.375 | 0.510 | 0.519 | 1016 | 519 | 2471 |
| isis1 quality 6 | off | 4166 | 0.575 | 0.747 | 0.146 | 0.448 | 0.547 | 0.561 | 3669 | 857 | 3422 |
| isis1 quality 6 | on, one sigma (packaged) | 4166 | 0.575 | 0.747 | 0.146 | 0.448 | 0.547 | 0.561 | 3669 | 857 | 3423 |
| isis1 quality 6 | on, 95.4 % | 4166 | 0.576 | 0.748 | 0.146 | 0.448 | 0.547 | 0.561 | 3669 | 857 | 3427 |
| isis1 quality 7 | off | 1721 | 0.629 | 0.787 | 0.155 | 0.476 | 0.619 | 0.616 | 2565 | 466 | 3387 |
| isis1 quality 7 | on, one sigma (packaged) | 1721 | 0.629 | 0.787 | 0.155 | 0.476 | 0.619 | 0.616 | 2565 | 466 | 3388 |
| isis1 quality 7 | on, 95.4 % | 1721 | 0.630 | 0.788 | 0.153 | 0.476 | 0.619 | 0.616 | 2565 | 466 | 3391 |
| isis1 quality 8 | off | 1105 | 0.604 | 0.761 | 0.169 | 0.612 | 0.592 | 0.567 | 22119 | 688 | 3208 |
| isis1 quality 8 | on, one sigma (packaged) | 1105 | 0.604 | 0.761 | 0.169 | 0.612 | 0.592 | 0.567 | 22119 | 688 | 3208 |
| isis1 quality 8 | on, 95.4 % | 1105 | 0.605 | 0.761 | 0.169 | 0.611 | 0.592 | 0.567 | 22119 | 688 | 3209 |
| isis1 quality 9 | off | 267 | 0.558 | 0.652 | 0.277 | 0.797 | 0.551 | 0.573 | 7927 | 759 | 3611 |
| isis1 quality 9 | on, one sigma (packaged) | 267 | 0.558 | 0.652 | 0.277 | 0.797 | 0.551 | 0.573 | 7927 | 759 | 3612 |
| isis1 quality 9 | on, 95.4 % | 267 | 0.562 | 0.652 | 0.277 | 0.803 | 0.551 | 0.573 | 7927 | 759 | 3614 |
| isis1 f_N 0-1.5 MHz | off | 6558 | 0.557 | 0.734 | 0.167 | 0.509 | 0.543 | 0.546 | 9559 | 1035 | 4128 |
| isis1 f_N 0-1.5 MHz | on, one sigma (packaged) | 6558 | 0.557 | 0.734 | 0.167 | 0.509 | 0.543 | 0.546 | 9559 | 1035 | 4129 |
| isis1 f_N 0-1.5 MHz | on, 95.4 % | 6558 | 0.558 | 0.734 | 0.166 | 0.509 | 0.543 | 0.546 | 9559 | 1035 | 4132 |
| isis1 f_N 1.5-2.5 MHz | off | 7537 | 0.546 | 0.723 | 0.163 | 0.316 | 0.524 | 0.533 | -193 | 660 | 2902 |
| isis1 f_N 1.5-2.5 MHz | on, one sigma (packaged) | 7537 | 0.546 | 0.724 | 0.163 | 0.316 | 0.524 | 0.533 | -193 | 660 | 2903 |
| isis1 f_N 1.5-2.5 MHz | on, 95.4 % | 7537 | 0.546 | 0.725 | 0.162 | 0.316 | 0.524 | 0.533 | -193 | 660 | 2909 |
| isis1 f_N 2.5-4 MHz | off | 4935 | 0.541 | 0.756 | 0.142 | 0.373 | 0.513 | 0.531 | -15 | 170 | 1965 |
| isis1 f_N 2.5-4 MHz | on, one sigma (packaged) | 4935 | 0.542 | 0.757 | 0.142 | 0.374 | 0.513 | 0.531 | -15 | 170 | 1966 |
| isis1 f_N 2.5-4 MHz | on, 95.4 % | 4935 | 0.544 | 0.758 | 0.141 | 0.374 | 0.513 | 0.531 | -15 | 170 | 1971 |
| isis1 f_N >= 4 MHz | off | 3721 | 0.589 | 0.773 | 0.142 | 0.367 | 0.498 | 0.450 | -248 | -259 | 1056 |
| isis1 f_N >= 4 MHz | on, one sigma (packaged) | 3721 | 0.590 | 0.774 | 0.142 | 0.367 | 0.498 | 0.450 | -248 | -259 | 1062 |
| isis1 f_N >= 4 MHz | on, 95.4 % | 3721 | 0.594 | 0.777 | 0.139 | 0.364 | 0.498 | 0.450 | -248 | -259 | 1074 |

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
| chapman/off | 0.8315 | 0.8315 | 0.9692 | 0.9692 |
| chapman/on | 0.5536 | 0.5536 | 0.8691 | 0.8691 |
| isis1/off | 0.6558 | 0.6558 | 0.8091 | 0.8091 |
| isis1/on | 0.4566 | 0.4566 | 0.6756 | 0.6756 |

The term is a magnitude: the predicted bias is the same in every case.  Route two (`tab:wp6routetwo`) uses the random sigma `alt_sigma_m`, which the term never enters, and the field error is common to two passes of one ground track (I5).

---

Run 2026-12-25T07:02:33+00:00.  Provenance is in `manifest.json` next to this file.  Rerunning `tss study wp6_field_model_budget` from the same commit and the same configuration reproduces it.
