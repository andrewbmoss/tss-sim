# wp5_oscillator_check: the range-correlation cancellation, theory against simulation

Definitions in `scripts/wp5_oscillator_check.py`.

## drift

| scene_id | f_mhz | delay_ms | range_km | mu_sat | sweeps | gate_ms | oscillator | reference | estimator | draws | formed | predicted_rms_mps | predicted_on_grid_rms_mps | simulated_rms_mps | simulated_mean_mps | ratio | budget_formula_mps | budget_over_simulated |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| A_free_3MHz_500km_x0_v25 | 3 | 3.336 | 500 | 1 | 329 | 18.84 | threshold | shared | pinned | 400 | 400 | 0.03226 | 0.03167 | 0.03105 | 0.001362 | 0.9625 | 8.694 | 280 |
| A_free_3MHz_500km_x0_v25 | 3 | 3.336 | 500 | 1 | 329 | 18.84 | threshold | shared | joint | 400 | 400 | 0.01618 | 0.01492 | 0.01499 | 0.0005857 | 0.9269 | 8.694 | 579.9 |
| A_free_3MHz_500km_x0_v25 | 3 | 3.336 | 500 | 1 | 329 | 18.84 | threshold | shared | joint_fading | 400 | 400 | nan | nan | 0.01121 | -1.212e-05 | nan | 8.694 | 775.3 |
| A_free_3MHz_500km_x0_v25 | 3 | 3.336 | 500 | 1 | 329 | 18.84 | goal | shared | pinned | 200 | 200 | 0.00178 | 0.001747 | 0.00168 | -8.643e-05 | 0.944 | 0.4797 | 285.5 |
| A_free_3MHz_500km_x0_v25 | 3 | 3.336 | 500 | 1 | 329 | 18.84 | goal | shared | joint | 200 | 200 | 0.0008925 | 0.0008233 | 0.0008219 | -5.235e-05 | 0.921 | 0.4797 | 583.6 |
| A_free_3MHz_500km_x0_v25 | 3 | 3.336 | 500 | 1 | 329 | 18.84 | goal | shared | joint_fading | 200 | 200 | nan | nan | 0.0007333 | -6.179e-06 | nan | 0.4797 | 654.1 |
| A_free_5MHz_500km_x0_v25 | 5 | 3.336 | 500 | 1 | 199 | 18.84 | threshold | shared | pinned | 400 | 400 | 0.05327 | 0.05229 | 0.05507 | 0.004096 | 1.034 | 8.694 | 157.9 |
| A_free_5MHz_500km_x0_v25 | 5 | 3.336 | 500 | 1 | 199 | 18.84 | threshold | shared | joint | 400 | 400 | 0.02734 | 0.02524 | 0.0268 | 0.0004528 | 0.9803 | 8.694 | 324.4 |
| A_free_5MHz_500km_x0_v25 | 5 | 3.336 | 500 | 1 | 199 | 18.84 | threshold | shared | joint_fading | 400 | 400 | nan | nan | 0.01791 | -0.002161 | nan | 8.694 | 485.5 |
| A_free_5MHz_500km_x0_v25 | 5 | 3.336 | 500 | 1 | 199 | 18.84 | goal | shared | pinned | 200 | 200 | 0.002939 | 0.002885 | 0.002923 | 0.0002435 | 0.9944 | 0.4797 | 164.1 |
| A_free_5MHz_500km_x0_v25 | 5 | 3.336 | 500 | 1 | 199 | 18.84 | goal | shared | joint | 200 | 200 | 0.001508 | 0.001393 | 0.00142 | -2.29e-06 | 0.9411 | 0.4797 | 337.9 |
| A_free_5MHz_500km_x0_v25 | 5 | 3.336 | 500 | 1 | 199 | 18.84 | goal | shared | joint_fading | 200 | 200 | nan | nan | 0.0009459 | -0.0001069 | nan | 0.4797 | 507.1 |
| A_free_5MHz_500km_x0_v25 | 5 | 3.336 | 500 | 1 | 199 | 18.84 | threshold | independent | pinned | 200 | 131 | 10.94 | 10.94 | 11.62 | 0.7588 | 1.062 | 8.694 | 0.7479 |
| A_free_5MHz_500km_x0_v25 | 5 | 3.336 | 500 | 1 | 199 | 18.84 | threshold | independent | joint | 200 | 131 | 6.892 | 6.892 | 12.7 | 1.326 | 1.843 | 8.694 | 0.6846 |
| A_free_5MHz_500km_x0_v25 | 5 | 3.336 | 500 | 1 | 199 | 18.84 | threshold | independent | joint_fading | 200 | 131 | nan | nan | 7.444 | 0.4532 | nan | 8.694 | 1.168 |
| A_free_10MHz_500km_x0_v25 | 10 | 3.336 | 500 | 1 | 101 | 18.84 | threshold | shared | pinned | 400 | 400 | 0.1056 | 0.1038 | 0.09942 | -0.001663 | 0.9412 | 8.694 | 87.45 |
| A_free_10MHz_500km_x0_v25 | 10 | 3.336 | 500 | 1 | 101 | 18.84 | threshold | shared | joint | 400 | 400 | 0.05463 | 0.05062 | 0.04993 | 0.00118 | 0.914 | 8.694 | 174.1 |
| A_free_10MHz_500km_x0_v25 | 10 | 3.336 | 500 | 1 | 101 | 18.84 | threshold | shared | joint_fading | 400 | 400 | nan | nan | 0.03164 | 9.415e-05 | nan | 8.694 | 274.8 |
| A_free_10MHz_500km_x0_v25 | 10 | 3.336 | 500 | 1 | 101 | 18.84 | goal | shared | pinned | 200 | 200 | 0.005828 | 0.005725 | 0.005393 | -0.0003201 | 0.9254 | 0.4797 | 88.94 |
| A_free_10MHz_500km_x0_v25 | 10 | 3.336 | 500 | 1 | 101 | 18.84 | goal | shared | joint | 200 | 200 | 0.003014 | 0.002793 | 0.002766 | -0.0001559 | 0.9176 | 0.4797 | 173.4 |
| A_free_10MHz_500km_x0_v25 | 10 | 3.336 | 500 | 1 | 101 | 18.84 | goal | shared | joint_fading | 200 | 200 | nan | nan | 0.001756 | -0.000132 | nan | 0.4797 | 273.2 |
| A_free_10MHz_500km_x0_v25 | 10 | 3.336 | 500 | 1 | 101 | 18.84 | threshold | independent | pinned | 200 | 80 | 11.04 | 11.04 | 11.97 | -1.693 | 1.084 | 8.694 | 0.7266 |
| A_free_10MHz_500km_x0_v25 | 10 | 3.336 | 500 | 1 | 101 | 18.84 | threshold | independent | joint | 200 | 80 | 7.044 | 7.044 | 12.58 | -1.753 | 1.785 | 8.694 | 0.6914 |
| A_free_10MHz_500km_x0_v25 | 10 | 3.336 | 500 | 1 | 101 | 18.84 | threshold | independent | joint_fading | 200 | 80 | nan | nan | 7.652 | -1.375 | nan | 8.694 | 1.136 |
| A_free_5MHz_1000km_x0_v25 | 5 | 6.671 | 1000 | 1 | 395 | 15.51 | threshold | shared | pinned | 400 | 400 | 0.05326 | 0.05225 | 0.05655 | 0.00122 | 1.062 | 8.694 | 153.7 |
| A_free_5MHz_1000km_x0_v25 | 5 | 6.671 | 1000 | 1 | 395 | 15.51 | threshold | shared | joint | 400 | 400 | 0.02673 | 0.02464 | 0.02822 | 0.0004734 | 1.056 | 8.694 | 308.1 |
| A_free_5MHz_1000km_x0_v25 | 5 | 6.671 | 1000 | 1 | 395 | 15.51 | threshold | shared | joint_fading | 400 | 400 | nan | nan | 0.01705 | -0.0006655 | nan | 8.694 | 509.8 |
| A_free_5MHz_1000km_x0_v25 | 5 | 6.671 | 1000 | 1 | 395 | 15.51 | goal | shared | pinned | 200 | 200 | 0.002938 | 0.002883 | 0.002917 | 4.442e-05 | 0.9929 | 0.4797 | 164.4 |
| A_free_5MHz_1000km_x0_v25 | 5 | 6.671 | 1000 | 1 | 395 | 15.51 | goal | shared | joint | 200 | 200 | 0.001475 | 0.001359 | 0.001502 | -3.068e-06 | 1.018 | 0.4797 | 319.3 |
| A_free_5MHz_1000km_x0_v25 | 5 | 6.671 | 1000 | 1 | 395 | 15.51 | goal | shared | joint_fading | 200 | 200 | nan | nan | 0.001144 | -0.0002113 | nan | 0.4797 | 419.1 |
| E_plasma_5MHz_P500km_v25 | 5 | 3.336 | 500 | 0.9537 | 209 | 18.84 | threshold | shared | pinned | 400 | 400 | 0.05585 | 0.05492 | 0.05606 | -0.002029 | 1.004 | 9.116 | 162.6 |
| E_plasma_5MHz_P500km_v25 | 5 | 3.336 | 500 | 0.9537 | 209 | 18.84 | threshold | shared | joint | 400 | 400 | 0.02741 | 0.02532 | 0.02594 | -0.001976 | 0.9465 | 9.116 | 351.4 |
| E_plasma_5MHz_P500km_v25 | 5 | 3.336 | 500 | 0.9537 | 209 | 18.84 | threshold | shared | joint_fading | 400 | 400 | nan | nan | 0.01808 | -0.001999 | nan | 9.116 | 504.2 |
| E_plasma_5MHz_P500km_v25 | 5 | 3.336 | 500 | 0.9537 | 209 | 18.84 | goal | shared | pinned | 200 | 200 | 0.003082 | 0.00303 | 0.003174 | -0.0001256 | 1.03 | 0.5029 | 158.5 |
| E_plasma_5MHz_P500km_v25 | 5 | 3.336 | 500 | 0.9537 | 209 | 18.84 | goal | shared | joint | 200 | 200 | 0.001512 | 0.001397 | 0.001479 | -0.0001563 | 0.9779 | 0.5029 | 340.1 |
| E_plasma_5MHz_P500km_v25 | 5 | 3.336 | 500 | 0.9537 | 209 | 18.84 | goal | shared | joint_fading | 200 | 200 | nan | nan | 0.000983 | -0.0001519 | nan | 0.5029 | 511.6 |
| E_plasma_10MHz_P500km_v25 | 10 | 3.336 | 500 | 0.9887 | 101 | 18.84 | threshold | shared | pinned | 400 | 400 | 0.1068 | 0.105 | 0.1005 | -0.001682 | 0.9411 | 8.794 | 87.46 |
| E_plasma_10MHz_P500km_v25 | 10 | 3.336 | 500 | 0.9887 | 101 | 18.84 | threshold | shared | joint | 400 | 400 | 0.05524 | 0.05119 | 0.05048 | 0.001194 | 0.9138 | 8.794 | 174.2 |
| E_plasma_10MHz_P500km_v25 | 10 | 3.336 | 500 | 0.9887 | 101 | 18.84 | threshold | shared | joint_fading | 400 | 400 | nan | nan | 0.03204 | 6.835e-05 | nan | 8.794 | 274.5 |
| E_plasma_10MHz_P500km_v25 | 10 | 3.336 | 500 | 0.9887 | 101 | 18.84 | goal | shared | pinned | 200 | 200 | 0.005895 | 0.00579 | 0.005455 | -0.0003238 | 0.9253 | 0.4852 | 88.95 |
| E_plasma_10MHz_P500km_v25 | 10 | 3.336 | 500 | 0.9887 | 101 | 18.84 | goal | shared | joint | 200 | 200 | 0.003048 | 0.002824 | 0.002796 | -0.0001577 | 0.9174 | 0.4852 | 173.5 |
| E_plasma_10MHz_P500km_v25 | 10 | 3.336 | 500 | 0.9887 | 101 | 18.84 | goal | shared | joint_fading | 200 | 200 | nan | nan | 0.001801 | -0.000144 | nan | 0.4852 | 269.4 |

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
| A_free_3MHz_500km_x0_v25 | 3 | 3.336 | 500 | 1 | 329 | 18.84 | pinned | white_fm | threshold | 0.05 | 0.007943 | 8.694 | 1095 |
| A_free_3MHz_500km_x0_v25 | 3 | 3.336 | 500 | 1 | 329 | 18.84 | pinned | white_fm | goal | 1.15 | 0.002102 | 0.4797 | 228.2 |
| A_free_3MHz_500km_x0_v25 | 3 | 3.336 | 500 | 1 | 329 | 18.84 | pinned | flicker_fm | threshold | 0.05 | 0.03226 | 8.694 | 269.5 |
| A_free_3MHz_500km_x0_v25 | 3 | 3.336 | 500 | 1 | 329 | 18.84 | pinned | flicker_fm | goal | 1.15 | 0.00178 | 0.4797 | 269.5 |
| A_free_3MHz_500km_x0_v25 | 3 | 3.336 | 500 | 1 | 329 | 18.84 | pinned | random_walk_fm | threshold | 0.05 | 0.163 | 8.694 | 53.34 |
| A_free_3MHz_500km_x0_v25 | 3 | 3.336 | 500 | 1 | 329 | 18.84 | pinned | random_walk_fm | goal | 1.15 | 0.001875 | 0.4797 | 255.8 |
| A_free_3MHz_500km_x0_v25 | 3 | 3.336 | 500 | 1 | 329 | 18.84 | joint | white_fm | threshold | 0.05 | 0.002398 | 8.694 | 3626 |
| A_free_3MHz_500km_x0_v25 | 3 | 3.336 | 500 | 1 | 329 | 18.84 | joint | white_fm | goal | 1.15 | 0.0006344 | 0.4797 | 756.1 |
| A_free_3MHz_500km_x0_v25 | 3 | 3.336 | 500 | 1 | 329 | 18.84 | joint | flicker_fm | threshold | 0.05 | 0.01618 | 8.694 | 537.5 |
| A_free_3MHz_500km_x0_v25 | 3 | 3.336 | 500 | 1 | 329 | 18.84 | joint | flicker_fm | goal | 1.15 | 0.0008925 | 0.4797 | 537.5 |
| A_free_3MHz_500km_x0_v25 | 3 | 3.336 | 500 | 1 | 329 | 18.84 | joint | random_walk_fm | threshold | 0.05 | 0.1125 | 8.694 | 77.29 |
| A_free_3MHz_500km_x0_v25 | 3 | 3.336 | 500 | 1 | 329 | 18.84 | joint | random_walk_fm | goal | 1.15 | 0.001294 | 0.4797 | 370.7 |
| A_free_5MHz_500km_x0_v25 | 5 | 3.336 | 500 | 1 | 199 | 18.84 | pinned | white_fm | threshold | 0.05 | 0.01549 | 8.694 | 561.2 |
| A_free_5MHz_500km_x0_v25 | 5 | 3.336 | 500 | 1 | 199 | 18.84 | pinned | white_fm | goal | 1.15 | 0.004099 | 0.4797 | 117 |
| A_free_5MHz_500km_x0_v25 | 5 | 3.336 | 500 | 1 | 199 | 18.84 | pinned | flicker_fm | threshold | 0.05 | 0.05327 | 8.694 | 163.2 |
| A_free_5MHz_500km_x0_v25 | 5 | 3.336 | 500 | 1 | 199 | 18.84 | pinned | flicker_fm | goal | 1.15 | 0.002939 | 0.4797 | 163.2 |
| A_free_5MHz_500km_x0_v25 | 5 | 3.336 | 500 | 1 | 199 | 18.84 | pinned | random_walk_fm | threshold | 0.05 | 0.2095 | 8.694 | 41.5 |
| A_free_5MHz_500km_x0_v25 | 5 | 3.336 | 500 | 1 | 199 | 18.84 | pinned | random_walk_fm | goal | 1.15 | 0.00241 | 0.4797 | 199 |
| A_free_5MHz_500km_x0_v25 | 5 | 3.336 | 500 | 1 | 199 | 18.84 | joint | white_fm | threshold | 0.05 | 0.005271 | 8.694 | 1649 |
| A_free_5MHz_500km_x0_v25 | 5 | 3.336 | 500 | 1 | 199 | 18.84 | joint | white_fm | goal | 1.15 | 0.001395 | 0.4797 | 343.9 |
| A_free_5MHz_500km_x0_v25 | 5 | 3.336 | 500 | 1 | 199 | 18.84 | joint | flicker_fm | threshold | 0.05 | 0.02734 | 8.694 | 318 |
| A_free_5MHz_500km_x0_v25 | 5 | 3.336 | 500 | 1 | 199 | 18.84 | joint | flicker_fm | goal | 1.15 | 0.001508 | 0.4797 | 318 |
| A_free_5MHz_500km_x0_v25 | 5 | 3.336 | 500 | 1 | 199 | 18.84 | joint | random_walk_fm | threshold | 0.05 | 0.1468 | 8.694 | 59.23 |
| A_free_5MHz_500km_x0_v25 | 5 | 3.336 | 500 | 1 | 199 | 18.84 | joint | random_walk_fm | goal | 1.15 | 0.001689 | 0.4797 | 284 |
| A_free_10MHz_500km_x0_v25 | 10 | 3.336 | 500 | 1 | 101 | 18.84 | pinned | white_fm | threshold | 0.05 | 0.04044 | 8.694 | 215 |
| A_free_10MHz_500km_x0_v25 | 10 | 3.336 | 500 | 1 | 101 | 18.84 | pinned | white_fm | goal | 1.15 | 0.0107 | 0.4797 | 44.83 |
| A_free_10MHz_500km_x0_v25 | 10 | 3.336 | 500 | 1 | 101 | 18.84 | pinned | flicker_fm | threshold | 0.05 | 0.1056 | 8.694 | 82.3 |
| A_free_10MHz_500km_x0_v25 | 10 | 3.336 | 500 | 1 | 101 | 18.84 | pinned | flicker_fm | goal | 1.15 | 0.005828 | 0.4797 | 82.3 |
| A_free_10MHz_500km_x0_v25 | 10 | 3.336 | 500 | 1 | 101 | 18.84 | pinned | random_walk_fm | threshold | 0.05 | 0.2951 | 8.694 | 29.47 |
| A_free_10MHz_500km_x0_v25 | 10 | 3.336 | 500 | 1 | 101 | 18.84 | pinned | random_walk_fm | goal | 1.15 | 0.003394 | 0.4797 | 141.3 |
| A_free_10MHz_500km_x0_v25 | 10 | 3.336 | 500 | 1 | 101 | 18.84 | joint | white_fm | threshold | 0.05 | 0.01489 | 8.694 | 583.9 |
| A_free_10MHz_500km_x0_v25 | 10 | 3.336 | 500 | 1 | 101 | 18.84 | joint | white_fm | goal | 1.15 | 0.00394 | 0.4797 | 121.8 |
| A_free_10MHz_500km_x0_v25 | 10 | 3.336 | 500 | 1 | 101 | 18.84 | joint | flicker_fm | threshold | 0.05 | 0.05463 | 8.694 | 159.2 |
| A_free_10MHz_500km_x0_v25 | 10 | 3.336 | 500 | 1 | 101 | 18.84 | joint | flicker_fm | goal | 1.15 | 0.003014 | 0.4797 | 159.2 |
| A_free_10MHz_500km_x0_v25 | 10 | 3.336 | 500 | 1 | 101 | 18.84 | joint | random_walk_fm | threshold | 0.05 | 0.2081 | 8.694 | 41.79 |
| A_free_10MHz_500km_x0_v25 | 10 | 3.336 | 500 | 1 | 101 | 18.84 | joint | random_walk_fm | goal | 1.15 | 0.002394 | 0.4797 | 200.4 |
| A_free_5MHz_1000km_x0_v25 | 5 | 6.671 | 1000 | 1 | 395 | 15.51 | pinned | white_fm | threshold | 0.05 | 0.01253 | 8.694 | 694.1 |
| A_free_5MHz_1000km_x0_v25 | 5 | 6.671 | 1000 | 1 | 395 | 15.51 | pinned | white_fm | goal | 1.15 | 0.003314 | 0.4797 | 144.7 |
| A_free_5MHz_1000km_x0_v25 | 5 | 6.671 | 1000 | 1 | 395 | 15.51 | pinned | flicker_fm | threshold | 0.05 | 0.05326 | 8.694 | 163.2 |
| A_free_5MHz_1000km_x0_v25 | 5 | 6.671 | 1000 | 1 | 395 | 15.51 | pinned | flicker_fm | goal | 1.15 | 0.002938 | 0.4797 | 163.2 |
| A_free_5MHz_1000km_x0_v25 | 5 | 6.671 | 1000 | 1 | 395 | 15.51 | pinned | random_walk_fm | threshold | 0.05 | 0.2963 | 8.694 | 29.34 |
| A_free_5MHz_1000km_x0_v25 | 5 | 6.671 | 1000 | 1 | 395 | 15.51 | pinned | random_walk_fm | goal | 1.15 | 0.003409 | 0.4797 | 140.7 |
| A_free_5MHz_1000km_x0_v25 | 5 | 6.671 | 1000 | 1 | 395 | 15.51 | joint | white_fm | threshold | 0.05 | 0.003797 | 8.694 | 2290 |
| A_free_5MHz_1000km_x0_v25 | 5 | 6.671 | 1000 | 1 | 395 | 15.51 | joint | white_fm | goal | 1.15 | 0.001005 | 0.4797 | 477.5 |
| A_free_5MHz_1000km_x0_v25 | 5 | 6.671 | 1000 | 1 | 395 | 15.51 | joint | flicker_fm | threshold | 0.05 | 0.02673 | 8.694 | 325.2 |
| A_free_5MHz_1000km_x0_v25 | 5 | 6.671 | 1000 | 1 | 395 | 15.51 | joint | flicker_fm | goal | 1.15 | 0.001475 | 0.4797 | 325.2 |
| A_free_5MHz_1000km_x0_v25 | 5 | 6.671 | 1000 | 1 | 395 | 15.51 | joint | random_walk_fm | threshold | 0.05 | 0.2039 | 8.694 | 42.65 |
| A_free_5MHz_1000km_x0_v25 | 5 | 6.671 | 1000 | 1 | 395 | 15.51 | joint | random_walk_fm | goal | 1.15 | 0.002345 | 0.4797 | 204.5 |
| E_plasma_5MHz_P500km_v25 | 5 | 3.336 | 500 | 0.9537 | 209 | 18.84 | pinned | white_fm | threshold | 0.05 | 0.01624 | 9.116 | 561.3 |
| E_plasma_5MHz_P500km_v25 | 5 | 3.336 | 500 | 0.9537 | 209 | 18.84 | pinned | white_fm | goal | 1.15 | 0.004297 | 0.5029 | 117 |
| E_plasma_5MHz_P500km_v25 | 5 | 3.336 | 500 | 0.9537 | 209 | 18.84 | pinned | flicker_fm | threshold | 0.05 | 0.05585 | 9.116 | 163.2 |
| E_plasma_5MHz_P500km_v25 | 5 | 3.336 | 500 | 0.9537 | 209 | 18.84 | pinned | flicker_fm | goal | 1.15 | 0.003082 | 0.5029 | 163.2 |
| E_plasma_5MHz_P500km_v25 | 5 | 3.336 | 500 | 0.9537 | 209 | 18.84 | pinned | random_walk_fm | threshold | 0.05 | 0.2196 | 9.116 | 41.5 |
| E_plasma_5MHz_P500km_v25 | 5 | 3.336 | 500 | 0.9537 | 209 | 18.84 | pinned | random_walk_fm | goal | 1.15 | 0.002527 | 0.5029 | 199 |
| E_plasma_5MHz_P500km_v25 | 5 | 3.336 | 500 | 0.9537 | 209 | 18.84 | joint | white_fm | threshold | 0.05 | 0.005184 | 9.116 | 1759 |
| E_plasma_5MHz_P500km_v25 | 5 | 3.336 | 500 | 0.9537 | 209 | 18.84 | joint | white_fm | goal | 1.15 | 0.001372 | 0.5029 | 366.7 |
| E_plasma_5MHz_P500km_v25 | 5 | 3.336 | 500 | 0.9537 | 209 | 18.84 | joint | flicker_fm | threshold | 0.05 | 0.02741 | 9.116 | 332.6 |
| E_plasma_5MHz_P500km_v25 | 5 | 3.336 | 500 | 0.9537 | 209 | 18.84 | joint | flicker_fm | goal | 1.15 | 0.001512 | 0.5029 | 332.6 |
| E_plasma_5MHz_P500km_v25 | 5 | 3.336 | 500 | 0.9537 | 209 | 18.84 | joint | random_walk_fm | threshold | 0.05 | 0.1503 | 9.116 | 60.66 |
| E_plasma_5MHz_P500km_v25 | 5 | 3.336 | 500 | 0.9537 | 209 | 18.84 | joint | random_walk_fm | goal | 1.15 | 0.001729 | 0.5029 | 290.9 |
| E_plasma_10MHz_P500km_v25 | 10 | 3.336 | 500 | 0.9887 | 101 | 18.84 | pinned | white_fm | threshold | 0.05 | 0.0409 | 8.794 | 215 |
| E_plasma_10MHz_P500km_v25 | 10 | 3.336 | 500 | 0.9887 | 101 | 18.84 | pinned | white_fm | goal | 1.15 | 0.01082 | 0.4852 | 44.83 |
| E_plasma_10MHz_P500km_v25 | 10 | 3.336 | 500 | 0.9887 | 101 | 18.84 | pinned | flicker_fm | threshold | 0.05 | 0.1068 | 8.794 | 82.31 |
| E_plasma_10MHz_P500km_v25 | 10 | 3.336 | 500 | 0.9887 | 101 | 18.84 | pinned | flicker_fm | goal | 1.15 | 0.005895 | 0.4852 | 82.31 |
| E_plasma_10MHz_P500km_v25 | 10 | 3.336 | 500 | 0.9887 | 101 | 18.84 | pinned | random_walk_fm | threshold | 0.05 | 0.2984 | 8.794 | 29.47 |
| E_plasma_10MHz_P500km_v25 | 10 | 3.336 | 500 | 0.9887 | 101 | 18.84 | pinned | random_walk_fm | goal | 1.15 | 0.003433 | 0.4852 | 141.3 |
| E_plasma_10MHz_P500km_v25 | 10 | 3.336 | 500 | 0.9887 | 101 | 18.84 | joint | white_fm | threshold | 0.05 | 0.01505 | 8.794 | 584.1 |
| E_plasma_10MHz_P500km_v25 | 10 | 3.336 | 500 | 0.9887 | 101 | 18.84 | joint | white_fm | goal | 1.15 | 0.003983 | 0.4852 | 121.8 |
| E_plasma_10MHz_P500km_v25 | 10 | 3.336 | 500 | 0.9887 | 101 | 18.84 | joint | flicker_fm | threshold | 0.05 | 0.05524 | 8.794 | 159.2 |
| E_plasma_10MHz_P500km_v25 | 10 | 3.336 | 500 | 0.9887 | 101 | 18.84 | joint | flicker_fm | goal | 1.15 | 0.003048 | 0.4852 | 159.2 |
| E_plasma_10MHz_P500km_v25 | 10 | 3.336 | 500 | 0.9887 | 101 | 18.84 | joint | random_walk_fm | threshold | 0.05 | 0.2104 | 8.794 | 41.79 |
| E_plasma_10MHz_P500km_v25 | 10 | 3.336 | 500 | 0.9887 | 101 | 18.84 | joint | random_walk_fm | goal | 1.15 | 0.002421 | 0.4852 | 200.4 |

## tolerance

| scene_id | f_mhz | delay_ms | range_km | mu_sat | sweeps | gate_ms | estimator | drift_mps | frequency_offset_hz | phase_ramp_rad_per_s_from_g | white_phase_rad_per_sweep |
|---|---|---|---|---|---|---|---|---|---|---|---|
| A_free_3MHz_500km_x0_v25 | 3 | 3.336 | 500 | 1 | 329 | 18.84 | pinned | 0.1 | 0.002001 | 0.01253 | 0.07255 |
| A_free_3MHz_500km_x0_v25 | 3 | 3.336 | 500 | 1 | 329 | 18.84 | joint | 0.1 | 0.002001 | 0.01291 | 0.2403 |
| A_free_5MHz_500km_x0_v25 | 5 | 3.336 | 500 | 1 | 199 | 18.84 | pinned | 0.1 | 0.003336 | 0.02091 | 0.062 |
| A_free_5MHz_500km_x0_v25 | 5 | 3.336 | 500 | 1 | 199 | 18.84 | joint | 0.1 | 0.003336 | 0.02129 | 0.1822 |
| A_free_10MHz_500km_x0_v25 | 10 | 3.336 | 500 | 1 | 101 | 18.84 | pinned | 0.1 | 0.006671 | 0.04187 | 0.0475 |
| A_free_10MHz_500km_x0_v25 | 10 | 3.336 | 500 | 1 | 101 | 18.84 | joint | 0.1 | 0.006671 | 0.04224 | 0.129 |
| A_free_5MHz_1000km_x0_v25 | 5 | 6.671 | 1000 | 1 | 395 | 15.51 | pinned | 0.1 | 0.003336 | 0.02087 | 0.1613 |
| A_free_5MHz_1000km_x0_v25 | 5 | 6.671 | 1000 | 1 | 395 | 15.51 | joint | 0.1 | 0.003336 | 0.02165 | 0.532 |
| E_plasma_5MHz_P500km_v25 | 5 | 3.336 | 500 | 0.9537 | 209 | 18.84 | pinned | 0.1 | 0.003181 | 0.01995 | 0.05913 |
| E_plasma_5MHz_P500km_v25 | 5 | 3.336 | 500 | 0.9537 | 209 | 18.84 | joint | 0.1 | 0.003181 | 0.0203 | 0.1853 |
| E_plasma_10MHz_P500km_v25 | 10 | 3.336 | 500 | 0.9887 | 101 | 18.84 | pinned | 0.1 | 0.006596 | 0.0414 | 0.04696 |
| E_plasma_10MHz_P500km_v25 | 10 | 3.336 | 500 | 0.9887 | 101 | 18.84 | joint | 0.1 | 0.006596 | 0.04176 | 0.1276 |
