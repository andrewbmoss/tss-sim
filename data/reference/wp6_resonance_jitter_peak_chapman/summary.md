# wp6_peak

WP6 Phase 2: NmF2, hmF2 and the topside scale height from the retrieved profile and the cusp fit, against truth

Status: **implemented**.  Work packages: WP6.  Claims: C2.  Requirements: SCI-01, SCI-02, SCI-05, SCI-07.

30 chain runs (0 failed), 0.8 min wall on 18 workers; uncertainty switch on at the installed calibration, peak switch on.  Errors are estimate less truth; `abs` is the median of the absolute errors.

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

---

Run 2026-12-11T16:23:53+00:00.  Provenance is in `manifest.json` next to this file.  Rerunning `tss study wp6_peak` from the same commit and the same configuration reproduces it.
