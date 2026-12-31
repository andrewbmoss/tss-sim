# trade_space

Feasibility per cell of the WP7 trade study grid (P1 smoke grid; P2 pilot on IRI scene sets, mode: pilot; P3 full sweep, mode: full)

Status: **partial**.  Work packages: WP7.  Claims: C2.  Requirements: INS-01a, INS-01b, INS-02, INS-03, INS-04, INS-05, INS-07, INS-10, INS-14, SCI-01, SCI-05, SCI-07, SCI-09, SCI-18.

P3 full sweep: 17 cells on IRI scenes (6800 crossed and 0 slice runs planned), 0 Chapman cells, 6800 chain runs, 3.35 h wall on 18 workers (16 min of it scene draws).  SCI-05 and SCI-07 are scored in two steps (coverage of the orbit class, then the weighted share of the scenes that start); INS-10, SCI-01 and SCI-18 are logged.  The 1400 km cells carry the goal-altitude note.  SCI-23 is in scope in O2 cells only.

| Cell | Label | Coverage | SCI-05 thr / goal | SCI-07 thr / goal | sigma no lateral m | sigma with lateral m | CPU-s/run |
|---|---|---|---|---|---|---|---|
| wp7_a1_700km_5m_o1_min | does not close | 0.998 | 0.934 / 0.904 | 0.914 / 0.861 | 3268 | 7137 | 26.0 |
| wp7_a1_700km_40m_o1_min | closes at threshold where evaluated (11 of 21) | 0.998 | 0.997 / 0.972 | 0.985 / 0.843 | 2102 | 6421 | 25.3 |
| wp7_a1_900km_10m_o1_min | does not close | 0.953 | 0.974 / 0.950 | 0.932 / 0.806 | 3263 | 8058 | 27.5 |
| wp7_a1_900km_20m_o1_min | closes at threshold where evaluated (11 of 21) | 0.953 | 0.997 / 0.976 | 0.966 / 0.719 | 2801 | 7754 | 28.2 |
| wp7_a1_900km_40m_o1_min | does not close | 0.953 | 0.990 / 0.879 | 0.916 / 0.557 | 2797 | 7589 | 27.5 |
| wp7_a1_700km_5m_o1_max | closes at threshold where evaluated (11 of 21) | 1.000 | 0.985 / 0.980 | 0.982 / 0.977 | 2271 | 4750 | 27.7 |
| wp7_a1_700km_40m_o1_max | closes at threshold where evaluated (11 of 21) | 1.000 | 1.000 / 0.997 | 0.997 / 0.982 | 2037 | 4579 | 28.1 |
| wp7_a1_900km_5m_o1_max | closes at threshold where evaluated (11 of 21) | 1.000 | 0.972 / 0.970 | 0.970 / 0.914 | 3451 | 6299 | 29.0 |
| wp7_a1_900km_40m_o1_max | closes at threshold where evaluated (11 of 21) | 1.000 | 0.997 / 0.992 | 0.992 / 0.871 | 2603 | 5639 | 28.6 |
| wp7_a1_700km_5m_o2_min | closes at threshold where evaluated (11 of 22) | 1.000 | 0.962 / 0.955 | 0.955 / 0.925 | 2611 | 5841 | 26.1 |
| wp7_a1_700km_40m_o2_min | closes at threshold where evaluated (11 of 22) | 1.000 | 0.990 / 0.970 | 0.985 / 0.822 | 1613 | 5411 | 26.3 |
| wp7_a1_900km_5m_o2_min | does not close | 0.991 | 0.892 / 0.867 | 0.867 / 0.713 | 4396 | 7626 | 27.6 |
| wp7_a1_900km_10m_o2_min | closes at threshold where evaluated (11 of 22) | 0.991 | 0.997 / 0.992 | 0.987 / 0.889 | 2684 | 6474 | 28.3 |
| wp7_a1_900km_20m_o2_min | closes at threshold where evaluated (11 of 22) | 0.991 | 0.997 / 0.975 | 0.987 / 0.798 | 2264 | 5937 | 27.5 |
| wp7_a1_900km_40m_o2_min | does not close | 0.991 | 0.987 / 0.848 | 0.949 / 0.588 | 2229 | 5796 | 26.9 |
| wp7_a1_700km_40m_o2_max | closes at threshold where evaluated (11 of 22) | 1.000 | 1.000 / 0.998 | 0.998 / 0.952 | 1893 | 4317 | 28.5 |
| wp7_a1_900km_5m_o2_max | closes at threshold where evaluated (11 of 22) | 0.999 | 0.990 / 0.987 | 0.985 / 0.934 | 3122 | 5528 | 29.1 |

O3 pairs: 7, of which 4 close in both planes.

---

Run 2026-12-31T21:35:17+00:00.  Provenance is in `manifest.json` next to this file.  Rerunning `tss study trade_space` from the same commit and the same configuration reproduces it.
