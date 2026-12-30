# wp6_sigma_calibration

WP6 Phase 1b: calibrate the tracker's range sigma against the truth virtual range

Status: **implemented**.  Work packages: WP6.  Claims: C2.  Requirements: INS-05, SCI-18.

23584 traced samples with a truth range, from `data/reference/wp6_startdefaults_campaign`.  The tracker's sigma is a formula; the residual against the truth virtual range has a robust sigma of 2.9 times it overall (median tracker sigma 436 m, calibrated 1284 m), and a median residual of -63 m.

By quality group (the highest tracker bit set); scale is the robust sigma of the residual about the group's median, in units of the tracker's sigma; the outlier share is the fraction beyond three calibrated sigma:

| Group | Samples | Median residual (m) | Scale | Calibrated sigma (m) | RMS in tracker sigma | Outliers beyond 3 sigma |
|---|---|---|---|---|---|---|
| blended | 647 | -279 | 3.7 | 1591 | 42.0 | 17.8 % |
| clean | 10565 | -91 | 1.3 | 592 | 62.0 | 23.6 % |
| cusp | 244 | -4388 | 17.1 | 7503 | 205.5 | 31.6 % |
| low_confidence | 7329 | 39 | 8.9 | 3888 | 61.1 | 20.7 % |
| over_span | 333 | -2690 | 9.5 | 4980 | 100.7 | 23.4 % |
| spread | 3266 | -85 | 2.1 | 916 | 54.3 | 17.5 % |
| track_only | 1200 | -17377 | 87.3 | 53482 | 149.0 | 6.5 % |

By SNR band, within each class that has samples enough for a scale of its own:

| Class | Samples | Scale | Calibrated sigma (m) | Outliers |
|---|---|---|---|---|
| blended|15-25 | 242 | 14.9 | 6545 | 12.4 % |
| blended|25-35 | 279 | 2.9 | 1248 | 26.2 % |
| blended|snr>=35 | 126 | 1.1 | 492 | 9.5 % |
| clean|15-25 | 4178 | 1.9 | 1050 | 26.9 % |
| clean|25-35 | 4129 | 0.9 | 370 | 22.2 % |
| clean|snr<15 | 1301 | 11.2 | 5353 | 22.1 % |
| clean|snr>=35 | 957 | 0.4 | 192 | 17.5 % |
| cusp|15-25 | 165 | 11.3 | 4957 | 30.3 % |
| low_confidence|15-25 | 2340 | 19.0 | 8369 | 12.6 % |
| low_confidence|25-35 | 3369 | 1.5 | 665 | 29.9 % |
| low_confidence|snr<15 | 1295 | 21.4 | 9967 | 9.7 % |
| low_confidence|snr>=35 | 325 | 0.5 | 208 | 28.9 % |
| over_span|15-25 | 104 | 9.8 | 5106 | 24.0 % |
| over_span|25-35 | 100 | 3.1 | 1491 | 16.0 % |
| over_span|snr<15 | 94 | 15.8 | 10529 | 34.0 % |
| spread|15-25 | 613 | 12.3 | 5380 | 18.1 % |
| spread|25-35 | 1786 | 2.1 | 898 | 16.9 % |
| spread|snr>=35 | 842 | 0.8 | 331 | 16.7 % |
| track_only|snr<15 | 1200 | 87.3 | 53482 | 6.5 % |

By set and clutter:

| Set / clutter | Samples | Median residual (m) | Scale | Outliers |
|---|---|---|---|---|
| chapman/off | 551 | -3 | 0.3 | 5.8 % |
| chapman/on | 466 | -158 | 2.3 | 21.0 % |
| isis1/off | 11146 | -65 | 1.6 | 17.9 % |
| isis1/on | 11421 | -70 | 8.1 | 24.6 % |

**Lag-1 correlation** of the standardised residuals of consecutive traced samples: 0.13 (lag 2: 0.08); by set and clutter: chapman/off 0.27, chapman/on 0.16, isis1/off 0.04, isis1/on 0.20.  The plan's threshold is 0.3: below it, so the covariance stays diagonal (rho is 0 in the table).

Fitted on one set and applied to the other (share of residuals within one and two calibrated sigma; normal ones give 0.68 and 0.95):

| Fit on | Applied to | Samples | Within 1 sigma | Within 2 sigma | Within 3 sigma |
|---|---|---|---|---|---|
| chapman | chapman | 1017 | 0.51 | 0.69 | 0.76 |
| chapman | isis1 | 22567 | 0.44 | 0.57 | 0.64 |
| isis1 | chapman | 1017 | 0.71 | 0.84 | 0.87 |
| isis1 | isis1 | 22567 | 0.59 | 0.73 | 0.79 |
| pooled | pooled | 23584 | 0.59 | 0.73 | 0.79 |

The table depends on what it was fitted on.  Share of residuals within one calibrated sigma (two in brackets) for a table fitted on each variant (rows) and applied to each set and clutter state (columns); normal ones give 0.68 (0.95):

| Fitted on | chapman/off | chapman/on | isis1/off | isis1/on |
|---|---|---|---|---|
| pooled | 0.81 (0.91) | 0.58 (0.76) | 0.65 (0.77) | 0.52 (0.68) |
| chapman | 0.66 (0.78) | 0.33 (0.58) | 0.53 (0.63) | 0.36 (0.52) |
| isis1 | 0.81 (0.91) | 0.59 (0.76) | 0.65 (0.77) | 0.52 (0.68) |
| clutter_off | 0.75 (0.88) | 0.48 (0.65) | 0.58 (0.71) | 0.42 (0.57) |
| clutter_on | 0.88 (0.95) | 0.64 (0.79) | 0.72 (0.82) | 0.59 (0.73) |

---

Run 2026-12-29T16:23:56+00:00.  Provenance is in `manifest.json` next to this file.  Rerunning `tss study wp6_sigma_calibration` from the same commit and the same configuration reproduces it.
