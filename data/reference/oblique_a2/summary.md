# oblique_a2

Oblique echoes A2: the wall echo of A1 against a PHaRLAP fan, at the V2 agreement rule

Status: **implemented**.  Work packages: WP2, WP10.  Claims: C2.  Requirements: SCI-25, INS-16.

# oblique_a2: the wall echo of A1 against PHaRLAP

936 structure-frequency rows.  Echo in both: 643; only in A1: 221; only in PHaRLAP: 34; neither: 38.  Agreement rule (one range cell or one A1 frequency step) holds in 68 % of the rows with an echo in both, within one cell in 55 %.

One-way group range, PHaRLAP minus A1: median |difference| 0.73 km, 95th percentile 23.92 km, largest 46.33 km, median signed relative difference -0.3 %.  Median launch angle of the homing ray from the nadir 82.2 deg (A1 assigns 90 deg).

| Wall distance | rows | echo in both | only A1 | only PHaRLAP | agree | median abs diff (km) | median signed relative |
|---|---|---|---|---|---|---|---|
| 20 km | 234 | 207 | 9 | 9 | 92 % | 0.34 | -1.0 % |
| 50 km | 234 | 183 | 33 | 9 | 74 % | 0.78 | -0.3 % |
| 100 km | 234 | 147 | 69 | 9 | 57 % | 1.36 | -0.1 % |
| 200 km | 234 | 106 | 110 | 7 | 28 % | 3.05 | 0.2 % |

| N_out / N_in | rows | echo in both | only A1 | only PHaRLAP | agree | median abs diff (km) | median signed relative |
|---|---|---|---|---|---|---|---|
| 3 | 312 | 139 | 149 | 10 | 74 % | 1.72 | -1.2 % |
| 10 | 312 | 234 | 54 | 12 | 63 % | 1.03 | -0.3 % |
| 100 | 312 | 270 | 18 | 12 | 70 % | 0.37 | -0.1 % |

---

Run 2026-12-27T07:14:33+00:00.  Provenance is in `manifest.json` next to this file.  Rerunning `tss study oblique_a2` from the same commit and the same configuration reproduces it.
