# wp5_route_two

WP5 P6a: route two at signal level, two passes of one ground track through the full chain

Status: **implemented**.  Work packages: WP5.  Claims: C3.  Requirements: SCI-23.

# wp5_route_two: two passes of one ground track through the full chain

6 Chapman profiles x 1 seeds; 276 passes, 0 failed; 18 workers, 5.8 min wall, 22.1 s per pass.  Drift 25 m/s.

**Diagnostic run**, not a result of the chain as it flies: the noise-free passes invert the TRUE O and X ranges of the echoes (starting priors and sample flags as the tracker left them).  Their noise-free rows are the retrieval's own error with a perfect trace; the noisy rows are the chain as it flies.

## Vertical drift error, (z2 - z1) less the truth, over dt

| Case | dt (min) | start | covered | mean | median | median abs | 95 % | 99 % | sigma_w | robust | / formula | robust / formula | / linear | pairing term | median (drift - w) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| shift | 1.0 | truth | 1.00 | -53.14 | -21.18 | 40.08 | 323.70 | 414.06 | nan | nan | nan | nan | nan | 0.00 | -21.18 |
| shift | 1.0 | tracker | 1.00 | -55.48 | -21.62 | 41.05 | 328.41 | 416.00 | nan | nan | nan | nan | nan | 0.00 | -21.62 |
| shift | 2.0 | truth | 1.00 | -26.87 | -17.35 | 24.33 | 106.70 | 174.20 | nan | nan | nan | nan | nan | 0.00 | -17.35 |
| shift | 2.0 | tracker | 1.00 | -29.39 | -19.28 | 25.83 | 106.70 | 180.93 | nan | nan | nan | nan | nan | 0.00 | -19.28 |
| shift | 4.4 | truth | 1.00 | -9.35 | -3.92 | 13.87 | 48.24 | 74.45 | nan | nan | nan | nan | nan | 0.00 | -3.92 |
| shift | 4.4 | tracker | 1.00 | -11.07 | -7.63 | 14.70 | 51.64 | 78.83 | nan | nan | nan | nan | nan | 0.00 | -7.63 |
| shift | 8.7 | truth | 1.00 | -5.13 | -0.90 | 3.46 | 38.48 | 42.51 | nan | nan | nan | nan | nan | 0.00 | -0.90 |
| shift | 8.7 | tracker | 1.00 | -6.42 | -3.42 | 4.84 | 41.66 | 44.48 | nan | nan | nan | nan | nan | 0.00 | -3.42 |
| thick | 1.0 | truth | 1.00 | -37.49 | -17.76 | 57.26 | 231.04 | 371.38 | nan | nan | nan | nan | nan | 0.00 | 290.43 |
| thick | 1.0 | tracker | 1.00 | -79.91 | -35.58 | 80.88 | 369.25 | 498.90 | nan | nan | nan | nan | nan | 0.00 | 255.32 |
| thick | 2.0 | truth | 1.00 | 2.34 | 3.36 | 19.39 | 66.25 | 107.77 | nan | nan | nan | nan | nan | 0.00 | 172.85 |
| thick | 2.0 | tracker | 1.00 | -19.87 | -0.37 | 32.12 | 136.31 | 196.21 | nan | nan | nan | nan | nan | 0.00 | 141.43 |
| thick | 4.4 | truth | 1.00 | -6.75 | 0.12 | 10.36 | 90.58 | 95.77 | nan | nan | nan | nan | nan | 0.00 | 81.25 |
| thick | 4.4 | tracker | 1.00 | -17.25 | -1.09 | 18.90 | 115.99 | 119.01 | nan | nan | nan | nan | nan | 0.00 | 62.41 |
| thick | 8.7 | truth | 1.00 | -5.22 | -0.08 | 6.14 | 30.05 | 56.78 | nan | nan | nan | nan | nan | 0.00 | 34.96 |
| thick | 8.7 | tracker | 1.00 | -10.42 | -2.25 | 8.10 | 44.67 | 71.97 | nan | nan | nan | nan | nan | 0.00 | 27.21 |
| ramp1_0km | 2.0 | truth | 1.00 | -14.97 | -1.29 | 24.14 | 139.26 | 158.68 | nan | nan | nan | nan | nan | 0.00 | -1.29 |
| ramp1_0km | 2.0 | tracker | 1.00 | -17.46 | -6.12 | 24.02 | 142.90 | 161.28 | nan | nan | nan | nan | nan | 0.00 | -6.12 |
| ramp1_16km | 1.0 | truth | 1.00 | -61.31 | -45.98 | 49.24 | 220.97 | 286.66 | nan | nan | nan | nan | nan | 4.65 | -41.32 |
| ramp1_16km | 1.0 | tracker | 1.00 | -63.93 | -47.18 | 50.48 | 224.70 | 288.53 | nan | nan | nan | nan | nan | 4.65 | -42.52 |
| ramp1_16km | 2.0 | truth | 1.00 | -15.89 | -14.09 | 22.17 | 85.99 | 127.33 | nan | nan | nan | nan | nan | 2.33 | -11.76 |
| ramp1_16km | 2.0 | tracker | 1.00 | -18.46 | -17.73 | 21.83 | 89.77 | 134.90 | nan | nan | nan | nan | nan | 2.33 | -15.40 |
| ramp1_16km | 4.4 | truth | 1.00 | -5.58 | 0.32 | 8.87 | 50.95 | 67.38 | nan | nan | nan | nan | nan | 1.06 | 1.38 |
| ramp1_16km | 4.4 | tracker | 1.00 | -7.34 | -2.67 | 10.23 | 51.96 | 66.48 | nan | nan | nan | nan | nan | 1.06 | -1.61 |
| ramp1_16km | 8.7 | truth | 1.00 | -5.67 | -3.84 | 6.38 | 30.26 | 47.18 | nan | nan | nan | nan | nan | 0.54 | -3.31 |
| ramp1_16km | 8.7 | tracker | 1.00 | -7.18 | -6.16 | 7.01 | 31.02 | 50.86 | nan | nan | nan | nan | nan | 0.54 | -5.62 |
| ramp1_32km | 2.0 | truth | 1.00 | -22.98 | -11.22 | 24.83 | 93.86 | 126.87 | nan | nan | nan | nan | nan | 4.65 | -6.57 |
| ramp1_32km | 2.0 | tracker | 1.00 | -25.85 | -14.37 | 25.47 | 98.82 | 135.01 | nan | nan | nan | nan | nan | 4.65 | -9.71 |
| ramp3_0km | 2.0 | truth | 1.00 | -16.47 | -3.24 | 17.43 | 149.92 | 194.25 | nan | nan | nan | nan | nan | 0.00 | -3.24 |
| ramp3_0km | 2.0 | tracker | 1.00 | -19.27 | -7.95 | 18.15 | 153.18 | 200.47 | nan | nan | nan | nan | nan | 0.00 | -7.95 |
| ramp3_16km | 1.0 | truth | 1.00 | -78.10 | -67.04 | 76.68 | 315.14 | 448.00 | nan | nan | nan | nan | nan | 13.98 | -53.06 |
| ramp3_16km | 1.0 | tracker | 1.00 | -80.67 | -68.16 | 78.23 | 320.70 | 452.46 | nan | nan | nan | nan | nan | 13.98 | -54.19 |
| ramp3_16km | 2.0 | truth | 1.00 | -5.33 | 1.10 | 23.93 | 150.74 | 197.89 | nan | nan | nan | nan | nan | 6.99 | 8.09 |
| ramp3_16km | 2.0 | tracker | 1.00 | -8.34 | -3.16 | 25.07 | 153.09 | 204.78 | nan | nan | nan | nan | nan | 6.99 | 3.83 |
| ramp3_16km | 4.4 | truth | 1.00 | -5.98 | -2.30 | 4.60 | 28.44 | 40.72 | nan | nan | nan | nan | nan | 3.18 | 0.87 |
| ramp3_16km | 4.4 | tracker | 1.00 | -7.23 | -5.37 | 6.65 | 29.26 | 45.86 | nan | nan | nan | nan | nan | 3.18 | -2.20 |
| ramp3_16km | 8.7 | truth | 1.00 | -5.42 | -3.43 | 4.67 | 35.42 | 46.89 | nan | nan | nan | nan | nan | 1.61 | -1.82 |
| ramp3_16km | 8.7 | tracker | 1.00 | -6.93 | -4.83 | 5.70 | 38.08 | 50.55 | nan | nan | nan | nan | nan | 1.61 | -3.23 |
| ramp3_32km | 2.0 | truth | 1.00 | -16.54 | -21.24 | 38.98 | 101.66 | 142.25 | nan | nan | nan | nan | nan | 13.98 | -7.27 |
| ramp3_32km | 2.0 | tracker | 1.00 | -20.29 | -22.94 | 39.11 | 102.59 | 151.19 | nan | nan | nan | nan | nan | 13.98 | -8.97 |

All drift figures in m/s.  The absolute columns are of the error against the truth.

## By profile

| Profile | start | covered | median | median abs | 95 % |
|---|---|---|---|---|---|
| mid_day_max | truth | 1.00 | 0.26 | 10.32 | 59.78 |
| mid_day_max | tracker | 1.00 | -0.40 | 12.69 | 58.01 |
| mid_day_min | truth | 1.00 | -30.25 | 30.25 | 60.49 |
| mid_day_min | tracker | 1.00 | -31.81 | 31.81 | 61.31 |
| mid_night_min | truth | 1.00 | -24.91 | 24.91 | 57.81 |
| mid_night_min | tracker | 1.00 | -26.30 | 26.30 | 59.13 |
| eq_evening_max | truth | 1.00 | 9.06 | 17.76 | 49.06 |
| eq_evening_max | tracker | 1.00 | 7.42 | 16.31 | 52.26 |
| high_night | truth | 1.00 | -90.92 | 90.92 | 180.17 |
| high_night | tracker | 1.00 | -97.30 | 97.30 | 187.23 |
| smoke | truth | 1.00 | -31.01 | 31.01 | 67.57 |
| smoke | tracker | 1.00 | -32.18 | 32.18 | 69.70 |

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
| shift | 1.0 | 0.018 | 0.108 |
| shift | 2.0 | 0.008 | 0.087 |
| shift | 4.4 | 0.043 | 0.079 |
| shift | 8.7 | 0.010 | 0.059 |
| thick | 1.0 | -1.096 | 1.613 |
| thick | 2.0 | -0.725 | 0.692 |
| thick | 4.4 | -0.302 | 0.399 |
| thick | 8.7 | -0.155 | 0.238 |
| ramp1_0km | 2.0 | 0.016 | 0.080 |
| ramp1_16km | 1.0 | 0.006 | 0.119 |
| ramp1_16km | 2.0 | -0.001 | 0.072 |
| ramp1_16km | 4.4 | 0.039 | 0.083 |
| ramp1_16km | 8.7 | -0.012 | 0.080 |
| ramp1_32km | 2.0 | -0.028 | 0.145 |
| ramp3_0km | 2.0 | 0.003 | 0.097 |
| ramp3_16km | 1.0 | -0.085 | 0.126 |
| ramp3_16km | 2.0 | -0.089 | 0.083 |
| ramp3_16km | 4.4 | -0.003 | 0.046 |
| ramp3_16km | 8.7 | 0.026 | 0.061 |
| ramp3_32km | 2.0 | -0.122 | 0.062 |

---

Run 2026-12-29T06:12:55+00:00.  Provenance is in `manifest.json` next to this file.  Rerunning `tss study wp5_route_two` from the same commit and the same configuration reproduces it.
