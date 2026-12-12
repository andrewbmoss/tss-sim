# wp5_ins09

WP5 P5 exit: Doppler range bias left under 0 to 5 degrees of layer tilt, and the pairing check

Status: **implemented**.  Work packages: WP5.  Claims: C3.  Requirements: INS-09.

# wp5_ins09: the ionogram-mode part of INS-09 under layer tilt

6 Chapman profiles x 5 seeds x 6 tilts, clutter on; 18 workers, 7.4 min.

| Set | samples | within one cell | measured | measured within one cell |
|---|---|---|---|---|
| all | 2868 | 0.995 | 2754 | 0.760 |
| tilt 0.0 deg | 483 | 1.000 | 483 | 1.000 |
| tilt 1.0 deg | 484 | 1.000 | 454 | 0.733 |
| tilt 2.0 deg | 475 | 1.000 | 456 | 0.730 |
| tilt 3.0 deg | 471 | 1.000 | 449 | 0.735 |
| tilt 4.0 deg | 480 | 1.000 | 460 | 0.691 |
| tilt 5.0 deg | 475 | 0.968 | 452 | 0.657 |
| 0-3 MHz | 630 | 1.000 | 630 | 0.921 |
| 3-6 MHz | 986 | 1.000 | 904 | 0.646 |
| 6-8.4 MHz | 523 | 1.000 | 519 | 0.763 |
| 8.4-21 MHz | 729 | 0.979 | 701 | 0.762 |
| mid_day_max, 5 deg | 140 | 0.893 | 139 | 0.647 |
| mid_day_min, 5 deg | 134 | 1.000 | 125 | 0.608 |
| mid_night_min, 5 deg | 31 | 1.000 | 30 | 0.867 |
| eq_evening_max, 5 deg | 36 | 1.000 | 30 | 0.833 |
| high_night, 5 deg | 56 | 1.000 | 55 | 0.891 |
| smoke, 5 deg | 78 | 1.000 | 73 | 0.425 |

One cell is reached at: 41.7 MHz at 1.0 deg, 20.8 MHz at 2.0 deg, 13.9 MHz at 3.0 deg, 10.4 MHz at 4.0 deg, 8.3 MHz at 5.0 deg.

Median of the measured shift over the predicted one: 0.98.

Control, two level runs with different noise: 0.514 of 451 columns agree within one cell.

Pairing: of 7 paired samples over one cell 1.00 are flagged; of 1974 within one cell 0.27 are.  Median of the half difference over the predicted bias: 0.92.

---

Run 2026-12-12T17:17:33+00:00.  Provenance is in `manifest.json` next to this file.  Rerunning `tss study wp5_ins09` from the same commit and the same configuration reproduces it.
