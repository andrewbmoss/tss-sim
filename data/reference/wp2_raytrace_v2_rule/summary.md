# wp2_raytrace_v2

WP2 P1, V2 for L1: the analytic tier against PHaRLAP ray tracing at vertical incidence

Status: **implemented**.  Work packages: WP2, WP8.  Claims: C1, C2.  Requirements: INS-01a, INS-01b.

PHaRLAP raytrace_3d against the analytic tier, vertical incidence, 36 cases (six Chapman classes, IGRF field, horizontally uniform, 48 frequencies each, O and X; the controls repeat the 500 km case with no field).  Virtual range is half the round-trip group range.  Criterion: at most one range cell of the A1 stepped sweep, 1.0 km from 3 MHz up and 3 MHz / f below (9.1 km at 0.33 MHz); the share within a flat 1.0 km is given beside it.  **Agreement rule** (Andrew, 24 Dec 2026): a row with an echo in both tiers agrees if its virtual range is within one cell, or if the frequency shift that would remove the difference (the range difference over the analytic range's slope) is within one A1 step, min(0.05 f, 150 kHz) from INS-02; the stricter goal step min(0.025 f, 150 kHz) is counted beside it.  The tiers must also agree on whether there is an echo.  The split into rows near and away from the cutoff, a virtual range of more than 2 times the geometric range to the reflection point, is descriptive only and does not enter the rule.

| Rows | Mode | Echo in both | Largest (km) | 95th percentile (km) | Median (km) | Within one cell | Agree by the rule (rows that fail; at the goal step) | Away from cutoff: median / largest (km), within cell | Near cutoff: n, largest (km), largest equivalent frequency shift (kHz) | Disagree on echo | Other branch (analytic evanescent) |
|---|---|---|---|---|---|---|---|---|---|---|---|
| with the field | O | 984 of 1440 | 195.25 | 1.99 | 0.398 | 87.1 % | 100.0 % (0; 0) | 0.41 / 38.18, 91.4 % | 497, 195.3, 37.6 | 0 | 85 |
| with the field | X | 987 of 1440 | 42.16 | 1.17 | 0.234 | 95.1 % | 100.0 % (0; 0) | 0.24 / 9.04, 96.0 % | 539, 42.2, 102.3 | 0 | 60 |
| no field (control) | O | 179 of 288 | 14.80 | 1.24 | 0.129 | 94.4 % | 100.0 % (0; 0) | 0.15 / 1.75, 96.0 % | 154, 14.8, 11.7 | 0 | 0 |

With the field, largest differences: O: reflection height 1.22 km, absorption 100.13 dB (PHaRLAP over analytic, median ratio 1.71), amplitude 99.96 dB, lateral offset 76.1 km; X: reflection height 0.31 km, absorption 19.25 dB (PHaRLAP over analytic, median ratio 3.62), amplitude 19.05 dB, lateral offset 24.8 km.
With no field, largest differences: O: reflection height 0.36 km, absorption 0.62 dB (PHaRLAP over analytic, median ratio 1.00), amplitude 0.85 dB, lateral offset 0.0 km.

PHaRLAP against itself, the 45 deg, 500 km cases with the field (the range at the tier's settings, 1e-10 with steps 0.001 to 1 km on a 5 km grid, against the range at the toolkit's suggested tolerance 1e-8 with steps 0.01 to 5 km, at 1e-12, and on a 2.5 km grid), rows with an echo in both:

| Change | Mode | Rows | Median (km) | 95th percentile (km) | Largest away from cutoff (km) | Largest near cutoff (km) |
|---|---|---|---|---|---|---|
| toolkit_tolerance | O | 197 | 0.085 | 0.53 | 0.79 | 2.0 |
| toolkit_tolerance | X | 181 | 0.103 | 0.43 | 0.74 | 0.8 |
| tolerance_1e-12 | O | 167 | 0.004 | 0.07 | 0.13 | 0.4 |
| tolerance_1e-12 | X | 160 | 0.009 | 0.06 | 0.05 | 0.2 |
| grid | O | 197 | 0.150 | 0.86 | 2.49 | 12.3 |
| grid | X | 181 | 0.206 | 1.26 | 1.33 | 5.7 |

Worst cases by largest range difference away from the cutoff:

| Case | Mode | Largest away from cutoff (km) | Largest overall (km) | Within one cell |
|---|---|---|---|---|
| eq_evening_max:45:1400 | O | 38.18 | 38.18 | 79 % |
| smoke:45:900 | O | 11.05 | 11.05 | 95 % |
| eq_evening_max:45:1400 | X | 9.04 | 9.04 | 95 % |
| high_night:45:900 | X | 7.31 | 7.31 | 94 % |
| mid_day_min:45:1400 | O | 6.55 | 6.55 | 90 % |
| smoke:45:900 | X | 5.99 | 5.99 | 98 % |
| high_night:45:1400 | X | 5.24 | 5.24 | 97 % |
| mid_night_min:45:1400 | O | 5.24 | 5.24 | 95 % |

PHaRLAP V4.7.4 (2025-07-14) (pharlap_4.7); tolerance [1e-10, 0.001, 1] (21 of the 2789 traced rows ran out of path points and were traced again at the next setting, 21 at setting 2, 0 at setting 3 (settings in the sidecar)); grid step 5 km.  The analytic tier reads the profile linearly between its 5 km nodes and integrates a plane-stratified path; PHaRLAP interpolates its grid smoothly and traces a spherical, WGS84 path.  Both go through the same state, field and collision frequency, so none of the difference is in the inputs.  The analytic absorption is field-free and PHaRLAP's is magnetoionic.

---

Run 2026-12-25T00:58:34+00:00.  Provenance is in `manifest.json` next to this file.  Rerunning `tss study wp2_raytrace_v2` from the same commit and the same configuration reproduces it.
