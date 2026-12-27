# trade_space

Feasibility per cell of the WP7 trade study grid (P1 smoke grid; P2 pilot on IRI scene sets, mode: pilot; P3 full sweep, mode: full)

Status: **partial**.  Work packages: WP7.  Claims: C2.  Requirements: INS-01a, INS-01b, INS-02, INS-03, INS-04, INS-05, INS-07, INS-10, INS-14, SCI-01, SCI-05, SCI-07, SCI-09, SCI-18.

P3 full sweep: 16 cells on IRI scenes (1600 crossed and 0 slice runs planned), 0 Chapman cells, 1600 chain runs, 0.75 h wall on 18 workers (0 min of it scene draws).  SCI-05 and SCI-07 are scored in two steps (coverage of the orbit class, then the weighted share of the scenes that start); INS-10, SCI-01 and SCI-18 are logged.  The 1400 km cells carry the goal-altitude note.  SCI-23 is in scope in O2 cells only.

| Cell | Label | Coverage | SCI-05 thr / goal | SCI-07 thr / goal | sigma no lateral m | sigma with lateral m | CPU-s/run |
|---|---|---|---|---|---|---|---|
| wp7_a1_500km_40m_o1_min | closes at threshold where evaluated (11 of 21) | 1.000 | 0.970 / 0.970 | 0.970 / 0.970 | 1656 | 4789 | 23.4 |
| wp7_a1_700km_40m_o1_min | does not close | 0.998 | 0.958 / 0.884 | 0.947 / 0.662 | 2077 | 6443 | 24.1 |
| wp7_a1_900km_40m_o1_min | does not close | 0.953 | 0.895 / 0.589 | 0.736 / 0.263 | 2288 | 7769 | 26.3 |
| wp7_a1_1400km_40m_o1_min | does not close; goal altitude, expected exceedance | 0.706 | 0.958 / 0.958 | 0.761 / 0.493 | 8332 | 19980 | 26.3 |
| wp7_a1_500km_40m_o1_max | closes at threshold where evaluated (11 of 21) | 1.000 | 0.999 / 0.999 | 0.999 / 0.999 | 1083 | 3316 | 22.5 |
| wp7_a1_700km_40m_o1_max | does not close | 1.000 | 0.950 / 0.941 | 0.941 / 0.941 | 2056 | 4792 | 25.6 |
| wp7_a1_900km_40m_o1_max | does not close | 1.000 | 0.938 / 0.928 | 0.928 / 0.753 | 2560 | 5731 | 27.0 |
| wp7_a1_1400km_40m_o1_max | does not close; goal altitude, expected exceedance | 0.994 | 0.823 / 0.781 | 0.718 / 0.486 | 5977 | 13324 | 26.9 |
| wp7_a1_500km_40m_o2_min | closes at threshold where evaluated (11 of 22) | 1.000 | 0.990 / 0.980 | 0.990 / 0.980 | 1147 | 4019 | 23.3 |
| wp7_a1_700km_40m_o2_min | does not close | 1.000 | 0.959 / 0.939 | 0.949 / 0.665 | 1566 | 5455 | 24.7 |
| wp7_a1_900km_40m_o2_min | does not close | 0.991 | 0.842 / 0.620 | 0.757 / 0.345 | 2170 | 6164 | 25.9 |
| wp7_a1_1400km_40m_o2_min | does not close; goal altitude, expected exceedance | 0.811 | 0.840 / 0.827 | 0.778 / 0.543 | 4491 | 15276 | 27.0 |
| wp7_a1_500km_40m_o2_max | closes at threshold where evaluated (11 of 22) | 1.000 | 1.000 / 1.000 | 1.000 / 1.000 | 892 | 2680 | 22.5 |
| wp7_a1_700km_40m_o2_max | closes at threshold where evaluated (11 of 22) | 1.000 | 0.971 / 0.961 | 0.961 / 0.914 | 1618 | 4114 | 27.1 |
| wp7_a1_900km_40m_o2_max | does not close | 0.999 | 0.958 / 0.915 | 0.926 / 0.600 | 2468 | 5188 | 28.6 |
| wp7_a1_1400km_40m_o2_max | does not close; goal altitude, expected exceedance | 0.996 | 0.569 / 0.527 | 0.474 / 0.285 | 4743 | 11914 | 27.8 |

O3 pairs: 8, of which 2 close in both planes.

---

Run 2026-12-27T16:17:20+00:00.  Provenance is in `manifest.json` next to this file.  Rerunning `tss study trade_space` from the same commit and the same configuration reproduces it.
