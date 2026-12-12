# wp6_first_lamina_budget

WP6 first-lamina step 2: the coverage with the first-lamina term off and on, from the pinned coverage runs

Status: **implemented**.  Work packages: WP6.  Claims: C2.  Requirements: SCI-18, SCI-05, SCI-07.

Coverage of the retrieved heights by the total sigma, with the first-lamina term off and on, recomputed from the pinned `wp6_default_coverage` (starting value `quad_half_step`).  Off must equal the pinned run.

| Cell | Case | Points | Within 1 | Within 2 | Beyond 3 | Too high, of outside 1 | Random | Debiased | Mean error (m) | Pred. bias (m) | Median total sigma (m) |
|---|---|---|---|---|---|---|---|---|---|---|---|
| chapman/off | off | 535 | 0.836 | 0.983 | 0.011 | 0.64 | 0.510 | 0.826 | 74 | 50 | 1020 |
| chapman/off | on, 500 km shape, first level | 535 | 0.836 | 0.983 | 0.011 | 0.64 | 0.510 | 0.826 | 74 | 50 | 1020 |
| chapman/off | on, 150 km shape, first level | 535 | 0.836 | 0.983 | 0.011 | 0.64 | 0.510 | 0.826 | 74 | 50 | 1020 |
| chapman/off | on, 500 km shape, profile median | 535 | 0.836 | 0.983 | 0.011 | 0.64 | 0.510 | 0.826 | 74 | 50 | 1020 |
| chapman/on | off | 464 | 0.627 | 0.929 | 0.011 | 0.86 | 0.504 | 0.636 | 916 | 48 | 1533 |
| chapman/on | on, 500 km shape, first level | 464 | 0.629 | 0.929 | 0.011 | 0.85 | 0.504 | 0.649 | 916 | 100 | 1544 |
| chapman/on | on, 150 km shape, first level | 464 | 0.627 | 0.929 | 0.011 | 0.86 | 0.504 | 0.638 | 916 | 63 | 1534 |
| chapman/on | on, 500 km shape, profile median | 464 | 0.627 | 0.929 | 0.011 | 0.86 | 0.504 | 0.638 | 916 | 65 | 1534 |
| isis1/off | off | 10777 | 0.587 | 0.798 | 0.127 | 0.86 | 0.487 | 0.595 | 9000 | 1488 | 3377 |
| isis1/off | on, 500 km shape, first level | 10777 | 0.589 | 0.800 | 0.124 | 0.86 | 0.487 | 0.594 | 9000 | 2036 | 3408 |
| isis1/off | on, 150 km shape, first level | 10777 | 0.587 | 0.799 | 0.125 | 0.86 | 0.487 | 0.595 | 9000 | 1660 | 3399 |
| isis1/off | on, 500 km shape, profile median | 10777 | 0.588 | 0.800 | 0.125 | 0.86 | 0.487 | 0.595 | 9000 | 1947 | 3403 |
| isis1/on | off | 10897 | 0.452 | 0.725 | 0.153 | 0.72 | 0.397 | 0.460 | 6530 | 598 | 2499 |
| isis1/on | on, 500 km shape, first level | 10897 | 0.473 | 0.746 | 0.134 | 0.71 | 0.397 | 0.465 | 6530 | 2077 | 2594 |
| isis1/on | on, 150 km shape, first level | 10897 | 0.455 | 0.731 | 0.147 | 0.72 | 0.397 | 0.467 | 6530 | 1060 | 2524 |
| isis1/on | on, 500 km shape, profile median | 10897 | 0.458 | 0.734 | 0.145 | 0.72 | 0.397 | 0.467 | 6530 | 1452 | 2533 |
| isis1 quality 4 | off | 9076 | 0.533 | 0.764 | 0.124 | 0.71 | 0.435 | 0.535 | 4254 | 957 | 2127 |
| isis1 quality 4 | on, 500 km shape, first level | 9076 | 0.537 | 0.769 | 0.119 | 0.71 | 0.435 | 0.534 | 4254 | 1511 | 2153 |
| isis1 quality 4 | on, 150 km shape, first level | 9076 | 0.534 | 0.766 | 0.122 | 0.71 | 0.435 | 0.536 | 4254 | 1130 | 2140 |
| isis1 quality 4 | on, 500 km shape, profile median | 9076 | 0.535 | 0.766 | 0.121 | 0.71 | 0.435 | 0.536 | 4254 | 1329 | 2143 |
| isis1 quality 5 | off | 5718 | 0.525 | 0.780 | 0.129 | 0.77 | 0.445 | 0.543 | 5755 | 1103 | 2837 |
| isis1 quality 5 | on, 500 km shape, first level | 5718 | 0.549 | 0.799 | 0.113 | 0.77 | 0.445 | 0.553 | 5755 | 2003 | 3070 |
| isis1 quality 5 | on, 150 km shape, first level | 5718 | 0.528 | 0.785 | 0.125 | 0.77 | 0.445 | 0.552 | 5755 | 1378 | 2882 |
| isis1 quality 5 | on, 500 km shape, profile median | 5718 | 0.530 | 0.787 | 0.123 | 0.77 | 0.445 | 0.552 | 5755 | 1718 | 2886 |
| isis1 quality 6 | off | 3924 | 0.504 | 0.755 | 0.159 | 0.84 | 0.457 | 0.506 | 10237 | 1228 | 3933 |
| isis1 quality 6 | on, 500 km shape, first level | 3924 | 0.517 | 0.772 | 0.142 | 0.84 | 0.457 | 0.503 | 10237 | 2558 | 4175 |
| isis1 quality 6 | on, 150 km shape, first level | 3924 | 0.505 | 0.761 | 0.149 | 0.84 | 0.457 | 0.506 | 10237 | 1650 | 4000 |
| isis1 quality 6 | on, 500 km shape, profile median | 3924 | 0.510 | 0.765 | 0.146 | 0.84 | 0.457 | 0.507 | 10237 | 2010 | 4000 |
| isis1 quality 7 | off | 1650 | 0.488 | 0.735 | 0.166 | 0.90 | 0.446 | 0.501 | 8455 | 735 | 3612 |
| isis1 quality 7 | on, 500 km shape, first level | 1650 | 0.498 | 0.744 | 0.159 | 0.90 | 0.446 | 0.513 | 8455 | 954 | 3695 |
| isis1 quality 7 | on, 150 km shape, first level | 1650 | 0.488 | 0.735 | 0.162 | 0.90 | 0.446 | 0.506 | 8455 | 799 | 3612 |
| isis1 quality 7 | on, 500 km shape, profile median | 1650 | 0.489 | 0.735 | 0.161 | 0.90 | 0.446 | 0.507 | 8455 | 806 | 3618 |
| isis1 quality 8 | off | 1056 | 0.476 | 0.722 | 0.214 | 0.92 | 0.422 | 0.495 | 36424 | 1169 | 3903 |
| isis1 quality 8 | on, 500 km shape, first level | 1056 | 0.493 | 0.748 | 0.187 | 0.92 | 0.422 | 0.499 | 36424 | 7036 | 4090 |
| isis1 quality 8 | on, 150 km shape, first level | 1056 | 0.482 | 0.738 | 0.214 | 0.92 | 0.422 | 0.508 | 36424 | 3031 | 4027 |
| isis1 quality 8 | on, 500 km shape, profile median | 1056 | 0.493 | 0.738 | 0.206 | 0.92 | 0.422 | 0.500 | 36424 | 5097 | 4032 |
| isis1 quality 9 | off | 250 | 0.456 | 0.660 | 0.232 | 0.95 | 0.440 | 0.468 | 16218 | 1175 | 4109 |
| isis1 quality 9 | on, 500 km shape, first level | 250 | 0.456 | 0.660 | 0.228 | 0.95 | 0.440 | 0.468 | 16218 | 1457 | 4109 |
| isis1 quality 9 | on, 150 km shape, first level | 250 | 0.456 | 0.660 | 0.232 | 0.95 | 0.440 | 0.468 | 16218 | 1265 | 4109 |
| isis1 quality 9 | on, 500 km shape, profile median | 250 | 0.456 | 0.660 | 0.232 | 0.95 | 0.440 | 0.468 | 16218 | 1289 | 4109 |
| isis1 f_N 0-1.5 MHz | off | 6250 | 0.461 | 0.681 | 0.213 | 0.87 | 0.426 | 0.477 | 18600 | 1578 | 4977 |
| isis1 f_N 0-1.5 MHz | on, 500 km shape, first level | 6250 | 0.480 | 0.711 | 0.184 | 0.87 | 0.426 | 0.491 | 18600 | 3873 | 5273 |
| isis1 f_N 0-1.5 MHz | on, 150 km shape, first level | 6250 | 0.463 | 0.691 | 0.203 | 0.87 | 0.426 | 0.485 | 18600 | 2303 | 5154 |
| isis1 f_N 0-1.5 MHz | on, 500 km shape, profile median | 6250 | 0.469 | 0.695 | 0.198 | 0.87 | 0.426 | 0.485 | 18600 | 3015 | 5157 |
| isis1 f_N 1.5-2.5 MHz | off | 7040 | 0.473 | 0.761 | 0.133 | 0.78 | 0.422 | 0.485 | 5132 | 1208 | 3327 |
| isis1 f_N 1.5-2.5 MHz | on, 500 km shape, first level | 7040 | 0.490 | 0.769 | 0.125 | 0.78 | 0.422 | 0.483 | 5132 | 2213 | 3535 |
| isis1 f_N 1.5-2.5 MHz | on, 150 km shape, first level | 7040 | 0.476 | 0.763 | 0.130 | 0.78 | 0.422 | 0.488 | 5132 | 1518 | 3353 |
| isis1 f_N 1.5-2.5 MHz | on, 500 km shape, profile median | 7040 | 0.479 | 0.764 | 0.129 | 0.78 | 0.422 | 0.487 | 5132 | 1930 | 3357 |
| isis1 f_N 2.5-4 MHz | off | 4770 | 0.542 | 0.808 | 0.097 | 0.74 | 0.456 | 0.550 | 2437 | 642 | 2119 |
| isis1 f_N 2.5-4 MHz | on, 500 km shape, first level | 4770 | 0.546 | 0.809 | 0.097 | 0.74 | 0.456 | 0.545 | 2437 | 760 | 2171 |
| isis1 f_N 2.5-4 MHz | on, 150 km shape, first level | 4770 | 0.544 | 0.808 | 0.097 | 0.74 | 0.456 | 0.551 | 2437 | 676 | 2145 |
| isis1 f_N 2.5-4 MHz | on, 500 km shape, profile median | 4770 | 0.544 | 0.808 | 0.097 | 0.74 | 0.456 | 0.551 | 2437 | 680 | 2149 |
| isis1 f_N >= 4 MHz | off | 3614 | 0.676 | 0.839 | 0.085 | 0.58 | 0.489 | 0.665 | 1151 | 311 | 1242 |
| isis1 f_N >= 4 MHz | on, 500 km shape, first level | 3614 | 0.676 | 0.841 | 0.085 | 0.58 | 0.489 | 0.663 | 1151 | 321 | 1242 |
| isis1 f_N >= 4 MHz | on, 150 km shape, first level | 3614 | 0.676 | 0.840 | 0.085 | 0.58 | 0.489 | 0.665 | 1151 | 314 | 1242 |
| isis1 f_N >= 4 MHz | on, 500 km shape, profile median | 3614 | 0.676 | 0.840 | 0.085 | 0.58 | 0.489 | 0.665 | 1151 | 314 | 1242 |
| isis1/off, flagged (f1/f0 >= 1.2) | off | 38 | 0.000 | 0.000 | 1.000 | 1.00 | 0.000 | 0.000 | 158290 | 1429 | 2520 |
| isis1/off, flagged (f1/f0 >= 1.2) | on, 500 km shape, first level | 38 | 0.500 | 0.684 | 0.158 | 1.00 | 0.000 | 0.000 | 158290 | 152819 | 122837 |
| isis1/off, flagged (f1/f0 >= 1.2) | on, 150 km shape, first level | 38 | 0.000 | 0.316 | 0.500 | 1.00 | 0.000 | 0.000 | 158290 | 48974 | 40113 |
| isis1/off, flagged (f1/f0 >= 1.2) | on, 500 km shape, profile median | 38 | 0.500 | 0.500 | 0.368 | 1.00 | 0.000 | 0.000 | 158290 | 130414 | 95064 |
| isis1/on, flagged (f1/f0 >= 1.2) | off | 314 | 0.051 | 0.108 | 0.752 | 1.00 | 0.048 | 0.051 | 68997 | 2567 | 6490 |
| isis1/on, flagged (f1/f0 >= 1.2) | on, 500 km shape, first level | 314 | 0.347 | 0.567 | 0.277 | 1.00 | 0.048 | 0.137 | 68997 | 45508 | 25122 |
| isis1/on, flagged (f1/f0 >= 1.2) | on, 150 km shape, first level | 314 | 0.089 | 0.290 | 0.583 | 1.00 | 0.048 | 0.162 | 68997 | 16180 | 12456 |
| isis1/on, flagged (f1/f0 >= 1.2) | on, 500 km shape, profile median | 314 | 0.194 | 0.354 | 0.503 | 1.00 | 0.048 | 0.162 | 68997 | 29521 | 15051 |

### The term by set (500 km shape, first level)

| Set / clutter | Runs | f1/f0 > 1.1 (term not zero) | f1/f0 >= 1.2 (flag) | Largest f1/f0 | Largest term (km) |
|---|---|---|---|---|---|
| chapman/off | 30 | 0 | 0 | 1.076 | 0.0 |
| chapman/on | 30 | 5 | 0 | 1.103 | 0.2 |
| isis1/off | 400 | 6 | 3 | 4.699 | 295.6 |
| isis1/on | 400 | 107 | 16 | 3.950 | 236.3 |

### Check: the case `off` against the pinned run's own metrics

| Cell | Within 1, pinned | Within 1, here | Within 2, pinned | Within 2, here |
|---|---|---|---|---|
| chapman/off | 0.8355 | 0.8355 | 0.9832 | 0.9832 |
| chapman/on | 0.6272 | 0.6272 | 0.9289 | 0.9289 |
| isis1/off | 0.5865 | 0.5865 | 0.7979 | 0.7979 |
| isis1/on | 0.4515 | 0.4515 | 0.7245 | 0.7245 |

Route two (`tab:wp6routetwo`) uses the random sigma `alt_sigma_m`, which the term never enters, so its sigma_z does not change with the switch; the Chapman rows above give the runs whose term is not zero.

---

Run 2026-12-12T15:04:23+00:00.  Provenance is in `manifest.json` next to this file.  Rerunning `tss study wp6_first_lamina_budget` from the same commit and the same configuration reproduces it.
