# trade_space

Feasibility per cell of the WP7 trade study grid (P1 smoke grid; P2 pilot on IRI scene sets, mode: pilot; P3 full sweep, mode: full)

Status: **partial**.  Work packages: WP7.  Claims: C2.  Requirements: INS-01a, INS-01b, INS-02, INS-03, INS-04, INS-05, INS-07, INS-10, INS-14, SCI-01, SCI-05, SCI-07, SCI-09, SCI-18.

P3 full sweep: 16 cells on IRI scenes (1600 crossed and 0 slice runs planned), 0 Chapman cells, 1600 chain runs, 0.75 h wall on 18 workers (0 min of it scene draws).  SCI-05 and SCI-07 are scored in two steps (coverage of the orbit class, then the weighted share of the scenes that start); INS-10, SCI-01 and SCI-18 are logged.  The 1400 km cells carry the goal-altitude note.  SCI-23 is in scope in O2 cells only.

| Cell | Label | Coverage | SCI-05 thr / goal | SCI-07 thr / goal | sigma no lateral m | sigma with lateral m | CPU-s/run |
|---|---|---|---|---|---|---|---|
| wp7_a1_500km_40m_o1_min | closes at threshold where evaluated (11 of 21) | 1.000 | 1.000 / 1.000 | 1.000 / 0.990 | 1584 | 4752 | 24.1 |
| wp7_a1_700km_40m_o1_min | closes at threshold where evaluated (11 of 21) | 0.998 | 0.989 / 0.916 | 0.979 / 0.694 | 1969 | 6310 | 25.6 |
| wp7_a1_900km_40m_o1_min | does not close | 0.953 | 0.916 / 0.610 | 0.758 / 0.273 | 2200 | 7692 | 27.0 |
| wp7_a1_1400km_40m_o1_min | does not close; goal altitude, expected exceedance | 0.706 | 0.986 / 0.986 | 0.789 / 0.521 | 7848 | 19637 | 28.1 |
| wp7_a1_500km_40m_o1_max | closes at threshold where evaluated (11 of 21) | 1.000 | 1.000 / 1.000 | 1.000 / 1.000 | 1081 | 3312 | 23.6 |
| wp7_a1_700km_40m_o1_max | closes at threshold where evaluated (11 of 21) | 1.000 | 1.000 / 0.990 | 0.990 / 0.990 | 1985 | 4725 | 26.6 |
| wp7_a1_900km_40m_o1_max | closes at threshold where evaluated (11 of 21) | 1.000 | 1.000 / 0.990 | 0.990 / 0.805 | 2496 | 5677 | 27.9 |
| wp7_a1_1400km_40m_o1_max | does not close; goal altitude, expected exceedance | 0.994 | 0.989 / 0.968 | 0.905 / 0.590 | 5214 | 12827 | 30.0 |
| wp7_a1_500km_40m_o2_min | closes at threshold where evaluated (11 of 22) | 1.000 | 1.000 / 0.990 | 1.000 / 0.990 | 1140 | 4018 | 23.8 |
| wp7_a1_700km_40m_o2_min | closes at threshold where evaluated (11 of 22) | 1.000 | 0.990 / 0.969 | 0.980 / 0.685 | 1524 | 5434 | 26.3 |
| wp7_a1_900km_40m_o2_min | does not close | 0.991 | 0.915 / 0.704 | 0.841 / 0.387 | 1993 | 5967 | 27.9 |
| wp7_a1_1400km_40m_o2_min | does not close; goal altitude, expected exceedance | 0.811 | 0.963 / 0.938 | 0.901 / 0.617 | 4027 | 14534 | 29.0 |
| wp7_a1_500km_40m_o2_max | closes at threshold where evaluated (11 of 22) | 1.000 | 1.000 / 1.000 | 1.000 / 1.000 | 892 | 2680 | 24.6 |
| wp7_a1_700km_40m_o2_max | closes at threshold where evaluated (11 of 22) | 1.000 | 0.992 / 0.982 | 0.982 / 0.934 | 1610 | 4115 | 28.4 |
| wp7_a1_900km_40m_o2_max | closes at threshold where evaluated (11 of 22) | 0.999 | 1.000 / 0.990 | 1.000 / 0.674 | 2352 | 5140 | 29.9 |
| wp7_a1_1400km_40m_o2_max | does not close; goal altitude, expected exceedance | 0.996 | 0.958 / 0.937 | 0.821 / 0.432 | 3432 | 10914 | 30.9 |

O3 pairs: 8, of which 5 close in both planes.

---

Run 2026-12-29T05:55:18+00:00.  Provenance is in `manifest.json` next to this file.  Rerunning `tss study trade_space` from the same commit and the same configuration reproduces it.
