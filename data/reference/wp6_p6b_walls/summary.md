# wp5_route_two_walls

WP5 P6c: the entry edge of a depletion from the sweep sequence, and the drift from two passes

Status: **implemented**.  Work packages: WP5.  Claims: C3.  Requirements: SCI-23.

# wp5_route_two_walls: the entry edge of a depletion from two passes

7704 ionograms on 18 workers, 161.7 min wall, 21.4 CPU-s each.  Sweep 4.26 s, 32.0 km apart.

The verdict rests on the screen on the tracker's trace (`trace`, the default) with the `change`
rule, on the 120 cases of `eq_evening_max`.  The pool of the six profiles
(40 cases each) is beside it.  `second` is the improved case: the second reading is a small
network trained on simulated cases of the same kind, and its result on other ionospheres or recorded
data is not shown.  Each window holds the true edge: finding the depletion along the track is not scored,
only placing its edge.  `blind` takes the middle of the window whatever the flags say.

For a rigid depletion the drift speed does not enter, so the drift errors below hold at 75, 150 and
250 m/s alike.

## Headline: eq_evening_max

Share of sweeps flagged, by place (0 is the sweep at the edge).

| setting | -6 | -5 | -4 | -3 | -2 | -1 | +0 | +1 | +2 | +3 | +4 | +5 | +6 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| sweeps counted | 38 | 110 | 159 | 189 | 240 | 240 | 240 | 240 | 240 | 202 | 130 | 81 | 51 |
| trace | 0.05 | 0.03 | 0.08 | 0.04 | 0.01 | 0.12 | 0.66 | 0.85 | 0.84 | 0.87 | 0.81 | 0.88 | 0.92 |
| second | 0.05 | 0.04 | 0.06 | 0.02 | 0.04 | 0.17 | 0.81 | 0.94 | 0.94 | 0.95 | 0.90 | 0.96 | 0.98 |

Edge error of one pass, km.

| setting | rule | passes | found | bias | std | robust | 95th |
|---|---|---|---|---|---|---|---|
| trace | first | 240 | 0.95 | -25.2 | 47.4 | 21.5 | 137.2 |
| trace | two | 240 | 0.89 | -6.6 | 32.3 | 20.0 | 54.6 |
| trace | change | 240 | 0.90 | -6.4 | 28.7 | 20.7 | 48.9 |
| trace | blind | 240 | 1.00 | -2.7 | 46.2 | 49.8 | 76.6 |
| second | first | 240 | 0.99 | -28.4 | 41.5 | 18.0 | 134.1 |
| second | two | 240 | 0.96 | -14.8 | 30.0 | 15.4 | 47.4 |
| second | change | 240 | 0.97 | -16.0 | 22.3 | 16.1 | 49.0 |

Drift error of a pair, m/s.

| setting | rule | case | dt (min) | pairs | both found | std | 68th | 95th | within 50 of all | within 25 |
|---|---|---|---|---|---|---|---|---|---|---|
| trace | first | rigid | 4.4 | 120 | 0.92 | 213 | 87 | 503 | 0.39 | 0.24 |
| trace | first | rigid | 8.7 | 120 | 0.92 | 108 | 44 | 254 | 0.65 | 0.38 |
| trace | first | rigid | 10 | 120 | 0.92 | 94 | 38 | 221 | 0.68 | 0.46 |
| trace | first | width 10 % | 4.4 | 36 | 0.92 | 314 | 256 | 659 | 0.17 | 0.08 |
| trace | first | width 10 % | 8.7 | 36 | 0.92 | 159 | 129 | 333 | 0.42 | 0.17 |
| trace | first | width 10 % | 10 | 36 | 0.92 | 138 | 112 | 290 | 0.47 | 0.31 |
| trace | first | width 20 % | 4.4 | 36 | 0.89 | 175 | 193 | 283 | 0.14 | 0.03 |
| trace | first | width 20 % | 8.7 | 36 | 0.89 | 88 | 98 | 143 | 0.36 | 0.14 |
| trace | first | width 20 % | 10 | 36 | 0.89 | 77 | 85 | 125 | 0.39 | 0.17 |
| trace | two | rigid | 4.4 | 120 | 0.87 | 149 | 81 | 340 | 0.39 | 0.23 |
| trace | two | rigid | 8.7 | 120 | 0.87 | 75 | 41 | 172 | 0.67 | 0.38 |
| trace | two | rigid | 10 | 120 | 0.87 | 65 | 36 | 150 | 0.71 | 0.46 |
| trace | two | width 10 % | 4.4 | 36 | 0.81 | 130 | 112 | 282 | 0.22 | 0.11 |
| trace | two | width 10 % | 8.7 | 36 | 0.81 | 66 | 57 | 143 | 0.47 | 0.22 |
| trace | two | width 10 % | 10 | 36 | 0.81 | 57 | 49 | 124 | 0.58 | 0.36 |
| trace | two | width 20 % | 4.4 | 36 | 0.86 | 172 | 191 | 288 | 0.14 | 0.03 |
| trace | two | width 20 % | 8.7 | 36 | 0.86 | 87 | 97 | 145 | 0.36 | 0.14 |
| trace | two | width 20 % | 10 | 36 | 0.86 | 76 | 84 | 127 | 0.39 | 0.14 |
| trace | change | rigid | 4.4 | 120 | 0.88 | 127 | 80 | 259 | 0.39 | 0.23 |
| trace | change | rigid | 8.7 | 120 | 0.88 | 64 | 41 | 131 | 0.68 | 0.38 |
| trace | change | rigid | 10 | 120 | 0.88 | 56 | 35 | 114 | 0.72 | 0.46 |
| trace | change | width 10 % | 4.4 | 36 | 0.83 | 116 | 123 | 222 | 0.22 | 0.11 |
| trace | change | width 10 % | 8.7 | 36 | 0.83 | 59 | 62 | 112 | 0.44 | 0.22 |
| trace | change | width 10 % | 10 | 36 | 0.83 | 51 | 54 | 97 | 0.56 | 0.36 |
| trace | change | width 20 % | 4.4 | 36 | 0.86 | 163 | 191 | 280 | 0.14 | 0.03 |
| trace | change | width 20 % | 8.7 | 36 | 0.86 | 83 | 97 | 141 | 0.36 | 0.14 |
| trace | change | width 20 % | 10 | 36 | 0.86 | 72 | 84 | 123 | 0.39 | 0.14 |
| trace | blind | rigid | 4.4 | 120 | 1.00 | 260 | 295 | 446 | 0.15 | 0.07 |
| trace | blind | rigid | 8.7 | 120 | 1.00 | 132 | 149 | 226 | 0.23 | 0.15 |
| trace | blind | rigid | 10 | 120 | 1.00 | 115 | 130 | 196 | 0.24 | 0.16 |
| trace | blind | width 10 % | 4.4 | 36 | 1.00 | 255 | 287 | 411 | 0.11 | 0.06 |
| trace | blind | width 10 % | 8.7 | 36 | 1.00 | 129 | 145 | 208 | 0.17 | 0.11 |
| trace | blind | width 10 % | 10 | 36 | 1.00 | 112 | 126 | 181 | 0.17 | 0.11 |
| trace | blind | width 20 % | 4.4 | 36 | 1.00 | 285 | 321 | 460 | 0.14 | 0.06 |
| trace | blind | width 20 % | 8.7 | 36 | 1.00 | 144 | 162 | 233 | 0.28 | 0.14 |
| trace | blind | width 20 % | 10 | 36 | 1.00 | 125 | 141 | 202 | 0.31 | 0.14 |
| second | first | rigid | 4.4 | 120 | 0.97 | 203 | 95 | 513 | 0.39 | 0.20 |
| second | first | rigid | 8.7 | 120 | 0.97 | 103 | 48 | 259 | 0.70 | 0.39 |
| second | first | rigid | 10 | 120 | 0.97 | 89 | 42 | 226 | 0.72 | 0.42 |
| second | first | width 10 % | 4.4 | 36 | 1.00 | 207 | 100 | 524 | 0.28 | 0.14 |
| second | first | width 10 % | 8.7 | 36 | 1.00 | 105 | 51 | 265 | 0.64 | 0.28 |
| second | first | width 10 % | 10 | 36 | 1.00 | 91 | 44 | 230 | 0.69 | 0.39 |
| second | first | width 20 % | 4.4 | 36 | 0.97 | 209 | 197 | 439 | 0.14 | 0.08 |
| second | first | width 20 % | 8.7 | 36 | 0.97 | 106 | 100 | 222 | 0.33 | 0.14 |
| second | first | width 20 % | 10 | 36 | 0.97 | 92 | 87 | 193 | 0.33 | 0.14 |
| second | two | rigid | 4.4 | 120 | 0.94 | 132 | 72 | 260 | 0.49 | 0.25 |
| second | two | rigid | 8.7 | 120 | 0.94 | 67 | 37 | 131 | 0.80 | 0.48 |
| second | two | rigid | 10 | 120 | 0.94 | 58 | 32 | 114 | 0.82 | 0.53 |
| second | two | width 10 % | 4.4 | 36 | 0.94 | 149 | 90 | 172 | 0.28 | 0.14 |
| second | two | width 10 % | 8.7 | 36 | 0.94 | 75 | 45 | 87 | 0.67 | 0.28 |
| second | two | width 10 % | 10 | 36 | 0.94 | 66 | 39 | 76 | 0.72 | 0.39 |
| second | two | width 20 % | 4.4 | 36 | 0.89 | 150 | 191 | 214 | 0.14 | 0.08 |
| second | two | width 20 % | 8.7 | 36 | 0.89 | 76 | 97 | 108 | 0.36 | 0.14 |
| second | two | width 20 % | 10 | 36 | 0.89 | 66 | 84 | 94 | 0.36 | 0.14 |
| second | change | rigid | 4.4 | 120 | 0.95 | 98 | 78 | 197 | 0.46 | 0.23 |
| second | change | rigid | 8.7 | 120 | 0.95 | 50 | 40 | 100 | 0.78 | 0.45 |
| second | change | rigid | 10 | 120 | 0.95 | 43 | 34 | 87 | 0.80 | 0.50 |
| second | change | width 10 % | 4.4 | 36 | 0.97 | 103 | 100 | 197 | 0.28 | 0.11 |
| second | change | width 10 % | 8.7 | 36 | 0.97 | 52 | 51 | 99 | 0.64 | 0.28 |
| second | change | width 10 % | 10 | 36 | 0.97 | 45 | 44 | 86 | 0.69 | 0.39 |
| second | change | width 20 % | 4.4 | 36 | 0.94 | 157 | 192 | 244 | 0.19 | 0.08 |
| second | change | width 20 % | 8.7 | 36 | 0.94 | 79 | 97 | 123 | 0.39 | 0.19 |
| second | change | width 20 % | 10 | 36 | 0.94 | 69 | 85 | 107 | 0.39 | 0.19 |

## The six profiles pooled

Share of sweeps flagged, by place (0 is the sweep at the edge).

| setting | -6 | -5 | -4 | -3 | -2 | -1 | +0 | +1 | +2 | +3 | +4 | +5 | +6 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| sweeps counted | 103 | 218 | 306 | 388 | 480 | 480 | 480 | 480 | 480 | 377 | 262 | 174 | 92 |
| trace | 0.15 | 0.12 | 0.13 | 0.15 | 0.13 | 0.17 | 0.70 | 0.79 | 0.79 | 0.79 | 0.80 | 0.77 | 0.85 |
| second | 0.06 | 0.03 | 0.04 | 0.05 | 0.04 | 0.10 | 0.74 | 0.88 | 0.88 | 0.89 | 0.90 | 0.90 | 0.87 |

Edge error of one pass, km.

| setting | rule | passes | found | bias | std | robust | 95th |
|---|---|---|---|---|---|---|---|
| trace | first | 480 | 0.92 | -45.3 | 62.8 | 29.8 | 184.7 |
| trace | two | 480 | 0.85 | -19.9 | 55.2 | 20.7 | 145.8 |
| trace | change | 480 | 0.87 | -20.7 | 53.0 | 22.4 | 138.5 |
| trace | blind | 480 | 1.00 | -3.8 | 47.2 | 60.6 | 76.8 |
| second | first | 480 | 0.97 | -22.7 | 46.3 | 19.4 | 130.6 |
| second | two | 480 | 0.91 | -9.2 | 29.3 | 16.8 | 56.7 |
| second | change | 480 | 0.94 | -9.7 | 29.4 | 17.7 | 58.0 |

Drift error of a pair, m/s.

| setting | rule | case | dt (min) | pairs | both found | std | 68th | 95th | within 50 of all | within 25 |
|---|---|---|---|---|---|---|---|---|---|---|
| trace | first | rigid | 4.4 | 240 | 0.89 | 258 | 192 | 575 | 0.31 | 0.15 |
| trace | first | rigid | 8.7 | 240 | 0.89 | 130 | 97 | 291 | 0.47 | 0.31 |
| trace | first | rigid | 10 | 240 | 0.89 | 113 | 85 | 253 | 0.52 | 0.35 |
| trace | first | width 10 % | 4.4 | 72 | 0.86 | 281 | 254 | 637 | 0.19 | 0.06 |
| trace | first | width 10 % | 8.7 | 72 | 0.86 | 142 | 128 | 322 | 0.33 | 0.19 |
| trace | first | width 10 % | 10 | 72 | 0.86 | 124 | 112 | 280 | 0.38 | 0.22 |
| trace | first | width 20 % | 4.4 | 72 | 0.88 | 280 | 214 | 594 | 0.04 | 0.03 |
| trace | first | width 20 % | 8.7 | 72 | 0.88 | 141 | 108 | 300 | 0.12 | 0.04 |
| trace | first | width 20 % | 10 | 72 | 0.88 | 123 | 94 | 261 | 0.17 | 0.06 |
| trace | two | rigid | 4.4 | 240 | 0.81 | 205 | 116 | 462 | 0.33 | 0.15 |
| trace | two | rigid | 8.7 | 240 | 0.81 | 104 | 59 | 233 | 0.52 | 0.33 |
| trace | two | rigid | 10 | 240 | 0.81 | 90 | 51 | 203 | 0.54 | 0.38 |
| trace | two | width 10 % | 4.4 | 72 | 0.81 | 229 | 130 | 527 | 0.24 | 0.06 |
| trace | two | width 10 % | 8.7 | 72 | 0.81 | 116 | 66 | 267 | 0.46 | 0.24 |
| trace | two | width 10 % | 10 | 72 | 0.81 | 101 | 57 | 232 | 0.50 | 0.28 |
| trace | two | width 20 % | 4.4 | 72 | 0.82 | 227 | 202 | 486 | 0.04 | 0.03 |
| trace | two | width 20 % | 8.7 | 72 | 0.82 | 115 | 102 | 246 | 0.18 | 0.04 |
| trace | two | width 20 % | 10 | 72 | 0.82 | 100 | 89 | 214 | 0.19 | 0.06 |
| trace | change | rigid | 4.4 | 240 | 0.84 | 175 | 114 | 431 | 0.34 | 0.17 |
| trace | change | rigid | 8.7 | 240 | 0.84 | 88 | 58 | 218 | 0.55 | 0.33 |
| trace | change | rigid | 10 | 240 | 0.84 | 77 | 50 | 190 | 0.57 | 0.38 |
| trace | change | width 10 % | 4.4 | 72 | 0.82 | 163 | 152 | 377 | 0.24 | 0.07 |
| trace | change | width 10 % | 8.7 | 72 | 0.82 | 83 | 77 | 190 | 0.44 | 0.24 |
| trace | change | width 10 % | 10 | 72 | 0.82 | 72 | 67 | 166 | 0.49 | 0.26 |
| trace | change | width 20 % | 4.4 | 72 | 0.83 | 227 | 205 | 401 | 0.04 | 0.04 |
| trace | change | width 20 % | 8.7 | 72 | 0.83 | 115 | 104 | 203 | 0.17 | 0.04 |
| trace | change | width 20 % | 10 | 72 | 0.83 | 100 | 90 | 176 | 0.18 | 0.06 |
| trace | blind | rigid | 4.4 | 240 | 1.00 | 246 | 265 | 455 | 0.13 | 0.06 |
| trace | blind | rigid | 8.7 | 240 | 1.00 | 124 | 134 | 230 | 0.30 | 0.13 |
| trace | blind | rigid | 10 | 240 | 1.00 | 108 | 117 | 200 | 0.38 | 0.15 |
| trace | blind | width 10 % | 4.4 | 72 | 1.00 | 255 | 292 | 459 | 0.11 | 0.03 |
| trace | blind | width 10 % | 8.7 | 72 | 1.00 | 129 | 148 | 232 | 0.31 | 0.11 |
| trace | blind | width 10 % | 10 | 72 | 1.00 | 112 | 129 | 202 | 0.33 | 0.12 |
| trace | blind | width 20 % | 4.4 | 72 | 1.00 | 244 | 253 | 454 | 0.17 | 0.07 |
| trace | blind | width 20 % | 8.7 | 72 | 1.00 | 123 | 128 | 230 | 0.32 | 0.17 |
| trace | blind | width 20 % | 10 | 72 | 1.00 | 107 | 111 | 200 | 0.42 | 0.19 |
| second | first | rigid | 4.4 | 240 | 0.95 | 202 | 94 | 497 | 0.40 | 0.21 |
| second | first | rigid | 8.7 | 240 | 0.95 | 102 | 48 | 251 | 0.67 | 0.40 |
| second | first | rigid | 10 | 240 | 0.95 | 89 | 41 | 219 | 0.70 | 0.44 |
| second | first | width 10 % | 4.4 | 72 | 0.92 | 181 | 148 | 368 | 0.24 | 0.10 |
| second | first | width 10 % | 8.7 | 72 | 0.92 | 92 | 75 | 186 | 0.53 | 0.24 |
| second | first | width 10 % | 10 | 72 | 0.92 | 80 | 65 | 162 | 0.57 | 0.28 |
| second | first | width 20 % | 4.4 | 72 | 0.94 | 201 | 166 | 371 | 0.15 | 0.10 |
| second | first | width 20 % | 8.7 | 72 | 0.94 | 101 | 84 | 187 | 0.29 | 0.15 |
| second | first | width 20 % | 10 | 72 | 0.94 | 88 | 73 | 163 | 0.29 | 0.17 |
| second | two | rigid | 4.4 | 240 | 0.88 | 112 | 75 | 260 | 0.46 | 0.23 |
| second | two | rigid | 8.7 | 240 | 0.88 | 57 | 38 | 131 | 0.73 | 0.45 |
| second | two | rigid | 10 | 240 | 0.88 | 49 | 33 | 114 | 0.75 | 0.50 |
| second | two | width 10 % | 4.4 | 72 | 0.86 | 102 | 103 | 172 | 0.29 | 0.11 |
| second | two | width 10 % | 8.7 | 72 | 0.86 | 52 | 52 | 87 | 0.57 | 0.28 |
| second | two | width 10 % | 10 | 72 | 0.86 | 45 | 45 | 76 | 0.61 | 0.33 |
| second | two | width 20 % | 4.4 | 72 | 0.90 | 176 | 166 | 359 | 0.15 | 0.10 |
| second | two | width 20 % | 8.7 | 72 | 0.90 | 89 | 84 | 182 | 0.29 | 0.15 |
| second | two | width 20 % | 10 | 72 | 0.90 | 77 | 73 | 158 | 0.31 | 0.17 |
| second | change | rigid | 4.4 | 240 | 0.91 | 105 | 80 | 181 | 0.43 | 0.22 |
| second | change | rigid | 8.7 | 240 | 0.91 | 53 | 40 | 91 | 0.73 | 0.42 |
| second | change | rigid | 10 | 240 | 0.91 | 46 | 35 | 79 | 0.76 | 0.47 |
| second | change | width 10 % | 4.4 | 72 | 0.90 | 104 | 112 | 179 | 0.29 | 0.10 |
| second | change | width 10 % | 8.7 | 72 | 0.90 | 53 | 57 | 90 | 0.57 | 0.28 |
| second | change | width 10 % | 10 | 72 | 0.90 | 46 | 49 | 79 | 0.61 | 0.33 |
| second | change | width 20 % | 4.4 | 72 | 0.92 | 167 | 166 | 289 | 0.19 | 0.11 |
| second | change | width 20 % | 8.7 | 72 | 0.92 | 84 | 84 | 146 | 0.33 | 0.19 |
| second | change | width 20 % | 10 | 72 | 0.92 | 73 | 73 | 127 | 0.33 | 0.22 |

## Edge error by profile, km

| profile | setting | rule | passes | found | bias | std |
|---|---|---|---|---|---|---|
| eq_evening_max | trace | first | 240 | 0.95 | -25.2 | 47.4 |
| eq_evening_max | trace | two | 240 | 0.89 | -6.6 | 32.3 |
| eq_evening_max | trace | change | 240 | 0.90 | -6.4 | 28.7 |
| eq_evening_max | second | first | 240 | 0.99 | -28.4 | 41.5 |
| eq_evening_max | second | two | 240 | 0.96 | -14.8 | 30.0 |
| eq_evening_max | second | change | 240 | 0.97 | -16.0 | 22.3 |
| high_night | trace | first | 80 | 0.82 | -26.8 | 51.0 |
| high_night | trace | two | 80 | 0.61 | 26.1 | 58.6 |
| high_night | trace | change | 80 | 0.66 | 25.4 | 60.5 |
| high_night | second | first | 80 | 0.91 | -6.6 | 45.7 |
| high_night | second | two | 80 | 0.80 | 5.6 | 36.9 |
| high_night | second | change | 80 | 0.82 | 7.0 | 37.2 |
| mid_day_max | trace | first | 80 | 1.00 | -45.7 | 51.6 |
| mid_day_max | trace | two | 80 | 1.00 | -20.9 | 18.5 |
| mid_day_max | trace | change | 80 | 1.00 | -22.1 | 17.3 |
| mid_day_max | second | first | 80 | 1.00 | -34.9 | 40.4 |
| mid_day_max | second | two | 80 | 1.00 | -20.1 | 11.7 |
| mid_day_max | second | change | 80 | 1.00 | -21.3 | 14.1 |
| mid_day_min | trace | first | 80 | 0.97 | -71.3 | 71.3 |
| mid_day_min | trace | two | 80 | 0.95 | -48.5 | 63.9 |
| mid_day_min | trace | change | 80 | 0.95 | -47.4 | 65.3 |
| mid_day_min | second | first | 80 | 1.00 | -37.4 | 51.0 |
| mid_day_min | second | two | 80 | 1.00 | -13.5 | 20.9 |
| mid_day_min | second | change | 80 | 1.00 | -15.9 | 21.9 |
| mid_night_min | trace | first | 80 | 0.75 | -18.7 | 56.7 |
| mid_night_min | trace | two | 80 | 0.68 | -11.9 | 58.4 |
| mid_night_min | trace | change | 80 | 0.69 | -14.2 | 56.6 |
| mid_night_min | second | first | 80 | 0.94 | -8.3 | 60.4 |
| mid_night_min | second | two | 80 | 0.79 | 9.5 | 47.4 |
| mid_night_min | second | change | 80 | 0.85 | 10.0 | 42.8 |
| smoke | trace | first | 80 | 0.99 | -78.3 | 71.8 |
| smoke | trace | two | 80 | 0.94 | -42.2 | 58.3 |
| smoke | trace | change | 80 | 0.96 | -42.5 | 49.5 |
| smoke | second | first | 80 | 0.99 | -18.9 | 26.4 |
| smoke | second | two | 80 | 0.91 | -15.6 | 18.5 |
| smoke | second | change | 80 | 0.95 | -15.7 | 19.6 |

## Check of the rigid shortcut: the second pass again with the depletion moved

* `trace`: the same flag in 0.88 of 216 ionograms, the same edge in 0.62 of 24 passes.
* `second`: the same flag in 0.94 of 216 ionograms, the same edge in 0.71 of 24 passes.

---

Run 2026-12-25T16:33:40+00:00.  Provenance is in `manifest.json` next to this file.  Rerunning `tss study wp5_route_two_walls` from the same commit and the same configuration reproduces it.
