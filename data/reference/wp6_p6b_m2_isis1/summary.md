# isis1_retrieval

WP4 Phase 5: every usable ISIS-1 topside profile through the P4 chain, clutter on and off

Status: **implemented**.  Work packages: WP4, WP8.  Claims: C1, C3.  Requirements: SCI-05, SCI-07, INS-10.

7790 ISIS-1 records (iquality [4, 5, 6, 7, 8, 9]), clutter off, on; 4.48 h wall for this session (0 rows resumed from the checkpoint), 80.59 CPU h in all, on 18 workers.

| Clutter | N (failed) | SCI-05 median (p90, worst) | SCI-05 verdicts | SCI-07 km median (p90, worst) | SCI-07 verdicts | Span N_e error median (p90) | Span reached median (p10) | Coverage gap km median (p90) | O completeness median |
|---|---|---|---|---|---|---|---|---|---|
| off | 7790 (0) | 0.027 (0.138, 102.213) | {'fail': 732, 'goal': 6745, 'threshold': 313} | 4.5 (15.9, 629.9) | {'fail': 582, 'goal': 6322, 'threshold': 886} | 0.017 (0.049) | 1.00 (0.92) | 23 (81) | 0.50 |
| on | 7790 (0) | 0.030 (0.114, 87.803) | {'fail': 624, 'goal': 6919, 'not_evaluated': 4, 'threshold': 243} | 5.0 (13.6, 564.6) | {'fail': 483, 'goal': 6510, 'not_evaluated': 4, 'threshold': 793} | 0.020 (0.048) | 1.00 (0.89) | 9 (98) | 0.45 |

M2 rule for the measured set: median at threshold or better and at least 80% of runs at threshold or better; the measured span is the gate, the full profile (Chapman cap below the scaled heights) is shown beside it.

| Clutter | Scope | Requirement | Median | At threshold or better | Pass |
|---|---|---|---|---|---|
| off | span | SCI-05 | 0.023 | 91.8% | yes |
| off | span | SCI-07 | 3.6 km | 94.6% | yes |
| off | full | SCI-05 | 0.027 | 90.6% | yes |
| off | full | SCI-07 | 4.5 km | 92.5% | yes |
| off | **gate (span, both)** | | | | **pass** |
| on | span | SCI-05 | 0.027 | 93.1% | yes |
| on | span | SCI-07 | 4.2 km | 95.3% | yes |
| on | full | SCI-05 | 0.030 | 91.9% | yes |
| on | full | SCI-07 | 5.0 km | 93.7% | yes |
| on | **gate (span, both)** | | | | **pass** |

By plasma frequency at the spacecraft:

| Clutter | Group | N | SCI-05 median (p90) | SCI-05 span median (p90) | SCI-07 km median (p90) | SCI-07 span km median | Span N_e error median | Coverage gap km median | SCI-05 fails | SCI-05 span fails |
|---|---|---|---|---|---|---|---|---|---|---|
| off | 0-1.5 MHz | 2295 | 0.047 (0.622) | 0.041 (0.570) | 6.7 (47.5) | 5.5 | 0.025 | 23 | 573 | 511 |
| off | 1.5-2.5 MHz | 2570 | 0.031 (0.094) | 0.027 (0.083) | 4.9 (13.0) | 4.1 | 0.019 | 21 | 126 | 97 |
| off | 2.5-4 MHz | 1795 | 0.021 (0.065) | 0.018 (0.060) | 3.7 (10.0) | 2.9 | 0.014 | 22 | 31 | 27 |
| off | >= 4 MHz | 1130 | 0.010 (0.026) | 0.007 (0.022) | 2.0 (5.3) | 1.2 | 0.007 | 30 | 2 | 0 |
| on | 0-1.5 MHz | 2295 | 0.049 (0.409) | 0.043 (0.374) | 7.2 (32.3) | 6.0 | 0.028 | 16 | 467 | 404 |
| on | 1.5-2.5 MHz | 2570 | 0.033 (0.086) | 0.029 (0.076) | 5.3 (11.5) | 4.6 | 0.022 | 11 | 127 | 105 |
| on | 2.5-4 MHz | 1795 | 0.025 (0.052) | 0.022 (0.049) | 4.2 (8.2) | 3.5 | 0.017 | 4 | 29 | 23 |
| on | >= 4 MHz | 1130 | 0.017 (0.036) | 0.014 (0.033) | 3.5 (7.3) | 2.4 | 0.011 | 0 | 1 | 1 |

By stratum:

| Clutter | Group | N | SCI-05 median (p90) | SCI-05 span median (p90) | SCI-07 km median (p90) | SCI-07 span km median | Span N_e error median | Coverage gap km median | SCI-05 fails | SCI-05 span fails |
|---|---|---|---|---|---|---|---|---|---|---|
| off | high/day/high_sun | 593 | 0.029 (0.215) | 0.025 (0.176) | 6.0 (21.3) | 4.9 | 0.017 | 40 | 75 | 64 |
| off | high/day/low_sun | 41 | 0.031 (37.055) | 0.028 (36.305) | 7.5 (428.5) | 5.9 | 0.029 | 78 | 16 | 16 |
| off | high/night/high_sun | 855 | 0.029 (0.665) | 0.024 (0.592) | 5.4 (45.3) | 3.7 | 0.016 | 33 | 213 | 204 |
| off | high/night/low_sun | 34 | 0.036 (6.317) | 0.032 (5.732) | 8.1 (244.4) | 4.6 | 0.032 | 79 | 12 | 12 |
| off | low/day/high_sun | 2136 | 0.022 (0.069) | 0.020 (0.063) | 3.9 (10.8) | 3.3 | 0.015 | 23 | 27 | 23 |
| off | low/night/high_sun | 1626 | 0.029 (0.121) | 0.025 (0.088) | 4.3 (11.9) | 3.5 | 0.018 | 19 | 134 | 96 |
| off | mid/day/high_sun | 1351 | 0.027 (0.090) | 0.023 (0.085) | 4.6 (12.8) | 3.7 | 0.017 | 21 | 58 | 51 |
| off | mid/day/low_sun | 20 | 0.035 (0.208) | 0.033 (0.188) | 5.4 (14.4) | 5.0 | 0.021 | 11 | 4 | 4 |
| off | mid/night/high_sun | 1083 | 0.031 (0.285) | 0.025 (0.234) | 4.7 (23.5) | 3.4 | 0.016 | 15 | 183 | 154 |
| off | mid/night/low_sun | 51 | 0.042 (0.297) | 0.028 (0.290) | 4.0 (28.6) | 3.3 | 0.023 | 24 | 10 | 11 |
| on | high/day/high_sun | 593 | 0.030 (0.192) | 0.025 (0.159) | 6.4 (19.7) | 5.0 | 0.019 | 43 | 71 | 64 |
| on | high/day/low_sun | 41 | 0.038 (37.697) | 0.033 (37.697) | 10.0 (426.0) | 7.3 | 0.027 | 76 | 11 | 11 |
| on | high/night/high_sun | 855 | 0.031 (0.406) | 0.026 (0.375) | 5.8 (29.9) | 4.3 | 0.018 | 39 | 155 | 142 |
| on | high/night/low_sun | 34 | 0.055 (4.963) | 0.044 (4.314) | 8.9 (182.3) | 6.7 | 0.030 | 27 | 11 | 11 |
| on | low/day/high_sun | 2136 | 0.027 (0.060) | 0.025 (0.056) | 4.7 (9.0) | 4.0 | 0.018 | 0 | 25 | 19 |
| on | low/night/high_sun | 1626 | 0.035 (0.130) | 0.032 (0.097) | 5.0 (12.0) | 4.4 | 0.023 | 7 | 138 | 99 |
| on | mid/day/high_sun | 1351 | 0.028 (0.069) | 0.026 (0.067) | 4.8 (10.5) | 4.2 | 0.019 | 1 | 45 | 43 |
| on | mid/day/low_sun | 20 | 0.032 (0.074) | 0.031 (0.080) | 5.7 (10.3) | 5.0 | 0.026 | 33 | 1 | 1 |
| on | mid/night/high_sun | 1083 | 0.034 (0.238) | 0.028 (0.207) | 5.1 (20.9) | 3.8 | 0.019 | 11 | 157 | 134 |
| on | mid/night/low_sun | 51 | 0.052 (0.362) | 0.038 (0.327) | 6.5 (23.9) | 5.1 | 0.028 | 33 | 10 | 9 |

By quality index:

| Clutter | Group | N | SCI-05 median (p90) | SCI-05 span median (p90) | SCI-07 km median (p90) | SCI-07 span km median | Span N_e error median | Coverage gap km median | SCI-05 fails | SCI-05 span fails |
|---|---|---|---|---|---|---|---|---|---|---|
| off | 4 | 2989 | 0.022 (0.082) | 0.019 (0.071) | 3.8 (10.9) | 3.0 | 0.014 | 22 | 101 | 78 |
| off | 5 | 1937 | 0.029 (0.104) | 0.025 (0.087) | 4.4 (12.7) | 3.7 | 0.018 | 19 | 134 | 109 |
| off | 6 | 1491 | 0.033 (0.307) | 0.028 (0.267) | 5.3 (25.8) | 4.3 | 0.019 | 24 | 226 | 201 |
| off | 7 | 826 | 0.028 (0.368) | 0.024 (0.307) | 5.5 (26.4) | 4.2 | 0.017 | 31 | 142 | 130 |
| off | 8 | 447 | 0.033 (0.611) | 0.026 (0.516) | 5.6 (36.7) | 4.1 | 0.016 | 31 | 105 | 94 |
| off | 9 | 100 | 0.032 (0.601) | 0.027 (0.438) | 5.3 (36.8) | 3.6 | 0.014 | 13 | 24 | 23 |
| on | 4 | 2989 | 0.027 (0.069) | 0.025 (0.063) | 4.6 (9.6) | 3.8 | 0.018 | 0 | 115 | 87 |
| on | 5 | 1937 | 0.032 (0.092) | 0.029 (0.083) | 5.1 (11.5) | 4.3 | 0.021 | 7 | 113 | 92 |
| on | 6 | 1491 | 0.034 (0.203) | 0.031 (0.159) | 5.7 (19.9) | 4.9 | 0.022 | 16 | 187 | 158 |
| on | 7 | 826 | 0.031 (0.298) | 0.026 (0.273) | 5.9 (25.8) | 4.5 | 0.019 | 33 | 114 | 112 |
| on | 8 | 447 | 0.033 (0.491) | 0.029 (0.394) | 5.6 (25.8) | 4.7 | 0.018 | 33 | 74 | 66 |
| on | 9 | 100 | 0.031 (0.462) | 0.028 (0.330) | 5.5 (38.6) | 3.8 | 0.015 | 21 | 21 | 18 |

---

Run 2026-12-25T12:28:33+00:00.  Provenance is in `manifest.json` next to this file.  Rerunning `tss study isis1_retrieval` from the same commit and the same configuration reproduces it.
