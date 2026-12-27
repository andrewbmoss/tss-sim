# oblique_a3

Oblique echoes A3 and A4: wall and tilt through the chain, and the single-antenna INS-16 flag

Status: **implemented**.  Work packages: WP2, WP10.  Claims: C2.  Requirements: SCI-25, INS-16.

# oblique_a3: wall and tilt through the chain, and the single-antenna flag

756 chain runs on 4 workers, 36.9 min.  The wall is an infinite smooth plane (a specular upper bound); the flag is revision 2 (docs/oblique-echoes.md).

**Level cases** (108): flag false alarm 9 %, median height error 0.8 km, rules that fired {'jump': 10}.

**Walls** (630): echo visible in 630, profile contaminated in 124; flag on all 18 %, on visible 18 %, on contaminated 49 %; median height-error change 0.1 km (contaminated 12.4 km).

**Rates with 95 % Wilson intervals** (the median change with a bootstrap interval):

* clean cases flagged: 10 of 108, 9 % (5 to 16 %)
* contaminated walls flagged: 61 of 124, 49 % (41 to 58 %)
* other walls flagged: 50 of 506, 10 % (8 to 13 %)
* walls that contaminate: 124 of 630, 20 % (17 to 23 %)
* median height-error change, contaminated walls: 12.4 km, n = 124 (4.6 to 14.3 km)

| Wall distance | n | visible | contaminated | flag, contaminated | flag, all | error change, contaminated (km) |
|---|---|---|---|---|---|---|
| 20 km | 126 | 126 | 15 | 67 % | 14 % | 62.5 |
| 50 km | 126 | 126 | 31 | 26 % | 14 % | 47.0 |
| 100 km | 126 | 126 | 23 | 30 % | 17 % | 14.9 |
| 200 km | 126 | 126 | 55 | 65 % | 42 % | 0.6 |
| 400 km | 126 | 126 | 0 | n/a | 0 % | n/a |

| N_out / N_in | n | visible | contaminated | flag, contaminated | flag, all | error change, contaminated (km) |
|---|---|---|---|---|---|---|
| 3 | 210 | 210 | 40 | 52 % | 16 % | 11.4 |
| 10 | 210 | 210 | 45 | 51 % | 16 % | 13.8 |
| 100 | 210 | 210 | 39 | 44 % | 21 % | 12.1 |

| Tilt | n | median height-error change (km) | flag |
|---|---|---|---|
| 2 deg | 6 | -0.3 | 17 % |
| 5 deg | 6 | -0.5 | 0 % |
| 10 deg | 6 | 0.3 | 0 % |

---

Run 2026-12-27T01:24:09+00:00.  Provenance is in `manifest.json` next to this file.  Rerunning `tss study oblique_a3` from the same commit and the same configuration reproduces it.
