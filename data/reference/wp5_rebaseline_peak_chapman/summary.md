# wp6_peak

WP6 Phase 2: NmF2, hmF2 and the topside scale height from the retrieved profile and the cusp fit, against truth

Status: **implemented**.  Work packages: WP6.  Claims: C2.  Requirements: SCI-01, SCI-02, SCI-05, SCI-07.

30 chain runs (0 failed), 0.8 min wall on 18 workers; uncertainty switch on at the installed calibration, peak switch on.  Errors are estimate less truth; `abs` is the median of the absolute errors.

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

---

Run 2026-12-17T06:29:26+00:00.  Provenance is in `manifest.json` next to this file.  Rerunning `tss study wp6_peak` from the same commit and the same configuration reproduces it.
