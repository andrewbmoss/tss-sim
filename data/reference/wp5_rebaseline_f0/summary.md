# wp6_f0

WP6 Phase 1b: the error of the onboard starting plasma frequency, its pass-to-pass independence and cost

Status: **implemented**.  Work packages: WP6.  Claims: C2.  Requirements: SCI-18.

## (a) The error of the onboard start

860 runs of `data/reference/wp5_rebaseline_campaign` with a trace.  Error is `f0` less the true plasma frequency at the spacecraft; steps are the sweep's frequency step at `f0`.  The tracker's claim is an error within half a step.

| Source / method | Runs | Median (kHz) | 5th to 95th (kHz) | Median (steps) | 5th to 95th (steps) | RMS (steps) | Start above truth | Within half a step | Within step/sqrt(12) |
|---|---|---|---|---|---|---|---|---|---|
| onboard|lowest_o_offset | 138 | -4.1 | -146.6 to 307.3 | -0.05 | -1.32 to 2.57 | 2.81 | 46 % | 68 % | 50 % |
| onboard|resonance | 219 | 9.8 | -35.2 to 119.3 | 0.13 | -0.44 to 0.89 | 0.43 | 63 % | 89 % | 46 % |
| onboard|resonance_pair | 171 | -9.1 | -67.5 to 39.0 | -0.11 | -0.48 to 0.44 | 0.32 | 43 % | 97 % | 53 % |
| onboard|resonance_uh | 31 | -9.6 | -52.5 to 46.9 | -0.13 | -1.90 to 0.56 | 1.11 | 32 % | 74 % | 52 % |
| onboard|trace_floor | 146 | 14.6 | -21.5 to 103.2 | 0.16 | -0.35 to 0.70 | 1.62 | 66 % | 93 % | 62 % |
| onboard|trace_start | 155 | -26.7 | -67.6 to 37.8 | -0.27 | -0.50 to 0.25 | 0.33 | 19 % | 95 % | 48 % |
| all | 860 | -2.1 | -65.0 to 92.4 | -0.02 | -0.50 to 0.72 | 1.36 | 48 % | 88 % | 51 % |
| set chapman/off | 30 | -41.1 | -70.7 to 30.5 | -0.46 | -0.51 to 0.40 | 0.41 | 13 % | 80 % | 33 % |
| set chapman/on | 30 | 4.4 | -6.9 to 53.9 | 0.04 | -0.09 to 0.37 | 0.21 | 83 % | 100 % | 67 % |
| set isis1/off | 400 | -4.1 | -67.5 to 72.0 | -0.05 | -0.57 to 0.79 | 1.70 | 45 % | 88 % | 56 % |
| set isis1/on | 400 | 0.3 | -58.7 to 96.9 | 0.01 | -0.48 to 0.78 | 1.02 | 51 % | 89 % | 47 % |

## (b) Two passes of one ground track

160 pairs of ISIS-1 records on one pass (disjoint, seed 20261202, spacecraft heights within 150 km) at each offset, through the chain with clutter on, off.  `var(e1-e2)/(var(e1)+var(e2))` is 1 for independent errors and 0 for a common one.

| Offset | Clutter | Pairs | Correlation | Spearman | var(e1-e2)/(var(e1)+var(e2)) | Median plasma-frequency move (steps) |
|---|---|---|---|---|---|---|
| 1.0 min | on | 80 | -0.46 | -0.13 | 1.35 | 2.2 |
| 1.0 min | off | 80 | -0.03 | -0.06 | 1.03 | 2.2 |
| 1.0 min | all | 160 | -0.21 | -0.10 | 1.17 | 2.2 |
| 4.4 min | on | 80 | 0.06 | 0.02 | 0.95 | 5.9 |
| 4.4 min | off | 80 | 0.18 | 0.17 | 0.82 | 5.8 |
| 4.4 min | all | 160 | 0.14 | 0.13 | 0.87 | 5.9 |

By how far the true plasma frequency at the spacecraft moved between the two records (in steps), both offsets and both clutter states:

| Move (steps) | Pairs | Correlation | var(e1-e2)/(var(e1)+var(e2)) |
|---|---|---|---|
| <0.5 | 24 | 0.14 | 0.91 |
| 0.5-1 | 37 | -0.02 | 1.02 |
| 1-2 | 43 | 0.07 | 0.93 |
| >=2 | 216 | -0.19 | 1.16 |

## (c) The quadrature against the derivative and the Monte Carlo

The starting-value term of the height sigma at 200 draws, by the derivative and by quadrature over the bounded distribution, against the Monte Carlo of the inversion.  Share of levels within 10 % of the Monte Carlo, and the median ratio to it.

| Case | Rule | Derivative: within 10 % | median ratio | Quadrature: within 10 % | median ratio | Draws used (rejected) |
|---|---|---|---|---|---|---|
| mid_day_max | frac:0.005 | 100 % | 0.98 | 100 % | 0.98 | 195 (5) |
| mid_day_max | half_step | 0 % | 1.25 | 100 % | 1.01 | 165 (35) |
| mid_day_max | uniform | 0 % | 0.89 | 100 % | 0.95 | 200 (0) |
| mid_day_min | frac:0.005 | 100 % | 1.04 | 100 % | 1.05 | 200 (0) |
| mid_day_min | half_step | 0 % | 1.35 | 100 % | 1.08 | 166 (34) |
| mid_day_min | uniform | 100 % | 1.00 | 100 % | 1.06 | 200 (0) |
| mid_night_min | frac:0.005 | 100 % | 1.01 | 100 % | 1.01 | 200 (0) |
| mid_night_min | half_step | 0 % | 1.26 | 100 % | 1.00 | 168 (32) |
| mid_night_min | uniform | 100 % | 0.96 | 100 % | 1.02 | 200 (0) |
| eq_evening_max | frac:0.005 | 0 % | 1.12 | 100 % | 0.97 | 178 (22) |
| eq_evening_max | half_step | 0 % | 1.25 | 100 % | 0.96 | 165 (35) |
| eq_evening_max | uniform | 50 % | 0.90 | 100 % | 0.98 | 200 (0) |
| high_night | frac:0.005 | 100 % | 1.00 | 100 % | 1.00 | 200 (0) |
| high_night | half_step | 0 % | 1.35 | 100 % | 1.05 | 174 (26) |
| high_night | uniform | 100 % | 1.00 | 100 % | 1.00 | 200 (0) |
| smoke | frac:0.005 | 100 % | 0.99 | 100 % | 1.00 | 200 (0) |
| smoke | half_step | 0 % | 1.30 | 100 % | 1.02 | 162 (38) |
| smoke | uniform | 100 % | 0.98 | 100 % | 1.05 | 200 (0) |
| exp_theta_5 | frac:0.005 | 100 % | 1.01 | 100 % | 1.01 | 200 (0) |
| exp_theta_5 | half_step | 0 % | 1.20 | 100 % | 0.93 | 177 (23) |
| exp_theta_5 | uniform | 100 % | 0.98 | 100 % | 0.98 | 200 (0) |
| exp_theta_10 | frac:0.005 | 100 % | 1.02 | 100 % | 1.02 | 200 (0) |
| exp_theta_10 | half_step | 0 % | 1.31 | 100 % | 1.03 | 166 (34) |
| exp_theta_10 | uniform | 100 % | 1.02 | 100 % | 1.02 | 200 (0) |
| exp_theta_30 | frac:0.005 | 100 % | 1.00 | 100 % | 1.01 | 200 (0) |
| exp_theta_30 | half_step | 0 % | 1.31 | 100 % | 1.05 | 171 (29) |
| exp_theta_30 | uniform | 98 % | 0.93 | 100 % | 0.99 | 200 (0) |
| exp_theta_50 | frac:0.005 | 100 % | 0.93 | 100 % | 0.94 | 200 (0) |
| exp_theta_50 | half_step | 0 % | 1.24 | 100 % | 0.98 | 164 (36) |
| exp_theta_50 | uniform | 100 % | 0.97 | 100 % | 1.03 | 200 (0) |
| exp_theta_70 | frac:0.005 | 100 % | 0.97 | 100 % | 0.99 | 200 (0) |
| exp_theta_70 | half_step | 0 % | 1.23 | 100 % | 0.97 | 168 (32) |
| exp_theta_70 | uniform | 0 % | 0.88 | 100 % | 0.94 | 200 (0) |
| exp_theta_90 | frac:0.005 | 100 % | 1.00 | 100 % | 1.02 | 200 (0) |
| exp_theta_90 | half_step | 0 % | 1.21 | 100 % | 0.96 | 172 (28) |
| exp_theta_90 | uniform | 98 % | 0.94 | 100 % | 1.01 | 200 (0) |

## (d) What an accuracy of the starting frequency costs

Sigma of the height of a reflection level, the median over a case's levels, in metres; the starting value a normal of the stated fraction of `f0` cut off at the first sounding, by quadrature.  Range sigma per sounding: 300 m, 599 m (the second is the tracker's typical 435 m times the calibration's clean scale).  Chapman cases: median over the six, and their range.

| Range sigma (m) | f0 accuracy | Median | Lowest case | Highest case | sigma_w at 1.0 min (m/s), median | sigma_w at 2.0 min (m/s), median | sigma_w at 4.4 min (m/s), median | sigma_w at 8.7 min (m/s), median |
|---|---|---|---|---|---|---|---|---|
| 300 | 0.1 % | 50 | 44 | 128 | 1.17 | 0.59 | 0.27 | 0.13 |
| 300 | 0.5 % | 127 | 49 | 603 | 2.98 | 1.49 | 0.68 | 0.34 |
| 300 | 1 % | 208 | 55 | 1175 | 4.89 | 2.45 | 1.11 | 0.56 |
| 300 | 2.5 % | 381 | 69 | 2322 | 8.98 | 4.49 | 2.04 | 1.03 |
| 599 | 0.1 % | 99 | 68 | 147 | 2.33 | 1.16 | 0.53 | 0.27 |
| 599 | 0.5 % | 148 | 96 | 607 | 3.49 | 1.74 | 0.79 | 0.40 |
| 599 | 1 % | 221 | 99 | 1177 | 5.20 | 2.60 | 1.18 | 0.60 |
| 599 | 2.5 % | 388 | 109 | 2323 | 9.16 | 4.58 | 2.08 | 1.05 |

---

Run 2026-12-17T06:28:09+00:00.  Provenance is in `manifest.json` next to this file.  Rerunning `tss study wp6_f0` from the same commit and the same configuration reproduces it.
