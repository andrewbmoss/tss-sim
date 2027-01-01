# trade_space

Feasibility per cell of the WP7 trade study grid (P1 smoke grid; P2 pilot on IRI scene sets, mode: pilot; P3 full sweep, mode: full)

Status: **partial**.  Work packages: WP7.  Claims: C2.  Requirements: INS-01a, INS-01b, INS-02, INS-03, INS-04, INS-05, INS-07, INS-10, INS-14, SCI-01, SCI-05, SCI-07, SCI-09, SCI-18.

P3 full sweep: 8 cells on IRI scenes (1600 crossed and 0 slice runs planned), 0 Chapman cells, 1600 chain runs, 1.11 h wall on 10 workers (15 min of it scene draws).  SCI-05 and SCI-07 are scored in two steps (coverage of the orbit class, then the weighted share of the scenes that start); INS-10, SCI-01 and SCI-18 are logged.  The 1400 km cells carry the goal-altitude note.  SCI-23 is in scope in O2 cells only.

| Cell | Label | Coverage | SCI-05 thr / goal | SCI-07 thr / goal | sigma no lateral m | sigma with lateral m | CPU-s/run |
|---|---|---|---|---|---|---|---|
| wp7_a1_500km_10m_o1_min | closes at threshold where evaluated (11 of 21) | 1.000 | 1.000 / 1.000 | 1.000 / 1.000 | 1766 | 4883 | 16.7 |
| wp7_a1_700km_10m_o1_min | closes at threshold where evaluated (11 of 21) | 0.998 | 0.995 / 0.979 | 0.985 / 0.959 | 2336 | 6492 | 18.1 |
| wp7_a1_500km_10m_o1_max | closes at threshold where evaluated (11 of 21) | 1.000 | 0.999 / 0.999 | 0.999 / 0.999 | 1286 | 3532 | 16.7 |
| wp7_a1_700km_10m_o1_max | closes at threshold where evaluated (11 of 21) | 1.000 | 1.000 / 1.000 | 1.000 / 0.990 | 2056 | 4647 | 20.1 |
| wp7_a1_500km_10m_o2_min | closes at threshold where evaluated (11 of 22) | 1.000 | 1.000 / 1.000 | 1.000 / 1.000 | 1192 | 3876 | 17.2 |
| wp7_a1_700km_10m_o2_min | closes at threshold where evaluated (11 of 22) | 1.000 | 1.000 / 0.995 | 1.000 / 0.954 | 1843 | 5531 | 18.4 |
| wp7_a1_500km_10m_o2_max | closes at threshold where evaluated (11 of 22) | 1.000 | 1.000 / 1.000 | 1.000 / 1.000 | 889 | 2688 | 17.6 |
| wp7_a1_700km_10m_o2_max | closes at threshold where evaluated (11 of 22) | 1.000 | 1.000 / 1.000 | 1.000 / 0.990 | 1678 | 4195 | 22.7 |

O3 pairs: 4, of which 4 close in both planes.

---

Run 2027-01-01T06:14:11+00:00.  Provenance is in `manifest.json` next to this file.  Rerunning `tss study trade_space` from the same commit and the same configuration reproduces it.
