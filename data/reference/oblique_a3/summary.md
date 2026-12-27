# oblique_a3

Oblique echoes A3 and A4: wall and tilt through the chain, and the single-antenna INS-16 flag

Status: **implemented**.  Work packages: WP2, WP10.  Claims: C2.  Requirements: SCI-25, INS-16.

# oblique_a3: wall and tilt through the chain, and the single-antenna flag

126 chain runs on 4 workers, 5.9 min.  The wall is an infinite smooth plane (a specular upper bound); the flag's rules were fixed before the run.

**Level cases** (18): flag false alarm 11 %, median height error 0.7 km, rules that fired {'jump': 2}.

**Walls** (90): echo visible in 90, profile contaminated in 18; flag on all 19 %, on visible 19 %, on contaminated 56 %; median height-error change 0.1 km (contaminated 12.9 km).

| Wall distance | n | visible | contaminated | flag, contaminated | flag, all | error change, contaminated (km) |
|---|---|---|---|---|---|---|
| 20 km | 18 | 18 | 2 | 100 % | 17 % | 66.3 |
| 50 km | 18 | 18 | 5 | 60 % | 22 % | 51.8 |
| 100 km | 18 | 18 | 3 | 0 % | 11 % | 21.2 |
| 200 km | 18 | 18 | 8 | 62 % | 44 % | 0.2 |
| 400 km | 18 | 18 | 0 | n/a | 0 % | n/a |

| N_out / N_in | n | visible | contaminated | flag, contaminated | flag, all | error change, contaminated (km) |
|---|---|---|---|---|---|---|
| 3 | 30 | 30 | 5 | 60 % | 20 % | 12.2 |
| 10 | 30 | 30 | 8 | 50 % | 17 % | 9.1 |
| 100 | 30 | 30 | 5 | 60 % | 20 % | 13.8 |

| Tilt | n | median height-error change (km) | flag |
|---|---|---|---|
| 2 deg | 6 | 0.1 | 17 % |
| 5 deg | 6 | 0.0 | 0 % |
| 10 deg | 6 | 0.6 | 17 % |

---

Run 2026-12-27T00:03:15+00:00.  Provenance is in `manifest.json` next to this file.  Rerunning `tss study oblique_a3` from the same commit and the same configuration reproduces it.
