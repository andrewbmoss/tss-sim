# wp6_bias

WP6 Phase 1b: the steady bias split, the lamina-law slope, the leading-edge share and the differential bias of a pair

Status: **implemented**.  Work packages: WP6.  Claims: C2.  Requirements: SCI-18, SCI-07.

## (1) The steady bias of the whole chain, split

Whole chain, ordinary echo only, magnetoionic inversion, the `field_inversion` set-up at five latitudes and six seeds (median over the seeds that did not lose the low band, with the quartiles in brackets).  Retrieved less true, at matched density, in metres.  Dispersion off: the instrument model without the dispersion within a dwell.  Exact trace: the noise-free ordinary trace inverted at the same sounding frequencies, with the true starting value and with the tracker's.

| Latitude | Full chain | Dispersion off | Exact, tracker start | Exact, true start | = Dispersion smear | + Leading edge and extraction | + Starting value | + Lamina discretisation |
|---|---|---|---|---|---|---|---|---|
| 0 | -339 (-834 to 1113) | 1049 (1047 to 1078) | -39 | -56 | -1388 | 1088 | 17 | -56 |
| 20 | -65 (-472 to 1120) | 982 (964 to 984) | -34 | -48 | -1046 | 1015 | 14 | -48 |
| 40 | -1117 (-1128 to -1111) | -93 (-118 to 9416) | 1 | -73 | -1024 | -94 | 74 | -73 |
| 60 | 2338 (2262 to 2390) | -2480 (-2496 to -2457) | 37 | -148 | 4818 | -2517 | 185 | -148 |
| 80 | -86 (-100 to -52) | -633 (-638 to -630) | -319 | -305 | 547 | -315 | -13 | -305 |

## (2) The lamina law

Exact ordinary trace, true starting value, height error at matched density (retrieved less true).  The slope through the origin against depth and the share of the variance it explains show that depth is not the variable; the rms and median error are what the budget carries.

| Case | Levels | Median error (m) | RMS error (m) | Largest error (m) | Slope against depth | Variance explained by it |
|---|---|---|---|---|---|---|
| mid_day_max | 30 | -3 | 984 | 5249 | -0.0051 | 0.18 |
| mid_day_min | 34 | 369 | 722 | 3592 | 0.0004 | -0.07 |
| mid_night_min | 10 | 62 | 4373 | 13750 | -0.0285 | 0.37 |
| eq_evening_max | 6 | -242 | 582 | 1272 | -0.0178 | 0.84 |
| high_night | 13 | 513 | 943 | 2837 | -0.0011 | -0.03 |
| smoke | 23 | 161 | 1097 | 5156 | -0.0036 | 0.11 |
| exp_theta_5 | 53 | 2194 | 2000 | 2332 | 0.0052 | -0.41 |
| exp_theta_10 | 53 | 1954 | 1754 | 2058 | 0.0046 | -0.13 |
| exp_theta_30 | 53 | 985 | 925 | 1175 | 0.0025 | 0.47 |
| exp_theta_50 | 53 | 642 | 609 | 784 | 0.0016 | 0.39 |
| exp_theta_70 | 53 | 522 | 497 | 633 | 0.0013 | 0.23 |
| exp_theta_90 | 53 | 492 | 468 | 594 | 0.0012 | 0.15 |
| all cases | 434 | 560 | 1309 | 13750 | 0.0025 | 0.14 |
| Chapman cases | 116 | 104 | 1552 | 13750 | -0.0038 | 0.06 |

**Lamina-law magnitude for the budget: 964 m** (the median over the six Chapman profiles of the rms error).

## (3) The leading-edge share of the range bias

Clean samples of the 60 Chapman runs of `wp6_startdefaults_campaign` (dispersion on): 606 samples, median residual -6 m.  The same 60 runs with the dispersion within a dwell switched off: 883 samples, median 641 m.  **Leading-edge share 0.00**, dispersion smear 1.00.

## (4) The differential bias of a pair

A Chapman layer moved up by 0.4 to 8.0 km in 24 steps (`rigid`) or moved and with its scale height raised by 10 % (`non_rigid`); noise-free ordinary traces inverted with the tracker's starting value or the true one; the retrieved difference of heights at 25 common plasma frequencies less the truth difference (metres), from the lowest frequency both cover to the fourth-highest level of the shorter profile.  What the two passes share cancels; this is what does not.

| Profile | Shape | Start | Comparisons | Median (m) | 5th to 95th (m) | RMS (m) | RMS / dt at 1, 4.4, 8.7 min (m/s) |
|---|---|---|---|---|---|---|---|
| mid_day_max | rigid | tracker | 600 | 185 | -34 to 873 | 489 | 8.14, 1.85, 0.94 |
| mid_day_max | rigid | in_situ | 600 | 55 | -41 to 121 | 72 | 1.20, 0.27, 0.14 |
| mid_day_max | non_rigid | tracker | 600 | 123 | -24 to 733 | 454 | 7.57, 1.72, 0.87 |
| mid_day_max | non_rigid | in_situ | 600 | 53 | -10 to 89 | 59 | 0.98, 0.22, 0.11 |
| mid_day_min | rigid | tracker | 600 | -45 | -299 to 538 | 503 | 8.39, 1.91, 0.96 |
| mid_day_min | rigid | in_situ | 600 | -20 | -80 to 22 | 38 | 0.63, 0.14, 0.07 |
| mid_day_min | non_rigid | tracker | 600 | -12 | -289 to 738 | 570 | 9.50, 2.16, 1.09 |
| mid_day_min | non_rigid | in_situ | 600 | -19 | -78 to 17 | 38 | 0.63, 0.14, 0.07 |
| mid_night_min | rigid | tracker | 600 | -683 | -2297 to 824 | 1304 | 21.73, 4.94, 2.50 |
| mid_night_min | rigid | in_situ | 600 | -57 | -101 to -25 | 64 | 1.07, 0.24, 0.12 |
| mid_night_min | non_rigid | tracker | 600 | -1030 | -2288 to 697 | 1373 | 22.88, 5.20, 2.63 |
| mid_night_min | non_rigid | in_situ | 600 | -53 | -110 to -25 | 63 | 1.06, 0.24, 0.12 |
| eq_evening_max | rigid | tracker | 600 | -291 | -2195 to 1485 | 1171 | 19.52, 4.44, 2.24 |
| eq_evening_max | rigid | in_situ | 600 | 3 | -64 to 50 | 35 | 0.59, 0.13, 0.07 |
| eq_evening_max | non_rigid | tracker | 600 | 463 | -2181 to 3220 | 1763 | 29.38, 6.68, 3.38 |
| eq_evening_max | non_rigid | in_situ | 600 | 6 | -77 to 90 | 53 | 0.88, 0.20, 0.10 |
| high_night | rigid | tracker | 600 | -2232 | -4788 to -367 | 2720 | 45.34, 10.30, 5.21 |
| high_night | rigid | in_situ | 600 | 2 | -62 to 101 | 52 | 0.86, 0.20, 0.10 |
| high_night | non_rigid | tracker | 600 | -941 | -4881 to 1303 | 2475 | 41.26, 9.38, 4.74 |
| high_night | non_rigid | in_situ | 600 | 21 | -111 to 103 | 65 | 1.08, 0.25, 0.12 |
| smoke | rigid | tracker | 600 | 201 | -45 to 1104 | 713 | 11.89, 2.70, 1.37 |
| smoke | rigid | in_situ | 600 | -9 | -49 to 35 | 27 | 0.44, 0.10, 0.05 |
| smoke | non_rigid | tracker | 600 | 59 | -97 to 1064 | 779 | 12.98, 2.95, 1.49 |
| smoke | non_rigid | in_situ | 600 | -16 | -58 to 31 | 31 | 0.51, 0.12, 0.06 |

Pooled over the six profiles:

| Shape | Start | Comparisons | Median (m) | RMS (m) | 95th percentile of |error| (m) |
|---|---|---|---|---|---|
| rigid | tracker | 3600 | -30 | 1383 | 3165 |
| rigid | in_situ | 3600 | -11 | 51 | 103 |
| non_rigid | tracker | 3600 | 12 | 1429 | 3220 |
| non_rigid | in_situ | 3600 | -11 | 53 | 100 |

---

Run 2026-12-29T16:25:54+00:00.  Provenance is in `manifest.json` next to this file.  Rerunning `tss study wp6_bias` from the same commit and the same configuration reproduces it.
