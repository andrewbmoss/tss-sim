# wp4_campaign

WP4 evaluation harness: profiles x seeds end to end; SCI-05/07, INS-05/10 and O-trace completeness

Status: **implemented**.  Work packages: WP4.  Claims: C1, C2, C4.  Requirements: SCI-05, SCI-07, INS-05, INS-10.

# wp4_campaign: clutter off

6 profiles x 5 seeds on leo_500km_single (30 runs).  Tolerance for a trace match: 2 x column range resolution + 15 km.

| Profile | SCI-05 med (worst) | SCI-07 km med (worst) | INS-10 dB med (worst) | S/(N+C) dB med | O complete med (worst) | on X | false | spurious | O bias km | X bias km | label err | X samples | gap above hmF2 km med (worst) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| mid_day_max | 0.002 (0.002) | 0.4 (0.4) | 13.1 (12.6) | 13.2 | 1.00 (1.00) | 0.00 | 0.00 | 0 | -0.0 | nan | 0.000 | 29 | 20.7 (20.8) |
| mid_day_min | 0.008 (0.009) | 0.7 (0.8) | 22.7 (22.4) | 22.9 | 1.00 (1.00) | 0.00 | 0.00 | 0 | 0.0 | nan | 0.000 | 31 | 18.3 (18.7) |
| mid_night_min | 0.021 (0.021) | 3.7 (3.7) | 11.1 (8.7) | 10.6 | 0.89 (0.89) | 0.00 | 0.00 | 0 | -0.8 | nan | 0.000 | 7 | 48.5 (49.5) |
| eq_evening_max | 0.029 (0.029) | 6.2 (6.2) | 23.3 (22.2) | 22.8 | 0.60 (0.60) | 0.00 | 0.00 | 0 | -1.1 | nan | 0.000 | 0 | 0.0 (0.0) |
| high_night | 0.026 (0.040) | 3.1 (5.0) | 21.8 (20.2) | 21.6 | 1.00 (1.00) | 0.00 | 0.00 | 0 | 0.2 | nan | 0.000 | 10 | 30.9 (30.9) |
| smoke | 0.004 (0.011) | 0.5 (1.3) | 25.1 (24.7) | 25.3 | 0.86 (0.82) | 0.00 | 0.00 | 0 | -0.2 | 0.4 | 0.030 | 21 | 23.9 (24.6) |
| **all** | 0.016 (0.040) | 1.8 (6.2) | 22.3 (8.7) | 22.5 | 1.00 (0.60) | 0.00 | 0.00 | 0 | -0.2 | 0.4 | 0.006 | 14 | 22.3 (49.5) |

Verdicts over all runs: SCI05 {'goal': 30}; SCI07 {'goal': 30}; INS10 {'fail': 2, 'threshold': 28}

---

Run 2026-12-12T07:15:36+00:00.  Provenance is in `manifest.json` next to this file.  Rerunning `tss study wp4_campaign` from the same commit and the same configuration reproduces it.
