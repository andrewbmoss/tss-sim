# wp6_peak

WP6 Phase 2: NmF2, hmF2 and the topside scale height from the retrieved profile and the cusp fit, against truth

Status: **implemented**.  Work packages: WP6.  Claims: C2.  Requirements: SCI-01, SCI-02, SCI-05, SCI-07.

430 chain runs (0 failed), 11.6 min wall on 18 workers; uncertainty switch on at the installed calibration, peak switch on.  Errors are estimate less truth; `abs` is the median of the absolute errors.

### The exit criterion

* Chapman, clutter on, 30 runs: hmF2 median 5.9 km (met, target 20 km); NmF2 median 1.7 % (met, target 15 %).

### Chapman profiles, clutter on

| Cell | Runs | Estimated | hmF2 error, median abs (km) | q90 (km) | hmF2, signed median (km) | NmF2 error, median abs (%) | NmF2, signed median (%) | hmF2 within 1 (2) sigma | NmF2 within 1 (2) sigma | median hmF2 sigma (km) | gap, median (km) | gap, scale heights | ground source share |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| eq_evening_max, clutter on | 5 | 5 | 97.4 | 143.9 | -97.4 | 17.1 | 17.1 | 0.20 (0.60) | 0.00 (0.00) | 52.7 | 0.0 | 0.31 | 0.00 |
| high_night, clutter on | 5 | 5 | 6.9 | 104.9 | 6.7 | 3.8 | -3.7 | 0.80 (0.80) | 0.80 (0.80) | 109.4 | 28.2 | 0.20 | 0.00 |
| mid_day_max, clutter on | 5 | 5 | 0.9 | 27.2 | 0.4 | 0.1 | -0.0 | 0.80 (0.80) | 0.80 (0.80) | 13.1 | 7.5 | 0.06 | 0.00 |
| mid_day_min, clutter on | 5 | 5 | 1.9 | 3.1 | 1.9 | 0.4 | -0.4 | 1.00 (1.00) | 1.00 (1.00) | 9.9 | 2.6 | 0.02 | 0.00 |
| mid_night_min, clutter on | 5 | 5 | 5.3 | 59.8 | -5.3 | 1.2 | 1.2 | 1.00 (1.00) | 0.80 (1.00) | 189.6 | 50.2 | 0.37 | 0.00 |
| smoke, clutter on | 5 | 5 | 4.4 | 9.0 | 1.3 | 0.9 | -0.3 | 1.00 (1.00) | 1.00 (1.00) | 23.5 | 23.1 | 0.22 | 0.00 |
| all six, clutter on | 30 | 30 | 5.9 | 100.2 | -2.5 | 1.7 | 0.4 | 0.80 (0.87) | 0.73 (0.77) | 38.5 | 6.7 | 0.20 | 0.00 |
| all but mid_night_min, clutter on | 25 | 25 | 6.5 | 114.2 | 0.4 | 2.2 | -0.1 | 0.76 (0.84) | 0.72 (0.72) | 23.5 | 4.4 | 0.16 | 0.00 |

### ISIS-1 development sample (truth peak: IRI's, in the Chapman cap)

| Cell | Runs | Estimated | hmF2 error, median abs (km) | q90 (km) | hmF2, signed median (km) | NmF2 error, median abs (%) | NmF2, signed median (%) | hmF2 within 1 (2) sigma | NmF2 within 1 (2) sigma | median hmF2 sigma (km) | gap, median (km) | gap, scale heights | ground source share |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| ISIS-1, clutter on | 400 | 391 | 54.8 | 201.5 | -48.1 | 18.1 | 12.4 | 0.41 (0.65) | 0.20 (0.38) | 33.7 | 8.3 | 0.38 | 0.08 |
| ISIS-1, f_N 0-1.5 MHz, clutter on | 115 | 113 | 41.8 | 144.8 | -38.0 | 18.7 | 10.2 | 0.52 (0.73) | 0.21 (0.42) | 35.1 | 21.5 | 0.43 | 0.04 |
| ISIS-1, f_N 1.5-2.5 MHz, clutter on | 138 | 133 | 54.8 | 159.9 | -46.2 | 17.5 | 12.6 | 0.38 (0.68) | 0.16 (0.38) | 35.6 | 10.0 | 0.36 | 0.06 |
| ISIS-1, f_N 2.5-4 MHz, clutter on | 88 | 86 | 48.1 | 220.0 | -33.8 | 12.5 | 7.8 | 0.42 (0.66) | 0.22 (0.40) | 29.2 | 8.2 | 0.32 | 0.09 |
| ISIS-1, f_N >= 4 MHz, clutter on | 59 | 59 | 165.9 | 245.0 | -165.9 | 46.0 | 46.0 | 0.27 (0.41) | 0.22 (0.27) | 31.0 | 0.0 | 0.48 | 0.17 |
| ISIS-1, high/day/high_sun, clutter on | 31 | 30 | 61.5 | 149.5 | -61.5 | 19.7 | 12.7 | 0.40 (0.77) | 0.23 (0.47) | 54.0 | 24.7 | 0.46 | 0.00 |
| ISIS-1, high/day/low_sun, clutter on | 3 | 3 | 20.7 | 88.1 | -20.7 | 18.9 | -7.9 | 1.00 (1.00) | 0.33 (0.67) | 108.1 | 146.9 | 1.06 | 0.00 |
| ISIS-1, high/night/high_sun, clutter on | 36 | 34 | 48.6 | 150.6 | -46.8 | 23.4 | 20.6 | 0.62 (0.91) | 0.24 (0.50) | 69.6 | 50.6 | 0.52 | 0.00 |
| ISIS-1, high/night/low_sun, clutter on | 2 | 2 | 60.0 | 106.8 | -60.0 | 101.5 | 68.9 | 1.00 (1.00) | 0.00 (0.50) | 152.2 | 139.3 | 0.99 | 0.00 |
| ISIS-1, low/day/high_sun, clutter on | 106 | 105 | 124.1 | 241.0 | -113.0 | 58.5 | 21.4 | 0.30 (0.46) | 0.17 (0.25) | 30.2 | 0.0 | 0.40 | 0.16 |
| ISIS-1, low/night/high_sun, clutter on | 83 | 81 | 34.7 | 137.3 | -29.5 | 10.1 | 7.7 | 0.44 (0.72) | 0.22 (0.47) | 30.1 | 10.0 | 0.28 | 0.07 |
| ISIS-1, mid/day/high_sun, clutter on | 80 | 78 | 66.4 | 198.0 | -42.5 | 21.5 | 8.7 | 0.32 (0.58) | 0.18 (0.26) | 27.6 | 2.7 | 0.34 | 0.09 |
| ISIS-1, mid/day/low_sun, clutter on | 1 | 1 | 41.1 | 41.1 | -41.1 | 36.6 | 36.6 | 1.00 (1.00) | 1.00 (1.00) | 60.0 | 72.6 | 1.11 | 0.00 |
| ISIS-1, mid/night/high_sun, clutter on | 57 | 56 | 43.9 | 91.9 | -40.4 | 12.1 | 8.6 | 0.52 (0.75) | 0.16 (0.50) | 29.3 | 14.9 | 0.34 | 0.02 |
| ISIS-1, mid/night/low_sun, clutter on | 1 | 1 | 76.7 | 76.7 | -76.7 | 35.5 | 35.5 | 1.00 (1.00) | 1.00 (1.00) | 115.1 | 98.5 | 1.52 | 0.00 |

The truth cap's hmF2 is pinned 30 km under the lowest scaled height, not IRI's, in 363 of 400 ISIS-1 runs; the hmF2 errors against IRI's own value would differ by that.

### foF2: the cusp fit and the ground echo against the truth

| Cusp rms band (km) | Runs | cusp error, median abs (%) | q90 (%) | ground error, median abs (%) | q90 (%) | runs with a ground foF2 |
|---|---|---|---|---|---|---|
| 1 to 2 | 1 | 0.01 | 0.01 | 2.12 | 2.12 | 1 |
| 2 to 4 | 6 | 0.17 | 3.94 | 3.29 | 4.64 | 6 |
| >= 4 | 23 | 4.66 | 12.50 | 3.94 | 18.18 | 23 |

### Sensitivity to the settings (from the stored inputs, no chain run)

| Set | Setting | Runs | hmF2 error, median abs (km) | NmF2 error, median abs (%) | hmF2 within 1 (2) sigma | median hmF2 sigma (km) |
|---|---|---|---|---|---|---|
| chapman_on | n_fit=6 | 30 | 4.4 | 2.4 | 0.73 (0.97) | 40.0 |
| chapman_on | n_fit=8 | 30 | 4.2 | 0.9 | 0.80 (0.90) | 38.7 |
| chapman_on | n_fit=12 | 30 | 5.9 | 1.7 | 0.80 (0.87) | 38.5 |
| chapman_on | n_fit=16 | 30 | 6.0 | 1.7 | 0.80 (0.87) | 38.4 |
| chapman_on | n_fit=24 | 30 | 6.0 | 1.7 | 0.80 (0.90) | 38.4 |
| chapman_on | model=chapman | 30 | 5.9 | 1.7 | 0.80 (0.87) | 38.5 |
| chapman_on | model=parabolic | 30 | 158.3 | 21.6 | 0.20 (0.43) | 61.5 |
| chapman_on | fo_source=cusp | 30 | 5.9 | 1.7 | 0.80 (0.87) | 38.5 |
| chapman_on | fo_source=ground | 30 | 3.8 | 0.6 | 0.77 (0.87) | 34.9 |
| chapman_on | spread_weight=0.0 | 30 | 5.9 | 1.7 | 0.27 (0.47) | 3.1 |
| chapman_on | spread_weight=0.1 | 30 | 5.9 | 1.7 | 0.50 (0.70) | 8.2 |
| chapman_on | spread_weight=0.25 | 30 | 5.9 | 1.7 | 0.67 (0.73) | 11.5 |
| chapman_on | spread_weight=1.0 | 30 | 5.9 | 1.7 | 0.80 (0.87) | 38.5 |
| chapman_on | spread_n_fit=4 | 30 | 5.9 | 1.7 | 0.73 (0.83) | 17.4 |
| chapman_on | spread_n_fit=6 | 30 | 5.9 | 1.7 | 0.80 (0.87) | 38.5 |
| chapman_on | spread_n_fit=8 | 30 | 5.9 | 1.7 | 0.77 (0.97) | 47.3 |
| isis1_on | n_fit=6 | 392 | 52.1 | 15.3 | 0.46 (0.68) | 36.5 |
| isis1_on | n_fit=8 | 392 | 53.9 | 14.9 | 0.43 (0.66) | 35.6 |
| isis1_on | n_fit=12 | 392 | 55.0 | 18.2 | 0.42 (0.65) | 33.8 |
| isis1_on | n_fit=16 | 392 | 62.6 | 20.1 | 0.32 (0.58) | 34.0 |
| isis1_on | n_fit=24 | 392 | 85.6 | 26.9 | 0.31 (0.52) | 33.2 |
| isis1_on | model=chapman | 392 | 55.0 | 18.2 | 0.42 (0.65) | 33.8 |
| isis1_on | model=parabolic | 392 | 157.5 | 24.0 | 0.31 (0.59) | 84.5 |
| isis1_on | fo_source=cusp | 392 | 55.0 | 18.2 | 0.42 (0.65) | 33.8 |
| isis1_on | fo_source=ground | 392 | 54.2 | 18.0 | 0.42 (0.65) | 34.8 |
| isis1_on | spread_weight=0.0 | 392 | 55.0 | 18.2 | 0.16 (0.29) | 10.7 |
| isis1_on | spread_weight=0.1 | 392 | 55.0 | 18.2 | 0.17 (0.30) | 12.7 |
| isis1_on | spread_weight=0.25 | 392 | 55.0 | 18.2 | 0.20 (0.39) | 15.8 |
| isis1_on | spread_weight=1.0 | 392 | 55.0 | 18.2 | 0.42 (0.65) | 33.8 |
| isis1_on | spread_n_fit=4 | 392 | 55.0 | 18.2 | 0.31 (0.52) | 23.1 |
| isis1_on | spread_n_fit=6 | 392 | 55.0 | 18.2 | 0.42 (0.65) | 33.8 |
| isis1_on | spread_n_fit=8 | 392 | 55.0 | 18.2 | 0.53 (0.73) | 49.9 |

---

Run 2026-12-11T16:22:41+00:00.  Provenance is in `manifest.json` next to this file.  Rerunning `tss study wp6_peak` from the same commit and the same configuration reproduces it.
