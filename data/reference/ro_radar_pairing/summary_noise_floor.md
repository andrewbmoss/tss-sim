# Radar noise floor of the topside comparison (primary window, check added after scoring)

Noise is the random error of the radar mean profile in ln Ne over the comparison heights (1 ln unit is about a factor 2.7, 0.182 ln is 20 %).  `split` is the alternate-half estimate, `smooth` the scatter about a quadratic, `quoted` the Madrigal DNE propagated as in the pair builder.  Medians with the 16th to 84th percentile of pairs.

| site | local time | pairs | split (ln) | smooth (ln) | quoted (ln) | median topside Ne (m-3) | pairs with noise above 0.182 ln |
|---|---|---|---|---|---|---|---|
| Jicamarca | all | 126 | 0.06 (0.03 to 0.14) | 0.06 (0.02 to 0.12) | 0.02 (0.01 to 0.11) | 1.4e+11 | 2 % |
| Jicamarca | day 08-16 | 49 | 0.05 (0.03 to 0.09) | 0.06 (0.02 to 0.10) | 0.01 (0.01 to 0.03) | 1.7e+11 | 0 % |
| Jicamarca | dusk 16-20 | 21 | 0.04 (0.02 to 0.10) | 0.04 (0.01 to 0.07) | 0.01 (0.01 to 0.03) | 2.4e+11 | 0 % |
| Jicamarca | night 20-05 | 41 | 0.09 (0.03 to 0.24) | 0.07 (0.02 to 0.15) | 0.07 (0.01 to 0.13) | 1.1e+11 | 7 % |
| Arecibo | all | 136 | 0.01 (0.00 to 0.03) | 0.02 (0.01 to 0.04) | 0.01 (0.00 to 0.02) | 9.7e+10 | 0 % |
| Arecibo | day 08-16 | 51 | 0.00 (0.00 to 0.01) | 0.02 (0.01 to 0.03) | 0.01 (0.00 to 0.01) | 1.6e+11 | 0 % |
| Arecibo | dusk 16-20 | 27 | 0.00 (0.00 to 0.01) | 0.02 (0.01 to 0.03) | 0.01 (0.00 to 0.01) | 1.5e+11 | 0 % |
| Arecibo | night 20-05 | 40 | 0.01 (0.00 to 0.04) | 0.03 (0.02 to 0.08) | 0.01 (0.00 to 0.03) | 4.4e+10 | 0 % |
| Millstone Hill | all | 476 | 0.14 (0.06 to 0.28) | 0.11 (0.04 to 0.21) | 0.04 (0.01 to 0.12) | 3.4e+10 | 18 % |
| Millstone Hill | day 08-16 | 183 | 0.12 (0.05 to 0.24) | 0.09 (0.03 to 0.18) | 0.03 (0.01 to 0.07) | 5.1e+10 | 10 % |
| Millstone Hill | dusk 16-20 | 104 | 0.12 (0.04 to 0.21) | 0.09 (0.02 to 0.19) | 0.03 (0.01 to 0.11) | 4.2e+10 | 12 % |
| Millstone Hill | night 20-05 | 144 | 0.19 (0.10 to 0.36) | 0.14 (0.07 to 0.26) | 0.08 (0.03 to 0.15) | 2.1e+10 | 32 % |
| Millstone Hill | dawn 05-08 | 45 | 0.16 (0.06 to 0.30) | 0.12 (0.06 to 0.20) | 0.06 (0.02 to 0.14) | 2.5e+10 | 20 % |
| All | all | 738 | 0.10 (0.01 to 0.24) | 0.08 (0.02 to 0.18) | 0.03 (0.01 to 0.10) | 5.1e+10 | 12 % |
| All | day 08-16 | 283 | 0.07 (0.01 to 0.21) | 0.07 (0.02 to 0.16) | 0.02 (0.01 to 0.06) | 7.1e+10 | 7 % |
| All | dusk 16-20 | 152 | 0.08 (0.01 to 0.17) | 0.06 (0.02 to 0.15) | 0.02 (0.01 to 0.09) | 5.8e+10 | 8 % |
| All | night 20-05 | 225 | 0.13 (0.03 to 0.33) | 0.10 (0.03 to 0.22) | 0.06 (0.01 to 0.14) | 2.6e+10 | 22 % |
| All | dawn 05-08 | 78 | 0.11 (0.01 to 0.27) | 0.10 (0.03 to 0.18) | 0.04 (0.01 to 0.14) | 3.4e+10 | 12 % |

Share of pairs with a topside RMS ln error under 20 % (0.182 ln), measured and with the radar noise removed in quadrature (bootstrap over days, 2.5th to 97.5th percentile):

| site | local time | pairs | measured | radar noise removed (upper bound) | pairs where noise alone exceeds the level |
|---|---|---|---|---|---|
| Jicamarca | all | 126 | 54 % (42 to 65) | 55 % (43 to 65) | 2 % |
| Jicamarca | day 08-16 | 49 | 67 % (47 to 84) | 67 % (47 to 84) | 0 % |
| Jicamarca | night 20-05 | 41 | 39 % (17 to 58) | 39 % (17 to 58) | 7 % |
| Arecibo | all | 136 | 60 % (51 to 68) | 60 % (52 to 68) | 0 % |
| Arecibo | day 08-16 | 51 | 73 % (60 to 84) | 73 % (60 to 84) | 0 % |
| Arecibo | night 20-05 | 40 | 38 % (23 to 52) | 38 % (23 to 52) | 0 % |
| Millstone Hill | all | 476 | 30 % (26 to 35) | 38 % (33 to 43) | 18 % |
| Millstone Hill | day 08-16 | 183 | 45 % (37 to 54) | 54 % (45 to 62) | 10 % |
| Millstone Hill | night 20-05 | 144 | 9 % (5 to 14) | 13 % (8 to 18) | 32 % |
| All | all | 738 | 40 % (35 to 44) | 45 % (41 to 49) | 12 % |
| All | day 08-16 | 283 | 54 % (47 to 61) | 59 % (52 to 66) | 7 % |
| All | night 20-05 | 225 | 20 % (14 to 27) | 22 % (16 to 29) | 22 % |

Median topside RMS ln error, measured and with the noise removed, and the share of the squared error that the noise accounts for (median over pairs of sigma^2 / rms_ln^2, capped at 1):

| site | local time | measured rms (ln) | adjusted rms (ln) | noise share of squared error |
|---|---|---|---|---|
| Jicamarca | all | 0.17 | 0.16 | 5 % |
| Jicamarca | day 08-16 | 0.13 | 0.12 | 6 % |
| Jicamarca | night 20-05 | 0.24 | 0.22 | 4 % |
| Arecibo | all | 0.14 | 0.14 | 0 % |
| Arecibo | day 08-16 | 0.12 | 0.12 | 0 % |
| Arecibo | night 20-05 | 0.22 | 0.22 | 0 % |
| Millstone Hill | all | 0.28 | 0.24 | 12 % |
| Millstone Hill | day 08-16 | 0.20 | 0.17 | 16 % |
| Millstone Hill | night 20-05 | 0.45 | 0.42 | 10 % |
| All | all | 0.23 | 0.20 | 6 % |
| All | day 08-16 | 0.17 | 0.15 | 9 % |
| All | night 20-05 | 0.40 | 0.37 | 4 % |
