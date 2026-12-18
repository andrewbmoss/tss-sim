# isis1_retrieval

WP4 Phase 5: every usable ISIS-1 topside profile through the P4 chain, clutter on and off

Status: **implemented**.  Work packages: WP4, WP8.  Claims: C1, C3.  Requirements: SCI-05, SCI-07, INS-10.

7790 ISIS-1 records (iquality [4, 5, 6, 7, 8, 9]), clutter off, on; 4.24 h wall for this session (0 rows resumed from the checkpoint), 76.34 CPU h in all, on 18 workers.

| Clutter | N (failed) | SCI-05 median (p90, worst) | SCI-05 verdicts | SCI-07 km median (p90, worst) | SCI-07 verdicts | Span N_e error median (p90) | Span reached median (p10) | Coverage gap km median (p90) | O completeness median |
|---|---|---|---|---|---|---|---|---|---|
| off | 7790 (0) | 0.032 (0.173, 104.608) | {'fail': 887, 'goal': 6525, 'threshold': 378} | 5.1 (18.4, 635.7) | {'fail': 700, 'goal': 5975, 'threshold': 1115} | 0.019 (0.066) | 1.00 (0.95) | 12 (68) | 0.50 |
| on | 7790 (0) | 0.029 (0.138, 91.700) | {'fail': 728, 'goal': 6780, 'not_evaluated': 4, 'threshold': 278} | 5.0 (16.6, 573.1) | {'fail': 618, 'goal': 6252, 'not_evaluated': 4, 'threshold': 916} | 0.021 (0.055) | 1.00 (0.90) | 3 (91) | 0.45 |

M2 rule for the measured set: median at threshold or better and at least 80% of runs at threshold or better; the measured span is the gate, the full profile (Chapman cap below the scaled heights) is shown beside it.

| Clutter | Scope | Requirement | Median | At threshold or better | Pass |
|---|---|---|---|---|---|
| off | span | SCI-05 | 0.028 | 90.0% | yes |
| off | span | SCI-07 | 4.0 km | 93.6% | yes |
| off | full | SCI-05 | 0.032 | 88.6% | yes |
| off | full | SCI-07 | 5.1 km | 91.0% | yes |
| off | **gate (span, both)** | | | | **pass** |
| on | span | SCI-05 | 0.027 | 91.6% | yes |
| on | span | SCI-07 | 4.2 km | 94.0% | yes |
| on | full | SCI-05 | 0.029 | 90.6% | yes |
| on | full | SCI-07 | 5.0 km | 92.0% | yes |
| on | **gate (span, both)** | | | | **pass** |

By plasma frequency at the spacecraft:

| Clutter | Group | N | SCI-05 median (p90) | SCI-05 span median (p90) | SCI-07 km median (p90) | SCI-07 span km median | Span N_e error median | Coverage gap km median | SCI-05 fails | SCI-05 span fails |
|---|---|---|---|---|---|---|---|---|---|---|
| off | 0-1.5 MHz | 2295 | 0.062 (0.701) | 0.053 (0.666) | 8.7 (52.5) | 6.9 | 0.030 | 15 | 679 | 606 |
| off | 1.5-2.5 MHz | 2570 | 0.035 (0.113) | 0.031 (0.103) | 5.4 (14.1) | 4.4 | 0.022 | 12 | 165 | 141 |
| off | 2.5-4 MHz | 1795 | 0.024 (0.080) | 0.021 (0.075) | 4.0 (11.2) | 3.1 | 0.016 | 10 | 41 | 33 |
| off | >= 4 MHz | 1130 | 0.011 (0.030) | 0.006 (0.026) | 2.2 (6.2) | 1.2 | 0.006 | 12 | 2 | 0 |
| on | 0-1.5 MHz | 2295 | 0.053 (0.499) | 0.047 (0.462) | 8.1 (39.8) | 6.6 | 0.030 | 12 | 552 | 507 |
| on | 1.5-2.5 MHz | 2570 | 0.032 (0.090) | 0.029 (0.078) | 5.3 (13.3) | 4.6 | 0.024 | 7 | 143 | 121 |
| on | 2.5-4 MHz | 1795 | 0.024 (0.050) | 0.022 (0.045) | 4.1 (8.3) | 3.4 | 0.017 | 0 | 32 | 25 |
| on | >= 4 MHz | 1130 | 0.017 (0.033) | 0.013 (0.030) | 3.4 (6.9) | 2.3 | 0.011 | 0 | 1 | 1 |

By stratum:

| Clutter | Group | N | SCI-05 median (p90) | SCI-05 span median (p90) | SCI-07 km median (p90) | SCI-07 span km median | Span N_e error median | Coverage gap km median | SCI-05 fails | SCI-05 span fails |
|---|---|---|---|---|---|---|---|---|---|---|
| off | high/day/high_sun | 593 | 0.033 (0.265) | 0.030 (0.240) | 7.0 (25.3) | 5.6 | 0.024 | 14 | 89 | 82 |
| off | high/day/low_sun | 41 | 0.064 (38.708) | 0.065 (37.084) | 14.2 (435.5) | 12.0 | 0.053 | 65 | 17 | 17 |
| off | high/night/high_sun | 855 | 0.040 (0.718) | 0.033 (0.693) | 7.2 (52.6) | 4.7 | 0.022 | 15 | 242 | 226 |
| off | high/night/low_sun | 34 | 0.061 (6.548) | 0.047 (5.910) | 9.0 (254.3) | 7.4 | 0.042 | 38 | 13 | 12 |
| off | low/day/high_sun | 2136 | 0.025 (0.086) | 0.022 (0.082) | 4.4 (12.2) | 3.5 | 0.016 | 14 | 51 | 43 |
| off | low/night/high_sun | 1626 | 0.033 (0.143) | 0.029 (0.119) | 4.6 (13.3) | 3.8 | 0.019 | 15 | 155 | 122 |
| off | mid/day/high_sun | 1351 | 0.028 (0.103) | 0.025 (0.098) | 4.6 (13.2) | 3.6 | 0.019 | 10 | 72 | 63 |
| off | mid/day/low_sun | 20 | 0.040 (0.258) | 0.033 (0.254) | 5.4 (21.2) | 5.1 | 0.025 | 2 | 4 | 4 |
| off | mid/night/high_sun | 1083 | 0.038 (0.340) | 0.031 (0.283) | 5.6 (30.0) | 4.0 | 0.020 | 8 | 226 | 194 |
| off | mid/night/low_sun | 51 | 0.076 (0.412) | 0.046 (0.381) | 6.0 (34.9) | 5.0 | 0.035 | 0 | 18 | 17 |
| on | high/day/high_sun | 593 | 0.035 (0.257) | 0.032 (0.238) | 7.9 (26.6) | 6.0 | 0.026 | 34 | 85 | 77 |
| on | high/day/low_sun | 41 | 0.059 (39.161) | 0.060 (39.161) | 13.7 (432.5) | 9.3 | 0.042 | 77 | 12 | 12 |
| on | high/night/high_sun | 855 | 0.041 (0.505) | 0.037 (0.461) | 7.5 (37.6) | 5.8 | 0.026 | 32 | 180 | 176 |
| on | high/night/low_sun | 34 | 0.072 (5.158) | 0.060 (4.468) | 10.5 (189.9) | 8.6 | 0.047 | 10 | 12 | 12 |
| on | low/day/high_sun | 2136 | 0.024 (0.061) | 0.022 (0.057) | 4.5 (9.6) | 3.6 | 0.017 | 0 | 29 | 25 |
| on | low/night/high_sun | 1626 | 0.030 (0.146) | 0.028 (0.110) | 4.5 (13.0) | 3.8 | 0.020 | 5 | 157 | 121 |
| on | mid/day/high_sun | 1351 | 0.027 (0.067) | 0.025 (0.064) | 4.8 (11.1) | 4.0 | 0.021 | 0 | 50 | 48 |
| on | mid/day/low_sun | 20 | 0.034 (0.068) | 0.032 (0.068) | 6.3 (10.0) | 6.3 | 0.026 | 38 | 1 | 1 |
| on | mid/night/high_sun | 1083 | 0.035 (0.300) | 0.032 (0.258) | 5.5 (26.0) | 4.3 | 0.023 | 8 | 187 | 167 |
| on | mid/night/low_sun | 51 | 0.069 (0.390) | 0.062 (0.363) | 7.3 (26.4) | 6.5 | 0.039 | 32 | 15 | 15 |

By quality index:

| Clutter | Group | N | SCI-05 median (p90) | SCI-05 span median (p90) | SCI-07 km median (p90) | SCI-07 span km median | Span N_e error median | Coverage gap km median | SCI-05 fails | SCI-05 span fails |
|---|---|---|---|---|---|---|---|---|---|---|
| off | 4 | 2989 | 0.025 (0.097) | 0.022 (0.091) | 4.2 (12.4) | 3.2 | 0.016 | 12 | 138 | 110 |
| off | 5 | 1937 | 0.032 (0.128) | 0.029 (0.115) | 4.8 (14.8) | 4.0 | 0.020 | 11 | 162 | 143 |
| off | 6 | 1491 | 0.037 (0.366) | 0.033 (0.322) | 6.0 (29.8) | 4.8 | 0.023 | 16 | 276 | 245 |
| off | 7 | 826 | 0.035 (0.430) | 0.031 (0.381) | 6.7 (33.0) | 5.1 | 0.023 | 17 | 164 | 150 |
| off | 8 | 447 | 0.041 (0.692) | 0.034 (0.562) | 6.8 (43.5) | 4.9 | 0.023 | 9 | 116 | 106 |
| off | 9 | 100 | 0.049 (0.693) | 0.042 (0.638) | 8.2 (42.1) | 4.7 | 0.021 | 3 | 31 | 26 |
| on | 4 | 2989 | 0.025 (0.071) | 0.024 (0.062) | 4.4 (10.0) | 3.5 | 0.018 | 0 | 125 | 100 |
| on | 5 | 1937 | 0.029 (0.109) | 0.027 (0.094) | 4.9 (13.7) | 4.1 | 0.022 | 4 | 132 | 116 |
| on | 6 | 1491 | 0.034 (0.262) | 0.031 (0.224) | 5.8 (25.3) | 4.9 | 0.024 | 11 | 222 | 206 |
| on | 7 | 826 | 0.038 (0.379) | 0.034 (0.321) | 7.1 (30.7) | 5.7 | 0.026 | 26 | 132 | 126 |
| on | 8 | 447 | 0.037 (0.572) | 0.034 (0.478) | 7.1 (33.3) | 5.3 | 0.025 | 27 | 94 | 84 |
| on | 9 | 100 | 0.037 (0.603) | 0.032 (0.460) | 6.6 (43.9) | 4.5 | 0.022 | 21 | 23 | 22 |

---

Run 2026-12-17T11:02:10+00:00.  Provenance is in `manifest.json` next to this file.  Rerunning `tss study isis1_retrieval` from the same commit and the same configuration reproduces it.
