# wp6_budget

WP6 Phase 6a: the two budget tables (random; bias) per WP7 configuration, by case and by f_N band

Status: **implemented**.  Work packages: WP6, WP7.  Claims: C2.  Requirements: SCI-05, SCI-07, SCI-18.

9 configurations, 540 chain runs (0 failed), 13.9 min wall on 18 workers.  A1 stepped sweep, the six Chapman profiles by five seeds, clutter on and off; the whole uncertainty step on with every optional bias term (first lamina, field model, lateral gradient at 10 deg).

### Random part, all cases pooled, clutter on (median over the retrieved points)

| Configuration | Altitude | Antenna | Runs at or better than SCI-05 | sigma_h range (m) | sigma_h start (m) | sigma_h random (m) | sigma_Ne/Ne | points |
|---|---|---|---|---|---|---|---|---|
| leo_500km_single | 500 km | 5 m | 1.00 | 280 | 656 | 1092 | 0.010 | 520 |
| wp7_a1_900km_5m | 900 km | 5 m | 0.67 | 3471 | 461 | 3575 | 0.028 | 1071 |
| wp7_a1_900km_10m | 900 km | 10 m | 0.67 | 979 | 429 | 1479 | 0.011 | 1189 |
| wp7_a1_900km_20m | 900 km | 20 m | 0.67 | 449 | 433 | 1209 | 0.009 | 1169 |
| wp7_a1_900km_40m | 900 km | 40 m | 0.67 | 330 | 419 | 981 | 0.007 | 1191 |
| wp7_a1_1400km_5m | 1400 km | 5 m | 0.48 | 6224 | 1931 | 9161 | 0.036 | 385 |
| wp7_a1_1400km_10m | 1400 km | 10 m | 0.33 | 9010 | 2769 | 10157 | 0.058 | 878 |
| wp7_a1_1400km_20m | 1400 km | 20 m | 0.33 | 909 | 2140 | 2530 | 0.016 | 1002 |
| wp7_a1_1400km_40m | 1400 km | 40 m | 0.30 | 422 | 2104 | 2352 | 0.015 | 1024 |

### Bias budget, all cases pooled, clutter on (median over the retrieved points, metres; unsigned terms are magnitudes)

| Configuration | trace_quality | lamina_law | first_lamina | field_model | lateral_gradient (off by default) | predicted bias | measured mean error | total sigma | total without lateral |
|---|---|---|---|---|---|---|---|---|---|
| leo_500km_single | -1 | 263 | 0 | 131 | 2964 | -170 | 496 | 3272 | 1172 |
| wp7_a1_900km_5m | 0 | 263 | 0 | 130 | 4596 | -1 | 14878 | 7028 | 3649 |
| wp7_a1_900km_10m | 0 | 263 | 0 | 130 | 4542 | -163 | 8235 | 5124 | 1592 |
| wp7_a1_900km_20m | -1 | 263 | 0 | 130 | 4435 | -140 | 7142 | 4918 | 1345 |
| wp7_a1_900km_40m | -2 | 263 | 0 | 130 | 4340 | -159 | 5476 | 4765 | 1138 |
| wp7_a1_1400km_5m | 811 | 263 | 0 | 84 | 7614 | -125 | 149522 | 16891 | 10870 |
| wp7_a1_1400km_10m | 655 | 263 | 0 | 130 | 10261 | 594 | 137114 | 15651 | 10591 |
| wp7_a1_1400km_20m | -0 | 263 | 0 | 130 | 9866 | 197 | 129038 | 11130 | 3511 |
| wp7_a1_1400km_40m | -0 | 263 | 0 | 130 | 9930 | 230 | 125072 | 11202 | 3415 |

The terms and their states in the default pipeline: `leading_edge` on, `dispersion_smear` on, `mislabelling` on, `trace_quality` on, `lamina_law` on, `starting_value` on, `uncorrected_doppler` on, `first_lamina` on, `field_model` on, `lateral_gradient` off_default.

Control (leo_500km_single) against `wp6_p6c_coverage`: 1108 of 1108 points matched; largest relative difference 0.00e+00 (alt_sigma_m); in absolute terms alt_sigma_m 0, ne_sigma 0, height_error_m 0.

Not covered:
* The A2 sweep (37.3 MHz/s continuous): the tracker and the L3 chain are built for the A1 stepped sweep, so no A2 chain result exists.
* Orbit classes O1 to O3: they set local time and latitude, which the six Chapman profiles override.
* ISIS-1: measured records at the altitudes and with the instrument of ISIS-1, not a point of the WP7 grid; see wp5_rebaseline_coverage.
* Altitudes other than 900 and 1400 km, antennas other than 5, 10, 20 and 40 m, transmit power and sweep rate off the defaults.

---

Run 2026-12-26T18:17:15+00:00.  Provenance is in `manifest.json` next to this file.  Rerunning `tss study wp6_budget` from the same commit and the same configuration reproduces it.
