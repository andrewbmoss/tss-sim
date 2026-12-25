# wp6_first_lamina

WP6 first-lamina plan step 1: f1/f0 on the pinned runs and the bias of the linear first lamina (measure only)

Status: **implemented**.  Work packages: WP6.  Claims: C2.  Requirements: SCI-05, SCI-07.

WP6 first-lamina plan, step 1: how far the linear first lamina is exposed.  Measure only: no lamination, tracker, pinned reference or number is changed.

Pinned runs: 860 of `wp5_rebaseline_campaign` (ratio from the first retrieved level), Phase 2 runs flagged from `wp5_rebaseline_peak_chapman` and `wp5_rebaseline_peak_isis1`.

### (a) f1 / f0 on the pinned runs (f0 the true plasma frequency at the spacecraft)

| Group | Runs | f1/f0 median [Q1, Q3] | share at or above 1.2 | 1.6 | 2.0 | f1/f0_used median |
|---|---|---|---|---|---|---|
| chapman / clutter on | 30 | 1.05 [1.03, 1.07] | 0.00 | 0.00 | 0.00 | 1.05 |
| chapman / clutter off | 30 | 1.00 [1.00, 1.02] | 0.00 | 0.00 | 0.00 | 1.02 |
| isis1 / clutter on | 400 | 1.06 [1.04, 1.09] | 0.04 | 0.01 | 0.01 | 1.05 |
| isis1 / clutter off | 400 | 1.02 [1.01, 1.04] | 0.03 | 0.01 | 0.01 | 1.03 |
| Phase 2 runs (wp6_peak, clutter on) | 430 | 1.06 [1.04, 1.09] | 0.04 | 0.01 | 0.00 | 1.05 |
| ISIS-1 in Phase 2 | 400 | 1.06 [1.04, 1.09] | 0.04 | 0.01 | 0.01 | 1.05 |
| chapman / eq_evening_max (both clutters) | 10 | 1.01 [1.00, 1.01] | 0.00 | 0.00 | 0.00 | 1.01 |
| chapman / high_night (both clutters) | 10 | 1.05 [1.05, 1.05] | 0.00 | 0.00 | 0.00 | 1.04 |
| chapman / mid_day_max (both clutters) | 10 | 1.02 [1.01, 1.03] | 0.00 | 0.00 | 0.00 | 1.02 |
| chapman / mid_day_min (both clutters) | 10 | 1.05 [1.00, 1.11] | 0.00 | 0.00 | 0.00 | 1.06 |
| chapman / mid_night_min (both clutters) | 10 | 1.03 [1.00, 1.05] | 0.00 | 0.00 | 0.00 | 1.04 |
| chapman / smoke (both clutters) | 10 | 1.04 [1.02, 1.07] | 0.00 | 0.00 | 0.00 | 1.04 |
| isis1 / f_N at spacecraft 1.5 to 4 MHz | 452 | 1.04 [1.03, 1.08] | 0.01 | 0.00 | 0.00 | 1.03 |
| isis1 / f_N at spacecraft 4 MHz or more | 118 | 1.02 [1.01, 1.04] | 0.00 | 0.00 | 0.00 | 1.02 |
| isis1 / f_N at spacecraft under 1.5 MHz | 230 | 1.04 [1.02, 1.07] | 0.11 | 0.04 | 0.02 | 1.03 |
| isis1 / high/day/high_sun | 62 | 1.04 [1.02, 1.05] | 0.00 | 0.00 | 0.00 | 1.04 |
| isis1 / high/day/low_sun | 6 | 1.13 [1.09, 6.75] | 0.33 | 0.33 | 0.33 | 1.04 |
| isis1 / high/night/high_sun | 72 | 1.04 [1.02, 1.05] | 0.07 | 0.01 | 0.00 | 1.04 |
| isis1 / high/night/low_sun | 4 | 2.65 [1.09, 4.19] | 0.50 | 0.50 | 0.50 | 1.07 |
| isis1 / low/day/high_sun | 212 | 1.03 [1.02, 1.06] | 0.00 | 0.00 | 0.00 | 1.03 |
| isis1 / low/night/high_sun | 166 | 1.04 [1.02, 1.06] | 0.04 | 0.01 | 0.00 | 1.03 |
| isis1 / mid/day/high_sun | 160 | 1.03 [1.02, 1.07] | 0.01 | 0.00 | 0.00 | 1.03 |
| isis1 / mid/day/low_sun | 2 | 1.05 [1.04, 1.06] | 0.00 | 0.00 | 0.00 | 1.04 |
| isis1 / mid/night/high_sun | 114 | 1.04 [1.03, 1.09] | 0.11 | 0.03 | 0.00 | 1.04 |
| isis1 / mid/night/low_sun | 2 | 1.04 [1.04, 1.04] | 0.00 | 0.00 | 0.00 | 1.04 |

Where the truth's own first O echo is (the lowest frequency above f0 at which the truth returned one), for the runs whose retrieval starts at f1/f0 of 1.2 or more: median f1_truth/f0 [Q1, Q3], and the median number of truth echoes under the first level used.

| Group | Runs with f1/f0 at or above 1.2 | f1_truth/f0 median [Q1, Q3] | truth echoes under f1, median |
|---|---|---|---|
| isis1 / clutter on | 17 | 1.02 [1.01, 1.04] | 6 |
| isis1 / clutter off | 12 | 1.03 [1.01, 1.05] | 9 |
| Phase 2 runs (wp6_peak, clutter on) | 17 | 1.02 [1.01, 1.04] | 6 |
| ISIS-1 in Phase 2 | 17 | 1.02 [1.01, 1.04] | 6 |
| isis1 / f_N at spacecraft 1.5 to 4 MHz | 4 | 1.02 [1.02, 1.03] | 4 |
| isis1 / f_N at spacecraft under 1.5 MHz | 25 | 1.03 [1.01, 1.05] | 8 |
| isis1 / high/day/low_sun | 2 | 2.42 [2.42, 2.42] | 26 |
| isis1 / high/night/high_sun | 5 | 1.04 [1.04, 1.05] | 6 |
| isis1 / high/night/low_sun | 2 | 1.66 [1.66, 1.66] | 19 |
| isis1 / low/night/high_sun | 6 | 1.01 [1.01, 1.03] | 8 |
| isis1 / mid/day/high_sun | 2 | 1.02 [1.02, 1.02] | 4 |
| isis1 / mid/night/high_sun | 12 | 1.01 [1.01, 1.03] | 8 |

Share of runs failing SCI-05 (above 0.15) and SCI-07 (above 20 km) by band of f1/f0, each over the span the chain measured (runs): 

| Group | under 1.2 | 1.2 to 1.6 | 1.6 to 2.0 | 2.0 or more |
|---|---|---|---|---|
| chapman / clutter on | 0.00 / 0.00 (30) | - / - (0) | - / - (0) | - / - (0) |
| isis1 / clutter on | 0.05 / 0.03 (383) | 0.92 / 0.92 (13) | 1.00 / 1.00 (2) | 1.00 / 1.00 (2) |
| isis1 / clutter off | 0.07 / 0.04 (388) | 1.00 / 1.00 (6) | 1.00 / 1.00 (4) | 1.00 / 1.00 (2) |
| Phase 2 runs (wp6_peak, clutter on) | 0.04 / 0.03 (413) | 0.92 / 0.92 (13) | 1.00 / 1.00 (2) | 1.00 / 1.00 (2) |

Height error of the whole chain (retrieved less true, m) by band of f1/f0, median (runs): first level under the spacecraft point | deepest level | median over levels.  An association, not the first lamina's effect alone.

| Group | under 1.2 | 1.2 to 1.6 | 1.6 to 2.0 | 2.0 or more |
|---|---|---|---|---|
| chapman / clutter on | 577 / -1290 / 205 (30) | - / - / - (0) | - / - / - (0) | - / - / - (0) |
| isis1 / clutter on | 770 / 1232 / 834 (383) | 86010 / 9433 / 41169 (13) | 143811 / 13821 / 55313 (2) | 403541 / - / 252329 (2) |
| isis1 / clutter off | -331 / -99 / 1365 (388) | 246688 / 39661 / 92013 (6) | 371762 / 93375 / 181420 (4) | 539453 / 257446 / 322717 (2) |
| Phase 2 runs (wp6_peak, clutter on) | 736 / 333 / 792 (413) | 86010 / 9433 / 41169 (13) | 143811 / 13821 / 55313 (2) | 403541 / - / 252329 (2) |

### (b) The synthetic sweep: bias of the present lamination against f1/f0 (retrieved less true, m)

| Profile | Grid | f1/f0 target | f1/f0 actual | echoes | err first level | err deepest level | err median over levels | hmF2 err (completion to the peak) |
|---|---|---|---|---|---|---|---|---|
| mid_day_max | campaign | 1 | 1.02 | 29 | -29 | -56 | 50 | 252 |
| mid_day_max | campaign | 1.2 | 1.20 | 21 | -754 | -363 | -374 | 21 |
| mid_day_max | campaign | 1.4 | 1.41 | 12 | -4906 | -3022 | -3599 | -1690 |
| mid_day_max | campaign | 1.6 | - | 3 | too few echoes | | | |
| mid_day_max | campaign | 1.8 | - | 0 | too few echoes | | | |
| mid_day_max | campaign | 2 | - | 0 | too few echoes | | | |
| mid_day_max | campaign | 2.5 | - | 0 | too few echoes | | | |
| mid_day_max | campaign | 3 | - | 0 | too few echoes | | | |
| mid_day_min | campaign | 1 | 1.03 | 33 | -21 | -500 | 5 | 696 |
| mid_day_min | campaign | 1.2 | 1.25 | 29 | 17 | -496 | 16 | 699 |
| mid_day_min | campaign | 1.4 | 1.44 | 26 | -325 | -568 | -115 | 643 |
| mid_day_min | campaign | 1.6 | 1.67 | 23 | -386 | -608 | -175 | 614 |
| mid_day_min | campaign | 1.8 | 1.83 | 21 | -689 | -731 | -367 | 523 |
| mid_day_min | campaign | 2 | 2.08 | 18 | -1479 | -1093 | -880 | 263 |
| mid_day_min | campaign | 2.5 | 2.56 | 12 | -4581 | -3051 | -3210 | -997 |
| mid_day_min | campaign | 3 | 3.04 | 6 | -13336 | -10630 | -11467 | -19712 |
| mid_night_min | campaign | 1 | 1.02 | 9 | 3 | -621 | -13 | 916 |
| mid_night_min | campaign | 1.2 | - | 5 | too few echoes | | | |
| mid_night_min | campaign | 1.4 | - | 2 | too few echoes | | | |
| mid_night_min | campaign | 1.6 | - | 0 | too few echoes | | | |
| mid_night_min | campaign | 1.8 | - | 0 | too few echoes | | | |
| mid_night_min | campaign | 2 | - | 0 | too few echoes | | | |
| mid_night_min | campaign | 2.5 | - | 0 | too few echoes | | | |
| mid_night_min | campaign | 3 | - | 0 | too few echoes | | | |
| eq_evening_max | campaign | 1 | 1.01 | 6 | -6 | -1205 | -13 | 897 |
| eq_evening_max | campaign | 1.2 | - | 0 | too few echoes | | | |
| eq_evening_max | campaign | 1.4 | - | 0 | too few echoes | | | |
| eq_evening_max | campaign | 1.6 | - | 0 | too few echoes | | | |
| eq_evening_max | campaign | 1.8 | - | 0 | too few echoes | | | |
| eq_evening_max | campaign | 2 | - | 0 | too few echoes | | | |
| eq_evening_max | campaign | 2.5 | - | 0 | too few echoes | | | |
| eq_evening_max | campaign | 3 | - | 0 | too few echoes | | | |
| high_night | campaign | 1 | 1.02 | 14 | -41 | -3152 | -48 | 2174 |
| high_night | campaign | 1.2 | 1.24 | 10 | -1080 | -3628 | -844 | 1940 |
| high_night | campaign | 1.4 | 1.43 | 7 | -3800 | -5322 | -3167 | -3853 |
| high_night | campaign | 1.6 | - | 4 | too few echoes | | | |
| high_night | campaign | 1.8 | - | 2 | too few echoes | | | |
| high_night | campaign | 2 | - | 0 | too few echoes | | | |
| high_night | campaign | 2.5 | - | 0 | too few echoes | | | |
| high_night | campaign | 3 | - | 0 | too few echoes | | | |
| smoke | campaign | 1 | 1.04 | 22 | -4 | -181 | 1 | 586 |
| smoke | campaign | 1.2 | 1.24 | 18 | -390 | -286 | -162 | 515 |
| smoke | campaign | 1.4 | 1.44 | 14 | -1034 | -626 | -621 | 309 |
| smoke | campaign | 1.6 | 1.65 | 10 | -3103 | -1912 | -2166 | -285 |
| smoke | campaign | 1.8 | 1.85 | 6 | -8275 | -6027 | -6762 | -14216 |
| smoke | campaign | 2 | - | 2 | too few echoes | | | |
| smoke | campaign | 2.5 | - | 0 | too few echoes | | | |
| smoke | campaign | 3 | - | 0 | too few echoes | | | |
| exp_800km | campaign | 1 | 1.01 | 74 | -6 | 46 | 50 | - |
| exp_800km | campaign | 1.2 | 1.23 | 70 | 27 | 46 | 52 | - |
| exp_800km | campaign | 1.4 | 1.43 | 67 | -7 | 41 | 36 | - |
| exp_800km | campaign | 1.6 | 1.65 | 64 | -229 | 24 | 1 | - |
| exp_800km | campaign | 1.8 | 1.82 | 62 | -605 | -4 | -51 | - |
| exp_800km | campaign | 2 | 2.01 | 60 | -592 | -1 | -43 | - |
| exp_800km | campaign | 2.5 | 2.56 | 55 | -598 | -4 | -45 | - |
| exp_800km | campaign | 3 | 3.11 | 51 | -794 | -35 | -103 | - |
| exp_1400km | campaign | 1 | 1.03 | 132 | 12 | 3 | 6 | - |
| exp_1400km | campaign | 1.2 | 1.25 | 128 | -82 | 2 | 4 | - |
| exp_1400km | campaign | 1.4 | 1.44 | 125 | -161 | -3 | -7 | - |
| exp_1400km | campaign | 1.6 | 1.67 | 122 | -401 | -15 | -26 | - |
| exp_1400km | campaign | 1.8 | 1.84 | 120 | -849 | -36 | -71 | - |
| exp_1400km | campaign | 2 | 2.03 | 118 | -849 | -36 | -69 | - |
| exp_1400km | campaign | 2.5 | 2.59 | 113 | -956 | -46 | -87 | - |
| exp_1400km | campaign | 3 | 3.09 | 109 | -1117 | -57 | -104 | - |
| exp_1400km_wide | campaign | 1 | 1.02 | 28 | -5 | -31 | -5 | - |
| exp_1400km_wide | campaign | 1.2 | 1.24 | 24 | -342 | -99 | -152 | - |
| exp_1400km_wide | campaign | 1.4 | 1.44 | 21 | -1385 | -311 | -572 | - |
| exp_1400km_wide | campaign | 1.6 | 1.66 | 18 | -2943 | -692 | -1255 | - |
| exp_1400km_wide | campaign | 1.8 | 1.83 | 16 | -4029 | -1025 | -1792 | - |
| exp_1400km_wide | campaign | 2 | 2.02 | 14 | -5179 | -1446 | -2440 | - |
| exp_1400km_wide | campaign | 2.5 | 2.58 | 9 | -7778 | -3077 | -4693 | - |
| exp_1400km_wide | campaign | 3 | - | 5 | too few echoes | | | |
| exp_800km | topist | 1 | 1.00 | 395 | 14 | 18 | 13 | - |
| exp_800km | topist | 1.2 | 1.20 | 365 | -97 | 13 | -5 | - |
| exp_800km | topist | 1.4 | 1.40 | 339 | 2 | 16 | 5 | - |
| exp_800km | topist | 1.6 | 1.60 | 317 | -107 | 9 | -15 | - |
| exp_800km | topist | 1.8 | 1.80 | 297 | -235 | -0 | -38 | - |
| exp_800km | topist | 2 | 2.01 | 279 | -672 | -39 | -133 | - |
| exp_800km | topist | 2.5 | 2.51 | 242 | -602 | -33 | -111 | - |
| exp_800km | topist | 3 | 3.00 | 212 | -1175 | -113 | -272 | - |
| exp_1400km | topist | 1 | 1.00 | 471 | 5 | 16 | 9 | - |
| exp_1400km | topist | 1.2 | 1.21 | 440 | -133 | 12 | -7 | - |
| exp_1400km | topist | 1.4 | 1.41 | 414 | -117 | 11 | -9 | - |
| exp_1400km | topist | 1.6 | 1.61 | 392 | -560 | -7 | -69 | - |
| exp_1400km | topist | 1.8 | 1.81 | 372 | -510 | -6 | -61 | - |
| exp_1400km | topist | 2 | 2.00 | 355 | -727 | -18 | -92 | - |
| exp_1400km | topist | 2.5 | 2.50 | 318 | -914 | -29 | -108 | - |
| exp_1400km | topist | 3 | 3.01 | 287 | -1142 | -45 | -135 | - |
| exp_1400km_wide | topist | 1 | 1.00 | 219 | 5 | -4 | 5 | - |
| exp_1400km_wide | topist | 1.2 | 1.21 | 188 | -172 | -43 | -88 | - |
| exp_1400km_wide | topist | 1.4 | 1.40 | 163 | -1163 | -231 | -476 | - |
| exp_1400km_wide | topist | 1.6 | 1.61 | 140 | -2682 | -575 | -1128 | - |
| exp_1400km_wide | topist | 1.8 | 1.80 | 121 | -3851 | -910 | -1728 | - |
| exp_1400km_wide | topist | 2 | 2.01 | 103 | -5048 | -1327 | -2441 | - |
| exp_1400km_wide | topist | 2.5 | 2.50 | 66 | -7465 | -2645 | -4398 | - |
| exp_1400km_wide | topist | 3 | 3.01 | 35 | -9312 | -4936 | -7004 | - |

### (c) The synthetic curve `exp_1400km_wide` (topist grid) against the TOPIST offsets (km, profile at equal plasma frequency)

| Variant | Band of first sample over f_N | Passes | Measured median | Synthetic at the passes' ratios |
|---|---|---|---|---|
| as_scaled | under 1.2 | 11 | 11.6 | -0.1 (11) |
| as_scaled | 1.2 to 1.6 | 25 | 17.2 | -0.3 (25) |
| as_scaled | 1.6 to 2.0 | 8 | 85.6 | -1.5 (8) |
| as_scaled | 2.0 or more | 2 | 85.5 | -4.7 (2) |
| roundtrip | under 1.2 | 11 | 10.0 | -0.1 (11) |
| roundtrip | 1.2 to 1.6 | 25 | 22.7 | -0.3 (25) |
| roundtrip | 1.6 to 2.0 | 8 | 79.0 | -1.5 (8) |
| roundtrip | 2.0 or more | 2 | 83.6 | -4.7 (2) |

---

Run 2026-12-25T05:00:18+00:00.  Provenance is in `manifest.json` next to this file.  Rerunning `tss study wp6_first_lamina` from the same commit and the same configuration reproduces it.
