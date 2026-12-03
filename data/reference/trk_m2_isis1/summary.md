# isis1_retrieval

WP4 Phase 5: every usable ISIS-1 topside profile through the P4 chain, clutter on and off

Status: **implemented**.  Work packages: WP4, WP8.  Claims: C1, C3.  Requirements: SCI-05, SCI-07, INS-10.

7790 ISIS-1 records (iquality [4, 5, 6, 7, 8, 9]), clutter off, on; 4.28 h wall for this session (0 rows resumed from the checkpoint), 72.75 CPU h in all, on 17 workers.

| Clutter | N (failed) | SCI-05 median (p90, worst) | SCI-05 verdicts | SCI-07 km median (p90, worst) | SCI-07 verdicts | Span N_e error median (p90) | Span reached median (p10) | Coverage gap km median (p90) | O completeness median |
|---|---|---|---|---|---|---|---|---|---|
| off | 7790 (0) | 0.035 (0.321, 126.149) | {'fail': 1319, 'goal': 6067, 'threshold': 404} | 5.7 (25.8, 635.7) | {'fail': 1045, 'goal': 5465, 'threshold': 1280} | 0.021 (0.095) | 1.00 (0.93) | 20 (75) | 0.48 |
| on | 7790 (0) | 0.030 (0.291, 91.700) | {'fail': 1179, 'goal': 6295, 'not_evaluated': 5, 'threshold': 311} | 5.3 (25.3, 573.1) | {'fail': 1002, 'goal': 5725, 'not_evaluated': 5, 'threshold': 1058} | 0.023 (0.088) | 1.00 (0.87) | 11 (101) | 0.43 |

M2 rule for the measured set: median at threshold or better and at least 80% of runs at threshold or better; the measured span is the gate, the full profile (Chapman cap below the scaled heights) is shown beside it.

| Clutter | Scope | Requirement | Median | At threshold or better | Pass |
|---|---|---|---|---|---|
| off | span | SCI-05 | 0.032 | 84.2% | yes |
| off | span | SCI-07 | 4.4 km | 90.7% | yes |
| off | full | SCI-05 | 0.035 | 83.1% | yes |
| off | full | SCI-07 | 5.7 km | 86.6% | yes |
| off | **gate (span, both)** | | | | **pass** |
| on | span | SCI-05 | 0.028 | 85.6% | yes |
| on | span | SCI-07 | 4.3 km | 90.2% | yes |
| on | full | SCI-05 | 0.030 | 84.8% | yes |
| on | full | SCI-07 | 5.3 km | 87.1% | yes |
| on | **gate (span, both)** | | | | **pass** |

By plasma frequency at the spacecraft:

| Clutter | Group | N | SCI-05 median (p90) | SCI-05 span median (p90) | SCI-07 km median (p90) | SCI-07 span km median | Span N_e error median | Coverage gap km median | SCI-05 fails | SCI-05 span fails |
|---|---|---|---|---|---|---|---|---|---|---|
| off | 0-1.5 MHz | 2295 | 0.083 (1.114) | 0.079 (1.056) | 11.4 (86.5) | 8.6 | 0.038 | 24 | 894 | 850 |
| off | 1.5-2.5 MHz | 2570 | 0.040 (0.186) | 0.037 (0.170) | 6.2 (18.7) | 4.9 | 0.025 | 18 | 331 | 302 |
| off | 2.5-4 MHz | 1795 | 0.025 (0.092) | 0.022 (0.086) | 4.2 (12.7) | 3.2 | 0.017 | 16 | 82 | 72 |
| off | >= 4 MHz | 1130 | 0.011 (0.033) | 0.007 (0.029) | 2.2 (6.5) | 1.3 | 0.007 | 20 | 12 | 6 |
| on | 0-1.5 MHz | 2295 | 0.069 (1.223) | 0.066 (1.240) | 10.6 (94.2) | 8.2 | 0.035 | 26 | 813 | 788 |
| on | 1.5-2.5 MHz | 2570 | 0.034 (0.172) | 0.032 (0.155) | 5.8 (18.9) | 5.0 | 0.027 | 14 | 296 | 268 |
| on | 2.5-4 MHz | 1795 | 0.022 (0.059) | 0.020 (0.051) | 3.9 (9.3) | 3.1 | 0.017 | 3 | 60 | 52 |
| on | >= 4 MHz | 1130 | 0.015 (0.029) | 0.012 (0.026) | 3.1 (6.7) | 2.0 | 0.010 | 0 | 10 | 7 |

By stratum:

| Clutter | Group | N | SCI-05 median (p90) | SCI-05 span median (p90) | SCI-07 km median (p90) | SCI-07 span km median | Span N_e error median | Coverage gap km median | SCI-05 fails | SCI-05 span fails |
|---|---|---|---|---|---|---|---|---|---|---|
| off | high/day/high_sun | 593 | 0.035 (0.392) | 0.032 (0.375) | 7.6 (34.9) | 6.0 | 0.025 | 28 | 109 | 107 |
| off | high/day/low_sun | 41 | 0.088 (38.708) | 0.082 (37.084) | 18.8 (435.5) | 13.2 | 0.076 | 65 | 18 | 18 |
| off | high/night/high_sun | 855 | 0.044 (0.851) | 0.038 (0.824) | 7.8 (62.3) | 5.2 | 0.024 | 28 | 256 | 248 |
| off | high/night/low_sun | 34 | 0.071 (6.548) | 0.064 (5.910) | 9.4 (254.3) | 7.5 | 0.047 | 38 | 14 | 13 |
| off | low/day/high_sun | 2136 | 0.026 (0.114) | 0.024 (0.110) | 4.7 (14.5) | 3.7 | 0.017 | 20 | 138 | 120 |
| off | low/night/high_sun | 1626 | 0.036 (0.354) | 0.034 (0.281) | 5.1 (19.4) | 4.1 | 0.021 | 20 | 293 | 257 |
| off | mid/day/high_sun | 1351 | 0.030 (0.150) | 0.027 (0.143) | 5.0 (16.8) | 3.8 | 0.020 | 16 | 135 | 128 |
| off | mid/day/low_sun | 20 | 0.046 (0.316) | 0.042 (0.296) | 6.4 (28.7) | 5.7 | 0.036 | 22 | 4 | 4 |
| off | mid/night/high_sun | 1083 | 0.049 (0.591) | 0.043 (0.542) | 7.0 (43.0) | 4.7 | 0.024 | 17 | 332 | 316 |
| off | mid/night/low_sun | 51 | 0.110 (0.894) | 0.086 (0.921) | 9.8 (70.8) | 6.8 | 0.042 | 4 | 20 | 19 |
| on | high/day/high_sun | 593 | 0.038 (0.412) | 0.035 (0.393) | 8.4 (43.1) | 6.5 | 0.027 | 45 | 104 | 104 |
| on | high/day/low_sun | 41 | 0.067 (39.161) | 0.060 (39.161) | 16.7 (432.5) | 11.1 | 0.045 | 79 | 13 | 13 |
| on | high/night/high_sun | 855 | 0.044 (1.639) | 0.039 (1.702) | 7.9 (154.4) | 6.1 | 0.028 | 48 | 226 | 223 |
| on | high/night/low_sun | 34 | 0.080 (7.240) | 0.065 (6.744) | 11.8 (297.5) | 8.0 | 0.050 | 45 | 14 | 14 |
| on | low/day/high_sun | 2136 | 0.022 (0.088) | 0.020 (0.086) | 4.2 (12.0) | 3.2 | 0.017 | 0 | 117 | 103 |
| on | low/night/high_sun | 1626 | 0.031 (0.355) | 0.029 (0.285) | 4.8 (20.7) | 4.0 | 0.023 | 11 | 285 | 265 |
| on | mid/day/high_sun | 1351 | 0.028 (0.104) | 0.026 (0.099) | 5.2 (15.2) | 4.3 | 0.023 | 0 | 97 | 93 |
| on | mid/day/low_sun | 20 | 0.048 (0.336) | 0.047 (0.312) | 8.0 (40.9) | 8.1 | 0.037 | 43 | 4 | 4 |
| on | mid/night/high_sun | 1083 | 0.042 (0.512) | 0.038 (0.469) | 6.4 (41.9) | 4.8 | 0.027 | 17 | 298 | 277 |
| on | mid/night/low_sun | 51 | 0.110 (0.986) | 0.095 (1.099) | 9.6 (69.7) | 7.8 | 0.052 | 42 | 21 | 19 |

By quality index:

| Clutter | Group | N | SCI-05 median (p90) | SCI-05 span median (p90) | SCI-07 km median (p90) | SCI-07 span km median | Span N_e error median | Coverage gap km median | SCI-05 fails | SCI-05 span fails |
|---|---|---|---|---|---|---|---|---|---|---|
| off | 4 | 2989 | 0.027 (0.140) | 0.024 (0.134) | 4.5 (15.4) | 3.4 | 0.017 | 18 | 283 | 256 |
| off | 5 | 1937 | 0.036 (0.222) | 0.034 (0.209) | 5.5 (20.6) | 4.4 | 0.022 | 17 | 305 | 273 |
| off | 6 | 1491 | 0.042 (0.646) | 0.040 (0.587) | 6.9 (47.0) | 5.5 | 0.025 | 23 | 363 | 343 |
| off | 7 | 826 | 0.040 (0.637) | 0.035 (0.565) | 7.5 (42.9) | 5.6 | 0.025 | 26 | 200 | 195 |
| off | 8 | 447 | 0.045 (1.101) | 0.037 (1.049) | 7.5 (65.9) | 5.1 | 0.024 | 22 | 132 | 129 |
| off | 9 | 100 | 0.050 (1.206) | 0.043 (1.016) | 8.4 (64.8) | 5.1 | 0.024 | 13 | 36 | 34 |
| on | 4 | 2989 | 0.024 (0.129) | 0.022 (0.110) | 4.4 (13.7) | 3.4 | 0.019 | 0 | 261 | 240 |
| on | 5 | 1937 | 0.031 (0.209) | 0.029 (0.196) | 5.2 (20.4) | 4.4 | 0.024 | 11 | 272 | 251 |
| on | 6 | 1491 | 0.038 (0.629) | 0.035 (0.617) | 6.5 (48.9) | 5.3 | 0.026 | 19 | 331 | 315 |
| on | 7 | 826 | 0.041 (0.619) | 0.036 (0.573) | 7.9 (48.7) | 6.0 | 0.027 | 36 | 169 | 164 |
| on | 8 | 447 | 0.039 (1.586) | 0.036 (1.521) | 7.6 (112.5) | 5.6 | 0.028 | 40 | 117 | 116 |
| on | 9 | 100 | 0.039 (1.199) | 0.034 (1.063) | 7.1 (83.0) | 4.4 | 0.023 | 30 | 29 | 29 |

---

Run 2026-12-03T07:02:44+00:00.  Provenance is in `manifest.json` next to this file.  Rerunning `tss study isis1_retrieval` from the same commit and the same configuration reproduces it.
