# wp6_sigma_calibration

WP6 Phase 1b: calibrate the tracker's range sigma against the truth virtual range

Status: **implemented**.  Work packages: WP6.  Claims: C2.  Requirements: INS-05, SCI-18.

22612 traced samples with a truth range, from `C:/Users/Andrew/PhD/tss-sim-trk/results/trk/both_campaign`.  The tracker's sigma is a formula; the residual against the truth virtual range has a robust sigma of 2.5 times it overall (median tracker sigma 436 m, calibrated 1110 m), and a median residual of -66 m.

By quality group (the highest tracker bit set); scale is the robust sigma of the residual about the group's median, in units of the tracker's sigma; the outlier share is the fraction beyond three calibrated sigma:

| Group | Samples | Median residual (m) | Scale | Calibrated sigma (m) | RMS in tracker sigma | Outliers beyond 3 sigma |
|---|---|---|---|---|---|---|
| blended | 613 | -312 | 3.1 | 1369 | 47.6 | 16.8 % |
| clean | 9901 | -90 | 1.2 | 508 | 63.4 | 21.4 % |
| cusp | 228 | -3816 | 19.3 | 8488 | 272.1 | 34.6 % |
| low_confidence | 7181 | 33 | 7.2 | 3141 | 61.0 | 20.8 % |
| over_span | 275 | -4146 | 10.9 | 5878 | 118.0 | 20.4 % |
| spread | 3095 | -98 | 1.9 | 837 | 52.5 | 16.2 % |
| track_only | 1319 | -19699 | 90.4 | 55917 | 156.3 | 5.5 % |

By SNR band, within each class that has samples enough for a scale of its own:

| Class | Samples | Scale | Calibrated sigma (m) | Outliers |
|---|---|---|---|---|
| blended|15-25 | 223 | 13.8 | 6070 | 9.9 % |
| blended|25-35 | 263 | 2.4 | 1052 | 25.9 % |
| blended|snr>=35 | 127 | 1.2 | 507 | 10.2 % |
| clean|15-25 | 3888 | 1.6 | 881 | 25.4 % |
| clean|25-35 | 3908 | 0.7 | 321 | 19.0 % |
| clean|snr<15 | 1156 | 10.7 | 5110 | 18.1 % |
| clean|snr>=35 | 949 | 0.4 | 188 | 18.9 % |
| cusp|15-25 | 150 | 12.9 | 5685 | 34.0 % |
| low_confidence|15-25 | 2240 | 17.0 | 7502 | 13.5 % |
| low_confidence|25-35 | 3373 | 1.5 | 639 | 29.0 % |
| low_confidence|snr<15 | 1265 | 21.3 | 9908 | 10.6 % |
| low_confidence|snr>=35 | 303 | 0.7 | 298 | 26.7 % |
| over_span|15-25 | 76 | 7.9 | 4642 | 28.9 % |
| over_span|25-35 | 79 | 3.5 | 1683 | 13.9 % |
| over_span|snr<15 | 96 | 23.1 | 16142 | 24.0 % |
| spread|15-25 | 534 | 10.9 | 4764 | 16.1 % |
| spread|25-35 | 1716 | 2.0 | 862 | 15.3 % |
| spread|snr>=35 | 826 | 0.7 | 324 | 17.1 % |
| track_only|snr<15 | 1319 | 90.4 | 55917 | 5.5 % |

By set and clutter:

| Set / clutter | Samples | Median residual (m) | Scale | Outliers |
|---|---|---|---|---|
| chapman/off | 534 | -13 | 0.3 | 6.6 % |
| chapman/on | 464 | -162 | 2.6 | 21.1 % |
| isis1/off | 10759 | -63 | 1.4 | 16.6 % |
| isis1/on | 10855 | -83 | 6.4 | 23.1 % |

**Lag-1 correlation** of the standardised residuals of consecutive traced samples: 0.12 (lag 2: 0.09); by set and clutter: chapman/off 0.40, chapman/on 0.14, isis1/off 0.05, isis1/on 0.17.  The plan's threshold is 0.3: below it, so the covariance stays diagonal (rho is 0 in the table).

Fitted on one set and applied to the other (share of residuals within one and two calibrated sigma; normal ones give 0.68 and 0.95):

| Fit on | Applied to | Samples | Within 1 sigma | Within 2 sigma | Within 3 sigma |
|---|---|---|---|---|---|
| chapman | chapman | 998 | 0.53 | 0.70 | 0.77 |
| chapman | isis1 | 21614 | 0.48 | 0.59 | 0.66 |
| isis1 | chapman | 998 | 0.70 | 0.83 | 0.87 |
| isis1 | isis1 | 21614 | 0.59 | 0.74 | 0.80 |
| pooled | pooled | 22612 | 0.59 | 0.74 | 0.80 |

The table depends on what it was fitted on.  Share of residuals within one calibrated sigma (two in brackets) for a table fitted on each variant (rows) and applied to each set and clutter state (columns); normal ones give 0.68 (0.95):

| Fitted on | chapman/off | chapman/on | isis1/off | isis1/on |
|---|---|---|---|---|
| pooled | 0.80 (0.90) | 0.56 (0.75) | 0.65 (0.78) | 0.52 (0.70) |
| chapman | 0.64 (0.79) | 0.41 (0.59) | 0.54 (0.64) | 0.43 (0.55) |
| isis1 | 0.81 (0.90) | 0.57 (0.75) | 0.66 (0.78) | 0.53 (0.70) |
| clutter_off | 0.77 (0.88) | 0.46 (0.64) | 0.58 (0.73) | 0.42 (0.58) |
| clutter_on | 0.87 (0.94) | 0.62 (0.78) | 0.72 (0.83) | 0.60 (0.75) |

---

Run 2026-12-03T01:36:39+00:00.  Provenance is in `manifest.json` next to this file.  Rerunning `tss study wp6_sigma_calibration` from the same commit and the same configuration reproduces it.
