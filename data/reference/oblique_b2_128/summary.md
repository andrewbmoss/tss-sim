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

### 128 spacecraft on 8 planes at 500 km: median nearest neighbour 996 km (9.0 deg)

| Profile class | pairs with a link | spacecraft with a partner | (pair, frequency) closed | partners per spacecraft |
|---|---|---|---|---|
| mid_day_max | 0 % (0 % to 0 %) | 6 % (6 % to 6 %) | 0 % (0 % to 0 %) | 0.1 |
| mid_day_min | 0 % (0 % to 0 %) | 6 % (6 % to 6 %) | 0 % (0 % to 0 %) | 0.1 |
| mid_night_min | 0 % (0 % to 0 %) | 0 % (0 % to 0 %) | 0 % (0 % to 0 %) | 0.0 |
| eq_evening_max | 0 % (0 % to 0 %) | 0 % (0 % to 0 %) | 0 % (0 % to 0 %) | 0.0 |
| high_night | 0 % (0 % to 0 %) | 6 % (6 % to 6 %) | 0 % (0 % to 0 %) | 0.1 |

### 128 spacecraft on 8 planes at 900 km: median nearest neighbour 996 km (9.0 deg)

| Profile class | pairs with a link | spacecraft with a partner | (pair, frequency) closed | partners per spacecraft |
|---|---|---|---|---|
| mid_day_max | 2 % (2 % to 2 %) | 97 % (97 % to 97 %) | 0 % (0 % to 0 %) | 2.1 |
| mid_day_min | 7 % (7 % to 7 %) | 100 % (100 % to 100 %) | 1 % (1 % to 1 %) | 8.8 |
| mid_night_min | 1 % (1 % to 1 %) | 75 % (75 % to 75 %) | 0 % (0 % to 0 %) | 1.1 |
| eq_evening_max | 0 % (0 % to 0 %) | 34 % (34 % to 34 %) | 0 % (0 % to 0 %) | 0.3 |
| high_night | 2 % (2 % to 2 %) | 97 % (97 % to 97 %) | 0 % (0 % to 0 %) | 2.4 |

### 128 spacecraft on 8 planes at 1400 km: median nearest neighbour 996 km (9.0 deg)

| Profile class | pairs with a link | spacecraft with a partner | (pair, frequency) closed | partners per spacecraft |
|---|---|---|---|---|
| mid_day_max | 10 % (10 % to 10 %) | 100 % (100 % to 100 %) | 3 % (3 % to 3 %) | 12.1 |
| mid_day_min | 18 % (18 % to 18 %) | 100 % (100 % to 100 %) | 6 % (6 % to 6 %) | 22.9 |
| mid_night_min | 9 % (9 % to 9 %) | 100 % (100 % to 100 %) | 1 % (1 % to 1 %) | 12.0 |
| eq_evening_max | 6 % (6 % to 6 %) | 100 % (100 % to 100 %) | 1 % (1 % to 1 %) | 7.5 |
| high_night | 14 % (14 % to 14 %) | 100 % (100 % to 100 %) | 1 % (1 % to 1 %) | 17.3 |

Timing: the closure table is 4 s per profile and altitude for the scan (91 frequencies), and the pair evaluation of a 128-spacecraft snapshot (128 x 128 pairs, whole scan) took 0.00 s.

---

Run 2026-12-27T08:31:50+00:00.  Provenance is in `manifest.json` next to this file.  Rerunning `tss study oblique_b2` from the same commit and the same configuration reproduces it.
