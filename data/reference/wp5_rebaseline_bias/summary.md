# wp6_bias

WP6 Phase 1b: the steady bias split, the lamina-law slope, the leading-edge share and the differential bias of a pair

Status: **implemented**.  Work packages: WP6.  Claims: C2.  Requirements: SCI-18, SCI-07.

## (1) The steady bias of the whole chain, split

Whole chain, ordinary echo only, magnetoionic inversion, the `field_inversion` set-up at five latitudes and six seeds (median over the seeds that did not lose the low band, with the quartiles in brackets).  Retrieved less true, at matched density, in metres.  Dispersion off: the instrument model without the dispersion within a dwell.  Exact trace: the noise-free ordinary trace inverted at the same sounding frequencies, with the true starting value and with the tracker's.

| Latitude | Full chain | Dispersion off | Exact, tracker start | Exact, true start | = Dispersion smear | + Leading edge and extraction | + Starting value | + Lamina discretisation |
|---|---|---|---|---|---|---|---|---|
| 0 | -527 (-910 to 1365) | 1513 (1511 to 1542) | 76 | 246 | -2040 | 1436 | -170 | 246 |
| 20 | -311 (-620 to 1384) | 1476 (1459 to 1479) | 75 | 243 | -1787 | 1402 | -168 | 243 |
| 40 | -748 (-754 to -739) | 931 (917 to 10912) | 202 | 413 | -1679 | 729 | -210 | 413 |
| 60 | 2092 (2016 to 2144) | -1687 (-1704 to -1668) | 410 | 714 | 3779 | -2097 | -304 | 714 |
| 80 | -125 (-133 to 4) | -604 (-609 to -604) | 395 | 1019 | 479 | -999 | -624 | 1019 |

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

Clean samples of the 60 Chapman runs of `wp5_rebaseline_campaign` (dispersion on): 606 samples, median residual -6 m.  The same 60 runs with the dispersion within a dwell switched off: 885 samples, median 642 m.  **Leading-edge share 0.00**, dispersion smear 1.00.

## (4) The differential bias of a pair

A Chapman layer moved up by 0.4 to 8.0 km in 24 steps (`rigid`) or moved and with its scale height raised by 10 % (`non_rigid`); noise-free ordinary traces inverted with the tracker's starting value or the true one; the retrieved difference of heights at 25 common plasma frequencies less the truth difference (metres), from the lowest frequency both cover to the fourth-highest level of the shorter profile.  What the two passes share cancels; this is what does not.

| Profile | Shape | Start | Comparisons | Median (m) | 5th to 95th (m) | RMS (m) | RMS / dt at 1, 4.4, 8.7 min (m/s) |
|---|---|---|---|---|---|---|---|
| mid_day_max | rigid | tracker | 600 | 104 | -117 to 1152 | 569 | 9.48, 2.16, 1.09 |
| mid_day_max | rigid | in_situ | 600 | 51 | -44 to 120 | 71 | 1.18, 0.27, 0.14 |
| mid_day_max | non_rigid | tracker | 600 | 29 | -254 to 937 | 501 | 8.35, 1.90, 0.96 |
| mid_day_max | non_rigid | in_situ | 600 | 33 | -45 to 67 | 42 | 0.71, 0.16, 0.08 |
| mid_day_min | rigid | tracker | 600 | 124 | -142 to 1177 | 653 | 10.88, 2.47, 1.25 |
| mid_day_min | rigid | in_situ | 600 | -28 | -90 to 19 | 45 | 0.75, 0.17, 0.09 |
| mid_day_min | non_rigid | tracker | 600 | 139 | -285 to 1293 | 699 | 11.64, 2.65, 1.34 |
| mid_day_min | non_rigid | in_situ | 600 | -47 | -181 to 2 | 86 | 1.43, 0.32, 0.16 |
| mid_night_min | rigid | tracker | 600 | 1495 | 70 to 4014 | 2118 | 35.30, 8.02, 4.06 |
| mid_night_min | rigid | in_situ | 600 | -52 | -103 to -15 | 60 | 1.00, 0.23, 0.11 |
| mid_night_min | non_rigid | tracker | 600 | 799 | -604 to 2982 | 1511 | 25.19, 5.73, 2.90 |
| mid_night_min | non_rigid | in_situ | 600 | -113 | -188 to -78 | 124 | 2.06, 0.47, 0.24 |
| eq_evening_max | rigid | tracker | 600 | 574 | -908 to 2749 | 1386 | 23.10, 5.25, 2.65 |
| eq_evening_max | rigid | in_situ | 600 | 53 | -14 to 96 | 58 | 0.97, 0.22, 0.11 |
| eq_evening_max | non_rigid | tracker | 600 | 1199 | -772 to 4094 | 2129 | 35.48, 8.06, 4.08 |
| eq_evening_max | non_rigid | in_situ | 600 | 124 | 35 to 230 | 146 | 2.43, 0.55, 0.28 |
| high_night | rigid | tracker | 600 | -2436 | -5334 to -386 | 2968 | 49.47, 11.24, 5.69 |
| high_night | rigid | in_situ | 600 | -71 | -162 to -1 | 90 | 1.50, 0.34, 0.17 |
| high_night | non_rigid | tracker | 600 | -1213 | -6090 to 1046 | 3083 | 51.38, 11.68, 5.91 |
| high_night | non_rigid | in_situ | 600 | -194 | -342 to -93 | 216 | 3.59, 0.82, 0.41 |
| smoke | rigid | tracker | 600 | 263 | -242 to 1513 | 829 | 13.82, 3.14, 1.59 |
| smoke | rigid | in_situ | 600 | -19 | -65 to 22 | 33 | 0.55, 0.12, 0.06 |
| smoke | non_rigid | tracker | 600 | -53 | -485 to 1409 | 850 | 14.16, 3.22, 1.63 |
| smoke | non_rigid | in_situ | 600 | -49 | -147 to -13 | 68 | 1.14, 0.26, 0.13 |

Pooled over the six profiles:

| Shape | Start | Comparisons | Median (m) | RMS (m) | 95th percentile of |error| (m) |
|---|---|---|---|---|---|
| rigid | tracker | 3600 | 159 | 1666 | 3736 |
| rigid | in_situ | 3600 | -20 | 62 | 117 |
| non_rigid | tracker | 3600 | 93 | 1721 | 4081 |
| non_rigid | in_situ | 3600 | -50 | 127 | 246 |

---

Run 2026-12-17T05:27:04+00:00.  Provenance is in `manifest.json` next to this file.  Rerunning `tss study wp6_bias` from the same commit and the same configuration reproduces it.
