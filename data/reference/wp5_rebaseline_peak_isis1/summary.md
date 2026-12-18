# wp6_peak

WP6 Phase 2: NmF2, hmF2 and the topside scale height from the retrieved profile and the cusp fit, against truth

Status: **implemented**.  Work packages: WP6.  Claims: C2.  Requirements: SCI-01, SCI-02, SCI-05, SCI-07.

430 chain runs (0 failed), 11.5 min wall on 18 workers; uncertainty switch on at the installed calibration, peak switch on.  Errors are estimate less truth; `abs` is the median of the absolute errors.

### The exit criterion

* Chapman, clutter on, 30 runs: hmF2 median 6.5 km (met, target 20 km); NmF2 median 2.0 % (met, target 15 %).

### Chapman profiles, clutter on

| Cell | Runs | Estimated | hmF2 error, median abs (km) | q90 (km) | hmF2, signed median (km) | NmF2 error, median abs (%) | NmF2, signed median (%) | hmF2 within 1 (2) sigma | NmF2 within 1 (2) sigma | median hmF2 sigma (km) | gap, median (km) | gap, scale heights | ground source share |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| eq_evening_max, clutter on | 5 | 5 | 123.5 | 141.8 | -123.5 | 21.2 | 21.2 | 0.00 (0.40) | 0.00 (0.00) | 59.3 | 0.0 | 0.30 | 0.00 |
| high_night, clutter on | 5 | 5 | 6.9 | 104.7 | 6.8 | 3.8 | -3.7 | 0.80 (0.80) | 0.80 (0.80) | 108.1 | 28.2 | 0.20 | 0.00 |
| mid_day_max, clutter on | 5 | 5 | 0.9 | 25.7 | 0.3 | 0.1 | -0.0 | 0.80 (0.80) | 0.80 (0.80) | 12.9 | 7.5 | 0.06 | 0.00 |
| mid_day_min, clutter on | 5 | 5 | 1.9 | 3.1 | 1.9 | 0.4 | -0.4 | 1.00 (1.00) | 1.00 (1.00) | 9.9 | 2.6 | 0.02 | 0.00 |
| mid_night_min, clutter on | 5 | 5 | 6.2 | 60.8 | -6.2 | 1.4 | 1.4 | 1.00 (1.00) | 0.80 (1.00) | 188.5 | 50.2 | 0.37 | 0.00 |
| smoke, clutter on | 5 | 5 | 5.2 | 12.0 | -5.2 | 0.7 | 0.7 | 1.00 (1.00) | 1.00 (1.00) | 22.1 | 22.7 | 0.25 | 0.00 |
| all six, clutter on | 30 | 30 | 6.5 | 123.6 | -4.7 | 2.0 | 0.8 | 0.77 (0.83) | 0.73 (0.77) | 42.4 | 6.7 | 0.23 | 0.00 |
| all but mid_night_min, clutter on | 25 | 25 | 6.8 | 124.3 | -0.0 | 3.1 | -0.0 | 0.72 (0.80) | 0.72 (0.72) | 22.1 | 4.5 | 0.20 | 0.00 |

### ISIS-1 development sample (truth peak: IRI's, in the Chapman cap)

| Cell | Runs | Estimated | hmF2 error, median abs (km) | q90 (km) | hmF2, signed median (km) | NmF2 error, median abs (%) | NmF2, signed median (%) | hmF2 within 1 (2) sigma | NmF2 within 1 (2) sigma | median hmF2 sigma (km) | gap, median (km) | gap, scale heights | ground source share |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| ISIS-1, clutter on | 400 | 385 | 57.1 | 203.3 | -48.9 | 17.1 | 12.3 | 0.37 (0.61) | 0.19 (0.37) | 33.3 | 4.2 | 0.38 | 0.09 |
| ISIS-1, f_N 0-1.5 MHz, clutter on | 115 | 112 | 40.5 | 141.9 | -35.7 | 17.0 | 10.1 | 0.47 (0.73) | 0.19 (0.42) | 34.2 | 7.2 | 0.39 | 0.04 |
| ISIS-1, f_N 1.5-2.5 MHz, clutter on | 138 | 130 | 57.3 | 156.5 | -45.3 | 16.9 | 10.3 | 0.36 (0.60) | 0.14 (0.32) | 36.6 | 5.2 | 0.36 | 0.04 |
| ISIS-1, f_N 2.5-4 MHz, clutter on | 88 | 84 | 54.5 | 220.0 | -46.0 | 12.5 | 9.2 | 0.33 (0.60) | 0.19 (0.38) | 28.5 | 6.0 | 0.35 | 0.11 |
| ISIS-1, f_N >= 4 MHz, clutter on | 59 | 59 | 156.0 | 246.0 | -156.0 | 46.3 | 46.3 | 0.24 (0.39) | 0.29 (0.36) | 33.1 | 0.0 | 0.47 | 0.24 |
| ISIS-1, high/day/high_sun, clutter on | 31 | 30 | 58.8 | 149.8 | -58.8 | 21.4 | 15.5 | 0.30 (0.77) | 0.23 (0.40) | 54.5 | 20.1 | 0.47 | 0.00 |
| ISIS-1, high/day/low_sun, clutter on | 3 | 3 | 19.6 | 76.0 | -19.6 | 17.4 | -7.9 | 1.00 (1.00) | 0.33 (0.67) | 104.6 | 146.9 | 1.00 | 0.00 |
| ISIS-1, high/night/high_sun, clutter on | 36 | 34 | 50.5 | 134.5 | -40.0 | 21.3 | 19.4 | 0.59 (0.82) | 0.18 (0.44) | 63.5 | 36.3 | 0.42 | 0.03 |
| ISIS-1, high/night/low_sun, clutter on | 2 | 2 | 76.9 | 110.1 | -76.9 | 46.6 | 46.6 | 0.50 (1.00) | 0.00 (1.00) | 106.7 | 55.2 | 0.65 | 0.00 |
| ISIS-1, low/day/high_sun, clutter on | 106 | 103 | 124.8 | 243.0 | -118.8 | 46.3 | 25.7 | 0.26 (0.44) | 0.17 (0.23) | 30.5 | 0.0 | 0.46 | 0.19 |
| ISIS-1, low/night/high_sun, clutter on | 83 | 80 | 38.2 | 140.5 | -31.7 | 10.1 | 7.9 | 0.42 (0.66) | 0.24 (0.46) | 29.9 | 6.3 | 0.27 | 0.06 |
| ISIS-1, mid/day/high_sun, clutter on | 80 | 76 | 60.9 | 200.0 | -49.0 | 19.3 | 10.5 | 0.25 (0.50) | 0.13 (0.25) | 26.4 | 0.2 | 0.36 | 0.09 |
| ISIS-1, mid/day/low_sun, clutter on | 1 | 1 | 27.2 | 27.2 | -27.2 | 26.7 | 26.7 | 1.00 (1.00) | 1.00 (1.00) | 56.0 | 65.8 | 1.02 | 0.00 |
| ISIS-1, mid/night/high_sun, clutter on | 57 | 55 | 41.4 | 88.3 | -27.2 | 11.0 | 6.5 | 0.49 (0.71) | 0.16 (0.51) | 30.3 | 7.0 | 0.31 | 0.00 |
| ISIS-1, mid/night/low_sun, clutter on | 1 | 1 | 61.5 | 61.5 | -61.5 | 25.4 | 25.4 | 1.00 (1.00) | 1.00 (1.00) | 104.7 | 96.1 | 1.42 | 0.00 |

The truth cap's hmF2 is pinned 30 km under the lowest scaled height, not IRI's, in 363 of 400 ISIS-1 runs; the hmF2 errors against IRI's own value would differ by that.

### foF2: the cusp fit and the ground echo against the truth

| Cusp rms band (km) | Runs | cusp error, median abs (%) | q90 (%) | ground error, median abs (%) | q90 (%) | runs with a ground foF2 |
|---|---|---|---|---|---|---|
| 1 to 2 | 1 | 0.01 | 0.01 | 2.12 | 2.12 | 1 |
| 2 to 4 | 5 | 0.18 | 4.63 | 3.97 | 4.77 | 5 |
| >= 4 | 24 | 3.25 | 12.02 | 3.28 | 16.73 | 24 |

### Sensitivity to the settings (from the stored inputs, no chain run)

| Set | Setting | Runs | hmF2 error, median abs (km) | NmF2 error, median abs (%) | hmF2 within 1 (2) sigma | median hmF2 sigma (km) |
|---|---|---|---|---|---|---|
| chapman_on | n_fit=6 | 30 | 4.0 | 2.5 | 0.73 (0.93) | 47.4 |
| chapman_on | n_fit=8 | 30 | 4.7 | 1.1 | 0.77 (0.87) | 44.2 |
| chapman_on | n_fit=12 | 30 | 6.5 | 2.0 | 0.77 (0.83) | 42.4 |
| chapman_on | n_fit=16 | 30 | 6.8 | 1.9 | 0.77 (0.83) | 42.3 |
| chapman_on | n_fit=24 | 30 | 6.8 | 1.9 | 0.77 (0.87) | 42.3 |
| chapman_on | model=chapman | 30 | 6.5 | 2.0 | 0.77 (0.83) | 42.4 |
| chapman_on | model=parabolic | 30 | 154.2 | 21.2 | 0.20 (0.43) | 68.0 |
| chapman_on | fo_source=cusp | 30 | 6.5 | 2.0 | 0.77 (0.83) | 42.4 |
| chapman_on | fo_source=ground | 30 | 4.7 | 0.9 | 0.77 (0.83) | 37.1 |
| chapman_on | spread_weight=0.0 | 30 | 6.5 | 2.0 | 0.33 (0.47) | 3.5 |
| chapman_on | spread_weight=0.1 | 30 | 6.5 | 2.0 | 0.53 (0.70) | 9.8 |
| chapman_on | spread_weight=0.25 | 30 | 6.5 | 2.0 | 0.60 (0.73) | 14.0 |
| chapman_on | spread_weight=1.0 | 30 | 6.5 | 2.0 | 0.77 (0.83) | 42.4 |
| chapman_on | spread_n_fit=4 | 30 | 6.5 | 2.0 | 0.70 (0.83) | 16.2 |
| chapman_on | spread_n_fit=6 | 30 | 6.5 | 2.0 | 0.77 (0.83) | 42.4 |
| chapman_on | spread_n_fit=8 | 30 | 6.5 | 2.0 | 0.77 (0.97) | 49.2 |
| isis1_on | n_fit=6 | 386 | 49.2 | 14.0 | 0.44 (0.67) | 35.2 |
| isis1_on | n_fit=8 | 386 | 53.7 | 14.6 | 0.42 (0.66) | 34.9 |
| isis1_on | n_fit=12 | 386 | 57.3 | 17.1 | 0.37 (0.61) | 33.5 |
| isis1_on | n_fit=16 | 386 | 62.3 | 19.0 | 0.29 (0.53) | 31.7 |
| isis1_on | n_fit=24 | 386 | 78.3 | 25.0 | 0.27 (0.50) | 29.0 |
| isis1_on | model=chapman | 386 | 57.3 | 17.1 | 0.37 (0.61) | 33.5 |
| isis1_on | model=parabolic | 386 | 146.8 | 21.6 | 0.26 (0.56) | 74.7 |
| isis1_on | fo_source=cusp | 386 | 57.3 | 17.1 | 0.37 (0.61) | 33.5 |
| isis1_on | fo_source=ground | 386 | 55.9 | 17.0 | 0.38 (0.59) | 32.7 |
| isis1_on | spread_weight=0.0 | 386 | 57.3 | 17.1 | 0.15 (0.28) | 11.5 |
| isis1_on | spread_weight=0.1 | 386 | 57.3 | 17.1 | 0.17 (0.30) | 12.8 |
| isis1_on | spread_weight=0.25 | 386 | 57.3 | 17.1 | 0.19 (0.37) | 16.4 |
| isis1_on | spread_weight=1.0 | 386 | 57.3 | 17.1 | 0.37 (0.61) | 33.5 |
| isis1_on | spread_n_fit=4 | 386 | 57.3 | 17.1 | 0.29 (0.48) | 23.9 |
| isis1_on | spread_n_fit=6 | 386 | 57.3 | 17.1 | 0.37 (0.61) | 33.5 |
| isis1_on | spread_n_fit=8 | 386 | 57.3 | 17.1 | 0.45 (0.70) | 46.3 |

---

Run 2026-12-17T06:47:00+00:00.  Provenance is in `manifest.json` next to this file.  Rerunning `tss study wp6_peak` from the same commit and the same configuration reproduces it.
