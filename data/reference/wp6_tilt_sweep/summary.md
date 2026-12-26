# wp6_tilt_sweep

WP6 close-out: the total height sigma and its coverage across the tilt of the isodensity surfaces, 0 to 10 deg

Status: **implemented**.  Work packages: WP6, WP7.  Claims: C2.  Requirements: SCI-07, SCI-18.

The pinned `wp6_p6d_budget` levels (the lateral term at 10 deg) re-evaluated at each tilt; no chain run.  Check against the pinned table: largest difference of the median total sigma 1.8e-12 m at 10 deg and 4.5e-13 m at 0 deg.

Expected tilts: travelling disturbances 0.5 to 3 deg (WP6 plan P4, after Reinisch et al. 2018 (Plans/project-notes/WP5/C3-research/route-one-tilt-map-and-irregularity-orientation.md)); extreme disturbance 3 to 5 deg (the same notes: up to 5 deg at the extreme); IRI gradients, 45 and 70 N 1.7 to 3.5 deg (wp2_p1_iri3d_lateral, one date, monthly median); IRI gradients, 15 N 5.4 to 9.5 deg (wp2_p1_iri3d_lateral, one date, monthly median).

### Median total height sigma (m) against tilt, six Chapman profiles, clutter on

| Configuration | 0 deg | 1 deg | 2 deg | 3 deg | 5 deg | 10 deg | ratio at 3 deg | ratio at 10 deg | tilt at +10 % (deg) | lateral = rest at (deg) |
|---|---|---|---|---|---|---|---|---|---|---|
| leo_500km_single | 1172 | 1204 | 1310 | 1483 | 1944 | 3272 | 1.27 | 2.79 | 1.8 | 4.0 |
| wp7_a1_1400km_10m | 10591 | 10658 | 10894 | 11148 | 12157 | 15651 | 1.05 | 1.48 | 4.1 | 10.3 |
| wp7_a1_1400km_20m | 3511 | 3762 | 4627 | 5319 | 6587 | 11130 | 1.52 | 3.17 | 1.1 | 3.6 |
| wp7_a1_1400km_40m | 3415 | 3762 | 4585 | 5233 | 6489 | 11202 | 1.53 | 3.28 | 1.0 | 3.5 |
| wp7_a1_1400km_5m | 10870 | 10937 | 11244 | 11544 | 12918 | 16891 | 1.06 | 1.55 | 3.7 | 14.1 |
| wp7_a1_900km_10m | 1592 | 1693 | 1969 | 2281 | 2960 | 5124 | 1.43 | 3.22 | 1.3 | 3.5 |
| wp7_a1_900km_20m | 1345 | 1439 | 1673 | 1965 | 2760 | 4918 | 1.46 | 3.66 | 1.2 | 3.1 |
| wp7_a1_900km_40m | 1138 | 1248 | 1530 | 1824 | 2641 | 4765 | 1.60 | 4.19 | 1.0 | 2.6 |
| wp7_a1_900km_5m | 3649 | 3668 | 3752 | 3947 | 4699 | 7028 | 1.08 | 1.93 | 3.3 | 8.0 |

### Share of points within 1 sigma (beyond 3 sigma) of the height error, clutter on

| Configuration | 0 deg | 1 deg | 3 deg | 5 deg | 10 deg |
|---|---|---|---|---|---|
| leo_500km_single | 0.51 (0.095) | 0.53 (0.085) | 0.64 (0.071) | 0.74 (0.069) | 0.89 (0.062) |
| wp7_a1_1400km_10m | 0.21 (0.751) | 0.21 (0.751) | 0.21 (0.748) | 0.21 (0.744) | 0.22 (0.714) |
| wp7_a1_1400km_20m | 0.13 (0.750) | 0.13 (0.750) | 0.15 (0.749) | 0.16 (0.747) | 0.17 (0.718) |
| wp7_a1_1400km_40m | 0.12 (0.796) | 0.12 (0.795) | 0.13 (0.792) | 0.15 (0.788) | 0.16 (0.755) |
| wp7_a1_1400km_5m | 0.35 (0.571) | 0.35 (0.571) | 0.35 (0.569) | 0.35 (0.564) | 0.35 (0.553) |
| wp7_a1_900km_10m | 0.30 (0.494) | 0.30 (0.491) | 0.34 (0.460) | 0.37 (0.408) | 0.44 (0.239) |
| wp7_a1_900km_20m | 0.16 (0.676) | 0.17 (0.659) | 0.20 (0.606) | 0.24 (0.534) | 0.32 (0.296) |
| wp7_a1_900km_40m | 0.08 (0.765) | 0.09 (0.747) | 0.13 (0.629) | 0.18 (0.548) | 0.30 (0.345) |
| wp7_a1_900km_5m | 0.49 (0.232) | 0.50 (0.231) | 0.54 (0.224) | 0.56 (0.212) | 0.60 (0.189) |

The SCI-05 and SCI-07 verdicts do not depend on the tilt.  The tilt is not measured for a pass: the expected tilts are those of the literature and of IRI's own gradients at three latitudes on one date, and the bound is an upper bound for a full-angle tilt in the meridian over the whole offset.

---

Run 2026-12-26T20:16:54+00:00.  Provenance is in `manifest.json` next to this file.  Rerunning `tss study wp6_tilt_sweep` from the same commit and the same configuration reproduces it.
