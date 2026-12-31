# trade_space

Feasibility per cell of the WP7 trade study grid (P1 smoke grid; P2 pilot on IRI scene sets, mode: pilot; P3 full sweep, mode: full)

Status: **partial**.  Work packages: WP7.  Claims: C2.  Requirements: INS-01a, INS-01b, INS-02, INS-03, INS-04, INS-05, INS-07, INS-10, INS-14, SCI-01, SCI-05, SCI-07, SCI-09, SCI-18.

P3 full sweep: 32 cells on IRI scenes (3200 crossed and 0 slice runs planned), 0 Chapman cells, 3200 chain runs, 1.59 h wall on 18 workers (0 min of it scene draws).  SCI-05 and SCI-07 are scored in two steps (coverage of the orbit class, then the weighted share of the scenes that start); INS-10, SCI-01 and SCI-18 are logged.  The 1400 km cells carry the goal-altitude note.  SCI-23 is in scope in O2 cells only.

| Cell | Label | Coverage | SCI-05 thr / goal | SCI-07 thr / goal | sigma no lateral m | sigma with lateral m | CPU-s/run |
|---|---|---|---|---|---|---|---|
| wp7_a1_700km_5m_o1_min | does not close | 0.998 | 0.926 / 0.916 | 0.916 / 0.874 | 3350 | 7017 | 26.0 |
| wp7_a1_700km_10m_o1_min | closes at threshold where evaluated (11 of 21) | 0.998 | 1.000 / 1.000 | 1.000 / 0.978 | 2469 | 6298 | 26.1 |
| wp7_a1_700km_20m_o1_min | closes at threshold where evaluated (11 of 21) | 0.998 | 1.000 / 0.989 | 1.000 / 0.906 | 2037 | 6207 | 26.0 |
| wp7_a1_700km_40m_o1_min | closes at threshold where evaluated (11 of 21) | 0.998 | 1.000 / 0.958 | 0.989 / 0.862 | 2071 | 6176 | 26.3 |
| wp7_a1_900km_5m_o1_min | does not close | 0.953 | 0.854 / 0.820 | 0.809 / 0.584 | 7528 | 10930 | 27.4 |
| wp7_a1_900km_10m_o1_min | closes at threshold where evaluated (11 of 21) | 0.953 | 0.989 / 0.958 | 0.958 / 0.853 | 3270 | 8441 | 27.8 |
| wp7_a1_900km_20m_o1_min | closes at threshold where evaluated (11 of 21) | 0.953 | 1.000 / 0.958 | 0.958 / 0.726 | 2882 | 8232 | 27.4 |
| wp7_a1_900km_40m_o1_min | closes at threshold where evaluated (11 of 21) | 0.953 | 0.989 / 0.852 | 0.958 / 0.600 | 2575 | 8339 | 26.9 |
| wp7_a1_700km_5m_o1_max | closes at threshold where evaluated (11 of 21) | 1.000 | 0.990 / 0.970 | 0.980 / 0.970 | 2283 | 4900 | 27.3 |
| wp7_a1_700km_10m_o1_max | closes at threshold where evaluated (11 of 21) | 1.000 | 1.000 / 1.000 | 1.000 / 0.990 | 2074 | 4828 | 27.4 |
| wp7_a1_700km_20m_o1_max | closes at threshold where evaluated (11 of 21) | 1.000 | 1.000 / 1.000 | 1.000 / 0.990 | 2077 | 4832 | 27.6 |
| wp7_a1_700km_40m_o1_max | closes at threshold where evaluated (11 of 21) | 1.000 | 1.000 / 1.000 | 1.000 / 0.990 | 2111 | 4739 | 28.1 |
| wp7_a1_900km_5m_o1_max | does not close | 1.000 | 0.938 / 0.938 | 0.938 / 0.918 | 3453 | 6240 | 29.3 |
| wp7_a1_900km_10m_o1_max | closes at threshold where evaluated (11 of 21) | 1.000 | 1.000 / 1.000 | 1.000 / 0.959 | 2977 | 5922 | 29.0 |
| wp7_a1_900km_20m_o1_max | closes at threshold where evaluated (11 of 21) | 1.000 | 1.000 / 1.000 | 1.000 / 0.927 | 2730 | 5845 | 28.5 |
| wp7_a1_900km_40m_o1_max | closes at threshold where evaluated (11 of 21) | 1.000 | 0.990 / 0.990 | 0.990 / 0.897 | 2520 | 5727 | 29.3 |
| wp7_a1_700km_5m_o2_min | closes at threshold where evaluated (11 of 22) | 1.000 | 0.959 / 0.959 | 0.959 / 0.929 | 2768 | 6030 | 27.0 |
| wp7_a1_700km_10m_o2_min | closes at threshold where evaluated (11 of 22) | 1.000 | 1.000 / 1.000 | 1.000 / 0.970 | 2180 | 5707 | 27.4 |
| wp7_a1_700km_20m_o2_min | closes at threshold where evaluated (11 of 22) | 1.000 | 1.000 / 1.000 | 1.000 / 0.899 | 1773 | 5509 | 27.3 |
| wp7_a1_700km_40m_o2_min | closes at threshold where evaluated (11 of 22) | 1.000 | 1.000 / 0.969 | 0.990 / 0.818 | 1642 | 5501 | 27.5 |
| wp7_a1_900km_5m_o2_min | does not close | 0.991 | 0.893 / 0.850 | 0.850 / 0.745 | 4787 | 7869 | 28.7 |
| wp7_a1_900km_10m_o2_min | closes at threshold where evaluated (11 of 22) | 0.991 | 1.000 / 0.979 | 0.979 / 0.895 | 2775 | 6325 | 29.6 |
| wp7_a1_900km_20m_o2_min | closes at threshold where evaluated (11 of 22) | 0.991 | 1.000 / 0.989 | 0.989 / 0.768 | 2358 | 6084 | 28.9 |
| wp7_a1_900km_40m_o2_min | closes at threshold where evaluated (11 of 22) | 0.991 | 1.000 / 0.894 | 0.979 / 0.504 | 2382 | 5687 | 28.8 |
| wp7_a1_700km_5m_o2_max | closes at threshold where evaluated (11 of 22) | 1.000 | 1.000 / 1.000 | 1.000 / 0.979 | 2123 | 4501 | 29.3 |
| wp7_a1_700km_10m_o2_max | closes at threshold where evaluated (11 of 22) | 1.000 | 1.000 / 1.000 | 1.000 / 1.000 | 1863 | 4273 | 29.5 |
| wp7_a1_700km_20m_o2_max | closes at threshold where evaluated (11 of 22) | 1.000 | 1.000 / 1.000 | 1.000 / 0.979 | 1789 | 4186 | 29.2 |
| wp7_a1_700km_40m_o2_max | closes at threshold where evaluated (11 of 22) | 1.000 | 1.000 / 0.990 | 1.000 / 0.940 | 1757 | 4208 | 29.7 |
| wp7_a1_900km_5m_o2_max | closes at threshold where evaluated (11 of 22) | 0.999 | 0.989 / 0.989 | 0.989 / 0.958 | 3090 | 5400 | 29.8 |
| wp7_a1_900km_10m_o2_max | closes at threshold where evaluated (11 of 22) | 0.999 | 1.000 / 1.000 | 1.000 / 0.958 | 2731 | 5345 | 30.0 |
| wp7_a1_900km_20m_o2_max | closes at threshold where evaluated (11 of 22) | 0.999 | 1.000 / 1.000 | 1.000 / 0.895 | 2489 | 5059 | 30.5 |
| wp7_a1_900km_40m_o2_max | closes at threshold where evaluated (11 of 22) | 0.999 | 1.000 / 0.979 | 1.000 / 0.853 | 2684 | 5332 | 30.7 |

O3 pairs: 16, of which 13 close in both planes.

---

Run 2026-12-31T18:12:21+00:00.  Provenance is in `manifest.json` next to this file.  Rerunning `tss study trade_space` from the same commit and the same configuration reproduces it.
