# oblique_a3

Oblique echoes A3 and A4: wall and tilt through the chain, and the single-antenna INS-16 flag

Status: **implemented**.  Work packages: WP2, WP10.  Claims: C2.  Requirements: SCI-25, INS-16.

# oblique_a3: wall and tilt through the chain, and the single-antenna flag

756 chain runs on 10 workers, 20.5 min.  The wall is an infinite smooth plane (a specular upper bound); the flag is revision 2 (docs/oblique-echoes.md).  **Wall echoes are kept only where ray tracing confirms them** (data/reference/oblique_a2_all/oblique_a2_rows.csv).

**Level cases** (108): flag false alarm 9 %, median height error 0.8 km, rules that fired {'jump': 10}.

**Walls** (630): echo visible in 509, profile contaminated in 42; flag on all 13 %, on visible 14 %, on contaminated 57 %; median height-error change 0.0 km (contaminated 48.2 km).

**Rates with 95 % Wilson intervals** (the median change with a bootstrap interval):

* clean cases flagged: 10 of 108, 9 % (5 to 16 %)
* contaminated walls flagged: 24 of 42, 57 % (42 to 71 %)
* other walls flagged: 58 of 588, 10 % (8 to 13 %)
* walls that contaminate: 42 of 630, 7 % (5 to 9 %)
* median height-error change, contaminated walls: 48.2 km, n = 42 (23.7 to 57.7 km)

| Wall distance | n | visible | contaminated | flag, contaminated | flag, all | error change, contaminated (km) |
|---|---|---|---|---|---|---|
| 20 km | 126 | 126 | 15 | 67 % | 14 % | 64.7 |
| 50 km | 126 | 126 | 21 | 62 % | 22 % | 17.5 |
| 100 km | 126 | 105 | 5 | 0 % | 12 % | 49.8 |
| 200 km | 126 | 91 | 1 | 100 % | 9 % | 0.1 |
| 400 km | 126 | 61 | 0 | n/a | 8 % | n/a |

| N_out / N_in | n | visible | contaminated | flag, contaminated | flag, all | error change, contaminated (km) |
|---|---|---|---|---|---|---|
| 3 | 210 | 119 | 14 | 50 % | 12 % | 37.6 |
| 10 | 210 | 187 | 17 | 82 % | 15 % | 40.9 |
| 100 | 210 | 203 | 11 | 27 % | 12 % | 49.4 |

| Tilt | n | median height-error change (km) | flag |
|---|---|---|---|
| 2 deg | 6 | -0.3 | 17 % |
| 5 deg | 6 | -0.5 | 0 % |
| 10 deg | 6 | 0.3 | 0 % |

---

Run 2026-12-27T07:49:07+00:00.  Provenance is in `manifest.json` next to this file.  Rerunning `tss study oblique_a3` from the same commit and the same configuration reproduces it.
