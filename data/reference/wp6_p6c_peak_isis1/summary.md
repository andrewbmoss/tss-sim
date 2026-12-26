# wp6_peak

WP6 Phase 2: NmF2, hmF2 and the topside scale height from the retrieved profile and the cusp fit, against truth

Status: **implemented**.  Work packages: WP6.  Claims: C2.  Requirements: SCI-01, SCI-02, SCI-05, SCI-07.

430 chain runs (0 failed), 12.1 min wall on 18 workers; uncertainty switch on at the installed calibration, peak switch on.  Errors are estimate less truth; `abs` is the median of the absolute errors.

### The exit criterion

* Chapman, clutter on, 30 runs: hmF2 median 2.9 km (met, target 20 km); NmF2 median 0.8 % (met, target 15 %).

### Chapman profiles, clutter on

| Cell | Runs | Estimated | hmF2 error, median abs (km) | q90 (km) | hmF2, signed median (km) | NmF2 error, median abs (%) | NmF2, signed median (%) | hmF2 within 1 (2) sigma | NmF2 within 1 (2) sigma | median hmF2 sigma (km) | gap, median (km) | gap, scale heights | ground source share |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| eq_evening_max, clutter on | 5 | 5 | 150.0 | 170.1 | -150.0 | 24.9 | 24.9 | 0.20 (0.80) | 0.00 (0.20) | 92.5 | 0.0 | 0.35 | 0.00 |
| high_night, clutter on | 5 | 5 | 1.5 | 121.0 | 1.2 | 1.1 | -1.0 | 0.80 (0.80) | 0.80 (0.80) | 192.7 | 30.7 | 0.27 | 0.00 |
| mid_day_max, clutter on | 5 | 5 | 3.1 | 28.2 | 2.7 | 0.5 | -0.4 | 0.80 (1.00) | 0.80 (0.80) | 21.5 | 22.7 | 0.17 | 0.00 |
| mid_day_min, clutter on | 5 | 5 | 1.4 | 2.7 | 1.4 | 0.2 | -0.2 | 1.00 (1.00) | 1.00 (1.00) | 11.4 | 4.6 | 0.04 | 0.00 |
| mid_night_min, clutter on | 5 | 5 | 0.4 | 17.1 | -0.3 | 0.1 | 0.1 | 1.00 (1.00) | 1.00 (1.00) | 190.7 | 51.5 | 0.35 | 0.00 |
| smoke, clutter on | 5 | 5 | 3.3 | 4.6 | 2.7 | 0.7 | -0.3 | 1.00 (1.00) | 1.00 (1.00) | 25.1 | 22.5 | 0.22 | 0.00 |
| all six, clutter on | 30 | 30 | 2.9 | 150.1 | 1.0 | 0.8 | -0.2 | 0.80 (0.93) | 0.77 (0.80) | 45.9 | 22.6 | 0.26 | 0.00 |
| all but mid_night_min, clutter on | 25 | 25 | 3.1 | 150.7 | 1.2 | 0.9 | -0.3 | 0.76 (0.92) | 0.72 (0.76) | 25.1 | 8.6 | 0.22 | 0.00 |

### ISIS-1 development sample (truth peak: IRI's, in the Chapman cap)

| Cell | Runs | Estimated | hmF2 error, median abs (km) | q90 (km) | hmF2, signed median (km) | NmF2 error, median abs (%) | NmF2, signed median (%) | hmF2 within 1 (2) sigma | NmF2 within 1 (2) sigma | median hmF2 sigma (km) | gap, median (km) | gap, scale heights | ground source share |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| ISIS-1, clutter on | 400 | 386 | 46.6 | 192.9 | -35.7 | 14.0 | 8.6 | 0.47 (0.69) | 0.20 (0.40) | 35.9 | 7.0 | 0.38 | 0.07 |
| ISIS-1, f_N 0-1.5 MHz, clutter on | 115 | 112 | 32.9 | 132.8 | -22.1 | 12.7 | 6.0 | 0.57 (0.79) | 0.23 (0.45) | 36.4 | 10.3 | 0.38 | 0.05 |
| ISIS-1, f_N 1.5-2.5 MHz, clutter on | 138 | 130 | 59.8 | 175.5 | -34.0 | 15.5 | 7.4 | 0.45 (0.71) | 0.15 (0.35) | 42.2 | 9.1 | 0.38 | 0.04 |
| ISIS-1, f_N 2.5-4 MHz, clutter on | 88 | 85 | 52.3 | 195.0 | -39.8 | 14.0 | 9.4 | 0.48 (0.66) | 0.24 (0.47) | 37.9 | 11.9 | 0.39 | 0.09 |
| ISIS-1, f_N >= 4 MHz, clutter on | 59 | 59 | 56.1 | 241.0 | -55.4 | 13.9 | 11.6 | 0.34 (0.49) | 0.19 (0.31) | 32.3 | 0.0 | 0.29 | 0.14 |
| ISIS-1, high/day/high_sun, clutter on | 31 | 30 | 44.9 | 132.1 | -37.3 | 16.5 | 9.9 | 0.57 (0.83) | 0.17 (0.50) | 58.2 | 34.3 | 0.50 | 0.00 |
| ISIS-1, high/day/low_sun, clutter on | 3 | 3 | 48.3 | 74.2 | -48.3 | 17.9 | 0.7 | 0.67 (1.00) | 0.33 (0.67) | 73.8 | 124.9 | 0.76 | 0.00 |
| ISIS-1, high/night/high_sun, clutter on | 36 | 34 | 22.4 | 138.2 | -8.3 | 15.3 | 8.7 | 0.68 (0.91) | 0.24 (0.50) | 77.6 | 42.2 | 0.41 | 0.03 |
| ISIS-1, high/night/low_sun, clutter on | 2 | 2 | 62.4 | 71.8 | -62.4 | 46.0 | 46.0 | 0.00 (1.00) | 0.00 (1.00) | 53.1 | 45.4 | 0.57 | 0.00 |
| ISIS-1, low/day/high_sun, clutter on | 106 | 103 | 75.0 | 221.6 | -55.4 | 18.5 | 11.7 | 0.30 (0.46) | 0.13 (0.21) | 28.4 | 0.0 | 0.36 | 0.13 |
| ISIS-1, low/night/high_sun, clutter on | 83 | 80 | 33.4 | 156.8 | -24.0 | 9.6 | 5.7 | 0.56 (0.79) | 0.29 (0.47) | 32.6 | 6.5 | 0.27 | 0.06 |
| ISIS-1, mid/day/high_sun, clutter on | 80 | 77 | 63.3 | 195.5 | -43.7 | 16.3 | 8.0 | 0.40 (0.62) | 0.14 (0.27) | 32.2 | 6.1 | 0.37 | 0.09 |
| ISIS-1, mid/day/low_sun, clutter on | 1 | 1 | 13.4 | 13.4 | 13.4 | 2.7 | -2.7 | 1.00 (1.00) | 1.00 (1.00) | 46.6 | 62.1 | 0.68 | 0.00 |
| ISIS-1, mid/night/high_sun, clutter on | 57 | 55 | 39.4 | 102.9 | -22.4 | 9.8 | 6.5 | 0.58 (0.82) | 0.25 (0.62) | 35.9 | 8.3 | 0.34 | 0.02 |
| ISIS-1, mid/night/low_sun, clutter on | 1 | 1 | 19.2 | 19.2 | 19.2 | 22.5 | -22.5 | 1.00 (1.00) | 1.00 (1.00) | 62.1 | 94.9 | 0.80 | 0.00 |

The truth cap's hmF2 is pinned 30 km under the lowest scaled height, not IRI's, in 363 of 400 ISIS-1 runs; the hmF2 errors against IRI's own value would differ by that.

### foF2: the cusp fit and the ground echo against the truth

| Cusp rms band (km) | Runs | cusp error, median abs (%) | q90 (%) | ground error, median abs (%) | q90 (%) | runs with a ground foF2 |
|---|---|---|---|---|---|---|
| 1 to 2 | 1 | 0.01 | 0.01 | 2.12 | 2.12 | 1 |
| 2 to 4 | 5 | 0.14 | 4.52 | 3.97 | 4.77 | 5 |
| >= 4 | 24 | 1.39 | 8.69 | 3.28 | 16.73 | 24 |

### Sensitivity to the settings (from the stored inputs, no chain run)

| Set | Setting | Runs | hmF2 error, median abs (km) | NmF2 error, median abs (%) | hmF2 within 1 (2) sigma | median hmF2 sigma (km) |
|---|---|---|---|---|---|---|
| chapman_on | n_fit=6 | 30 | 3.9 | 0.9 | 0.77 (0.93) | 46.1 |
| chapman_on | n_fit=8 | 30 | 2.9 | 0.8 | 0.80 (0.93) | 45.9 |
| chapman_on | n_fit=12 | 30 | 3.4 | 1.0 | 0.80 (0.90) | 45.7 |
| chapman_on | n_fit=16 | 30 | 3.8 | 0.9 | 0.80 (0.93) | 45.7 |
| chapman_on | n_fit=24 | 30 | 3.8 | 1.2 | 0.80 (0.97) | 45.7 |
| chapman_on | model=chapman | 30 | 2.9 | 0.8 | 0.80 (0.93) | 45.9 |
| chapman_on | model=parabolic | 30 | 105.1 | 16.5 | 0.33 (0.87) | 53.7 |
| chapman_on | fo_source=cusp | 30 | 2.9 | 0.8 | 0.80 (0.93) | 45.9 |
| chapman_on | fo_source=ground | 30 | 1.9 | 0.6 | 0.80 (0.93) | 42.2 |
| chapman_on | spread_weight=0.0 | 30 | 2.9 | 0.8 | 0.63 (0.70) | 4.0 |
| chapman_on | spread_weight=0.1 | 30 | 2.9 | 0.8 | 0.70 (0.77) | 16.7 |
| chapman_on | spread_weight=0.25 | 30 | 2.9 | 0.8 | 0.73 (0.77) | 21.1 |
| chapman_on | spread_weight=1.0 | 30 | 2.9 | 0.8 | 0.80 (0.93) | 45.9 |
| chapman_on | spread_n_fit=4 | 30 | 2.9 | 0.8 | 0.77 (0.83) | 25.4 |
| chapman_on | spread_n_fit=6 | 30 | 2.9 | 0.8 | 0.80 (0.93) | 45.9 |
| chapman_on | spread_n_fit=8 | 30 | 2.9 | 0.8 | 0.80 (0.97) | 52.1 |
| isis1_on | n_fit=6 | 387 | 45.9 | 12.7 | 0.48 (0.72) | 37.7 |
| isis1_on | n_fit=8 | 387 | 46.8 | 14.1 | 0.48 (0.69) | 35.9 |
| isis1_on | n_fit=12 | 387 | 53.1 | 15.1 | 0.42 (0.66) | 34.0 |
| isis1_on | n_fit=16 | 387 | 60.7 | 18.1 | 0.35 (0.61) | 34.7 |
| isis1_on | n_fit=24 | 387 | 82.7 | 25.6 | 0.31 (0.57) | 36.6 |
| isis1_on | model=chapman | 387 | 46.8 | 14.1 | 0.48 (0.69) | 35.9 |
| isis1_on | model=parabolic | 387 | 109.5 | 15.1 | 0.32 (0.67) | 59.5 |
| isis1_on | fo_source=cusp | 387 | 46.8 | 14.1 | 0.48 (0.69) | 35.9 |
| isis1_on | fo_source=ground | 387 | 50.1 | 14.2 | 0.47 (0.69) | 38.8 |
| isis1_on | spread_weight=0.0 | 387 | 46.8 | 14.1 | 0.19 (0.33) | 10.6 |
| isis1_on | spread_weight=0.1 | 387 | 46.8 | 14.1 | 0.20 (0.36) | 12.7 |
| isis1_on | spread_weight=0.25 | 387 | 46.8 | 14.1 | 0.24 (0.42) | 16.4 |
| isis1_on | spread_weight=1.0 | 387 | 46.8 | 14.1 | 0.48 (0.69) | 35.9 |
| isis1_on | spread_n_fit=4 | 387 | 46.8 | 14.1 | 0.35 (0.58) | 24.8 |
| isis1_on | spread_n_fit=6 | 387 | 46.8 | 14.1 | 0.48 (0.69) | 35.9 |
| isis1_on | spread_n_fit=8 | 387 | 46.8 | 14.1 | 0.56 (0.77) | 55.9 |

---

Run 2026-12-26T02:30:32+00:00.  Provenance is in `manifest.json` next to this file.  Rerunning `tss study wp6_peak` from the same commit and the same configuration reproduces it.
