# wp6_sigma_calibration

WP6 Phase 1b: calibrate the tracker's range sigma against the truth virtual range

Status: **implemented**.  Work packages: WP6.  Claims: C2.  Requirements: INS-05, SCI-18.

22455 traced samples with a truth range, from `data/reference/wp6_baseline`.  The tracker's sigma is a formula; the residual against the truth virtual range has a robust sigma of 7.6 times it overall (median tracker sigma 436 m, calibrated 3334 m), and a median residual of -3809 m.

By quality group (the highest tracker bit set); scale is the robust sigma of the residual about the group's median, in units of the tracker's sigma; the outlier share is the fraction beyond three calibrated sigma:

| Group | Samples | Median residual (m) | Scale | Calibrated sigma (m) | RMS in tracker sigma | Outliers beyond 3 sigma |
|---|---|---|---|---|---|---|
| blended | 611 | -3440 | 6.8 | 2974 | 47.7 | 14.1 % |
| clean | 9416 | -3622 | 5.2 | 2270 | 62.8 | 11.7 % |
| cusp | 232 | -18616 | 25.7 | 11315 | 268.2 | 33.6 % |
| low_confidence | 7602 | -2783 | 10.5 | 4576 | 60.8 | 16.3 % |
| over_span | 272 | -12778 | 17.6 | 9644 | 119.8 | 18.4 % |
| spread | 2998 | -7814 | 11.1 | 4815 | 49.1 | 6.8 % |
| track_only | 1324 | -22365 | 92.4 | 57072 | 157.3 | 5.5 % |

By SNR band, within each class that has samples enough for a scale of its own:

| Class | Samples | Scale | Calibrated sigma (m) | Outliers |
|---|---|---|---|---|
| blended|15-25 | 226 | 13.3 | 5852 | 13.3 % |
| blended|25-35 | 258 | 5.5 | 2404 | 16.7 % |
| blended|snr>=35 | 127 | 2.2 | 951 | 10.2 % |
| clean|15-25 | 3718 | 4.6 | 2630 | 13.7 % |
| clean|25-35 | 3702 | 3.9 | 1712 | 8.0 % |
| clean|snr<15 | 1077 | 10.7 | 5149 | 20.1 % |
| clean|snr>=35 | 919 | 2.0 | 884 | 8.2 % |
| cusp|15-25 | 152 | 17.7 | 7758 | 32.9 % |
| low_confidence|15-25 | 2382 | 17.5 | 7710 | 12.3 % |
| low_confidence|25-35 | 3534 | 4.1 | 1773 | 21.7 % |
| low_confidence|snr<15 | 1355 | 22.6 | 10523 | 10.1 % |
| low_confidence|snr>=35 | 331 | 1.4 | 591 | 12.4 % |
| over_span|15-25 | 74 | 12.9 | 7628 | 28.4 % |
| over_span|25-35 | 78 | 6.8 | 3295 | 11.5 % |
| over_span|snr<15 | 96 | 25.6 | 17863 | 20.8 % |
| spread|15-25 | 512 | 18.1 | 7928 | 9.6 % |
| spread|25-35 | 1677 | 9.1 | 3930 | 6.9 % |
| spread|snr>=35 | 792 | 8.6 | 3734 | 4.7 % |
| track_only|snr<15 | 1324 | 92.4 | 57072 | 5.5 % |

By set and clutter:

| Set / clutter | Samples | Median residual (m) | Scale | Outliers |
|---|---|---|---|---|
| chapman/off | 530 | -2695 | 2.3 | 2.3 % |
| chapman/on | 463 | -5672 | 11.0 | 8.9 % |
| isis1/off | 10708 | -3613 | 5.5 | 10.6 % |
| isis1/on | 10754 | -4143 | 11.5 | 15.3 % |

**Lag-1 correlation** of the standardised residuals of consecutive traced samples: 0.47 (lag 2: 0.33); by set and clutter: chapman/off 0.60, chapman/on 0.15, isis1/off 0.52, isis1/on 0.44.  The plan's threshold is 0.3: **above it, so the covariance carries a band** (rho written to the table).

Fitted on one set and applied to the other (share of residuals within one and two calibrated sigma; normal ones give 0.68 and 0.95):

| Fit on | Applied to | Samples | Within 1 sigma | Within 2 sigma | Within 3 sigma |
|---|---|---|---|---|---|
| chapman | chapman | 993 | 0.43 | 0.72 | 0.81 |
| chapman | isis1 | 21462 | 0.31 | 0.47 | 0.56 |
| isis1 | chapman | 993 | 0.61 | 0.90 | 0.95 |
| isis1 | isis1 | 21462 | 0.60 | 0.81 | 0.87 |
| pooled | pooled | 22455 | 0.59 | 0.81 | 0.87 |

The table depends on what it was fitted on.  Share of residuals within one calibrated sigma (two in brackets) for a table fitted on each variant (rows) and applied to each set and clutter state (columns); normal ones give 0.68 (0.95):

| Fitted on | chapman/off | chapman/on | isis1/off | isis1/on |
|---|---|---|---|---|
| pooled | 0.64 (0.88) | 0.56 (0.82) | 0.63 (0.83) | 0.54 (0.77) |
| chapman | 0.52 (0.82) | 0.31 (0.59) | 0.37 (0.54) | 0.26 (0.41) |
| isis1 | 0.65 (0.95) | 0.56 (0.85) | 0.64 (0.85) | 0.55 (0.78) |
| clutter_off | 0.61 (0.89) | 0.46 (0.69) | 0.58 (0.80) | 0.45 (0.67) |
| clutter_on | 0.73 (0.98) | 0.65 (0.87) | 0.70 (0.88) | 0.60 (0.81) |

---

Run 2026-12-02T14:08:10+00:00.  Provenance is in `manifest.json` next to this file.  Rerunning `tss study wp6_sigma_calibration` from the same commit and the same configuration reproduces it.
