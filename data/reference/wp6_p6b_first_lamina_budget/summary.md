# wp6_first_lamina_budget

WP6 first-lamina step 2: the coverage with the first-lamina term off and on, from the pinned coverage runs

Status: **implemented**.  Work packages: WP6.  Claims: C2.  Requirements: SCI-18, SCI-05, SCI-07.

Coverage of the retrieved heights by the total sigma, with the first-lamina term off and on, recomputed from the pinned `wp6_p6b_coverage_terms_off` (starting value `quad_half_step`).  Off must equal the pinned run.

| Cell | Case | Points | Within 1 | Within 2 | Beyond 3 | Too high, of outside 1 | Random | Debiased | Mean error (m) | Pred. bias (m) | Median total sigma (m) |
|---|---|---|---|---|---|---|---|---|---|---|---|
| chapman/off | off | 552 | 0.832 | 0.969 | 0.007 | 0.84 | 0.600 | 0.582 | 659 | -14 | 597 |
| chapman/off | on, 500 km shape, first level | 552 | 0.832 | 0.969 | 0.007 | 0.84 | 0.600 | 0.582 | 659 | -14 | 597 |
| chapman/off | on, 150 km shape, first level | 552 | 0.832 | 0.969 | 0.007 | 0.84 | 0.600 | 0.582 | 659 | -14 | 597 |
| chapman/off | on, 500 km shape, profile median | 552 | 0.832 | 0.969 | 0.007 | 0.84 | 0.600 | 0.582 | 659 | -14 | 597 |
| chapman/on | off | 466 | 0.554 | 0.869 | 0.034 | 0.78 | 0.536 | 0.515 | 473 | -213 | 1248 |
| chapman/on | on, 500 km shape, first level | 466 | 0.556 | 0.869 | 0.034 | 0.78 | 0.536 | 0.524 | 473 | -159 | 1252 |
| chapman/on | on, 150 km shape, first level | 466 | 0.554 | 0.869 | 0.034 | 0.78 | 0.536 | 0.517 | 473 | -197 | 1248 |
| chapman/on | on, 500 km shape, profile median | 466 | 0.554 | 0.869 | 0.034 | 0.78 | 0.536 | 0.517 | 473 | -196 | 1248 |
| isis1/off | off | 11252 | 0.656 | 0.809 | 0.119 | 0.44 | 0.614 | 0.593 | 3550 | 949 | 2733 |
| isis1/off | on, 500 km shape, first level | 11252 | 0.656 | 0.809 | 0.119 | 0.44 | 0.614 | 0.593 | 3550 | 959 | 2738 |
| isis1/off | on, 150 km shape, first level | 11252 | 0.656 | 0.809 | 0.119 | 0.44 | 0.614 | 0.593 | 3550 | 952 | 2737 |
| isis1/off | on, 500 km shape, profile median | 11252 | 0.656 | 0.809 | 0.119 | 0.44 | 0.614 | 0.593 | 3550 | 952 | 2737 |
| isis1/on | off | 11499 | 0.457 | 0.676 | 0.193 | 0.36 | 0.434 | 0.453 | 1765 | 84 | 2359 |
| isis1/on | on, 500 km shape, first level | 11499 | 0.473 | 0.693 | 0.176 | 0.35 | 0.434 | 0.449 | 1765 | 1151 | 2427 |
| isis1/on | on, 150 km shape, first level | 11499 | 0.460 | 0.680 | 0.190 | 0.36 | 0.434 | 0.455 | 1765 | 416 | 2378 |
| isis1/on | on, 500 km shape, profile median | 11499 | 0.461 | 0.682 | 0.188 | 0.36 | 0.434 | 0.455 | 1765 | 627 | 2384 |
| isis1 quality 4 | off | 9462 | 0.536 | 0.732 | 0.157 | 0.33 | 0.494 | 0.485 | 830 | 335 | 1946 |
| isis1 quality 4 | on, 500 km shape, first level | 9462 | 0.538 | 0.737 | 0.149 | 0.33 | 0.494 | 0.484 | 830 | 663 | 1965 |
| isis1 quality 4 | on, 150 km shape, first level | 9462 | 0.536 | 0.733 | 0.156 | 0.33 | 0.494 | 0.484 | 830 | 437 | 1963 |
| isis1 quality 4 | on, 500 km shape, profile median | 9462 | 0.536 | 0.733 | 0.155 | 0.33 | 0.494 | 0.484 | 830 | 474 | 1963 |
| isis1 quality 5 | off | 6030 | 0.541 | 0.740 | 0.155 | 0.38 | 0.510 | 0.519 | 1016 | 519 | 2462 |
| isis1 quality 5 | on, 500 km shape, first level | 6030 | 0.559 | 0.756 | 0.141 | 0.36 | 0.510 | 0.519 | 1016 | 964 | 2591 |
| isis1 quality 5 | on, 150 km shape, first level | 6030 | 0.545 | 0.744 | 0.152 | 0.37 | 0.510 | 0.526 | 1016 | 654 | 2491 |
| isis1 quality 5 | on, 500 km shape, profile median | 6030 | 0.546 | 0.746 | 0.151 | 0.37 | 0.510 | 0.526 | 1016 | 678 | 2495 |
| isis1 quality 6 | off | 4166 | 0.575 | 0.747 | 0.146 | 0.45 | 0.547 | 0.561 | 3669 | 857 | 3422 |
| isis1 quality 6 | on, 500 km shape, first level | 4166 | 0.589 | 0.758 | 0.137 | 0.44 | 0.547 | 0.550 | 3669 | 1603 | 3538 |
| isis1 quality 6 | on, 150 km shape, first level | 4166 | 0.578 | 0.751 | 0.143 | 0.45 | 0.547 | 0.557 | 3669 | 1094 | 3448 |
| isis1 quality 6 | on, 500 km shape, profile median | 4166 | 0.580 | 0.752 | 0.142 | 0.45 | 0.547 | 0.558 | 3669 | 1181 | 3448 |
| isis1 quality 7 | off | 1721 | 0.629 | 0.787 | 0.155 | 0.48 | 0.619 | 0.616 | 2565 | 466 | 3387 |
| isis1 quality 7 | on, 500 km shape, first level | 1721 | 0.634 | 0.792 | 0.153 | 0.47 | 0.619 | 0.623 | 2565 | 676 | 3445 |
| isis1 quality 7 | on, 150 km shape, first level | 1721 | 0.630 | 0.791 | 0.155 | 0.48 | 0.619 | 0.618 | 2565 | 527 | 3387 |
| isis1 quality 7 | on, 500 km shape, profile median | 1721 | 0.630 | 0.791 | 0.155 | 0.48 | 0.619 | 0.618 | 2565 | 534 | 3389 |
| isis1 quality 8 | off | 1105 | 0.604 | 0.761 | 0.169 | 0.61 | 0.592 | 0.567 | 22119 | 688 | 3208 |
| isis1 quality 8 | on, 500 km shape, first level | 1105 | 0.605 | 0.761 | 0.169 | 0.61 | 0.592 | 0.551 | 22119 | 3465 | 3237 |
| isis1 quality 8 | on, 150 km shape, first level | 1105 | 0.604 | 0.761 | 0.169 | 0.61 | 0.592 | 0.560 | 22119 | 1563 | 3210 |
| isis1 quality 8 | on, 500 km shape, profile median | 1105 | 0.604 | 0.761 | 0.169 | 0.61 | 0.592 | 0.551 | 22119 | 2969 | 3232 |
| isis1 quality 9 | off | 267 | 0.558 | 0.652 | 0.277 | 0.80 | 0.551 | 0.573 | 7927 | 759 | 3611 |
| isis1 quality 9 | on, 500 km shape, first level | 267 | 0.558 | 0.659 | 0.270 | 0.80 | 0.551 | 0.577 | 7927 | 1023 | 3611 |
| isis1 quality 9 | on, 150 km shape, first level | 267 | 0.558 | 0.652 | 0.277 | 0.80 | 0.551 | 0.573 | 7927 | 843 | 3611 |
| isis1 quality 9 | on, 500 km shape, profile median | 267 | 0.558 | 0.655 | 0.277 | 0.80 | 0.551 | 0.573 | 7927 | 866 | 3611 |
| isis1 f_N 0-1.5 MHz | off | 6558 | 0.557 | 0.734 | 0.167 | 0.51 | 0.543 | 0.546 | 9559 | 1035 | 4128 |
| isis1 f_N 0-1.5 MHz | on, 500 km shape, first level | 6558 | 0.570 | 0.753 | 0.151 | 0.50 | 0.543 | 0.548 | 9559 | 2529 | 4274 |
| isis1 f_N 0-1.5 MHz | on, 150 km shape, first level | 6558 | 0.559 | 0.740 | 0.163 | 0.51 | 0.543 | 0.548 | 9559 | 1508 | 4193 |
| isis1 f_N 0-1.5 MHz | on, 500 km shape, profile median | 6558 | 0.561 | 0.743 | 0.160 | 0.51 | 0.543 | 0.547 | 9559 | 1865 | 4193 |
| isis1 f_N 1.5-2.5 MHz | off | 7537 | 0.546 | 0.723 | 0.163 | 0.32 | 0.524 | 0.533 | -193 | 660 | 2902 |
| isis1 f_N 1.5-2.5 MHz | on, 500 km shape, first level | 7537 | 0.556 | 0.732 | 0.152 | 0.31 | 0.524 | 0.523 | -193 | 932 | 3061 |
| isis1 f_N 1.5-2.5 MHz | on, 150 km shape, first level | 7537 | 0.548 | 0.724 | 0.162 | 0.31 | 0.524 | 0.534 | -193 | 740 | 2936 |
| isis1 f_N 1.5-2.5 MHz | on, 500 km shape, profile median | 7537 | 0.548 | 0.725 | 0.161 | 0.31 | 0.524 | 0.534 | -193 | 749 | 2940 |
| isis1 f_N 2.5-4 MHz | off | 4935 | 0.541 | 0.756 | 0.142 | 0.37 | 0.513 | 0.531 | -15 | 170 | 1965 |
| isis1 f_N 2.5-4 MHz | on, 500 km shape, first level | 4935 | 0.546 | 0.757 | 0.141 | 0.37 | 0.513 | 0.530 | -15 | 268 | 1998 |
| isis1 f_N 2.5-4 MHz | on, 150 km shape, first level | 4935 | 0.542 | 0.757 | 0.142 | 0.37 | 0.513 | 0.529 | -15 | 198 | 1986 |
| isis1 f_N 2.5-4 MHz | on, 500 km shape, profile median | 4935 | 0.542 | 0.757 | 0.142 | 0.37 | 0.513 | 0.529 | -15 | 201 | 1986 |
| isis1 f_N >= 4 MHz | off | 3721 | 0.589 | 0.773 | 0.142 | 0.37 | 0.498 | 0.450 | -248 | -259 | 1056 |
| isis1 f_N >= 4 MHz | on, 500 km shape, first level | 3721 | 0.590 | 0.774 | 0.139 | 0.37 | 0.498 | 0.453 | -248 | -243 | 1056 |
| isis1 f_N >= 4 MHz | on, 150 km shape, first level | 3721 | 0.589 | 0.773 | 0.141 | 0.37 | 0.498 | 0.451 | -248 | -255 | 1056 |
| isis1 f_N >= 4 MHz | on, 500 km shape, profile median | 3721 | 0.589 | 0.773 | 0.141 | 0.37 | 0.498 | 0.451 | -248 | -254 | 1056 |
| isis1/on, flagged (f1/f0 >= 1.2) | off | 337 | 0.139 | 0.329 | 0.582 | 0.98 | 0.131 | 0.151 | 44140 | 1820 | 6531 |
| isis1/on, flagged (f1/f0 >= 1.2) | on, 500 km shape, first level | 337 | 0.407 | 0.656 | 0.196 | 1.00 | 0.131 | 0.169 | 44140 | 31541 | 21005 |
| isis1/on, flagged (f1/f0 >= 1.2) | on, 150 km shape, first level | 337 | 0.175 | 0.418 | 0.507 | 0.98 | 0.131 | 0.217 | 44140 | 11224 | 11376 |
| isis1/on, flagged (f1/f0 >= 1.2) | on, 500 km shape, profile median | 337 | 0.217 | 0.475 | 0.451 | 0.99 | 0.131 | 0.199 | 44140 | 18220 | 13168 |

### The term by set (500 km shape, first level)

| Set / clutter | Runs | f1/f0 > 1.1 (term not zero) | f1/f0 >= 1.2 (flag) | Largest f1/f0 | Largest term (km) |
|---|---|---|---|---|---|
| chapman/off | 30 | 0 | 0 | 1.033 | 0.0 |
| chapman/on | 30 | 5 | 0 | 1.103 | 0.2 |
| isis1/off | 400 | 2 | 0 | 1.187 | 6.3 |
| isis1/on | 400 | 105 | 16 | 3.049 | 165.0 |

### Check: the case `off` against the pinned run's own metrics

| Cell | Within 1, pinned | Within 1, here | Within 2, pinned | Within 2, here |
|---|---|---|---|---|
| chapman/off | 0.8315 | 0.8315 | 0.9692 | 0.9692 |
| chapman/on | 0.5536 | 0.5536 | 0.8691 | 0.8691 |
| isis1/off | 0.6558 | 0.6558 | 0.8091 | 0.8091 |
| isis1/on | 0.4566 | 0.4566 | 0.6756 | 0.6756 |

Route two (`tab:wp6routetwo`) uses the random sigma `alt_sigma_m`, which the term never enters, so its sigma_z does not change with the switch; the Chapman rows above give the runs whose term is not zero.

---

Run 2026-12-25T07:02:21+00:00.  Provenance is in `manifest.json` next to this file.  Rerunning `tss study wp6_first_lamina_budget` from the same commit and the same configuration reproduces it.
