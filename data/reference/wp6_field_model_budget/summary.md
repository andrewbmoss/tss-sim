# wp6_field_model_budget

WP6 P3: the coverage with the field-model term off and on, from the pinned coverage runs

Status: **implemented**.  Work packages: WP6.  Claims: C2.  Requirements: SCI-18, SCI-05, SCI-07.

Coverage of the retrieved heights by the total sigma, with the field-model term off and on, recomputed from the pinned `trk_both_coverage` (starting value `quad_half_step`).  Off must equal the pinned run.

| Cell | Case | Points | Within 1 | Within 2 | Beyond 3 | Too high, of outside 1 | Random | Debiased | Mean error (m) | Pred. bias (m) | Median total sigma (m) |
|---|---|---|---|---|---|---|---|---|---|---|---|
| chapman/off | off | 535 | 0.836 | 0.983 | 0.011 | 0.636 | 0.510 | 0.826 | 74 | 51 | 1020 |
| chapman/off | on, one sigma (packaged) | 535 | 0.836 | 0.983 | 0.011 | 0.636 | 0.510 | 0.826 | 74 | 51 | 1026 |
| chapman/off | on, 95.4 % | 535 | 0.836 | 0.983 | 0.011 | 0.636 | 0.510 | 0.826 | 74 | 51 | 1042 |
| chapman/on | off | 464 | 0.627 | 0.927 | 0.011 | 0.855 | 0.504 | 0.636 | 916 | 48 | 1533 |
| chapman/on | on, one sigma (packaged) | 464 | 0.627 | 0.929 | 0.011 | 0.855 | 0.504 | 0.636 | 916 | 48 | 1538 |
| chapman/on | on, 95.4 % | 464 | 0.634 | 0.931 | 0.011 | 0.859 | 0.504 | 0.636 | 916 | 48 | 1547 |
| isis1/off | off | 10777 | 0.589 | 0.800 | 0.122 | 0.859 | 0.490 | 0.597 | 9000 | 1550 | 3405 |
| isis1/off | on, one sigma (packaged) | 10777 | 0.589 | 0.800 | 0.121 | 0.859 | 0.490 | 0.597 | 9000 | 1550 | 3407 |
| isis1/off | on, 95.4 % | 10777 | 0.590 | 0.801 | 0.121 | 0.859 | 0.490 | 0.597 | 9000 | 1550 | 3411 |
| isis1/on | off | 10855 | 0.442 | 0.717 | 0.161 | 0.734 | 0.389 | 0.450 | 7679 | 575 | 2498 |
| isis1/on | on, one sigma (packaged) | 10855 | 0.442 | 0.718 | 0.161 | 0.734 | 0.389 | 0.450 | 7679 | 575 | 2500 |
| isis1/on | on, 95.4 % | 10855 | 0.443 | 0.718 | 0.160 | 0.734 | 0.389 | 0.450 | 7679 | 575 | 2505 |
| isis1 quality 4 | off | 9069 | 0.534 | 0.767 | 0.123 | 0.714 | 0.436 | 0.537 | 4370 | 999 | 2130 |
| isis1 quality 4 | on, one sigma (packaged) | 9069 | 0.534 | 0.768 | 0.122 | 0.714 | 0.436 | 0.537 | 4370 | 999 | 2131 |
| isis1 quality 4 | on, 95.4 % | 9069 | 0.535 | 0.768 | 0.122 | 0.714 | 0.436 | 0.537 | 4370 | 999 | 2137 |
| isis1 quality 5 | off | 5721 | 0.523 | 0.780 | 0.127 | 0.778 | 0.446 | 0.540 | 5864 | 1136 | 2844 |
| isis1 quality 5 | on, one sigma (packaged) | 5721 | 0.523 | 0.780 | 0.127 | 0.778 | 0.446 | 0.540 | 5864 | 1136 | 2846 |
| isis1 quality 5 | on, 95.4 % | 5721 | 0.524 | 0.781 | 0.127 | 0.778 | 0.446 | 0.540 | 5864 | 1136 | 2851 |
| isis1 quality 6 | off | 3912 | 0.501 | 0.749 | 0.159 | 0.853 | 0.456 | 0.503 | 10887 | 1253 | 3941 |
| isis1 quality 6 | on, one sigma (packaged) | 3912 | 0.501 | 0.749 | 0.159 | 0.853 | 0.456 | 0.503 | 10887 | 1253 | 3941 |
| isis1 quality 6 | on, 95.4 % | 3912 | 0.501 | 0.751 | 0.159 | 0.853 | 0.456 | 0.503 | 10887 | 1253 | 3943 |
| isis1 quality 7 | off | 1629 | 0.483 | 0.718 | 0.187 | 0.899 | 0.436 | 0.491 | 11785 | 618 | 3552 |
| isis1 quality 7 | on, one sigma (packaged) | 1629 | 0.483 | 0.718 | 0.187 | 0.899 | 0.436 | 0.491 | 11785 | 618 | 3553 |
| isis1 quality 7 | on, 95.4 % | 1629 | 0.483 | 0.718 | 0.187 | 0.899 | 0.436 | 0.491 | 11785 | 618 | 3556 |
| isis1 quality 8 | off | 1051 | 0.431 | 0.686 | 0.229 | 0.928 | 0.382 | 0.451 | 39297 | 1117 | 3887 |
| isis1 quality 8 | on, one sigma (packaged) | 1051 | 0.431 | 0.686 | 0.229 | 0.928 | 0.382 | 0.451 | 39297 | 1117 | 3888 |
| isis1 quality 8 | on, 95.4 % | 1051 | 0.432 | 0.686 | 0.228 | 0.928 | 0.382 | 0.451 | 39297 | 1117 | 3892 |
| isis1 quality 9 | off | 250 | 0.464 | 0.660 | 0.204 | 0.955 | 0.440 | 0.464 | 16364 | 1221 | 4047 |
| isis1 quality 9 | on, one sigma (packaged) | 250 | 0.464 | 0.660 | 0.204 | 0.955 | 0.440 | 0.464 | 16364 | 1221 | 4048 |
| isis1 quality 9 | on, 95.4 % | 250 | 0.464 | 0.660 | 0.204 | 0.955 | 0.440 | 0.464 | 16364 | 1221 | 4049 |
| isis1 f_N 0-1.5 MHz | off | 6212 | 0.458 | 0.679 | 0.219 | 0.886 | 0.426 | 0.473 | 20452 | 1571 | 5000 |
| isis1 f_N 0-1.5 MHz | on, one sigma (packaged) | 6212 | 0.459 | 0.679 | 0.219 | 0.886 | 0.426 | 0.473 | 20452 | 1571 | 5000 |
| isis1 f_N 0-1.5 MHz | on, 95.4 % | 6212 | 0.459 | 0.679 | 0.219 | 0.886 | 0.426 | 0.473 | 20452 | 1571 | 5000 |
| isis1 f_N 1.5-2.5 MHz | off | 7036 | 0.467 | 0.757 | 0.132 | 0.791 | 0.418 | 0.479 | 5307 | 1256 | 3346 |
| isis1 f_N 1.5-2.5 MHz | on, one sigma (packaged) | 7036 | 0.467 | 0.757 | 0.132 | 0.791 | 0.418 | 0.479 | 5307 | 1256 | 3348 |
| isis1 f_N 1.5-2.5 MHz | on, 95.4 % | 7036 | 0.468 | 0.758 | 0.132 | 0.791 | 0.418 | 0.479 | 5307 | 1256 | 3352 |
| isis1 f_N 2.5-4 MHz | off | 4770 | 0.539 | 0.803 | 0.097 | 0.739 | 0.452 | 0.545 | 2477 | 667 | 2120 |
| isis1 f_N 2.5-4 MHz | on, one sigma (packaged) | 4770 | 0.540 | 0.803 | 0.096 | 0.740 | 0.452 | 0.545 | 2477 | 667 | 2122 |
| isis1 f_N 2.5-4 MHz | on, 95.4 % | 4770 | 0.540 | 0.804 | 0.096 | 0.740 | 0.452 | 0.545 | 2477 | 667 | 2126 |
| isis1 f_N >= 4 MHz | off | 3614 | 0.676 | 0.840 | 0.084 | 0.576 | 0.490 | 0.665 | 1151 | 323 | 1242 |
| isis1 f_N >= 4 MHz | on, one sigma (packaged) | 3614 | 0.676 | 0.840 | 0.084 | 0.576 | 0.490 | 0.665 | 1151 | 323 | 1246 |
| isis1 f_N >= 4 MHz | on, 95.4 % | 3614 | 0.677 | 0.841 | 0.083 | 0.577 | 0.490 | 0.665 | 1151 | 323 | 1255 |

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
| chapman/off | 0.8355 | 0.8355 | 0.9832 | 0.9832 |
| chapman/on | 0.6272 | 0.6272 | 0.9267 | 0.9267 |
| isis1/off | 0.5889 | 0.5889 | 0.8002 | 0.8002 |
| isis1/on | 0.4421 | 0.4421 | 0.7172 | 0.7172 |

The term is a magnitude: the predicted bias is the same in every case.  Route two (`tab:wp6routetwo`) uses the random sigma `alt_sigma_m`, which the term never enters, and the field error is common to two passes of one ground track (I5).

---

Run 2026-12-07T15:12:07+00:00.  Provenance is in `manifest.json` next to this file.  Rerunning `tss study wp6_field_model_budget` from the same commit and the same configuration reproduces it.
