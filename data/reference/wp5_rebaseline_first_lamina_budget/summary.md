# wp6_first_lamina_budget

WP6 first-lamina step 2: the coverage with the first-lamina term off and on, from the pinned coverage runs

Status: **implemented**.  Work packages: WP6.  Claims: C2.  Requirements: SCI-18, SCI-05, SCI-07.

Coverage of the retrieved heights by the total sigma, with the first-lamina term off and on, recomputed from the pinned `wp5_rebaseline_coverage_terms_off` (starting value `quad_half_step`).  Off must equal the pinned run.

| Cell | Case | Points | Within 1 | Within 2 | Beyond 3 | Too high, of outside 1 | Random | Debiased | Mean error (m) | Pred. bias (m) | Median total sigma (m) |
|---|---|---|---|---|---|---|---|---|---|---|---|
| chapman/off | off | 553 | 0.913 | 0.996 | 0.000 | 0.79 | 0.593 | 0.895 | 474 | -143 | 1092 |
| chapman/off | on, 500 km shape, first level | 553 | 0.913 | 0.996 | 0.000 | 0.79 | 0.593 | 0.895 | 474 | -143 | 1092 |
| chapman/off | on, 150 km shape, first level | 553 | 0.913 | 0.996 | 0.000 | 0.79 | 0.593 | 0.895 | 474 | -143 | 1092 |
| chapman/off | on, 500 km shape, profile median | 553 | 0.913 | 0.996 | 0.000 | 0.79 | 0.593 | 0.895 | 474 | -143 | 1092 |
| chapman/on | off | 469 | 0.650 | 0.921 | 0.013 | 0.79 | 0.501 | 0.567 | 712 | -231 | 1582 |
| chapman/on | on, 500 km shape, first level | 469 | 0.652 | 0.921 | 0.013 | 0.79 | 0.501 | 0.576 | 712 | -178 | 1591 |
| chapman/on | on, 150 km shape, first level | 469 | 0.650 | 0.921 | 0.013 | 0.79 | 0.501 | 0.567 | 712 | -216 | 1583 |
| chapman/on | on, 500 km shape, profile median | 469 | 0.650 | 0.921 | 0.013 | 0.79 | 0.501 | 0.567 | 712 | -214 | 1583 |
| isis1/off | off | 11553 | 0.604 | 0.818 | 0.107 | 0.79 | 0.503 | 0.569 | 6208 | 660 | 2881 |
| isis1/off | on, 500 km shape, first level | 11553 | 0.604 | 0.818 | 0.107 | 0.79 | 0.503 | 0.568 | 6208 | 670 | 2884 |
| isis1/off | on, 150 km shape, first level | 11553 | 0.604 | 0.818 | 0.107 | 0.79 | 0.503 | 0.569 | 6208 | 663 | 2882 |
| isis1/off | on, 500 km shape, profile median | 11553 | 0.604 | 0.818 | 0.107 | 0.79 | 0.503 | 0.569 | 6208 | 663 | 2882 |
| isis1/on | off | 11634 | 0.455 | 0.741 | 0.142 | 0.61 | 0.394 | 0.438 | 4534 | -14 | 2448 |
| isis1/on | on, 500 km shape, first level | 11634 | 0.471 | 0.760 | 0.122 | 0.60 | 0.394 | 0.444 | 4534 | 1066 | 2515 |
| isis1/on | on, 150 km shape, first level | 11634 | 0.458 | 0.746 | 0.137 | 0.61 | 0.394 | 0.444 | 4534 | 323 | 2470 |
| isis1/on | on, 500 km shape, profile median | 11634 | 0.460 | 0.748 | 0.134 | 0.60 | 0.394 | 0.444 | 4534 | 535 | 2477 |
| isis1 quality 4 | off | 9688 | 0.557 | 0.786 | 0.115 | 0.59 | 0.451 | 0.520 | 2880 | 203 | 2126 |
| isis1 quality 4 | on, 500 km shape, first level | 9688 | 0.559 | 0.789 | 0.110 | 0.59 | 0.451 | 0.520 | 2880 | 537 | 2140 |
| isis1 quality 4 | on, 150 km shape, first level | 9688 | 0.557 | 0.786 | 0.114 | 0.59 | 0.451 | 0.520 | 2880 | 307 | 2139 |
| isis1 quality 4 | on, 500 km shape, profile median | 9688 | 0.557 | 0.787 | 0.114 | 0.59 | 0.451 | 0.520 | 2880 | 345 | 2139 |
| isis1 quality 5 | off | 6132 | 0.536 | 0.790 | 0.112 | 0.67 | 0.454 | 0.518 | 3519 | 316 | 2535 |
| isis1 quality 5 | on, 500 km shape, first level | 6132 | 0.553 | 0.808 | 0.093 | 0.67 | 0.454 | 0.526 | 3519 | 753 | 2629 |
| isis1 quality 5 | on, 150 km shape, first level | 6132 | 0.538 | 0.794 | 0.109 | 0.67 | 0.454 | 0.523 | 3519 | 448 | 2561 |
| isis1 quality 5 | on, 500 km shape, profile median | 6132 | 0.538 | 0.795 | 0.107 | 0.67 | 0.454 | 0.525 | 3519 | 471 | 2566 |
| isis1 quality 6 | off | 4230 | 0.498 | 0.775 | 0.135 | 0.76 | 0.445 | 0.477 | 7325 | 561 | 3549 |
| isis1 quality 6 | on, 500 km shape, first level | 4230 | 0.509 | 0.789 | 0.123 | 0.76 | 0.445 | 0.474 | 7325 | 1337 | 3666 |
| isis1 quality 6 | on, 150 km shape, first level | 4230 | 0.501 | 0.780 | 0.130 | 0.76 | 0.445 | 0.481 | 7325 | 807 | 3577 |
| isis1 quality 6 | on, 500 km shape, profile median | 4230 | 0.502 | 0.782 | 0.128 | 0.76 | 0.445 | 0.480 | 7325 | 899 | 3577 |
| isis1 quality 7 | off | 1742 | 0.468 | 0.741 | 0.138 | 0.83 | 0.434 | 0.462 | 6641 | 289 | 3413 |
| isis1 quality 7 | on, 500 km shape, first level | 1742 | 0.474 | 0.749 | 0.132 | 0.83 | 0.434 | 0.471 | 6641 | 496 | 3509 |
| isis1 quality 7 | on, 150 km shape, first level | 1742 | 0.470 | 0.741 | 0.135 | 0.83 | 0.434 | 0.467 | 6641 | 350 | 3419 |
| isis1 quality 7 | on, 500 km shape, profile median | 1742 | 0.470 | 0.741 | 0.134 | 0.83 | 0.434 | 0.468 | 6641 | 356 | 3425 |
| isis1 quality 8 | off | 1126 | 0.496 | 0.776 | 0.163 | 0.87 | 0.440 | 0.477 | 25904 | 482 | 3493 |
| isis1 quality 8 | on, 500 km shape, first level | 1126 | 0.512 | 0.786 | 0.163 | 0.87 | 0.440 | 0.481 | 25904 | 3206 | 3548 |
| isis1 quality 8 | on, 150 km shape, first level | 1126 | 0.503 | 0.786 | 0.163 | 0.87 | 0.440 | 0.488 | 25904 | 1340 | 3520 |
| isis1 quality 8 | on, 500 km shape, profile median | 1126 | 0.512 | 0.786 | 0.163 | 0.87 | 0.440 | 0.482 | 25904 | 2719 | 3520 |
| isis1 quality 9 | off | 269 | 0.372 | 0.613 | 0.320 | 0.89 | 0.357 | 0.364 | 12166 | 484 | 3745 |
| isis1 quality 9 | on, 500 km shape, first level | 269 | 0.372 | 0.613 | 0.316 | 0.89 | 0.357 | 0.364 | 12166 | 746 | 3745 |
| isis1 quality 9 | on, 150 km shape, first level | 269 | 0.372 | 0.613 | 0.320 | 0.89 | 0.357 | 0.364 | 12166 | 567 | 3745 |
| isis1 quality 9 | on, 500 km shape, profile median | 269 | 0.372 | 0.613 | 0.320 | 0.89 | 0.357 | 0.364 | 12166 | 590 | 3745 |
| isis1 f_N 0-1.5 MHz | off | 6652 | 0.492 | 0.725 | 0.171 | 0.81 | 0.453 | 0.486 | 13954 | 729 | 4127 |
| isis1 f_N 0-1.5 MHz | on, 500 km shape, first level | 6652 | 0.506 | 0.749 | 0.146 | 0.81 | 0.453 | 0.495 | 13954 | 2243 | 4274 |
| isis1 f_N 0-1.5 MHz | on, 150 km shape, first level | 6652 | 0.495 | 0.732 | 0.164 | 0.81 | 0.453 | 0.493 | 13954 | 1208 | 4217 |
| isis1 f_N 0-1.5 MHz | on, 500 km shape, profile median | 6652 | 0.498 | 0.735 | 0.160 | 0.81 | 0.453 | 0.493 | 13954 | 1566 | 4217 |
| isis1 f_N 1.5-2.5 MHz | off | 7657 | 0.493 | 0.786 | 0.115 | 0.67 | 0.436 | 0.482 | 2837 | 481 | 2964 |
| isis1 f_N 1.5-2.5 MHz | on, 500 km shape, first level | 7657 | 0.505 | 0.794 | 0.108 | 0.67 | 0.436 | 0.482 | 2837 | 749 | 3146 |
| isis1 f_N 1.5-2.5 MHz | on, 150 km shape, first level | 7657 | 0.495 | 0.788 | 0.114 | 0.67 | 0.436 | 0.485 | 2837 | 559 | 3013 |
| isis1 f_N 1.5-2.5 MHz | on, 500 km shape, profile median | 7657 | 0.495 | 0.788 | 0.114 | 0.67 | 0.436 | 0.486 | 2837 | 569 | 3021 |
| isis1 f_N 2.5-4 MHz | off | 5048 | 0.529 | 0.792 | 0.115 | 0.64 | 0.438 | 0.485 | 1736 | 35 | 2124 |
| isis1 f_N 2.5-4 MHz | on, 500 km shape, first level | 5048 | 0.531 | 0.793 | 0.113 | 0.64 | 0.438 | 0.483 | 1736 | 134 | 2164 |
| isis1 f_N 2.5-4 MHz | on, 150 km shape, first level | 5048 | 0.530 | 0.792 | 0.114 | 0.64 | 0.438 | 0.485 | 1736 | 64 | 2152 |
| isis1 f_N 2.5-4 MHz | on, 500 km shape, profile median | 5048 | 0.530 | 0.792 | 0.114 | 0.64 | 0.438 | 0.485 | 1736 | 67 | 2155 |
| isis1 f_N >= 4 MHz | off | 3830 | 0.664 | 0.842 | 0.075 | 0.47 | 0.477 | 0.601 | 303 | -327 | 1401 |
| isis1 f_N >= 4 MHz | on, 500 km shape, first level | 3830 | 0.664 | 0.843 | 0.074 | 0.47 | 0.477 | 0.603 | 303 | -311 | 1401 |
| isis1 f_N >= 4 MHz | on, 150 km shape, first level | 3830 | 0.664 | 0.842 | 0.075 | 0.47 | 0.477 | 0.601 | 303 | -322 | 1401 |
| isis1 f_N >= 4 MHz | on, 500 km shape, profile median | 3830 | 0.664 | 0.842 | 0.075 | 0.47 | 0.477 | 0.601 | 303 | -322 | 1401 |
| isis1/on, flagged (f1/f0 >= 1.2) | off | 345 | 0.035 | 0.130 | 0.716 | 0.99 | 0.029 | 0.032 | 54628 | 1406 | 5771 |
| isis1/on, flagged (f1/f0 >= 1.2) | on, 500 km shape, first level | 345 | 0.313 | 0.557 | 0.281 | 1.00 | 0.029 | 0.174 | 54628 | 31244 | 20116 |
| isis1/on, flagged (f1/f0 >= 1.2) | on, 150 km shape, first level | 345 | 0.084 | 0.275 | 0.600 | 1.00 | 0.029 | 0.128 | 54628 | 10850 | 10731 |
| isis1/on, flagged (f1/f0 >= 1.2) | on, 500 km shape, profile median | 345 | 0.136 | 0.333 | 0.533 | 1.00 | 0.029 | 0.128 | 54628 | 17791 | 11855 |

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
| chapman/off | 0.9132 | 0.9132 | 0.9964 | 0.9964 |
| chapman/on | 0.6503 | 0.6503 | 0.9211 | 0.9211 |
| isis1/off | 0.6036 | 0.6036 | 0.8175 | 0.8175 |
| isis1/on | 0.4547 | 0.4547 | 0.7406 | 0.7406 |

Route two (`tab:wp6routetwo`) uses the random sigma `alt_sigma_m`, which the term never enters, so its sigma_z does not change with the switch; the Chapman rows above give the runs whose term is not zero.

---

Run 2026-12-17T06:47:15+00:00.  Provenance is in `manifest.json` next to this file.  Rerunning `tss study wp6_first_lamina_budget` from the same commit and the same configuration reproduces it.
