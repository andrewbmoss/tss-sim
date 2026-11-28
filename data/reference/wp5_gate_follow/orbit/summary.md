# wp5_route_one

Route one at signal level: C3 scenes with noise, fading, oscillator, leakage and halo

Status: **implemented**.  Work packages: WP5.  Claims: C3.  Requirements: SCI-15, INS-15, INS-26.

# wp5_route_one: route one at signal level

5409 rows; seeds per case 100.  Definitions in the module `tss.studies.wp5_route_one`; every row in `wp5_route_one_echoes.csv.gz`.

## Orbit: the prior's scale height

| scene | level | H km | estimator | n | formed | RMS m/s | bias |
|---|---|---|---|---|---|---|---|
| O_plasma_3MHz_mu0.5 | 10 | 100 | pinned | 100 | 33 | 14.59 | -2.90 |
| O_plasma_3MHz_mu0.5 | 10 | 100 | joint | 100 | 33 | 3.13 | -0.04 |
| O_plasma_3MHz_mu0.5 | 10 | 100 | joint_fading | 100 | 33 | 3.56 | 0.51 |
| O_plasma_3MHz_mu0.5 | 10 | 200 | pinned | 100 | 32 | 14.34 | -0.16 |
| O_plasma_3MHz_mu0.5 | 10 | 200 | joint | 100 | 32 | 3.10 | -0.15 |
| O_plasma_3MHz_mu0.5 | 10 | 200 | joint_fading | 100 | 32 | 3.31 | 0.08 |
| O_plasma_3MHz_mu0.5 | 10 | 300 | pinned | 100 | 32 | 14.89 | -3.54 |
| O_plasma_3MHz_mu0.5 | 10 | 300 | joint | 100 | 32 | 3.09 | -0.12 |
| O_plasma_3MHz_mu0.5 | 10 | 300 | joint_fading | 100 | 32 | 3.30 | 0.04 |
| O_plasma_3MHz_mu0.5 | 20 | 100 | pinned | 100 | 100 | 1.86 | 0.15 |
| O_plasma_3MHz_mu0.5 | 20 | 100 | joint | 100 | 100 | 1.39 | 0.03 |
| O_plasma_3MHz_mu0.5 | 20 | 100 | joint_fading | 100 | 100 | 1.98 | 0.17 |
| O_plasma_3MHz_mu0.5 | 20 | 200 | pinned | 100 | 100 | 1.86 | 0.20 |
| O_plasma_3MHz_mu0.5 | 20 | 200 | joint | 100 | 100 | 1.35 | -0.00 |
| O_plasma_3MHz_mu0.5 | 20 | 200 | joint_fading | 100 | 100 | 1.68 | -0.07 |
| O_plasma_3MHz_mu0.5 | 20 | 300 | pinned | 100 | 100 | 1.87 | 0.21 |
| O_plasma_3MHz_mu0.5 | 20 | 300 | joint | 100 | 100 | 1.36 | 0.03 |
| O_plasma_3MHz_mu0.5 | 20 | 300 | joint_fading | 100 | 100 | 1.67 | -0.04 |
| O_plasma_5MHz_mu0.5 | 10 | 100 | pinned | 100 | 39 | 6.33 | 1.20 |
| O_plasma_5MHz_mu0.5 | 10 | 100 | joint | 100 | 39 | 1.48 | 0.11 |
| O_plasma_5MHz_mu0.5 | 10 | 100 | joint_fading | 100 | 39 | 2.23 | 0.21 |
| O_plasma_5MHz_mu0.5 | 10 | 200 | pinned | 100 | 37 | 5.58 | 0.52 |
| O_plasma_5MHz_mu0.5 | 10 | 200 | joint | 100 | 37 | 1.52 | 0.09 |
| O_plasma_5MHz_mu0.5 | 10 | 200 | joint_fading | 100 | 37 | 1.73 | 0.20 |
| O_plasma_5MHz_mu0.5 | 10 | 300 | pinned | 100 | 37 | 5.94 | 0.56 |
| O_plasma_5MHz_mu0.5 | 10 | 300 | joint | 100 | 37 | 1.54 | 0.09 |
| O_plasma_5MHz_mu0.5 | 10 | 300 | joint_fading | 100 | 37 | 1.73 | 0.19 |
| O_plasma_5MHz_mu0.5 | 20 | 100 | pinned | 100 | 100 | 1.12 | -0.21 |
| O_plasma_5MHz_mu0.5 | 20 | 100 | joint | 100 | 100 | 0.72 | -0.02 |
| O_plasma_5MHz_mu0.5 | 20 | 100 | joint_fading | 100 | 100 | 1.23 | 0.12 |
| O_plasma_5MHz_mu0.5 | 20 | 200 | pinned | 100 | 100 | 1.12 | -0.20 |
| O_plasma_5MHz_mu0.5 | 20 | 200 | joint | 100 | 100 | 0.70 | -0.05 |
| O_plasma_5MHz_mu0.5 | 20 | 200 | joint_fading | 100 | 100 | 0.92 | 0.03 |
| O_plasma_5MHz_mu0.5 | 20 | 300 | pinned | 100 | 100 | 1.11 | -0.20 |
| O_plasma_5MHz_mu0.5 | 20 | 300 | joint | 100 | 100 | 0.70 | -0.04 |
| O_plasma_5MHz_mu0.5 | 20 | 300 | joint_fading | 100 | 100 | 0.94 | 0.04 |
| O_plasma_10MHz_mu0.8 | 10 | 100 | pinned | 100 | 34 | 3.02 | 0.03 |
| O_plasma_10MHz_mu0.8 | 10 | 100 | joint | 100 | 34 | 1.24 | -0.13 |
| O_plasma_10MHz_mu0.8 | 10 | 100 | joint_fading | 100 | 34 | 1.25 | 0.09 |
| O_plasma_10MHz_mu0.8 | 10 | 200 | pinned | 100 | 33 | 3.04 | 0.04 |
| O_plasma_10MHz_mu0.8 | 10 | 200 | joint | 100 | 33 | 1.26 | -0.11 |
| O_plasma_10MHz_mu0.8 | 10 | 200 | joint_fading | 100 | 33 | 1.33 | 0.14 |
| O_plasma_10MHz_mu0.8 | 10 | 300 | pinned | 100 | 33 | 3.05 | 0.02 |
| O_plasma_10MHz_mu0.8 | 10 | 300 | joint | 100 | 33 | 1.26 | -0.12 |
| O_plasma_10MHz_mu0.8 | 10 | 300 | joint_fading | 100 | 33 | 1.34 | 0.14 |
| O_plasma_10MHz_mu0.8 | 20 | 100 | pinned | 100 | 100 | 0.75 | 0.01 |
| O_plasma_10MHz_mu0.8 | 20 | 100 | joint | 100 | 100 | 0.46 | 0.01 |
| O_plasma_10MHz_mu0.8 | 20 | 100 | joint_fading | 100 | 100 | 0.52 | -0.00 |
| O_plasma_10MHz_mu0.8 | 20 | 200 | pinned | 100 | 100 | 0.75 | 0.01 |
| O_plasma_10MHz_mu0.8 | 20 | 200 | joint | 100 | 100 | 0.46 | 0.01 |
| O_plasma_10MHz_mu0.8 | 20 | 200 | joint_fading | 100 | 100 | 0.54 | -0.00 |
| O_plasma_10MHz_mu0.8 | 20 | 300 | pinned | 100 | 100 | 0.75 | 0.01 |
| O_plasma_10MHz_mu0.8 | 20 | 300 | joint | 100 | 100 | 0.46 | 0.01 |
| O_plasma_10MHz_mu0.8 | 20 | 300 | joint_fading | 100 | 100 | 0.55 | -0.00 |

---

Run 2026-11-28T22:12:45+00:00.  Provenance is in `manifest.json` next to this file.  Rerunning `tss study wp5_route_one` from the same commit and the same configuration reproduces it.
