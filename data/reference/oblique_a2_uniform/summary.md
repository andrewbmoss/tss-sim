# oblique_a2

Oblique echoes A2: the wall echo of A1 against a PHaRLAP fan, at the V2 agreement rule

Status: **implemented**.  Work packages: WP2, WP10.  Claims: C2.  Requirements: SCI-25, INS-16.

# oblique_a2: the wall echo of A1 against PHaRLAP

936 structure-frequency rows.  Echo in both: 859; only in A1: 5; only in PHaRLAP: 0; neither: 72.  Agreement rule (one range cell or one A1 frequency step) holds in 20 % of the rows with an echo in both, within one cell in 2 %.

One-way group range, PHaRLAP minus A1: median |difference| 8.73 km, 95th percentile 28.54 km, largest 89.37 km, median signed relative difference 8.2 %.  Median launch angle of the homing ray from the nadir 89.5 deg (A1 assigns 90 deg).

| Wall distance | rows | echo in both | only A1 | only PHaRLAP | agree | median abs diff (km) | median signed relative |
|---|---|---|---|---|---|---|---|
| 20 km | 234 | 211 | 5 | 0 | 24 % | 2.75 | 8.0 % |
| 50 km | 234 | 216 | 0 | 0 | 19 % | 6.12 | 8.1 % |
| 100 km | 234 | 216 | 0 | 0 | 19 % | 11.05 | 8.2 % |
| 200 km | 234 | 216 | 0 | 0 | 17 % | 21.75 | 8.3 % |

| N_out / N_in | rows | echo in both | only A1 | only PHaRLAP | agree | median abs diff (km) | median signed relative |
|---|---|---|---|---|---|---|---|
| 3 | 312 | 288 | 0 | 0 | 34 % | 12.71 | 8.2 % |
| 10 | 312 | 286 | 2 | 0 | 16 % | 9.88 | 8.2 % |
| 100 | 312 | 285 | 3 | 0 | 9 % | 7.94 | 8.2 % |

---

Run 2026-12-27T07:10:27+00:00.  Provenance is in `manifest.json` next to this file.  Rerunning `tss study oblique_a2` from the same commit and the same configuration reproduces it.
