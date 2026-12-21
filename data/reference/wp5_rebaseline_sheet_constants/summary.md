# wp5_sheet

WP5 P4 B3: the field-aligned branch of the drift tier: false accepts, noise, fading, field model error and the rotation about B

Status: **implemented**.  Work packages: WP5.  Claims: C3.  Requirements: SCI-15.

# wp5_sheet: the field-aligned branch at signal level

14482 rows; seeds per robust case 16.  Definitions in the module `tss.studies.wp5_sheet`; every row in `wp5_sheet_rows.csv.gz`.

## Noise free (free space)

* accepted: 93 of 147 sheets;
* phi given: largest error 13.22 m/s;
* phi assumed zero: largest difference from the closed form 7.33 m/s where the error is under 100 m/s.

## False accepts: echoes route one declined, against every branch configuration

| echo | level | accepted of runs | configurations with any accept |
|---|---|---|---|
| halo_K0 | link | 0/180 | none |
| halo_K0 | none | 0/180 | none |
| halo_K10 | link | 0/180 | none |
| halo_K10 | none | 0/180 | none |
| halo_K3 | link | 0/180 | none |
| halo_K3 | none | 0/180 | none |
| plate | link | 0/216 | none |
| plate | none | 0/216 | none |

## With noise and fading (dip 10, heading 0, phi 5 shown)

| treatment | level | tau_c s | igrf d(psi), d(dip) | accepted | wide band | bias m/s | spread m/s | read as compact |
|---|---|---|---|---|---|---|---|---|
| assume | 10.0 | none | 0, 0 | 2/16 | 4/16 | 10.66 | 6.81 | 1 |
| assume | 10.0 | 0.1 | 0, 0 | 1/16 | 1/16 | 19.08 | 0.00 | 0 |
| assume | 10.0 | 0.5 | 0, 0 | 1/16 | 1/16 | 13.57 | 0.00 | 3 |
| assume | 10.0 | 1.0 | 0, 0 | 3/16 | 3/16 | 4.53 | 1.36 | 1 |
| assume | 15.0 | none | 0, 0 | 5/16 | 8/16 | 4.95 | 2.20 | 0 |
| assume | 15.0 | 0.1 | 0, 0 | 0/16 | 1/16 | - | - | 2 |
| assume | 15.0 | 0.5 | 0, 0 | 0/16 | 2/16 | - | - | 2 |
| assume | 15.0 | 1.0 | 0, 0 | 2/16 | 5/16 | -1.84 | 4.26 | 0 |
| assume | 20.0 | none | 0, 0 | 10/16 | 15/16 | 4.63 | 0.40 | 0 |
| assume | 20.0 | 0.1 | 0, 0 | 0/16 | 2/16 | - | - | 1 |
| assume | 20.0 | 0.5 | 0, 0 | 2/16 | 5/16 | 9.30 | 1.08 | 0 |
| assume | 20.0 | 1.0 | 0, 0 | 0/16 | 4/16 | - | - | 0 |
| assume | link | none | 0, 0 | 1/16 | 1/16 | 15.68 | 0.00 | 0 |
| assume | link | 0.1 | 0, 0 | 1/16 | 1/16 | -14.87 | 0.00 | 0 |
| assume | link | 0.5 | 0, 0 | 0/16 | 1/16 | - | - | 0 |
| assume | link | 1.0 | 0, 0 | 1/16 | 1/16 | 6.48 | 0.00 | 2 |
| given | 10.0 | none | 0, 0 | 2/16 | 4/16 | 5.61 | 6.80 | 1 |
| given | 10.0 | 0.1 | 0, 0 | 1/16 | 1/16 | 14.15 | 0.00 | 0 |
| given | 10.0 | 0.5 | 0, 0 | 1/16 | 1/16 | 8.67 | 0.00 | 3 |
| given | 10.0 | 1.0 | 0, 0 | 3/16 | 3/16 | -0.47 | 1.31 | 1 |
| given | 15.0 | none | 0, 0 | 5/16 | 8/16 | -0.03 | 2.16 | 0 |
| given | 15.0 | 0.1 | 0, 0 | 0/16 | 1/16 | - | - | 2 |
| given | 15.0 | 0.5 | 0, 0 | 0/16 | 2/16 | - | - | 2 |
| given | 15.0 | 1.0 | 0, 0 | 2/16 | 5/16 | -6.85 | 4.15 | 0 |
| given | 20.0 | none | 0, 0 | 10/16 | 15/16 | -0.34 | 0.41 | 0 |
| given | 20.0 | 0.1 | 0, 0 | 0/16 | 2/16 | - | - | 1 |
| given | 20.0 | 0.5 | 0, 0 | 2/16 | 5/16 | 4.31 | 1.05 | 0 |
| given | 20.0 | 1.0 | 0, 0 | 0/16 | 4/16 | - | - | 0 |
| given | link | none | 0, 0 | 1/16 | 1/16 | 10.79 | 0.00 | 0 |
| given | link | 0.1 | 0, 0 | 1/16 | 1/16 | -19.83 | 0.00 | 0 |
| given | link | 0.5 | 0, 0 | 0/16 | 1/16 | - | - | 0 |
| given | link | 1.0 | 0, 0 | 1/16 | 1/16 | 1.43 | 0.00 | 2 |
| igrf | link | none | -0.5, 0 | 1/16 | 1/16 | 4.96 | 0.00 | 0 |
| igrf | link | none | -1, 0 | 1/16 | 1/16 | -0.96 | 0.00 | 0 |
| igrf | link | none | -2, 0 | 1/16 | 1/16 | -13.08 | 0.00 | 0 |
| igrf | link | none | 0, -1 | 1/16 | 1/16 | -119.91 | 0.00 | 0 |
| igrf | link | none | 0, -2 | 1/16 | 1/16 | -250.93 | 0.00 | 0 |
| igrf | link | none | 0, 1 | 1/16 | 1/16 | 141.13 | 0.00 | 0 |
| igrf | link | none | 0, 2 | 1/16 | 1/16 | 234.69 | 0.00 | 0 |
| igrf | link | none | 0.5, 0 | 1/16 | 1/16 | 16.53 | 0.00 | 0 |
| igrf | link | none | 1, 0 | 1/16 | 1/16 | 22.16 | 0.00 | 0 |
| igrf | link | none | 2, 0 | 1/16 | 1/16 | 33.15 | 0.00 | 0 |
| igrf | link | 0.1 | -0.5, 0 | 1/16 | 1/16 | -25.66 | 0.00 | 0 |
| igrf | link | 0.1 | -1, 0 | 1/16 | 1/16 | -31.59 | 0.00 | 0 |
| igrf | link | 0.1 | -2, 0 | 1/16 | 1/16 | -43.73 | 0.00 | 0 |
| igrf | link | 0.1 | 0, -1 | 1/16 | 1/16 | -150.35 | 0.00 | 0 |
| igrf | link | 0.1 | 0, -2 | 1/16 | 1/16 | -267.02 | 0.00 | 0 |
| igrf | link | 0.1 | 0, 1 | 1/16 | 1/16 | 89.29 | 0.00 | 0 |
| igrf | link | 0.1 | 0, 2 | 1/16 | 1/16 | 204.28 | 0.00 | 0 |
| igrf | link | 0.1 | 0.5, 0 | 1/16 | 1/16 | -14.10 | 0.00 | 0 |
| igrf | link | 0.1 | 1, 0 | 1/16 | 1/16 | -8.47 | 0.00 | 0 |
| igrf | link | 0.1 | 2, 0 | 1/16 | 1/16 | 2.51 | 0.00 | 0 |
| igrf | link | 0.5 | -0.5, 0 | 0/16 | 1/16 | - | - | 0 |
| igrf | link | 0.5 | -1, 0 | 0/16 | 1/16 | - | - | 0 |
| igrf | link | 0.5 | -2, 0 | 0/16 | 1/16 | - | - | 0 |
| igrf | link | 0.5 | 0, -1 | 0/16 | 1/16 | - | - | 0 |
| igrf | link | 0.5 | 0, -2 | 0/16 | 1/16 | - | - | 0 |
| igrf | link | 0.5 | 0, 1 | 0/16 | 1/16 | - | - | 0 |
| igrf | link | 0.5 | 0, 2 | 0/16 | 1/16 | - | - | 0 |
| igrf | link | 0.5 | 0.5, 0 | 0/16 | 1/16 | - | - | 0 |
| igrf | link | 0.5 | 1, 0 | 0/16 | 1/16 | - | - | 0 |
| igrf | link | 0.5 | 2, 0 | 0/16 | 1/16 | - | - | 0 |
| igrf | link | 1.0 | -0.5, 0 | 1/16 | 1/16 | -4.41 | 0.00 | 2 |
| igrf | link | 1.0 | -1, 0 | 1/16 | 1/16 | -10.34 | 0.00 | 2 |
| igrf | link | 1.0 | -2, 0 | 1/16 | 1/16 | -22.50 | 0.00 | 2 |
| igrf | link | 1.0 | 0, -1 | 1/16 | 1/16 | -128.81 | 0.00 | 2 |
| igrf | link | 1.0 | 0, -2 | 1/16 | 1/16 | -259.41 | 0.00 | 2 |
| igrf | link | 1.0 | 0, 1 | 1/16 | 1/16 | 131.25 | 0.00 | 2 |
| igrf | link | 1.0 | 0, 2 | 1/16 | 1/16 | 260.63 | 0.00 | 2 |
| igrf | link | 1.0 | 0.5, 0 | 1/16 | 1/16 | 7.16 | 0.00 | 2 |
| igrf | link | 1.0 | 1, 0 | 1/16 | 1/16 | 12.78 | 0.00 | 2 |
| igrf | link | 1.0 | 2, 0 | 1/16 | 1/16 | 23.73 | 0.00 | 2 |

## The heading window and the angle accuracy (closed form)

| dip | limit | phi_max on the meridian, deg | window for phi = 10, 30, 50 deg | phi accuracy at 5 deg and 15 deg off the meridian (phi = 5 deg), deg |
|---|---|---|---|---|
| 0 | goal | inf | 2.1, 0.7, 0.4 | 4.34, 1.46 |
| 0 | threshold | inf | 4.3, 1.5, 0.9 | 8.68, 2.92 |
| 10 | goal | 15.8 | 1.3, 0.0, 0.0 | 5.25, 1.55 |
| 10 | threshold | 22.4 | 3.4, 0.0, 0.0 | 10.51, 3.10 |
| 30 | goal | 9.3 | 0.0, 0.0, 0.0 | 8.68, 1.75 |
| 30 | threshold | 13.2 | 1.8, 0.0, 0.0 | 17.37, 3.49 |

## Share of the reference orbit inside the window (IGRF via ppigrf, 1800 points, 600 km, inclination 97.4 degrees; median heading off the magnetic meridian 15.4 deg, 90th percentile 56.0 deg)

| phi of the sheets | limit | share of the orbit |
|---|---|---|
| 5 deg | goal | 11.6% |
| 5 deg | threshold | 26.9% |
| 10 deg | goal | 1.1% |
| 10 deg | threshold | 7.7% |

---

Run 2026-12-21T07:13:22+00:00.  Provenance is in `manifest.json` next to this file.  Rerunning `tss study wp5_sheet` from the same commit and the same configuration reproduces it.
