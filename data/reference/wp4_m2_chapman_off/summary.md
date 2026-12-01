# wp4_campaign

WP4 evaluation harness: profiles x seeds end to end; SCI-05/07, INS-05/10 and O-trace completeness

Status: **implemented**.  Work packages: WP4.  Claims: C1, C2, C4.  Requirements: SCI-05, SCI-07, INS-05, INS-10.

# wp4_campaign: clutter off

6 profiles x 5 seeds on leo_500km_single (30 runs).  Tolerance for a trace match: 2 x column range resolution + 15 km.

| Profile | SCI-05 med (worst) | SCI-07 km med (worst) | INS-10 dB med (worst) | S/(N+C) dB med | O complete med (worst) | on X | false | spurious | O bias km | X bias km | label err | X samples | gap above hmF2 km med (worst) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| mid_day_max | 0.005 (0.005) | 0.9 (1.1) | 13.1 (12.6) | 13.2 | 1.00 (0.97) | 0.00 | 0.00 | 0 | -3.2 | nan | 0.000 | 29 | 23.2 (32.6) |
| mid_day_min | 0.023 (0.024) | 2.0 (2.1) | 22.7 (22.4) | 22.9 | 1.00 (1.00) | 0.00 | 0.00 | 0 | -3.2 | nan | 0.000 | 31 | 21.6 (21.7) |
| mid_night_min | 0.017 (0.018) | 2.9 (3.2) | 11.1 (8.7) | 10.6 | 0.78 (0.78) | 0.00 | 0.11 | 0 | -7.5 | nan | 0.000 | 7 | 53.2 (53.4) |
| eq_evening_max | 0.029 (0.029) | 6.5 (6.5) | 23.3 (22.2) | 22.8 | 0.60 (0.60) | 0.00 | 0.00 | 0 | -6.3 | nan | 0.000 | 0 | 2.9 (3.0) |
| high_night | 0.033 (0.033) | 4.1 (4.1) | 21.8 (20.2) | 21.6 | 1.00 (1.00) | 0.00 | 0.00 | 0 | -4.7 | nan | 0.000 | 10 | 34.9 (35.2) |
| smoke | 0.012 (0.020) | 1.5 (2.4) | 25.1 (24.7) | 25.3 | 0.82 (0.77) | 0.00 | 0.00 | 0 | -3.0 | -1.7 | 0.031 | 21 | 27.1 (46.3) |
| **all** | 0.019 (0.033) | 2.3 (6.5) | 22.3 (8.7) | 22.5 | 0.98 (0.60) | 0.00 | 0.00 | 0 | -3.9 | -1.7 | 0.006 | 14 | 24.8 (53.4) |

Verdicts over all runs: SCI05 {'goal': 30}; SCI07 {'goal': 30}; INS10 {'fail': 2, 'threshold': 28}

---

Run 2026-12-01T14:51:39+00:00.  Provenance is in `manifest.json` next to this file.  Rerunning `tss study wp4_campaign` from the same commit and the same configuration reproduces it.
