# wp6_field_error

WP6 P3: the height bias of a retrieval given a perturbed field (IGRF error) and a dipole (the gross bound)

Status: **implemented**.  Work packages: WP6.  Claims: C2.  Requirements: SCI-05, SCI-07, SCI-18.

Magnitudes from Beggan (2022), Earth Planets Space 74:17, doi 10.1186/s40623-022-01572-y, Table 1: IGRF-13 residuals against ground repeat stations and observatories, 1980-2021: F 178 nT (one sigma, the standard deviation) and 432 nT (95.4 %), I 0.29 deg and 0.52 deg; the magnitude as a fraction of the IGRF surface field at the site, applied at every height; the inclination as a tilt in the plane of the field and the vertical.  Heights are the perturbed retrieval less the unperturbed one at equal plasma frequency (positive: too high), exact traces, true start.

### By latitude, one sigma (standard deviation): |height shift| over the six Chapman profiles (median / largest), m

| Latitude | Angle at 500 km | Magnitude error | Magnitude: median over levels | Magnitude: deepest level | Inclination: median over levels | Inclination: deepest level | Density, magnitude (median) | Density, inclination (median) |
|---|---|---|---|---|---|---|---|---|
| 0 | 63.4 deg | 0.56 % | 8.5 / 9.7 | 13.6 / 17.7 | 45.2 / 87.1 | 80.7 / 132.5 | 0.005 % | 0.040 % |
| 10 | 87.3 deg | 0.54 % | 0.0 / 0.0 | 0.0 / 0.1 | 13.2 / 14.4 | 23.3 / 29.1 | 0.000 % | 0.009 % |
| 20 | 69.0 deg | 0.49 % | 3.9 / 5.1 | 7.1 / 7.8 | 44.4 / 81.1 | 77.5 / 126.0 | 0.002 % | 0.039 % |
| 30 | 49.7 deg | 0.44 % | 14.3 / 15.9 | 21.7 / 30.4 | 58.6 / 113.2 | 105.8 / 170.1 | 0.009 % | 0.049 % |
| 40 | 35.5 deg | 0.39 % | 22.3 / 27.3 | 34.1 / 49.8 | 60.3 / 118.3 | 111.6 / 177.2 | 0.015 % | 0.050 % |
| 50 | 25.3 deg | 0.37 % | 26.7 / 34.9 | 44.3 / 63.1 | 54.7 / 109.4 | 102.0 / 162.0 | 0.019 % | 0.046 % |
| 60 | 17.7 deg | 0.35 % | 29.4 / 39.6 | 51.2 / 71.5 | 44.9 / 91.1 | 84.5 / 135.9 | 0.022 % | 0.039 % |
| 70 | 11.8 deg | 0.33 % | 30.8 / 42.2 | 55.7 / 76.4 | 33.9 / 68.1 | 64.0 / 106.9 | 0.023 % | 0.030 % |
| 80 | 6.6 deg | 0.32 % | 31.5 / 43.2 | 58.7 / 78.8 | 21.5 / 42.4 | 40.7 / 71.1 | 0.023 % | 0.018 % |

### By latitude, 95.4 % interval: |height shift| over the six Chapman profiles (median / largest), m

| Latitude | Angle at 500 km | Magnitude error | Magnitude: median over levels | Magnitude: deepest level | Inclination: median over levels | Inclination: deepest level | Density, magnitude (median) | Density, inclination (median) |
|---|---|---|---|---|---|---|---|---|
| 0 | 63.4 deg | 1.36 % | 20.8 / 23.6 | 33.1 / 43.1 | 81.1 / 156.3 | 144.8 / 237.8 | 0.013 % | 0.071 % |
| 10 | 87.3 deg | 1.30 % | 0.0 / 0.1 | 0.1 / 0.2 | 24.4 / 26.9 | 42.9 / 53.9 | 0.000 % | 0.016 % |
| 20 | 69.0 deg | 1.19 % | 9.6 / 12.5 | 17.3 / 19.0 | 79.7 / 145.8 | 139.2 / 226.6 | 0.006 % | 0.070 % |
| 30 | 49.7 deg | 1.06 % | 34.7 / 38.6 | 52.7 / 73.9 | 105.1 / 202.9 | 189.8 / 305.0 | 0.023 % | 0.089 % |
| 40 | 35.5 deg | 0.96 % | 54.2 / 66.6 | 83.0 / 121.2 | 108.3 / 212.3 | 200.5 / 318.2 | 0.036 % | 0.089 % |
| 50 | 25.3 deg | 0.89 % | 65.0 / 85.0 | 107.7 / 153.6 | 98.5 / 196.7 | 183.6 / 291.4 | 0.046 % | 0.082 % |
| 60 | 17.7 deg | 0.84 % | 71.4 / 96.4 | 124.5 / 174.1 | 80.9 / 164.3 | 152.4 / 244.9 | 0.052 % | 0.070 % |
| 70 | 11.8 deg | 0.81 % | 74.9 / 102.7 | 135.4 / 186.0 | 61.4 / 123.1 | 115.8 / 193.3 | 0.056 % | 0.053 % |
| 80 | 6.6 deg | 0.78 % | 76.7 / 105.1 | 142.8 / 191.8 | 39.1 / 77.2 | 74.2 / 129.4 | 0.057 % | 0.033 % |

### Dipole against IGRF (D5 B, the gross bound): |height shift| over the six profiles (median / largest), and the signed median

| Latitude | Median over levels (m) | Deepest level (m) | Signed, median over profiles (m) | Density (median) |
|---|---|---|---|---|
| 0 | 2647 / 4715 | 4700 / 7675 | -2647 | 2.29 % |
| 10 | 2452 / 3969 | 4018 / 6482 | +2452 | 2.01 % |
| 20 | 3317 / 6230 | 5872 / 9640 | +3317 | 2.94 % |
| 30 | 2502 / 4768 | 4512 / 7259 | +2502 | 2.16 % |
| 40 | 1672 / 3114 | 3043 / 4769 | +1672 | 1.42 % |
| 50 | 1232 / 2160 | 2259 / 3426 | +1232 | 1.04 % |
| 60 | 1115 / 1790 | 2063 / 3018 | +1115 | 0.91 % |
| 70 | 1090 / 1600 | 2007 / 2850 | +1090 | 0.84 % |
| 80 | 914 / 1238 | 1697 / 2321 | +914 | 0.67 % |

### Exponential topside (field_inversion's: H 150 km, 800 km, 0.9 MHz uniform): sensitivity, m

| Angle | Per 1 % magnitude: median over levels | deepest | Per 1 deg toward the vertical: median over levels | deepest |
|---|---|---|---|---|
| 5 deg | +158.8 | +124.0 | +105.2 | +64.2 |
| 10 deg | +152.4 | +119.1 | +183.8 | +107.4 |
| 30 deg | +108.9 | +88.9 | +364.1 | +193.0 |
| 50 deg | +58.1 | +53.5 | +396.0 | +219.6 |
| 70 deg | +13.8 | +18.0 | +322.7 | +213.2 |
| 90 deg | +0.0 | +0.0 | +14.0 | +15.1 |

54 truths, 486 rows; 0 rows without a retrieval.

---

Run 2026-12-07T15:07:10+00:00.  Provenance is in `manifest.json` next to this file.  Rerunning `tss study wp6_field_error` from the same commit and the same configuration reproduces it.
