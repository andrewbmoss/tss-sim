# WP6 rerun with the start defaults against the `wp6_p6c_*` pins

The `wp6_startdefaults_*` folders rerun the `wp6_p6c` set (campaign, sigma_calibration, bias, coverage, coverage_terms_off, mc, f0, peak_chapman, peak_isis1,
field_model_budget, scaled_f2, budget, route_two, walls, walls_exit) with the tracker defaults of 29 December 2026: `start_support`, `ring_zero`, `start_agree` and `ox_gap` on,
`start_support_floor` False.  Strict, clean tree, branch `claude/wp7-start-defaults-1798550457`, 29 to 30 December 2026.  Nothing pinned before is replaced.

**Caveat on attribution.**  Master carries the tilt change (`lateral_tilt_deg` 1 to 10, from `claude/wp6-tilt-sweep`) that the `p6c` pins do not have, so the budget (`wp6_budget`)
and anything that reads it include the tilt change as well as the defaults.  The tracker defaults alone explain the change only where the inputs are the same: the Chapman steps
(`route_two`, `walls`, `walls_exit`, `peak_chapman`) and the tracker on simulated or real ISIS-1 records.  `m2_isis1` is not rerun: the real-ISIS settings (`ISIS_SETTINGS`) keep the
old rules, so it cannot move.  The numbers come from `scripts/compare_pins.py` (`TSS_CMP_OLD=wp6_p6c_ TSS_CMP_NEW=wp6_startdefaults_`); the TV tables that read each study are those of
`data/reference/README.md`.

| Step | What moved | Direction |
|---|---|---|
| `route_two` | ratio_formula 2.20 to 2.25 (1 min), 1.91 to 1.92 (4.4 min); coverage, bias and sigma_w equal to two decimals | no change that matters |
| `walls` | trace, two, rigid, 10 min: median 65 to 64 m/s, p95 150 to 134; trace, change, rigid, 10 min: 56 to 54, p95 114 to 95; pass 34 robust error 20.4 to 25.5 km (+25 %), pass 33 22.7 to 26.0 km (+15 %), pass 38 p68 -9 % | mostly better; two single passes worse |
| `peak_chapman` | scale-height error -2.7e-5 to -2.3e-5, nmf2 abs median +5 % | tiny |
| `mc`, `campaign` | within 1 to 2 %; the ISIS-1 span difference against the M2 reference 0 to 0.077 (SCI-05) | small; the span difference is new |
| `coverage`, `coverage_terms_off`, `field_model_budget` | ISIS-1 2.5 to 4 MHz mean error -15 to +22 m; quality 7 median error -17 to +8 m; quality 6 -86 to -36 m; quality 9 1,427 to 2,291 m (+60 %) | mixed; quality 9 worse |
| `f0` | pair correlations change sign (overall 0.14 to -0.22) | not a score; the sign flip needs a look |
| `peak_isis1` | small classes move (`nmf2_within_2sigma` 1 to 0.5 in the high/night/low-sun class, very few records) | mixed |
| `sigma_calibration` | spread, SNR below 15 dB: scale 23.2 to 28.9 (+24 %, calibrated sigma wider); blended 25 to 35: rms_z 56.9 to 43.3 | one class wider, one better |
| `budget` | wall time -3.3 % and the tilt change (see the caveat) | not isolated |
| `scaled_f2`, `bias` | no moved numbers | none |
| `walls_exit` | rigid-shift scatter, trace, mean over entry and exit: 4.4 min 75 to 69 m/s (p95 145 to 138), 8.7 min 38 to 35 (74 to 70), 10 min 33 to 30 (64 to 61); edge errors: trace entry -6.4 to -6.8 m/s mean, exit 2.1 to 2.4; the small width cases (few records) swing by up to 100 % | better in the large cases; the width cases are noise |

Every pin that moved is still a separate folder; the `wp6_p6c_*` pins are untouched and remain the ones the Technical Volume cites until Andrew decides to move it.
