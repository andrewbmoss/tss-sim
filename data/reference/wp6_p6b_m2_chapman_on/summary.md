# wp4_campaign

WP4 evaluation harness: profiles x seeds end to end; SCI-05/07, INS-05/10 and O-trace completeness

Status: **implemented**.  Work packages: WP4.  Claims: C1, C2, C4.  Requirements: SCI-05, SCI-07, INS-05, INS-10.

# wp4_campaign: clutter on

6 profiles x 5 seeds on leo_500km_single (30 runs).  Tolerance for a trace match: 2 x column range resolution + 15 km.

| Profile | SCI-05 med (worst) | SCI-07 km med (worst) | INS-10 dB med (worst) | S/(N+C) dB med | O complete med (worst) | on X | false | spurious | O bias km | X bias km | label err | X samples | gap above hmF2 km med (worst) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| mid_day_max | 0.006 (0.017) | 0.9 (3.3) | 14.8 (11.8) | 14.3 | 0.93 (0.93) | 0.00 | 0.03 | 0 | -2.0 | nan | 0.000 | 30 | 22.7 (23.1) |
| mid_day_min | 0.016 (0.023) | 1.5 (2.0) | 26.6 (23.0) | 6.6 | 0.76 (0.58) | 0.06 | 0.00 | 0 | -1.8 | 6.3 | 0.055 | 31 | 4.6 (5.9) |
| mid_night_min | 0.002 (0.007) | 0.3 (1.2) | -2.7 (-13.6) | -6.0 | 0.67 (0.67) | 0.00 | 0.00 | 0 | -0.9 | nan | 0.000 | 7 | 51.5 (52.1) |
| eq_evening_max | 0.005 (0.014) | 0.2 (0.4) | 16.6 (14.9) | 3.7 | 0.80 (0.80) | 0.00 | 0.00 | 3 | -0.6 | nan | 0.000 | 7 | 0.0 (40.9) |
| high_night | 0.006 (0.011) | 0.8 (0.9) | 23.6 (18.0) | 7.2 | 0.83 (0.83) | 0.00 | 0.00 | 0 | 0.2 | nan | 0.000 | 9 | 30.7 (30.8) |
| smoke | 0.021 (0.029) | 2.6 (4.1) | 24.0 (21.5) | 16.4 | 0.59 (0.50) | 0.05 | 0.05 | 0 | -0.6 | 2.7 | 0.161 | 21 | 22.5 (25.4) |
| **all** | 0.008 (0.029) | 0.9 (4.1) | 20.5 (-13.6) | 7.5 | 0.80 (0.50) | 0.00 | 0.00 | 0 | -0.9 | 6.1 | 0.047 | 18 | 22.6 (52.1) |

Verdicts over all runs: SCI05 {'goal': 30}; SCI07 {'goal': 30}; INS10 {'fail': 4, 'threshold': 26}

---

Run 2026-12-25T05:07:02+00:00.  Provenance is in `manifest.json` next to this file.  Rerunning `tss study wp4_campaign` from the same commit and the same configuration reproduces it.
