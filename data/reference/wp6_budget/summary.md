# wp6_budget

WP6 Phase 6a: the two budget tables (random; bias) per WP7 configuration, by case and by f_N band

Status: **implemented**.  Work packages: WP6, WP7.  Claims: C2.  Requirements: SCI-05, SCI-07, SCI-18.

9 configurations, 540 chain runs (0 failed), 11.8 min wall on 18 workers.  A1 stepped sweep, the six Chapman profiles by five seeds, clutter on and off; the whole uncertainty step on with every optional bias term (first lamina, field model, lateral gradient at 1 deg).

### Random part, all cases pooled, clutter on (median over the retrieved points)

| Configuration | Altitude | Antenna | Runs at or better than SCI-05 | sigma_h range (m) | sigma_h start (m) | sigma_h random (m) | sigma_Ne/Ne | points |
|---|---|---|---|---|---|---|---|---|
| leo_500km_single | 500 km | 5 m | 1.00 | 294 | 776 | 1186 | 0.010 | 524 |
| wp7_a1_900km_5m | 900 km | 5 m | 0.67 | 2935 | 600 | 3261 | 0.024 | 1093 |
| wp7_a1_900km_10m | 900 km | 10 m | 0.67 | 959 | 580 | 1540 | 0.012 | 1208 |
| wp7_a1_900km_20m | 900 km | 20 m | 0.67 | 453 | 581 | 1345 | 0.011 | 1198 |
| wp7_a1_900km_40m | 900 km | 40 m | 0.67 | 331 | 556 | 1139 | 0.009 | 1213 |
| wp7_a1_1400km_5m | 1400 km | 5 m | 0.24 | 6673 | 1198 | 10052 | 0.040 | 404 |
| wp7_a1_1400km_10m | 1400 km | 10 m | 0.20 | 9265 | 2987 | 10502 | 0.059 | 892 |
| wp7_a1_1400km_20m | 1400 km | 20 m | 0.33 | 915 | 2732 | 3062 | 0.020 | 1006 |
| wp7_a1_1400km_40m | 1400 km | 40 m | 0.30 | 417 | 2625 | 2952 | 0.019 | 1031 |

### Bias budget, all cases pooled, clutter on (median over the retrieved points, metres; unsigned terms are magnitudes)

| Configuration | trace_quality | lamina_law | first_lamina | field_model | lateral_gradient (off by default) | predicted bias | measured mean error | total sigma | total without lateral |
|---|---|---|---|---|---|---|---|---|---|
| leo_500km_single | -0 | 964 | 0 | 121 | 294 | -145 | 720 | 1599 | 1573 |
| wp7_a1_900km_5m | 0 | 964 | 0 | 121 | 447 | -92 | 17771 | 3465 | 3443 |
| wp7_a1_900km_10m | -0 | 964 | 0 | 121 | 448 | -263 | 10145 | 1943 | 1860 |
| wp7_a1_900km_20m | -0 | 964 | 0 | 121 | 441 | -242 | 9407 | 1802 | 1743 |
| wp7_a1_900km_40m | -1 | 964 | 0 | 121 | 430 | -258 | 7648 | 1654 | 1570 |
| wp7_a1_1400km_5m | 888 | 964 | 0 | 81 | 801 | 805 | 160333 | 11733 | 11673 |
| wp7_a1_1400km_10m | 589 | 964 | 0 | 121 | 1017 | 769 | 143714 | 14368 | 14280 |
| wp7_a1_1400km_20m | -0 | 964 | 0 | 121 | 987 | -311 | 135120 | 5045 | 4816 |
| wp7_a1_1400km_40m | 0 | 964 | 0 | 121 | 993 | -291 | 131114 | 5106 | 4896 |

The terms and their states in the default pipeline: `leading_edge` on, `dispersion_smear` on, `mislabelling` on, `trace_quality` on, `lamina_law` on, `starting_value` on, `uncorrected_doppler` on, `first_lamina` on, `field_model` on, `lateral_gradient` off_default.

Control (leo_500km_single) against `wp5_rebaseline_coverage`: 1118 of 1118 points matched; largest relative difference 2.67e-03 (height_error_m); in absolute terms alt_sigma_m 0.00283, ne_sigma 1e+04, height_error_m 0.125.

Not covered:
* The A2 sweep (37.3 MHz/s continuous): the tracker and the L3 chain are built for the A1 stepped sweep, so no A2 chain result exists.
* Orbit classes O1 to O3: they set local time and latitude, which the six Chapman profiles override.
* ISIS-1: measured records at the altitudes and with the instrument of ISIS-1, not a point of the WP7 grid; see wp5_rebaseline_coverage.
* Altitudes other than 900 and 1400 km, antennas other than 5, 10, 20 and 40 m, transmit power and sweep rate off the defaults.

---

Run 2026-12-22T01:51:04+00:00.  Provenance is in `manifest.json` next to this file.  Rerunning `tss study wp6_budget` from the same commit and the same configuration reproduces it.
