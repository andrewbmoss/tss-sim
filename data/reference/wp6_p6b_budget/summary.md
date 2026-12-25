# wp6_budget

WP6 Phase 6a: the two budget tables (random; bias) per WP7 configuration, by case and by f_N band

Status: **implemented**.  Work packages: WP6, WP7.  Claims: C2.  Requirements: SCI-05, SCI-07, SCI-18.

9 configurations, 540 chain runs (0 failed), 13.0 min wall on 18 workers.  A1 stepped sweep, the six Chapman profiles by five seeds, clutter on and off; the whole uncertainty step on with every optional bias term (first lamina, field model, lateral gradient at 1 deg).

### Random part, all cases pooled, clutter on (median over the retrieved points)

| Configuration | Altitude | Antenna | Runs at or better than SCI-05 | sigma_h range (m) | sigma_h start (m) | sigma_h random (m) | sigma_Ne/Ne | points |
|---|---|---|---|---|---|---|---|---|
| leo_500km_single | 500 km | 5 m | 1.00 | 280 | 679 | 1128 | 0.011 | 520 |
| wp7_a1_900km_5m | 900 km | 5 m | 0.67 | 3471 | 573 | 3658 | 0.029 | 1071 |
| wp7_a1_900km_10m | 900 km | 10 m | 0.67 | 979 | 547 | 1590 | 0.012 | 1189 |
| wp7_a1_900km_20m | 900 km | 20 m | 0.67 | 449 | 534 | 1293 | 0.010 | 1169 |
| wp7_a1_900km_40m | 900 km | 40 m | 0.67 | 330 | 526 | 1049 | 0.008 | 1191 |
| wp7_a1_1400km_5m | 1400 km | 5 m | 0.48 | 6224 | 2042 | 12962 | 0.045 | 385 |
| wp7_a1_1400km_10m | 1400 km | 10 m | 0.33 | 9010 | 3415 | 10761 | 0.060 | 878 |
| wp7_a1_1400km_20m | 1400 km | 20 m | 0.33 | 909 | 2853 | 3126 | 0.020 | 1002 |
| wp7_a1_1400km_40m | 1400 km | 40 m | 0.30 | 422 | 2699 | 3048 | 0.019 | 1024 |

### Bias budget, all cases pooled, clutter on (median over the retrieved points, metres; unsigned terms are magnitudes)

| Configuration | trace_quality | lamina_law | first_lamina | field_model | lateral_gradient (off by default) | predicted bias | measured mean error | total sigma | total without lateral |
|---|---|---|---|---|---|---|---|---|---|
| leo_500km_single | -1 | 263 | 0 | 131 | 293 | -170 | 496 | 1236 | 1204 |
| wp7_a1_900km_5m | 0 | 263 | 0 | 130 | 455 | 0 | 14878 | 3778 | 3746 |
| wp7_a1_900km_10m | 0 | 263 | 0 | 130 | 450 | -157 | 8235 | 1765 | 1684 |
| wp7_a1_900km_20m | -1 | 263 | 0 | 130 | 439 | -125 | 7142 | 1500 | 1431 |
| wp7_a1_900km_40m | -2 | 263 | 0 | 130 | 430 | -148 | 5476 | 1300 | 1195 |
| wp7_a1_1400km_5m | 811 | 263 | 0 | 84 | 754 | -125 | 149522 | 15976 | 15950 |
| wp7_a1_1400km_10m | 655 | 263 | 0 | 130 | 1016 | 594 | 137114 | 11250 | 11196 |
| wp7_a1_1400km_20m | -0 | 263 | 0 | 130 | 977 | 387 | 129038 | 4948 | 4746 |
| wp7_a1_1400km_40m | -0 | 263 | 0 | 130 | 983 | 419 | 125072 | 4965 | 4785 |

The terms and their states in the default pipeline: `leading_edge` on, `dispersion_smear` on, `mislabelling` on, `trace_quality` on, `lamina_law` on, `starting_value` on, `uncorrected_doppler` on, `first_lamina` on, `field_model` on, `lateral_gradient` off_default.

Control (leo_500km_single) against `wp6_p6b_coverage`: 1108 of 1108 points matched; largest relative difference 0.00e+00 (alt_sigma_m); in absolute terms alt_sigma_m 0, ne_sigma 0, height_error_m 0.

Not covered:
* The A2 sweep (37.3 MHz/s continuous): the tracker and the L3 chain are built for the A1 stepped sweep, so no A2 chain result exists.
* Orbit classes O1 to O3: they set local time and latitude, which the six Chapman profiles override.
* ISIS-1: measured records at the altitudes and with the instrument of ISIS-1, not a point of the WP7 grid; see wp5_rebaseline_coverage.
* Altitudes other than 900 and 1400 km, antennas other than 5, 10, 20 and 40 m, transmit power and sweep rate off the defaults.

---

Run 2026-12-25T07:59:38+00:00.  Provenance is in `manifest.json` next to this file.  Rerunning `tss study wp6_budget` from the same commit and the same configuration reproduces it.
