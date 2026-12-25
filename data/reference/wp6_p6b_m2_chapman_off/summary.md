# wp4_campaign

WP4 evaluation harness: profiles x seeds end to end; SCI-05/07, INS-05/10 and O-trace completeness

Status: **implemented**.  Work packages: WP4.  Claims: C1, C2, C4.  Requirements: SCI-05, SCI-07, INS-05, INS-10.

# wp4_campaign: clutter off

6 profiles x 5 seeds on leo_500km_single (30 runs).  Tolerance for a trace match: 2 x column range resolution + 15 km.

| Profile | SCI-05 med (worst) | SCI-07 km med (worst) | INS-10 dB med (worst) | S/(N+C) dB med | O complete med (worst) | on X | false | spurious | O bias km | X bias km | label err | X samples | gap above hmF2 km med (worst) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| mid_day_max | 0.002 (0.002) | 0.2 (0.2) | 13.1 (12.6) | 13.2 | 1.00 (1.00) | 0.00 | 0.00 | 0 | -0.0 | nan | 0.000 | 29 | 21.7 (21.7) |
| mid_day_min | 0.009 (0.009) | 0.7 (0.7) | 22.7 (22.4) | 22.9 | 1.00 (1.00) | 0.00 | 0.00 | 0 | 0.0 | nan | 0.000 | 31 | 19.0 (19.3) |
| mid_night_min | 0.034 (0.035) | 5.8 (6.0) | 11.1 (8.7) | 10.6 | 0.89 (0.89) | 0.00 | 0.11 | 0 | 1.5 | nan | 0.000 | 6 | 0.0 (0.0) |
| eq_evening_max | 0.007 (0.008) | 2.3 (2.5) | 23.3 (22.2) | 22.8 | 0.80 (0.80) | 0.00 | 0.20 | 0 | 1.4 | nan | 0.000 | 5 | 41.8 (42.0) |
| high_night | 0.022 (0.024) | 2.6 (2.9) | 21.8 (20.2) | 21.6 | 1.00 (1.00) | 0.00 | 0.00 | 0 | 0.2 | nan | 0.000 | 10 | 32.8 (32.8) |
| smoke | 0.003 (0.003) | 0.3 (0.3) | 25.1 (24.7) | 25.3 | 0.95 (0.91) | 0.00 | 0.00 | 0 | -0.2 | nan | 0.014 | 21 | 24.4 (24.4) |
| **all** | 0.008 (0.035) | 1.5 (6.0) | 22.3 (8.7) | 22.5 | 1.00 (0.80) | 0.00 | 0.00 | 0 | 0.1 | nan | 0.003 | 16 | 23.0 (42.0) |

Verdicts over all runs: SCI05 {'goal': 30}; SCI07 {'goal': 30}; INS10 {'fail': 2, 'threshold': 28}

---

Run 2026-12-25T05:10:53+00:00.  Provenance is in `manifest.json` next to this file.  Rerunning `tss study wp4_campaign` from the same commit and the same configuration reproduces it.
