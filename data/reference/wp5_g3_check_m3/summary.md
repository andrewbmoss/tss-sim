# wp5_route_one

Route one at signal level: C3 scenes with noise, fading, oscillator, leakage and halo

Status: **implemented**.  Work packages: WP5.  Claims: C3.  Requirements: SCI-15, INS-15, INS-26.

# wp5_route_one: route one at signal level

1209 rows; seeds per case 100.  Definitions in the module `tss.studies.wp5_route_one`; every row in `wp5_route_one_echoes.csv.gz`.

## Drift-mode SNR per sweep at the link budget (TV assumption 1)

| scene | SNR per sweep, dB (median) |
|---|---|
| A_plasma_5MHz_mu0.5_x0_v25 | 30.1 |

## Monte Carlo

| scene | level | tau_c s | estimator | n | detected | formed | RMS m/s | robust | bound | outliers | SNR dB |
|---|---|---|---|---|---|---|---|---|---|---|---|
| A_plasma_5MHz_mu0.5_x0_v25 | 10 | none | pinned | 100 | 100 | 29 | 6.67 | 7.24 | 2.37 | 24.1% | 10.0 |
| A_plasma_5MHz_mu0.5_x0_v25 | 10 | none | joint | 100 | 100 | 29 | 2.77 | 2.70 | 2.37 | 0.0% | 10.0 |
| A_plasma_5MHz_mu0.5_x0_v25 | 10 | none | joint_fading | 100 | 100 | 29 | 2.93 | 2.80 | 2.37 | 0.0% | 10.0 |
| A_plasma_5MHz_mu0.5_x0_v25 | link | none | pinned | 100 | 100 | 100 | 0.36 | 0.35 | 0.23 | 3.0% | 30.1 |
| A_plasma_5MHz_mu0.5_x0_v25 | link | none | joint | 100 | 100 | 100 | 0.23 | 0.20 | 0.23 | 0.0% | 30.1 |
| A_plasma_5MHz_mu0.5_x0_v25 | link | none | joint_fading | 100 | 100 | 100 | 0.31 | 0.29 | 0.23 | 3.0% | 30.1 |
| A_plasma_5MHz_mu0.5_x0_v25 | 10 | 0.5 | pinned | 100 | 97 | 38 | 21.94 | 23.06 | 6.75 | 39.5% | 10.0 |
| A_plasma_5MHz_mu0.5_x0_v25 | 10 | 0.5 | joint | 100 | 97 | 38 | 26.20 | 27.07 | 6.75 | 36.8% | 10.0 |
| A_plasma_5MHz_mu0.5_x0_v25 | 10 | 0.5 | joint_fading | 100 | 97 | 38 | 8.98 | 7.08 | 6.75 | 2.6% | 10.0 |
| A_plasma_5MHz_mu0.5_x0_v25 | link | 0.5 | pinned | 100 | 100 | 71 | 23.81 | 20.97 | 3.52 | 63.4% | 30.1 |
| A_plasma_5MHz_mu0.5_x0_v25 | link | 0.5 | joint | 100 | 100 | 71 | 29.09 | 24.21 | 3.52 | 64.8% | 30.1 |
| A_plasma_5MHz_mu0.5_x0_v25 | link | 0.5 | joint_fading | 100 | 100 | 71 | 5.11 | 3.99 | 3.52 | 1.4% | 30.1 |

---

Run 2026-12-18T14:58:34+00:00.  Provenance is in `manifest.json` next to this file.  Rerunning `tss study wp5_route_one` from the same commit and the same configuration reproduces it.
