# oblique_a2

Oblique echoes A2: the wall echo of A1 against a PHaRLAP fan, at the V2 agreement rule

Status: **implemented**.  Work packages: WP2, WP10.  Claims: C2.  Requirements: SCI-25, INS-16.

# oblique_a2: the wall echo of A1 against PHaRLAP

5580 structure-frequency rows.  Echo in both: 3597; only in A1: 1803; only in PHaRLAP: 72; neither: 108.  Agreement rule (one range cell or one A1 frequency step) holds in 62 % of the rows with an echo in both, within one cell in 53 %.

One-way group range, PHaRLAP minus A1: median |difference| 0.82 km, 95th percentile 22.69 km, largest 79.48 km, median signed relative difference -0.3 %.  Median launch angle of the homing ray from the nadir 81.9 deg (A1 assigns 90 deg).

| Wall distance | rows | echo in both | only A1 | only PHaRLAP | agree | median abs diff (km) | median signed relative |
|---|---|---|---|---|---|---|---|
| 20 km | 1116 | 1040 | 40 | 18 | 93 % | 0.35 | -0.9 % |
| 50 km | 1116 | 914 | 166 | 16 | 73 % | 0.59 | -0.3 % |
| 100 km | 1116 | 728 | 352 | 16 | 53 % | 1.22 | -0.1 % |
| 200 km | 1116 | 556 | 524 | 14 | 29 % | 2.53 | 0.1 % |
| 400 km | 1116 | 359 | 721 | 8 | 18 % | 5.46 | 0.3 % |

| N_out / N_in | rows | echo in both | only A1 | only PHaRLAP | agree | median abs diff (km) | median signed relative |
|---|---|---|---|---|---|---|---|
| 3 | 1860 | 753 | 1047 | 19 | 69 % | 1.67 | -0.8 % |
| 10 | 1860 | 1246 | 554 | 26 | 58 % | 1.07 | -0.2 % |
| 100 | 1860 | 1598 | 202 | 27 | 63 % | 0.46 | -0.2 % |

---

Run 2026-12-27T07:26:03+00:00.  Provenance is in `manifest.json` next to this file.  Rerunning `tss study oblique_a2` from the same commit and the same configuration reproduces it.
