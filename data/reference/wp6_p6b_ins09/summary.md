# wp5_ins09

WP5 P5 exit: Doppler range bias left under 0 to 5 degrees of layer tilt, and the pairing check

Status: **implemented**.  Work packages: WP5.  Claims: C3.  Requirements: INS-09.

# wp5_ins09: the ionogram-mode part of INS-09 under layer tilt

6 Chapman profiles x 5 seeds x 6 tilts, clutter on; 18 workers, 7.7 min.

| Set | samples | within one cell | measured | measured within one cell |
|---|---|---|---|---|
| all | 2905 | 0.995 | 2810 | 0.754 |
| tilt 0.0 deg | 491 | 1.000 | 491 | 1.000 |
| tilt 1.0 deg | 487 | 1.000 | 463 | 0.728 |
| tilt 2.0 deg | 480 | 1.000 | 464 | 0.728 |
| tilt 3.0 deg | 487 | 1.000 | 466 | 0.717 |
| tilt 4.0 deg | 483 | 1.000 | 467 | 0.679 |
| tilt 5.0 deg | 477 | 0.969 | 459 | 0.660 |
| 0-3 MHz | 630 | 1.000 | 630 | 0.925 |
| 3-6 MHz | 1024 | 1.000 | 960 | 0.643 |
| 6-8.4 MHz | 523 | 1.000 | 519 | 0.763 |
| 8.4-21 MHz | 728 | 0.979 | 701 | 0.748 |
| mid_day_max, 5 deg | 140 | 0.893 | 140 | 0.650 |
| mid_day_min, 5 deg | 133 | 1.000 | 125 | 0.600 |
| mid_night_min, 5 deg | 31 | 1.000 | 30 | 0.900 |
| eq_evening_max, 5 deg | 36 | 1.000 | 30 | 0.833 |
| high_night, 5 deg | 55 | 1.000 | 55 | 0.891 |
| smoke, 5 deg | 82 | 1.000 | 79 | 0.456 |

One cell is reached at: 41.7 MHz at 1.0 deg, 20.8 MHz at 2.0 deg, 13.9 MHz at 3.0 deg, 10.4 MHz at 4.0 deg, 8.3 MHz at 5.0 deg.

Median of the measured shift over the predicted one: 0.98.

Control, two level runs with different noise: 0.505 of 463 columns agree within one cell.

Pairing: of 8 paired samples over one cell 1.00 are flagged; of 1986 within one cell 0.27 are.  Median of the half difference over the predicted bias: 0.91.

---

Run 2026-12-25T07:10:20+00:00.  Provenance is in `manifest.json` next to this file.  Rerunning `tss study wp5_ins09` from the same commit and the same configuration reproduces it.
