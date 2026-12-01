# isis1_retrieval

WP4 Phase 5: every usable ISIS-1 topside profile through the P4 chain, clutter on and off

Status: **implemented**.  Work packages: WP4, WP8.  Claims: C1, C3.  Requirements: SCI-05, SCI-07, INS-10.

7790 ISIS-1 records (iquality [4, 5, 6, 7, 8, 9]), clutter off, on; 4.17 h wall for this session (0 rows resumed from the checkpoint), 70.88 CPU h in all, on 17 workers.

| Clutter | N (failed) | SCI-05 median (p90, worst) | SCI-05 verdicts | SCI-07 km median (p90, worst) | SCI-07 verdicts | Span N_e error median (p90) | Span reached median (p10) | Coverage gap km median (p90) | O completeness median |
|---|---|---|---|---|---|---|---|---|---|
| off | 7790 (0) | 0.051 (0.352, 126.318) | {'fail': 1487, 'goal': 5666, 'threshold': 637} | 8.3 (30.6, 639.3) | {'fail': 1317, 'goal': 4565, 'threshold': 1908} | 0.038 (0.126) | 1.00 (0.92) | 24 (81) | 0.47 |
| on | 7790 (0) | 0.038 (0.315, 98.531) | {'fail': 1257, 'goal': 6157, 'not_evaluated': 5, 'threshold': 371} | 6.6 (27.0, 576.2) | {'fail': 1112, 'goal': 5324, 'not_evaluated': 5, 'threshold': 1349} | 0.029 (0.104) | 1.00 (0.86) | 14 (105) | 0.40 |

M2 rule for the measured set: median at threshold or better and at least 80% of runs at threshold or better; the measured span is the gate, the full profile (Chapman cap below the scaled heights) is shown beside it.

| Clutter | Scope | Requirement | Median | At threshold or better | Pass |
|---|---|---|---|---|---|
| off | span | SCI-05 | 0.049 | 81.8% | yes |
| off | span | SCI-07 | 7.1 km | 87.3% | yes |
| off | full | SCI-05 | 0.051 | 80.9% | yes |
| off | full | SCI-07 | 8.3 km | 83.1% | yes |
| off | **gate (span, both)** | | | | **pass** |
| on | span | SCI-05 | 0.037 | 84.6% | yes |
| on | span | SCI-07 | 5.6 km | 89.3% | yes |
| on | full | SCI-05 | 0.038 | 83.8% | yes |
| on | full | SCI-07 | 6.6 km | 85.7% | yes |
| on | **gate (span, both)** | | | | **pass** |

By plasma frequency at the spacecraft:

| Clutter | Group | N | SCI-05 median (p90) | SCI-05 span median (p90) | SCI-07 km median (p90) | SCI-07 span km median | Span N_e error median | Coverage gap km median | SCI-05 fails | SCI-05 span fails |
|---|---|---|---|---|---|---|---|---|---|---|
| off | 0-1.5 MHz | 2295 | 0.110 (1.198) | 0.108 (1.153) | 14.8 (94.8) | 12.0 | 0.061 | 28 | 971 | 942 |
| off | 1.5-2.5 MHz | 2570 | 0.057 (0.214) | 0.056 (0.203) | 9.3 (21.9) | 8.3 | 0.045 | 23 | 397 | 376 |
| off | 2.5-4 MHz | 1795 | 0.038 (0.116) | 0.036 (0.113) | 6.4 (15.9) | 5.4 | 0.030 | 21 | 106 | 92 |
| off | >= 4 MHz | 1130 | 0.015 (0.041) | 0.013 (0.037) | 3.1 (7.6) | 2.2 | 0.011 | 23 | 13 | 9 |
| on | 0-1.5 MHz | 2295 | 0.082 (1.261) | 0.078 (1.261) | 12.4 (95.1) | 9.9 | 0.044 | 28 | 849 | 819 |
| on | 1.5-2.5 MHz | 2570 | 0.043 (0.187) | 0.041 (0.170) | 7.4 (20.6) | 6.5 | 0.035 | 17 | 324 | 305 |
| on | 2.5-4 MHz | 1795 | 0.029 (0.071) | 0.027 (0.063) | 5.0 (11.0) | 4.2 | 0.023 | 8 | 71 | 60 |
| on | >= 4 MHz | 1130 | 0.018 (0.033) | 0.016 (0.029) | 3.7 (7.6) | 2.6 | 0.012 | 0 | 13 | 7 |

By stratum:

| Clutter | Group | N | SCI-05 median (p90) | SCI-05 span median (p90) | SCI-07 km median (p90) | SCI-07 span km median | Span N_e error median | Coverage gap km median | SCI-05 fails | SCI-05 span fails |
|---|---|---|---|---|---|---|---|---|---|---|
| off | high/day/high_sun | 593 | 0.054 (0.414) | 0.051 (0.410) | 11.1 (38.3) | 9.8 | 0.044 | 32 | 117 | 116 |
| off | high/day/low_sun | 41 | 0.107 (41.133) | 0.109 (36.803) | 24.0 (437.7) | 20.6 | 0.098 | 72 | 18 | 18 |
| off | high/night/high_sun | 855 | 0.066 (0.919) | 0.061 (0.864) | 11.5 (66.7) | 9.0 | 0.046 | 33 | 269 | 262 |
| off | high/night/low_sun | 34 | 0.090 (6.824) | 0.086 (5.903) | 13.9 (257.2) | 11.8 | 0.074 | 41 | 14 | 14 |
| off | low/day/high_sun | 2136 | 0.036 (0.139) | 0.036 (0.136) | 6.3 (18.2) | 5.5 | 0.027 | 23 | 190 | 172 |
| off | low/night/high_sun | 1626 | 0.052 (0.408) | 0.051 (0.333) | 7.6 (22.4) | 6.6 | 0.038 | 24 | 320 | 298 |
| off | mid/day/high_sun | 1351 | 0.045 (0.175) | 0.043 (0.168) | 7.5 (20.7) | 6.5 | 0.037 | 20 | 162 | 156 |
| off | mid/day/low_sun | 20 | 0.054 (0.361) | 0.054 (0.361) | 9.2 (34.6) | 8.0 | 0.054 | 27 | 4 | 4 |
| off | mid/night/high_sun | 1083 | 0.068 (0.645) | 0.064 (0.583) | 10.0 (47.7) | 8.0 | 0.044 | 23 | 370 | 358 |
| off | mid/night/low_sun | 51 | 0.139 (0.932) | 0.112 (0.961) | 12.3 (74.3) | 11.2 | 0.079 | 18 | 23 | 21 |
| on | high/day/high_sun | 593 | 0.048 (0.417) | 0.045 (0.408) | 10.4 (44.7) | 8.7 | 0.037 | 50 | 106 | 105 |
| on | high/day/low_sun | 41 | 0.083 (41.120) | 0.080 (39.969) | 19.3 (435.5) | 13.4 | 0.064 | 84 | 13 | 13 |
| on | high/night/high_sun | 855 | 0.055 (1.655) | 0.052 (1.713) | 10.1 (156.7) | 8.4 | 0.039 | 54 | 235 | 231 |
| on | high/night/low_sun | 34 | 0.105 (7.427) | 0.081 (6.844) | 14.1 (298.5) | 9.9 | 0.070 | 51 | 14 | 14 |
| on | low/day/high_sun | 2136 | 0.025 (0.106) | 0.023 (0.102) | 4.7 (13.9) | 3.8 | 0.019 | 0 | 136 | 123 |
| on | low/night/high_sun | 1626 | 0.037 (0.377) | 0.036 (0.325) | 5.8 (22.0) | 5.0 | 0.027 | 14 | 313 | 286 |
| on | mid/day/high_sun | 1351 | 0.036 (0.114) | 0.035 (0.110) | 6.5 (16.9) | 5.6 | 0.030 | 1 | 105 | 103 |
| on | mid/day/low_sun | 20 | 0.051 (0.346) | 0.048 (0.319) | 10.1 (42.6) | 10.2 | 0.047 | 47 | 5 | 5 |
| on | mid/night/high_sun | 1083 | 0.053 (0.567) | 0.051 (0.509) | 8.0 (43.5) | 6.5 | 0.037 | 21 | 309 | 292 |
| on | mid/night/low_sun | 51 | 0.129 (1.003) | 0.111 (1.078) | 12.0 (70.4) | 10.7 | 0.062 | 43 | 21 | 19 |

By quality index:

| Clutter | Group | N | SCI-05 median (p90) | SCI-05 span median (p90) | SCI-07 km median (p90) | SCI-07 span km median | Span N_e error median | Coverage gap km median | SCI-05 fails | SCI-05 span fails |
|---|---|---|---|---|---|---|---|---|---|---|
| off | 4 | 2989 | 0.040 (0.170) | 0.039 (0.158) | 6.6 (19.0) | 5.7 | 0.030 | 22 | 349 | 321 |
| off | 5 | 1937 | 0.053 (0.270) | 0.051 (0.243) | 8.2 (24.7) | 7.0 | 0.039 | 21 | 350 | 333 |
| off | 6 | 1491 | 0.060 (0.678) | 0.059 (0.629) | 9.8 (53.2) | 8.7 | 0.046 | 28 | 395 | 381 |
| off | 7 | 826 | 0.059 (0.688) | 0.055 (0.632) | 10.8 (48.0) | 9.0 | 0.044 | 30 | 217 | 211 |
| off | 8 | 447 | 0.066 (1.139) | 0.061 (1.074) | 11.5 (76.4) | 9.0 | 0.044 | 26 | 139 | 136 |
| off | 9 | 100 | 0.064 (1.272) | 0.058 (1.035) | 11.4 (64.1) | 8.1 | 0.043 | 18 | 37 | 37 |
| on | 4 | 2989 | 0.030 (0.143) | 0.028 (0.127) | 5.2 (15.1) | 4.3 | 0.024 | 0 | 288 | 263 |
| on | 5 | 1937 | 0.038 (0.227) | 0.037 (0.212) | 6.5 (22.2) | 5.6 | 0.030 | 14 | 294 | 274 |
| on | 6 | 1491 | 0.047 (0.654) | 0.045 (0.647) | 8.2 (50.5) | 6.9 | 0.034 | 23 | 345 | 336 |
| on | 7 | 826 | 0.050 (0.608) | 0.046 (0.589) | 9.6 (50.7) | 7.9 | 0.038 | 42 | 180 | 171 |
| on | 8 | 447 | 0.051 (1.639) | 0.049 (1.623) | 9.6 (117.2) | 7.9 | 0.037 | 44 | 121 | 118 |
| on | 9 | 100 | 0.053 (1.251) | 0.051 (1.070) | 9.7 (84.1) | 7.5 | 0.034 | 38 | 29 | 29 |

---

Run 2026-12-01T19:02:02+00:00.  Provenance is in `manifest.json` next to this file.  Rerunning `tss study isis1_retrieval` from the same commit and the same configuration reproduces it.
