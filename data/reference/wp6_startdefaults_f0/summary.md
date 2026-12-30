# wp6_f0

WP6 Phase 1b: the error of the onboard starting plasma frequency, its pass-to-pass independence and cost

Status: **implemented**.  Work packages: WP6.  Claims: C2.  Requirements: SCI-18.

## (a) The error of the onboard start

860 runs of `data/reference/wp6_startdefaults_campaign` with a trace.  Error is `f0` less the true plasma frequency at the spacecraft; steps are the sweep's frequency step at `f0`.  The tracker's claim is an error within half a step.

| Source / method | Runs | Median (kHz) | 5th to 95th (kHz) | Median (steps) | 5th to 95th (steps) | RMS (steps) | Start above truth | Within half a step | Within step/sqrt(12) |
|---|---|---|---|---|---|---|---|---|---|
| onboard|lowest_o_offset | 138 | -4.1 | -146.6 to 307.3 | -0.05 | -1.32 to 2.57 | 2.81 | 46 % | 68 % | 50 % |
| onboard|resonance | 216 | 9.9 | -35.5 to 119.6 | 0.13 | -0.44 to 0.92 | 0.43 | 63 % | 89 % | 45 % |
| onboard|resonance_pair | 169 | -10.3 | -67.5 to 39.2 | -0.12 | -0.48 to 0.44 | 0.32 | 43 % | 97 % | 53 % |
| onboard|resonance_uh | 34 | -10.7 | -51.9 to 46.7 | -0.14 | -1.83 to 0.69 | 1.10 | 32 % | 68 % | 47 % |
| onboard|trace_floor | 148 | 16.2 | -21.5 to 101.9 | 0.17 | -0.35 to 0.70 | 1.61 | 67 % | 93 % | 61 % |
| onboard|trace_start | 155 | -26.7 | -67.6 to 37.8 | -0.27 | -0.50 to 0.25 | 0.33 | 19 % | 95 % | 48 % |
| all | 860 | -2.1 | -65.0 to 92.4 | -0.02 | -0.51 to 0.76 | 1.36 | 48 % | 88 % | 51 % |
| set chapman/off | 30 | -41.1 | -70.7 to 30.5 | -0.46 | -0.51 to 0.40 | 0.41 | 13 % | 80 % | 33 % |
| set chapman/on | 30 | 4.4 | -6.9 to 53.9 | 0.04 | -0.09 to 0.37 | 0.21 | 83 % | 100 % | 67 % |
| set isis1/off | 400 | -4.1 | -67.5 to 72.0 | -0.05 | -0.57 to 0.79 | 1.70 | 45 % | 88 % | 56 % |
| set isis1/on | 400 | 0.3 | -58.7 to 96.9 | 0.01 | -0.49 to 0.79 | 1.03 | 51 % | 88 % | 46 % |

## (b) Two passes of one ground track

160 pairs of ISIS-1 records on one pass (disjoint, seed 20261202, spacecraft heights within 150 km) at each offset, through the chain with clutter on, off.  `var(e1-e2)/(var(e1)+var(e2))` is 1 for independent errors and 0 for a common one.

| Offset | Clutter | Pairs | Correlation | Spearman | var(e1-e2)/(var(e1)+var(e2)) | Median plasma-frequency move (steps) |
|---|---|---|---|---|---|---|
| 1.0 min | on | 80 | -0.48 | -0.13 | 1.38 | 2.2 |
| 1.0 min | off | 80 | -0.03 | -0.06 | 1.03 | 2.2 |
| 1.0 min | all | 160 | -0.21 | -0.10 | 1.18 | 2.2 |
| 4.4 min | on | 80 | -0.06 | -0.00 | 1.06 | 5.9 |
| 4.4 min | off | 80 | 0.18 | 0.17 | 0.82 | 5.8 |
| 4.4 min | all | 160 | 0.11 | 0.11 | 0.89 | 5.9 |

By how far the true plasma frequency at the spacecraft moved between the two records (in steps), both offsets and both clutter states:

| Move (steps) | Pairs | Correlation | var(e1-e2)/(var(e1)+var(e2)) |
|---|---|---|---|
| <0.5 | 24 | -0.22 | 1.21 |
| 0.5-1 | 37 | -0.02 | 1.02 |
| 1-2 | 43 | 0.07 | 0.93 |
| >=2 | 216 | -0.20 | 1.17 |

## (c) The quadrature against the derivative and the Monte Carlo

The starting-value term of the height sigma at 200 draws, by the derivative and by quadrature over the bounded distribution, against the Monte Carlo of the inversion.  Share of levels within 10 % of the Monte Carlo, and the median ratio to it.

| Case | Rule | Derivative: within 10 % | median ratio | Quadrature: within 10 % | median ratio | Draws used (rejected) |
|---|---|---|---|---|---|---|
| mid_day_max | frac:0.005 | 7 % | 1.10 | 97 % | 0.97 | 195 (5) |
| mid_day_max | half_step | 3 % | 1.18 | 100 % | 0.97 | 162 (38) |
| mid_day_max | uniform | 7 % | 1.17 | 100 % | 0.96 | 190 (10) |
| mid_day_min | frac:0.005 | 97 % | 1.09 | 100 % | 1.06 | 200 (0) |
| mid_day_min | half_step | 0 % | 1.34 | 9 % | 1.10 | 165 (35) |
| mid_day_min | uniform | 3 % | 1.17 | 100 % | 1.04 | 200 (0) |
| mid_night_min | frac:0.005 | 100 % | 1.06 | 100 % | 1.02 | 200 (0) |
| mid_night_min | half_step | 10 % | 1.28 | 100 % | 1.05 | 167 (33) |
| mid_night_min | uniform | 80 % | 1.05 | 90 % | 0.94 | 199 (1) |
| eq_evening_max | frac:0.005 | 17 % | 1.18 | 100 % | 0.94 | 173 (27) |
| eq_evening_max | half_step | 17 % | 1.19 | 100 % | 0.94 | 158 (42) |
| eq_evening_max | uniform | 17 % | 1.28 | 100 % | 1.06 | 178 (22) |
| high_night | frac:0.005 | 100 % | 1.03 | 100 % | 1.01 | 200 (0) |
| high_night | half_step | 0 % | 1.36 | 100 % | 1.01 | 173 (27) |
| high_night | uniform | 8 % | 1.16 | 100 % | 0.98 | 199 (1) |
| smoke | frac:0.005 | 96 % | 1.05 | 100 % | 1.01 | 200 (0) |
| smoke | half_step | 0 % | 1.28 | 100 % | 1.03 | 162 (38) |
| smoke | uniform | 4 % | 1.21 | 91 % | 1.08 | 198 (2) |
| exp_theta_5 | frac:0.005 | 100 % | 1.01 | 100 % | 1.00 | 200 (0) |
| exp_theta_5 | half_step | 0 % | 1.21 | 100 % | 0.92 | 173 (27) |
| exp_theta_5 | uniform | 100 % | 1.05 | 100 % | 0.98 | 195 (5) |
| exp_theta_10 | frac:0.005 | 100 % | 1.04 | 100 % | 1.01 | 200 (0) |
| exp_theta_10 | half_step | 0 % | 1.34 | 100 % | 1.01 | 165 (35) |
| exp_theta_10 | uniform | 2 % | 1.21 | 100 % | 1.03 | 198 (2) |
| exp_theta_30 | frac:0.005 | 100 % | 1.08 | 100 % | 1.02 | 200 (0) |
| exp_theta_30 | half_step | 2 % | 1.24 | 100 % | 1.02 | 170 (30) |
| exp_theta_30 | uniform | 2 % | 1.16 | 100 % | 0.99 | 195 (5) |
| exp_theta_50 | frac:0.005 | 100 % | 1.02 | 100 % | 0.97 | 200 (0) |
| exp_theta_50 | half_step | 0 % | 1.19 | 100 % | 0.96 | 161 (39) |
| exp_theta_50 | uniform | 2 % | 1.21 | 98 % | 1.04 | 196 (4) |
| exp_theta_70 | frac:0.005 | 100 % | 1.05 | 100 % | 0.99 | 200 (0) |
| exp_theta_70 | half_step | 0 % | 1.25 | 100 % | 1.00 | 165 (35) |
| exp_theta_70 | uniform | 4 % | 1.12 | 98 % | 0.96 | 197 (3) |
| exp_theta_90 | frac:0.005 | 100 % | 1.05 | 100 % | 1.00 | 200 (0) |
| exp_theta_90 | half_step | 0 % | 1.23 | 98 % | 0.98 | 170 (30) |
| exp_theta_90 | uniform | 2 % | 1.17 | 100 % | 1.00 | 200 (0) |

## (d) What an accuracy of the starting frequency costs

Sigma of the height of a reflection level, the median over a case's levels, in metres; the starting value a normal of the stated fraction of `f0` cut off at the first sounding, by quadrature.  Range sigma per sounding: 300 m, 585 m (the second is the tracker's typical 435 m times the calibration's clean scale).  Chapman cases: median over the six, and their range.

| Range sigma (m) | f0 accuracy | Median | Lowest case | Highest case | sigma_w at 1.0 min (m/s), median | sigma_w at 2.0 min (m/s), median | sigma_w at 4.4 min (m/s), median | sigma_w at 8.7 min (m/s), median |
|---|---|---|---|---|---|---|---|---|
| 300 | 0.1 % | 50 | 35 | 116 | 1.17 | 0.59 | 0.27 | 0.13 |
| 300 | 0.5 % | 80 | 49 | 533 | 1.88 | 0.94 | 0.43 | 0.22 |
| 300 | 1 % | 135 | 52 | 975 | 3.18 | 1.59 | 0.72 | 0.37 |
| 300 | 2.5 % | 291 | 59 | 2004 | 6.85 | 3.43 | 1.56 | 0.79 |
| 585 | 0.1 % | 97 | 62 | 137 | 2.28 | 1.14 | 0.52 | 0.26 |
| 585 | 0.5 % | 110 | 95 | 538 | 2.60 | 1.30 | 0.59 | 0.30 |
| 585 | 1 % | 153 | 95 | 978 | 3.62 | 1.81 | 0.82 | 0.42 |
| 585 | 2.5 % | 300 | 102 | 2005 | 7.08 | 3.54 | 1.61 | 0.81 |

---

Run 2026-12-29T17:39:11+00:00.  Provenance is in `manifest.json` next to this file.  Rerunning `tss study wp6_f0` from the same commit and the same configuration reproduces it.
