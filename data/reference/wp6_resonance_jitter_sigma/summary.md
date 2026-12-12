# wp6_sigma_calibration

WP6 Phase 1b: calibrate the tracker's range sigma against the truth virtual range

Status: **implemented**.  Work packages: WP6.  Claims: C2.  Requirements: INS-05, SCI-18.

22643 traced samples with a truth range, from `C:/Users/Andrew/PhD/tss-sim/results/start_fix/jitter`.  The tracker's sigma is a formula; the residual against the truth virtual range has a robust sigma of 2.6 times it overall (median tracker sigma 436 m, calibrated 1117 m), and a median residual of -65 m.

By quality group (the highest tracker bit set); scale is the robust sigma of the residual about the group's median, in units of the tracker's sigma; the outlier share is the fraction beyond three calibrated sigma:

| Group | Samples | Median residual (m) | Scale | Calibrated sigma (m) | RMS in tracker sigma | Outliers beyond 3 sigma |
|---|---|---|---|---|---|---|
| blended | 614 | -302 | 3.2 | 1408 | 47.3 | 17.1 % |
| clean | 9891 | -91 | 1.2 | 512 | 63.6 | 21.5 % |
| cusp | 229 | -3817 | 18.3 | 8021 | 271.4 | 34.9 % |
| low_confidence | 7198 | 35 | 7.3 | 3181 | 61.5 | 20.9 % |
| over_span | 272 | -4186 | 10.7 | 5829 | 118.1 | 20.6 % |
| spread | 3120 | -89 | 2.0 | 860 | 52.0 | 16.4 % |
| track_only | 1319 | -18893 | 89.5 | 55237 | 156.1 | 6.0 % |

By SNR band, within each class that has samples enough for a scale of its own:

| Class | Samples | Scale | Calibrated sigma (m) | Outliers |
|---|---|---|---|---|
| blended|15-25 | 223 | 13.8 | 6067 | 9.9 % |
| blended|25-35 | 264 | 2.5 | 1106 | 26.5 % |
| blended|snr>=35 | 127 | 1.2 | 507 | 10.2 % |
| clean|15-25 | 3898 | 1.6 | 892 | 25.6 % |
| clean|25-35 | 3910 | 0.7 | 323 | 19.0 % |
| clean|snr<15 | 1133 | 11.0 | 5228 | 18.8 % |
| clean|snr>=35 | 950 | 0.4 | 189 | 18.7 % |
| cusp|15-25 | 151 | 13.2 | 5783 | 33.8 % |
| low_confidence|15-25 | 2243 | 17.2 | 7595 | 13.4 % |
| low_confidence|25-35 | 3379 | 1.5 | 638 | 28.9 % |
| low_confidence|snr<15 | 1276 | 20.8 | 9683 | 11.3 % |
| low_confidence|snr>=35 | 300 | 0.7 | 290 | 27.3 % |
| over_span|15-25 | 78 | 8.1 | 4808 | 28.2 % |
| over_span|25-35 | 77 | 3.5 | 1694 | 13.0 % |
| over_span|snr<15 | 93 | 23.9 | 16634 | 25.8 % |
| spread|15-25 | 545 | 11.0 | 4805 | 16.3 % |
| spread|25-35 | 1722 | 2.0 | 868 | 15.4 % |
| spread|snr>=35 | 831 | 0.8 | 329 | 17.1 % |
| track_only|snr<15 | 1319 | 89.5 | 55237 | 6.0 % |

By set and clutter:

| Set / clutter | Samples | Median residual (m) | Scale | Outliers |
|---|---|---|---|---|
| chapman/off | 534 | -13 | 0.3 | 6.4 % |
| chapman/on | 464 | -173 | 2.2 | 20.7 % |
| isis1/off | 10759 | -63 | 1.4 | 16.6 % |
| isis1/on | 10886 | -80 | 6.6 | 23.4 % |

**Lag-1 correlation** of the standardised residuals of consecutive traced samples: 0.13 (lag 2: 0.09); by set and clutter: chapman/off 0.40, chapman/on 0.19, isis1/off 0.05, isis1/on 0.18.  The plan's threshold is 0.3: below it, so the covariance stays diagonal (rho is 0 in the table).

Fitted on one set and applied to the other (share of residuals within one and two calibrated sigma; normal ones give 0.68 and 0.95):

| Fit on | Applied to | Samples | Within 1 sigma | Within 2 sigma | Within 3 sigma |
|---|---|---|---|---|---|
| chapman | chapman | 998 | 0.54 | 0.71 | 0.78 |
| chapman | isis1 | 21645 | 0.49 | 0.60 | 0.66 |
| isis1 | chapman | 998 | 0.71 | 0.83 | 0.87 |
| isis1 | isis1 | 21645 | 0.59 | 0.74 | 0.80 |
| pooled | pooled | 22643 | 0.59 | 0.74 | 0.80 |

The table depends on what it was fitted on.  Share of residuals within one calibrated sigma (two in brackets) for a table fitted on each variant (rows) and applied to each set and clutter state (columns); normal ones give 0.68 (0.95):

| Fitted on | chapman/off | chapman/on | isis1/off | isis1/on |
|---|---|---|---|---|
| pooled | 0.81 (0.90) | 0.57 (0.76) | 0.65 (0.78) | 0.52 (0.69) |
| chapman | 0.64 (0.79) | 0.42 (0.61) | 0.54 (0.64) | 0.43 (0.55) |
| isis1 | 0.81 (0.90) | 0.59 (0.76) | 0.66 (0.78) | 0.53 (0.69) |
| clutter_off | 0.77 (0.88) | 0.47 (0.65) | 0.58 (0.73) | 0.42 (0.58) |
| clutter_on | 0.87 (0.94) | 0.64 (0.78) | 0.72 (0.83) | 0.59 (0.75) |

---

Run 2026-12-11T15:29:57+00:00.  Provenance is in `manifest.json` next to this file.  Rerunning `tss study wp6_sigma_calibration` from the same commit and the same configuration reproduces it.
