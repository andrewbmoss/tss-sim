# trade_space

Feasibility per cell of the WP7 trade study grid (P1 smoke grid; P2 pilot on IRI scene sets, mode: pilot; P3 full sweep, mode: full)

Status: **partial**.  Work packages: WP7.  Claims: C2.  Requirements: INS-01a, INS-01b, INS-02, INS-03, INS-04, INS-05, INS-07, INS-10, INS-14, SCI-01, SCI-05, SCI-07, SCI-09, SCI-18.

P3 full sweep: 78 cells on IRI scenes (6400 crossed and 1400 slice runs planned), 16 Chapman cells, 8760 chain runs, 4.57 h wall on 18 workers (29 min of it scene draws).  SCI-05 and SCI-07 are scored in two steps (coverage of the orbit class, then the weighted share of the scenes that start); INS-10, SCI-01 and SCI-18 are logged.  The 1400 km cells carry the goal-altitude note.  SCI-23 is in scope in O2 cells only.

| Cell | Label | Coverage | SCI-05 thr / goal | SCI-07 thr / goal | sigma no lateral m | sigma with lateral m | CPU-s/run |
|---|---|---|---|---|---|---|---|
| wp7_a1_500km_5m_o1_min | closes at threshold where evaluated (11 of 21) | 1.000 | 1.000 / 1.000 | 1.000 / 1.000 | 1743 | 4771 | 22.3 |
| wp7_a1_500km_10m_o1_min | closes at threshold where evaluated (11 of 21) | 1.000 | 1.000 / 1.000 | 1.000 / 1.000 | 1636 | 4737 | 23.2 |
| wp7_a1_500km_20m_o1_min | closes at threshold where evaluated (11 of 21) | 1.000 | 1.000 / 1.000 | 1.000 / 1.000 | 1587 | 4800 | 23.0 |
| wp7_a1_500km_40m_o1_min | does not close | 1.000 | 0.920 / 0.920 | 0.920 / 0.920 | 1798 | 4931 | 24.5 |
| wp7_a1_700km_5m_o1_min | closes at threshold where evaluated (11 of 21) | 0.998 | 0.958 / 0.958 | 0.958 / 0.906 | 2939 | 6727 | 24.7 |
| wp7_a1_700km_10m_o1_min | closes at threshold where evaluated (11 of 21) | 0.998 | 0.989 / 0.989 | 0.989 / 0.957 | 2265 | 6310 | 24.7 |
| wp7_a1_700km_20m_o1_min | closes at threshold where evaluated (11 of 21) | 0.998 | 1.000 / 0.989 | 1.000 / 0.915 | 1961 | 6262 | 24.4 |
| wp7_a1_700km_40m_o1_min | does not close | 0.998 | 0.851 / 0.778 | 0.841 / 0.577 | 2723 | 7136 | 23.6 |
| wp7_a1_900km_5m_o1_min | does not close | 0.953 | 0.831 / 0.789 | 0.779 / 0.620 | 5341 | 10031 | 25.4 |
| wp7_a1_900km_10m_o1_min | closes at threshold where evaluated (11 of 21) | 0.953 | 1.000 / 0.968 | 0.968 / 0.842 | 2842 | 8114 | 26.4 |
| wp7_a1_900km_20m_o1_min | does not close | 0.953 | 0.979 / 0.758 | 0.916 / 0.389 | 2602 | 8085 | 24.8 |
| wp7_a1_900km_40m_o1_min | does not close | 0.953 | 0.842 / 0.536 | 0.684 / 0.252 | 2591 | 8269 | 25.7 |
| wp7_a1_1400km_5m_o1_min | does not close; goal altitude, expected exceedance | 0.706 | 0.917 / 0.917 | 0.833 / 0.583 | 11791 | 14984 | 23.9 |
| wp7_a1_1400km_10m_o1_min | does not close; goal altitude, expected exceedance | 0.706 | 0.790 / 0.726 | 0.629 / 0.403 | 14258 | 23750 | 24.3 |
| wp7_a1_1400km_20m_o1_min | does not close; goal altitude, expected exceedance | 0.706 | 0.943 / 0.843 | 0.757 / 0.486 | 11334 | 22038 | 26.3 |
| wp7_a1_1400km_40m_o1_min | does not close; goal altitude, expected exceedance | 0.706 | 0.944 / 0.944 | 0.746 / 0.493 | 8511 | 20157 | 26.6 |
| wp7_a1_500km_5m_o1_max | closes at threshold where evaluated (11 of 21) | 1.000 | 1.000 / 1.000 | 1.000 / 1.000 | 1159 | 3353 | 22.5 |
| wp7_a1_500km_10m_o1_max | closes at threshold where evaluated (11 of 21) | 1.000 | 1.000 / 0.990 | 0.990 / 0.990 | 1154 | 3332 | 23.3 |
| wp7_a1_500km_20m_o1_max | closes at threshold where evaluated (11 of 21) | 1.000 | 0.990 / 0.990 | 0.990 / 0.990 | 1123 | 3319 | 22.6 |
| wp7_a1_500km_40m_o1_max | closes at threshold where evaluated (11 of 21) | 1.000 | 0.966 / 0.966 | 0.966 / 0.966 | 1126 | 3375 | 22.7 |
| wp7_a1_700km_5m_o1_max | closes at threshold where evaluated (11 of 21) | 1.000 | 1.000 / 0.981 | 0.990 / 0.961 | 2145 | 4792 | 25.3 |
| wp7_a1_700km_10m_o1_max | closes at threshold where evaluated (11 of 21) | 1.000 | 1.000 / 1.000 | 1.000 / 0.990 | 2008 | 4785 | 25.4 |
| wp7_a1_700km_20m_o1_max | closes at threshold where evaluated (11 of 21) | 1.000 | 0.970 / 0.970 | 0.970 / 0.970 | 1967 | 4717 | 26.2 |
| wp7_a1_700km_40m_o1_max | does not close | 1.000 | 0.920 / 0.910 | 0.910 / 0.910 | 2191 | 4946 | 25.2 |
| wp7_a1_900km_5m_o1_max | does not close | 1.000 | 0.949 / 0.949 | 0.949 / 0.928 | 3135 | 6041 | 29.0 |
| wp7_a1_900km_10m_o1_max | closes at threshold where evaluated (11 of 21) | 1.000 | 1.000 / 1.000 | 1.000 / 0.959 | 2765 | 5765 | 28.1 |
| wp7_a1_900km_20m_o1_max | closes at threshold where evaluated (11 of 21) | 1.000 | 1.000 / 1.000 | 1.000 / 0.876 | 2483 | 5663 | 30.0 |
| wp7_a1_900km_40m_o1_max | does not close | 1.000 | 0.824 / 0.814 | 0.814 / 0.680 | 2994 | 6135 | 29.3 |
| wp7_a1_1400km_5m_o1_max | does not close; goal altitude, expected exceedance | 0.994 | 0.947 / 0.868 | 0.855 / 0.526 | 10423 | 16106 | 29.1 |
| wp7_a1_1400km_10m_o1_max | does not close; goal altitude, expected exceedance | 0.994 | 0.947 / 0.947 | 0.936 / 0.670 | 6761 | 14098 | 30.2 |
| wp7_a1_1400km_20m_o1_max | does not close; goal altitude, expected exceedance | 0.994 | 0.928 / 0.907 | 0.886 / 0.643 | 5816 | 13480 | 30.3 |
| wp7_a1_1400km_40m_o1_max | does not close; goal altitude, expected exceedance | 0.994 | 0.728 / 0.697 | 0.644 / 0.433 | 7902 | 14773 | 29.0 |
| wp7_a1_500km_5m_o2_min | closes at threshold where evaluated (11 of 22) | 1.000 | 1.000 / 1.000 | 1.000 / 1.000 | 1378 | 4031 | 25.6 |
| wp7_a1_500km_10m_o2_min | closes at threshold where evaluated (11 of 22) | 1.000 | 1.000 / 1.000 | 1.000 / 0.990 | 1217 | 4065 | 25.7 |
| wp7_a1_500km_20m_o2_min | closes at threshold where evaluated (11 of 22) | 1.000 | 0.990 / 0.990 | 0.990 / 0.980 | 1162 | 4033 | 25.1 |
| wp7_a1_500km_40m_o2_min | does not close | 1.000 | 0.890 / 0.880 | 0.890 / 0.880 | 1256 | 4314 | 25.2 |
| wp7_a1_700km_5m_o2_min | closes at threshold where evaluated (11 of 22) | 1.000 | 0.980 / 0.980 | 0.980 / 0.939 | 2577 | 5881 | 27.2 |
| wp7_a1_700km_10m_o2_min | closes at threshold where evaluated (11 of 22) | 1.000 | 0.990 / 0.980 | 0.980 / 0.939 | 1851 | 5735 | 26.8 |
| wp7_a1_700km_20m_o2_min | closes at threshold where evaluated (11 of 22) | 1.000 | 1.000 / 0.990 | 1.000 / 0.808 | 1556 | 5510 | 27.7 |
| wp7_a1_700km_40m_o2_min | does not close | 1.000 | 0.849 / 0.829 | 0.839 / 0.565 | 1803 | 6035 | 28.5 |
| wp7_a1_900km_5m_o2_min | does not close | 0.991 | 0.926 / 0.873 | 0.873 / 0.768 | 3649 | 7028 | 29.6 |
| wp7_a1_900km_10m_o2_min | closes at threshold where evaluated (11 of 22) | 0.991 | 0.990 / 0.979 | 0.979 / 0.896 | 2427 | 6304 | 28.5 |
| wp7_a1_900km_20m_o2_min | does not close | 0.991 | 0.969 / 0.831 | 0.948 / 0.579 | 2079 | 5963 | 26.2 |
| wp7_a1_900km_40m_o2_min | does not close | 0.991 | 0.716 / 0.515 | 0.653 / 0.293 | 2541 | 6818 | 26.0 |
| wp7_a1_1400km_5m_o2_min | does not close; goal altitude, expected exceedance | 0.811 | 0.906 / 0.906 | 0.906 / 0.594 | 15099 | 18928 | 24.7 |
| wp7_a1_1400km_10m_o2_min | does not close; goal altitude, expected exceedance | 0.811 | 0.889 / 0.790 | 0.704 / 0.494 | 9499 | 18642 | 27.8 |
| wp7_a1_1400km_20m_o2_min | does not close; goal altitude, expected exceedance | 0.811 | 0.975 / 0.951 | 0.864 / 0.593 | 6542 | 16116 | 26.3 |
| wp7_a1_1400km_40m_o2_min | does not close; goal altitude, expected exceedance | 0.811 | 0.753 / 0.741 | 0.691 / 0.506 | 5558 | 16731 | 26.3 |
| wp7_a1_500km_5m_o2_max | closes at threshold where evaluated (11 of 22) | 1.000 | 1.000 / 1.000 | 1.000 / 1.000 | 938 | 2714 | 23.1 |
| wp7_a1_500km_10m_o2_max | closes at threshold where evaluated (11 of 22) | 1.000 | 1.000 / 1.000 | 1.000 / 1.000 | 889 | 2666 | 23.9 |
| wp7_a1_500km_20m_o2_max | closes at threshold where evaluated (11 of 22) | 1.000 | 1.000 / 1.000 | 1.000 / 1.000 | 891 | 2691 | 23.0 |
| wp7_a1_500km_40m_o2_max | closes at threshold where evaluated (11 of 22) | 1.000 | 0.956 / 0.956 | 0.956 / 0.956 | 913 | 2785 | 23.8 |
| wp7_a1_700km_5m_o2_max | closes at threshold where evaluated (11 of 22) | 1.000 | 1.000 / 1.000 | 1.000 / 0.969 | 1997 | 4333 | 26.0 |
| wp7_a1_700km_10m_o2_max | closes at threshold where evaluated (11 of 22) | 1.000 | 1.000 / 1.000 | 1.000 / 0.979 | 1668 | 4198 | 27.6 |
| wp7_a1_700km_20m_o2_max | closes at threshold where evaluated (11 of 22) | 1.000 | 0.979 / 0.969 | 0.969 / 0.959 | 1545 | 4061 | 26.4 |
| wp7_a1_700km_40m_o2_max | does not close | 1.000 | 0.858 / 0.858 | 0.858 / 0.811 | 1840 | 4516 | 26.4 |
| wp7_a1_900km_5m_o2_max | closes at threshold where evaluated (11 of 22) | 0.999 | 0.989 / 0.989 | 0.989 / 0.937 | 2945 | 5237 | 27.1 |
| wp7_a1_900km_10m_o2_max | closes at threshold where evaluated (11 of 22) | 0.999 | 1.000 / 1.000 | 1.000 / 0.958 | 2439 | 5116 | 28.4 |
| wp7_a1_900km_20m_o2_max | does not close | 0.999 | 0.958 / 0.937 | 0.937 / 0.779 | 2233 | 4946 | 26.9 |
| wp7_a1_900km_40m_o2_max | does not close | 0.999 | 0.789 / 0.757 | 0.768 / 0.515 | 3320 | 5759 | 27.7 |
| wp7_a1_1400km_5m_o2_max | does not close; goal altitude, expected exceedance | 0.996 | 0.988 / 0.953 | 0.918 / 0.530 | 7258 | 12865 | 27.0 |
| wp7_a1_1400km_10m_o2_max | does not close; goal altitude, expected exceedance | 0.996 | 0.947 / 0.947 | 0.894 / 0.575 | 4642 | 12133 | 27.8 |
| wp7_a1_1400km_20m_o2_max | does not close; goal altitude, expected exceedance | 0.996 | 0.863 / 0.821 | 0.811 / 0.484 | 4223 | 11859 | 28.1 |
| wp7_a1_1400km_40m_o2_max | does not close; goal altitude, expected exceedance | 0.996 | 0.463 / 0.421 | 0.400 / 0.232 | 7448 | 13866 | 28.2 |
| wp7_a1_900km_5m_o1_min_p0.1w | does not close | 0.953 | 0.427 / 0.391 | 0.409 / 0.267 | 12033 | 13430 | 24.4 |
| wp7_a1_900km_5m_o1_min_p0.25w | does not close | 0.953 | 0.654 / 0.579 | 0.579 / 0.431 | 10793 | 13004 | 24.5 |
| wp7_a1_900km_5m_o1_min_p0.5w | does not close | 0.953 | 0.761 / 0.750 | 0.738 / 0.511 | 8451 | 11457 | 24.9 |
| wp7_a1_900km_5m_o1_min_d13.4ms | does not close | 0.953 | 0.752 / 0.707 | 0.696 / 0.584 | 8083 | 11034 | 26.2 |
| wp7_a1_900km_5m_o1_min_d40.2ms | does not close | 0.953 | 0.895 / 0.852 | 0.863 / 0.695 | 4826 | 9693 | 26.6 |
| wp7_a1_900km_5m_o1_min_sky1e07k | does not close | 0.953 | 0.842 / 0.800 | 0.789 / 0.642 | 5535 | 10046 | 27.0 |
| wp7_a1_900km_5m_o1_min_sky4e07k | does not close | 0.953 | 0.842 / 0.800 | 0.789 / 0.631 | 5537 | 10191 | 26.1 |
| wp7_a1_900km_20m_o1_min_p0.1w | does not close | 0.953 | 1.000 / 0.947 | 0.947 / 0.863 | 3383 | 8736 | 26.4 |
| wp7_a1_900km_20m_o1_min_p0.25w | closes at threshold where evaluated (11 of 21) | 0.953 | 0.989 / 0.979 | 0.979 / 0.884 | 3211 | 8841 | 26.8 |
| wp7_a1_900km_20m_o1_min_p0.5w | closes at threshold where evaluated (11 of 21) | 0.953 | 1.000 / 0.968 | 0.968 / 0.737 | 2931 | 8353 | 27.0 |
| wp7_a1_900km_20m_o1_min_d13.4ms | closes at threshold where evaluated (11 of 21) | 0.953 | 1.000 / 0.979 | 0.979 / 0.895 | 2538 | 7974 | 26.5 |
| wp7_a1_900km_20m_o1_min_d40.2ms | does not close | 0.953 | 0.968 / 0.663 | 0.852 / 0.284 | 2442 | 7912 | 25.3 |
| wp7_a1_900km_20m_o1_min_sky1e07k | does not close | 0.953 | 0.979 / 0.768 | 0.916 / 0.410 | 2515 | 7933 | 26.9 |
| wp7_a1_900km_20m_o1_min_sky4e07k | does not close | 0.953 | 0.979 / 0.736 | 0.916 / 0.389 | 2579 | 8137 | 24.8 |

O3 pairs: 32, of which 15 close in both planes.

---

Run 2026-12-27T05:59:55+00:00.  Provenance is in `manifest.json` next to this file.  Rerunning `tss study trade_space` from the same commit and the same configuration reproduces it.
