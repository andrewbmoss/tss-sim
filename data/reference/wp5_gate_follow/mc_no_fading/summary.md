# wp5_route_one

Route one at signal level: C3 scenes with noise, fading, oscillator, leakage and halo

Status: **implemented**.  Work packages: WP5.  Claims: C3.  Requirements: SCI-15, INS-15, INS-26.

# wp5_route_one: route one at signal level

16272 rows; seeds per case 100.  Definitions in the module `tss.studies.wp5_route_one`; every row in `wp5_route_one_echoes.csv.gz`.

## The budget points at 10 dB beside TV Table c3r1budget

The budget total includes the ephemeris and range-scale terms, which are not simulated.

| scene | tau_c s | estimator | formed | n | RMS m/s | TV budget total m/s |
|---|---|---|---|---|---|---|
| E_plasma_5MHz_P500km_v25 | none | pinned | 36 | 100 | 6.32 | 10.8 |
| E_plasma_5MHz_P500km_v25 | none | joint | 36 | 100 | 3.00 | 10.8 |
| E_plasma_5MHz_P500km_v25 | none | joint_fading | 36 | 100 | 3.36 | 10.8 |
| E_plasma_10MHz_P500km_v25 | none | pinned | 33 | 100 | 4.13 | 10.6 |
| E_plasma_10MHz_P500km_v25 | none | joint | 33 | 100 | 1.64 | 10.6 |
| E_plasma_10MHz_P500km_v25 | none | joint_fading | 33 | 100 | 1.66 | 10.6 |

## Drift-mode SNR per sweep at the link budget (TV assumption 1)

| scene | SNR per sweep, dB (median) |
|---|---|
| A_free_3MHz_500km_x0_v25 | 25.8 |
| A_free_5MHz_500km_x0_v25 | 30.6 |
| A_free_10MHz_500km_x0_v25 | 35.8 |
| A_free_5MHz_1000km_x0_v25 | 23.8 |
| A_plasma_3MHz_mu0.5_x0_v25 | 30.3 |
| A_plasma_5MHz_mu0.5_x0_v25 | 30.1 |
| A_plasma_10MHz_mu0.8_x0_v25 | 34.2 |
| E_plasma_5MHz_P500km_v25 | 30.6 |
| E_plasma_10MHz_P500km_v25 | 35.8 |

## Monte Carlo

| scene | level | tau_c s | estimator | n | detected | formed | RMS m/s | robust | bound | outliers | SNR dB |
|---|---|---|---|---|---|---|---|---|---|---|---|
| A_free_3MHz_500km_x0_v25 | 0 | none | pinned | 100 | 3 | 0 | - | - | 9.26 | - | -0.0 |
| A_free_3MHz_500km_x0_v25 | 0 | none | joint | 100 | 3 | 0 | - | - | 9.26 | - | -0.0 |
| A_free_3MHz_500km_x0_v25 | 0 | none | joint_fading | 100 | 3 | 0 | - | - | 9.26 | - | -0.0 |
| A_free_3MHz_500km_x0_v25 | 5 | none | pinned | 100 | 63 | 5 | 29.41 | 30.69 | 5.20 | 60.0% | 5.0 |
| A_free_3MHz_500km_x0_v25 | 5 | none | joint | 100 | 63 | 5 | 208.30 | 1.46 | 5.20 | 40.0% | 5.0 |
| A_free_3MHz_500km_x0_v25 | 5 | none | joint_fading | 100 | 63 | 5 | 0.79 | 0.52 | 5.20 | 0.0% | 5.0 |
| A_free_3MHz_500km_x0_v25 | 10 | none | pinned | 100 | 100 | 45 | 7.32 | 8.22 | 2.93 | 22.2% | 10.0 |
| A_free_3MHz_500km_x0_v25 | 10 | none | joint | 100 | 100 | 45 | 3.47 | 2.93 | 2.93 | 0.0% | 10.0 |
| A_free_3MHz_500km_x0_v25 | 10 | none | joint_fading | 100 | 100 | 45 | 4.17 | 3.66 | 2.93 | 2.2% | 10.0 |
| A_free_3MHz_500km_x0_v25 | 15 | none | pinned | 100 | 100 | 99 | 3.47 | 3.46 | 1.65 | 17.2% | 15.0 |
| A_free_3MHz_500km_x0_v25 | 15 | none | joint | 100 | 100 | 99 | 1.82 | 1.82 | 1.65 | 0.0% | 15.0 |
| A_free_3MHz_500km_x0_v25 | 15 | none | joint_fading | 100 | 100 | 99 | 1.91 | 1.84 | 1.65 | 0.0% | 15.0 |
| A_free_3MHz_500km_x0_v25 | 20 | none | pinned | 100 | 100 | 100 | 1.71 | 1.52 | 0.93 | 13.0% | 20.0 |
| A_free_3MHz_500km_x0_v25 | 20 | none | joint | 100 | 100 | 100 | 0.97 | 1.04 | 0.93 | 1.0% | 20.0 |
| A_free_3MHz_500km_x0_v25 | 20 | none | joint_fading | 100 | 100 | 100 | 1.38 | 1.32 | 0.93 | 4.0% | 20.0 |
| A_free_3MHz_500km_x0_v25 | link | none | pinned | 100 | 100 | 100 | 0.71 | 0.68 | 0.47 | 2.0% | 25.8 |
| A_free_3MHz_500km_x0_v25 | link | none | joint | 100 | 100 | 100 | 0.51 | 0.55 | 0.47 | 1.0% | 25.8 |
| A_free_3MHz_500km_x0_v25 | link | none | joint_fading | 100 | 100 | 100 | 0.74 | 0.73 | 0.47 | 6.0% | 25.8 |
| A_free_5MHz_500km_x0_v25 | 0 | none | pinned | 100 | 0 | 0 | - | - | 7.22 | - | 0.0 |
| A_free_5MHz_500km_x0_v25 | 0 | none | joint | 100 | 0 | 0 | - | - | 7.22 | - | 0.0 |
| A_free_5MHz_500km_x0_v25 | 0 | none | joint_fading | 100 | 0 | 0 | - | - | 7.22 | - | 0.0 |
| A_free_5MHz_500km_x0_v25 | 5 | none | pinned | 100 | 54 | 7 | 14.92 | 2.93 | 4.06 | 28.6% | 5.0 |
| A_free_5MHz_500km_x0_v25 | 5 | none | joint | 100 | 54 | 7 | 4.45 | 4.14 | 4.06 | 0.0% | 5.0 |
| A_free_5MHz_500km_x0_v25 | 5 | none | joint_fading | 100 | 54 | 7 | 5.21 | 1.86 | 4.06 | 0.0% | 5.0 |
| A_free_5MHz_500km_x0_v25 | 10 | none | pinned | 100 | 100 | 41 | 7.12 | 8.26 | 2.28 | 41.5% | 10.0 |
| A_free_5MHz_500km_x0_v25 | 10 | none | joint | 100 | 100 | 41 | 2.26 | 2.18 | 2.28 | 0.0% | 10.0 |
| A_free_5MHz_500km_x0_v25 | 10 | none | joint_fading | 100 | 100 | 41 | 2.33 | 2.14 | 2.28 | 0.0% | 10.0 |
| A_free_5MHz_500km_x0_v25 | 15 | none | pinned | 100 | 100 | 98 | 2.52 | 2.73 | 1.28 | 15.3% | 15.0 |
| A_free_5MHz_500km_x0_v25 | 15 | none | joint | 100 | 100 | 98 | 1.26 | 1.33 | 1.28 | 0.0% | 15.0 |
| A_free_5MHz_500km_x0_v25 | 15 | none | joint_fading | 100 | 100 | 98 | 1.27 | 1.18 | 1.28 | 0.0% | 15.0 |
| A_free_5MHz_500km_x0_v25 | 20 | none | pinned | 100 | 100 | 100 | 1.23 | 1.16 | 0.72 | 9.0% | 20.0 |
| A_free_5MHz_500km_x0_v25 | 20 | none | joint | 100 | 100 | 100 | 0.73 | 0.77 | 0.72 | 0.0% | 20.0 |
| A_free_5MHz_500km_x0_v25 | 20 | none | joint_fading | 100 | 100 | 100 | 0.90 | 0.91 | 0.72 | 2.0% | 20.0 |
| A_free_5MHz_500km_x0_v25 | link | none | pinned | 100 | 100 | 100 | 0.33 | 0.33 | 0.21 | 6.0% | 30.6 |
| A_free_5MHz_500km_x0_v25 | link | none | joint | 100 | 100 | 100 | 0.22 | 0.22 | 0.21 | 0.0% | 30.6 |
| A_free_5MHz_500km_x0_v25 | link | none | joint_fading | 100 | 100 | 100 | 0.30 | 0.30 | 0.21 | 4.0% | 30.6 |
| A_free_10MHz_500km_x0_v25 | 0 | none | pinned | 100 | 0 | 0 | - | - | 5.28 | - | 0.0 |
| A_free_10MHz_500km_x0_v25 | 0 | none | joint | 100 | 0 | 0 | - | - | 5.28 | - | 0.0 |
| A_free_10MHz_500km_x0_v25 | 0 | none | joint_fading | 100 | 0 | 0 | - | - | 5.28 | - | 0.0 |
| A_free_10MHz_500km_x0_v25 | 5 | none | pinned | 100 | 28 | 3 | 8.31 | 13.72 | 2.97 | 66.7% | 5.0 |
| A_free_10MHz_500km_x0_v25 | 5 | none | joint | 100 | 28 | 3 | 3.55 | 4.24 | 2.97 | 0.0% | 5.0 |
| A_free_10MHz_500km_x0_v25 | 5 | none | joint_fading | 100 | 28 | 3 | 3.63 | 4.41 | 2.97 | 0.0% | 5.0 |
| A_free_10MHz_500km_x0_v25 | 10 | none | pinned | 100 | 100 | 40 | 4.50 | 4.79 | 1.67 | 25.0% | 10.0 |
| A_free_10MHz_500km_x0_v25 | 10 | none | joint | 100 | 100 | 40 | 1.77 | 1.70 | 1.67 | 0.0% | 10.0 |
| A_free_10MHz_500km_x0_v25 | 10 | none | joint_fading | 100 | 100 | 40 | 1.89 | 1.53 | 1.67 | 2.5% | 10.0 |
| A_free_10MHz_500km_x0_v25 | 15 | none | pinned | 100 | 100 | 88 | 1.75 | 1.60 | 0.94 | 9.1% | 15.0 |
| A_free_10MHz_500km_x0_v25 | 15 | none | joint | 100 | 100 | 88 | 0.87 | 0.87 | 0.94 | 0.0% | 15.0 |
| A_free_10MHz_500km_x0_v25 | 15 | none | joint_fading | 100 | 100 | 88 | 0.98 | 0.87 | 0.94 | 0.0% | 15.0 |
| A_free_10MHz_500km_x0_v25 | 20 | none | pinned | 100 | 100 | 100 | 0.96 | 1.05 | 0.53 | 9.0% | 20.0 |
| A_free_10MHz_500km_x0_v25 | 20 | none | joint | 100 | 100 | 100 | 0.52 | 0.52 | 0.53 | 0.0% | 20.0 |
| A_free_10MHz_500km_x0_v25 | 20 | none | joint_fading | 100 | 100 | 100 | 0.70 | 0.57 | 0.53 | 4.0% | 20.0 |
| A_free_10MHz_500km_x0_v25 | link | none | pinned | 100 | 100 | 100 | 0.17 | 0.15 | 0.09 | 14.0% | 35.8 |
| A_free_10MHz_500km_x0_v25 | link | none | joint | 100 | 100 | 100 | 0.11 | 0.12 | 0.09 | 2.0% | 35.8 |
| A_free_10MHz_500km_x0_v25 | link | none | joint_fading | 100 | 100 | 100 | 0.13 | 0.11 | 0.09 | 6.0% | 35.8 |
| A_free_5MHz_1000km_x0_v25 | 0 | none | pinned | 100 | 2 | 0 | - | - | 5.06 | - | -0.0 |
| A_free_5MHz_1000km_x0_v25 | 0 | none | joint | 100 | 2 | 0 | - | - | 5.06 | - | -0.0 |
| A_free_5MHz_1000km_x0_v25 | 0 | none | joint_fading | 100 | 2 | 0 | - | - | 5.06 | - | -0.0 |
| A_free_5MHz_1000km_x0_v25 | 5 | none | pinned | 100 | 97 | 10 | 17.77 | 14.21 | 2.85 | 60.0% | 5.0 |
| A_free_5MHz_1000km_x0_v25 | 5 | none | joint | 100 | 97 | 10 | 50.90 | 8.57 | 2.85 | 40.0% | 5.0 |
| A_free_5MHz_1000km_x0_v25 | 5 | none | joint_fading | 100 | 97 | 10 | 3.24 | 2.57 | 2.85 | 0.0% | 5.0 |
| A_free_5MHz_1000km_x0_v25 | 10 | none | pinned | 100 | 100 | 48 | 4.36 | 4.48 | 1.60 | 25.0% | 10.0 |
| A_free_5MHz_1000km_x0_v25 | 10 | none | joint | 100 | 100 | 48 | 1.70 | 1.13 | 1.60 | 0.0% | 10.0 |
| A_free_5MHz_1000km_x0_v25 | 10 | none | joint_fading | 100 | 100 | 48 | 1.85 | 1.22 | 1.60 | 2.1% | 10.0 |
| A_free_5MHz_1000km_x0_v25 | 15 | none | pinned | 100 | 100 | 100 | 1.63 | 1.46 | 0.90 | 8.0% | 15.0 |
| A_free_5MHz_1000km_x0_v25 | 15 | none | joint | 100 | 100 | 100 | 0.86 | 0.82 | 0.90 | 0.0% | 15.0 |
| A_free_5MHz_1000km_x0_v25 | 15 | none | joint_fading | 100 | 100 | 100 | 1.08 | 1.06 | 0.90 | 1.0% | 15.0 |
| A_free_5MHz_1000km_x0_v25 | 20 | none | pinned | 100 | 100 | 100 | 0.78 | 0.96 | 0.51 | 4.0% | 20.0 |
| A_free_5MHz_1000km_x0_v25 | 20 | none | joint | 100 | 100 | 100 | 0.49 | 0.46 | 0.51 | 0.0% | 20.0 |
| A_free_5MHz_1000km_x0_v25 | 20 | none | joint_fading | 100 | 100 | 100 | 0.72 | 0.78 | 0.51 | 2.0% | 20.0 |
| A_free_5MHz_1000km_x0_v25 | link | none | pinned | 100 | 100 | 100 | 0.49 | 0.54 | 0.33 | 3.0% | 23.8 |
| A_free_5MHz_1000km_x0_v25 | link | none | joint | 100 | 100 | 100 | 0.34 | 0.29 | 0.33 | 1.0% | 23.8 |
| A_free_5MHz_1000km_x0_v25 | link | none | joint_fading | 100 | 100 | 100 | 0.47 | 0.43 | 0.33 | 5.0% | 23.8 |
| A_plasma_3MHz_mu0.5_x0_v25 | 0 | none | pinned | 100 | 0 | 0 | - | - | 14.69 | - | 0.0 |
| A_plasma_3MHz_mu0.5_x0_v25 | 0 | none | joint | 100 | 0 | 0 | - | - | 14.69 | - | 0.0 |
| A_plasma_3MHz_mu0.5_x0_v25 | 0 | none | joint_fading | 100 | 0 | 0 | - | - | 14.69 | - | 0.0 |
| A_plasma_3MHz_mu0.5_x0_v25 | 5 | none | pinned | 100 | 59 | 2 | 38.00 | 56.16 | 8.26 | 100.0% | 5.0 |
| A_plasma_3MHz_mu0.5_x0_v25 | 5 | none | joint | 100 | 59 | 2 | 8.86 | 12.58 | 8.26 | 0.0% | 5.0 |
| A_plasma_3MHz_mu0.5_x0_v25 | 5 | none | joint_fading | 100 | 59 | 2 | 9.15 | 13.19 | 8.26 | 0.0% | 5.0 |
| A_plasma_3MHz_mu0.5_x0_v25 | 10 | none | pinned | 100 | 100 | 29 | 12.98 | 14.82 | 4.65 | 34.5% | 10.0 |
| A_plasma_3MHz_mu0.5_x0_v25 | 10 | none | joint | 100 | 100 | 29 | 3.51 | 3.69 | 4.65 | 0.0% | 10.0 |
| A_plasma_3MHz_mu0.5_x0_v25 | 10 | none | joint_fading | 100 | 100 | 29 | 3.80 | 3.80 | 4.65 | 0.0% | 10.0 |
| A_plasma_3MHz_mu0.5_x0_v25 | 15 | none | pinned | 100 | 100 | 96 | 4.44 | 4.33 | 2.61 | 10.4% | 15.0 |
| A_plasma_3MHz_mu0.5_x0_v25 | 15 | none | joint | 100 | 100 | 96 | 2.44 | 2.69 | 2.61 | 0.0% | 15.0 |
| A_plasma_3MHz_mu0.5_x0_v25 | 15 | none | joint_fading | 100 | 100 | 96 | 2.76 | 2.88 | 2.61 | 0.0% | 15.0 |
| A_plasma_3MHz_mu0.5_x0_v25 | 20 | none | pinned | 100 | 100 | 100 | 2.27 | 2.14 | 1.47 | 6.0% | 20.0 |
| A_plasma_3MHz_mu0.5_x0_v25 | 20 | none | joint | 100 | 100 | 100 | 1.43 | 1.45 | 1.47 | 1.0% | 20.0 |
| A_plasma_3MHz_mu0.5_x0_v25 | 20 | none | joint_fading | 100 | 100 | 100 | 1.71 | 1.57 | 1.47 | 1.0% | 20.0 |
| A_plasma_3MHz_mu0.5_x0_v25 | link | none | pinned | 100 | 100 | 100 | 0.66 | 0.73 | 0.45 | 4.0% | 30.3 |
| A_plasma_3MHz_mu0.5_x0_v25 | link | none | joint | 100 | 100 | 100 | 0.45 | 0.43 | 0.45 | 1.0% | 30.3 |
| A_plasma_3MHz_mu0.5_x0_v25 | link | none | joint_fading | 100 | 100 | 100 | 0.56 | 0.51 | 0.45 | 2.0% | 30.3 |
| A_plasma_5MHz_mu0.5_x0_v25 | 0 | none | pinned | 100 | 1 | 0 | - | - | 7.51 | - | 0.0 |
| A_plasma_5MHz_mu0.5_x0_v25 | 0 | none | joint | 100 | 1 | 0 | - | - | 7.51 | - | 0.0 |
| A_plasma_5MHz_mu0.5_x0_v25 | 0 | none | joint_fading | 100 | 1 | 0 | - | - | 7.51 | - | 0.0 |
| A_plasma_5MHz_mu0.5_x0_v25 | 5 | none | pinned | 100 | 81 | 6 | 20.52 | 18.79 | 4.22 | 50.0% | 5.0 |
| A_plasma_5MHz_mu0.5_x0_v25 | 5 | none | joint | 100 | 81 | 6 | 59.37 | 3.24 | 4.22 | 33.3% | 5.0 |
| A_plasma_5MHz_mu0.5_x0_v25 | 5 | none | joint_fading | 100 | 81 | 6 | 3.13 | 3.24 | 4.22 | 0.0% | 5.0 |
| A_plasma_5MHz_mu0.5_x0_v25 | 10 | none | pinned | 100 | 100 | 29 | 6.67 | 7.24 | 2.37 | 24.1% | 10.0 |
| A_plasma_5MHz_mu0.5_x0_v25 | 10 | none | joint | 100 | 100 | 29 | 2.77 | 2.70 | 2.37 | 0.0% | 10.0 |
| A_plasma_5MHz_mu0.5_x0_v25 | 10 | none | joint_fading | 100 | 100 | 29 | 2.93 | 2.80 | 2.37 | 0.0% | 10.0 |
| A_plasma_5MHz_mu0.5_x0_v25 | 15 | none | pinned | 100 | 100 | 98 | 2.57 | 2.81 | 1.34 | 10.2% | 15.0 |
| A_plasma_5MHz_mu0.5_x0_v25 | 15 | none | joint | 100 | 100 | 98 | 1.24 | 1.18 | 1.34 | 0.0% | 15.0 |
| A_plasma_5MHz_mu0.5_x0_v25 | 15 | none | joint_fading | 100 | 100 | 98 | 1.40 | 1.48 | 1.34 | 0.0% | 15.0 |
| A_plasma_5MHz_mu0.5_x0_v25 | 20 | none | pinned | 100 | 100 | 100 | 1.07 | 1.11 | 0.75 | 2.0% | 20.0 |
| A_plasma_5MHz_mu0.5_x0_v25 | 20 | none | joint | 100 | 100 | 100 | 0.67 | 0.63 | 0.75 | 0.0% | 20.0 |
| A_plasma_5MHz_mu0.5_x0_v25 | 20 | none | joint_fading | 100 | 100 | 100 | 0.86 | 0.94 | 0.75 | 0.0% | 20.0 |
| A_plasma_5MHz_mu0.5_x0_v25 | link | none | pinned | 100 | 100 | 100 | 0.36 | 0.35 | 0.23 | 3.0% | 30.1 |
| A_plasma_5MHz_mu0.5_x0_v25 | link | none | joint | 100 | 100 | 100 | 0.23 | 0.20 | 0.23 | 0.0% | 30.1 |
| A_plasma_5MHz_mu0.5_x0_v25 | link | none | joint_fading | 100 | 100 | 100 | 0.31 | 0.29 | 0.23 | 3.0% | 30.1 |
| A_plasma_10MHz_mu0.8_x0_v25 | 0 | none | pinned | 100 | 2 | 0 | - | - | 4.86 | - | -0.0 |
| A_plasma_10MHz_mu0.8_x0_v25 | 0 | none | joint | 100 | 2 | 0 | - | - | 4.86 | - | -0.0 |
| A_plasma_10MHz_mu0.8_x0_v25 | 0 | none | joint_fading | 100 | 2 | 0 | - | - | 4.86 | - | -0.0 |
| A_plasma_10MHz_mu0.8_x0_v25 | 5 | none | pinned | 100 | 63 | 7 | 8.70 | 7.63 | 2.73 | 42.9% | 5.0 |
| A_plasma_10MHz_mu0.8_x0_v25 | 5 | none | joint | 100 | 63 | 7 | 7.70 | 7.13 | 2.73 | 28.6% | 5.0 |
| A_plasma_10MHz_mu0.8_x0_v25 | 5 | none | joint_fading | 100 | 63 | 7 | 5.19 | 1.58 | 2.73 | 14.3% | 5.0 |
| A_plasma_10MHz_mu0.8_x0_v25 | 10 | none | pinned | 100 | 100 | 27 | 4.41 | 4.53 | 1.54 | 22.2% | 10.0 |
| A_plasma_10MHz_mu0.8_x0_v25 | 10 | none | joint | 100 | 100 | 27 | 1.14 | 1.45 | 1.54 | 0.0% | 10.0 |
| A_plasma_10MHz_mu0.8_x0_v25 | 10 | none | joint_fading | 100 | 100 | 27 | 1.56 | 1.35 | 1.54 | 0.0% | 10.0 |
| A_plasma_10MHz_mu0.8_x0_v25 | 15 | none | pinned | 100 | 100 | 93 | 1.73 | 1.72 | 0.86 | 11.8% | 15.0 |
| A_plasma_10MHz_mu0.8_x0_v25 | 15 | none | joint | 100 | 100 | 93 | 0.75 | 0.78 | 0.86 | 0.0% | 15.0 |
| A_plasma_10MHz_mu0.8_x0_v25 | 15 | none | joint_fading | 100 | 100 | 93 | 0.80 | 0.83 | 0.86 | 0.0% | 15.0 |
| A_plasma_10MHz_mu0.8_x0_v25 | 20 | none | pinned | 100 | 100 | 100 | 0.69 | 0.66 | 0.49 | 3.0% | 20.0 |
| A_plasma_10MHz_mu0.8_x0_v25 | 20 | none | joint | 100 | 100 | 100 | 0.45 | 0.41 | 0.49 | 1.0% | 20.0 |
| A_plasma_10MHz_mu0.8_x0_v25 | 20 | none | joint_fading | 100 | 100 | 100 | 0.61 | 0.49 | 0.49 | 3.0% | 20.0 |
| A_plasma_10MHz_mu0.8_x0_v25 | link | none | pinned | 100 | 100 | 100 | 0.19 | 0.15 | 0.09 | 16.0% | 34.2 |
| A_plasma_10MHz_mu0.8_x0_v25 | link | none | joint | 100 | 100 | 100 | 0.12 | 0.11 | 0.09 | 2.0% | 34.2 |
| A_plasma_10MHz_mu0.8_x0_v25 | link | none | joint_fading | 100 | 100 | 100 | 0.14 | 0.12 | 0.09 | 5.0% | 34.2 |
| E_plasma_5MHz_P500km_v25 | 0 | none | pinned | 100 | 1 | 0 | - | - | 7.74 | - | 0.0 |
| E_plasma_5MHz_P500km_v25 | 0 | none | joint | 100 | 1 | 0 | - | - | 7.74 | - | 0.0 |
| E_plasma_5MHz_P500km_v25 | 0 | none | joint_fading | 100 | 1 | 0 | - | - | 7.74 | - | 0.0 |
| E_plasma_5MHz_P500km_v25 | 5 | none | pinned | 100 | 60 | 6 | 18.88 | 11.41 | 4.35 | 66.7% | 5.0 |
| E_plasma_5MHz_P500km_v25 | 5 | none | joint | 100 | 60 | 6 | 7.78 | 7.93 | 4.35 | 16.7% | 5.0 |
| E_plasma_5MHz_P500km_v25 | 5 | none | joint_fading | 100 | 60 | 6 | 3.36 | 3.37 | 4.35 | 0.0% | 5.0 |
| E_plasma_5MHz_P500km_v25 | 10 | none | pinned | 100 | 100 | 36 | 6.32 | 6.23 | 2.45 | 30.6% | 10.0 |
| E_plasma_5MHz_P500km_v25 | 10 | none | joint | 100 | 100 | 36 | 3.00 | 1.99 | 2.45 | 2.8% | 10.0 |
| E_plasma_5MHz_P500km_v25 | 10 | none | joint_fading | 100 | 100 | 36 | 3.36 | 3.12 | 2.45 | 2.8% | 10.0 |
| E_plasma_5MHz_P500km_v25 | 15 | none | pinned | 100 | 100 | 97 | 2.64 | 2.55 | 1.38 | 10.3% | 15.0 |
| E_plasma_5MHz_P500km_v25 | 15 | none | joint | 100 | 100 | 97 | 1.35 | 1.29 | 1.38 | 0.0% | 15.0 |
| E_plasma_5MHz_P500km_v25 | 15 | none | joint_fading | 100 | 100 | 97 | 1.58 | 1.35 | 1.38 | 2.1% | 15.0 |
| E_plasma_5MHz_P500km_v25 | 20 | none | pinned | 100 | 100 | 100 | 1.16 | 1.06 | 0.77 | 3.0% | 20.0 |
| E_plasma_5MHz_P500km_v25 | 20 | none | joint | 100 | 100 | 100 | 0.79 | 0.78 | 0.77 | 0.0% | 20.0 |
| E_plasma_5MHz_P500km_v25 | 20 | none | joint_fading | 100 | 100 | 100 | 0.95 | 0.81 | 0.77 | 2.0% | 20.0 |
| E_plasma_5MHz_P500km_v25 | link | none | pinned | 100 | 100 | 100 | 0.33 | 0.35 | 0.23 | 7.0% | 30.6 |
| E_plasma_5MHz_P500km_v25 | link | none | joint | 100 | 100 | 100 | 0.21 | 0.21 | 0.23 | 0.0% | 30.6 |
| E_plasma_5MHz_P500km_v25 | link | none | joint_fading | 100 | 100 | 100 | 0.27 | 0.24 | 0.23 | 1.0% | 30.6 |
| E_plasma_10MHz_P500km_v25 | 0 | none | pinned | 100 | 0 | 0 | - | - | 5.37 | - | 0.0 |
| E_plasma_10MHz_P500km_v25 | 0 | none | joint | 100 | 0 | 0 | - | - | 5.37 | - | 0.0 |
| E_plasma_10MHz_P500km_v25 | 0 | none | joint_fading | 100 | 0 | 0 | - | - | 5.37 | - | 0.0 |
| E_plasma_10MHz_P500km_v25 | 5 | none | pinned | 100 | 24 | 3 | 14.95 | 15.48 | 3.02 | 66.7% | 5.0 |
| E_plasma_10MHz_P500km_v25 | 5 | none | joint | 100 | 24 | 3 | 1.26 | 1.74 | 3.02 | 0.0% | 5.0 |
| E_plasma_10MHz_P500km_v25 | 5 | none | joint_fading | 100 | 24 | 3 | 1.36 | 0.76 | 3.02 | 0.0% | 5.0 |
| E_plasma_10MHz_P500km_v25 | 10 | none | pinned | 100 | 100 | 33 | 4.13 | 3.25 | 1.70 | 30.3% | 10.0 |
| E_plasma_10MHz_P500km_v25 | 10 | none | joint | 100 | 100 | 33 | 1.64 | 1.60 | 1.70 | 0.0% | 10.0 |
| E_plasma_10MHz_P500km_v25 | 10 | none | joint_fading | 100 | 100 | 33 | 1.66 | 1.70 | 1.70 | 0.0% | 10.0 |
| E_plasma_10MHz_P500km_v25 | 15 | none | pinned | 100 | 100 | 90 | 1.63 | 1.28 | 0.95 | 8.9% | 15.0 |
| E_plasma_10MHz_P500km_v25 | 15 | none | joint | 100 | 100 | 90 | 0.85 | 0.90 | 0.95 | 0.0% | 15.0 |
| E_plasma_10MHz_P500km_v25 | 15 | none | joint_fading | 100 | 100 | 90 | 0.93 | 1.01 | 0.95 | 0.0% | 15.0 |
| E_plasma_10MHz_P500km_v25 | 20 | none | pinned | 100 | 100 | 100 | 0.94 | 0.98 | 0.54 | 10.0% | 20.0 |
| E_plasma_10MHz_P500km_v25 | 20 | none | joint | 100 | 100 | 100 | 0.49 | 0.50 | 0.54 | 0.0% | 20.0 |
| E_plasma_10MHz_P500km_v25 | 20 | none | joint_fading | 100 | 100 | 100 | 2.56 | 0.46 | 0.54 | 3.0% | 20.0 |
| E_plasma_10MHz_P500km_v25 | link | none | pinned | 100 | 100 | 100 | 0.16 | 0.14 | 0.09 | 9.0% | 35.8 |
| E_plasma_10MHz_P500km_v25 | link | none | joint | 100 | 100 | 100 | 0.09 | 0.09 | 0.09 | 1.0% | 35.8 |
| E_plasma_10MHz_P500km_v25 | link | none | joint_fading | 100 | 100 | 100 | 0.13 | 0.13 | 0.09 | 2.0% | 35.8 |

---

Run 2026-11-28T19:43:53+00:00.  Provenance is in `manifest.json` next to this file.  Rerunning `tss study wp5_route_one` from the same commit and the same configuration reproduces it.
