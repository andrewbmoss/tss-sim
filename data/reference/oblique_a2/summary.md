# oblique_a2

Oblique echoes A2: the wall echo of A1 against a PHaRLAP fan, at the V2 agreement rule

Status: **implemented**.  Work packages: WP2, WP10.  Claims: C2.  Requirements: SCI-25, INS-16.

# oblique_a2: the wall echo of A1 against PHaRLAP

936 structure-frequency rows.  Echo in both: 630; only in A1: 234; only in PHaRLAP: 33; neither: 39.  Agreement rule (one range cell or one A1 frequency step) holds in 17 % of the rows with an echo in both, within one cell in 5 %.

One-way group range, PHaRLAP minus A1: median |difference| 5.01 km, 95th percentile 26.01 km, largest 41.87 km, median signed relative difference 7.5 %.  Median launch angle of the homing ray from the nadir 81.7 deg (A1 assigns 90 deg).

| Wall distance | rows | echo in both | only A1 | only PHaRLAP | agree | median abs diff (km) | median signed relative |
|---|---|---|---|---|---|---|---|
| 20 km | 234 | 207 | 9 | 9 | 29 % | 2.29 | 6.9 % |
| 50 km | 234 | 180 | 36 | 9 | 15 % | 4.83 | 7.5 % |
| 100 km | 234 | 140 | 76 | 9 | 12 % | 8.55 | 7.7 % |
| 200 km | 234 | 103 | 113 | 6 | 7 % | 17.30 | 8.0 % |

| N_out / N_in | rows | echo in both | only A1 | only PHaRLAP | agree | median abs diff (km) | median signed relative |
|---|---|---|---|---|---|---|---|
| 3 | 312 | 132 | 156 | 9 | 39 % | 3.42 | 6.6 % |
| 10 | 312 | 229 | 59 | 12 | 15 % | 5.36 | 7.5 % |
| 100 | 312 | 269 | 19 | 12 | 9 % | 4.76 | 7.6 % |

---

Run 2026-12-27T07:07:01+00:00.  Provenance is in `manifest.json` next to this file.  Rerunning `tss study oblique_a2` from the same commit and the same configuration reproduces it.
