# oblique_a3

Oblique echoes A3 and A4: wall and tilt through the chain, and the single-antenna INS-16 flag

Status: **implemented**.  Work packages: WP2, WP10.  Claims: C2.  Requirements: SCI-25, INS-16.

# oblique_a3: wall and tilt through the chain, and the single-antenna flag

126 chain runs on 4 workers, 6.4 min.  The wall is an infinite smooth plane (a specular upper bound); the flag's rules were fixed before the run.

**Level cases** (18): flag false alarm 22 %, median height error 1.0 km, rules that fired {'jump': 4}.

**Walls** (90): echo visible in 90, profile contaminated in 18; flag on all 16 %, on visible 16 %, on contaminated 39 %; median height-error change 0.1 km (contaminated 8.5 km).

| Wall distance | n | visible | contaminated | flag, contaminated | flag, all | error change, contaminated (km) |
|---|---|---|---|---|---|---|
| 20 km | 18 | 18 | 2 | 50 % | 6 % | 61.3 |
| 50 km | 18 | 18 | 3 | 0 % | 11 % | 47.0 |
| 100 km | 18 | 18 | 3 | 0 % | 17 % | 20.8 |
| 200 km | 18 | 18 | 10 | 60 % | 39 % | 0.6 |
| 400 km | 18 | 18 | 0 | n/a | 6 % | n/a |

| N_out / N_in | n | visible | contaminated | flag, contaminated | flag, all | error change, contaminated (km) |
|---|---|---|---|---|---|---|
| 3 | 30 | 30 | 6 | 33 % | 17 % | 13.0 |
| 10 | 30 | 30 | 8 | 50 % | 17 % | 4.3 |
| 100 | 30 | 30 | 4 | 25 % | 13 % | 11.4 |

| Tilt | n | median height-error change (km) | flag |
|---|---|---|---|
| 2 deg | 6 | -0.0 | 33 % |
| 5 deg | 6 | 0.1 | 17 % |
| 10 deg | 6 | 0.8 | 17 % |

---

Run 2026-12-27T00:10:04+00:00.  Provenance is in `manifest.json` next to this file.  Rerunning `tss study oblique_a3` from the same commit and the same configuration reproduces it.
