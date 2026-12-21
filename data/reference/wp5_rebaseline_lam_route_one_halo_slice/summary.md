# wp5_route_one

Route one at signal level: C3 scenes with noise, fading, oscillator, leakage and halo

Status: **implemented**.  Work packages: WP5.  Claims: C3.  Requirements: SCI-15, INS-15, INS-26.

# wp5_route_one: route one at signal level

24 rows; seeds per case 1.  Definitions in the module `tss.studies.wp5_route_one`; every row in `wp5_route_one_echoes.csv.gz`.

## Drift-mode SNR per sweep at the link budget (TV assumption 1)

| scene | SNR per sweep, dB (median) |
|---|---|
| A_free_5MHz_500km_x0_v25 | 30.6 |

## Monte Carlo

| scene | level | tau_c s | estimator | n | detected | formed | RMS m/s | robust | bound | outliers | SNR dB |
|---|---|---|---|---|---|---|---|---|---|---|---|
| A_free_5MHz_500km_x0_v25 | 10 | none | pinned | 1 | 1 | 1 | 7.58 | 0.00 | 2.28 | 100.0% | 10.0 |
| A_free_5MHz_500km_x0_v25 | 10 | none | joint | 1 | 1 | 1 | 1.10 | 0.00 | 2.28 | 0.0% | 10.0 |
| A_free_5MHz_500km_x0_v25 | 10 | none | joint_fading | 1 | 1 | 1 | 0.91 | 0.00 | 2.28 | 0.0% | 10.0 |
| A_free_5MHz_500km_x0_v25 | link | none | pinned | 1 | 1 | 1 | 0.19 | 0.00 | 0.21 | 0.0% | 30.6 |
| A_free_5MHz_500km_x0_v25 | link | none | joint | 1 | 1 | 1 | 0.25 | 0.00 | 0.21 | 0.0% | 30.6 |
| A_free_5MHz_500km_x0_v25 | link | none | joint_fading | 1 | 1 | 1 | 0.15 | 0.00 | 0.21 | 0.0% | 30.6 |
| A_free_5MHz_500km_x0_v25 | 10 | 0.1 | pinned | 1 | 1 | 0 | - | - | 14.92 | - | 10.0 |
| A_free_5MHz_500km_x0_v25 | 10 | 0.1 | joint | 1 | 1 | 0 | - | - | 14.92 | - | 10.0 |
| A_free_5MHz_500km_x0_v25 | 10 | 0.1 | joint_fading | 1 | 1 | 0 | - | - | 14.92 | - | 10.0 |
| A_free_5MHz_500km_x0_v25 | link | 0.1 | pinned | 1 | 1 | 0 | - | - | 8.76 | - | 30.6 |
| A_free_5MHz_500km_x0_v25 | link | 0.1 | joint | 1 | 1 | 0 | - | - | 8.76 | - | 30.6 |
| A_free_5MHz_500km_x0_v25 | link | 0.1 | joint_fading | 1 | 1 | 0 | - | - | 8.76 | - | 30.6 |
| A_free_5MHz_500km_x0_v25 | 10 | 0.5 | pinned | 1 | 1 | 0 | - | - | 6.58 | - | 10.0 |
| A_free_5MHz_500km_x0_v25 | 10 | 0.5 | joint | 1 | 1 | 0 | - | - | 6.58 | - | 10.0 |
| A_free_5MHz_500km_x0_v25 | 10 | 0.5 | joint_fading | 1 | 1 | 0 | - | - | 6.58 | - | 10.0 |
| A_free_5MHz_500km_x0_v25 | link | 0.5 | pinned | 1 | 1 | 1 | 51.63 | 0.00 | 3.51 | 100.0% | 30.6 |
| A_free_5MHz_500km_x0_v25 | link | 0.5 | joint | 1 | 1 | 1 | 61.06 | 0.00 | 3.51 | 100.0% | 30.6 |
| A_free_5MHz_500km_x0_v25 | link | 0.5 | joint_fading | 1 | 1 | 1 | 13.27 | 0.00 | 3.51 | 100.0% | 30.6 |
| A_free_5MHz_500km_x0_v25 | 10 | 1 | pinned | 1 | 1 | 0 | - | - | 5.23 | - | 10.0 |
| A_free_5MHz_500km_x0_v25 | 10 | 1 | joint | 1 | 1 | 0 | - | - | 5.23 | - | 10.0 |
| A_free_5MHz_500km_x0_v25 | 10 | 1 | joint_fading | 1 | 1 | 0 | - | - | 5.23 | - | 10.0 |
| A_free_5MHz_500km_x0_v25 | link | 1 | pinned | 1 | 1 | 1 | 36.40 | 0.00 | 2.47 | 100.0% | 30.6 |
| A_free_5MHz_500km_x0_v25 | link | 1 | joint | 1 | 1 | 1 | 15.87 | 0.00 | 2.47 | 100.0% | 30.6 |
| A_free_5MHz_500km_x0_v25 | link | 1 | joint_fading | 1 | 1 | 1 | 4.69 | 0.00 | 2.47 | 0.0% | 30.6 |

---

Run 2026-12-21T17:10:33+00:00.  Provenance is in `manifest.json` next to this file.  Rerunning `tss study wp5_route_one` from the same commit and the same configuration reproduces it.
