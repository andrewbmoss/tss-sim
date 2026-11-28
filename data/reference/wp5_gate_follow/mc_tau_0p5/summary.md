# wp5_route_one

Route one at signal level: C3 scenes with noise, fading, oscillator, leakage and halo

Status: **implemented**.  Work packages: WP5.  Claims: C3.  Requirements: SCI-15, INS-15, INS-26.

# wp5_route_one: route one at signal level

16293 rows; seeds per case 100.  Definitions in the module `tss.studies.wp5_route_one`; every row in `wp5_route_one_echoes.csv.gz`.

## The budget points at 10 dB beside TV Table c3r1budget

The budget total includes the ephemeris and range-scale terms, which are not simulated.

| scene | tau_c s | estimator | formed | n | RMS m/s | TV budget total m/s |
|---|---|---|---|---|---|---|
| E_plasma_5MHz_P500km_v25 | 0.5 | pinned | 31 | 100 | 20.71 | 23.1 |
| E_plasma_5MHz_P500km_v25 | 0.5 | joint | 31 | 100 | 23.45 | 23.1 |
| E_plasma_5MHz_P500km_v25 | 0.5 | joint_fading | 31 | 100 | 16.94 | 23.1 |
| E_plasma_10MHz_P500km_v25 | 0.5 | pinned | 26 | 100 | 10.74 | 14.8 |
| E_plasma_10MHz_P500km_v25 | 0.5 | joint | 26 | 100 | 10.41 | 14.8 |
| E_plasma_10MHz_P500km_v25 | 0.5 | joint_fading | 26 | 100 | 8.69 | 14.8 |

## Drift-mode SNR per sweep at the link budget (TV assumption 1)

| scene | SNR per sweep, dB (median) |
|---|---|

## Monte Carlo

| scene | level | tau_c s | estimator | n | detected | formed | RMS m/s | robust | bound | outliers | SNR dB |
|---|---|---|---|---|---|---|---|---|---|---|---|
| A_free_3MHz_500km_x0_v25 | 0 | 0.5 | pinned | 100 | 8 | 1 | 65.85 | 0.00 | 20.00 | 100.0% | 0.0 |
| A_free_3MHz_500km_x0_v25 | 0 | 0.5 | joint | 100 | 8 | 1 | 34.30 | 0.00 | 20.00 | 0.0% | 0.0 |
| A_free_3MHz_500km_x0_v25 | 0 | 0.5 | joint_fading | 100 | 8 | 1 | 24.44 | 0.00 | 20.00 | 0.0% | 0.0 |
| A_free_3MHz_500km_x0_v25 | 5 | 0.5 | pinned | 100 | 66 | 7 | 32.51 | 16.62 | 12.78 | 28.6% | 5.0 |
| A_free_3MHz_500km_x0_v25 | 5 | 0.5 | joint | 100 | 66 | 7 | 38.23 | 40.29 | 12.78 | 42.9% | 5.0 |
| A_free_3MHz_500km_x0_v25 | 5 | 0.5 | joint_fading | 100 | 66 | 7 | 15.50 | 12.51 | 12.78 | 0.0% | 5.0 |
| A_free_3MHz_500km_x0_v25 | 10 | 0.5 | pinned | 100 | 100 | 45 | 38.55 | 33.86 | 8.82 | 46.7% | 10.0 |
| A_free_3MHz_500km_x0_v25 | 10 | 0.5 | joint | 100 | 100 | 45 | 47.80 | 39.93 | 8.82 | 51.1% | 10.0 |
| A_free_3MHz_500km_x0_v25 | 10 | 0.5 | joint_fading | 100 | 100 | 45 | 12.50 | 10.69 | 8.82 | 4.4% | 10.0 |
| A_free_3MHz_500km_x0_v25 | 15 | 0.5 | pinned | 100 | 100 | 74 | 31.34 | 27.85 | 6.67 | 48.6% | 15.0 |
| A_free_3MHz_500km_x0_v25 | 15 | 0.5 | joint | 100 | 100 | 74 | 41.46 | 33.61 | 6.67 | 56.8% | 15.0 |
| A_free_3MHz_500km_x0_v25 | 15 | 0.5 | joint_fading | 100 | 100 | 74 | 8.26 | 7.63 | 6.67 | 0.0% | 15.0 |
| A_free_3MHz_500km_x0_v25 | 20 | 0.5 | pinned | 100 | 100 | 85 | 29.94 | 31.82 | 5.53 | 61.2% | 20.0 |
| A_free_3MHz_500km_x0_v25 | 20 | 0.5 | joint | 100 | 100 | 85 | 40.91 | 35.55 | 5.53 | 58.8% | 20.0 |
| A_free_3MHz_500km_x0_v25 | 20 | 0.5 | joint_fading | 100 | 100 | 85 | 7.64 | 6.32 | 5.53 | 4.7% | 20.0 |
| A_free_3MHz_500km_x0_v25 | link | 0.5 | pinned | 100 | 100 | 81 | 30.15 | 30.15 | 4.86 | 66.7% | 25.8 |
| A_free_3MHz_500km_x0_v25 | link | 0.5 | joint | 100 | 100 | 81 | 37.52 | 35.20 | 4.86 | 67.9% | 25.8 |
| A_free_3MHz_500km_x0_v25 | link | 0.5 | joint_fading | 100 | 100 | 81 | 6.37 | 6.51 | 4.86 | 2.5% | 25.8 |
| A_free_5MHz_500km_x0_v25 | 0 | 0.5 | pinned | 100 | 1 | 0 | - | - | 14.89 | - | 0.0 |
| A_free_5MHz_500km_x0_v25 | 0 | 0.5 | joint | 100 | 1 | 0 | - | - | 14.89 | - | 0.0 |
| A_free_5MHz_500km_x0_v25 | 0 | 0.5 | joint_fading | 100 | 1 | 0 | - | - | 14.89 | - | 0.0 |
| A_free_5MHz_500km_x0_v25 | 5 | 0.5 | pinned | 100 | 55 | 8 | 18.94 | 19.20 | 9.50 | 25.0% | 5.0 |
| A_free_5MHz_500km_x0_v25 | 5 | 0.5 | joint | 100 | 55 | 8 | 18.05 | 19.26 | 9.50 | 12.5% | 5.0 |
| A_free_5MHz_500km_x0_v25 | 5 | 0.5 | joint_fading | 100 | 55 | 8 | 8.41 | 12.79 | 9.50 | 0.0% | 5.0 |
| A_free_5MHz_500km_x0_v25 | 10 | 0.5 | pinned | 100 | 97 | 38 | 22.07 | 22.51 | 6.58 | 28.9% | 10.0 |
| A_free_5MHz_500km_x0_v25 | 10 | 0.5 | joint | 100 | 97 | 38 | 22.18 | 23.86 | 6.58 | 36.8% | 10.0 |
| A_free_5MHz_500km_x0_v25 | 10 | 0.5 | joint_fading | 100 | 97 | 38 | 11.33 | 6.43 | 6.58 | 5.3% | 10.0 |
| A_free_5MHz_500km_x0_v25 | 15 | 0.5 | pinned | 100 | 100 | 59 | 21.96 | 22.85 | 5.01 | 50.8% | 15.0 |
| A_free_5MHz_500km_x0_v25 | 15 | 0.5 | joint | 100 | 100 | 59 | 25.29 | 26.12 | 5.01 | 54.2% | 15.0 |
| A_free_5MHz_500km_x0_v25 | 15 | 0.5 | joint_fading | 100 | 100 | 59 | 7.40 | 6.18 | 5.01 | 3.4% | 15.0 |
| A_free_5MHz_500km_x0_v25 | 20 | 0.5 | pinned | 100 | 100 | 69 | 20.49 | 21.11 | 4.19 | 52.2% | 20.0 |
| A_free_5MHz_500km_x0_v25 | 20 | 0.5 | joint | 100 | 100 | 69 | 24.45 | 24.23 | 4.19 | 55.1% | 20.0 |
| A_free_5MHz_500km_x0_v25 | 20 | 0.5 | joint_fading | 100 | 100 | 69 | 5.13 | 4.56 | 4.19 | 1.4% | 20.0 |
| A_free_5MHz_500km_x0_v25 | link | 0.5 | pinned | 100 | 100 | 70 | 22.25 | 21.30 | 3.51 | 62.9% | 30.6 |
| A_free_5MHz_500km_x0_v25 | link | 0.5 | joint | 100 | 100 | 70 | 25.05 | 25.06 | 3.51 | 67.1% | 30.6 |
| A_free_5MHz_500km_x0_v25 | link | 0.5 | joint_fading | 100 | 100 | 70 | 3.96 | 4.23 | 3.51 | 0.0% | 30.6 |
| A_free_10MHz_500km_x0_v25 | 0 | 0.5 | pinned | 100 | 2 | 0 | - | - | 9.88 | - | -0.0 |
| A_free_10MHz_500km_x0_v25 | 0 | 0.5 | joint | 100 | 2 | 0 | - | - | 9.88 | - | -0.0 |
| A_free_10MHz_500km_x0_v25 | 0 | 0.5 | joint_fading | 100 | 2 | 0 | - | - | 9.88 | - | -0.0 |
| A_free_10MHz_500km_x0_v25 | 5 | 0.5 | pinned | 100 | 36 | 7 | 20.02 | 13.75 | 6.35 | 14.3% | 5.0 |
| A_free_10MHz_500km_x0_v25 | 5 | 0.5 | joint | 100 | 36 | 7 | 8.90 | 4.97 | 6.35 | 0.0% | 5.0 |
| A_free_10MHz_500km_x0_v25 | 5 | 0.5 | joint_fading | 100 | 36 | 7 | 8.68 | 10.07 | 6.35 | 0.0% | 5.0 |
| A_free_10MHz_500km_x0_v25 | 10 | 0.5 | pinned | 100 | 90 | 26 | 9.62 | 8.18 | 4.44 | 19.2% | 10.0 |
| A_free_10MHz_500km_x0_v25 | 10 | 0.5 | joint | 100 | 90 | 26 | 12.04 | 4.90 | 4.44 | 23.1% | 10.0 |
| A_free_10MHz_500km_x0_v25 | 10 | 0.5 | joint_fading | 100 | 90 | 26 | 7.72 | 4.41 | 4.44 | 11.5% | 10.0 |
| A_free_10MHz_500km_x0_v25 | 15 | 0.5 | pinned | 100 | 100 | 57 | 11.34 | 8.64 | 3.43 | 29.8% | 15.0 |
| A_free_10MHz_500km_x0_v25 | 15 | 0.5 | joint | 100 | 100 | 57 | 12.63 | 8.59 | 3.43 | 26.3% | 15.0 |
| A_free_10MHz_500km_x0_v25 | 15 | 0.5 | joint_fading | 100 | 100 | 57 | 7.85 | 3.33 | 3.43 | 8.8% | 15.0 |
| A_free_10MHz_500km_x0_v25 | 20 | 0.5 | pinned | 100 | 100 | 62 | 13.00 | 8.37 | 2.89 | 43.5% | 20.0 |
| A_free_10MHz_500km_x0_v25 | 20 | 0.5 | joint | 100 | 100 | 62 | 15.40 | 6.93 | 2.89 | 35.5% | 20.0 |
| A_free_10MHz_500km_x0_v25 | 20 | 0.5 | joint_fading | 100 | 100 | 62 | 5.62 | 3.54 | 2.89 | 6.5% | 20.0 |
| A_free_10MHz_500km_x0_v25 | link | 0.5 | pinned | 100 | 100 | 60 | 10.65 | 8.04 | 2.38 | 43.3% | 35.8 |
| A_free_10MHz_500km_x0_v25 | link | 0.5 | joint | 100 | 100 | 60 | 12.38 | 7.38 | 2.38 | 36.7% | 35.8 |
| A_free_10MHz_500km_x0_v25 | link | 0.5 | joint_fading | 100 | 100 | 60 | 3.57 | 3.23 | 2.38 | 3.3% | 35.8 |
| A_free_5MHz_1000km_x0_v25 | 0 | 0.5 | pinned | 100 | 15 | 2 | 53.90 | 57.04 | 11.07 | 50.0% | -0.0 |
| A_free_5MHz_1000km_x0_v25 | 0 | 0.5 | joint | 100 | 15 | 2 | 42.31 | 38.61 | 11.07 | 50.0% | -0.0 |
| A_free_5MHz_1000km_x0_v25 | 0 | 0.5 | joint_fading | 100 | 15 | 2 | 22.16 | 20.49 | 11.07 | 0.0% | -0.0 |
| A_free_5MHz_1000km_x0_v25 | 5 | 0.5 | pinned | 100 | 88 | 6 | 15.26 | 3.61 | 7.08 | 16.7% | 5.0 |
| A_free_5MHz_1000km_x0_v25 | 5 | 0.5 | joint | 100 | 88 | 6 | 20.54 | 17.75 | 7.08 | 33.3% | 5.0 |
| A_free_5MHz_1000km_x0_v25 | 5 | 0.5 | joint_fading | 100 | 88 | 6 | 21.58 | 10.06 | 7.08 | 16.7% | 5.0 |
| A_free_5MHz_1000km_x0_v25 | 10 | 0.5 | pinned | 100 | 100 | 54 | 17.83 | 12.21 | 4.89 | 38.9% | 10.0 |
| A_free_5MHz_1000km_x0_v25 | 10 | 0.5 | joint | 100 | 100 | 54 | 23.58 | 22.89 | 4.89 | 53.7% | 10.0 |
| A_free_5MHz_1000km_x0_v25 | 10 | 0.5 | joint_fading | 100 | 100 | 54 | 5.72 | 5.38 | 4.89 | 0.0% | 10.0 |
| A_free_5MHz_1000km_x0_v25 | 15 | 0.5 | pinned | 100 | 100 | 76 | 16.71 | 15.71 | 3.69 | 51.3% | 15.0 |
| A_free_5MHz_1000km_x0_v25 | 15 | 0.5 | joint | 100 | 100 | 76 | 22.81 | 22.52 | 3.69 | 63.2% | 15.0 |
| A_free_5MHz_1000km_x0_v25 | 15 | 0.5 | joint_fading | 100 | 100 | 76 | 3.85 | 4.51 | 3.69 | 0.0% | 15.0 |
| A_free_5MHz_1000km_x0_v25 | 20 | 0.5 | pinned | 100 | 100 | 79 | 15.98 | 13.66 | 3.05 | 51.9% | 20.0 |
| A_free_5MHz_1000km_x0_v25 | 20 | 0.5 | joint | 100 | 100 | 79 | 26.26 | 23.17 | 3.05 | 64.6% | 20.0 |
| A_free_5MHz_1000km_x0_v25 | 20 | 0.5 | joint_fading | 100 | 100 | 79 | 3.66 | 4.17 | 3.05 | 1.3% | 20.0 |
| A_free_5MHz_1000km_x0_v25 | link | 0.5 | pinned | 100 | 100 | 79 | 14.81 | 13.20 | 2.77 | 54.4% | 23.8 |
| A_free_5MHz_1000km_x0_v25 | link | 0.5 | joint | 100 | 100 | 79 | 24.18 | 22.50 | 2.77 | 65.8% | 23.8 |
| A_free_5MHz_1000km_x0_v25 | link | 0.5 | joint_fading | 100 | 100 | 79 | 3.01 | 3.16 | 2.77 | 1.3% | 23.8 |
| A_plasma_3MHz_mu0.5_x0_v25 | 0 | 0.5 | pinned | 100 | 4 | 0 | - | - | 29.97 | - | 0.0 |
| A_plasma_3MHz_mu0.5_x0_v25 | 0 | 0.5 | joint | 100 | 4 | 0 | - | - | 29.97 | - | 0.0 |
| A_plasma_3MHz_mu0.5_x0_v25 | 0 | 0.5 | joint_fading | 100 | 4 | 0 | - | - | 29.97 | - | 0.0 |
| A_plasma_3MHz_mu0.5_x0_v25 | 5 | 0.5 | pinned | 100 | 49 | 5 | 59.96 | 33.58 | 18.80 | 20.0% | 5.0 |
| A_plasma_3MHz_mu0.5_x0_v25 | 5 | 0.5 | joint | 100 | 49 | 5 | 40.15 | 44.56 | 18.80 | 20.0% | 5.0 |
| A_plasma_3MHz_mu0.5_x0_v25 | 5 | 0.5 | joint_fading | 100 | 49 | 5 | 27.46 | 21.37 | 18.80 | 0.0% | 5.0 |
| A_plasma_3MHz_mu0.5_x0_v25 | 10 | 0.5 | pinned | 100 | 97 | 28 | 54.95 | 54.71 | 12.71 | 50.0% | 10.0 |
| A_plasma_3MHz_mu0.5_x0_v25 | 10 | 0.5 | joint | 100 | 97 | 28 | 57.95 | 41.14 | 12.71 | 50.0% | 10.0 |
| A_plasma_3MHz_mu0.5_x0_v25 | 10 | 0.5 | joint_fading | 100 | 97 | 28 | 18.11 | 13.32 | 12.71 | 10.7% | 10.0 |
| A_plasma_3MHz_mu0.5_x0_v25 | 15 | 0.5 | pinned | 100 | 100 | 55 | 40.52 | 42.18 | 9.42 | 50.9% | 15.0 |
| A_plasma_3MHz_mu0.5_x0_v25 | 15 | 0.5 | joint | 100 | 100 | 55 | 49.46 | 41.67 | 9.42 | 49.1% | 15.0 |
| A_plasma_3MHz_mu0.5_x0_v25 | 15 | 0.5 | joint_fading | 100 | 100 | 55 | 10.01 | 7.92 | 9.42 | 0.0% | 15.0 |
| A_plasma_3MHz_mu0.5_x0_v25 | 20 | 0.5 | pinned | 100 | 100 | 67 | 40.09 | 46.16 | 7.68 | 61.2% | 20.0 |
| A_plasma_3MHz_mu0.5_x0_v25 | 20 | 0.5 | joint | 100 | 100 | 67 | 51.44 | 55.61 | 7.68 | 62.7% | 20.0 |
| A_plasma_3MHz_mu0.5_x0_v25 | 20 | 0.5 | joint_fading | 100 | 100 | 67 | 8.98 | 8.02 | 7.68 | 4.5% | 20.0 |
| A_plasma_3MHz_mu0.5_x0_v25 | link | 0.5 | pinned | 100 | 100 | 74 | 40.66 | 46.00 | 6.30 | 66.2% | 30.3 |
| A_plasma_3MHz_mu0.5_x0_v25 | link | 0.5 | joint | 100 | 100 | 74 | 54.55 | 60.29 | 6.30 | 75.7% | 30.3 |
| A_plasma_3MHz_mu0.5_x0_v25 | link | 0.5 | joint_fading | 100 | 100 | 74 | 6.65 | 6.88 | 6.30 | 0.0% | 30.3 |
| A_plasma_5MHz_mu0.5_x0_v25 | 0 | 0.5 | pinned | 100 | 5 | 0 | - | - | 15.50 | - | 0.0 |
| A_plasma_5MHz_mu0.5_x0_v25 | 0 | 0.5 | joint | 100 | 5 | 0 | - | - | 15.50 | - | 0.0 |
| A_plasma_5MHz_mu0.5_x0_v25 | 0 | 0.5 | joint_fading | 100 | 5 | 0 | - | - | 15.50 | - | 0.0 |
| A_plasma_5MHz_mu0.5_x0_v25 | 5 | 0.5 | pinned | 100 | 56 | 6 | 28.08 | 41.57 | 9.83 | 50.0% | 5.0 |
| A_plasma_5MHz_mu0.5_x0_v25 | 5 | 0.5 | joint | 100 | 56 | 6 | 35.82 | 46.79 | 9.83 | 50.0% | 5.0 |
| A_plasma_5MHz_mu0.5_x0_v25 | 5 | 0.5 | joint_fading | 100 | 56 | 6 | 16.03 | 10.80 | 9.83 | 16.7% | 5.0 |
| A_plasma_5MHz_mu0.5_x0_v25 | 10 | 0.5 | pinned | 100 | 97 | 38 | 21.94 | 23.06 | 6.75 | 39.5% | 10.0 |
| A_plasma_5MHz_mu0.5_x0_v25 | 10 | 0.5 | joint | 100 | 97 | 38 | 26.20 | 27.07 | 6.75 | 36.8% | 10.0 |
| A_plasma_5MHz_mu0.5_x0_v25 | 10 | 0.5 | joint_fading | 100 | 97 | 38 | 8.98 | 7.08 | 6.75 | 2.6% | 10.0 |
| A_plasma_5MHz_mu0.5_x0_v25 | 15 | 0.5 | pinned | 100 | 100 | 67 | 23.10 | 20.53 | 5.09 | 50.7% | 15.0 |
| A_plasma_5MHz_mu0.5_x0_v25 | 15 | 0.5 | joint | 100 | 100 | 67 | 29.74 | 29.01 | 5.09 | 55.2% | 15.0 |
| A_plasma_5MHz_mu0.5_x0_v25 | 15 | 0.5 | joint_fading | 100 | 100 | 67 | 6.57 | 6.32 | 5.09 | 1.5% | 15.0 |
| A_plasma_5MHz_mu0.5_x0_v25 | 20 | 0.5 | pinned | 100 | 100 | 69 | 22.94 | 24.07 | 4.22 | 59.4% | 20.0 |
| A_plasma_5MHz_mu0.5_x0_v25 | 20 | 0.5 | joint | 100 | 100 | 69 | 27.97 | 29.93 | 4.22 | 65.2% | 20.0 |
| A_plasma_5MHz_mu0.5_x0_v25 | 20 | 0.5 | joint_fading | 100 | 100 | 69 | 8.08 | 5.71 | 4.22 | 4.3% | 20.0 |
| A_plasma_5MHz_mu0.5_x0_v25 | link | 0.5 | pinned | 100 | 100 | 71 | 23.81 | 20.97 | 3.52 | 63.4% | 30.1 |
| A_plasma_5MHz_mu0.5_x0_v25 | link | 0.5 | joint | 100 | 100 | 71 | 29.09 | 24.21 | 3.52 | 64.8% | 30.1 |
| A_plasma_5MHz_mu0.5_x0_v25 | link | 0.5 | joint_fading | 100 | 100 | 71 | 5.11 | 3.99 | 3.52 | 1.4% | 30.1 |
| A_plasma_10MHz_mu0.8_x0_v25 | 0 | 0.5 | pinned | 100 | 2 | 0 | - | - | 9.34 | - | 0.0 |
| A_plasma_10MHz_mu0.8_x0_v25 | 0 | 0.5 | joint | 100 | 2 | 0 | - | - | 9.34 | - | 0.0 |
| A_plasma_10MHz_mu0.8_x0_v25 | 0 | 0.5 | joint_fading | 100 | 2 | 0 | - | - | 9.34 | - | 0.0 |
| A_plasma_10MHz_mu0.8_x0_v25 | 5 | 0.5 | pinned | 100 | 45 | 10 | 14.19 | 11.55 | 5.97 | 30.0% | 5.0 |
| A_plasma_10MHz_mu0.8_x0_v25 | 5 | 0.5 | joint | 100 | 45 | 10 | 14.35 | 10.02 | 5.97 | 10.0% | 5.0 |
| A_plasma_10MHz_mu0.8_x0_v25 | 5 | 0.5 | joint_fading | 100 | 45 | 10 | 10.82 | 4.17 | 5.97 | 10.0% | 5.0 |
| A_plasma_10MHz_mu0.8_x0_v25 | 10 | 0.5 | pinned | 100 | 93 | 31 | 13.94 | 10.28 | 4.16 | 22.6% | 10.0 |
| A_plasma_10MHz_mu0.8_x0_v25 | 10 | 0.5 | joint | 100 | 93 | 31 | 14.56 | 9.28 | 4.16 | 29.0% | 10.0 |
| A_plasma_10MHz_mu0.8_x0_v25 | 10 | 0.5 | joint_fading | 100 | 93 | 31 | 9.51 | 5.50 | 4.16 | 16.1% | 10.0 |
| A_plasma_10MHz_mu0.8_x0_v25 | 15 | 0.5 | pinned | 100 | 100 | 55 | 10.35 | 10.39 | 3.19 | 32.7% | 15.0 |
| A_plasma_10MHz_mu0.8_x0_v25 | 15 | 0.5 | joint | 100 | 100 | 55 | 12.30 | 11.43 | 3.19 | 40.0% | 15.0 |
| A_plasma_10MHz_mu0.8_x0_v25 | 15 | 0.5 | joint_fading | 100 | 100 | 55 | 5.92 | 3.37 | 3.19 | 3.6% | 15.0 |
| A_plasma_10MHz_mu0.8_x0_v25 | 20 | 0.5 | pinned | 100 | 100 | 68 | 11.57 | 10.99 | 2.68 | 45.6% | 20.0 |
| A_plasma_10MHz_mu0.8_x0_v25 | 20 | 0.5 | joint | 100 | 100 | 68 | 13.30 | 11.08 | 2.68 | 45.6% | 20.0 |
| A_plasma_10MHz_mu0.8_x0_v25 | 20 | 0.5 | joint_fading | 100 | 100 | 68 | 3.58 | 2.61 | 2.68 | 1.5% | 20.0 |
| A_plasma_10MHz_mu0.8_x0_v25 | link | 0.5 | pinned | 100 | 100 | 68 | 11.86 | 11.02 | 2.22 | 54.4% | 34.2 |
| A_plasma_10MHz_mu0.8_x0_v25 | link | 0.5 | joint | 100 | 100 | 68 | 13.16 | 11.73 | 2.22 | 54.4% | 34.2 |
| A_plasma_10MHz_mu0.8_x0_v25 | link | 0.5 | joint_fading | 100 | 100 | 68 | 2.52 | 1.81 | 2.22 | 2.9% | 34.2 |
| E_plasma_5MHz_P500km_v25 | 0 | 0.5 | pinned | 100 | 4 | 0 | - | - | 15.88 | - | -0.0 |
| E_plasma_5MHz_P500km_v25 | 0 | 0.5 | joint | 100 | 4 | 0 | - | - | 15.88 | - | -0.0 |
| E_plasma_5MHz_P500km_v25 | 0 | 0.5 | joint_fading | 100 | 4 | 0 | - | - | 15.88 | - | -0.0 |
| E_plasma_5MHz_P500km_v25 | 5 | 0.5 | pinned | 100 | 58 | 8 | 24.30 | 7.63 | 10.07 | 25.0% | 5.0 |
| E_plasma_5MHz_P500km_v25 | 5 | 0.5 | joint | 100 | 58 | 8 | 22.91 | 21.09 | 10.07 | 12.5% | 5.0 |
| E_plasma_5MHz_P500km_v25 | 5 | 0.5 | joint_fading | 100 | 58 | 8 | 15.14 | 15.73 | 10.07 | 0.0% | 5.0 |
| E_plasma_5MHz_P500km_v25 | 10 | 0.5 | pinned | 100 | 96 | 31 | 20.71 | 20.91 | 6.91 | 29.0% | 10.0 |
| E_plasma_5MHz_P500km_v25 | 10 | 0.5 | joint | 100 | 96 | 31 | 23.45 | 23.59 | 6.91 | 38.7% | 10.0 |
| E_plasma_5MHz_P500km_v25 | 10 | 0.5 | joint_fading | 100 | 96 | 31 | 16.94 | 8.54 | 6.91 | 9.7% | 10.0 |
| E_plasma_5MHz_P500km_v25 | 15 | 0.5 | pinned | 100 | 100 | 59 | 22.34 | 22.67 | 5.22 | 50.8% | 15.0 |
| E_plasma_5MHz_P500km_v25 | 15 | 0.5 | joint | 100 | 100 | 59 | 23.49 | 26.48 | 5.22 | 55.9% | 15.0 |
| E_plasma_5MHz_P500km_v25 | 15 | 0.5 | joint_fading | 100 | 100 | 59 | 5.94 | 5.90 | 5.22 | 1.7% | 15.0 |
| E_plasma_5MHz_P500km_v25 | 20 | 0.5 | pinned | 100 | 100 | 66 | 22.85 | 27.68 | 4.33 | 63.6% | 20.0 |
| E_plasma_5MHz_P500km_v25 | 20 | 0.5 | joint | 100 | 100 | 66 | 25.68 | 26.67 | 4.33 | 71.2% | 20.0 |
| E_plasma_5MHz_P500km_v25 | 20 | 0.5 | joint_fading | 100 | 100 | 66 | 7.20 | 4.40 | 4.33 | 4.5% | 20.0 |
| E_plasma_5MHz_P500km_v25 | link | 0.5 | pinned | 100 | 100 | 66 | 22.83 | 26.08 | 3.60 | 65.2% | 30.6 |
| E_plasma_5MHz_P500km_v25 | link | 0.5 | joint | 100 | 100 | 66 | 25.04 | 27.08 | 3.60 | 77.3% | 30.6 |
| E_plasma_5MHz_P500km_v25 | link | 0.5 | joint_fading | 100 | 100 | 66 | 6.05 | 3.86 | 3.60 | 6.1% | 30.6 |
| E_plasma_10MHz_P500km_v25 | 0 | 0.5 | pinned | 100 | 0 | 0 | - | - | 10.03 | - | 0.0 |
| E_plasma_10MHz_P500km_v25 | 0 | 0.5 | joint | 100 | 0 | 0 | - | - | 10.03 | - | 0.0 |
| E_plasma_10MHz_P500km_v25 | 0 | 0.5 | joint_fading | 100 | 0 | 0 | - | - | 10.03 | - | 0.0 |
| E_plasma_10MHz_P500km_v25 | 5 | 0.5 | pinned | 100 | 37 | 6 | 9.76 | 7.86 | 6.44 | 16.7% | 5.0 |
| E_plasma_10MHz_P500km_v25 | 5 | 0.5 | joint | 100 | 37 | 6 | 10.44 | 4.45 | 6.44 | 16.7% | 5.0 |
| E_plasma_10MHz_P500km_v25 | 5 | 0.5 | joint_fading | 100 | 37 | 6 | 7.79 | 5.98 | 6.44 | 0.0% | 5.0 |
| E_plasma_10MHz_P500km_v25 | 10 | 0.5 | pinned | 100 | 78 | 26 | 10.74 | 9.59 | 4.51 | 15.4% | 10.0 |
| E_plasma_10MHz_P500km_v25 | 10 | 0.5 | joint | 100 | 78 | 26 | 10.41 | 10.51 | 4.51 | 23.1% | 10.0 |
| E_plasma_10MHz_P500km_v25 | 10 | 0.5 | joint_fading | 100 | 78 | 26 | 8.69 | 5.43 | 4.51 | 11.5% | 10.0 |
| E_plasma_10MHz_P500km_v25 | 15 | 0.5 | pinned | 100 | 100 | 45 | 11.18 | 13.64 | 3.48 | 33.3% | 15.0 |
| E_plasma_10MHz_P500km_v25 | 15 | 0.5 | joint | 100 | 100 | 45 | 12.01 | 12.39 | 3.48 | 33.3% | 15.0 |
| E_plasma_10MHz_P500km_v25 | 15 | 0.5 | joint_fading | 100 | 100 | 45 | 4.93 | 4.60 | 3.48 | 4.4% | 15.0 |
| E_plasma_10MHz_P500km_v25 | 20 | 0.5 | pinned | 100 | 100 | 61 | 12.24 | 15.81 | 2.93 | 52.5% | 20.0 |
| E_plasma_10MHz_P500km_v25 | 20 | 0.5 | joint | 100 | 100 | 61 | 13.28 | 12.15 | 2.93 | 47.5% | 20.0 |
| E_plasma_10MHz_P500km_v25 | 20 | 0.5 | joint_fading | 100 | 100 | 61 | 5.09 | 3.96 | 2.93 | 3.3% | 20.0 |
| E_plasma_10MHz_P500km_v25 | link | 0.5 | pinned | 100 | 100 | 57 | 10.80 | 13.15 | 2.41 | 54.4% | 35.8 |
| E_plasma_10MHz_P500km_v25 | link | 0.5 | joint | 100 | 100 | 57 | 11.28 | 10.31 | 2.41 | 45.6% | 35.8 |
| E_plasma_10MHz_P500km_v25 | link | 0.5 | joint_fading | 100 | 100 | 57 | 4.03 | 3.82 | 2.41 | 7.0% | 35.8 |

---

Run 2026-11-28T21:35:10+00:00.  Provenance is in `manifest.json` next to this file.  Rerunning `tss study wp5_route_one` from the same commit and the same configuration reproduces it.
