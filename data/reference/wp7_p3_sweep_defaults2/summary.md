# trade_space

Feasibility per cell of the WP7 trade study grid (P1 smoke grid; P2 pilot on IRI scene sets, mode: pilot; P3 full sweep, mode: full)

Status: **partial**.  Work packages: WP7.  Claims: C2.  Requirements: INS-01a, INS-01b, INS-02, INS-03, INS-04, INS-05, INS-07, INS-10, INS-14, SCI-01, SCI-05, SCI-07, SCI-09, SCI-18.

P3 full sweep: 78 cells on IRI scenes (6400 crossed and 1400 slice runs planned), 16 Chapman cells, 8760 chain runs, 3.95 h wall on 18 workers (0 min of it scene draws).  SCI-05 and SCI-07 are scored in two steps (coverage of the orbit class, then the weighted share of the scenes that start); INS-10, SCI-01 and SCI-18 are logged.  The 1400 km cells carry the goal-altitude note.  SCI-23 is in scope in O2 cells only.

| Cell | Label | Coverage | SCI-05 thr / goal | SCI-07 thr / goal | sigma no lateral m | sigma with lateral m | CPU-s/run |
|---|---|---|---|---|---|---|---|
| wp7_a1_500km_5m_o1_min | closes at threshold where evaluated (11 of 21) | 1.000 | 1.000 / 1.000 | 1.000 / 1.000 | 1740 | 4773 | 23.7 |
| wp7_a1_500km_10m_o1_min | closes at threshold where evaluated (11 of 21) | 1.000 | 1.000 / 1.000 | 1.000 / 1.000 | 1631 | 4737 | 23.5 |
| wp7_a1_500km_20m_o1_min | closes at threshold where evaluated (11 of 21) | 1.000 | 1.000 / 1.000 | 1.000 / 1.000 | 1586 | 4800 | 23.4 |
| wp7_a1_500km_40m_o1_min | closes at threshold where evaluated (11 of 21) | 1.000 | 1.000 / 1.000 | 1.000 / 0.990 | 1584 | 4753 | 23.9 |
| wp7_a1_700km_5m_o1_min | closes at threshold where evaluated (11 of 21) | 0.998 | 0.958 / 0.958 | 0.958 / 0.885 | 2927 | 6749 | 25.1 |
| wp7_a1_700km_10m_o1_min | closes at threshold where evaluated (11 of 21) | 0.998 | 1.000 / 1.000 | 1.000 / 0.978 | 2259 | 6310 | 25.7 |
| wp7_a1_700km_20m_o1_min | closes at threshold where evaluated (11 of 21) | 0.998 | 1.000 / 0.989 | 1.000 / 0.915 | 1979 | 6279 | 25.8 |
| wp7_a1_700km_40m_o1_min | closes at threshold where evaluated (11 of 21) | 0.998 | 1.000 / 0.926 | 0.979 / 0.715 | 1983 | 6280 | 25.7 |
| wp7_a1_900km_5m_o1_min | does not close | 0.953 | 0.831 / 0.789 | 0.779 / 0.631 | 5287 | 10031 | 26.8 |
| wp7_a1_900km_10m_o1_min | closes at threshold where evaluated (11 of 21) | 0.953 | 0.989 / 0.958 | 0.958 / 0.873 | 2843 | 8087 | 27.9 |
| wp7_a1_900km_20m_o1_min | does not close | 0.953 | 0.989 / 0.821 | 0.926 / 0.421 | 2529 | 8117 | 26.9 |
| wp7_a1_900km_40m_o1_min | does not close | 0.953 | 0.947 / 0.673 | 0.821 / 0.326 | 2227 | 7726 | 27.2 |
| wp7_a1_1400km_5m_o1_min | does not close; goal altitude, expected exceedance | 0.706 | 0.917 / 0.917 | 0.750 / 0.500 | 12042 | 15342 | 25.3 |
| wp7_a1_1400km_10m_o1_min | does not close; goal altitude, expected exceedance | 0.706 | 0.790 / 0.726 | 0.629 / 0.403 | 14574 | 23954 | 26.4 |
| wp7_a1_1400km_20m_o1_min | does not close; goal altitude, expected exceedance | 0.706 | 0.943 / 0.843 | 0.743 / 0.471 | 11545 | 22251 | 27.3 |
| wp7_a1_1400km_40m_o1_min | does not close; goal altitude, expected exceedance | 0.706 | 0.986 / 0.986 | 0.789 / 0.521 | 7846 | 19683 | 28.4 |
| wp7_a1_500km_5m_o1_max | closes at threshold where evaluated (11 of 21) | 1.000 | 1.000 / 1.000 | 1.000 / 1.000 | 1159 | 3351 | 22.9 |
| wp7_a1_500km_10m_o1_max | closes at threshold where evaluated (11 of 21) | 1.000 | 1.000 / 1.000 | 1.000 / 1.000 | 1153 | 3333 | 23.3 |
| wp7_a1_500km_20m_o1_max | closes at threshold where evaluated (11 of 21) | 1.000 | 1.000 / 1.000 | 1.000 / 1.000 | 1129 | 3320 | 23.6 |
| wp7_a1_500km_40m_o1_max | closes at threshold where evaluated (11 of 21) | 1.000 | 1.000 / 1.000 | 1.000 / 1.000 | 1081 | 3312 | 23.6 |
| wp7_a1_700km_5m_o1_max | closes at threshold where evaluated (11 of 21) | 1.000 | 1.000 / 0.981 | 0.990 / 0.961 | 2139 | 4785 | 26.2 |
| wp7_a1_700km_10m_o1_max | closes at threshold where evaluated (11 of 21) | 1.000 | 1.000 / 1.000 | 1.000 / 0.990 | 2007 | 4782 | 25.7 |
| wp7_a1_700km_20m_o1_max | closes at threshold where evaluated (11 of 21) | 1.000 | 1.000 / 1.000 | 1.000 / 1.000 | 1944 | 4700 | 25.9 |
| wp7_a1_700km_40m_o1_max | closes at threshold where evaluated (11 of 21) | 1.000 | 1.000 / 0.990 | 0.990 / 0.990 | 1988 | 4725 | 26.3 |
| wp7_a1_900km_5m_o1_max | does not close | 1.000 | 0.949 / 0.949 | 0.949 / 0.928 | 3098 | 6027 | 27.9 |
| wp7_a1_900km_10m_o1_max | closes at threshold where evaluated (11 of 21) | 1.000 | 1.000 / 1.000 | 1.000 / 0.959 | 2747 | 5740 | 27.5 |
| wp7_a1_900km_20m_o1_max | closes at threshold where evaluated (11 of 21) | 1.000 | 1.000 / 1.000 | 1.000 / 0.876 | 2489 | 5676 | 27.6 |
| wp7_a1_900km_40m_o1_max | closes at threshold where evaluated (11 of 21) | 1.000 | 0.990 / 0.979 | 0.979 / 0.815 | 2510 | 5712 | 27.3 |
| wp7_a1_1400km_5m_o1_max | does not close; goal altitude, expected exceedance | 0.994 | 0.947 / 0.868 | 0.855 / 0.526 | 10335 | 16048 | 28.1 |
| wp7_a1_1400km_10m_o1_max | does not close; goal altitude, expected exceedance | 0.994 | 0.957 / 0.957 | 0.936 / 0.660 | 6718 | 14061 | 28.0 |
| wp7_a1_1400km_20m_o1_max | does not close; goal altitude, expected exceedance | 0.994 | 0.979 / 0.958 | 0.937 / 0.663 | 5789 | 13418 | 28.7 |
| wp7_a1_1400km_40m_o1_max | does not close; goal altitude, expected exceedance | 0.994 | 0.989 / 0.968 | 0.905 / 0.569 | 5301 | 12893 | 28.9 |
| wp7_a1_500km_5m_o2_min | closes at threshold where evaluated (11 of 22) | 1.000 | 1.000 / 1.000 | 1.000 / 1.000 | 1369 | 4031 | 24.3 |
| wp7_a1_500km_10m_o2_min | closes at threshold where evaluated (11 of 22) | 1.000 | 1.000 / 1.000 | 1.000 / 0.990 | 1214 | 4064 | 23.7 |
| wp7_a1_500km_20m_o2_min | closes at threshold where evaluated (11 of 22) | 1.000 | 1.000 / 1.000 | 1.000 / 0.990 | 1158 | 4023 | 24.5 |
| wp7_a1_500km_40m_o2_min | closes at threshold where evaluated (11 of 22) | 1.000 | 1.000 / 0.990 | 1.000 / 0.990 | 1139 | 4018 | 24.0 |
| wp7_a1_700km_5m_o2_min | closes at threshold where evaluated (11 of 22) | 1.000 | 0.980 / 0.980 | 0.980 / 0.939 | 2549 | 5847 | 26.6 |
| wp7_a1_700km_10m_o2_min | closes at threshold where evaluated (11 of 22) | 1.000 | 1.000 / 1.000 | 1.000 / 0.960 | 1822 | 5741 | 26.2 |
| wp7_a1_700km_20m_o2_min | closes at threshold where evaluated (11 of 22) | 1.000 | 1.000 / 0.990 | 1.000 / 0.808 | 1555 | 5509 | 26.5 |
| wp7_a1_700km_40m_o2_min | closes at threshold where evaluated (11 of 22) | 1.000 | 0.990 / 0.969 | 0.980 / 0.706 | 1524 | 5410 | 26.2 |
| wp7_a1_900km_5m_o2_min | does not close | 0.991 | 0.926 / 0.884 | 0.873 / 0.789 | 3617 | 6977 | 27.4 |
| wp7_a1_900km_10m_o2_min | closes at threshold where evaluated (11 of 22) | 0.991 | 1.000 / 0.989 | 0.989 / 0.906 | 2396 | 6285 | 28.5 |
| wp7_a1_900km_20m_o2_min | closes at threshold where evaluated (11 of 22) | 0.991 | 0.989 / 0.884 | 0.979 / 0.641 | 2028 | 5951 | 27.8 |
| wp7_a1_900km_40m_o2_min | does not close | 0.991 | 0.947 / 0.746 | 0.873 / 0.419 | 1979 | 5925 | 27.9 |
| wp7_a1_1400km_5m_o2_min | does not close; goal altitude, expected exceedance | 0.811 | 0.829 / 0.829 | 0.829 / 0.543 | 15776 | 19713 | 26.7 |
| wp7_a1_1400km_10m_o2_min | does not close; goal altitude, expected exceedance | 0.811 | 0.926 / 0.827 | 0.741 / 0.531 | 9458 | 18611 | 27.3 |
| wp7_a1_1400km_20m_o2_min | does not close; goal altitude, expected exceedance | 0.811 | 0.975 / 0.951 | 0.864 / 0.593 | 6434 | 16006 | 27.2 |
| wp7_a1_1400km_40m_o2_min | does not close; goal altitude, expected exceedance | 0.811 | 0.963 / 0.938 | 0.901 / 0.605 | 3986 | 14560 | 28.2 |
| wp7_a1_500km_5m_o2_max | closes at threshold where evaluated (11 of 22) | 1.000 | 1.000 / 1.000 | 1.000 / 1.000 | 935 | 2714 | 24.8 |
| wp7_a1_500km_10m_o2_max | closes at threshold where evaluated (11 of 22) | 1.000 | 1.000 / 1.000 | 1.000 / 1.000 | 888 | 2666 | 24.0 |
| wp7_a1_500km_20m_o2_max | closes at threshold where evaluated (11 of 22) | 1.000 | 1.000 / 1.000 | 1.000 / 1.000 | 889 | 2691 | 23.6 |
| wp7_a1_500km_40m_o2_max | closes at threshold where evaluated (11 of 22) | 1.000 | 1.000 / 1.000 | 1.000 / 1.000 | 891 | 2679 | 23.9 |
| wp7_a1_700km_5m_o2_max | closes at threshold where evaluated (11 of 22) | 1.000 | 1.000 / 1.000 | 1.000 / 0.959 | 1985 | 4341 | 27.7 |
| wp7_a1_700km_10m_o2_max | closes at threshold where evaluated (11 of 22) | 1.000 | 1.000 / 1.000 | 1.000 / 0.979 | 1660 | 4196 | 28.1 |
| wp7_a1_700km_20m_o2_max | closes at threshold where evaluated (11 of 22) | 1.000 | 1.000 / 1.000 | 1.000 / 0.990 | 1526 | 4050 | 27.7 |
| wp7_a1_700km_40m_o2_max | closes at threshold where evaluated (11 of 22) | 1.000 | 0.992 / 0.982 | 0.982 / 0.934 | 1606 | 4113 | 28.1 |
| wp7_a1_900km_5m_o2_max | closes at threshold where evaluated (11 of 22) | 0.999 | 0.989 / 0.989 | 0.989 / 0.937 | 2905 | 5218 | 28.8 |
| wp7_a1_900km_10m_o2_max | closes at threshold where evaluated (11 of 22) | 0.999 | 1.000 / 1.000 | 1.000 / 0.947 | 2424 | 5100 | 29.4 |
| wp7_a1_900km_20m_o2_max | closes at threshold where evaluated (11 of 22) | 0.999 | 1.000 / 1.000 | 1.000 / 0.842 | 2177 | 4918 | 29.3 |
| wp7_a1_900km_40m_o2_max | closes at threshold where evaluated (11 of 22) | 0.999 | 1.000 / 0.990 | 1.000 / 0.674 | 2339 | 5127 | 29.2 |
| wp7_a1_1400km_5m_o2_max | does not close; goal altitude, expected exceedance | 0.996 | 1.000 / 0.965 | 0.929 / 0.553 | 7199 | 12821 | 29.7 |
| wp7_a1_1400km_10m_o2_max | does not close; goal altitude, expected exceedance | 0.996 | 1.000 / 1.000 | 0.947 / 0.607 | 4676 | 12183 | 29.4 |
| wp7_a1_1400km_20m_o2_max | does not close; goal altitude, expected exceedance | 0.996 | 1.000 / 0.958 | 0.947 / 0.579 | 4026 | 11591 | 30.1 |
| wp7_a1_1400km_40m_o2_max | does not close; goal altitude, expected exceedance | 0.996 | 0.958 / 0.937 | 0.832 / 0.432 | 3395 | 10918 | 31.2 |
| wp7_a1_900km_5m_o1_min_p0.1w | does not close | 0.953 | 0.368 / 0.321 | 0.337 / 0.214 | 12423 | 13962 | 25.9 |
| wp7_a1_900km_5m_o1_min_p0.25w | does not close | 0.953 | 0.618 / 0.547 | 0.535 / 0.428 | 10817 | 13094 | 25.3 |
| wp7_a1_900km_5m_o1_min_p0.5w | does not close | 0.953 | 0.752 / 0.741 | 0.730 / 0.539 | 8400 | 11441 | 25.9 |
| wp7_a1_900km_5m_o1_min_d13.4ms | does not close | 0.953 | 0.733 / 0.688 | 0.677 / 0.577 | 8022 | 11123 | 26.4 |
| wp7_a1_900km_5m_o1_min_d40.2ms | does not close | 0.953 | 0.895 / 0.852 | 0.863 / 0.695 | 4835 | 9746 | 27.7 |
| wp7_a1_900km_5m_o1_min_sky1e07k | does not close | 0.953 | 0.842 / 0.800 | 0.789 / 0.673 | 5624 | 10138 | 27.0 |
| wp7_a1_900km_5m_o1_min_sky4e07k | does not close | 0.953 | 0.842 / 0.800 | 0.789 / 0.652 | 5551 | 10204 | 26.4 |
| wp7_a1_900km_20m_o1_min_p0.1w | does not close | 0.953 | 1.000 / 0.947 | 0.947 / 0.852 | 3367 | 8742 | 26.8 |
| wp7_a1_900km_20m_o1_min_p0.25w | closes at threshold where evaluated (11 of 21) | 0.953 | 0.989 / 0.979 | 0.979 / 0.895 | 3211 | 8847 | 26.8 |
| wp7_a1_900km_20m_o1_min_p0.5w | closes at threshold where evaluated (11 of 21) | 0.953 | 1.000 / 0.968 | 0.968 / 0.779 | 2958 | 8403 | 26.5 |
| wp7_a1_900km_20m_o1_min_d13.4ms | closes at threshold where evaluated (11 of 21) | 0.953 | 1.000 / 0.979 | 0.979 / 0.895 | 2558 | 8019 | 26.7 |
| wp7_a1_900km_20m_o1_min_d40.2ms | does not close | 0.953 | 0.989 / 0.726 | 0.895 / 0.305 | 2436 | 7909 | 26.6 |
| wp7_a1_900km_20m_o1_min_sky1e07k | does not close | 0.953 | 0.989 / 0.810 | 0.926 / 0.431 | 2477 | 7929 | 26.4 |
| wp7_a1_900km_20m_o1_min_sky4e07k | does not close | 0.953 | 0.989 / 0.800 | 0.926 / 0.421 | 2499 | 8146 | 26.5 |

O3 pairs: 32, of which 20 close in both planes.

---

Run 2026-12-30T22:27:06+00:00.  Provenance is in `manifest.json` next to this file.  Rerunning `tss study trade_space` from the same commit and the same configuration reproduces it.
