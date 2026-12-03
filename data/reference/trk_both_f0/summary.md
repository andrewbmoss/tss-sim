# wp6_f0

WP6 Phase 1b: the error of the onboard starting plasma frequency, its pass-to-pass independence and cost

Status: **implemented**.  Work packages: WP6.  Claims: C2.  Requirements: SCI-18.

## (a) The error of the onboard start

860 runs of `C:/Users/Andrew/PhD/tss-sim-trk/results/trk/both_campaign` with a trace.  Error is `f0` less the true plasma frequency at the spacecraft; steps are the sweep's frequency step at `f0`.  The tracker's claim is an error within half a step.

| Source / method | Runs | Median (kHz) | 5th to 95th (kHz) | Median (steps) | 5th to 95th (steps) | RMS (steps) | Start above truth | Within half a step | Within step/sqrt(12) |
|---|---|---|---|---|---|---|---|---|---|
| onboard|lowest_o_offset | 136 | -0.2 | -137.3 to 312.4 | -0.00 | -1.32 to 3.45 | 2.87 | 49 % | 68 % | 51 % |
| onboard|resonance | 236 | 9.9 | -35.5 to 158.3 | 0.14 | -0.44 to 1.30 | 1.81 | 64 % | 85 % | 46 % |
| onboard|resonance_pair | 169 | -10.3 | -67.5 to 39.2 | -0.12 | -0.48 to 0.44 | 0.32 | 42 % | 97 % | 53 % |
| onboard|trace_floor | 164 | 18.2 | -21.5 to 104.6 | 0.17 | -0.35 to 0.91 | 1.54 | 68 % | 89 % | 58 % |
| onboard|trace_start | 155 | -26.7 | -67.6 to 41.8 | -0.26 | -0.50 to 0.28 | 0.46 | 20 % | 94 % | 49 % |
| all | 860 | -0.1 | -63.1 to 123.2 | -0.00 | -0.49 to 1.06 | 1.65 | 50 % | 87 % | 51 % |
| set chapman/off | 30 | -41.1 | -70.7 to 30.5 | -0.46 | -0.51 to 0.40 | 0.41 | 13 % | 80 % | 33 % |
| set chapman/on | 30 | 4.4 | -6.9 to 53.9 | 0.04 | -0.09 to 0.37 | 0.21 | 83 % | 100 % | 67 % |
| set isis1/off | 400 | -2.5 | -66.7 to 132.7 | -0.03 | -0.55 to 1.25 | 1.73 | 46 % | 88 % | 56 % |
| set isis1/on | 400 | 2.9 | -54.9 to 131.7 | 0.04 | -0.47 to 1.08 | 1.67 | 54 % | 86 % | 46 % |

## (b) Two passes of one ground track

160 pairs of ISIS-1 records on one pass (disjoint, seed 20261202, spacecraft heights within 150 km) at each offset, through the chain with clutter on, off.  `var(e1-e2)/(var(e1)+var(e2))` is 1 for independent errors and 0 for a common one.

| Offset | Clutter | Pairs | Correlation | Spearman | var(e1-e2)/(var(e1)+var(e2)) | Median plasma-frequency move (steps) |
|---|---|---|---|---|---|---|
| 1.0 min | on | 80 | 0.14 | -0.07 | 0.86 | 2.2 |
| 1.0 min | off | 80 | -0.05 | -0.15 | 1.05 | 2.2 |
| 1.0 min | all | 160 | 0.06 | -0.10 | 0.94 | 2.2 |
| 4.4 min | on | 80 | 0.10 | 0.09 | 0.90 | 5.8 |
| 4.4 min | off | 80 | 0.08 | 0.15 | 0.94 | 5.8 |
| 4.4 min | all | 160 | 0.10 | 0.15 | 0.91 | 5.8 |

By how far the true plasma frequency at the spacecraft moved between the two records (in steps), both offsets and both clutter states:

| Move (steps) | Pairs | Correlation | var(e1-e2)/(var(e1)+var(e2)) |
|---|---|---|---|
| <0.5 | 24 | 0.14 | 0.91 |
| 0.5-1 | 37 | -0.04 | 1.03 |
| 1-2 | 44 | 0.06 | 0.97 |
| >=2 | 215 | 0.08 | 0.92 |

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

Sigma of the height of a reflection level, the median over a case's levels, in metres; the starting value a normal of the stated fraction of `f0` cut off at the first sounding, by quadrature.  Range sigma per sounding: 300 m, 2241 m (the second is the tracker's typical 435 m times the calibration's clean scale).  Chapman cases: median over the six, and their range.

| Range sigma (m) | f0 accuracy | Median | Lowest case | Highest case | sigma_w at 1.0 min (m/s), median | sigma_w at 2.0 min (m/s), median | sigma_w at 4.4 min (m/s), median | sigma_w at 8.7 min (m/s), median |
|---|---|---|---|---|---|---|---|---|
| 300 | 0.1 % | 50 | 44 | 128 | 1.17 | 0.59 | 0.27 | 0.13 |
| 300 | 0.5 % | 127 | 49 | 603 | 2.98 | 1.49 | 0.68 | 0.34 |
| 300 | 1 % | 208 | 55 | 1175 | 4.89 | 2.45 | 1.11 | 0.56 |
| 300 | 2.5 % | 381 | 69 | 2322 | 8.98 | 4.49 | 2.04 | 1.03 |
| 2241 | 0.1 % | 347 | 223 | 389 | 8.19 | 4.09 | 1.86 | 0.94 |
| 2241 | 0.5 % | 370 | 262 | 679 | 8.71 | 4.36 | 1.98 | 1.00 |
| 2241 | 1 % | 383 | 308 | 1216 | 9.03 | 4.51 | 2.05 | 1.04 |
| 2241 | 2.5 % | 495 | 361 | 2343 | 11.67 | 5.84 | 2.65 | 1.34 |

---

Run 2026-12-03T02:00:39+00:00.  Provenance is in `manifest.json` next to this file.  Rerunning `tss study wp6_f0` from the same commit and the same configuration reproduces it.
