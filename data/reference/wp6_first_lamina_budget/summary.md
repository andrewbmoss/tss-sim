# wp6_first_lamina_budget

WP6 first-lamina step 2: the coverage with the first-lamina term off and on, from the pinned coverage runs

Status: **implemented**.  Work packages: WP6.  Claims: C2.  Requirements: SCI-18, SCI-05, SCI-07.

Coverage of the retrieved heights by the total sigma, with the first-lamina term off and on, recomputed from the pinned `trk_both_coverage` (starting value `quad_half_step`).  Off must equal the pinned run.

| Cell | Case | Points | Within 1 | Within 2 | Beyond 3 | Too high, of outside 1 | Random | Debiased | Mean error (m) | Pred. bias (m) | Median total sigma (m) |
|---|---|---|---|---|---|---|---|---|---|---|---|
| chapman/off | off | 535 | 0.836 | 0.983 | 0.011 | 0.64 | 0.510 | 0.826 | 74 | 51 | 1020 |
| chapman/off | on, 500 km shape, first level | 535 | 0.836 | 0.983 | 0.011 | 0.64 | 0.510 | 0.826 | 74 | 51 | 1020 |
| chapman/off | on, 150 km shape, first level | 535 | 0.836 | 0.983 | 0.011 | 0.64 | 0.510 | 0.826 | 74 | 51 | 1020 |
| chapman/off | on, 500 km shape, profile median | 535 | 0.836 | 0.983 | 0.011 | 0.64 | 0.510 | 0.826 | 74 | 51 | 1020 |
| chapman/on | off | 464 | 0.627 | 0.927 | 0.011 | 0.86 | 0.504 | 0.636 | 916 | 48 | 1533 |
| chapman/on | on, 500 km shape, first level | 464 | 0.629 | 0.929 | 0.011 | 0.85 | 0.504 | 0.649 | 916 | 101 | 1543 |
| chapman/on | on, 150 km shape, first level | 464 | 0.627 | 0.927 | 0.011 | 0.86 | 0.504 | 0.638 | 916 | 64 | 1534 |
| chapman/on | on, 500 km shape, profile median | 464 | 0.627 | 0.927 | 0.011 | 0.86 | 0.504 | 0.638 | 916 | 65 | 1535 |
| isis1/off | off | 10777 | 0.589 | 0.800 | 0.122 | 0.86 | 0.490 | 0.597 | 9000 | 1550 | 3405 |
| isis1/off | on, 500 km shape, first level | 10777 | 0.591 | 0.803 | 0.119 | 0.86 | 0.490 | 0.596 | 9000 | 2097 | 3430 |
| isis1/off | on, 150 km shape, first level | 10777 | 0.589 | 0.801 | 0.120 | 0.86 | 0.490 | 0.597 | 9000 | 1721 | 3424 |
| isis1/off | on, 500 km shape, profile median | 10777 | 0.591 | 0.802 | 0.119 | 0.86 | 0.490 | 0.597 | 9000 | 2009 | 3425 |
| isis1/on | off | 10855 | 0.442 | 0.717 | 0.161 | 0.73 | 0.389 | 0.450 | 7679 | 575 | 2498 |
| isis1/on | on, 500 km shape, first level | 10855 | 0.462 | 0.736 | 0.144 | 0.73 | 0.389 | 0.454 | 7679 | 1754 | 2589 |
| isis1/on | on, 150 km shape, first level | 10855 | 0.445 | 0.723 | 0.155 | 0.73 | 0.389 | 0.456 | 7679 | 943 | 2519 |
| isis1/on | on, 500 km shape, profile median | 10855 | 0.447 | 0.724 | 0.153 | 0.73 | 0.389 | 0.456 | 7679 | 1191 | 2528 |
| isis1 quality 4 | off | 9069 | 0.534 | 0.767 | 0.123 | 0.71 | 0.436 | 0.537 | 4370 | 999 | 2130 |
| isis1 quality 4 | on, 500 km shape, first level | 9069 | 0.538 | 0.772 | 0.118 | 0.71 | 0.436 | 0.535 | 4370 | 1553 | 2157 |
| isis1 quality 4 | on, 150 km shape, first level | 9069 | 0.535 | 0.769 | 0.121 | 0.71 | 0.436 | 0.538 | 4370 | 1171 | 2148 |
| isis1 quality 4 | on, 500 km shape, profile median | 9069 | 0.536 | 0.769 | 0.120 | 0.71 | 0.436 | 0.537 | 4370 | 1371 | 2150 |
| isis1 quality 5 | off | 5721 | 0.523 | 0.780 | 0.127 | 0.78 | 0.446 | 0.540 | 5864 | 1136 | 2844 |
| isis1 quality 5 | on, 500 km shape, first level | 5721 | 0.546 | 0.798 | 0.115 | 0.77 | 0.446 | 0.548 | 5864 | 2007 | 3081 |
| isis1 quality 5 | on, 150 km shape, first level | 5721 | 0.526 | 0.786 | 0.123 | 0.78 | 0.446 | 0.548 | 5864 | 1402 | 2885 |
| isis1 quality 5 | on, 500 km shape, profile median | 5721 | 0.528 | 0.787 | 0.122 | 0.78 | 0.446 | 0.548 | 5864 | 1741 | 2895 |
| isis1 quality 6 | off | 3912 | 0.501 | 0.749 | 0.159 | 0.85 | 0.456 | 0.503 | 10887 | 1253 | 3941 |
| isis1 quality 6 | on, 500 km shape, first level | 3912 | 0.513 | 0.766 | 0.143 | 0.85 | 0.456 | 0.499 | 10887 | 2559 | 4189 |
| isis1 quality 6 | on, 150 km shape, first level | 3912 | 0.501 | 0.756 | 0.150 | 0.85 | 0.456 | 0.504 | 10887 | 1666 | 4016 |
| isis1 quality 6 | on, 500 km shape, profile median | 3912 | 0.507 | 0.759 | 0.148 | 0.85 | 0.456 | 0.505 | 10887 | 2024 | 4018 |
| isis1 quality 7 | off | 1629 | 0.483 | 0.718 | 0.187 | 0.90 | 0.436 | 0.491 | 11785 | 618 | 3552 |
| isis1 quality 7 | on, 500 km shape, first level | 1629 | 0.492 | 0.725 | 0.180 | 0.90 | 0.436 | 0.503 | 11785 | 798 | 3660 |
| isis1 quality 7 | on, 150 km shape, first level | 1629 | 0.483 | 0.718 | 0.183 | 0.90 | 0.436 | 0.496 | 11785 | 670 | 3554 |
| isis1 quality 7 | on, 500 km shape, profile median | 1629 | 0.483 | 0.718 | 0.182 | 0.90 | 0.436 | 0.497 | 11785 | 676 | 3554 |
| isis1 quality 8 | off | 1051 | 0.431 | 0.686 | 0.229 | 0.93 | 0.382 | 0.451 | 39297 | 1117 | 3887 |
| isis1 quality 8 | on, 500 km shape, first level | 1051 | 0.431 | 0.696 | 0.202 | 0.93 | 0.382 | 0.451 | 39297 | 4185 | 4090 |
| isis1 quality 8 | on, 150 km shape, first level | 1051 | 0.431 | 0.686 | 0.229 | 0.93 | 0.382 | 0.451 | 39297 | 2095 | 4026 |
| isis1 quality 8 | on, 500 km shape, profile median | 1051 | 0.431 | 0.686 | 0.222 | 0.93 | 0.382 | 0.451 | 39297 | 2696 | 4033 |
| isis1 quality 9 | off | 250 | 0.464 | 0.660 | 0.204 | 0.96 | 0.440 | 0.464 | 16364 | 1221 | 4047 |
| isis1 quality 9 | on, 500 km shape, first level | 250 | 0.464 | 0.660 | 0.200 | 0.96 | 0.440 | 0.464 | 16364 | 1503 | 4047 |
| isis1 quality 9 | on, 150 km shape, first level | 250 | 0.464 | 0.660 | 0.204 | 0.96 | 0.440 | 0.464 | 16364 | 1311 | 4047 |
| isis1 quality 9 | on, 500 km shape, profile median | 250 | 0.464 | 0.660 | 0.204 | 0.96 | 0.440 | 0.464 | 16364 | 1335 | 4047 |
| isis1 f_N 0-1.5 MHz | off | 6212 | 0.458 | 0.679 | 0.219 | 0.89 | 0.426 | 0.473 | 20452 | 1571 | 5000 |
| isis1 f_N 0-1.5 MHz | on, 500 km shape, first level | 6212 | 0.474 | 0.705 | 0.194 | 0.88 | 0.426 | 0.484 | 20452 | 3345 | 5277 |
| isis1 f_N 0-1.5 MHz | on, 150 km shape, first level | 6212 | 0.460 | 0.687 | 0.210 | 0.89 | 0.426 | 0.479 | 20452 | 2132 | 5168 |
| isis1 f_N 0-1.5 MHz | on, 500 km shape, profile median | 6212 | 0.463 | 0.690 | 0.206 | 0.89 | 0.426 | 0.480 | 20452 | 2595 | 5172 |
| isis1 f_N 1.5-2.5 MHz | off | 7036 | 0.467 | 0.757 | 0.132 | 0.79 | 0.418 | 0.479 | 5307 | 1256 | 3346 |
| isis1 f_N 1.5-2.5 MHz | on, 500 km shape, first level | 7036 | 0.484 | 0.765 | 0.124 | 0.79 | 0.418 | 0.478 | 5307 | 2263 | 3559 |
| isis1 f_N 1.5-2.5 MHz | on, 150 km shape, first level | 7036 | 0.469 | 0.760 | 0.129 | 0.79 | 0.418 | 0.483 | 5307 | 1566 | 3374 |
| isis1 f_N 1.5-2.5 MHz | on, 500 km shape, profile median | 7036 | 0.473 | 0.761 | 0.129 | 0.79 | 0.418 | 0.483 | 5307 | 1979 | 3379 |
| isis1 f_N 2.5-4 MHz | off | 4770 | 0.539 | 0.803 | 0.097 | 0.74 | 0.452 | 0.545 | 2477 | 667 | 2120 |
| isis1 f_N 2.5-4 MHz | on, 500 km shape, first level | 4770 | 0.543 | 0.804 | 0.096 | 0.74 | 0.452 | 0.540 | 2477 | 784 | 2174 |
| isis1 f_N 2.5-4 MHz | on, 150 km shape, first level | 4770 | 0.540 | 0.803 | 0.097 | 0.74 | 0.452 | 0.546 | 2477 | 701 | 2150 |
| isis1 f_N 2.5-4 MHz | on, 500 km shape, profile median | 4770 | 0.540 | 0.803 | 0.097 | 0.74 | 0.452 | 0.546 | 2477 | 704 | 2152 |
| isis1 f_N >= 4 MHz | off | 3614 | 0.676 | 0.840 | 0.084 | 0.58 | 0.490 | 0.665 | 1151 | 323 | 1242 |
| isis1 f_N >= 4 MHz | on, 500 km shape, first level | 3614 | 0.676 | 0.841 | 0.084 | 0.58 | 0.490 | 0.664 | 1151 | 333 | 1242 |
| isis1 f_N >= 4 MHz | on, 150 km shape, first level | 3614 | 0.676 | 0.840 | 0.084 | 0.58 | 0.490 | 0.665 | 1151 | 326 | 1242 |
| isis1 f_N >= 4 MHz | on, 500 km shape, profile median | 3614 | 0.676 | 0.840 | 0.084 | 0.58 | 0.490 | 0.665 | 1151 | 326 | 1242 |
| isis1/off, flagged (f1/f0 >= 1.2) | off | 38 | 0.000 | 0.000 | 1.000 | 1.00 | 0.000 | 0.000 | 158290 | 1465 | 2511 |
| isis1/off, flagged (f1/f0 >= 1.2) | on, 500 km shape, first level | 38 | 0.500 | 0.684 | 0.158 | 1.00 | 0.000 | 0.000 | 158290 | 152855 | 122857 |
| isis1/off, flagged (f1/f0 >= 1.2) | on, 150 km shape, first level | 38 | 0.000 | 0.316 | 0.500 | 1.00 | 0.000 | 0.000 | 158290 | 49010 | 40169 |
| isis1/off, flagged (f1/f0 >= 1.2) | on, 500 km shape, profile median | 38 | 0.500 | 0.500 | 0.368 | 1.00 | 0.000 | 0.000 | 158290 | 130450 | 95098 |
| isis1/on, flagged (f1/f0 >= 1.2) | off | 282 | 0.057 | 0.117 | 0.787 | 1.00 | 0.053 | 0.057 | 69626 | 2465 | 6146 |
| isis1/on, flagged (f1/f0 >= 1.2) | on, 500 km shape, first level | 282 | 0.312 | 0.553 | 0.284 | 1.00 | 0.053 | 0.121 | 69626 | 38922 | 24832 |
| isis1/on, flagged (f1/f0 >= 1.2) | on, 150 km shape, first level | 282 | 0.078 | 0.262 | 0.613 | 1.00 | 0.053 | 0.145 | 69626 | 14038 | 12201 |
| isis1/on, flagged (f1/f0 >= 1.2) | on, 500 km shape, profile median | 282 | 0.152 | 0.326 | 0.539 | 1.00 | 0.053 | 0.163 | 69626 | 23338 | 14517 |

### The term by set (500 km shape, first level)

| Set / clutter | Runs | f1/f0 > 1.1 (term not zero) | f1/f0 >= 1.2 (flag) | Largest f1/f0 | Largest term (km) |
|---|---|---|---|---|---|
| chapman/off | 30 | 0 | 0 | 1.076 | 0.0 |
| chapman/on | 30 | 5 | 0 | 1.103 | 0.2 |
| isis1/off | 400 | 6 | 3 | 4.699 | 295.6 |
| isis1/on | 400 | 108 | 14 | 3.950 | 236.3 |

### Check: the case `off` against the pinned run's own metrics

| Cell | Within 1, pinned | Within 1, here | Within 2, pinned | Within 2, here |
|---|---|---|---|---|
| chapman/off | 0.8355 | 0.8355 | 0.9832 | 0.9832 |
| chapman/on | 0.6272 | 0.6272 | 0.9267 | 0.9267 |
| isis1/off | 0.5889 | 0.5889 | 0.8002 | 0.8002 |
| isis1/on | 0.4421 | 0.4421 | 0.7172 | 0.7172 |

Route two (`tab:wp6routetwo`) uses the random sigma `alt_sigma_m`, which the term never enters, so its sigma_z does not change with the switch; the Chapman rows above give the runs whose term is not zero.

---

Run 2026-12-07T13:18:47+00:00.  Provenance is in `manifest.json` next to this file.  Rerunning `tss study wp6_first_lamina_budget` from the same commit and the same configuration reproduces it.
