# wp5_route_two

WP5 P6a: route two at signal level, two passes of one ground track through the full chain

Status: **implemented**.  Work packages: WP5.  Claims: C3.  Requirements: SCI-23.

# wp5_route_two: two passes of one ground track through the full chain

6 Chapman profiles x 1 seeds; 276 passes, 0 failed; 18 workers, 5.8 min wall, 22.2 s per pass.  Drift 25 m/s.

**Diagnostic run**, not a result of the chain as it flies: the noise-free passes invert the TRUE O and X ranges of the echoes (starting priors and sample flags as the tracker left them).  Their noise-free rows are the retrieval's own error with a perfect trace; the noisy rows are the chain as it flies.

## Vertical drift error, (z2 - z1) less the truth, over dt

| Case | dt (min) | start | covered | mean | median | median abs | 95 % | 99 % | sigma_w | robust | / formula | robust / formula | / linear | pairing term | median (drift - w) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| shift | 1.0 | truth | 1.00 | -15.66 | -4.19 | 23.84 | 103.39 | 119.70 | nan | nan | nan | nan | nan | 0.00 | -4.19 |
| shift | 1.0 | tracker | 1.00 | -17.98 | -9.48 | 24.04 | 105.56 | 119.43 | nan | nan | nan | nan | nan | 0.00 | -9.48 |
| shift | 2.0 | truth | 1.00 | 1.69 | 2.00 | 16.17 | 75.15 | 110.61 | nan | nan | nan | nan | nan | 0.00 | 2.00 |
| shift | 2.0 | tracker | 1.00 | -0.63 | 0.28 | 15.49 | 75.72 | 114.37 | nan | nan | nan | nan | nan | 0.00 | 0.28 |
| shift | 4.4 | truth | 1.00 | -2.29 | -0.61 | 4.58 | 25.14 | 31.02 | nan | nan | nan | nan | nan | 0.00 | -0.61 |
| shift | 4.4 | tracker | 1.00 | -3.95 | -3.26 | 5.71 | 26.80 | 32.86 | nan | nan | nan | nan | nan | 0.00 | -3.26 |
| shift | 8.7 | truth | 1.00 | -2.45 | -1.17 | 2.72 | 20.93 | 27.78 | nan | nan | nan | nan | nan | 0.00 | -1.17 |
| shift | 8.7 | tracker | 1.00 | -3.61 | -2.74 | 4.44 | 22.24 | 30.57 | nan | nan | nan | nan | nan | 0.00 | -2.74 |
| thick | 1.0 | truth | 1.00 | 2.08 | -1.96 | 20.92 | 140.34 | 168.33 | nan | nan | nan | nan | nan | 0.00 | 329.22 |
| thick | 1.0 | tracker | 1.00 | -39.89 | -13.06 | 50.51 | 220.34 | 383.31 | nan | nan | nan | nan | nan | 0.00 | 272.65 |
| thick | 2.0 | truth | 1.00 | 15.61 | 9.35 | 14.27 | 65.85 | 95.92 | nan | nan | nan | nan | nan | 0.00 | 178.42 |
| thick | 2.0 | tracker | 1.00 | -6.35 | 6.87 | 23.05 | 108.20 | 196.60 | nan | nan | nan | nan | nan | 0.00 | 155.24 |
| thick | 4.4 | truth | 1.00 | 9.04 | 7.49 | 9.10 | 31.66 | 44.82 | nan | nan | nan | nan | nan | 0.00 | 79.65 |
| thick | 4.4 | tracker | 1.00 | -1.13 | 1.05 | 11.18 | 37.56 | 58.96 | nan | nan | nan | nan | nan | 0.00 | 71.78 |
| thick | 8.7 | truth | 1.00 | 1.68 | 1.76 | 3.13 | 8.97 | 18.97 | nan | nan | nan | nan | nan | 0.00 | 40.02 |
| thick | 8.7 | tracker | 1.00 | -3.43 | 1.00 | 5.08 | 26.07 | 42.60 | nan | nan | nan | nan | nan | 0.00 | 32.45 |
| ramp1_0km | 2.0 | truth | 1.00 | -12.52 | -1.99 | 12.40 | 85.58 | 113.73 | nan | nan | nan | nan | nan | 0.00 | -1.99 |
| ramp1_0km | 2.0 | tracker | 1.00 | -14.81 | -6.91 | 13.65 | 87.81 | 116.32 | nan | nan | nan | nan | nan | 0.00 | -6.91 |
| ramp1_16km | 1.0 | truth | 1.00 | -41.33 | -12.09 | 35.32 | 211.43 | 247.61 | nan | nan | nan | nan | nan | 4.65 | -7.44 |
| ramp1_16km | 1.0 | tracker | 1.00 | -42.27 | -16.38 | 32.41 | 204.88 | 251.28 | nan | nan | nan | nan | nan | 4.65 | -11.73 |
| ramp1_16km | 2.0 | truth | 1.00 | -16.29 | -7.43 | 14.18 | 89.45 | 120.89 | nan | nan | nan | nan | nan | 2.33 | -5.10 |
| ramp1_16km | 2.0 | tracker | 1.00 | -18.73 | -10.59 | 15.58 | 91.41 | 123.38 | nan | nan | nan | nan | nan | 2.33 | -8.26 |
| ramp1_16km | 4.4 | truth | 1.00 | -2.90 | -2.21 | 7.54 | 22.09 | 28.48 | nan | nan | nan | nan | nan | 1.06 | -1.16 |
| ramp1_16km | 4.4 | tracker | 1.00 | -4.87 | -5.71 | 8.12 | 21.38 | 31.36 | nan | nan | nan | nan | nan | 1.06 | -4.65 |
| ramp1_16km | 8.7 | truth | 1.00 | -1.13 | 0.11 | 3.16 | 23.55 | 28.73 | nan | nan | nan | nan | nan | 0.54 | 0.64 |
| ramp1_16km | 8.7 | tracker | 1.00 | -2.50 | -0.76 | 4.67 | 24.15 | 31.70 | nan | nan | nan | nan | nan | 0.54 | -0.23 |
| ramp1_32km | 2.0 | truth | 1.00 | -15.82 | -4.43 | 11.77 | 88.58 | 177.93 | nan | nan | nan | nan | nan | 4.65 | 0.23 |
| ramp1_32km | 2.0 | tracker | 1.00 | -18.54 | -9.14 | 12.35 | 89.63 | 179.86 | nan | nan | nan | nan | nan | 4.65 | -4.49 |
| ramp3_0km | 2.0 | truth | 1.00 | 2.19 | -0.18 | 17.71 | 64.23 | 79.91 | nan | nan | nan | nan | nan | 0.00 | -0.18 |
| ramp3_0km | 2.0 | tracker | 1.00 | -0.55 | -2.67 | 17.92 | 66.64 | 82.72 | nan | nan | nan | nan | nan | 0.00 | -2.67 |
| ramp3_16km | 1.0 | truth | 1.00 | -7.89 | -7.88 | 27.65 | 135.31 | 158.24 | nan | nan | nan | nan | nan | 13.98 | 6.10 |
| ramp3_16km | 1.0 | tracker | 1.00 | -10.21 | -12.57 | 29.81 | 133.91 | 160.19 | nan | nan | nan | nan | nan | 13.98 | 1.41 |
| ramp3_16km | 2.0 | truth | 1.00 | -5.69 | -1.75 | 15.22 | 63.60 | 94.51 | nan | nan | nan | nan | nan | 6.99 | 5.24 |
| ramp3_16km | 2.0 | tracker | 1.00 | -8.54 | -6.38 | 15.69 | 63.94 | 96.96 | nan | nan | nan | nan | nan | 6.99 | 0.61 |
| ramp3_16km | 4.4 | truth | 1.00 | -0.45 | -0.33 | 6.37 | 32.44 | 47.67 | nan | nan | nan | nan | nan | 3.18 | 2.85 |
| ramp3_16km | 4.4 | tracker | 1.00 | -1.52 | -2.85 | 7.93 | 31.88 | 44.10 | nan | nan | nan | nan | nan | 3.18 | 0.33 |
| ramp3_16km | 8.7 | truth | 1.00 | -0.46 | -0.02 | 3.62 | 19.80 | 25.58 | nan | nan | nan | nan | nan | 1.61 | 1.58 |
| ramp3_16km | 8.7 | tracker | 1.00 | -1.78 | -0.43 | 4.73 | 19.30 | 23.17 | nan | nan | nan | nan | nan | 1.61 | 1.17 |
| ramp3_32km | 2.0 | truth | 1.00 | 13.76 | 3.87 | 16.56 | 83.62 | 110.24 | nan | nan | nan | nan | nan | 13.98 | 17.85 |
| ramp3_32km | 2.0 | tracker | 1.00 | 10.06 | 2.00 | 17.32 | 81.66 | 104.82 | nan | nan | nan | nan | nan | 13.98 | 15.97 |

All drift figures in m/s.  The absolute columns are of the error against the truth.

## By profile

| Profile | start | covered | median | median abs | 95 % |
|---|---|---|---|---|---|
| mid_day_max | truth | 1.00 | 12.48 | 16.76 | 61.04 |
| mid_day_max | tracker | 1.00 | 11.83 | 15.52 | 58.93 |
| mid_day_min | truth | 1.00 | -2.62 | 16.77 | 26.62 |
| mid_day_min | tracker | 1.00 | -5.97 | 17.50 | 27.52 |
| mid_night_min | truth | 1.00 | 1.36 | 2.49 | 14.16 |
| mid_night_min | tracker | 1.00 | 0.15 | 4.42 | 12.28 |
| eq_evening_max | truth | 1.00 | 32.16 | 36.80 | 48.90 |
| eq_evening_max | tracker | 1.00 | 31.00 | 35.20 | 49.62 |
| high_night | truth | 1.00 | -5.00 | 5.00 | 112.45 |
| high_night | tracker | 1.00 | -18.75 | 18.75 | 116.26 |
| smoke | truth | 1.00 | 16.11 | 17.13 | 44.15 |
| smoke | tracker | 1.00 | 14.34 | 15.47 | 40.46 |

## Differential bias, noise free, true starting value (m)

| Case | dt (min) | start | mean | median | rms | max |
|---|---|---|---|---|---|---|
| shift | 1.0 | truth | 32 | 42 | 77 | 208 |
| shift | 2.0 | truth | 49 | 51 | 105 | 436 |
| shift | 4.4 | truth | 36 | 45 | 83 | 213 |
| shift | 8.7 | truth | 53 | 53 | 105 | 439 |
| thick | 1.0 | truth | 27 | 38 | 70 | 278 |
| thick | 2.0 | truth | 26 | 41 | 66 | 293 |
| thick | 4.4 | truth | 28 | 41 | 70 | 300 |
| thick | 8.7 | truth | 21 | 35 | 61 | 284 |
| ramp1_0km | 2.0 | truth | 49 | 51 | 105 | 436 |
| ramp1_16km | 1.0 | truth | 43 | 52 | 94 | 247 |
| ramp1_16km | 2.0 | truth | 50 | 61 | 106 | 485 |
| ramp1_16km | 4.4 | truth | 41 | 56 | 98 | 258 |
| ramp1_16km | 8.7 | truth | 52 | 63 | 105 | 477 |
| ramp1_32km | 2.0 | truth | 37 | 33 | 92 | 459 |
| ramp3_0km | 2.0 | truth | 49 | 51 | 105 | 436 |
| ramp3_16km | 1.0 | truth | 47 | 57 | 108 | 326 |
| ramp3_16km | 2.0 | truth | 19 | 27 | 85 | 495 |
| ramp3_16km | 4.4 | truth | 48 | 57 | 110 | 352 |
| ramp3_16km | 8.7 | truth | 15 | 26 | 81 | 488 |
| ramp3_32km | 2.0 | truth | 4 | 20 | 45 | 288 |

## Tilt at each pass (parameter level: rate noise of 10 m/s assumed)

The grade is 0.08 degrees per pass.

| Case | dt (min) | mean error (deg) | std (deg) |
|---|---|---|---|
| shift | 1.0 | 0.007 | 0.110 |
| shift | 2.0 | 0.021 | 0.091 |
| shift | 4.4 | 0.039 | 0.081 |
| shift | 8.7 | 0.006 | 0.059 |
| thick | 1.0 | -1.427 | 1.791 |
| thick | 2.0 | -0.608 | 0.652 |
| thick | 4.4 | -0.223 | 0.322 |
| thick | 8.7 | -0.136 | 0.184 |
| ramp1_0km | 2.0 | 0.013 | 0.084 |
| ramp1_16km | 1.0 | -0.011 | 0.115 |
| ramp1_16km | 2.0 | -0.002 | 0.088 |
| ramp1_16km | 4.4 | 0.033 | 0.088 |
| ramp1_16km | 8.7 | -0.017 | 0.082 |
| ramp1_32km | 2.0 | -0.016 | 0.105 |
| ramp3_0km | 2.0 | -0.039 | 0.140 |
| ramp3_16km | 1.0 | -0.140 | 0.085 |
| ramp3_16km | 2.0 | -0.107 | 0.109 |
| ramp3_16km | 4.4 | -0.001 | 0.051 |
| ramp3_16km | 8.7 | 0.022 | 0.061 |
| ramp3_32km | 2.0 | -0.125 | 0.065 |

---

Run 2026-12-29T06:07:04+00:00.  Provenance is in `manifest.json` next to this file.  Rerunning `tss study wp5_route_two` from the same commit and the same configuration reproduces it.
