# isis1_retrieval

WP4 Phase 5: every usable ISIS-1 topside profile through the P4 chain, clutter on and off

Status: **implemented**.  Work packages: WP4, WP8.  Claims: C1, C3.  Requirements: SCI-05, SCI-07, INS-10.

7790 ISIS-1 records (iquality [4, 5, 6, 7, 8, 9]), clutter off, on; 3.95 h wall for this session (0 rows resumed from the checkpoint), 71.03 CPU h in all, on 18 workers.

| Clutter | N (failed) | SCI-05 median (p90, worst) | SCI-05 verdicts | SCI-07 km median (p90, worst) | SCI-07 verdicts | Span N_e error median (p90) | Span reached median (p10) | Coverage gap km median (p90) | O completeness median |
|---|---|---|---|---|---|---|---|---|---|
| off | 7790 (0) | 0.027 (0.139, 102.213) | {'fail': 737, 'goal': 6748, 'threshold': 305} | 4.5 (16.0, 629.9) | {'fail': 581, 'goal': 6322, 'threshold': 887} | 0.016 (0.049) | 1.00 (0.92) | 24 (83) | 0.50 |
| on | 7790 (0) | 0.030 (0.110, 87.803) | {'fail': 614, 'goal': 6942, 'not_evaluated': 4, 'threshold': 230} | 5.0 (13.4, 564.6) | {'fail': 478, 'goal': 6522, 'not_evaluated': 4, 'threshold': 786} | 0.020 (0.048) | 1.00 (0.89) | 9 (99) | 0.45 |

M2 rule for the measured set: median at threshold or better and at least 80% of runs at threshold or better; the measured span is the gate, the full profile (Chapman cap below the scaled heights) is shown beside it.

| Clutter | Scope | Requirement | Median | At threshold or better | Pass |
|---|---|---|---|---|---|
| off | span | SCI-05 | 0.023 | 91.8% | yes |
| off | span | SCI-07 | 3.6 km | 94.6% | yes |
| off | full | SCI-05 | 0.027 | 90.5% | yes |
| off | full | SCI-07 | 4.5 km | 92.5% | yes |
| off | **gate (span, both)** | | | | **pass** |
| on | span | SCI-05 | 0.027 | 93.2% | yes |
| on | span | SCI-07 | 4.2 km | 95.3% | yes |
| on | full | SCI-05 | 0.030 | 92.1% | yes |
| on | full | SCI-07 | 5.0 km | 93.8% | yes |
| on | **gate (span, both)** | | | | **pass** |

By plasma frequency at the spacecraft:

| Clutter | Group | N | SCI-05 median (p90) | SCI-05 span median (p90) | SCI-07 km median (p90) | SCI-07 span km median | Span N_e error median | Coverage gap km median | SCI-05 fails | SCI-05 span fails |
|---|---|---|---|---|---|---|---|---|---|---|
| off | 0-1.5 MHz | 2295 | 0.046 (0.628) | 0.041 (0.578) | 6.7 (48.4) | 5.5 | 0.025 | 24 | 576 | 516 |
| off | 1.5-2.5 MHz | 2570 | 0.030 (0.093) | 0.027 (0.083) | 4.9 (13.0) | 4.1 | 0.019 | 22 | 128 | 96 |
| off | 2.5-4 MHz | 1795 | 0.021 (0.065) | 0.018 (0.060) | 3.7 (10.0) | 2.9 | 0.014 | 22 | 31 | 26 |
| off | >= 4 MHz | 1130 | 0.010 (0.026) | 0.007 (0.022) | 2.0 (5.4) | 1.2 | 0.007 | 30 | 2 | 0 |
| on | 0-1.5 MHz | 2295 | 0.049 (0.422) | 0.043 (0.376) | 7.2 (32.4) | 6.0 | 0.028 | 17 | 467 | 405 |
| on | 1.5-2.5 MHz | 2570 | 0.032 (0.085) | 0.029 (0.075) | 5.3 (11.3) | 4.6 | 0.022 | 12 | 119 | 100 |
| on | 2.5-4 MHz | 1795 | 0.025 (0.051) | 0.022 (0.048) | 4.1 (8.2) | 3.5 | 0.017 | 5 | 27 | 23 |
| on | >= 4 MHz | 1130 | 0.017 (0.036) | 0.014 (0.033) | 3.5 (7.3) | 2.4 | 0.011 | 0 | 1 | 1 |

By stratum:

| Clutter | Group | N | SCI-05 median (p90) | SCI-05 span median (p90) | SCI-07 km median (p90) | SCI-07 span km median | Span N_e error median | Coverage gap km median | SCI-05 fails | SCI-05 span fails |
|---|---|---|---|---|---|---|---|---|---|---|
| off | high/day/high_sun | 593 | 0.028 (0.215) | 0.025 (0.177) | 6.0 (21.3) | 4.7 | 0.017 | 41 | 75 | 64 |
| off | high/day/low_sun | 41 | 0.031 (37.055) | 0.028 (36.305) | 7.9 (428.5) | 6.2 | 0.030 | 72 | 16 | 16 |
| off | high/night/high_sun | 855 | 0.029 (0.665) | 0.024 (0.605) | 5.4 (45.3) | 3.6 | 0.016 | 34 | 212 | 203 |
| off | high/night/low_sun | 34 | 0.034 (6.317) | 0.033 (5.732) | 7.6 (244.4) | 4.7 | 0.032 | 79 | 12 | 12 |
| off | low/day/high_sun | 2136 | 0.022 (0.069) | 0.020 (0.063) | 3.9 (10.8) | 3.3 | 0.015 | 23 | 32 | 26 |
| off | low/night/high_sun | 1626 | 0.029 (0.123) | 0.025 (0.088) | 4.3 (11.9) | 3.5 | 0.018 | 19 | 137 | 98 |
| off | mid/day/high_sun | 1351 | 0.027 (0.090) | 0.023 (0.085) | 4.6 (12.8) | 3.7 | 0.017 | 22 | 57 | 49 |
| off | mid/day/low_sun | 20 | 0.035 (0.208) | 0.033 (0.188) | 5.2 (14.4) | 4.9 | 0.020 | 12 | 4 | 4 |
| off | mid/night/high_sun | 1083 | 0.031 (0.285) | 0.025 (0.232) | 4.7 (23.5) | 3.4 | 0.016 | 16 | 182 | 155 |
| off | mid/night/low_sun | 51 | 0.035 (0.297) | 0.028 (0.290) | 3.6 (28.6) | 3.0 | 0.023 | 48 | 10 | 11 |
| on | high/day/high_sun | 593 | 0.030 (0.182) | 0.024 (0.158) | 6.5 (19.4) | 4.9 | 0.018 | 44 | 70 | 64 |
| on | high/day/low_sun | 41 | 0.038 (37.697) | 0.033 (37.697) | 9.7 (426.0) | 7.3 | 0.027 | 90 | 11 | 11 |
| on | high/night/high_sun | 855 | 0.031 (0.406) | 0.026 (0.375) | 5.9 (30.5) | 4.3 | 0.018 | 39 | 157 | 143 |
| on | high/night/low_sun | 34 | 0.048 (4.963) | 0.040 (4.314) | 8.9 (182.3) | 6.7 | 0.029 | 42 | 11 | 11 |
| on | low/day/high_sun | 2136 | 0.027 (0.060) | 0.025 (0.055) | 4.7 (9.0) | 4.0 | 0.018 | 0 | 24 | 18 |
| on | low/night/high_sun | 1626 | 0.035 (0.121) | 0.031 (0.091) | 4.9 (11.4) | 4.3 | 0.023 | 7 | 131 | 94 |
| on | mid/day/high_sun | 1351 | 0.028 (0.070) | 0.026 (0.067) | 4.8 (10.5) | 4.3 | 0.019 | 2 | 45 | 45 |
| on | mid/day/low_sun | 20 | 0.033 (0.059) | 0.029 (0.061) | 5.5 (11.3) | 4.9 | 0.023 | 38 | 1 | 1 |
| on | mid/night/high_sun | 1083 | 0.033 (0.238) | 0.028 (0.216) | 5.1 (21.3) | 3.8 | 0.019 | 11 | 155 | 133 |
| on | mid/night/low_sun | 51 | 0.052 (0.362) | 0.040 (0.327) | 6.4 (23.9) | 5.2 | 0.032 | 33 | 9 | 9 |

By quality index:

| Clutter | Group | N | SCI-05 median (p90) | SCI-05 span median (p90) | SCI-07 km median (p90) | SCI-07 span km median | Span N_e error median | Coverage gap km median | SCI-05 fails | SCI-05 span fails |
|---|---|---|---|---|---|---|---|---|---|---|
| off | 4 | 2989 | 0.022 (0.081) | 0.019 (0.071) | 3.8 (10.9) | 3.0 | 0.014 | 22 | 104 | 79 |
| off | 5 | 1937 | 0.028 (0.106) | 0.025 (0.088) | 4.4 (12.9) | 3.7 | 0.018 | 20 | 138 | 114 |
| off | 6 | 1491 | 0.032 (0.307) | 0.028 (0.272) | 5.3 (25.7) | 4.3 | 0.019 | 25 | 225 | 199 |
| off | 7 | 826 | 0.028 (0.364) | 0.024 (0.302) | 5.4 (27.2) | 4.2 | 0.017 | 32 | 143 | 130 |
| off | 8 | 447 | 0.032 (0.572) | 0.025 (0.513) | 5.6 (38.1) | 4.1 | 0.016 | 32 | 103 | 92 |
| off | 9 | 100 | 0.032 (0.710) | 0.027 (0.449) | 5.3 (36.8) | 3.6 | 0.014 | 14 | 24 | 24 |
| on | 4 | 2989 | 0.027 (0.068) | 0.025 (0.062) | 4.6 (9.5) | 3.8 | 0.018 | 0 | 109 | 84 |
| on | 5 | 1937 | 0.031 (0.090) | 0.029 (0.081) | 5.0 (11.3) | 4.3 | 0.021 | 8 | 108 | 89 |
| on | 6 | 1491 | 0.034 (0.205) | 0.031 (0.162) | 5.7 (20.3) | 4.8 | 0.022 | 17 | 187 | 160 |
| on | 7 | 826 | 0.031 (0.304) | 0.026 (0.274) | 5.9 (25.9) | 4.5 | 0.019 | 34 | 114 | 112 |
| on | 8 | 447 | 0.031 (0.491) | 0.029 (0.400) | 5.6 (26.3) | 4.6 | 0.019 | 33 | 74 | 66 |
| on | 9 | 100 | 0.031 (0.462) | 0.028 (0.330) | 5.5 (38.6) | 3.8 | 0.016 | 21 | 22 | 18 |

---

Run 2026-12-31T09:26:05+00:00.  Provenance is in `manifest.json` next to this file.  Rerunning `tss study isis1_retrieval` from the same commit and the same configuration reproduces it.
