# wp6_budget

WP6 Phase 6a: the two budget tables (random; bias) per WP7 configuration, by case and by f_N band

Status: **implemented**.  Work packages: WP6, WP7.  Claims: C2.  Requirements: SCI-05, SCI-07, SCI-18.

9 configurations, 540 chain runs (0 failed), 12.6 min wall on 18 workers.  A1 stepped sweep, the six Chapman profiles by five seeds, clutter on and off; the whole uncertainty step on with every optional bias term (first lamina, field model, lateral gradient at 10 deg).

### Random part, all cases pooled, clutter on (median over the retrieved points)

| Configuration | Altitude | Antenna | Runs at or better than SCI-05 | sigma_h range (m) | sigma_h start (m) | sigma_h random (m) | sigma_Ne/Ne | points |
|---|---|---|---|---|---|---|---|---|
| leo_500km_single | 500 km | 5 m | 1.00 | 281 | 656 | 1091 | 0.010 | 520 |
| wp7_a1_900km_5m | 900 km | 5 m | 0.67 | 3359 | 457 | 3531 | 0.027 | 1065 |
| wp7_a1_900km_10m | 900 km | 10 m | 0.67 | 970 | 421 | 1463 | 0.011 | 1183 |
| wp7_a1_900km_20m | 900 km | 20 m | 0.67 | 444 | 422 | 1189 | 0.009 | 1160 |
| wp7_a1_900km_40m | 900 km | 40 m | 0.67 | 348 | 409 | 991 | 0.007 | 1172 |
| wp7_a1_1400km_5m | 1400 km | 5 m | 0.36 | 7821 | 2632 | 11815 | 0.036 | 424 |
| wp7_a1_1400km_10m | 1400 km | 10 m | 0.33 | 9151 | 2859 | 10420 | 0.059 | 861 |
| wp7_a1_1400km_20m | 1400 km | 20 m | 0.33 | 894 | 2229 | 2528 | 0.016 | 973 |
| wp7_a1_1400km_40m | 1400 km | 40 m | 0.33 | 416 | 2147 | 2271 | 0.014 | 1004 |

### Bias budget, all cases pooled, clutter on (median over the retrieved points, metres; unsigned terms are magnitudes)

| Configuration | trace_quality | lamina_law | first_lamina | field_model | lateral_gradient (off by default) | predicted bias | measured mean error | total sigma | total without lateral |
|---|---|---|---|---|---|---|---|---|---|
| leo_500km_single | -1 | 263 | 0 | 131 | 2964 | -170 | 496 | 3270 | 1170 |
| wp7_a1_900km_5m | 0 | 263 | 0 | 130 | 4587 | -10 | 14889 | 6897 | 3567 |
| wp7_a1_900km_10m | 0 | 263 | 0 | 130 | 4523 | -165 | 8414 | 5106 | 1581 |
| wp7_a1_900km_20m | -1 | 263 | 0 | 130 | 4465 | -141 | 7530 | 4918 | 1324 |
| wp7_a1_900km_40m | -2 | 263 | 0 | 130 | 4309 | -163 | 5936 | 4752 | 1148 |
| wp7_a1_1400km_5m | 1296 | 263 | 0 | 84 | 8586 | 0 | 186135 | 18717 | 12158 |
| wp7_a1_1400km_10m | 635 | 263 | 0 | 130 | 10195 | 578 | 139156 | 15825 | 10748 |
| wp7_a1_1400km_20m | 0 | 263 | 0 | 130 | 9861 | 207 | 132466 | 11204 | 3536 |
| wp7_a1_1400km_40m | -0 | 263 | 0 | 130 | 9925 | 207 | 128454 | 11141 | 3214 |

The terms and their states in the default pipeline: `leading_edge` on, `dispersion_smear` on, `mislabelling` on, `trace_quality` on, `lamina_law` on, `starting_value` on, `uncorrected_doppler` on, `first_lamina` on, `field_model` on, `lateral_gradient` off_default.

Control (leo_500km_single) against `wp6_startdefaults_coverage`: 1108 of 1108 points matched; largest relative difference 0.00e+00 (alt_sigma_m); in absolute terms alt_sigma_m 0, ne_sigma 0, height_error_m 0.

Not covered:
* The A2 sweep (37.3 MHz/s continuous): the tracker and the L3 chain are built for the A1 stepped sweep, so no A2 chain result exists.
* Orbit classes O1 to O3: they set local time and latitude, which the six Chapman profiles override.
* ISIS-1: measured records at the altitudes and with the instrument of ISIS-1, not a point of the WP7 grid; see wp5_rebaseline_coverage.
* Altitudes other than 900 and 1400 km, antennas other than 5, 10, 20 and 40 m, transmit power and sweep rate off the defaults.

---

Run 2026-12-29T18:13:10+00:00.  Provenance is in `manifest.json` next to this file.  Rerunning `tss study wp6_budget` from the same commit and the same configuration reproduces it.
