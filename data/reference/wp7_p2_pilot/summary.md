# trade_space

Feasibility per cell of the WP7 trade study grid (P1 smoke grid; P2 pilot on IRI scene sets, mode: pilot)

Status: **partial**.  Work packages: WP7.  Claims: C2.  Requirements: INS-01a, INS-01b, INS-02, INS-03, INS-04, INS-05, INS-07, INS-10, INS-14, SCI-01, SCI-05, SCI-07, SCI-09, SCI-18.

P2 pilot: 4 cells, 280 chain runs of IRI scenes, 12.3 min wall on 16 workers.  SCI-05 and SCI-07 are scored in two steps (coverage of the orbit class, then the weighted share of the scenes that start); INS-10, SCI-01 and SCI-18 are logged.  The sigma columns are the median over the retrieved points of the scenes that start.

| Cell | Label | Coverage | SCI-05 thr / goal | SCI-07 thr / goal | Verdicts (05, 07) | sigma no lateral m | sigma with lateral m | CPU-s/run |
|---|---|---|---|---|---|---|---|---|
| wp7_a1_500km_5m_o1 | closes at threshold where evaluated (11 of 21) | 1.000 | 1.000 / 1.000 | 1.000 / 1.000 | goal, goal | 1510 | 3906 | 24.7 |
| wp7_a1_500km_20m_o1 | closes at threshold where evaluated (11 of 21) | 1.000 | 0.979 / 0.979 | 0.979 / 0.979 | threshold, threshold | 1391 | 3820 | 24.4 |
| wp7_a1_900km_5m_o1 | does not close | 0.953 | 0.814 / 0.759 | 0.759 / 0.741 | fail, fail | 3517 | 5964 | 25.1 |
| wp7_a1_900km_20m_o1 | does not close | 0.953 | 0.945 / 0.900 | 0.945 / 0.347 | fail, fail | 2286 | 4950 | 26.9 |

Scene sets (draw of o1_500km_min: 20000 samples in 1.8 min, coverage 1.0000, o1_900km_min: 20000 samples in 1.8 min, coverage 0.9530).

---

Run 2026-12-26T23:20:29+00:00.  Provenance is in `manifest.json` next to this file.  Rerunning `tss study trade_space` from the same commit and the same configuration reproduces it.
