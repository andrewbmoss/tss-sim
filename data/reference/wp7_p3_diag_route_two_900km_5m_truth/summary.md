# wp5_route_two

WP5 P6a: route two at signal level, two passes of one ground track through the full chain

Status: **implemented**.  Work packages: WP5.  Claims: C3.  Requirements: SCI-23.

# wp5_route_two: two passes of one ground track through the full chain

6 Chapman profiles x 1 seeds; 276 passes, 0 failed; 18 workers, 5.7 min wall, 21.7 s per pass.  Drift 25 m/s.

**Diagnostic run**, not a result of the chain as it flies: the noise-free passes invert the TRUE O and X ranges of the echoes (starting priors and sample flags as the tracker left them).  Their noise-free rows are the retrieval's own error with a perfect trace; the noisy rows are the chain as it flies.

## Vertical drift error, (z2 - z1) less the truth, over dt

| Case | dt (min) | start | covered | mean | median | median abs | 95 % | 99 % | sigma_w | robust | / formula | robust / formula | / linear | pairing term | median (drift - w) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| shift | 1.0 | truth | 0.97 | 13.63 | 5.27 | 22.96 | 112.96 | 148.24 | nan | nan | nan | nan | nan | 0.00 | 5.27 |
| shift | 1.0 | tracker | 0.92 | -23.59 | -10.25 | 28.69 | 164.93 | 523.51 | nan | nan | nan | nan | nan | 0.00 | -10.25 |
| shift | 2.0 | truth | 1.00 | 22.39 | 8.31 | 10.25 | 142.53 | 164.87 | nan | nan | nan | nan | nan | 0.00 | 8.31 |
| shift | 2.0 | tracker | 0.95 | -53.62 | 1.03 | 16.91 | 428.59 | 1067.94 | nan | nan | nan | nan | nan | 0.00 | 1.03 |
| shift | 4.4 | truth | 1.00 | 6.71 | 1.55 | 6.41 | 36.98 | 58.52 | nan | nan | nan | nan | nan | 0.00 | 1.55 |
| shift | 4.4 | tracker | 0.95 | -27.23 | -1.14 | 13.70 | 171.36 | 473.70 | nan | nan | nan | nan | nan | 0.00 | -1.14 |
| shift | 8.7 | truth | 1.00 | 0.73 | 0.79 | 2.85 | 13.28 | 21.29 | nan | nan | nan | nan | nan | 0.00 | 0.79 |
| shift | 8.7 | tracker | 0.95 | -5.41 | 0.30 | 4.83 | 28.59 | 70.39 | nan | nan | nan | nan | nan | 0.00 | 0.30 |
| thick | 1.0 | truth | 0.99 | -18.61 | 7.65 | 21.59 | 157.44 | 957.50 | nan | nan | nan | nan | nan | 0.00 | 313.07 |
| thick | 1.0 | tracker | 0.94 | -387.68 | 0.44 | 38.12 | 2628.69 | 4233.52 | nan | nan | nan | nan | nan | 0.00 | 272.53 |
| thick | 2.0 | truth | 1.00 | -0.57 | 13.11 | 17.06 | 80.43 | 478.45 | nan | nan | nan | nan | nan | 0.00 | 164.80 |
| thick | 2.0 | tracker | 0.95 | -183.89 | 5.63 | 33.65 | 1285.92 | 2081.02 | nan | nan | nan | nan | nan | 0.00 | 143.84 |
| thick | 4.4 | truth | 1.00 | 4.99 | 5.99 | 9.45 | 56.19 | 163.73 | nan | nan | nan | nan | nan | 0.00 | 80.66 |
| thick | 4.4 | tracker | 0.95 | -82.35 | -0.13 | 17.14 | 596.48 | 966.35 | nan | nan | nan | nan | nan | 0.00 | 63.14 |
| thick | 8.7 | truth | 0.99 | -1.21 | 2.35 | 3.64 | 25.90 | 111.74 | nan | nan | nan | nan | nan | 0.00 | 38.28 |
| thick | 8.7 | tracker | 0.94 | -51.11 | 1.62 | 6.16 | 324.59 | 497.56 | nan | nan | nan | nan | nan | 0.00 | 33.97 |
| ramp1_0km | 2.0 | truth | 1.00 | 50.14 | 13.37 | 16.83 | 182.38 | 329.89 | nan | nan | nan | nan | nan | 0.00 | 13.37 |
| ramp1_0km | 2.0 | tracker | 0.95 | 53.11 | 14.34 | 21.72 | 192.01 | 345.01 | nan | nan | nan | nan | nan | 0.00 | 14.34 |
| ramp1_16km | 1.0 | truth | 1.00 | 200.55 | 12.56 | 57.41 | 1605.30 | 2375.03 | nan | nan | nan | nan | nan | 4.65 | 17.22 |
| ramp1_16km | 1.0 | tracker | 0.95 | 96.02 | 60.19 | 186.42 | 2537.15 | 3679.59 | nan | nan | nan | nan | nan | 4.65 | 64.85 |
| ramp1_16km | 2.0 | truth | 1.00 | 5.73 | 9.68 | 16.21 | 156.64 | 461.05 | nan | nan | nan | nan | nan | 2.33 | 12.00 |
| ramp1_16km | 2.0 | tracker | 0.95 | -92.99 | 8.58 | 25.57 | 1061.79 | 1741.52 | nan | nan | nan | nan | nan | 2.33 | 10.91 |
| ramp1_16km | 4.4 | truth | 0.97 | 0.99 | 0.20 | 5.78 | 30.04 | 39.76 | nan | nan | nan | nan | nan | 1.06 | 1.26 |
| ramp1_16km | 4.4 | tracker | 0.93 | 11.50 | -0.54 | 10.23 | 59.89 | 181.62 | nan | nan | nan | nan | nan | 1.06 | 0.52 |
| ramp1_16km | 8.7 | truth | 1.00 | -2.26 | 0.74 | 2.39 | 17.42 | 111.30 | nan | nan | nan | nan | nan | 0.54 | 1.27 |
| ramp1_16km | 8.7 | tracker | 0.95 | -19.33 | 0.86 | 4.35 | 310.67 | 470.08 | nan | nan | nan | nan | nan | 0.54 | 1.40 |
| ramp1_32km | 2.0 | truth | 1.00 | -5.17 | -1.33 | 8.71 | 51.43 | 99.11 | nan | nan | nan | nan | nan | 4.65 | 3.33 |
| ramp1_32km | 2.0 | tracker | 0.95 | 14.77 | -4.62 | 17.68 | 139.41 | 343.61 | nan | nan | nan | nan | nan | 4.65 | 0.03 |
| ramp3_0km | 2.0 | truth | 1.00 | 34.95 | 1.52 | 18.83 | 245.06 | 460.74 | nan | nan | nan | nan | nan | 0.00 | 1.52 |
| ramp3_0km | 2.0 | tracker | 0.95 | 138.04 | 9.23 | 23.75 | 928.19 | 1533.30 | nan | nan | nan | nan | nan | 0.00 | 9.23 |
| ramp3_16km | 1.0 | truth | 1.00 | 13.18 | -4.12 | 32.30 | 161.57 | 889.67 | nan | nan | nan | nan | nan | 13.98 | 9.86 |
| ramp3_16km | 1.0 | tracker | 0.95 | 219.88 | -5.17 | 41.33 | 1833.25 | 3088.05 | nan | nan | nan | nan | nan | 13.98 | 8.81 |
| ramp3_16km | 2.0 | truth | 1.00 | 9.47 | -4.18 | 13.56 | 64.49 | 436.94 | nan | nan | nan | nan | nan | 6.99 | 2.81 |
| ramp3_16km | 2.0 | tracker | 0.95 | 118.82 | 1.76 | 15.43 | 910.48 | 1529.37 | nan | nan | nan | nan | nan | 6.99 | 8.75 |
| ramp3_16km | 4.4 | truth | 1.00 | 99.42 | 2.85 | 14.53 | 733.12 | 926.52 | nan | nan | nan | nan | nan | 3.18 | 6.02 |
| ramp3_16km | 4.4 | tracker | 0.95 | 47.16 | 0.73 | 19.22 | 501.72 | 842.31 | nan | nan | nan | nan | nan | 3.18 | 3.91 |
| ramp3_16km | 8.7 | truth | 1.00 | -2.11 | -1.32 | 3.57 | 18.81 | 32.22 | nan | nan | nan | nan | nan | 1.61 | 0.28 |
| ramp3_16km | 8.7 | tracker | 0.99 | -32.86 | -4.93 | 8.04 | 154.75 | 265.75 | nan | nan | nan | nan | nan | 1.61 | -3.32 |
| ramp3_32km | 2.0 | truth | 1.00 | -6.97 | -1.07 | 17.06 | 84.47 | 98.27 | nan | nan | nan | nan | nan | 13.98 | 12.91 |
| ramp3_32km | 2.0 | tracker | 0.97 | 13.27 | 1.82 | 20.45 | 177.37 | 349.23 | nan | nan | nan | nan | nan | 13.98 | 15.79 |

All drift figures in m/s.  The absolute columns are of the error against the truth.

## By profile

| Profile | start | covered | median | median abs | 95 % |
|---|---|---|---|---|---|
| mid_day_max | truth | 1.00 | 5.26 | 5.26 | 31.33 |
| mid_day_max | tracker | 1.00 | 4.23 | 5.25 | 30.42 |
| mid_day_min | truth | 1.00 | 24.52 | 26.31 | 38.15 |
| mid_day_min | tracker | 0.96 | -278.27 | 278.27 | 1133.31 |
| mid_night_min | truth | 1.00 | -8.40 | 9.47 | 22.80 |
| mid_night_min | tracker | 1.00 | -11.33 | 11.33 | 26.62 |
| eq_evening_max | truth | 1.00 | 111.83 | 111.83 | 160.40 |
| eq_evening_max | tracker | 1.00 | 109.40 | 109.40 | 158.46 |
| high_night | truth | 1.00 | 0.12 | 1.22 | 7.56 |
| high_night | tracker | 0.72 | -12.63 | 12.63 | 19.84 |
| smoke | truth | 1.00 | 17.14 | 17.14 | 35.06 |
| smoke | tracker | 1.00 | 16.10 | 16.10 | 30.09 |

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
| shift | 1.0 | -0.065 | 0.110 |
| shift | 2.0 | -0.015 | 0.087 |
| shift | 4.4 | 0.023 | 0.077 |
| shift | 8.7 | -0.006 | 0.064 |
| thick | 1.0 | -0.396 | 1.231 |
| thick | 2.0 | -0.255 | 0.896 |
| thick | 4.4 | -0.080 | 0.264 |
| thick | 8.7 | -0.004 | 0.170 |
| ramp1_0km | 2.0 | -0.031 | 0.082 |
| ramp1_16km | 1.0 | -0.760 | 1.662 |
| ramp1_16km | 2.0 | -0.030 | 0.075 |
| ramp1_16km | 4.4 | 0.022 | 0.086 |
| ramp1_16km | 8.7 | -0.022 | 0.081 |
| ramp1_32km | 2.0 | -0.030 | 0.104 |
| ramp3_0km | 2.0 | -0.023 | 0.111 |
| ramp3_16km | 1.0 | -0.120 | 0.105 |
| ramp3_16km | 2.0 | -0.089 | 0.096 |
| ramp3_16km | 4.4 | -0.019 | 0.050 |
| ramp3_16km | 8.7 | 0.019 | 0.060 |
| ramp3_32km | 2.0 | -0.130 | 0.058 |

---

Run 2026-12-29T06:01:12+00:00.  Provenance is in `manifest.json` next to this file.  Rerunning `tss study wp5_route_two` from the same commit and the same configuration reproduces it.
