# wp6_field_model_budget

WP6 P3: the coverage with the field-model term off and on, from the pinned coverage runs

Status: **implemented**.  Work packages: WP6.  Claims: C2.  Requirements: SCI-18, SCI-05, SCI-07.

Coverage of the retrieved heights by the total sigma, with the field-model term off and on, recomputed from the pinned `wp5_rebaseline_coverage_terms_off` (starting value `quad_half_step`).  Off must equal the pinned run.

| Cell | Case | Points | Within 1 | Within 2 | Beyond 3 | Too high, of outside 1 | Random | Debiased | Mean error (m) | Pred. bias (m) | Median total sigma (m) |
|---|---|---|---|---|---|---|---|---|---|---|---|
| chapman/off | off | 553 | 0.913 | 0.996 | 0.000 | 0.792 | 0.593 | 0.895 | 474 | -143 | 1092 |
| chapman/off | on, one sigma (packaged) | 553 | 0.913 | 0.996 | 0.000 | 0.792 | 0.593 | 0.895 | 474 | -143 | 1099 |
| chapman/off | on, 95.4 % | 553 | 0.917 | 0.996 | 0.000 | 0.826 | 0.593 | 0.895 | 474 | -143 | 1114 |
| chapman/on | off | 469 | 0.650 | 0.921 | 0.013 | 0.787 | 0.501 | 0.567 | 712 | -231 | 1582 |
| chapman/on | on, one sigma (packaged) | 469 | 0.652 | 0.921 | 0.013 | 0.785 | 0.501 | 0.567 | 712 | -231 | 1586 |
| chapman/on | on, 95.4 % | 469 | 0.655 | 0.928 | 0.013 | 0.784 | 0.501 | 0.567 | 712 | -231 | 1596 |
| isis1/off | off | 11553 | 0.604 | 0.818 | 0.107 | 0.794 | 0.503 | 0.569 | 6208 | 660 | 2881 |
| isis1/off | on, one sigma (packaged) | 11553 | 0.604 | 0.818 | 0.107 | 0.794 | 0.503 | 0.569 | 6208 | 660 | 2882 |
| isis1/off | on, 95.4 % | 11553 | 0.605 | 0.818 | 0.107 | 0.794 | 0.503 | 0.569 | 6208 | 660 | 2885 |
| isis1/on | off | 11634 | 0.455 | 0.741 | 0.142 | 0.606 | 0.394 | 0.438 | 4534 | -14 | 2448 |
| isis1/on | on, one sigma (packaged) | 11634 | 0.455 | 0.741 | 0.142 | 0.607 | 0.394 | 0.438 | 4534 | -14 | 2450 |
| isis1/on | on, 95.4 % | 11634 | 0.456 | 0.742 | 0.141 | 0.607 | 0.394 | 0.438 | 4534 | -14 | 2453 |
| isis1 quality 4 | off | 9688 | 0.557 | 0.786 | 0.115 | 0.589 | 0.451 | 0.520 | 2880 | 203 | 2126 |
| isis1 quality 4 | on, one sigma (packaged) | 9688 | 0.557 | 0.786 | 0.115 | 0.589 | 0.451 | 0.520 | 2880 | 203 | 2128 |
| isis1 quality 4 | on, 95.4 % | 9688 | 0.559 | 0.786 | 0.115 | 0.589 | 0.451 | 0.520 | 2880 | 203 | 2133 |
| isis1 quality 5 | off | 6132 | 0.536 | 0.790 | 0.112 | 0.673 | 0.454 | 0.518 | 3519 | 316 | 2535 |
| isis1 quality 5 | on, one sigma (packaged) | 6132 | 0.536 | 0.790 | 0.112 | 0.673 | 0.454 | 0.518 | 3519 | 316 | 2537 |
| isis1 quality 5 | on, 95.4 % | 6132 | 0.537 | 0.791 | 0.112 | 0.673 | 0.454 | 0.518 | 3519 | 316 | 2541 |
| isis1 quality 6 | off | 4230 | 0.498 | 0.775 | 0.135 | 0.764 | 0.445 | 0.477 | 7325 | 561 | 3549 |
| isis1 quality 6 | on, one sigma (packaged) | 4230 | 0.498 | 0.775 | 0.135 | 0.764 | 0.445 | 0.477 | 7325 | 561 | 3551 |
| isis1 quality 6 | on, 95.4 % | 4230 | 0.499 | 0.775 | 0.135 | 0.764 | 0.445 | 0.477 | 7325 | 561 | 3554 |
| isis1 quality 7 | off | 1742 | 0.468 | 0.741 | 0.138 | 0.833 | 0.434 | 0.462 | 6641 | 289 | 3413 |
| isis1 quality 7 | on, one sigma (packaged) | 1742 | 0.468 | 0.741 | 0.138 | 0.833 | 0.434 | 0.462 | 6641 | 289 | 3414 |
| isis1 quality 7 | on, 95.4 % | 1742 | 0.468 | 0.741 | 0.138 | 0.833 | 0.434 | 0.462 | 6641 | 289 | 3417 |
| isis1 quality 8 | off | 1126 | 0.496 | 0.776 | 0.163 | 0.875 | 0.440 | 0.477 | 25904 | 482 | 3493 |
| isis1 quality 8 | on, one sigma (packaged) | 1126 | 0.496 | 0.776 | 0.163 | 0.875 | 0.440 | 0.477 | 25904 | 482 | 3494 |
| isis1 quality 8 | on, 95.4 % | 1126 | 0.497 | 0.777 | 0.162 | 0.875 | 0.440 | 0.477 | 25904 | 482 | 3496 |
| isis1 quality 9 | off | 269 | 0.372 | 0.613 | 0.320 | 0.893 | 0.357 | 0.364 | 12166 | 484 | 3745 |
| isis1 quality 9 | on, one sigma (packaged) | 269 | 0.372 | 0.613 | 0.320 | 0.893 | 0.357 | 0.364 | 12166 | 484 | 3746 |
| isis1 quality 9 | on, 95.4 % | 269 | 0.372 | 0.613 | 0.320 | 0.893 | 0.357 | 0.364 | 12166 | 484 | 3748 |
| isis1 f_N 0-1.5 MHz | off | 6652 | 0.492 | 0.725 | 0.171 | 0.812 | 0.453 | 0.486 | 13954 | 729 | 4127 |
| isis1 f_N 0-1.5 MHz | on, one sigma (packaged) | 6652 | 0.492 | 0.725 | 0.171 | 0.812 | 0.453 | 0.486 | 13954 | 729 | 4128 |
| isis1 f_N 0-1.5 MHz | on, 95.4 % | 6652 | 0.493 | 0.726 | 0.171 | 0.812 | 0.453 | 0.486 | 13954 | 729 | 4130 |
| isis1 f_N 1.5-2.5 MHz | off | 7657 | 0.493 | 0.786 | 0.115 | 0.670 | 0.436 | 0.482 | 2837 | 481 | 2964 |
| isis1 f_N 1.5-2.5 MHz | on, one sigma (packaged) | 7657 | 0.494 | 0.786 | 0.115 | 0.670 | 0.436 | 0.482 | 2837 | 481 | 2966 |
| isis1 f_N 1.5-2.5 MHz | on, 95.4 % | 7657 | 0.495 | 0.786 | 0.115 | 0.669 | 0.436 | 0.482 | 2837 | 481 | 2970 |
| isis1 f_N 2.5-4 MHz | off | 5048 | 0.529 | 0.792 | 0.115 | 0.645 | 0.438 | 0.485 | 1736 | 35 | 2124 |
| isis1 f_N 2.5-4 MHz | on, one sigma (packaged) | 5048 | 0.530 | 0.792 | 0.115 | 0.646 | 0.438 | 0.485 | 1736 | 35 | 2126 |
| isis1 f_N 2.5-4 MHz | on, 95.4 % | 5048 | 0.531 | 0.793 | 0.114 | 0.646 | 0.438 | 0.485 | 1736 | 35 | 2131 |
| isis1 f_N >= 4 MHz | off | 3830 | 0.664 | 0.842 | 0.075 | 0.471 | 0.477 | 0.601 | 303 | -327 | 1401 |
| isis1 f_N >= 4 MHz | on, one sigma (packaged) | 3830 | 0.664 | 0.842 | 0.075 | 0.471 | 0.477 | 0.601 | 303 | -327 | 1405 |
| isis1 f_N >= 4 MHz | on, 95.4 % | 3830 | 0.665 | 0.842 | 0.075 | 0.472 | 0.477 | 0.601 | 303 | -327 | 1414 |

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
| chapman/off | 0.9132 | 0.9132 | 0.9964 | 0.9964 |
| chapman/on | 0.6503 | 0.6503 | 0.9211 | 0.9211 |
| isis1/off | 0.6036 | 0.6036 | 0.8175 | 0.8175 |
| isis1/on | 0.4547 | 0.4547 | 0.7406 | 0.7406 |

The term is a magnitude: the predicted bias is the same in every case.  Route two (`tab:wp6routetwo`) uses the random sigma `alt_sigma_m`, which the term never enters, and the field error is common to two passes of one ground track (I5).

---

Run 2026-12-17T06:47:27+00:00.  Provenance is in `manifest.json` next to this file.  Rerunning `tss study wp6_field_model_budget` from the same commit and the same configuration reproduces it.
