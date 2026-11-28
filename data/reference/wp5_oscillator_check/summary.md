# wp5_oscillator_check: the range-correlation cancellation, theory against simulation

Definitions in `scripts/wp5_oscillator_check.py`.

## drift

| scene_id | f_mhz | delay_ms | range_km | mu_sat | sweeps | gate_ms | oscillator | reference | estimator | draws | formed | predicted_rms_mps | predicted_on_grid_rms_mps | simulated_rms_mps | simulated_mean_mps | ratio | budget_formula_mps | budget_over_simulated |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| A_free_3MHz_500km_x0_v25 | 3 | 3.336 | 500 | 1 | 329 | 18.84 | threshold | shared | pinned | 400 | 400 | 0.03231 | 0.03172 | 0.03094 | 0.001314 | 0.9574 | 8.694 | 281 |
| A_free_3MHz_500km_x0_v25 | 3 | 3.336 | 500 | 1 | 329 | 18.84 | threshold | shared | joint | 400 | 400 | 0.01717 | 0.01602 | 0.01589 | 0.000651 | 0.9253 | 8.694 | 547.2 |
| A_free_3MHz_500km_x0_v25 | 3 | 3.336 | 500 | 1 | 329 | 18.84 | threshold | shared | joint_fading | 400 | 400 | nan | nan | 0.01206 | 6.768e-05 | nan | 8.694 | 721.1 |
| A_free_3MHz_500km_x0_v25 | 3 | 3.336 | 500 | 1 | 329 | 18.84 | goal | shared | pinned | 200 | 200 | 0.001783 | 0.00175 | 0.001687 | -9.835e-05 | 0.9464 | 0.4797 | 284.3 |
| A_free_3MHz_500km_x0_v25 | 3 | 3.336 | 500 | 1 | 329 | 18.84 | goal | shared | joint | 200 | 200 | 0.0009474 | 0.0008837 | 0.0008749 | -5.725e-05 | 0.9235 | 0.4797 | 548.3 |
| A_free_3MHz_500km_x0_v25 | 3 | 3.336 | 500 | 1 | 329 | 18.84 | goal | shared | joint_fading | 200 | 200 | nan | nan | 0.001076 | -0.0006483 | nan | 0.4797 | 445.7 |
| A_free_5MHz_500km_x0_v25 | 5 | 3.336 | 500 | 1 | 199 | 18.84 | threshold | shared | pinned | 400 | 400 | 0.05331 | 0.05233 | 0.05554 | 0.00437 | 1.042 | 8.694 | 156.5 |
| A_free_5MHz_500km_x0_v25 | 5 | 3.336 | 500 | 1 | 199 | 18.84 | threshold | shared | joint | 400 | 400 | 0.02763 | 0.02556 | 0.02738 | 0.0006702 | 0.991 | 8.694 | 317.5 |
| A_free_5MHz_500km_x0_v25 | 5 | 3.336 | 500 | 1 | 199 | 18.84 | threshold | shared | joint_fading | 400 | 400 | nan | nan | 0.01807 | -0.00169 | nan | 8.694 | 481.2 |
| A_free_5MHz_500km_x0_v25 | 5 | 3.336 | 500 | 1 | 199 | 18.84 | goal | shared | pinned | 200 | 200 | 0.002941 | 0.002887 | 0.002914 | 0.0002417 | 0.9907 | 0.4797 | 164.6 |
| A_free_5MHz_500km_x0_v25 | 5 | 3.336 | 500 | 1 | 199 | 18.84 | goal | shared | joint | 200 | 200 | 0.001525 | 0.00141 | 0.00143 | 4.658e-07 | 0.938 | 0.4797 | 335.4 |
| A_free_5MHz_500km_x0_v25 | 5 | 3.336 | 500 | 1 | 199 | 18.84 | goal | shared | joint_fading | 200 | 200 | nan | nan | 0.0009236 | -4.611e-05 | nan | 0.4797 | 519.4 |
| A_free_5MHz_500km_x0_v25 | 5 | 3.336 | 500 | 1 | 199 | 18.84 | threshold | independent | pinned | 200 | 131 | 10.95 | 10.95 | 11.65 | 0.7638 | 1.064 | 8.694 | 0.7465 |
| A_free_5MHz_500km_x0_v25 | 5 | 3.336 | 500 | 1 | 199 | 18.84 | threshold | independent | joint | 200 | 131 | 6.963 | 6.963 | 12.54 | 1.199 | 1.801 | 8.694 | 0.6935 |
| A_free_5MHz_500km_x0_v25 | 5 | 3.336 | 500 | 1 | 199 | 18.84 | threshold | independent | joint_fading | 200 | 131 | nan | nan | 7.582 | 0.5123 | nan | 8.694 | 1.147 |
| A_free_10MHz_500km_x0_v25 | 10 | 3.336 | 500 | 1 | 101 | 18.84 | threshold | shared | pinned | 400 | 400 | 0.1057 | 0.1038 | 0.09921 | -0.001529 | 0.9386 | 8.694 | 87.63 |
| A_free_10MHz_500km_x0_v25 | 10 | 3.336 | 500 | 1 | 101 | 18.84 | threshold | shared | joint | 400 | 400 | 0.05482 | 0.05083 | 0.04988 | 0.001289 | 0.9099 | 8.694 | 174.3 |
| A_free_10MHz_500km_x0_v25 | 10 | 3.336 | 500 | 1 | 101 | 18.84 | threshold | shared | joint_fading | 400 | 400 | nan | nan | 0.03173 | 0.0003801 | nan | 8.694 | 274 |
| A_free_10MHz_500km_x0_v25 | 10 | 3.336 | 500 | 1 | 101 | 18.84 | goal | shared | pinned | 200 | 200 | 0.005832 | 0.005729 | 0.005361 | -0.0003149 | 0.9192 | 0.4797 | 89.47 |
| A_free_10MHz_500km_x0_v25 | 10 | 3.336 | 500 | 1 | 101 | 18.84 | goal | shared | joint | 200 | 200 | 0.003025 | 0.002804 | 0.002757 | -0.0001489 | 0.9116 | 0.4797 | 174 |
| A_free_10MHz_500km_x0_v25 | 10 | 3.336 | 500 | 1 | 101 | 18.84 | goal | shared | joint_fading | 200 | 200 | nan | nan | 0.001755 | -0.0001065 | nan | 0.4797 | 273.2 |
| A_free_10MHz_500km_x0_v25 | 10 | 3.336 | 500 | 1 | 101 | 18.84 | threshold | independent | pinned | 200 | 80 | 11.04 | 11.04 | 11.99 | -1.695 | 1.086 | 8.694 | 0.7253 |
| A_free_10MHz_500km_x0_v25 | 10 | 3.336 | 500 | 1 | 101 | 18.84 | threshold | independent | joint | 200 | 80 | 7.067 | 7.067 | 12.59 | -1.758 | 1.782 | 8.694 | 0.6903 |
| A_free_10MHz_500km_x0_v25 | 10 | 3.336 | 500 | 1 | 101 | 18.84 | threshold | independent | joint_fading | 200 | 80 | nan | nan | 8.164 | -0.9577 | nan | 8.694 | 1.065 |
| A_free_5MHz_1000km_x0_v25 | 5 | 6.671 | 1000 | 1 | 395 | 15.51 | threshold | shared | pinned | 400 | 400 | 0.05346 | 0.05246 | 0.05691 | 0.001193 | 1.064 | 8.694 | 152.8 |
| A_free_5MHz_1000km_x0_v25 | 5 | 6.671 | 1000 | 1 | 395 | 15.51 | threshold | shared | joint | 400 | 400 | 0.02733 | 0.0253 | 0.029 | 0.0004392 | 1.061 | 8.694 | 299.8 |
| A_free_5MHz_1000km_x0_v25 | 5 | 6.671 | 1000 | 1 | 395 | 15.51 | threshold | shared | joint_fading | 400 | 400 | nan | nan | 0.01759 | 0.0008029 | nan | 8.694 | 494.2 |
| A_free_5MHz_1000km_x0_v25 | 5 | 6.671 | 1000 | 1 | 395 | 15.51 | goal | shared | pinned | 200 | 200 | 0.00295 | 0.002895 | 0.002949 | 4.469e-05 | 0.9997 | 0.4797 | 162.7 |
| A_free_5MHz_1000km_x0_v25 | 5 | 6.671 | 1000 | 1 | 395 | 15.51 | goal | shared | joint | 200 | 200 | 0.001508 | 0.001396 | 0.001536 | 9.267e-06 | 1.019 | 0.4797 | 312.2 |
| A_free_5MHz_1000km_x0_v25 | 5 | 6.671 | 1000 | 1 | 395 | 15.51 | goal | shared | joint_fading | 200 | 200 | nan | nan | 0.001093 | -0.0002927 | nan | 0.4797 | 438.7 |
| E_plasma_5MHz_P500km_v25 | 5 | 3.336 | 500 | 0.9537 | 209 | 18.84 | threshold | shared | pinned | 400 | 400 | 0.05591 | 0.05498 | 0.05634 | -0.001937 | 1.008 | 9.116 | 161.8 |
| E_plasma_5MHz_P500km_v25 | 5 | 3.336 | 500 | 0.9537 | 209 | 18.84 | threshold | shared | joint | 400 | 400 | 0.02822 | 0.02622 | 0.02702 | -0.002015 | 0.9573 | 9.116 | 337.4 |
| E_plasma_5MHz_P500km_v25 | 5 | 3.336 | 500 | 0.9537 | 209 | 18.84 | threshold | shared | joint_fading | 400 | 400 | nan | nan | 0.01864 | -0.00158 | nan | 9.116 | 489 |
| E_plasma_5MHz_P500km_v25 | 5 | 3.336 | 500 | 0.9537 | 209 | 18.84 | goal | shared | pinned | 200 | 200 | 0.003085 | 0.003034 | 0.003177 | -0.0001063 | 1.03 | 0.5029 | 158.3 |
| E_plasma_5MHz_P500km_v25 | 5 | 3.336 | 500 | 0.9537 | 209 | 18.84 | goal | shared | joint | 200 | 200 | 0.001557 | 0.001447 | 0.001537 | -0.0001486 | 0.9874 | 0.5029 | 327.1 |
| E_plasma_5MHz_P500km_v25 | 5 | 3.336 | 500 | 0.9537 | 209 | 18.84 | goal | shared | joint_fading | 200 | 200 | nan | nan | 0.001098 | -0.0002859 | nan | 0.5029 | 458.2 |
| E_plasma_10MHz_P500km_v25 | 10 | 3.336 | 500 | 0.9887 | 101 | 18.84 | threshold | shared | pinned | 400 | 400 | 0.1069 | 0.105 | 0.1004 | -0.001545 | 0.9386 | 8.794 | 87.63 |
| E_plasma_10MHz_P500km_v25 | 10 | 3.336 | 500 | 0.9887 | 101 | 18.84 | threshold | shared | joint | 400 | 400 | 0.05544 | 0.05141 | 0.05045 | 0.001305 | 0.9099 | 8.794 | 174.3 |
| E_plasma_10MHz_P500km_v25 | 10 | 3.336 | 500 | 0.9887 | 101 | 18.84 | threshold | shared | joint_fading | 400 | 400 | nan | nan | 0.03213 | 0.0003639 | nan | 8.794 | 273.7 |
| E_plasma_10MHz_P500km_v25 | 10 | 3.336 | 500 | 0.9887 | 101 | 18.84 | goal | shared | pinned | 200 | 200 | 0.005899 | 0.005795 | 0.005423 | -0.0003183 | 0.9193 | 0.4852 | 89.47 |
| E_plasma_10MHz_P500km_v25 | 10 | 3.336 | 500 | 0.9887 | 101 | 18.84 | goal | shared | joint | 200 | 200 | 0.003059 | 0.002836 | 0.002789 | -0.0001505 | 0.9116 | 0.4852 | 174 |
| E_plasma_10MHz_P500km_v25 | 10 | 3.336 | 500 | 0.9887 | 101 | 18.84 | goal | shared | joint_fading | 200 | 200 | nan | nan | 0.001786 | -0.0001349 | nan | 0.4852 | 271.6 |

## phase_step

| scene_id | f_mhz | delay_ms | range_km | mu_sat | sweeps | gate_ms | oscillator | reference | draws | predicted_rms_rad | simulated_rms_rad | ratio |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| A_free_3MHz_500km_x0_v25 | 3 | 3.336 | 500 | 1 | 329 | 18.84 | threshold | shared | 400 | 0.005488 | 0.005502 | 1.003 |
| A_free_3MHz_500km_x0_v25 | 3 | 3.336 | 500 | 1 | 329 | 18.84 | goal | shared | 200 | 0.0003028 | 0.0003028 | 1 |
| A_free_5MHz_500km_x0_v25 | 5 | 3.336 | 500 | 1 | 199 | 18.84 | threshold | shared | 400 | 0.009146 | 0.009127 | 0.9979 |
| A_free_5MHz_500km_x0_v25 | 5 | 3.336 | 500 | 1 | 199 | 18.84 | goal | shared | 200 | 0.0005046 | 0.0005022 | 0.9952 |
| A_free_5MHz_500km_x0_v25 | 5 | 3.336 | 500 | 1 | 199 | 18.84 | threshold | independent | 200 | 0.1054 | 0.1057 | 1.003 |
| A_free_10MHz_500km_x0_v25 | 10 | 3.336 | 500 | 1 | 101 | 18.84 | threshold | shared | 400 | 0.01829 | 0.01833 | 1.002 |
| A_free_10MHz_500km_x0_v25 | 10 | 3.336 | 500 | 1 | 101 | 18.84 | goal | shared | 200 | 0.001009 | 0.001016 | 1.007 |
| A_free_10MHz_500km_x0_v25 | 10 | 3.336 | 500 | 1 | 101 | 18.84 | threshold | independent | 200 | 0.1952 | 0.1992 | 1.02 |
| A_free_5MHz_1000km_x0_v25 | 5 | 6.671 | 1000 | 1 | 395 | 15.51 | threshold | shared | 400 | 0.01911 | 0.01914 | 1.002 |
| A_free_5MHz_1000km_x0_v25 | 5 | 6.671 | 1000 | 1 | 395 | 15.51 | goal | shared | 200 | 0.001054 | 0.001054 | 0.9996 |
| E_plasma_5MHz_P500km_v25 | 5 | 3.336 | 500 | 0.9537 | 209 | 18.84 | threshold | shared | 400 | 0.009146 | 0.009114 | 0.9965 |
| E_plasma_5MHz_P500km_v25 | 5 | 3.336 | 500 | 0.9537 | 209 | 18.84 | goal | shared | 200 | 0.0005046 | 0.0005067 | 1.004 |
| E_plasma_10MHz_P500km_v25 | 10 | 3.336 | 500 | 0.9887 | 101 | 18.84 | threshold | shared | 400 | 0.01829 | 0.01833 | 1.002 |
| E_plasma_10MHz_P500km_v25 | 10 | 3.336 | 500 | 0.9887 | 101 | 18.84 | goal | shared | 200 | 0.001009 | 0.001016 | 1.007 |

## noise_types

| scene_id | f_mhz | delay_ms | range_km | mu_sat | sweeps | gate_ms | estimator | noise_type | oscillator | sigma_at_s | predicted_rms_mps | budget_formula_mps | budget_over_predicted |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| A_free_3MHz_500km_x0_v25 | 3 | 3.336 | 500 | 1 | 329 | 18.84 | pinned | white_fm | threshold | 0.05 | 0.00791 | 8.694 | 1099 |
| A_free_3MHz_500km_x0_v25 | 3 | 3.336 | 500 | 1 | 329 | 18.84 | pinned | white_fm | goal | 1.15 | 0.002093 | 0.4797 | 229.2 |
| A_free_3MHz_500km_x0_v25 | 3 | 3.336 | 500 | 1 | 329 | 18.84 | pinned | flicker_fm | threshold | 0.05 | 0.03231 | 8.694 | 269 |
| A_free_3MHz_500km_x0_v25 | 3 | 3.336 | 500 | 1 | 329 | 18.84 | pinned | flicker_fm | goal | 1.15 | 0.001783 | 0.4797 | 269 |
| A_free_3MHz_500km_x0_v25 | 3 | 3.336 | 500 | 1 | 329 | 18.84 | pinned | random_walk_fm | threshold | 0.05 | 0.1632 | 8.694 | 53.28 |
| A_free_3MHz_500km_x0_v25 | 3 | 3.336 | 500 | 1 | 329 | 18.84 | pinned | random_walk_fm | goal | 1.15 | 0.001877 | 0.4797 | 255.5 |
| A_free_3MHz_500km_x0_v25 | 3 | 3.336 | 500 | 1 | 329 | 18.84 | joint | white_fm | threshold | 0.05 | 0.00262 | 8.694 | 3319 |
| A_free_3MHz_500km_x0_v25 | 3 | 3.336 | 500 | 1 | 329 | 18.84 | joint | white_fm | goal | 1.15 | 0.0006932 | 0.4797 | 692 |
| A_free_3MHz_500km_x0_v25 | 3 | 3.336 | 500 | 1 | 329 | 18.84 | joint | flicker_fm | threshold | 0.05 | 0.01717 | 8.694 | 506.3 |
| A_free_3MHz_500km_x0_v25 | 3 | 3.336 | 500 | 1 | 329 | 18.84 | joint | flicker_fm | goal | 1.15 | 0.0009474 | 0.4797 | 506.3 |
| A_free_3MHz_500km_x0_v25 | 3 | 3.336 | 500 | 1 | 329 | 18.84 | joint | random_walk_fm | threshold | 0.05 | 0.1159 | 8.694 | 74.99 |
| A_free_3MHz_500km_x0_v25 | 3 | 3.336 | 500 | 1 | 329 | 18.84 | joint | random_walk_fm | goal | 1.15 | 0.001334 | 0.4797 | 359.6 |
| A_free_5MHz_500km_x0_v25 | 5 | 3.336 | 500 | 1 | 199 | 18.84 | pinned | white_fm | threshold | 0.05 | 0.01548 | 8.694 | 561.5 |
| A_free_5MHz_500km_x0_v25 | 5 | 3.336 | 500 | 1 | 199 | 18.84 | pinned | white_fm | goal | 1.15 | 0.004097 | 0.4797 | 117.1 |
| A_free_5MHz_500km_x0_v25 | 5 | 3.336 | 500 | 1 | 199 | 18.84 | pinned | flicker_fm | threshold | 0.05 | 0.05331 | 8.694 | 163.1 |
| A_free_5MHz_500km_x0_v25 | 5 | 3.336 | 500 | 1 | 199 | 18.84 | pinned | flicker_fm | goal | 1.15 | 0.002941 | 0.4797 | 163.1 |
| A_free_5MHz_500km_x0_v25 | 5 | 3.336 | 500 | 1 | 199 | 18.84 | pinned | random_walk_fm | threshold | 0.05 | 0.2096 | 8.694 | 41.48 |
| A_free_5MHz_500km_x0_v25 | 5 | 3.336 | 500 | 1 | 199 | 18.84 | pinned | random_walk_fm | goal | 1.15 | 0.002411 | 0.4797 | 198.9 |
| A_free_5MHz_500km_x0_v25 | 5 | 3.336 | 500 | 1 | 199 | 18.84 | joint | white_fm | threshold | 0.05 | 0.005353 | 8.694 | 1624 |
| A_free_5MHz_500km_x0_v25 | 5 | 3.336 | 500 | 1 | 199 | 18.84 | joint | white_fm | goal | 1.15 | 0.001416 | 0.4797 | 338.6 |
| A_free_5MHz_500km_x0_v25 | 5 | 3.336 | 500 | 1 | 199 | 18.84 | joint | flicker_fm | threshold | 0.05 | 0.02763 | 8.694 | 314.6 |
| A_free_5MHz_500km_x0_v25 | 5 | 3.336 | 500 | 1 | 199 | 18.84 | joint | flicker_fm | goal | 1.15 | 0.001525 | 0.4797 | 314.6 |
| A_free_5MHz_500km_x0_v25 | 5 | 3.336 | 500 | 1 | 199 | 18.84 | joint | random_walk_fm | threshold | 0.05 | 0.1476 | 8.694 | 58.9 |
| A_free_5MHz_500km_x0_v25 | 5 | 3.336 | 500 | 1 | 199 | 18.84 | joint | random_walk_fm | goal | 1.15 | 0.001698 | 0.4797 | 282.5 |
| A_free_10MHz_500km_x0_v25 | 10 | 3.336 | 500 | 1 | 101 | 18.84 | pinned | white_fm | threshold | 0.05 | 0.04045 | 8.694 | 214.9 |
| A_free_10MHz_500km_x0_v25 | 10 | 3.336 | 500 | 1 | 101 | 18.84 | pinned | white_fm | goal | 1.15 | 0.0107 | 0.4797 | 44.81 |
| A_free_10MHz_500km_x0_v25 | 10 | 3.336 | 500 | 1 | 101 | 18.84 | pinned | flicker_fm | threshold | 0.05 | 0.1057 | 8.694 | 82.25 |
| A_free_10MHz_500km_x0_v25 | 10 | 3.336 | 500 | 1 | 101 | 18.84 | pinned | flicker_fm | goal | 1.15 | 0.005832 | 0.4797 | 82.25 |
| A_free_10MHz_500km_x0_v25 | 10 | 3.336 | 500 | 1 | 101 | 18.84 | pinned | random_walk_fm | threshold | 0.05 | 0.2952 | 8.694 | 29.45 |
| A_free_10MHz_500km_x0_v25 | 10 | 3.336 | 500 | 1 | 101 | 18.84 | pinned | random_walk_fm | goal | 1.15 | 0.003396 | 0.4797 | 141.3 |
| A_free_10MHz_500km_x0_v25 | 10 | 3.336 | 500 | 1 | 101 | 18.84 | joint | white_fm | threshold | 0.05 | 0.01496 | 8.694 | 581 |
| A_free_10MHz_500km_x0_v25 | 10 | 3.336 | 500 | 1 | 101 | 18.84 | joint | white_fm | goal | 1.15 | 0.003959 | 0.4797 | 121.1 |
| A_free_10MHz_500km_x0_v25 | 10 | 3.336 | 500 | 1 | 101 | 18.84 | joint | flicker_fm | threshold | 0.05 | 0.05482 | 8.694 | 158.6 |
| A_free_10MHz_500km_x0_v25 | 10 | 3.336 | 500 | 1 | 101 | 18.84 | joint | flicker_fm | goal | 1.15 | 0.003025 | 0.4797 | 158.6 |
| A_free_10MHz_500km_x0_v25 | 10 | 3.336 | 500 | 1 | 101 | 18.84 | joint | random_walk_fm | threshold | 0.05 | 0.2084 | 8.694 | 41.71 |
| A_free_10MHz_500km_x0_v25 | 10 | 3.336 | 500 | 1 | 101 | 18.84 | joint | random_walk_fm | goal | 1.15 | 0.002398 | 0.4797 | 200 |
| A_free_5MHz_1000km_x0_v25 | 5 | 6.671 | 1000 | 1 | 395 | 15.51 | pinned | white_fm | threshold | 0.05 | 0.01278 | 8.694 | 680.1 |
| A_free_5MHz_1000km_x0_v25 | 5 | 6.671 | 1000 | 1 | 395 | 15.51 | pinned | white_fm | goal | 1.15 | 0.003382 | 0.4797 | 141.8 |
| A_free_5MHz_1000km_x0_v25 | 5 | 6.671 | 1000 | 1 | 395 | 15.51 | pinned | flicker_fm | threshold | 0.05 | 0.05346 | 8.694 | 162.6 |
| A_free_5MHz_1000km_x0_v25 | 5 | 6.671 | 1000 | 1 | 395 | 15.51 | pinned | flicker_fm | goal | 1.15 | 0.00295 | 0.4797 | 162.6 |
| A_free_5MHz_1000km_x0_v25 | 5 | 6.671 | 1000 | 1 | 395 | 15.51 | pinned | random_walk_fm | threshold | 0.05 | 0.2968 | 8.694 | 29.29 |
| A_free_5MHz_1000km_x0_v25 | 5 | 6.671 | 1000 | 1 | 395 | 15.51 | pinned | random_walk_fm | goal | 1.15 | 0.003415 | 0.4797 | 140.5 |
| A_free_5MHz_1000km_x0_v25 | 5 | 6.671 | 1000 | 1 | 395 | 15.51 | joint | white_fm | threshold | 0.05 | 0.003922 | 8.694 | 2217 |
| A_free_5MHz_1000km_x0_v25 | 5 | 6.671 | 1000 | 1 | 395 | 15.51 | joint | white_fm | goal | 1.15 | 0.001038 | 0.4797 | 462.2 |
| A_free_5MHz_1000km_x0_v25 | 5 | 6.671 | 1000 | 1 | 395 | 15.51 | joint | flicker_fm | threshold | 0.05 | 0.02733 | 8.694 | 318.1 |
| A_free_5MHz_1000km_x0_v25 | 5 | 6.671 | 1000 | 1 | 395 | 15.51 | joint | flicker_fm | goal | 1.15 | 0.001508 | 0.4797 | 318.1 |
| A_free_5MHz_1000km_x0_v25 | 5 | 6.671 | 1000 | 1 | 395 | 15.51 | joint | random_walk_fm | threshold | 0.05 | 0.2061 | 8.694 | 42.17 |
| A_free_5MHz_1000km_x0_v25 | 5 | 6.671 | 1000 | 1 | 395 | 15.51 | joint | random_walk_fm | goal | 1.15 | 0.002372 | 0.4797 | 202.3 |
| E_plasma_5MHz_P500km_v25 | 5 | 3.336 | 500 | 0.9537 | 209 | 18.84 | pinned | white_fm | threshold | 0.05 | 0.01623 | 9.116 | 561.7 |
| E_plasma_5MHz_P500km_v25 | 5 | 3.336 | 500 | 0.9537 | 209 | 18.84 | pinned | white_fm | goal | 1.15 | 0.004294 | 0.5029 | 117.1 |
| E_plasma_5MHz_P500km_v25 | 5 | 3.336 | 500 | 0.9537 | 209 | 18.84 | pinned | flicker_fm | threshold | 0.05 | 0.05591 | 9.116 | 163 |
| E_plasma_5MHz_P500km_v25 | 5 | 3.336 | 500 | 0.9537 | 209 | 18.84 | pinned | flicker_fm | goal | 1.15 | 0.003085 | 0.5029 | 163 |
| E_plasma_5MHz_P500km_v25 | 5 | 3.336 | 500 | 0.9537 | 209 | 18.84 | pinned | random_walk_fm | threshold | 0.05 | 0.2198 | 9.116 | 41.48 |
| E_plasma_5MHz_P500km_v25 | 5 | 3.336 | 500 | 0.9537 | 209 | 18.84 | pinned | random_walk_fm | goal | 1.15 | 0.002528 | 0.5029 | 198.9 |
| E_plasma_5MHz_P500km_v25 | 5 | 3.336 | 500 | 0.9537 | 209 | 18.84 | joint | white_fm | threshold | 0.05 | 0.005402 | 9.116 | 1688 |
| E_plasma_5MHz_P500km_v25 | 5 | 3.336 | 500 | 0.9537 | 209 | 18.84 | joint | white_fm | goal | 1.15 | 0.001429 | 0.5029 | 351.9 |
| E_plasma_5MHz_P500km_v25 | 5 | 3.336 | 500 | 0.9537 | 209 | 18.84 | joint | flicker_fm | threshold | 0.05 | 0.02822 | 9.116 | 323 |
| E_plasma_5MHz_P500km_v25 | 5 | 3.336 | 500 | 0.9537 | 209 | 18.84 | joint | flicker_fm | goal | 1.15 | 0.001557 | 0.5029 | 323 |
| E_plasma_5MHz_P500km_v25 | 5 | 3.336 | 500 | 0.9537 | 209 | 18.84 | joint | random_walk_fm | threshold | 0.05 | 0.1526 | 9.116 | 59.74 |
| E_plasma_5MHz_P500km_v25 | 5 | 3.336 | 500 | 0.9537 | 209 | 18.84 | joint | random_walk_fm | goal | 1.15 | 0.001755 | 0.5029 | 286.5 |
| E_plasma_10MHz_P500km_v25 | 10 | 3.336 | 500 | 0.9887 | 101 | 18.84 | pinned | white_fm | threshold | 0.05 | 0.04092 | 8.794 | 214.9 |
| E_plasma_10MHz_P500km_v25 | 10 | 3.336 | 500 | 0.9887 | 101 | 18.84 | pinned | white_fm | goal | 1.15 | 0.01083 | 0.4852 | 44.81 |
| E_plasma_10MHz_P500km_v25 | 10 | 3.336 | 500 | 0.9887 | 101 | 18.84 | pinned | flicker_fm | threshold | 0.05 | 0.1069 | 8.794 | 82.25 |
| E_plasma_10MHz_P500km_v25 | 10 | 3.336 | 500 | 0.9887 | 101 | 18.84 | pinned | flicker_fm | goal | 1.15 | 0.005899 | 0.4852 | 82.25 |
| E_plasma_10MHz_P500km_v25 | 10 | 3.336 | 500 | 0.9887 | 101 | 18.84 | pinned | random_walk_fm | threshold | 0.05 | 0.2986 | 8.794 | 29.45 |
| E_plasma_10MHz_P500km_v25 | 10 | 3.336 | 500 | 0.9887 | 101 | 18.84 | pinned | random_walk_fm | goal | 1.15 | 0.003435 | 0.4852 | 141.3 |
| E_plasma_10MHz_P500km_v25 | 10 | 3.336 | 500 | 0.9887 | 101 | 18.84 | joint | white_fm | threshold | 0.05 | 0.01513 | 8.794 | 581.1 |
| E_plasma_10MHz_P500km_v25 | 10 | 3.336 | 500 | 0.9887 | 101 | 18.84 | joint | white_fm | goal | 1.15 | 0.004004 | 0.4852 | 121.2 |
| E_plasma_10MHz_P500km_v25 | 10 | 3.336 | 500 | 0.9887 | 101 | 18.84 | joint | flicker_fm | threshold | 0.05 | 0.05544 | 8.794 | 158.6 |
| E_plasma_10MHz_P500km_v25 | 10 | 3.336 | 500 | 0.9887 | 101 | 18.84 | joint | flicker_fm | goal | 1.15 | 0.003059 | 0.4852 | 158.6 |
| E_plasma_10MHz_P500km_v25 | 10 | 3.336 | 500 | 0.9887 | 101 | 18.84 | joint | random_walk_fm | threshold | 0.05 | 0.2108 | 8.794 | 41.71 |
| E_plasma_10MHz_P500km_v25 | 10 | 3.336 | 500 | 0.9887 | 101 | 18.84 | joint | random_walk_fm | goal | 1.15 | 0.002425 | 0.4852 | 200 |

## tolerance

| scene_id | f_mhz | delay_ms | range_km | mu_sat | sweeps | gate_ms | estimator | drift_mps | frequency_offset_hz | phase_ramp_rad_per_s_from_g | white_phase_rad_per_sweep |
|---|---|---|---|---|---|---|---|---|---|---|---|
| A_free_3MHz_500km_x0_v25 | 3 | 3.336 | 500 | 1 | 329 | 18.84 | pinned | 0.1 | 0.002001 | 0.01253 | 0.07285 |
| A_free_3MHz_500km_x0_v25 | 3 | 3.336 | 500 | 1 | 329 | 18.84 | joint | 0.1 | 0.002001 | 0.01292 | 0.22 |
| A_free_5MHz_500km_x0_v25 | 5 | 3.336 | 500 | 1 | 199 | 18.84 | pinned | 0.1 | 0.003336 | 0.02091 | 0.06202 |
| A_free_5MHz_500km_x0_v25 | 5 | 3.336 | 500 | 1 | 199 | 18.84 | joint | 0.1 | 0.003336 | 0.02129 | 0.1794 |
| A_free_10MHz_500km_x0_v25 | 10 | 3.336 | 500 | 1 | 101 | 18.84 | pinned | 0.1 | 0.006671 | 0.04187 | 0.04748 |
| A_free_10MHz_500km_x0_v25 | 10 | 3.336 | 500 | 1 | 101 | 18.84 | joint | 0.1 | 0.006671 | 0.04224 | 0.1284 |
| A_free_5MHz_1000km_x0_v25 | 5 | 6.671 | 1000 | 1 | 395 | 15.51 | pinned | 0.1 | 0.003336 | 0.02086 | 0.158 |
| A_free_5MHz_1000km_x0_v25 | 5 | 6.671 | 1000 | 1 | 395 | 15.51 | joint | 0.1 | 0.003336 | 0.02165 | 0.515 |
| E_plasma_5MHz_P500km_v25 | 5 | 3.336 | 500 | 0.9537 | 209 | 18.84 | pinned | 0.1 | 0.003181 | 0.01994 | 0.05918 |
| E_plasma_5MHz_P500km_v25 | 5 | 3.336 | 500 | 0.9537 | 209 | 18.84 | joint | 0.1 | 0.003181 | 0.0203 | 0.1778 |
| E_plasma_10MHz_P500km_v25 | 10 | 3.336 | 500 | 0.9887 | 101 | 18.84 | pinned | 0.1 | 0.006596 | 0.0414 | 0.04694 |
| E_plasma_10MHz_P500km_v25 | 10 | 3.336 | 500 | 0.9887 | 101 | 18.84 | joint | 0.1 | 0.006596 | 0.04176 | 0.1269 |
