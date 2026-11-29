# wp5_route_one

Route one at signal level: C3 scenes with noise, fading, oscillator, leakage and halo

Status: **implemented**.  Work packages: WP5.  Claims: C3.  Requirements: SCI-15, INS-15, INS-26.

# wp5_route_one: route one at signal level

351 rows; seeds per case 100.  Definitions in the module `tss.studies.wp5_route_one`; every row in `wp5_route_one_echoes.csv.gz`.

## Noise-free scenes

| group | estimator | scenes | formed | within 1 m/s | max abs error m/s | classed extended |
|---|---|---|---|---|---|---|
| A_untilted | pinned | 56 | 56 | 56 | 0.06 | 0 |
| A_untilted | joint | 56 | 56 | 56 | 0.05 | 0 |
| A_untilted | joint_fading | 56 | 56 | 56 | 0.03 | 0 |
| B_tilted | pinned | 32 | 32 | 0 | 132.64 | 0 |
| B_tilted | joint | 32 | 32 | 0 | 132.64 | 0 |
| B_tilted | joint_fading | 32 | 32 | 0 | 132.65 | 0 |
| B_tilted | pinned: error / predicted bias 0.998 to 1.000 | | | | | |
| B_tilted | joint: error / predicted bias 0.997 to 1.000 | | | | | |
| B_tilted | joint_fading: error / predicted bias 0.997 to 1.000 | | | | | |
| C_extended | pinned | 12 | 0 | 0 | - | 12 |
| C_extended | joint | 12 | 0 | 0 | - | 12 |
| C_extended | joint_fading | 12 | 0 | 0 | - | 12 |
| D_length | pinned | 7 | 3 | 3 | 0.02 | 4 |
| D_length | joint | 7 | 3 | 2 | 1.10 | 4 |
| D_length | joint_fading | 7 | 3 | 3 | 0.15 | 4 |
| S_sheet | pinned | 8 | 0 | 0 | - | 8 |
| S_sheet | joint | 8 | 0 | 0 | - | 8 |
| S_sheet | joint_fading | 8 | 0 | 0 | - | 8 |
| E_budget | pinned | 2 | 2 | 2 | 0.00 | 0 |
| E_budget | joint | 2 | 2 | 2 | 0.00 | 0 |
| E_budget | joint_fading | 2 | 2 | 2 | 0.00 | 0 |

---

Run 2026-11-28T17:30:26+00:00.  Provenance is in `manifest.json` next to this file.  Rerunning `tss study wp5_route_one` from the same commit and the same configuration reproduces it.
