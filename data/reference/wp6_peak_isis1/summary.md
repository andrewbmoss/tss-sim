# wp6_peak

WP6 Phase 2: NmF2, hmF2 and the topside scale height from the retrieved profile and the cusp fit, against truth

Status: **implemented**.  Work packages: WP6.  Claims: C2.  Requirements: SCI-01, SCI-02, SCI-05, SCI-07.

430 chain runs (0 failed), 13.5 min wall on 18 workers; uncertainty switch on at the installed calibration, peak switch on.  Errors are estimate less truth; `abs` is the median of the absolute errors.

### The exit criterion

* Chapman, clutter on, 30 runs: hmF2 median 4.8 km (met, target 20 km); NmF2 median 1.0 % (met, target 15 %).

### Chapman profiles, clutter on

| Cell | Runs | Estimated | hmF2 error, median abs (km) | q90 (km) | hmF2, signed median (km) | NmF2 error, median abs (%) | NmF2, signed median (%) | hmF2 within 1 (2) sigma | NmF2 within 1 (2) sigma | median hmF2 sigma (km) | gap, median (km) | gap, scale heights | ground source share |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| eq_evening_max, clutter on | 5 | 5 | 97.4 | 143.9 | -97.4 | 17.1 | 17.1 | 0.20 (0.60) | 0.00 (0.00) | 52.7 | 0.0 | 0.31 | 0.00 |
| high_night, clutter on | 5 | 5 | 6.9 | 104.9 | 6.7 | 3.8 | -3.7 | 0.80 (0.80) | 0.80 (0.80) | 109.4 | 28.2 | 0.20 | 0.00 |
| mid_day_max, clutter on | 5 | 5 | 0.9 | 27.2 | 0.4 | 0.1 | -0.0 | 0.80 (0.80) | 0.80 (0.80) | 13.1 | 7.5 | 0.06 | 0.00 |
| mid_day_min, clutter on | 5 | 5 | 1.9 | 3.1 | 1.9 | 0.4 | -0.4 | 1.00 (1.00) | 1.00 (1.00) | 9.9 | 2.6 | 0.02 | 0.00 |
| mid_night_min, clutter on | 5 | 5 | 5.3 | 59.8 | -5.3 | 1.2 | 1.2 | 1.00 (1.00) | 0.80 (1.00) | 189.6 | 50.2 | 0.37 | 0.00 |
| smoke, clutter on | 5 | 5 | 1.3 | 6.2 | 0.6 | 0.3 | -0.2 | 1.00 (1.00) | 1.00 (1.00) | 24.5 | 24.5 | 0.24 | 0.00 |
| all six, clutter on | 30 | 30 | 4.8 | 100.2 | -1.6 | 1.0 | 0.2 | 0.80 (0.87) | 0.73 (0.77) | 38.8 | 6.7 | 0.20 | 0.00 |
| all but mid_night_min, clutter on | 25 | 25 | 3.4 | 114.2 | 0.4 | 0.8 | -0.1 | 0.76 (0.84) | 0.72 (0.72) | 24.5 | 4.4 | 0.16 | 0.00 |

### ISIS-1 development sample (truth peak: IRI's, in the Chapman cap)

| Cell | Runs | Estimated | hmF2 error, median abs (km) | q90 (km) | hmF2, signed median (km) | NmF2 error, median abs (%) | NmF2, signed median (%) | hmF2 within 1 (2) sigma | NmF2 within 1 (2) sigma | median hmF2 sigma (km) | gap, median (km) | gap, scale heights | ground source share |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| ISIS-1, clutter on | 400 | 392 | 57.3 | 204.5 | -48.4 | 18.6 | 12.4 | 0.41 (0.62) | 0.21 (0.36) | 33.8 | 8.5 | 0.38 | 0.08 |
| ISIS-1, f_N 0-1.5 MHz, clutter on | 115 | 113 | 45.2 | 143.3 | -39.6 | 18.9 | 11.9 | 0.50 (0.68) | 0.21 (0.37) | 33.6 | 21.1 | 0.43 | 0.04 |
| ISIS-1, f_N 1.5-2.5 MHz, clutter on | 138 | 135 | 58.3 | 159.8 | -46.2 | 17.9 | 10.2 | 0.39 (0.65) | 0.19 (0.36) | 38.4 | 10.3 | 0.38 | 0.06 |
| ISIS-1, f_N 2.5-4 MHz, clutter on | 88 | 85 | 53.7 | 220.0 | -35.0 | 12.5 | 8.0 | 0.42 (0.66) | 0.22 (0.39) | 29.8 | 7.5 | 0.33 | 0.09 |
| ISIS-1, f_N >= 4 MHz, clutter on | 59 | 59 | 165.9 | 245.0 | -165.9 | 46.0 | 46.0 | 0.27 (0.37) | 0.22 (0.27) | 31.0 | 0.0 | 0.48 | 0.15 |
| ISIS-1, high/day/high_sun, clutter on | 31 | 30 | 61.5 | 149.5 | -61.5 | 19.7 | 12.7 | 0.40 (0.77) | 0.23 (0.47) | 54.0 | 24.7 | 0.46 | 0.00 |
| ISIS-1, high/day/low_sun, clutter on | 3 | 3 | 20.7 | 88.1 | -20.7 | 18.9 | -7.9 | 1.00 (1.00) | 0.33 (0.67) | 108.1 | 146.9 | 1.06 | 0.00 |
| ISIS-1, high/night/high_sun, clutter on | 36 | 35 | 45.2 | 139.0 | -26.7 | 21.6 | 18.5 | 0.66 (0.89) | 0.20 (0.49) | 62.9 | 48.6 | 0.49 | 0.06 |
| ISIS-1, high/night/low_sun, clutter on | 2 | 2 | 60.0 | 106.8 | -60.0 | 101.5 | 68.9 | 1.00 (1.00) | 0.00 (0.50) | 152.2 | 139.3 | 0.99 | 0.00 |
| ISIS-1, low/day/high_sun, clutter on | 106 | 104 | 128.5 | 248.5 | -119.8 | 58.6 | 26.6 | 0.30 (0.45) | 0.18 (0.23) | 30.6 | 0.0 | 0.40 | 0.15 |
| ISIS-1, low/night/high_sun, clutter on | 83 | 81 | 39.6 | 137.3 | -32.3 | 10.1 | 7.7 | 0.43 (0.67) | 0.25 (0.46) | 30.8 | 10.0 | 0.27 | 0.06 |
| ISIS-1, mid/day/high_sun, clutter on | 80 | 79 | 71.6 | 197.0 | -44.0 | 25.4 | 9.0 | 0.32 (0.54) | 0.16 (0.23) | 26.4 | 3.5 | 0.36 | 0.08 |
| ISIS-1, mid/day/low_sun, clutter on | 1 | 1 | 41.1 | 41.1 | -41.1 | 36.6 | 36.6 | 1.00 (1.00) | 1.00 (1.00) | 60.0 | 72.6 | 1.11 | 0.00 |
| ISIS-1, mid/night/high_sun, clutter on | 57 | 56 | 41.1 | 98.4 | -33.6 | 11.9 | 8.9 | 0.50 (0.68) | 0.21 (0.45) | 26.5 | 11.7 | 0.33 | 0.02 |
| ISIS-1, mid/night/low_sun, clutter on | 1 | 1 | 76.7 | 76.7 | -76.7 | 35.5 | 35.5 | 1.00 (1.00) | 1.00 (1.00) | 115.1 | 98.5 | 1.52 | 0.00 |

The truth cap's hmF2 is pinned 30 km under the lowest scaled height, not IRI's, in 363 of 400 ISIS-1 runs; the hmF2 errors against IRI's own value would differ by that.

### foF2: the cusp fit and the ground echo against the truth

| Cusp rms band (km) | Runs | cusp error, median abs (%) | q90 (%) | ground error, median abs (%) | q90 (%) | runs with a ground foF2 |
|---|---|---|---|---|---|---|
| 1 to 2 | 1 | 0.01 | 0.01 | 2.12 | 2.12 | 1 |
| 2 to 4 | 5 | 0.18 | 4.63 | 3.97 | 4.77 | 5 |
| >= 4 | 24 | 3.00 | 12.02 | 3.28 | 16.73 | 24 |

### Sensitivity to the settings (from the stored inputs, no chain run)

| Set | Setting | Runs | hmF2 error, median abs (km) | NmF2 error, median abs (%) | hmF2 within 1 (2) sigma | median hmF2 sigma (km) |
|---|---|---|---|---|---|---|
| chapman_on | n_fit=6 | 30 | 3.2 | 2.3 | 0.73 (0.97) | 38.9 |
| chapman_on | n_fit=8 | 30 | 4.7 | 1.3 | 0.80 (0.90) | 38.7 |
| chapman_on | n_fit=12 | 30 | 4.8 | 1.0 | 0.80 (0.87) | 38.8 |
| chapman_on | n_fit=16 | 30 | 4.8 | 1.1 | 0.80 (0.87) | 38.6 |
| chapman_on | n_fit=24 | 30 | 4.8 | 1.2 | 0.80 (0.90) | 38.6 |
| chapman_on | model=chapman | 30 | 4.8 | 1.0 | 0.80 (0.87) | 38.8 |
| chapman_on | model=parabolic | 30 | 146.3 | 21.3 | 0.20 (0.40) | 60.9 |
| chapman_on | fo_source=cusp | 30 | 4.8 | 1.0 | 0.80 (0.87) | 38.8 |
| chapman_on | fo_source=ground | 30 | 3.0 | 0.5 | 0.77 (0.87) | 38.5 |
| chapman_on | spread_weight=0.0 | 30 | 4.8 | 1.0 | 0.33 (0.53) | 3.1 |
| chapman_on | spread_weight=0.1 | 30 | 4.8 | 1.0 | 0.57 (0.70) | 8.8 |
| chapman_on | spread_weight=0.25 | 30 | 4.8 | 1.0 | 0.67 (0.73) | 11.3 |
| chapman_on | spread_weight=1.0 | 30 | 4.8 | 1.0 | 0.80 (0.87) | 38.8 |
| chapman_on | spread_n_fit=4 | 30 | 4.8 | 1.0 | 0.73 (0.83) | 19.5 |
| chapman_on | spread_n_fit=6 | 30 | 4.8 | 1.0 | 0.80 (0.87) | 38.8 |
| chapman_on | spread_n_fit=8 | 30 | 4.8 | 1.0 | 0.77 (0.97) | 44.5 |
| isis1_on | n_fit=6 | 392 | 54.6 | 15.7 | 0.45 (0.66) | 37.1 |
| isis1_on | n_fit=8 | 392 | 55.5 | 16.1 | 0.41 (0.65) | 36.0 |
| isis1_on | n_fit=12 | 392 | 57.3 | 18.6 | 0.41 (0.62) | 33.8 |
| isis1_on | n_fit=16 | 392 | 64.6 | 20.2 | 0.32 (0.57) | 31.4 |
| isis1_on | n_fit=24 | 392 | 86.3 | 28.9 | 0.30 (0.51) | 31.4 |
| isis1_on | model=chapman | 392 | 57.3 | 18.6 | 0.41 (0.62) | 33.8 |
| isis1_on | model=parabolic | 392 | 159.1 | 24.7 | 0.31 (0.59) | 82.5 |
| isis1_on | fo_source=cusp | 392 | 57.3 | 18.6 | 0.41 (0.62) | 33.8 |
| isis1_on | fo_source=ground | 392 | 56.2 | 17.9 | 0.41 (0.62) | 34.6 |
| isis1_on | spread_weight=0.0 | 392 | 57.3 | 18.6 | 0.16 (0.27) | 10.5 |
| isis1_on | spread_weight=0.1 | 392 | 57.3 | 18.6 | 0.16 (0.28) | 12.4 |
| isis1_on | spread_weight=0.25 | 392 | 57.3 | 18.6 | 0.20 (0.36) | 15.5 |
| isis1_on | spread_weight=1.0 | 392 | 57.3 | 18.6 | 0.41 (0.62) | 33.8 |
| isis1_on | spread_n_fit=4 | 392 | 57.3 | 18.6 | 0.30 (0.48) | 22.9 |
| isis1_on | spread_n_fit=6 | 392 | 57.3 | 18.6 | 0.41 (0.62) | 33.8 |
| isis1_on | spread_n_fit=8 | 392 | 57.3 | 18.6 | 0.52 (0.71) | 49.9 |

---

Run 2026-12-07T01:17:35+00:00.  Provenance is in `manifest.json` next to this file.  Rerunning `tss study wp6_peak` from the same commit and the same configuration reproduces it.
