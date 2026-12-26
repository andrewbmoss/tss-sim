# wp6_field_error

WP6 P3: the height bias of a retrieval given a perturbed field (IGRF error) and a dipole (the gross bound)

Status: **implemented**.  Work packages: WP6.  Claims: C2.  Requirements: SCI-05, SCI-07, SCI-18.

Magnitudes from Beggan (2022), Earth Planets Space 74:17, doi 10.1186/s40623-022-01572-y, Table 1: IGRF-13 residuals against ground repeat stations and observatories, 1980-2021: F 178 nT (one sigma, the standard deviation) and 432 nT (95.4 %), I 0.29 deg and 0.52 deg; the magnitude as a fraction of the IGRF surface field at the site, applied at every height; the inclination as a tilt in the plane of the field and the vertical.  Heights are the perturbed retrieval less the unperturbed one at equal plasma frequency (positive: too high), exact traces, true start.

### By latitude, one sigma (standard deviation): |height shift| over the six Chapman profiles (median / largest), m

| Latitude | Angle at 500 km | Magnitude error | Magnitude: median over levels | Magnitude: deepest level | Inclination: median over levels | Inclination: deepest level | Density, magnitude (median) | Density, inclination (median) |
|---|---|---|---|---|---|---|---|---|
| 0 | 63.4 deg | 0.56 % | 8.5 / 9.7 | 13.3 / 17.3 | 46.2 / 90.0 | 79.8 / 133.0 | 0.005 % | 0.040 % |
| 10 | 87.3 deg | 0.54 % | 0.0 / 0.0 | 0.0 / 0.1 | 13.2 / 14.6 | 23.1 / 28.8 | 0.000 % | 0.009 % |
| 20 | 69.0 deg | 0.49 % | 3.9 / 5.2 | 7.0 / 7.7 | 44.9 / 83.2 | 76.1 / 125.9 | 0.002 % | 0.040 % |
| 30 | 49.7 deg | 0.44 % | 14.3 / 16.0 | 21.1 / 29.6 | 60.7 / 118.5 | 106.3 / 173.1 | 0.009 % | 0.049 % |
| 40 | 35.5 deg | 0.39 % | 22.6 / 27.3 | 32.0 / 48.1 | 64.5 / 127.8 | 118.1 / 187.9 | 0.015 % | 0.050 % |
| 50 | 25.3 deg | 0.37 % | 27.3 / 35.4 | 40.9 / 60.9 | 60.6 / 123.1 | 116.9 / 182.6 | 0.019 % | 0.045 % |
| 60 | 17.7 deg | 0.35 % | 30.1 / 40.9 | 47.5 / 69.7 | 51.3 / 106.1 | 106.0 / 161.7 | 0.022 % | 0.036 % |
| 70 | 11.8 deg | 0.33 % | 31.8 / 44.3 | 52.0 / 75.3 | 39.0 / 80.3 | 88.8 / 136.0 | 0.024 % | 0.027 % |
| 80 | 6.6 deg | 0.32 % | 32.5 / 46.0 | 55.1 / 78.4 | 24.4 / 49.4 | 64.6 / 97.6 | 0.025 % | 0.016 % |

### By latitude, 95.4 % interval: |height shift| over the six Chapman profiles (median / largest), m

| Latitude | Angle at 500 km | Magnitude error | Magnitude: median over levels | Magnitude: deepest level | Inclination: median over levels | Inclination: deepest level | Density, magnitude (median) | Density, inclination (median) |
|---|---|---|---|---|---|---|---|---|
| 0 | 63.4 deg | 1.36 % | 20.7 / 23.7 | 32.4 / 42.2 | 83.0 / 161.6 | 143.2 / 238.8 | 0.013 % | 0.072 % |
| 10 | 87.3 deg | 1.30 % | 0.0 / 0.1 | 0.1 / 0.2 | 24.5 / 27.1 | 42.5 / 53.4 | 0.000 % | 0.016 % |
| 20 | 69.0 deg | 1.19 % | 9.5 / 12.6 | 17.1 / 18.7 | 80.8 / 149.7 | 136.7 / 226.4 | 0.006 % | 0.072 % |
| 30 | 49.7 deg | 1.06 % | 34.9 / 38.9 | 51.4 / 72.2 | 108.8 / 212.6 | 190.7 / 310.5 | 0.023 % | 0.089 % |
| 40 | 35.5 deg | 0.96 % | 54.9 / 66.6 | 77.8 / 117.1 | 115.7 / 229.3 | 212.0 / 337.2 | 0.037 % | 0.090 % |
| 50 | 25.3 deg | 0.89 % | 66.3 / 86.1 | 99.6 / 148.3 | 108.9 / 221.2 | 210.0 / 328.0 | 0.046 % | 0.080 % |
| 60 | 17.7 deg | 0.84 % | 73.3 / 99.6 | 115.6 / 169.5 | 92.4 / 191.1 | 190.9 / 291.1 | 0.054 % | 0.066 % |
| 70 | 11.8 deg | 0.81 % | 77.2 / 107.9 | 126.5 / 183.1 | 70.4 / 145.1 | 160.2 / 245.5 | 0.058 % | 0.049 % |
| 80 | 6.6 deg | 0.78 % | 79.0 / 111.9 | 134.1 / 190.6 | 44.4 / 90.0 | 117.3 / 177.1 | 0.060 % | 0.029 % |

### Dipole against IGRF (D5 B, the gross bound): |height shift| over the six profiles (median / largest), and the signed median

| Latitude | Median over levels (m) | Deepest level (m) | Signed, median over profiles (m) | Density (median) |
|---|---|---|---|---|
| 0 | 2654 / 4828 | 4608 / 7645 | -2654 | 2.34 % |
| 10 | 2462 / 4055 | 3942 / 6470 | +2462 | 2.04 % |
| 20 | 3393 / 6451 | 5822 / 9710 | +3393 | 2.99 % |
| 30 | 2612 / 5040 | 4590 / 7471 | +2612 | 2.20 % |
| 40 | 1778 / 3372 | 3201 / 5053 | +1778 | 1.48 % |
| 50 | 1311 / 2371 | 2403 / 3678 | +1311 | 1.10 % |
| 60 | 1163 / 1958 | 2157 / 3206 | +1163 | 0.97 % |
| 70 | 1093 / 1735 | 2059 / 2985 | +1093 | 0.89 % |
| 80 | 921 / 1323 | 1662 / 2358 | +921 | 0.70 % |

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

Run 2026-12-25T05:00:31+00:00.  Provenance is in `manifest.json` next to this file.  Rerunning `tss study wp6_field_error` from the same commit and the same configuration reproduces it.
