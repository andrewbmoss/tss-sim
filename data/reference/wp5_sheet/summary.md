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
| assume | 10.0 | none | 0, 0 | 2/16 | 4/16 | 10.67 | 6.81 | 1 |
| assume | 10.0 | 0.1 | 0, 0 | 0/16 | 2/16 | - | - | 0 |
| assume | 10.0 | 0.5 | 0, 0 | 3/16 | 3/16 | -2.04 | 10.50 | 0 |
| assume | 10.0 | 1.0 | 0, 0 | 3/16 | 5/16 | 4.87 | 1.50 | 0 |
| assume | 15.0 | none | 0, 0 | 5/16 | 8/16 | 4.96 | 2.19 | 0 |
| assume | 15.0 | 0.1 | 0, 0 | 1/16 | 2/16 | 49.53 | 0.00 | 0 |
| assume | 15.0 | 0.5 | 0, 0 | 0/16 | 4/16 | - | - | 1 |
| assume | 15.0 | 1.0 | 0, 0 | 3/16 | 8/16 | 9.41 | 8.08 | 0 |
| assume | 20.0 | none | 0, 0 | 10/16 | 15/16 | 4.63 | 0.40 | 0 |
| assume | 20.0 | 0.1 | 0, 0 | 1/16 | 1/16 | -1.46 | 0.00 | 1 |
| assume | 20.0 | 0.5 | 0, 0 | 1/16 | 4/16 | -11.01 | 0.00 | 0 |
| assume | 20.0 | 1.0 | 0, 0 | 0/16 | 3/16 | - | - | 0 |
| assume | link | none | 0, 0 | 1/16 | 1/16 | 15.68 | 0.00 | 0 |
| assume | link | 0.1 | 0, 0 | 1/16 | 1/16 | -13.70 | 0.00 | 2 |
| assume | link | 0.5 | 0, 0 | 0/16 | 0/16 | - | - | 2 |
| assume | link | 1.0 | 0, 0 | 2/16 | 3/16 | 4.09 | 4.72 | 0 |
| given | 10.0 | none | 0, 0 | 2/16 | 4/16 | 5.61 | 6.80 | 1 |
| given | 10.0 | 0.1 | 0, 0 | 0/16 | 2/16 | - | - | 0 |
| given | 10.0 | 0.5 | 0, 0 | 3/16 | 3/16 | -6.98 | 10.50 | 0 |
| given | 10.0 | 1.0 | 0, 0 | 3/16 | 5/16 | -0.18 | 1.43 | 0 |
| given | 15.0 | none | 0, 0 | 5/16 | 8/16 | -0.03 | 2.15 | 0 |
| given | 15.0 | 0.1 | 0, 0 | 1/16 | 2/16 | 44.53 | 0.00 | 0 |
| given | 15.0 | 0.5 | 0, 0 | 0/16 | 4/16 | - | - | 1 |
| given | 15.0 | 1.0 | 0, 0 | 3/16 | 8/16 | 4.44 | 8.12 | 0 |
| given | 20.0 | none | 0, 0 | 10/16 | 15/16 | -0.34 | 0.41 | 0 |
| given | 20.0 | 0.1 | 0, 0 | 1/16 | 1/16 | -6.56 | 0.00 | 1 |
| given | 20.0 | 0.5 | 0, 0 | 1/16 | 4/16 | -16.06 | 0.00 | 0 |
| given | 20.0 | 1.0 | 0, 0 | 0/16 | 3/16 | - | - | 0 |
| given | link | none | 0, 0 | 1/16 | 1/16 | 10.79 | 0.00 | 0 |
| given | link | 0.1 | 0, 0 | 1/16 | 1/16 | -18.68 | 0.00 | 2 |
| given | link | 0.5 | 0, 0 | 0/16 | 0/16 | - | - | 2 |
| given | link | 1.0 | 0, 0 | 2/16 | 3/16 | -0.94 | 4.72 | 0 |
| igrf | link | none | -0.5, 0 | 1/16 | 1/16 | 4.96 | 0.00 | 0 |
| igrf | link | none | -1, 0 | 1/16 | 1/16 | -0.96 | 0.00 | 0 |
| igrf | link | none | -2, 0 | 1/16 | 1/16 | -13.09 | 0.00 | 0 |
| igrf | link | none | 0, -1 | 1/16 | 1/16 | -119.91 | 0.00 | 0 |
| igrf | link | none | 0, -2 | 1/16 | 1/16 | -250.94 | 0.00 | 0 |
| igrf | link | none | 0, 1 | 1/16 | 1/16 | 141.12 | 0.00 | 0 |
| igrf | link | none | 0, 2 | 1/16 | 1/16 | 234.68 | 0.00 | 0 |
| igrf | link | none | 0.5, 0 | 1/16 | 1/16 | 16.52 | 0.00 | 0 |
| igrf | link | none | 1, 0 | 1/16 | 1/16 | 22.16 | 0.00 | 0 |
| igrf | link | none | 2, 0 | 1/16 | 1/16 | 33.14 | 0.00 | 0 |
| igrf | link | 0.1 | -0.5, 0 | 1/16 | 1/16 | -24.51 | 0.00 | 2 |
| igrf | link | 0.1 | -1, 0 | 1/16 | 1/16 | -30.44 | 0.00 | 2 |
| igrf | link | 0.1 | -2, 0 | 1/16 | 1/16 | -7.78 | 0.00 | 2 |
| igrf | link | 0.1 | 0, -1 | 1/16 | 1/16 | -92.86 | 0.00 | 2 |
| igrf | link | 0.1 | 0, -2 | 1/16 | 1/16 | -199.76 | 0.00 | 2 |
| igrf | link | 0.1 | 0, 1 | 1/16 | 1/16 | 70.59 | 0.00 | 2 |
| igrf | link | 0.1 | 0, 2 | 1/16 | 1/16 | 82.07 | 0.00 | 2 |
| igrf | link | 0.1 | 0.5, 0 | 1/16 | 1/16 | -12.95 | 0.00 | 2 |
| igrf | link | 0.1 | 1, 0 | 1/16 | 1/16 | -7.32 | 0.00 | 2 |
| igrf | link | 0.1 | 2, 0 | 1/16 | 1/16 | 3.65 | 0.00 | 2 |
| igrf | link | 0.5 | -0.5, 0 | 0/16 | 0/16 | - | - | 2 |
| igrf | link | 0.5 | -1, 0 | 0/16 | 0/16 | - | - | 2 |
| igrf | link | 0.5 | -2, 0 | 0/16 | 0/16 | - | - | 2 |
| igrf | link | 0.5 | 0, -1 | 0/16 | 0/16 | - | - | 2 |
| igrf | link | 0.5 | 0, -2 | 0/16 | 0/16 | - | - | 2 |
| igrf | link | 0.5 | 0, 1 | 0/16 | 0/16 | - | - | 2 |
| igrf | link | 0.5 | 0, 2 | 0/16 | 0/16 | - | - | 2 |
| igrf | link | 0.5 | 0.5, 0 | 0/16 | 0/16 | - | - | 2 |
| igrf | link | 0.5 | 1, 0 | 0/16 | 0/16 | - | - | 2 |
| igrf | link | 0.5 | 2, 0 | 0/16 | 0/16 | - | - | 2 |
| igrf | link | 1.0 | -0.5, 0 | 2/16 | 3/16 | -6.77 | 4.72 | 0 |
| igrf | link | 1.0 | -1, 0 | 2/16 | 3/16 | -12.70 | 4.72 | 0 |
| igrf | link | 1.0 | -2, 0 | 2/16 | 3/16 | -24.86 | 4.72 | 0 |
| igrf | link | 1.0 | 0, -1 | 2/16 | 3/16 | -131.24 | 4.71 | 0 |
| igrf | link | 1.0 | 0, -2 | 2/16 | 3/16 | -261.89 | 4.71 | 0 |
| igrf | link | 1.0 | 0, 1 | 2/16 | 3/16 | 128.95 | 4.72 | 0 |
| igrf | link | 1.0 | 0, 2 | 2/16 | 3/16 | 258.40 | 4.72 | 0 |
| igrf | link | 1.0 | 0.5, 0 | 2/16 | 3/16 | 4.79 | 4.72 | 0 |
| igrf | link | 1.0 | 1, 0 | 2/16 | 3/16 | 10.42 | 4.72 | 0 |
| igrf | link | 1.0 | 2, 0 | 2/16 | 3/16 | 21.37 | 4.72 | 0 |

## The heading window and the angle accuracy (closed form)

| dip | limit | phi_max on the meridian, deg | window for phi = 10, 30, 50 deg | phi accuracy at 5 deg and 15 deg off the meridian (phi = 5 deg), deg |
|---|---|---|---|---|
| 0 | goal | inf | 2.1, 0.7, 0.4 | 4.34, 1.46 |
| 0 | threshold | inf | 4.3, 1.5, 0.9 | 8.68, 2.92 |
| 10 | goal | 15.8 | 1.3, 0.0, 0.0 | 5.25, 1.55 |
| 10 | threshold | 22.4 | 3.4, 0.0, 0.0 | 10.51, 3.10 |
| 30 | goal | 9.3 | 0.0, 0.0, 0.0 | 8.68, 1.75 |
| 30 | threshold | 13.2 | 1.8, 0.0, 0.0 | 17.37, 3.49 |

## Share of the reference orbit inside the window (IGRF via ppigrf, 1800 points, 600 km, inclination 97.4 degrees; median heading off the magnetic meridian 15.5 deg, 90th percentile 55.9 deg)

| phi of the sheets | limit | share of the orbit |
|---|---|---|
| 5 deg | goal | 11.4% |
| 5 deg | threshold | 26.9% |
| 10 deg | goal | 1.1% |
| 10 deg | threshold | 7.6% |

---

Run 2026-12-02T08:13:04+00:00.  Provenance is in `manifest.json` next to this file.  Rerunning `tss study wp5_sheet` from the same commit and the same configuration reproduces it.
