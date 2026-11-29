# The following gate beside the reference run

Made by `scripts/wp5_gate_compare.py`, which defines every table.

## paired

| block | rows | differ_detected | differ_formed | differ_echo_class | differ_slope_ratio | differ_peak_contrast | differ_far_power_over_noise | differ_edge_power_over_noise |
|---|---|---|---|---|---|---|---|---|
| scenes | 351 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| orbit | 5409 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| mc_no_fading | 16272 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| mc_tau_0p5 | 16293 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |

## noise_free

| gate | group | estimator | scenes | formed | within_1mps | max_abs_err_mps | classed_extended | tilt_max_gap_mps | tilt_within_1pct | tilt_within_1pct_or_1mps |
|---|---|---|---|---|---|---|---|---|---|---|
| fixed | A_untilted | pinned | 56 | 56 | 56 | 0.704689 | 0 | nan | 0 | 0 |
| follow | A_untilted | pinned | 56 | 56 | 56 | 0.0562237 | 0 | nan | 0 | 0 |
| fixed | A_untilted | joint | 56 | 56 | 54 | 1.04792 | 0 | nan | 0 | 0 |
| follow | A_untilted | joint | 56 | 56 | 56 | 0.0526294 | 0 | nan | 0 | 0 |
| fixed | A_untilted | joint_fading | 56 | 56 | 56 | 0.405582 | 0 | nan | 0 | 0 |
| follow | A_untilted | joint_fading | 56 | 56 | 56 | 0.034477 | 0 | nan | 0 | 0 |
| fixed | B_tilted | pinned | 32 | 32 | 0 | 132.551 | 0 | 1.38274 | 18 | 30 |
| follow | B_tilted | pinned | 32 | 32 | 0 | 132.64 | 0 | 0.159947 | 32 | 32 |
| fixed | B_tilted | joint | 32 | 32 | 0 | 132.448 | 0 | 2.01914 | 13 | 26 |
| follow | B_tilted | joint | 32 | 32 | 0 | 132.643 | 0 | 0.198743 | 32 | 32 |
| fixed | B_tilted | joint_fading | 32 | 32 | 0 | 133.202 | 0 | 0.63135 | 22 | 32 |
| follow | B_tilted | joint_fading | 32 | 32 | 0 | 132.65 | 0 | 0.234595 | 32 | 32 |
| fixed | C_extended | pinned | 12 | 0 | 0 | nan | 12 | nan | 0 | 0 |
| follow | C_extended | pinned | 12 | 0 | 0 | nan | 12 | nan | 0 | 0 |
| fixed | C_extended | joint | 12 | 0 | 0 | nan | 12 | nan | 0 | 0 |
| follow | C_extended | joint | 12 | 0 | 0 | nan | 12 | nan | 0 | 0 |
| fixed | C_extended | joint_fading | 12 | 0 | 0 | nan | 12 | nan | 0 | 0 |
| follow | C_extended | joint_fading | 12 | 0 | 0 | nan | 12 | nan | 0 | 0 |
| fixed | D_length | pinned | 7 | 3 | 2 | 8.50728 | 4 | nan | 0 | 0 |
| follow | D_length | pinned | 7 | 3 | 3 | 0.016363 | 4 | nan | 0 | 0 |
| fixed | D_length | joint | 7 | 3 | 1 | 10.4332 | 4 | nan | 0 | 0 |
| follow | D_length | joint | 7 | 3 | 2 | 1.09713 | 4 | nan | 0 | 0 |
| fixed | D_length | joint_fading | 7 | 3 | 2 | 4.73866 | 4 | nan | 0 | 0 |
| follow | D_length | joint_fading | 7 | 3 | 3 | 0.147991 | 4 | nan | 0 | 0 |
| fixed | E_budget | pinned | 2 | 2 | 2 | 0.0629395 | 0 | nan | 0 | 0 |
| follow | E_budget | pinned | 2 | 2 | 2 | 0.00358844 | 0 | nan | 0 | 0 |
| fixed | E_budget | joint | 2 | 2 | 2 | 0.0699782 | 0 | nan | 0 | 0 |
| follow | E_budget | joint | 2 | 2 | 2 | 0.00242728 | 0 | nan | 0 | 0 |
| fixed | E_budget | joint_fading | 2 | 2 | 2 | 0.137425 | 0 | nan | 0 | 0 |
| follow | E_budget | joint_fading | 2 | 2 | 2 | 0.00134205 | 0 | nan | 0 | 0 |
| fixed | S_sheet | pinned | 8 | 0 | 0 | nan | 8 | nan | 0 | 0 |
| follow | S_sheet | pinned | 8 | 0 | 0 | nan | 8 | nan | 0 | 0 |
| fixed | S_sheet | joint | 8 | 0 | 0 | nan | 8 | nan | 0 | 0 |
| follow | S_sheet | joint | 8 | 0 | 0 | nan | 8 | nan | 0 | 0 |
| fixed | S_sheet | joint_fading | 8 | 0 | 0 | nan | 8 | nan | 0 | 0 |
| follow | S_sheet | joint_fading | 8 | 0 | 0 | nan | 8 | nan | 0 | 0 |

## m3

| gate | tau_c_s | level_db | estimator | role | echoes | formed_pct | rms_over_bound | outlier_pct | rms_over_bound_inliers | robust_over_bound | scenes_ranged | scenes_rms_within |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| fixed | none | 0.0 | joint_fading | scored | 900 | 0 | nan | nan | nan | nan | 0 | 0 |
| follow | none | 0.0 | joint_fading | scored | 900 | 0 | nan | nan | nan | nan | 0 | 0 |
| fixed | none | 0.0 | pinned | comparator | 900 | 0 | nan | nan | nan | nan | 0 | 0 |
| follow | none | 0.0 | pinned | comparator | 900 | 0 | nan | nan | nan | nan | 0 | 0 |
| fixed | none | 0.0 | joint | comparator | 900 | 0 | nan | nan | nan | nan | 0 | 0 |
| follow | none | 0.0 | joint | comparator | 900 | 0 | nan | nan | nan | nan | 0 | 0 |
| fixed | none | 5.0 | joint_fading | scored | 900 | 5.44444 | 1.2255 | 2.04082 | 1.0017 | 0.665322 | 0 | 0 |
| follow | none | 5.0 | joint_fading | scored | 900 | 5.44444 | 1.14618 | 2.04082 | 0.969394 | 0.562814 | 0 | 0 |
| fixed | none | 5.0 | pinned | comparator | 900 | 5.44444 | 5.2152 | 46.9388 | 1.78588 | 2.37027 | 0 | 0 |
| follow | none | 5.0 | pinned | comparator | 900 | 5.44444 | 4.75709 | 55.102 | 1.67283 | 4.02739 | 0 | 0 |
| fixed | none | 5.0 | joint | comparator | 900 | 5.44444 | 5.31811 | 20.4082 | 1.03294 | 1.62262 | 0 | 0 |
| follow | none | 5.0 | joint | comparator | 900 | 5.44444 | 15.9601 | 22.449 | 1.04451 | 1.37837 | 0 | 0 |
| fixed | none | 10.0 | joint_fading | scored | 900 | 36.4444 | 1.19258 | 1.52439 | 1.12446 | 1.01501 | 9 | 6 |
| follow | none | 10.0 | joint_fading | scored | 900 | 36.4444 | 1.15898 | 1.21951 | 1.10704 | 0.969492 | 9 | 6 |
| fixed | none | 10.0 | pinned | comparator | 900 | 36.4444 | 2.78155 | 29.2683 | 1.61581 | 2.81944 | 9 | 0 |
| follow | none | 10.0 | pinned | comparator | 900 | 36.4444 | 2.72806 | 28.3537 | 1.64091 | 2.94201 | 9 | 0 |
| fixed | none | 10.0 | joint | comparator | 900 | 36.4444 | 1.07274 | 0.609756 | 1.04417 | 0.915625 | 9 | 8 |
| follow | none | 10.0 | joint | comparator | 900 | 36.4444 | 1.04491 | 0.304878 | 1.0331 | 0.944124 | 9 | 8 |
| fixed | none | 15.0 | joint_fading | scored | 900 | 95.4444 | 1.16436 | 1.04773 | 1.09802 | 1.08558 | 9 | 7 |
| follow | none | 15.0 | joint_fading | scored | 900 | 95.4444 | 1.06562 | 0.349243 | 1.04646 | 1.04268 | 9 | 9 |
| fixed | none | 15.0 | pinned | comparator | 900 | 95.4444 | 1.89273 | 11.0594 | 1.43359 | 1.72989 | 9 | 0 |
| follow | none | 15.0 | pinned | comparator | 900 | 95.4444 | 1.89485 | 11.2922 | 1.43531 | 1.82248 | 9 | 0 |
| fixed | none | 15.0 | joint | comparator | 900 | 95.4444 | 0.979063 | 0 | 0.979063 | 0.942 | 9 | 9 |
| follow | none | 15.0 | joint | comparator | 900 | 95.4444 | 0.95661 | 0 | 0.95661 | 0.951187 | 9 | 9 |
| fixed | none | 20.0 | joint_fading | scored | 900 | 100 | 2.07226 | 4.11111 | 1.20109 | 1.21423 | 9 | 1 |
| follow | none | 20.0 | joint_fading | scored | 900 | 100 | 2.00071 | 2.33333 | 1.15824 | 1.17535 | 9 | 2 |
| fixed | none | 20.0 | pinned | comparator | 900 | 100 | 1.6329 | 6.88889 | 1.35388 | 1.61524 | 9 | 0 |
| follow | none | 20.0 | pinned | comparator | 900 | 100 | 1.62321 | 6.55556 | 1.35971 | 1.56607 | 9 | 0 |
| fixed | none | 20.0 | joint | comparator | 900 | 100 | 0.990866 | 0.444444 | 0.968685 | 0.986619 | 9 | 9 |
| follow | none | 20.0 | joint | comparator | 900 | 100 | 0.969747 | 0.333333 | 0.951003 | 0.96607 | 9 | 9 |
| fixed | none | link | joint_fading | scored | 900 | 100 | 1.54415 | 5.66667 | 1.31421 | 1.47412 | 9 | 0 |
| follow | none | link | joint_fading | scored | 900 | 100 | 1.40824 | 3.77778 | 1.23786 | 1.28099 | 9 | 1 |
| fixed | none | link | pinned | comparator | 900 | 100 | 1.69417 | 7.33333 | 1.37299 | 1.59634 | 9 | 0 |
| follow | none | link | pinned | comparator | 900 | 100 | 1.6585 | 7.11111 | 1.34653 | 1.57001 | 9 | 0 |
| fixed | none | link | joint | comparator | 900 | 100 | 1.15391 | 1.22222 | 1.09888 | 1.06692 | 9 | 6 |
| follow | none | link | joint | comparator | 900 | 100 | 1.07076 | 0.888889 | 1.03251 | 1.0532 | 9 | 7 |
| fixed | 0.5 | 0.0 | joint_fading | scored | 900 | 0.333333 | 2.44365 | 33.3333 | 2.00831 | 1.96214 | 0 | 0 |
| follow | 0.5 | 0.0 | joint_fading | scored | 900 | 0.333333 | 1.78033 | 0 | 1.78033 | 1.85145 | 0 | 0 |
| fixed | 0.5 | 0.0 | pinned | comparator | 900 | 0.333333 | 3.49901 | 66.6667 | 0.427246 | 3.32459 | 0 | 0 |
| follow | 0.5 | 0.0 | pinned | comparator | 900 | 0.333333 | 4.40771 | 66.6667 | 0.0649971 | 5.15375 | 0 | 0 |
| fixed | 0.5 | 0.0 | joint | comparator | 900 | 0.333333 | 2.11353 | 33.3333 | 1.24603 | 1.90728 | 0 | 0 |
| follow | 0.5 | 0.0 | joint | comparator | 900 | 0.333333 | 3.27449 | 33.3333 | 1.29948 | 3.48838 | 0 | 0 |
| fixed | 0.5 | 5.0 | joint_fading | scored | 900 | 7 | 1.61398 | 4.7619 | 1.24353 | 1.43119 | 0 | 0 |
| follow | 0.5 | 5.0 | joint_fading | scored | 900 | 7 | 1.65063 | 4.7619 | 1.2701 | 1.14774 | 0 | 0 |
| fixed | 0.5 | 5.0 | pinned | comparator | 900 | 7 | 2.6661 | 23.8095 | 1.37957 | 2.00389 | 0 | 0 |
| follow | 0.5 | 5.0 | pinned | comparator | 900 | 7 | 2.4917 | 25.3968 | 1.41901 | 1.6285 | 0 | 0 |
| fixed | 0.5 | 5.0 | joint | comparator | 900 | 7 | 2.76987 | 25.3968 | 1.38819 | 2.06017 | 0 | 0 |
| follow | 0.5 | 5.0 | joint | comparator | 900 | 7 | 2.43322 | 20.6349 | 1.42806 | 1.78154 | 0 | 0 |
| fixed | 0.5 | 10.0 | joint_fading | scored | 900 | 35.2222 | 1.6941 | 6.30915 | 1.11773 | 1.13017 | 9 | 1 |
| follow | 0.5 | 10.0 | joint_fading | scored | 900 | 35.2222 | 1.70743 | 6.94006 | 1.08164 | 1.12007 | 9 | 1 |
| fixed | 0.5 | 10.0 | pinned | comparator | 900 | 35.2222 | 3.44557 | 33.4385 | 1.55568 | 2.83554 | 9 | 0 |
| follow | 0.5 | 10.0 | pinned | comparator | 900 | 35.2222 | 3.47395 | 33.7539 | 1.5395 | 2.90925 | 9 | 0 |
| fixed | 0.5 | 10.0 | joint | comparator | 900 | 35.2222 | 4.30808 | 41.6404 | 1.4854 | 3.38173 | 9 | 0 |
| follow | 0.5 | 10.0 | joint | comparator | 900 | 35.2222 | 4.06185 | 40.0631 | 1.55107 | 3.38316 | 9 | 0 |
| fixed | 0.5 | 15.0 | joint_fading | scored | 900 | 60.7778 | 1.52474 | 3.47349 | 1.14296 | 1.15525 | 9 | 2 |
| follow | 0.5 | 15.0 | joint_fading | scored | 900 | 60.7778 | 1.45236 | 2.3766 | 1.13871 | 1.12997 | 9 | 3 |
| fixed | 0.5 | 15.0 | pinned | comparator | 900 | 60.7778 | 4.13409 | 44.7898 | 1.64253 | 3.86865 | 9 | 0 |
| follow | 0.5 | 15.0 | pinned | comparator | 900 | 60.7778 | 4.16102 | 45.1554 | 1.61766 | 3.91373 | 9 | 0 |
| fixed | 0.5 | 15.0 | joint | comparator | 900 | 60.7778 | 5.1056 | 48.8117 | 1.60174 | 4.18542 | 9 | 0 |
| follow | 0.5 | 15.0 | joint | comparator | 900 | 60.7778 | 5.12998 | 49.543 | 1.62202 | 4.32969 | 9 | 0 |
| fixed | 0.5 | 20.0 | joint_fading | scored | 900 | 69.5556 | 1.44156 | 2.8754 | 1.15186 | 1.16454 | 9 | 1 |
| follow | 0.5 | 20.0 | joint_fading | scored | 900 | 69.5556 | 1.52016 | 3.51438 | 1.1236 | 1.13323 | 9 | 2 |
| fixed | 0.5 | 20.0 | pinned | comparator | 900 | 69.5556 | 4.98113 | 53.9936 | 1.65978 | 4.92188 | 9 | 0 |
| follow | 0.5 | 20.0 | pinned | comparator | 900 | 69.5556 | 4.99232 | 54.7923 | 1.63552 | 4.92422 | 9 | 0 |
| fixed | 0.5 | 20.0 | joint | comparator | 900 | 69.5556 | 6.32296 | 56.5495 | 1.63293 | 5.42581 | 9 | 0 |
| follow | 0.5 | 20.0 | joint | comparator | 900 | 69.5556 | 6.43406 | 56.7093 | 1.65573 | 5.51456 | 9 | 0 |
| fixed | 0.5 | link | joint_fading | scored | 900 | 69.5556 | 1.31859 | 2.39617 | 1.13709 | 1.20155 | 9 | 4 |
| follow | 0.5 | link | joint_fading | scored | 900 | 69.5556 | 1.33915 | 2.55591 | 1.10953 | 1.13681 | 9 | 4 |
| fixed | 0.5 | link | pinned | comparator | 900 | 69.5556 | 5.84767 | 59.5847 | 1.66878 | 5.46375 | 9 | 0 |
| follow | 0.5 | link | pinned | comparator | 900 | 69.5556 | 5.8559 | 59.4249 | 1.67313 | 5.44527 | 9 | 0 |
| fixed | 0.5 | link | joint | comparator | 900 | 69.5556 | 7.18889 | 62.3003 | 1.6654 | 6.29225 | 9 | 0 |
| follow | 0.5 | link | joint | comparator | 900 | 69.5556 | 7.28929 | 62.6198 | 1.67738 | 6.49763 | 9 | 0 |

## orbit

| scene_id | level_db | estimator | h_assumed_km | formed_fixed | rms_mps_fixed | bias_mps_fixed | formed_follow | rms_mps_follow | bias_mps_follow |
|---|---|---|---|---|---|---|---|---|---|
| O_plasma_3MHz_mu0.5 | 10.0 | pinned | 100.0 | 33 | 12.0323 | -2.78165 | 33 | 14.5948 | -2.9021 |
| O_plasma_3MHz_mu0.5 | 10.0 | joint | 100.0 | 33 | 3.42975 | 0.289205 | 33 | 3.13432 | -0.0394186 |
| O_plasma_3MHz_mu0.5 | 10.0 | joint_fading | 100.0 | 33 | 4.41585 | 0.401972 | 33 | 3.5596 | 0.510578 |
| O_plasma_3MHz_mu0.5 | 10.0 | pinned | 200.0 | 32 | 12.2021 | -2.95745 | 32 | 14.3365 | -0.161445 |
| O_plasma_3MHz_mu0.5 | 10.0 | joint | 200.0 | 32 | 3.43935 | 0.253431 | 32 | 3.10401 | -0.151096 |
| O_plasma_3MHz_mu0.5 | 10.0 | joint_fading | 200.0 | 32 | 4.41129 | 0.235086 | 32 | 3.31229 | 0.0780045 |
| O_plasma_3MHz_mu0.5 | 10.0 | pinned | 300.0 | 32 | 12.201 | -2.9574 | 32 | 14.8938 | -3.54463 |
| O_plasma_3MHz_mu0.5 | 10.0 | joint | 300.0 | 32 | 3.45112 | 0.270658 | 32 | 3.09497 | -0.117633 |
| O_plasma_3MHz_mu0.5 | 10.0 | joint_fading | 300.0 | 32 | 4.43495 | 0.237245 | 32 | 3.30315 | 0.0399479 |
| O_plasma_3MHz_mu0.5 | 20.0 | pinned | 100.0 | 100 | 1.91377 | 0.395386 | 100 | 1.85689 | 0.154038 |
| O_plasma_3MHz_mu0.5 | 20.0 | joint | 100.0 | 100 | 1.51337 | 0.300448 | 100 | 1.39173 | 0.02899 |
| O_plasma_3MHz_mu0.5 | 20.0 | joint_fading | 100.0 | 100 | 2.39838 | -0.317586 | 100 | 1.97788 | 0.172517 |
| O_plasma_3MHz_mu0.5 | 20.0 | pinned | 200.0 | 100 | 1.91219 | 0.392621 | 100 | 1.86272 | 0.199573 |
| O_plasma_3MHz_mu0.5 | 20.0 | joint | 200.0 | 100 | 1.49772 | 0.334734 | 100 | 1.34865 | -0.00132031 |
| O_plasma_3MHz_mu0.5 | 20.0 | joint_fading | 200.0 | 100 | 2.30662 | -0.110822 | 100 | 1.67575 | -0.0708896 |
| O_plasma_3MHz_mu0.5 | 20.0 | pinned | 300.0 | 100 | 1.9119 | 0.392112 | 100 | 1.87114 | 0.208644 |
| O_plasma_3MHz_mu0.5 | 20.0 | joint | 300.0 | 100 | 1.49535 | 0.344069 | 100 | 1.35662 | 0.0255536 |
| O_plasma_3MHz_mu0.5 | 20.0 | joint_fading | 300.0 | 100 | 2.29525 | -0.0709924 | 100 | 1.6746 | -0.0384212 |
| O_plasma_5MHz_mu0.5 | 10.0 | pinned | 100.0 | 39 | 6.96572 | 0.940882 | 39 | 6.3341 | 1.20185 |
| O_plasma_5MHz_mu0.5 | 10.0 | joint | 100.0 | 39 | 1.54913 | 0.152004 | 39 | 1.48192 | 0.114578 |
| O_plasma_5MHz_mu0.5 | 10.0 | joint_fading | 100.0 | 39 | 2.37354 | 0.00684602 | 39 | 2.2303 | 0.208874 |
| O_plasma_5MHz_mu0.5 | 10.0 | pinned | 200.0 | 37 | 7.04194 | 0.750435 | 37 | 5.58279 | 0.519514 |
| O_plasma_5MHz_mu0.5 | 10.0 | joint | 200.0 | 37 | 1.59562 | 0.184012 | 37 | 1.51766 | 0.0882919 |
| O_plasma_5MHz_mu0.5 | 10.0 | joint_fading | 200.0 | 37 | 1.91023 | 0.157506 | 37 | 1.73485 | 0.197333 |
| O_plasma_5MHz_mu0.5 | 10.0 | pinned | 300.0 | 37 | 7.04105 | 0.74851 | 37 | 5.94318 | 0.563291 |
| O_plasma_5MHz_mu0.5 | 10.0 | joint | 300.0 | 37 | 1.6109 | 0.183677 | 37 | 1.53588 | 0.0878189 |
| O_plasma_5MHz_mu0.5 | 10.0 | joint_fading | 300.0 | 37 | 1.9009 | 0.171463 | 37 | 1.7262 | 0.192195 |
| O_plasma_5MHz_mu0.5 | 20.0 | pinned | 100.0 | 100 | 1.11776 | -0.172943 | 100 | 1.12078 | -0.20554 |
| O_plasma_5MHz_mu0.5 | 20.0 | joint | 100.0 | 100 | 0.723283 | 0.0508004 | 100 | 0.715924 | -0.020973 |
| O_plasma_5MHz_mu0.5 | 20.0 | joint_fading | 100.0 | 100 | 1.25254 | 0.0297607 | 100 | 1.22919 | 0.122103 |
| O_plasma_5MHz_mu0.5 | 20.0 | pinned | 200.0 | 100 | 1.11202 | -0.16961 | 100 | 1.11511 | -0.201915 |
| O_plasma_5MHz_mu0.5 | 20.0 | joint | 200.0 | 100 | 0.710354 | 0.0514768 | 100 | 0.702728 | -0.0506974 |
| O_plasma_5MHz_mu0.5 | 20.0 | joint_fading | 200.0 | 100 | 0.957641 | 0.045876 | 100 | 0.918245 | 0.0339858 |
| O_plasma_5MHz_mu0.5 | 20.0 | pinned | 300.0 | 100 | 1.1113 | -0.169147 | 100 | 1.10842 | -0.196743 |
| O_plasma_5MHz_mu0.5 | 20.0 | joint | 300.0 | 100 | 0.711231 | 0.0533473 | 100 | 0.700056 | -0.0448696 |
| O_plasma_5MHz_mu0.5 | 20.0 | joint_fading | 300.0 | 100 | 0.984016 | 0.0637512 | 100 | 0.941945 | 0.0449113 |
| O_plasma_10MHz_mu0.8 | 10.0 | pinned | 100.0 | 34 | 2.92357 | -0.120726 | 34 | 3.01893 | 0.0257387 |
| O_plasma_10MHz_mu0.8 | 10.0 | joint | 100.0 | 34 | 1.23115 | -0.114227 | 34 | 1.24233 | -0.131666 |
| O_plasma_10MHz_mu0.8 | 10.0 | joint_fading | 100.0 | 34 | 1.22368 | 0.0994782 | 34 | 1.25366 | 0.0922963 |
| O_plasma_10MHz_mu0.8 | 10.0 | pinned | 200.0 | 33 | 2.9918 | -0.0982042 | 33 | 3.03815 | 0.0371175 |
| O_plasma_10MHz_mu0.8 | 10.0 | joint | 200.0 | 33 | 1.25542 | -0.0874855 | 33 | 1.26108 | -0.114143 |
| O_plasma_10MHz_mu0.8 | 10.0 | joint_fading | 200.0 | 33 | 1.30518 | 0.160535 | 33 | 1.33326 | 0.141755 |
| O_plasma_10MHz_mu0.8 | 10.0 | pinned | 300.0 | 33 | 2.991 | -0.0979177 | 33 | 3.0512 | 0.0166579 |
| O_plasma_10MHz_mu0.8 | 10.0 | joint | 300.0 | 33 | 1.2598 | -0.0873514 | 33 | 1.26439 | -0.115138 |
| O_plasma_10MHz_mu0.8 | 10.0 | joint_fading | 300.0 | 33 | 1.31508 | 0.166118 | 33 | 1.34458 | 0.142381 |
| O_plasma_10MHz_mu0.8 | 20.0 | pinned | 100.0 | 100 | 0.754037 | 0.00309611 | 100 | 0.750444 | 0.00557937 |
| O_plasma_10MHz_mu0.8 | 20.0 | joint | 100.0 | 100 | 0.457556 | 0.0133241 | 100 | 0.455959 | 0.0125236 |
| O_plasma_10MHz_mu0.8 | 20.0 | joint_fading | 100.0 | 100 | 0.521656 | -0.0176859 | 100 | 0.520259 | -0.00197359 |
| O_plasma_10MHz_mu0.8 | 20.0 | pinned | 200.0 | 100 | 0.751124 | 0.00292455 | 100 | 0.747786 | 0.00521029 |
| O_plasma_10MHz_mu0.8 | 20.0 | joint | 200.0 | 100 | 0.458043 | 0.0111587 | 100 | 0.456801 | 0.00972172 |
| O_plasma_10MHz_mu0.8 | 20.0 | joint_fading | 200.0 | 100 | 0.540525 | -0.0164223 | 100 | 0.540367 | -0.00267403 |
| O_plasma_10MHz_mu0.8 | 20.0 | pinned | 300.0 | 100 | 0.750902 | 0.00291009 | 100 | 0.74749 | 0.00517997 |
| O_plasma_10MHz_mu0.8 | 20.0 | joint | 300.0 | 100 | 0.458173 | 0.0109242 | 100 | 0.457096 | 0.00955162 |
| O_plasma_10MHz_mu0.8 | 20.0 | joint_fading | 300.0 | 100 | 0.545705 | -0.0161317 | 100 | 0.545859 | -0.002382 |

## budget

| scene_id | tau_c_s | estimator | formed_fixed | rms_mps_fixed | formed_follow | rms_mps_follow |
|---|---|---|---|---|---|---|
| E_plasma_5MHz_P500km_v25 | none | joint_fading | 36 | 3.61653 | 36 | 3.3603 |
| E_plasma_5MHz_P500km_v25 | none | pinned | 36 | 5.23776 | 36 | 6.3164 |
| E_plasma_5MHz_P500km_v25 | none | joint | 36 | 3.21872 | 36 | 3.00069 |
| E_plasma_5MHz_P500km_v25 | 0.5 | joint_fading | 31 | 12.4536 | 31 | 16.9439 |
| E_plasma_5MHz_P500km_v25 | 0.5 | pinned | 31 | 19.9804 | 31 | 20.7052 |
| E_plasma_5MHz_P500km_v25 | 0.5 | joint | 31 | 22.9051 | 31 | 23.4534 |
| E_plasma_10MHz_P500km_v25 | none | joint_fading | 33 | 1.67143 | 33 | 1.65635 |
| E_plasma_10MHz_P500km_v25 | none | pinned | 33 | 4.32506 | 33 | 4.12942 |
| E_plasma_10MHz_P500km_v25 | none | joint | 33 | 1.63265 | 33 | 1.63705 |
| E_plasma_10MHz_P500km_v25 | 0.5 | joint_fading | 26 | 8.36624 | 26 | 8.68576 |
| E_plasma_10MHz_P500km_v25 | 0.5 | pinned | 26 | 12.5747 | 26 | 10.7396 |
| E_plasma_10MHz_P500km_v25 | 0.5 | joint | 26 | 11.2345 | 26 | 10.4109 |
