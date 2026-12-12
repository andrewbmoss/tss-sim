# wp4_campaign

WP4 evaluation harness: profiles x seeds end to end; SCI-05/07, INS-05/10 and O-trace completeness

Status: **implemented**.  Work packages: WP4.  Claims: C1, C2, C4.  Requirements: SCI-05, SCI-07, INS-05, INS-10.

# wp4_campaign: clutter on

6 profiles x 5 seeds on leo_500km_single (30 runs).  Tolerance for a trace match: 2 x column range resolution + 15 km.

| Profile | SCI-05 med (worst) | SCI-07 km med (worst) | INS-10 dB med (worst) | S/(N+C) dB med | O complete med (worst) | on X | false | spurious | O bias km | X bias km | label err | X samples | gap above hmF2 km med (worst) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| mid_day_max | 0.006 (0.017) | 0.9 (3.3) | 14.8 (11.8) | 12.9 | 0.93 (0.93) | 0.00 | 0.03 | 0 | -2.0 | nan | 0.000 | 30 | 7.5 (21.9) |
| mid_day_min | 0.020 (0.029) | 1.9 (2.6) | 22.2 (21.3) | 6.4 | 0.76 (0.61) | 0.03 | 0.00 | 0 | -1.8 | 6.1 | 0.052 | 31 | 2.6 (4.4) |
| mid_night_min | 0.003 (0.006) | 0.7 (1.0) | -10.5 (-18.0) | -13.8 | 0.67 (0.67) | 0.00 | 0.00 | 0 | -0.9 | nan | 0.000 | 7 | 50.2 (50.5) |
| eq_evening_max | 0.014 (0.031) | 0.3 (7.8) | 23.2 (22.1) | -1.6 | 0.80 (0.40) | 0.00 | 0.00 | 1 | -1.1 | nan | 0.000 | 7 | 0.0 (40.4) |
| high_night | 0.007 (0.011) | 1.4 (1.6) | 23.6 (18.0) | 5.1 | 0.83 (0.83) | 0.00 | 0.00 | 0 | 0.2 | nan | 0.000 | 9 | 28.2 (28.3) |
| smoke | 0.017 (0.021) | 2.0 (2.5) | 24.0 (21.5) | 18.0 | 0.59 (0.50) | 0.09 | 0.00 | 0 | -0.5 | 1.5 | 0.172 | 20 | 24.5 (25.7) |
| **all** | 0.011 (0.031) | 1.4 (7.8) | 22.0 (-18.0) | 5.7 | 0.79 (0.40) | 0.00 | 0.00 | 0 | -0.9 | 5.6 | 0.049 | 18 | 6.7 (50.5) |

Verdicts over all runs: SCI05 {'goal': 30}; SCI07 {'goal': 30}; INS10 {'fail': 5, 'threshold': 25}

---

Run 2026-12-12T07:12:11+00:00.  Provenance is in `manifest.json` next to this file.  Rerunning `tss study wp4_campaign` from the same commit and the same configuration reproduces it.
