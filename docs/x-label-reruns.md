# Does a better X label help the layered inversion?  Radar comparison reruns, 24 December 2026

Exploratory, not citable.  28 radar-coincident ISIS-2 ionograms on 7 passes, tss-sim branch `claude/x-label-reruns` (script `scripts/x_trace_labels.py`, commit 71d9bfb).  Radar hmF2 and NmF2 are the reference, the foF2 prior is the tracker's own cusp, the peak fit is `complete_to_peak` with `n_fit` 8.  Intervals are 90 % pass-bootstrap intervals of the median (the ionograms of a pass resampled together).  "fit" counts the ionograms whose hmF2 is above the 101 km floor of the fit.  Medians over different subsets are not paired, so use the paired lines below the tables for O against O+X.

## Tracker columns as tracked

| tracking | inversion | fit | hmF2 signed (km) | hmF2 absolute (km) | NmF2 signed (%) | NmF2 absolute (%) | tracker X column on TOPIST's X trace |
|---|---|---|---|---|---|---|---|
| pairing off | O | 21/28 | -38.1 [-66.3, -11.5] | 62.9 [17.3, 78.7] | +15.7 [+9.4, +35.3] | 27.9 [12.7, 42.4] | 0.57 |
| pairing off | O+X | 19/28 | -50.9 [-82.4, -19.8] | 61.1 [19.8, 83.9] | +12.5 [-1.4, +29.4] | 23.3 [12.3, 34.3] | 0.53 |
| pair | O | 20/28 | -33.2 [-78.7, +2.1] | 43.7 [26.1, 85.7] | +14.2 [+4.8, +42.3] | 25.9 [12.7, 42.3] | 0.66 |
| pair | O+X | 18/28 | -52.3 [-61.1, -6.8] | 57.9 [6.8, 83.9] | +10.8 [-3.1, +27.8] | 20.9 [12.5, 34.6] | 0.64 |
| pair + keep | O | 21/28 | -38.1 [-78.7, -9.0] | 46.6 [20.8, 92.7] | +15.7 [+9.4, +35.2] | 27.9 [13.6, 42.2] | 0.63 |
| pair + keep | O+X | 19/28 | -51.2 [-61.1, -7.6] | 61.1 [13.1, 83.9] | +12.5 [-0.1, +29.4] | 23.3 [10.9, 34.5] | 0.62 |

Paired, O+X against O on the ionograms where both fitted, change in absolute hmF2 error (positive is worse): pairing off +10.0 [-5.7, +14.1] km (O+X closer on 7 of 19), pair +7.0 [-4.7, +11.7] km (6 of 18), pair + keep +7.7 [-4.7, +12.7] km (7 of 19).  O-only fits at the floor or failed: 7 of 28 with and without `ox_pair_keep`.

## Ceiling case: O ended at TOPIST's top O frequency, tracked O samples above it handed to X

This uses TOPIST's answer and is not available in flight.  `cut` moves the end of O to 0.9, 1.0 or 1.1 times TOPIST's top O frequency (times 1.02).

| tracking | cut | inversion | fit | hmF2 absolute (km) | NmF2 absolute (%) | X column on TOPIST's X |
|---|---|---|---|---|---|---|
| off | 0.9 | O | 22/28 | 142.0 [110.5, 218.2] | 57.2 [37.3, 73.3] | 0.74 |
| off | 0.9 | O+X | 18/28 | 110.2 [34.4, 125.2] | 31.5 [12.5, 36.7] | 0.80 |
| off | 1.0 | O | 19/28 | 156.7 [126.5, 180.2] | 53.5 [25.4, 66.7] | 0.70 |
| off | 1.0 | O+X | 18/28 | 87.1 [29.6, 106.9] | 27.4 [12.2, 35.6] | 0.76 |
| off | 1.1 | O | 19/28 | 176.5 [159.3, 180.2] | 59.9 [48.5, 63.3] | 0.71 |
| off | 1.1 | O+X | 19/28 | 95.4 [18.0, 98.8] | 23.3 [12.3, 34.7] | 0.74 |
| pair + keep | 0.9 | O | 21/28 | 143.8 [110.5, 218.2] | 66.0 [37.3, 73.3] | 0.71 |
| pair + keep | 0.9 | O+X | 17/28 | 97.6 [19.0, 125.2] | 31.3 [12.5, 36.7] | 0.73 |
| pair + keep | 1.0 | O | 19/28 | 149.4 [126.5, 158.6] | 53.5 [25.4, 66.7] | 0.70 |
| pair + keep | 1.0 | O+X | 18/28 | 92.8 [18.5, 106.9] | 28.5 [12.5, 36.7] | 0.73 |
| pair + keep | 1.1 | O | 21/28 | 180.2 [169.4, 188.4] | 59.9 [48.5, 63.1] | 0.72 |
| pair + keep | 1.1 | O+X | 19/28 | 95.4 [16.1, 98.8] | 25.5 [12.5, 35.6] | 0.73 |

Paired change in absolute hmF2 error from O to O+X (negative is better): off, cut 1.0: -64.5 [-104.1, -32.1] km (O+X closer on 9 of 15); pair + keep, cut 1.0: -64.5 [-82.8, -32.1] km (9 of 15).  Cuts 0.9 and 1.1 give -45 to -94 km, intervals reaching +0.2 km at the least favourable.

## Where O and X merge

Synthetic scenes (alpha-Chapman layer with growing scale height, exact group ranges, field falling as the inverse cube): the O range minus the X range at the same frequency is within about 35 km (two range cells of 15 km) between 0.5 and 0.85 of foF2 for a 50 km scale height, and within about 10 km between 0.5 and 0.8 for 80 km, reaching 35 to 68 km at 0.9 to 0.94.  So the forward model does put O and X close over the stretch where TOPIST's O ends (median 0.50 of the radar foF2).

TOPIST's own traces do not show it: where TOPIST has both an O and an X value at the same frequency (5 to 13 ionograms per bin, 0.30 to 0.75 of the radar foF2), X is longer than O by a median 100 to 140 km (10 to 90 %: 20 to 480 km), within one range cell on 0 to 25 % of ionograms.  The checker thread reports the same sign, X longer by 73 km than an O-only profile predicts.  The checker thread has since tested the forward model against a PHaRLAP raytrace through a known Chapman layer (tss-sim PR 111, `docs/whole-fit.md`): O and X agree to 1.6 km and 0.6 km and the field-aware O inversion returns the layer to a median 2.0 km, so the forward model and the O inversion are not at fault for exact traces.  The 35 km O and X mismatch is in TOPIST's scaled traces.

Conclusion for the tracker: there is no sign yet that the exact end of O could be relaxed, and the ceiling case shows the end of O moved by 10 % either way changes the O+X hmF2 by less than the pass interval (87 to 110 km absolute).
