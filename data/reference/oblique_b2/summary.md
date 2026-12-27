# oblique_b2

Oblique echoes B2: closure of oblique inter-satellite links and constellation availability (stratified)

Status: **implemented**.  Work packages: WP2, WP5, WP7.  Claims: C3, C5.  Requirements: MIS-06, SCI-28.

# oblique_b2: closure of oblique links, and constellation availability

Run time 43 s.  Spherically stratified ionosphere, no field; see the module docstring.

## Check, Chartier Fig. 2 (central angle 8.99 deg, 999 km on the ground)

| Source | vertical sat 1 | oblique | vertical sat 2 | total, 3 links | total, 4 links |
|---|---|---|---|---|---|
| stratified, chapman_chartier | 40 (2.6 to 10.4 MHz) | 21 (7.8 to 11.8 MHz) | 40 (2.6 to 10.4 MHz) | 101 | 122 |
| stratified, iri_2020_r12_100 | 36 (2.0 to 9.0 MHz) | 28 (5.0 to 10.4 MHz) | 35 (2.0 to 8.8 MHz) | 99 | 127 |
| nisc-verify tracer, Chapman | 39 (2.6 to 10.2 MHz) | 21 (7.8 to 11.8 MHz) | 40 (2.8 to 10.6 MHz) | 100 | n/a |
| PHaRLAP, IRI-2020 (B1) | 36 (2 to 9 MHz) | 28 (5 to 10.4 MHz) | 34 (2 to 8.8 MHz) | 98 | 126 |
| paper | | | | 129 of 273 | |

## Reach: the largest central angle that closes at any frequency of the scan

| Altitude (km) | mid_day_max (foF2 11.0 MHz) | mid_day_min (foF2 6.5 MHz) | mid_night_min (foF2 3.5 MHz) | eq_evening_max (foF2 12.0 MHz) | high_night (foF2 3.0 MHz) |
|---|---|---|---|---|---|
| 500 | 290 km | 513 km | 210 km | 101 km | 291 km |
| 900 | 1752 km | 3259 km | 1393 km | 909 km | 2086 km |
| 1400 | 3775 km | 5163 km | 3913 km | 2801 km | 4782 km |

## Constellations (Walker delta, 80 deg, 8 snapshots over one orbit)

Mean over the snapshots (minimum to maximum) for a uniform ionosphere of each profile class.

### 12 spacecraft on 3 planes at 500 km: median nearest neighbour 3912 km (35.2 deg)

| Profile class | pairs with a link | spacecraft with a partner | (pair, frequency) closed | partners per spacecraft |
|---|---|---|---|---|
| mid_day_max | 0 % (0 % to 0 %) | 0 % (0 % to 0 %) | 0 % (0 % to 0 %) | 0.0 |
| mid_day_min | 0 % (0 % to 0 %) | 0 % (0 % to 0 %) | 0 % (0 % to 0 %) | 0.0 |
| mid_night_min | 0 % (0 % to 0 %) | 0 % (0 % to 0 %) | 0 % (0 % to 0 %) | 0.0 |
| eq_evening_max | 0 % (0 % to 0 %) | 0 % (0 % to 0 %) | 0 % (0 % to 0 %) | 0.0 |
| high_night | 0 % (0 % to 0 %) | 0 % (0 % to 0 %) | 0 % (0 % to 0 %) | 0.0 |

### 36 spacecraft on 6 planes at 500 km: median nearest neighbour 1924 km (17.3 deg)

| Profile class | pairs with a link | spacecraft with a partner | (pair, frequency) closed | partners per spacecraft |
|---|---|---|---|---|
| mid_day_max | 0 % (0 % to 0 %) | 0 % (0 % to 0 %) | 0 % (0 % to 0 %) | 0.0 |
| mid_day_min | 0 % (0 % to 0 %) | 6 % (0 % to 11 %) | 0 % (0 % to 0 %) | 0.1 |
| mid_night_min | 0 % (0 % to 0 %) | 0 % (0 % to 0 %) | 0 % (0 % to 0 %) | 0.0 |
| eq_evening_max | 0 % (0 % to 0 %) | 0 % (0 % to 0 %) | 0 % (0 % to 0 %) | 0.0 |
| high_night | 0 % (0 % to 0 %) | 0 % (0 % to 0 %) | 0 % (0 % to 0 %) | 0.0 |

### 12 spacecraft on 3 planes at 900 km: median nearest neighbour 3912 km (35.2 deg)

| Profile class | pairs with a link | spacecraft with a partner | (pair, frequency) closed | partners per spacecraft |
|---|---|---|---|---|
| mid_day_max | 2 % (0 % to 3 %) | 17 % (0 % to 33 %) | 0 % (0 % to 0 %) | 0.2 |
| mid_day_min | 2 % (0 % to 3 %) | 17 % (0 % to 33 %) | 0 % (0 % to 0 %) | 0.2 |
| mid_night_min | 0 % (0 % to 0 %) | 0 % (0 % to 0 %) | 0 % (0 % to 0 %) | 0.0 |
| eq_evening_max | 0 % (0 % to 0 %) | 0 % (0 % to 0 %) | 0 % (0 % to 0 %) | 0.0 |
| high_night | 2 % (0 % to 3 %) | 17 % (0 % to 33 %) | 0 % (0 % to 0 %) | 0.2 |

### 36 spacecraft on 6 planes at 900 km: median nearest neighbour 1924 km (17.3 deg)

| Profile class | pairs with a link | spacecraft with a partner | (pair, frequency) closed | partners per spacecraft |
|---|---|---|---|---|
| mid_day_max | 1 % (1 % to 1 %) | 39 % (33 % to 44 %) | 0 % (0 % to 0 %) | 0.4 |
| mid_day_min | 5 % (4 % to 6 %) | 92 % (83 % to 100 %) | 1 % (1 % to 1 %) | 1.8 |
| mid_night_min | 1 % (1 % to 1 %) | 33 % (33 % to 33 %) | 0 % (0 % to 0 %) | 0.3 |
| eq_evening_max | 0 % (0 % to 0 %) | 11 % (11 % to 11 %) | 0 % (0 % to 0 %) | 0.1 |
| high_night | 1 % (1 % to 2 %) | 50 % (44 % to 56 %) | 0 % (0 % to 0 %) | 0.5 |

### 12 spacecraft on 3 planes at 1400 km: median nearest neighbour 3912 km (35.2 deg)

| Profile class | pairs with a link | spacecraft with a partner | (pair, frequency) closed | partners per spacecraft |
|---|---|---|---|---|
| mid_day_max | 6 % (3 % to 9 %) | 50 % (33 % to 67 %) | 2 % (1 % to 2 %) | 0.7 |
| mid_day_min | 9 % (9 % to 9 %) | 58 % (50 % to 67 %) | 3 % (3 % to 4 %) | 1.0 |
| mid_night_min | 6 % (3 % to 9 %) | 50 % (33 % to 67 %) | 0 % (0 % to 0 %) | 0.7 |
| eq_evening_max | 2 % (0 % to 3 %) | 17 % (0 % to 33 %) | 0 % (0 % to 0 %) | 0.2 |
| high_night | 9 % (9 % to 9 %) | 58 % (50 % to 67 %) | 1 % (0 % to 1 %) | 1.0 |

### 36 spacecraft on 6 planes at 1400 km: median nearest neighbour 1924 km (17.3 deg)

| Profile class | pairs with a link | spacecraft with a partner | (pair, frequency) closed | partners per spacecraft |
|---|---|---|---|---|
| mid_day_max | 7 % (7 % to 8 %) | 100 % (100 % to 100 %) | 2 % (2 % to 2 %) | 2.6 |
| mid_day_min | 14 % (13 % to 14 %) | 100 % (100 % to 100 %) | 5 % (4 % to 5 %) | 4.8 |
| mid_night_min | 7 % (7 % to 7 %) | 100 % (100 % to 100 %) | 0 % (0 % to 0 %) | 2.4 |
| eq_evening_max | 4 % (4 % to 4 %) | 92 % (83 % to 100 %) | 0 % (0 % to 0 %) | 1.4 |
| high_night | 11 % (11 % to 12 %) | 100 % (100 % to 100 %) | 1 % (1 % to 1 %) | 4.0 |

Timing: the closure table is 4 s per profile and altitude for the scan (91 frequencies), and the pair evaluation of a 128-spacecraft snapshot (128 x 128 pairs, whole scan) took 0.00 s.

---

Run 2026-12-27T08:26:14+00:00.  Provenance is in `manifest.json` next to this file.  Rerunning `tss study oblique_b2` from the same commit and the same configuration reproduces it.
