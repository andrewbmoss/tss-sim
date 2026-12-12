# wp6_first_lamina

WP6 first-lamina plan step 1: f1/f0 on the pinned runs and the bias of the linear first lamina (measure only)

Status: **implemented**.  Work packages: WP6.  Claims: C2.  Requirements: SCI-05, SCI-07.

WP6 first-lamina plan, step 1: how far the linear first lamina is exposed.  Measure only: no lamination, tracker, pinned reference or number is changed.

Pinned runs: 860 of `wp6_default_campaign` (ratio from the first retrieved level), Phase 2 runs flagged from `wp6_default_peak_chapman` and `wp6_default_peak_isis1`.

### (a) f1 / f0 on the pinned runs (f0 the true plasma frequency at the spacecraft)

| Group | Runs | f1/f0 median [Q1, Q3] | share at or above 1.2 | 1.6 | 2.0 | f1/f0_used median |
|---|---|---|---|---|---|---|
| chapman / clutter on | 30 | 1.05 [1.03, 1.07] | 0.00 | 0.00 | 0.00 | 1.05 |
| chapman / clutter off | 30 | 1.01 [1.01, 1.05] | 0.00 | 0.00 | 0.00 | 1.02 |
| isis1 / clutter on | 400 | 1.06 [1.04, 1.09] | 0.05 | 0.02 | 0.01 | 1.05 |
| isis1 / clutter off | 400 | 1.03 [1.01, 1.04] | 0.04 | 0.03 | 0.01 | 1.03 |
| Phase 2 runs (wp6_peak, clutter on) | 430 | 1.06 [1.04, 1.09] | 0.05 | 0.02 | 0.01 | 1.05 |
| ISIS-1 in Phase 2 | 400 | 1.06 [1.04, 1.09] | 0.05 | 0.02 | 0.01 | 1.05 |
| chapman / eq_evening_max (both clutters) | 10 | 1.01 [1.01, 1.01] | 0.00 | 0.00 | 0.00 | 1.02 |
| chapman / high_night (both clutters) | 10 | 1.05 [1.05, 1.05] | 0.00 | 0.00 | 0.00 | 1.04 |
| chapman / mid_day_max (both clutters) | 10 | 1.02 [1.01, 1.03] | 0.00 | 0.00 | 0.00 | 1.02 |
| chapman / mid_day_min (both clutters) | 10 | 1.05 [1.00, 1.11] | 0.00 | 0.00 | 0.00 | 1.06 |
| chapman / mid_night_min (both clutters) | 10 | 1.05 [1.05, 1.05] | 0.00 | 0.00 | 0.00 | 1.06 |
| chapman / smoke (both clutters) | 10 | 1.04 [1.02, 1.07] | 0.00 | 0.00 | 0.00 | 1.04 |
| isis1 / f_N at spacecraft 1.5 to 4 MHz | 452 | 1.05 [1.03, 1.08] | 0.02 | 0.00 | 0.00 | 1.05 |
| isis1 / f_N at spacecraft 4 MHz or more | 118 | 1.02 [1.01, 1.04] | 0.00 | 0.00 | 0.00 | 1.02 |
| isis1 / f_N at spacecraft under 1.5 MHz | 230 | 1.04 [1.02, 1.07] | 0.12 | 0.07 | 0.02 | 1.03 |
| isis1 / high/day/high_sun | 62 | 1.04 [1.02, 1.06] | 0.02 | 0.00 | 0.00 | 1.04 |
| isis1 / high/day/low_sun | 6 | 1.13 [1.09, 6.75] | 0.33 | 0.33 | 0.33 | 1.04 |
| isis1 / high/night/high_sun | 72 | 1.04 [1.03, 1.06] | 0.10 | 0.04 | 0.00 | 1.04 |
| isis1 / high/night/low_sun | 4 | 2.65 [1.09, 4.19] | 0.50 | 0.50 | 0.50 | 1.07 |
| isis1 / low/day/high_sun | 212 | 1.04 [1.02, 1.07] | 0.01 | 0.00 | 0.00 | 1.03 |
| isis1 / low/night/high_sun | 166 | 1.04 [1.02, 1.06] | 0.04 | 0.02 | 0.01 | 1.05 |
| isis1 / mid/day/high_sun | 160 | 1.04 [1.02, 1.07] | 0.02 | 0.01 | 0.01 | 1.03 |
| isis1 / mid/day/low_sun | 2 | 1.05 [1.04, 1.06] | 0.00 | 0.00 | 0.00 | 1.04 |
| isis1 / mid/night/high_sun | 114 | 1.05 [1.03, 1.09] | 0.11 | 0.04 | 0.00 | 1.05 |
| isis1 / mid/night/low_sun | 2 | 1.04 [1.04, 1.04] | 0.00 | 0.00 | 0.00 | 1.04 |

Where the truth's own first O echo is (the lowest frequency above f0 at which the truth returned one), for the runs whose retrieval starts at f1/f0 of 1.2 or more: median f1_truth/f0 [Q1, Q3], and the median number of truth echoes under the first level used.

| Group | Runs with f1/f0 at or above 1.2 | f1_truth/f0 median [Q1, Q3] | truth echoes under f1, median |
|---|---|---|---|
| isis1 / clutter on | 20 | 1.02 [1.01, 1.04] | 6 |
| isis1 / clutter off | 15 | 1.03 [1.01, 1.04] | 12 |
| Phase 2 runs (wp6_peak, clutter on) | 20 | 1.02 [1.01, 1.04] | 6 |
| ISIS-1 in Phase 2 | 20 | 1.02 [1.01, 1.04] | 6 |
| isis1 / f_N at spacecraft 1.5 to 4 MHz | 7 | 1.03 [1.02, 1.04] | 6 |
| isis1 / f_N at spacecraft under 1.5 MHz | 28 | 1.03 [1.01, 1.05] | 10 |
| isis1 / high/day/high_sun | 1 | 1.05 [1.05, 1.05] | 6 |
| isis1 / high/day/low_sun | 2 | 2.42 [2.42, 2.42] | 26 |
| isis1 / high/night/high_sun | 7 | 1.04 [1.02, 1.04] | 7 |
| isis1 / high/night/low_sun | 2 | 1.66 [1.66, 1.66] | 19 |
| isis1 / low/day/high_sun | 2 | 1.03 [1.03, 1.03] | 24 |
| isis1 / low/night/high_sun | 6 | 1.02 [1.01, 1.04] | 10 |
| isis1 / mid/day/high_sun | 3 | 1.01 [1.01, 1.03] | 4 |
| isis1 / mid/night/high_sun | 12 | 1.01 [1.01, 1.03] | 8 |

Share of runs failing SCI-05 (above 0.15) and SCI-07 (above 20 km) by band of f1/f0, each over the span the chain measured (runs): 

| Group | under 1.2 | 1.2 to 1.6 | 1.6 to 2.0 | 2.0 or more |
|---|---|---|---|---|
| chapman / clutter on | 0.00 / 0.00 (30) | - / - (0) | - / - (0) | - / - (0) |
| isis1 / clutter on | 0.09 / 0.04 (380) | 0.92 / 0.92 (13) | 1.00 / 1.00 (4) | 1.00 / 1.00 (3) |
| isis1 / clutter off | 0.13 / 0.08 (385) | 1.00 / 1.00 (5) | 1.00 / 1.00 (6) | 1.00 / 1.00 (4) |
| Phase 2 runs (wp6_peak, clutter on) | 0.09 / 0.04 (410) | 0.92 / 0.92 (13) | 1.00 / 1.00 (4) | 1.00 / 1.00 (3) |

Height error of the whole chain (retrieved less true, m) by band of f1/f0, median (runs): first level under the spacecraft point | deepest level | median over levels.  An association, not the first lamina's effect alone.

| Group | under 1.2 | 1.2 to 1.6 | 1.6 to 2.0 | 2.0 or more |
|---|---|---|---|---|
| chapman / clutter on | 577 / -1182 / 760 (30) | - / - / - (0) | - / - / - (0) | - / - / - (0) |
| isis1 / clutter on | 754 / 1867 / 1372 (380) | 126314 / 25121 / 51886 (13) | 174183 / 35105 / 68747 (4) | 153159 / 89350 / 103636 (3) |
| isis1 / clutter off | -231 / 628 / 1806 (385) | 220904 / 38951 / 94081 (5) | 332178 / 86455 / 167785 (6) | 307763 / 203907 / 193712 (4) |
| Phase 2 runs (wp6_peak, clutter on) | 735 / 1228 / 1286 (410) | 126314 / 25121 / 51886 (13) | 174183 / 35105 / 68747 (4) | 153159 / 89350 / 103636 (3) |

### (b) The synthetic sweep: bias of the present lamination against f1/f0 (retrieved less true, m)

| Profile | Grid | f1/f0 target | f1/f0 actual | echoes | err first level | err deepest level | err median over levels | hmF2 err (completion to the peak) |
|---|---|---|---|---|---|---|---|---|
| mid_day_max | campaign | 1 | 1.02 | 29 | -12 | -1380 | 79 | 777 |
| mid_day_max | campaign | 1.2 | 1.20 | 21 | 1146 | -967 | 646 | 1048 |
| mid_day_max | campaign | 1.4 | 1.41 | 12 | 1305 | -534 | 968 | 1335 |
| mid_day_max | campaign | 1.6 | - | 3 | too few echoes | | | |
| mid_day_max | campaign | 1.8 | - | 0 | too few echoes | | | |
| mid_day_max | campaign | 2 | - | 0 | too few echoes | | | |
| mid_day_max | campaign | 2.5 | - | 0 | too few echoes | | | |
| mid_day_max | campaign | 3 | - | 0 | too few echoes | | | |
| mid_day_min | campaign | 1 | 1.03 | 33 | -1 | -1474 | 359 | 1481 |
| mid_day_min | campaign | 1.2 | 1.25 | 29 | 1788 | -1180 | 965 | 1692 |
| mid_day_min | campaign | 1.4 | 1.44 | 26 | 4211 | -506 | 1956 | 2163 |
| mid_day_min | campaign | 1.6 | 1.67 | 23 | 7690 | 818 | 3783 | 3047 |
| mid_day_min | campaign | 1.8 | 1.83 | 21 | 9959 | 1981 | 5354 | 3781 |
| mid_day_min | campaign | 2 | 2.08 | 18 | 13029 | 4060 | 7950 | 4973 |
| mid_day_min | campaign | 2.5 | 2.56 | 12 | 17634 | 9042 | 13254 | 6768 |
| mid_day_min | campaign | 3 | 3.04 | 6 | 17464 | 12551 | 15483 | 22147 |
| mid_night_min | campaign | 1 | 1.02 | 9 | 38 | -2944 | 53 | 3777 |
| mid_night_min | campaign | 1.2 | - | 5 | too few echoes | | | |
| mid_night_min | campaign | 1.4 | - | 2 | too few echoes | | | |
| mid_night_min | campaign | 1.6 | - | 0 | too few echoes | | | |
| mid_night_min | campaign | 1.8 | - | 0 | too few echoes | | | |
| mid_night_min | campaign | 2 | - | 0 | too few echoes | | | |
| mid_night_min | campaign | 2.5 | - | 0 | too few echoes | | | |
| mid_night_min | campaign | 3 | - | 0 | too few echoes | | | |
| eq_evening_max | campaign | 1 | 1.01 | 6 | -1 | -3713 | -313 | 1007 |
| eq_evening_max | campaign | 1.2 | - | 0 | too few echoes | | | |
| eq_evening_max | campaign | 1.4 | - | 0 | too few echoes | | | |
| eq_evening_max | campaign | 1.6 | - | 0 | too few echoes | | | |
| eq_evening_max | campaign | 1.8 | - | 0 | too few echoes | | | |
| eq_evening_max | campaign | 2 | - | 0 | too few echoes | | | |
| eq_evening_max | campaign | 2.5 | - | 0 | too few echoes | | | |
| eq_evening_max | campaign | 3 | - | 0 | too few echoes | | | |
| high_night | campaign | 1 | 1.02 | 14 | -15 | -9585 | 455 | 3936 |
| high_night | campaign | 1.2 | 1.24 | 10 | 2327 | -8718 | 1869 | 5537 |
| high_night | campaign | 1.4 | 1.43 | 7 | 4769 | -7067 | 3597 | 8840 |
| high_night | campaign | 1.6 | - | 4 | too few echoes | | | |
| high_night | campaign | 1.8 | - | 2 | too few echoes | | | |
| high_night | campaign | 2 | - | 0 | too few echoes | | | |
| high_night | campaign | 2.5 | - | 0 | too few echoes | | | |
| high_night | campaign | 3 | - | 0 | too few echoes | | | |
| smoke | campaign | 1 | 1.04 | 22 | 57 | -1279 | 152 | 1257 |
| smoke | campaign | 1.2 | 1.24 | 18 | 1289 | -913 | 691 | 1443 |
| smoke | campaign | 1.4 | 1.44 | 14 | 3601 | 257 | 2176 | 1828 |
| smoke | campaign | 1.6 | 1.65 | 10 | 5277 | 1784 | 3820 | 8110 |
| smoke | campaign | 1.8 | 1.85 | 6 | 4684 | 2361 | 3969 | 8031 |
| smoke | campaign | 2 | - | 2 | too few echoes | | | |
| smoke | campaign | 2.5 | - | 0 | too few echoes | | | |
| smoke | campaign | 3 | - | 0 | too few echoes | | | |
| exp_800km | campaign | 1 | 1.01 | 74 | 3 | 662 | 877 | - |
| exp_800km | campaign | 1.2 | 1.23 | 70 | 2928 | 808 | 1348 | - |
| exp_800km | campaign | 1.4 | 1.43 | 67 | 8034 | 1210 | 2091 | - |
| exp_800km | campaign | 1.6 | 1.65 | 64 | 14622 | 1939 | 3401 | - |
| exp_800km | campaign | 1.8 | 1.82 | 62 | 19479 | 2641 | 4613 | - |
| exp_800km | campaign | 2 | 2.01 | 60 | 25105 | 3591 | 6204 | - |
| exp_800km | campaign | 2.5 | 2.56 | 55 | 40562 | 7187 | 11909 | - |
| exp_800km | campaign | 3 | 3.11 | 51 | 53919 | 11741 | 18807 | - |
| exp_1400km | campaign | 1 | 1.03 | 132 | 63 | 458 | 785 | - |
| exp_1400km | campaign | 1.2 | 1.25 | 128 | 4312 | 595 | 1088 | - |
| exp_1400km | campaign | 1.4 | 1.44 | 125 | 11073 | 938 | 1738 | - |
| exp_1400km | campaign | 1.6 | 1.67 | 122 | 19642 | 1549 | 2850 | - |
| exp_1400km | campaign | 1.8 | 1.84 | 120 | 25920 | 2137 | 3891 | - |
| exp_1400km | campaign | 2 | 2.03 | 118 | 33140 | 2929 | 5272 | - |
| exp_1400km | campaign | 2.5 | 2.59 | 113 | 53032 | 5930 | 10367 | - |
| exp_1400km | campaign | 3 | 3.09 | 109 | 68761 | 9318 | 15924 | - |
| exp_1400km_wide | campaign | 1 | 1.02 | 28 | 67 | 3646 | 3090 | - |
| exp_1400km_wide | campaign | 1.2 | 1.24 | 24 | 10034 | 5204 | 6318 | - |
| exp_1400km_wide | campaign | 1.4 | 1.44 | 21 | 25990 | 9353 | 13464 | - |
| exp_1400km_wide | campaign | 1.6 | 1.66 | 18 | 46607 | 17061 | 25171 | - |
| exp_1400km_wide | campaign | 1.8 | 1.83 | 16 | 62473 | 24796 | 35774 | - |
| exp_1400km_wide | campaign | 2 | 2.02 | 14 | 79700 | 35153 | 48869 | - |
| exp_1400km_wide | campaign | 2.5 | 2.58 | 9 | 128076 | 76968 | 95288 | - |
| exp_1400km_wide | campaign | 3 | - | 5 | too few echoes | | | |
| exp_800km | topist | 1 | 1.00 | 395 | 14 | 79 | 66 | - |
| exp_800km | topist | 1.2 | 1.20 | 365 | 2146 | 191 | 434 | - |
| exp_800km | topist | 1.4 | 1.40 | 339 | 7387 | 592 | 1605 | - |
| exp_800km | topist | 1.6 | 1.60 | 317 | 13194 | 1208 | 3229 | - |
| exp_800km | topist | 1.8 | 1.80 | 297 | 19324 | 2046 | 5268 | - |
| exp_800km | topist | 2 | 2.01 | 279 | 25115 | 3053 | 7481 | - |
| exp_800km | topist | 2.5 | 2.51 | 242 | 39141 | 6261 | 13812 | - |
| exp_800km | topist | 3 | 3.00 | 212 | 50969 | 10190 | 20543 | - |
| exp_1400km | topist | 1 | 1.00 | 471 | 5 | 101 | 84 | - |
| exp_1400km | topist | 1.2 | 1.21 | 440 | 3013 | 197 | 463 | - |
| exp_1400km | topist | 1.4 | 1.41 | 414 | 9749 | 519 | 1595 | - |
| exp_1400km | topist | 1.6 | 1.61 | 392 | 16903 | 1004 | 3150 | - |
| exp_1400km | topist | 1.8 | 1.81 | 372 | 24915 | 1690 | 5154 | - |
| exp_1400km | topist | 2 | 2.00 | 355 | 32155 | 2472 | 7265 | - |
| exp_1400km | topist | 2.5 | 2.50 | 318 | 49882 | 5045 | 13460 | - |
| exp_1400km | topist | 3 | 3.01 | 287 | 66170 | 8391 | 20537 | - |
| exp_1400km_wide | topist | 1 | 1.00 | 219 | 5 | 186 | 142 | - |
| exp_1400km_wide | topist | 1.2 | 1.21 | 188 | 7715 | 1384 | 2609 | - |
| exp_1400km_wide | topist | 1.4 | 1.40 | 163 | 22915 | 5070 | 9320 | - |
| exp_1400km_wide | topist | 1.6 | 1.61 | 140 | 41413 | 11449 | 19605 | - |
| exp_1400km_wide | topist | 1.8 | 1.80 | 121 | 59497 | 19635 | 31523 | - |
| exp_1400km_wide | topist | 2 | 2.01 | 103 | 78381 | 30467 | 45911 | - |
| exp_1400km_wide | topist | 2.5 | 2.50 | 66 | 121768 | 65761 | 86605 | - |
| exp_1400km_wide | topist | 3 | 3.01 | 35 | 162100 | 115577 | 134871 | - |

### (c) The synthetic curve `exp_1400km_wide` (topist grid) against the TOPIST offsets (km, profile at equal plasma frequency)

| Variant | Band of first sample over f_N | Passes | Measured median | Synthetic at the passes' ratios |
|---|---|---|---|---|
| as_scaled | under 1.2 | 11 | 11.6 | 1.7 (11) |
| as_scaled | 1.2 to 1.6 | 25 | 17.2 | 7.0 (25) |
| as_scaled | 1.6 to 2.0 | 8 | 85.6 | 27.3 (8) |
| as_scaled | 2.0 or more | 2 | 85.5 | 90.4 (2) |
| roundtrip | under 1.2 | 11 | 10.0 | 1.7 (11) |
| roundtrip | 1.2 to 1.6 | 25 | 22.7 | 7.0 (25) |
| roundtrip | 1.6 to 2.0 | 8 | 79.0 | 27.3 (8) |
| roundtrip | 2.0 or more | 2 | 83.6 | 90.4 (2) |

---

Run 2026-12-12T15:04:46+00:00.  Provenance is in `manifest.json` next to this file.  Rerunning `tss study wp6_first_lamina` from the same commit and the same configuration reproduces it.
