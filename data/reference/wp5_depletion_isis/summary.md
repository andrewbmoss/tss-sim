# False alarms of the depletion screen on ISIS-1

15580 runs, 0 with an error, 4 without a profile.

Screen off, against the pinned run of the frozen tracker: 15580 runs identical in their span scores, 0 different.

## False alarm rate

| Runs with a profile | runs | second reading | tracker's trace |
|---|---|---|---|
| all | 15576 | 77.4 % (76.6 to 78.2) | 66.8 % (66.0 to 67.7) |
| clutter on | 7786 | 79.0 % (78.1 to 79.9) | 71.3 % (70.3 to 72.3) |
| clutter off | 7790 | 75.8 % (74.9 to 76.7) | 62.4 % (61.3 to 63.5) |
| low latitude | 7523 | 80.6 % (79.6 to 81.7) | 66.7 % (65.5 to 67.9) |
| mid latitude | 5010 | 81.5 % (80.2 to 82.7) | 73.3 % (71.9 to 74.7) |
| high latitude | 3043 | 62.8 % (60.7 to 64.9) | 56.6 % (54.5 to 58.8) |
| day | 8279 | 84.0 % (83.1 to 84.9) | 72.9 % (71.9 to 74.0) |
| night | 7297 | 70.0 % (68.7 to 71.3) | 59.9 % (58.6 to 61.2) |
| high solar activity | 15284 | 77.5 % (76.7 to 78.3) | 66.9 % (66.0 to 67.8) |
| low solar activity | 292 | 72.6 % (66.4 to 78.8) | 62.7 % (55.8 to 69.5) |
| f_N 0-1.5 MHz | 4588 | 78.8 % (77.3 to 80.3) | 68.7 % (67.1 to 70.3) |
| f_N 1.5-2.5 MHz | 5138 | 77.3 % (75.8 to 78.6) | 67.3 % (65.8 to 68.8) |
| f_N 2.5-4 MHz | 3590 | 78.1 % (76.5 to 79.7) | 67.2 % (65.5 to 68.9) |
| f_N >= 4 MHz | 2260 | 73.8 % (71.7 to 75.8) | 61.4 % (59.3 to 63.5) |

The rate is 77.41 % (12057 of 15576), above the 5 % of the plan.

Signatures of the second reading's flags: flat 9593, flat+non_positive_lamina 1562, late_start+flat 631, late_start 152, late_start+flat+non_positive_lamina 91, non_positive_lamina 27, late_start+non_positive_lamina 1.

## SCI-05 and SCI-07 over the measured span, screen off and on

| | screen off | second reading | tracker's trace |
|---|---|---|---|
| SCI-05 passes | 14142 | 10548 | 11882 |
| SCI-07 passes | 14620 | 10110 | 11492 |
| both pass | 13985 | 10098 | 11479 |

Of the 12057 runs the second reading flags, 10589 pass both with the screen off and 6702 with it on.
