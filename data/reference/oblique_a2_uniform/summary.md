# oblique_a2

Oblique echoes A2: the wall echo of A1 against a PHaRLAP fan, at the V2 agreement rule

Status: **implemented**.  Work packages: WP2, WP10.  Claims: C2.  Requirements: SCI-25, INS-16.

# oblique_a2: the wall echo of A1 against PHaRLAP

936 structure-frequency rows.  Echo in both: 859; only in A1: 5; only in PHaRLAP: 0; neither: 72.  Agreement rule (one range cell or one A1 frequency step) holds in 94 % of the rows with an echo in both, within one cell in 80 %.

One-way group range, PHaRLAP minus A1: median |difference| 0.46 km, 95th percentile 2.87 km, largest 8.01 km, median signed relative difference 0.3 %.  Median launch angle of the homing ray from the nadir 89.5 deg (A1 assigns 90 deg).

| Wall distance | rows | echo in both | only A1 | only PHaRLAP | agree | median abs diff (km) | median signed relative |
|---|---|---|---|---|---|---|---|
| 20 km | 234 | 211 | 5 | 0 | 100 % | 0.27 | 0.3 % |
| 50 km | 234 | 216 | 0 | 0 | 100 % | 0.30 | 0.2 % |
| 100 km | 234 | 216 | 0 | 0 | 97 % | 0.48 | 0.3 % |
| 200 km | 234 | 216 | 0 | 0 | 80 % | 1.12 | 0.4 % |

| N_out / N_in | rows | echo in both | only A1 | only PHaRLAP | agree | median abs diff (km) | median signed relative |
|---|---|---|---|---|---|---|---|
| 3 | 312 | 288 | 0 | 0 | 97 % | 0.65 | 0.3 % |
| 10 | 312 | 286 | 2 | 0 | 95 % | 0.42 | 0.3 % |
| 100 | 312 | 285 | 3 | 0 | 91 % | 0.39 | 0.3 % |

---

Run 2026-12-27T07:15:25+00:00.  Provenance is in `manifest.json` next to this file.  Rerunning `tss study oblique_a2` from the same commit and the same configuration reproduces it.
