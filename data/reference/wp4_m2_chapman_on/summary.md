# wp4_campaign

WP4 evaluation harness: profiles x seeds end to end; SCI-05/07, INS-05/10 and O-trace completeness

Status: **implemented**.  Work packages: WP4.  Claims: C1, C2, C4.  Requirements: SCI-05, SCI-07, INS-05, INS-10.

# wp4_campaign: clutter on

6 profiles x 5 seeds on leo_500km_single (30 runs).  Tolerance for a trace match: 2 x column range resolution + 15 km.

| Profile | SCI-05 med (worst) | SCI-07 km med (worst) | INS-10 dB med (worst) | S/(N+C) dB med | O complete med (worst) | on X | false | spurious | O bias km | X bias km | label err | X samples | gap above hmF2 km med (worst) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| mid_day_max | 0.016 (0.025) | 2.6 (4.1) | 14.8 (11.8) | 12.9 | 0.93 (0.83) | 0.03 | 0.03 | 0 | -6.1 | 12.2 | 0.011 | 30 | 10.6 (29.0) |
| mid_day_min | 0.039 (0.046) | 3.7 (4.4) | 22.2 (21.3) | 6.4 | 0.61 (0.55) | 0.12 | 0.00 | 0 | -4.8 | 5.4 | 0.100 | 31 | 7.6 (9.2) |
| mid_night_min | 0.015 (0.032) | 2.8 (3.2) | -10.5 (-18.0) | -13.8 | 0.56 (0.56) | 0.00 | 0.11 | 0 | -7.5 | nan | 0.000 | 7 | 54.5 (54.7) |
| eq_evening_max | 0.006 (0.032) | 0.7 (8.3) | 23.2 (22.1) | -1.6 | 0.80 (0.40) | 0.00 | 0.00 | 1 | -6.5 | nan | 0.000 | 7 | 0.0 (41.4) |
| high_night | 0.011 (0.014) | 1.4 (1.5) | 23.6 (18.0) | 5.1 | 0.83 (0.83) | 0.00 | 0.00 | 0 | -4.8 | nan | 0.000 | 9 | 32.3 (32.5) |
| smoke | 0.025 (0.029) | 2.9 (3.2) | 24.0 (21.5) | 18.0 | 0.59 (0.50) | 0.14 | 0.00 | 0 | -4.2 | 1.5 | 0.138 | 20 | 27.4 (28.1) |
| **all** | 0.016 (0.046) | 2.7 (8.3) | 22.0 (-18.0) | 5.7 | 0.73 (0.40) | 0.00 | 0.00 | 0 | -5.2 | 5.0 | 0.060 | 18 | 9.1 (54.7) |

Verdicts over all runs: SCI05 {'goal': 30}; SCI07 {'goal': 30}; INS10 {'fail': 5, 'threshold': 25}

---

Run 2026-12-01T14:48:13+00:00.  Provenance is in `manifest.json` next to this file.  Rerunning `tss study wp4_campaign` from the same commit and the same configuration reproduces it.
