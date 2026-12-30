# trade_space

Feasibility per cell of the WP7 trade study grid (P1 smoke grid; P2 pilot on IRI scene sets, mode: pilot; P3 full sweep, mode: full)

Status: **partial**.  Work packages: WP7.  Claims: C2.  Requirements: INS-01a, INS-01b, INS-02, INS-03, INS-04, INS-05, INS-07, INS-10, INS-14, SCI-01, SCI-05, SCI-07, SCI-09, SCI-18.

P3 full sweep: 16 cells on IRI scenes (1600 crossed and 0 slice runs planned), 0 Chapman cells, 1600 chain runs, 0.74 h wall on 18 workers (0 min of it scene draws).  SCI-05 and SCI-07 are scored in two steps (coverage of the orbit class, then the weighted share of the scenes that start); INS-10, SCI-01 and SCI-18 are logged.  The 1400 km cells carry the goal-altitude note.  SCI-23 is in scope in O2 cells only.

| Cell | Label | Coverage | SCI-05 thr / goal | SCI-07 thr / goal | sigma no lateral m | sigma with lateral m | CPU-s/run |
|---|---|---|---|---|---|---|---|
| wp7_a1_500km_40m_o1_min | closes at threshold where evaluated (11 of 21) | 1.000 | 1.000 / 1.000 | 1.000 / 0.990 | 1584 | 4752 | 24.4 |
| wp7_a1_700km_40m_o1_min | closes at threshold where evaluated (11 of 21) | 0.998 | 1.000 / 0.926 | 0.979 / 0.715 | 1992 | 6284 | 25.5 |
| wp7_a1_900km_40m_o1_min | does not close | 0.953 | 0.947 / 0.673 | 0.821 / 0.326 | 2231 | 7733 | 26.9 |
| wp7_a1_1400km_40m_o1_min | does not close; goal altitude, expected exceedance | 0.706 | 0.986 / 0.986 | 0.789 / 0.521 | 7851 | 19684 | 26.9 |
| wp7_a1_500km_40m_o1_max | closes at threshold where evaluated (11 of 21) | 1.000 | 1.000 / 1.000 | 1.000 / 1.000 | 1081 | 3312 | 24.0 |
| wp7_a1_700km_40m_o1_max | closes at threshold where evaluated (11 of 21) | 1.000 | 1.000 / 0.990 | 0.990 / 0.990 | 1990 | 4730 | 26.1 |
| wp7_a1_900km_40m_o1_max | closes at threshold where evaluated (11 of 21) | 1.000 | 0.990 / 0.979 | 0.979 / 0.815 | 2518 | 5722 | 27.1 |
| wp7_a1_1400km_40m_o1_max | does not close; goal altitude, expected exceedance | 0.994 | 0.989 / 0.968 | 0.905 / 0.569 | 5302 | 12893 | 28.7 |
| wp7_a1_500km_40m_o2_min | closes at threshold where evaluated (11 of 22) | 1.000 | 1.000 / 0.990 | 1.000 / 0.990 | 1140 | 4018 | 23.1 |
| wp7_a1_700km_40m_o2_min | closes at threshold where evaluated (11 of 22) | 1.000 | 0.990 / 0.969 | 0.980 / 0.706 | 1528 | 5415 | 25.4 |
| wp7_a1_900km_40m_o2_min | does not close | 0.991 | 0.947 / 0.746 | 0.873 / 0.419 | 1983 | 5933 | 27.4 |
| wp7_a1_1400km_40m_o2_min | does not close; goal altitude, expected exceedance | 0.811 | 0.963 / 0.938 | 0.901 / 0.605 | 3992 | 14540 | 28.4 |
| wp7_a1_500km_40m_o2_max | closes at threshold where evaluated (11 of 22) | 1.000 | 1.000 / 1.000 | 1.000 / 1.000 | 892 | 2680 | 24.0 |
| wp7_a1_700km_40m_o2_max | closes at threshold where evaluated (11 of 22) | 1.000 | 0.992 / 0.982 | 0.982 / 0.934 | 1610 | 4115 | 28.2 |
| wp7_a1_900km_40m_o2_max | closes at threshold where evaluated (11 of 22) | 0.999 | 1.000 / 0.990 | 1.000 / 0.674 | 2352 | 5140 | 29.4 |
| wp7_a1_1400km_40m_o2_max | does not close; goal altitude, expected exceedance | 0.996 | 0.958 / 0.937 | 0.832 / 0.432 | 3399 | 10946 | 29.5 |

O3 pairs: 8, of which 5 close in both planes.

---

Run 2026-12-29T15:29:05+00:00.  Provenance is in `manifest.json` next to this file.  Rerunning `tss study trade_space` from the same commit and the same configuration reproduces it.
