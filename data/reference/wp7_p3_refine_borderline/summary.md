# trade_space

Feasibility per cell of the WP7 trade study grid (P1 smoke grid; P2 pilot on IRI scene sets, mode: pilot; P3 full sweep, mode: full)

Status: **partial**.  Work packages: WP7.  Claims: C2.  Requirements: INS-01a, INS-01b, INS-02, INS-03, INS-04, INS-05, INS-07, INS-10, INS-14, SCI-01, SCI-05, SCI-07, SCI-09, SCI-18.

P3 full sweep: 17 cells on IRI scenes (6800 crossed and 0 slice runs planned), 0 Chapman cells, 6800 chain runs, 3.31 h wall on 18 workers (14 min of it scene draws).  SCI-05 and SCI-07 are scored in two steps (coverage of the orbit class, then the weighted share of the scenes that start); INS-10, SCI-01 and SCI-18 are logged.  The 1400 km cells carry the goal-altitude note.  SCI-23 is in scope in O2 cells only.

| Cell | Label | Coverage | SCI-05 thr / goal | SCI-07 thr / goal | sigma no lateral m | sigma with lateral m | CPU-s/run |
|---|---|---|---|---|---|---|---|
| wp7_a1_700km_5m_o1_min | does not close | 0.998 | 0.962 / 0.937 | 0.937 / 0.881 | 2896 | 6873 | 23.3 |
| wp7_a1_700km_40m_o1_min | closes at threshold where evaluated (11 of 21) | 0.998 | 0.987 / 0.954 | 0.975 / 0.732 | 2074 | 6482 | 23.5 |
| wp7_a1_900km_10m_o1_min | does not close | 0.953 | 0.987 / 0.958 | 0.942 / 0.809 | 2931 | 7959 | 25.6 |
| wp7_a1_900km_20m_o1_min | does not close | 0.953 | 0.992 / 0.864 | 0.924 / 0.478 | 2481 | 7709 | 25.8 |
| wp7_a1_900km_40m_o1_min | does not close | 0.953 | 0.932 / 0.685 | 0.801 / 0.331 | 2456 | 7544 | 25.8 |
| wp7_a1_700km_5m_o1_max | closes at threshold where evaluated (11 of 21) | 1.000 | 0.997 / 0.992 | 0.992 / 0.990 | 2157 | 4619 | 26.8 |
| wp7_a1_700km_40m_o1_max | closes at threshold where evaluated (11 of 21) | 1.000 | 0.995 / 0.990 | 0.990 / 0.965 | 1937 | 4521 | 27.3 |
| wp7_a1_900km_5m_o1_max | closes at threshold where evaluated (11 of 21) | 1.000 | 0.975 / 0.975 | 0.975 / 0.927 | 3098 | 5991 | 28.7 |
| wp7_a1_900km_40m_o1_max | closes at threshold where evaluated (11 of 21) | 1.000 | 0.995 / 0.992 | 0.990 / 0.831 | 2412 | 5626 | 29.0 |
| wp7_a1_700km_5m_o2_min | closes at threshold where evaluated (11 of 22) | 1.000 | 0.982 / 0.975 | 0.980 / 0.957 | 2453 | 5867 | 26.1 |
| wp7_a1_700km_40m_o2_min | closes at threshold where evaluated (11 of 22) | 1.000 | 0.990 / 0.930 | 0.970 / 0.709 | 1473 | 5375 | 26.3 |
| wp7_a1_900km_5m_o2_min | does not close | 0.991 | 0.942 / 0.919 | 0.914 / 0.772 | 3523 | 7163 | 28.3 |
| wp7_a1_900km_10m_o2_min | closes at threshold where evaluated (11 of 22) | 0.991 | 1.000 / 0.997 | 0.997 / 0.871 | 2346 | 6275 | 28.3 |
| wp7_a1_900km_20m_o2_min | closes at threshold where evaluated (11 of 22) | 0.991 | 0.990 / 0.889 | 0.967 / 0.613 | 1929 | 5990 | 27.9 |
| wp7_a1_900km_40m_o2_min | does not close | 0.991 | 0.919 / 0.762 | 0.863 / 0.385 | 1860 | 5861 | 27.6 |
| wp7_a1_700km_40m_o2_max | closes at threshold where evaluated (11 of 22) | 1.000 | 0.992 / 0.987 | 0.987 / 0.935 | 1599 | 4159 | 29.2 |
| wp7_a1_900km_5m_o2_max | closes at threshold where evaluated (11 of 22) | 0.999 | 0.992 / 0.990 | 0.990 / 0.944 | 2812 | 5298 | 29.5 |

O3 pairs: 7, of which 3 close in both planes.

---

Run 2026-12-31T04:56:08+00:00.  Provenance is in `manifest.json` next to this file.  Rerunning `tss study trade_space` from the same commit and the same configuration reproduces it.
