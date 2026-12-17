# wp6_sigma_calibration

WP6 Phase 1b: calibrate the tracker's range sigma against the truth virtual range

Status: **implemented**.  Work packages: WP6.  Claims: C2.  Requirements: INS-05, SCI-18.

24184 traced samples with a truth range, from `data/reference/wp5_rebaseline_campaign`.  The tracker's sigma is a formula; the residual against the truth virtual range has a robust sigma of 3.2 times it overall (median tracker sigma 437 m, calibrated 1388 m), and a median residual of -60 m.

By quality group (the highest tracker bit set); scale is the robust sigma of the residual about the group's median, in units of the tracker's sigma; the outlier share is the fraction beyond three calibrated sigma:

| Group | Samples | Median residual (m) | Scale | Calibrated sigma (m) | RMS in tracker sigma | Outliers beyond 3 sigma |
|---|---|---|---|---|---|---|
| blended | 658 | -271 | 3.7 | 1616 | 50.1 | 17.6 % |
| clean | 10713 | -91 | 1.4 | 607 | 65.4 | 23.7 % |
| cusp | 259 | -4864 | 20.1 | 8820 | 233.9 | 28.2 % |
| low_confidence | 7504 | 49 | 9.7 | 4206 | 62.5 | 20.8 % |
| over_span | 347 | -2704 | 9.5 | 4864 | 102.9 | 23.9 % |
| spread | 3324 | -88 | 2.2 | 943 | 53.9 | 17.8 % |
| track_only | 1379 | -15124 | 91.5 | 55273 | 166.5 | 7.2 % |

By SNR band, within each class that has samples enough for a scale of its own:

| Class | Samples | Scale | Calibrated sigma (m) | Outliers |
|---|---|---|---|---|
| blended|15-25 | 250 | 14.6 | 6426 | 12.4 % |
| blended|25-35 | 282 | 3.0 | 1300 | 25.9 % |
| blended|snr>=35 | 126 | 1.1 | 492 | 9.5 % |
| clean|15-25 | 4271 | 2.0 | 1086 | 26.9 % |
| clean|25-35 | 4153 | 0.9 | 374 | 22.3 % |
| clean|snr<15 | 1332 | 11.3 | 5399 | 22.6 % |
| clean|snr>=35 | 957 | 0.4 | 192 | 17.5 % |
| cusp|15-25 | 173 | 13.0 | 5704 | 33.5 % |
| cusp|snr<15 | 50 | 60.9 | 28470 | 10.0 % |
| low_confidence|15-25 | 2396 | 19.5 | 8604 | 12.6 % |
| low_confidence|25-35 | 3443 | 1.6 | 705 | 29.9 % |
| low_confidence|snr<15 | 1340 | 22.7 | 10554 | 10.2 % |
| low_confidence|snr>=35 | 325 | 0.5 | 208 | 28.9 % |
| over_span|15-25 | 113 | 9.2 | 4268 | 26.5 % |
| over_span|25-35 | 104 | 3.3 | 1584 | 16.3 % |
| over_span|snr<15 | 95 | 16.1 | 10721 | 32.6 % |
| spread|15-25 | 639 | 12.7 | 5531 | 18.0 % |
| spread|25-35 | 1816 | 2.1 | 914 | 17.4 % |
| spread|snr>=35 | 842 | 0.8 | 331 | 16.7 % |
| track_only|snr<15 | 1379 | 91.5 | 55273 | 7.2 % |

By set and clutter:

| Set / clutter | Samples | Median residual (m) | Scale | Outliers |
|---|---|---|---|---|
| chapman/off | 552 | -3 | 0.3 | 4.9 % |
| chapman/on | 469 | -163 | 2.6 | 20.5 % |
| isis1/off | 11532 | -63 | 1.7 | 18.1 % |
| isis1/on | 11631 | -65 | 8.6 | 24.5 % |

**Lag-1 correlation** of the standardised residuals of consecutive traced samples: 0.13 (lag 2: 0.08); by set and clutter: chapman/off 0.33, chapman/on 0.18, isis1/off 0.04, isis1/on 0.20.  The plan's threshold is 0.3: below it, so the covariance stays diagonal (rho is 0 in the table).

Fitted on one set and applied to the other (share of residuals within one and two calibrated sigma; normal ones give 0.68 and 0.95):

| Fit on | Applied to | Samples | Within 1 sigma | Within 2 sigma | Within 3 sigma |
|---|---|---|---|---|---|
| chapman | chapman | 1021 | 0.51 | 0.69 | 0.76 |
| chapman | isis1 | 23163 | 0.44 | 0.57 | 0.63 |
| isis1 | chapman | 1021 | 0.71 | 0.84 | 0.88 |
| isis1 | isis1 | 23163 | 0.59 | 0.73 | 0.79 |
| pooled | pooled | 24184 | 0.59 | 0.73 | 0.79 |

The table depends on what it was fitted on.  Share of residuals within one calibrated sigma (two in brackets) for a table fitted on each variant (rows) and applied to each set and clutter state (columns); normal ones give 0.68 (0.95):

| Fitted on | chapman/off | chapman/on | isis1/off | isis1/on |
|---|---|---|---|---|
| pooled | 0.81 (0.91) | 0.58 (0.75) | 0.64 (0.77) | 0.52 (0.68) |
| chapman | 0.65 (0.78) | 0.33 (0.58) | 0.52 (0.61) | 0.35 (0.52) |
| isis1 | 0.81 (0.91) | 0.59 (0.76) | 0.64 (0.77) | 0.53 (0.68) |
| clutter_off | 0.75 (0.88) | 0.48 (0.65) | 0.58 (0.71) | 0.42 (0.58) |
| clutter_on | 0.88 (0.95) | 0.65 (0.80) | 0.71 (0.82) | 0.59 (0.73) |

---

Run 2026-12-17T05:25:03+00:00.  Provenance is in `manifest.json` next to this file.  Rerunning `tss study wp6_sigma_calibration` from the same commit and the same configuration reproduces it.
