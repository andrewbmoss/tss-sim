# wp6_tilt_sweep

WP6 close-out: the total height sigma and its coverage across the tilt of the isodensity surfaces, 0 to 10 deg

Status: **implemented**.  Work packages: WP6, WP7.  Claims: C2.  Requirements: SCI-07, SCI-18.

The pinned `wp6_startdefaults_budget` levels (the lateral term at 10 deg) re-evaluated at each tilt; no chain run.  Check against the pinned table: largest difference of the median total sigma 3.6e-12 m at 10 deg and 1.8e-12 m at 0 deg.

Expected tilts: travelling disturbances 0.5 to 3 deg (WP6 plan P4, after Reinisch et al. 2018 (Plans/project-notes/WP5/C3-research/route-one-tilt-map-and-irregularity-orientation.md)); extreme disturbance 3 to 5 deg (the same notes: up to 5 deg at the extreme); IRI gradients, 45 and 70 N 1.7 to 3.5 deg (wp2_p1_iri3d_lateral, one date, monthly median); IRI gradients, 15 N 5.4 to 9.5 deg (wp2_p1_iri3d_lateral, one date, monthly median).

### Median total height sigma (m) against tilt, six Chapman profiles, clutter on

| Configuration | 0 deg | 1 deg | 2 deg | 3 deg | 5 deg | 10 deg | ratio at 3 deg | ratio at 10 deg | tilt at +10 % (deg) | lateral = rest at (deg) |
|---|---|---|---|---|---|---|---|---|---|---|
| leo_500km_single | 1170 | 1199 | 1305 | 1481 | 1939 | 3270 | 1.27 | 2.80 | 1.8 | 4.0 |
| wp7_a1_1400km_10m | 10748 | 10806 | 10972 | 11398 | 12239 | 15825 | 1.06 | 1.47 | 4.2 | 10.5 |
| wp7_a1_1400km_20m | 3536 | 3807 | 4643 | 5368 | 6596 | 11204 | 1.52 | 3.17 | 1.1 | 3.6 |
| wp7_a1_1400km_40m | 3214 | 3532 | 4241 | 5176 | 6343 | 11141 | 1.61 | 3.47 | 1.0 | 3.3 |
| wp7_a1_1400km_5m | 12158 | 12223 | 12485 | 12811 | 14099 | 18717 | 1.05 | 1.54 | 4.1 | 14.0 |
| wp7_a1_900km_10m | 1581 | 1671 | 1948 | 2266 | 2946 | 5106 | 1.43 | 3.23 | 1.3 | 3.5 |
| wp7_a1_900km_20m | 1324 | 1434 | 1651 | 1958 | 2755 | 4918 | 1.48 | 3.71 | 1.1 | 3.0 |
| wp7_a1_900km_40m | 1148 | 1251 | 1527 | 1812 | 2614 | 4752 | 1.58 | 4.14 | 1.0 | 2.7 |
| wp7_a1_900km_5m | 3567 | 3596 | 3668 | 3886 | 4677 | 6897 | 1.09 | 1.93 | 3.2 | 7.8 |

### Share of points within 1 sigma (beyond 3 sigma) of the height error, clutter on

| Configuration | 0 deg | 1 deg | 3 deg | 5 deg | 10 deg |
|---|---|---|---|---|---|
| leo_500km_single | 0.51 (0.095) | 0.53 (0.087) | 0.64 (0.071) | 0.74 (0.069) | 0.89 (0.062) |
| wp7_a1_1400km_10m | 0.21 (0.749) | 0.21 (0.749) | 0.22 (0.748) | 0.22 (0.747) | 0.22 (0.726) |
| wp7_a1_1400km_20m | 0.13 (0.751) | 0.14 (0.751) | 0.15 (0.750) | 0.17 (0.749) | 0.18 (0.735) |
| wp7_a1_1400km_40m | 0.12 (0.786) | 0.12 (0.786) | 0.14 (0.784) | 0.16 (0.784) | 0.17 (0.775) |
| wp7_a1_1400km_5m | 0.28 (0.651) | 0.28 (0.651) | 0.28 (0.649) | 0.28 (0.642) | 0.28 (0.632) |
| wp7_a1_900km_10m | 0.31 (0.495) | 0.31 (0.492) | 0.35 (0.465) | 0.38 (0.413) | 0.43 (0.241) |
| wp7_a1_900km_20m | 0.17 (0.668) | 0.17 (0.652) | 0.21 (0.602) | 0.25 (0.534) | 0.32 (0.297) |
| wp7_a1_900km_40m | 0.08 (0.762) | 0.09 (0.741) | 0.13 (0.616) | 0.18 (0.532) | 0.30 (0.348) |
| wp7_a1_900km_5m | 0.48 (0.233) | 0.49 (0.233) | 0.54 (0.225) | 0.56 (0.215) | 0.60 (0.190) |

The SCI-05 and SCI-07 verdicts do not depend on the tilt.  The tilt is not measured for a pass: the expected tilts are those of the literature and of IRI's own gradients at three latitudes on one date, and the bound is an upper bound for a full-angle tilt in the meridian over the whole offset.

---

Run 2026-12-31T00:25:01+00:00.  Provenance is in `manifest.json` next to this file.  Rerunning `tss study wp6_tilt_sweep` from the same commit and the same configuration reproduces it.
