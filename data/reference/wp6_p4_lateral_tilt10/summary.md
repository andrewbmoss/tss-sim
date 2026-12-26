# wp6_p4_lateral

WP6 P4: the lateral ray deviation of a vertical sounding by latitude, its check against PHaRLAP, and the gradient bound

Status: **implemented**.  Work packages: WP6.  Claims: C2.  Requirements: SCI-07, SCI-09, SCI-18.

Positive toward magnetic north; distances on the ground.  For a spacecraft the ordinary reflection point is on the equatorward side of the point beneath it and the extraordinary one on the poleward side.  Six Chapman classes, the spacecraft at 500 km, epoch 2026-01-01T12:00:00Z, IGRF; 45 truths.

### The offset by latitude, kilometres (median over the sounding levels: median / largest over the profiles; deepest level: largest)

| Latitude | Dip at 500 km | O median | O deepest | X median | X deepest |
|---|---|---|---|---|---|
| 0 | -26.6 deg | 14.5 / 23.0 | 34.8 | 9.6 / 14.0 | 21.6 |
| 10 | -2.7 deg | 3.0 / 3.2 | 5.8 | 2.6 / 2.8 | 5.1 |
| 20 | 21.0 deg | 13.8 / 19.9 | 30.8 | 9.7 / 13.5 | 21.1 |
| 30 | 40.3 deg | 18.6 / 31.5 | 46.4 | 10.1 / 14.7 | 22.7 |
| 40 | 54.5 deg | 19.3 / 35.4 | 51.8 | 8.4 / 12.3 | 18.9 |
| 50 | 64.7 deg | 18.1 / 34.7 | 51.3 | 6.5 / 9.4 | 14.5 |
| 60 | 72.3 deg | 15.8 / 31.3 | 47.0 | 4.8 / 6.9 | 10.7 |
| 70 | 78.2 deg | 12.8 / 26.1 | 39.9 | 3.3 / 4.7 | 7.3 |
| 80 | 83.4 deg | 8.9 / 18.6 | 29.3 | 1.9 / 2.7 | 4.2 |

### The height error under a tilted layer: ordinary offset times the tangent of the tilt, metres (median over levels / deepest level, largest)

| Latitude | Offset (median, km) | 0.5 deg | 1 deg | 2 deg | 3 deg | 5 deg | 10 deg |
|---|---|---|---|---|---|---|---|
| 0 | 14.5 | 126 / 304 | 253 / 608 | 506 / 1216 | 759 / 1824 | 1267 / 3045 | 2553 / 6138 |
| 10 | 3.0 | 26 / 50 | 53 / 101 | 105 / 201 | 158 / 302 | 264 / 505 | 532 / 1017 |
| 20 | 13.8 | 121 / 269 | 241 / 538 | 483 / 1076 | 725 / 1614 | 1210 / 2695 | 2438 / 5431 |
| 30 | 18.6 | 162 / 405 | 324 / 810 | 649 / 1620 | 974 / 2432 | 1626 / 4060 | 3276 / 8182 |
| 40 | 19.3 | 169 / 452 | 337 / 905 | 675 / 1811 | 1013 / 2717 | 1691 / 4536 | 3409 / 9142 |
| 50 | 18.1 | 158 / 448 | 315 / 895 | 631 / 1791 | 947 / 2688 | 1581 / 4487 | 3187 / 9043 |
| 60 | 15.8 | 138 / 410 | 275 / 820 | 551 / 1641 | 826 / 2462 | 1380 / 4110 | 2781 / 8284 |
| 70 | 12.8 | 112 / 349 | 224 / 697 | 447 / 1395 | 671 / 2093 | 1121 / 3494 | 2259 / 7043 |
| 80 | 8.9 | 78 / 256 | 156 / 511 | 312 / 1023 | 468 / 1535 | 782 / 2562 | 1575 / 5164 |

### PHaRLAP spot check: analytic offset over PHaRLAP's (ratio), four frequencies per row

| Case | Variant | Mode | Ratio (curved), min to max | Flat-Earth ratio | Largest difference (km) | Shift from IRI gradients, largest (km) | Within 10 % |
|---|---|---|---|---|---|---|---|
| 15 deg N | homogeneous | O | 1.003 to 1.014 | 1.080 to 1.085 | 0.1 | - | yes |
| 15 deg N | homogeneous | X | 1.017 to 1.039 | 1.095 to 1.111 | 0.2 | - | yes |
| 15 deg N | iri3d | O | 0.819 to 0.972 | 0.876 to 1.047 | 1.7 | 1.8 | no |
| 15 deg N | iri3d | X | 1.148 to 12.866 | 1.228 to 13.829 | 3.6 | 11.8 | no |
| 45 deg N | homogeneous | O | 1.005 to 1.014 | 1.070 to 1.080 | 0.3 | - | yes |
| 45 deg N | homogeneous | X | 1.013 to 1.027 | 1.087 to 1.089 | 0.2 | - | yes |
| 45 deg N | iri3d | O | 1.081 to 1.319 | 1.161 to 1.391 | 5.0 | 4.9 | no |
| 45 deg N | iri3d | X | 0.692 to 0.869 | 0.732 to 0.934 | 4.0 | 4.3 | no |
| 70 deg N | homogeneous | O | 1.004 to 1.011 | 1.066 to 1.079 | 0.2 | - | yes |
| 70 deg N | homogeneous | X | 1.015 to 1.029 | 1.090 to 1.092 | 0.1 | - | yes |
| 70 deg N | iri3d | O | 1.104 to 1.316 | 1.186 to 1.387 | 4.5 | 6.4 | no |
| 70 deg N | iri3d | X | 0.627 to 0.826 | 0.664 to 0.888 | 3.0 | 3.5 | no |

* homogeneous: 6 of 6 case-and-mode rows within 10 %; the largest deviation of the ratio from 1 is 0.039.

* iri3d: 0 of 6 case-and-mode rows within 10 %; the largest deviation of the ratio from 1 is 11.866.

---

Run 2026-12-26T18:00:36+00:00.  Provenance is in `manifest.json` next to this file.  Rerunning `tss study wp6_p4_lateral` from the same commit and the same configuration reproduces it.
