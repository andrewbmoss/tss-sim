# wp6_field_model_budget

WP6 P3: the coverage with the field-model term off and on, from the pinned coverage runs

Status: **implemented**.  Work packages: WP6.  Claims: C2.  Requirements: SCI-18, SCI-05, SCI-07.

Coverage of the retrieved heights by the total sigma, with the field-model term off and on, recomputed from the pinned `wp6_default_coverage` (starting value `quad_half_step`).  Off must equal the pinned run.

| Cell | Case | Points | Within 1 | Within 2 | Beyond 3 | Too high, of outside 1 | Random | Debiased | Mean error (m) | Pred. bias (m) | Median total sigma (m) |
|---|---|---|---|---|---|---|---|---|---|---|---|
| chapman/off | off | 535 | 0.836 | 0.983 | 0.011 | 0.636 | 0.510 | 0.826 | 74 | 50 | 1020 |
| chapman/off | on, one sigma (packaged) | 535 | 0.836 | 0.983 | 0.011 | 0.636 | 0.510 | 0.826 | 74 | 50 | 1026 |
| chapman/off | on, 95.4 % | 535 | 0.836 | 0.983 | 0.011 | 0.636 | 0.510 | 0.826 | 74 | 50 | 1042 |
| chapman/on | off | 464 | 0.627 | 0.929 | 0.011 | 0.855 | 0.504 | 0.636 | 916 | 48 | 1533 |
| chapman/on | on, one sigma (packaged) | 464 | 0.627 | 0.929 | 0.011 | 0.855 | 0.504 | 0.636 | 916 | 48 | 1538 |
| chapman/on | on, 95.4 % | 464 | 0.634 | 0.931 | 0.011 | 0.859 | 0.504 | 0.636 | 916 | 48 | 1548 |
| isis1/off | off | 10777 | 0.587 | 0.798 | 0.127 | 0.858 | 0.487 | 0.595 | 9000 | 1488 | 3377 |
| isis1/off | on, one sigma (packaged) | 10777 | 0.587 | 0.798 | 0.127 | 0.858 | 0.487 | 0.595 | 9000 | 1488 | 3379 |
| isis1/off | on, 95.4 % | 10777 | 0.587 | 0.798 | 0.126 | 0.858 | 0.487 | 0.595 | 9000 | 1488 | 3382 |
| isis1/on | off | 10897 | 0.452 | 0.725 | 0.153 | 0.720 | 0.397 | 0.460 | 6530 | 598 | 2499 |
| isis1/on | on, one sigma (packaged) | 10897 | 0.452 | 0.725 | 0.153 | 0.720 | 0.397 | 0.460 | 6530 | 598 | 2501 |
| isis1/on | on, 95.4 % | 10897 | 0.452 | 0.726 | 0.153 | 0.721 | 0.397 | 0.460 | 6530 | 598 | 2507 |
| isis1 quality 4 | off | 9076 | 0.533 | 0.764 | 0.124 | 0.707 | 0.435 | 0.535 | 4254 | 957 | 2127 |
| isis1 quality 4 | on, one sigma (packaged) | 9076 | 0.534 | 0.765 | 0.123 | 0.707 | 0.435 | 0.535 | 4254 | 957 | 2128 |
| isis1 quality 4 | on, 95.4 % | 9076 | 0.534 | 0.766 | 0.123 | 0.708 | 0.435 | 0.535 | 4254 | 957 | 2135 |
| isis1 quality 5 | off | 5718 | 0.525 | 0.780 | 0.129 | 0.772 | 0.445 | 0.543 | 5755 | 1103 | 2837 |
| isis1 quality 5 | on, one sigma (packaged) | 5718 | 0.525 | 0.780 | 0.129 | 0.771 | 0.445 | 0.543 | 5755 | 1103 | 2839 |
| isis1 quality 5 | on, 95.4 % | 5718 | 0.526 | 0.780 | 0.128 | 0.771 | 0.445 | 0.543 | 5755 | 1103 | 2842 |
| isis1 quality 6 | off | 3924 | 0.504 | 0.755 | 0.159 | 0.841 | 0.457 | 0.506 | 10237 | 1228 | 3933 |
| isis1 quality 6 | on, one sigma (packaged) | 3924 | 0.504 | 0.755 | 0.159 | 0.841 | 0.457 | 0.506 | 10237 | 1228 | 3934 |
| isis1 quality 6 | on, 95.4 % | 3924 | 0.504 | 0.756 | 0.159 | 0.841 | 0.457 | 0.506 | 10237 | 1228 | 3936 |
| isis1 quality 7 | off | 1650 | 0.488 | 0.735 | 0.166 | 0.898 | 0.446 | 0.501 | 8455 | 735 | 3612 |
| isis1 quality 7 | on, one sigma (packaged) | 1650 | 0.488 | 0.735 | 0.166 | 0.898 | 0.446 | 0.501 | 8455 | 735 | 3613 |
| isis1 quality 7 | on, 95.4 % | 1650 | 0.488 | 0.735 | 0.166 | 0.898 | 0.446 | 0.501 | 8455 | 735 | 3615 |
| isis1 quality 8 | off | 1056 | 0.476 | 0.722 | 0.214 | 0.922 | 0.422 | 0.495 | 36424 | 1169 | 3903 |
| isis1 quality 8 | on, one sigma (packaged) | 1056 | 0.476 | 0.722 | 0.214 | 0.922 | 0.422 | 0.495 | 36424 | 1169 | 3904 |
| isis1 quality 8 | on, 95.4 % | 1056 | 0.477 | 0.722 | 0.213 | 0.922 | 0.422 | 0.495 | 36424 | 1169 | 3906 |
| isis1 quality 9 | off | 250 | 0.456 | 0.660 | 0.232 | 0.949 | 0.440 | 0.468 | 16218 | 1175 | 4109 |
| isis1 quality 9 | on, one sigma (packaged) | 250 | 0.456 | 0.660 | 0.232 | 0.949 | 0.440 | 0.468 | 16218 | 1175 | 4109 |
| isis1 quality 9 | on, 95.4 % | 250 | 0.456 | 0.660 | 0.232 | 0.949 | 0.440 | 0.468 | 16218 | 1175 | 4111 |
| isis1 f_N 0-1.5 MHz | off | 6250 | 0.461 | 0.681 | 0.213 | 0.874 | 0.426 | 0.477 | 18600 | 1578 | 4977 |
| isis1 f_N 0-1.5 MHz | on, one sigma (packaged) | 6250 | 0.461 | 0.681 | 0.213 | 0.875 | 0.426 | 0.477 | 18600 | 1578 | 4978 |
| isis1 f_N 0-1.5 MHz | on, 95.4 % | 6250 | 0.461 | 0.681 | 0.213 | 0.875 | 0.426 | 0.477 | 18600 | 1578 | 4980 |
| isis1 f_N 1.5-2.5 MHz | off | 7040 | 0.473 | 0.761 | 0.133 | 0.782 | 0.422 | 0.485 | 5132 | 1208 | 3327 |
| isis1 f_N 1.5-2.5 MHz | on, one sigma (packaged) | 7040 | 0.473 | 0.761 | 0.133 | 0.782 | 0.422 | 0.485 | 5132 | 1208 | 3328 |
| isis1 f_N 1.5-2.5 MHz | on, 95.4 % | 7040 | 0.474 | 0.762 | 0.132 | 0.782 | 0.422 | 0.485 | 5132 | 1208 | 3332 |
| isis1 f_N 2.5-4 MHz | off | 4770 | 0.542 | 0.808 | 0.097 | 0.736 | 0.456 | 0.550 | 2437 | 642 | 2119 |
| isis1 f_N 2.5-4 MHz | on, one sigma (packaged) | 4770 | 0.543 | 0.808 | 0.097 | 0.736 | 0.456 | 0.550 | 2437 | 642 | 2120 |
| isis1 f_N 2.5-4 MHz | on, 95.4 % | 4770 | 0.543 | 0.809 | 0.096 | 0.736 | 0.456 | 0.550 | 2437 | 642 | 2124 |
| isis1 f_N >= 4 MHz | off | 3614 | 0.676 | 0.839 | 0.085 | 0.575 | 0.489 | 0.665 | 1151 | 311 | 1242 |
| isis1 f_N >= 4 MHz | on, one sigma (packaged) | 3614 | 0.676 | 0.840 | 0.085 | 0.575 | 0.489 | 0.665 | 1151 | 311 | 1246 |
| isis1 f_N >= 4 MHz | on, 95.4 % | 3614 | 0.677 | 0.840 | 0.084 | 0.576 | 0.489 | 0.665 | 1151 | 311 | 1255 |

### The term by set (one sigma)

| Set / clutter | Runs | Angle at the spacecraft (deg) | Term (m) |
|---|---|---|---|
| chapman/off | 30 | 11.4 to 84.0 | 26 to 121 |
| chapman/on | 30 | 11.4 to 84.0 | 26 to 121 |
| isis1/off | 400 | 0.2 to 90.0 | 14 to 121 |
| isis1/on | 400 | 0.2 to 90.0 | 14 to 121 |

### Check: the case `off` against the pinned run's own metrics

| Cell | Within 1, pinned | Within 1, here | Within 2, pinned | Within 2, here |
|---|---|---|---|---|
| chapman/off | 0.8355 | 0.8355 | 0.9832 | 0.9832 |
| chapman/on | 0.6272 | 0.6272 | 0.9289 | 0.9289 |
| isis1/off | 0.5865 | 0.5865 | 0.7979 | 0.7979 |
| isis1/on | 0.4515 | 0.4515 | 0.7245 | 0.7245 |

The term is a magnitude: the predicted bias is the same in every case.  Route two (`tab:wp6routetwo`) uses the random sigma `alt_sigma_m`, which the term never enters, and the field error is common to two passes of one ground track (I5).

---

Run 2026-12-12T15:04:21+00:00.  Provenance is in `manifest.json` next to this file.  Rerunning `tss study wp6_field_model_budget` from the same commit and the same configuration reproduces it.
