# wp6_peak

WP6 Phase 2: NmF2, hmF2 and the topside scale height from the retrieved profile and the cusp fit, against truth

Status: **implemented**.  Work packages: WP6.  Claims: C2.  Requirements: SCI-01, SCI-02, SCI-05, SCI-07.

30 chain runs (0 failed), 0.9 min wall on 18 workers; uncertainty switch on at the installed calibration, peak switch on.  Errors are estimate less truth; `abs` is the median of the absolute errors.

### The exit criterion

* Chapman, clutter on, 30 runs: hmF2 median 3.2 km (met, target 20 km); NmF2 median 1.0 % (met, target 15 %).

### Chapman profiles, clutter on

| Cell | Runs | Estimated | hmF2 error, median abs (km) | q90 (km) | hmF2, signed median (km) | NmF2 error, median abs (%) | NmF2, signed median (%) | hmF2 within 1 (2) sigma | NmF2 within 1 (2) sigma | median hmF2 sigma (km) | gap, median (km) | gap, scale heights | ground source share |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| eq_evening_max, clutter on | 5 | 5 | 150.2 | 167.9 | -150.2 | 25.0 | 25.0 | 0.20 (0.80) | 0.00 (0.20) | 92.9 | 0.0 | 0.35 | 0.00 |
| high_night, clutter on | 5 | 5 | 1.5 | 121.0 | 1.2 | 1.1 | -1.0 | 0.80 (0.80) | 0.80 (0.80) | 192.3 | 30.7 | 0.27 | 0.00 |
| mid_day_max, clutter on | 5 | 5 | 3.1 | 28.2 | 2.7 | 0.5 | -0.4 | 0.80 (1.00) | 0.80 (0.80) | 21.5 | 22.7 | 0.17 | 0.00 |
| mid_day_min, clutter on | 5 | 5 | 1.4 | 2.7 | 1.4 | 0.2 | -0.2 | 1.00 (1.00) | 1.00 (1.00) | 11.4 | 4.6 | 0.04 | 0.00 |
| mid_night_min, clutter on | 5 | 5 | 4.0 | 38.7 | -4.0 | 1.2 | 1.2 | 1.00 (1.00) | 0.80 (1.00) | 196.1 | 51.5 | 0.37 | 0.00 |
| smoke, clutter on | 5 | 5 | 3.3 | 4.6 | 2.7 | 0.7 | -0.3 | 1.00 (1.00) | 1.00 (1.00) | 25.1 | 22.5 | 0.22 | 0.00 |
| all six, clutter on | 30 | 30 | 3.2 | 150.5 | 1.0 | 1.0 | -0.2 | 0.80 (0.93) | 0.73 (0.80) | 45.6 | 22.6 | 0.26 | 0.00 |
| all but mid_night_min, clutter on | 25 | 25 | 3.1 | 151.9 | 1.2 | 0.9 | -0.3 | 0.76 (0.92) | 0.72 (0.76) | 25.1 | 8.6 | 0.22 | 0.00 |

### foF2: the cusp fit and the ground echo against the truth

| Cusp rms band (km) | Runs | cusp error, median abs (%) | q90 (%) | ground error, median abs (%) | q90 (%) | runs with a ground foF2 |
|---|---|---|---|---|---|---|
| 1 to 2 | 1 | 0.01 | 0.01 | 2.12 | 2.12 | 1 |
| 2 to 4 | 5 | 0.14 | 4.52 | 3.97 | 4.77 | 5 |
| >= 4 | 24 | 1.39 | 8.69 | 3.28 | 16.73 | 24 |

### Sensitivity to the settings (from the stored inputs, no chain run)

| Set | Setting | Runs | hmF2 error, median abs (km) | NmF2 error, median abs (%) | hmF2 within 1 (2) sigma | median hmF2 sigma (km) |
|---|---|---|---|---|---|---|
| chapman_on | n_fit=6 | 30 | 2.2 | 0.8 | 0.80 (0.93) | 45.8 |
| chapman_on | n_fit=8 | 30 | 3.2 | 1.0 | 0.80 (0.93) | 45.6 |
| chapman_on | n_fit=12 | 30 | 3.8 | 1.2 | 0.80 (0.90) | 45.5 |
| chapman_on | n_fit=16 | 30 | 3.9 | 1.2 | 0.80 (0.93) | 45.4 |
| chapman_on | n_fit=24 | 30 | 4.1 | 1.2 | 0.80 (0.97) | 45.4 |
| chapman_on | model=chapman | 30 | 3.2 | 1.0 | 0.80 (0.93) | 45.6 |
| chapman_on | model=parabolic | 30 | 105.4 | 16.6 | 0.33 (0.87) | 53.7 |
| chapman_on | fo_source=cusp | 30 | 3.2 | 1.0 | 0.80 (0.93) | 45.6 |
| chapman_on | fo_source=ground | 30 | 1.9 | 0.6 | 0.80 (0.93) | 41.8 |
| chapman_on | spread_weight=0.0 | 30 | 3.2 | 1.0 | 0.57 (0.70) | 4.0 |
| chapman_on | spread_weight=0.1 | 30 | 3.2 | 1.0 | 0.67 (0.77) | 16.6 |
| chapman_on | spread_weight=0.25 | 30 | 3.2 | 1.0 | 0.70 (0.77) | 20.6 |
| chapman_on | spread_weight=1.0 | 30 | 3.2 | 1.0 | 0.80 (0.93) | 45.6 |
| chapman_on | spread_n_fit=4 | 30 | 3.2 | 1.0 | 0.77 (0.83) | 25.4 |
| chapman_on | spread_n_fit=6 | 30 | 3.2 | 1.0 | 0.80 (0.93) | 45.6 |
| chapman_on | spread_n_fit=8 | 30 | 3.2 | 1.0 | 0.80 (0.97) | 51.8 |

---

Run 2026-12-25T06:44:11+00:00.  Provenance is in `manifest.json` next to this file.  Rerunning `tss study wp6_peak` from the same commit and the same configuration reproduces it.
