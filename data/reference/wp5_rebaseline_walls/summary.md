# wp5_route_two_walls

WP5 P6c: the entry edge of a depletion from the sweep sequence, and the drift from two passes

Status: **implemented**.  Work packages: WP5.  Claims: C3.  Requirements: SCI-23.

# wp5_route_two_walls: the entry edge of a depletion from two passes

7704 ionograms on 18 workers, 158.1 min wall, 21.2 CPU-s each.  Sweep 4.26 s, 32.0 km apart.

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
| trace | 0.05 | 0.04 | 0.08 | 0.04 | 0.01 | 0.12 | 0.66 | 0.85 | 0.84 | 0.87 | 0.81 | 0.88 | 0.92 |
| second | 0.05 | 0.05 | 0.06 | 0.02 | 0.04 | 0.17 | 0.81 | 0.94 | 0.94 | 0.95 | 0.90 | 0.96 | 0.98 |

Edge error of one pass, km.

| setting | rule | passes | found | bias | std | robust | 95th |
|---|---|---|---|---|---|---|---|
| trace | first | 240 | 0.95 | -25.9 | 48.5 | 21.6 | 143.2 |
| trace | two | 240 | 0.89 | -6.6 | 32.2 | 20.0 | 54.6 |
| trace | change | 240 | 0.90 | -6.4 | 28.6 | 20.7 | 48.9 |
| trace | blind | 240 | 1.00 | -2.7 | 46.1 | 49.8 | 76.6 |
| second | first | 240 | 0.99 | -29.7 | 43.4 | 17.9 | 138.4 |
| second | two | 240 | 0.96 | -15.1 | 30.2 | 15.5 | 48.3 |
| second | change | 240 | 0.97 | -16.1 | 22.5 | 16.1 | 51.7 |

Drift error of a pair, m/s.

| setting | rule | case | dt (min) | pairs | both found | std | 68th | 95th | within 50 of all | within 25 |
|---|---|---|---|---|---|---|---|---|---|---|
| trace | first | rigid | 4.4 | 120 | 0.92 | 218 | 89 | 515 | 0.39 | 0.24 |
| trace | first | rigid | 8.7 | 120 | 0.92 | 110 | 45 | 260 | 0.64 | 0.38 |
| trace | first | rigid | 10 | 120 | 0.92 | 96 | 39 | 227 | 0.68 | 0.46 |
| trace | first | width 10 % | 4.4 | 36 | 0.92 | 322 | 338 | 659 | 0.17 | 0.08 |
| trace | first | width 10 % | 8.7 | 36 | 0.92 | 163 | 171 | 333 | 0.39 | 0.17 |
| trace | first | width 10 % | 10 | 36 | 0.92 | 142 | 149 | 290 | 0.44 | 0.31 |
| trace | first | width 20 % | 4.4 | 36 | 0.89 | 172 | 193 | 283 | 0.14 | 0.03 |
| trace | first | width 20 % | 8.7 | 36 | 0.89 | 87 | 98 | 143 | 0.36 | 0.14 |
| trace | first | width 20 % | 10 | 36 | 0.89 | 76 | 85 | 125 | 0.39 | 0.17 |
| trace | two | rigid | 4.4 | 120 | 0.87 | 148 | 81 | 340 | 0.39 | 0.23 |
| trace | two | rigid | 8.7 | 120 | 0.87 | 75 | 41 | 172 | 0.67 | 0.38 |
| trace | two | rigid | 10 | 120 | 0.87 | 65 | 36 | 150 | 0.71 | 0.46 |
| trace | two | width 10 % | 4.4 | 36 | 0.81 | 128 | 112 | 282 | 0.22 | 0.11 |
| trace | two | width 10 % | 8.7 | 36 | 0.81 | 65 | 57 | 143 | 0.47 | 0.22 |
| trace | two | width 10 % | 10 | 36 | 0.81 | 56 | 49 | 124 | 0.58 | 0.36 |
| trace | two | width 20 % | 4.4 | 36 | 0.86 | 169 | 191 | 288 | 0.14 | 0.03 |
| trace | two | width 20 % | 8.7 | 36 | 0.86 | 85 | 97 | 145 | 0.36 | 0.14 |
| trace | two | width 20 % | 10 | 36 | 0.86 | 74 | 84 | 127 | 0.39 | 0.14 |
| trace | change | rigid | 4.4 | 120 | 0.88 | 127 | 80 | 259 | 0.39 | 0.23 |
| trace | change | rigid | 8.7 | 120 | 0.88 | 64 | 41 | 131 | 0.68 | 0.38 |
| trace | change | rigid | 10 | 120 | 0.88 | 56 | 35 | 114 | 0.72 | 0.46 |
| trace | change | width 10 % | 4.4 | 36 | 0.83 | 115 | 123 | 222 | 0.22 | 0.11 |
| trace | change | width 10 % | 8.7 | 36 | 0.83 | 58 | 62 | 112 | 0.44 | 0.22 |
| trace | change | width 10 % | 10 | 36 | 0.83 | 50 | 54 | 97 | 0.56 | 0.36 |
| trace | change | width 20 % | 4.4 | 36 | 0.86 | 161 | 191 | 280 | 0.14 | 0.03 |
| trace | change | width 20 % | 8.7 | 36 | 0.86 | 81 | 97 | 141 | 0.36 | 0.14 |
| trace | change | width 20 % | 10 | 36 | 0.86 | 71 | 84 | 123 | 0.39 | 0.14 |
| trace | blind | rigid | 4.4 | 120 | 1.00 | 259 | 295 | 446 | 0.15 | 0.07 |
| trace | blind | rigid | 8.7 | 120 | 1.00 | 131 | 149 | 226 | 0.23 | 0.15 |
| trace | blind | rigid | 10 | 120 | 1.00 | 114 | 130 | 196 | 0.24 | 0.16 |
| trace | blind | width 10 % | 4.4 | 36 | 1.00 | 251 | 287 | 411 | 0.11 | 0.06 |
| trace | blind | width 10 % | 8.7 | 36 | 1.00 | 127 | 145 | 208 | 0.17 | 0.11 |
| trace | blind | width 10 % | 10 | 36 | 1.00 | 111 | 126 | 181 | 0.17 | 0.11 |
| trace | blind | width 20 % | 4.4 | 36 | 1.00 | 281 | 321 | 460 | 0.14 | 0.06 |
| trace | blind | width 20 % | 8.7 | 36 | 1.00 | 142 | 162 | 233 | 0.28 | 0.14 |
| trace | blind | width 20 % | 10 | 36 | 1.00 | 124 | 141 | 202 | 0.31 | 0.14 |
| second | first | rigid | 4.4 | 120 | 0.97 | 213 | 95 | 526 | 0.39 | 0.20 |
| second | first | rigid | 8.7 | 120 | 0.97 | 108 | 48 | 266 | 0.69 | 0.39 |
| second | first | rigid | 10 | 120 | 0.97 | 94 | 42 | 231 | 0.70 | 0.42 |
| second | first | width 10 % | 4.4 | 36 | 1.00 | 249 | 150 | 620 | 0.28 | 0.14 |
| second | first | width 10 % | 8.7 | 36 | 1.00 | 126 | 76 | 314 | 0.58 | 0.28 |
| second | first | width 10 % | 10 | 36 | 1.00 | 110 | 66 | 273 | 0.64 | 0.36 |
| second | first | width 20 % | 4.4 | 36 | 0.97 | 230 | 199 | 481 | 0.11 | 0.06 |
| second | first | width 20 % | 8.7 | 36 | 0.97 | 116 | 101 | 243 | 0.31 | 0.11 |
| second | first | width 20 % | 10 | 36 | 0.97 | 101 | 88 | 212 | 0.31 | 0.11 |
| second | two | rigid | 4.4 | 120 | 0.94 | 133 | 73 | 260 | 0.48 | 0.25 |
| second | two | rigid | 8.7 | 120 | 0.94 | 67 | 37 | 131 | 0.79 | 0.47 |
| second | two | rigid | 10 | 120 | 0.94 | 58 | 32 | 114 | 0.81 | 0.53 |
| second | two | width 10 % | 4.4 | 36 | 0.94 | 147 | 90 | 172 | 0.28 | 0.14 |
| second | two | width 10 % | 8.7 | 36 | 0.94 | 74 | 45 | 87 | 0.67 | 0.28 |
| second | two | width 10 % | 10 | 36 | 0.94 | 65 | 39 | 76 | 0.72 | 0.39 |
| second | two | width 20 % | 4.4 | 36 | 0.89 | 148 | 191 | 214 | 0.14 | 0.08 |
| second | two | width 20 % | 8.7 | 36 | 0.89 | 75 | 97 | 108 | 0.36 | 0.14 |
| second | two | width 20 % | 10 | 36 | 0.89 | 65 | 84 | 94 | 0.36 | 0.14 |
| second | change | rigid | 4.4 | 120 | 0.95 | 99 | 79 | 199 | 0.46 | 0.23 |
| second | change | rigid | 8.7 | 120 | 0.95 | 50 | 40 | 101 | 0.77 | 0.45 |
| second | change | rigid | 10 | 120 | 0.95 | 44 | 35 | 88 | 0.79 | 0.50 |
| second | change | width 10 % | 4.4 | 36 | 0.97 | 101 | 100 | 197 | 0.28 | 0.11 |
| second | change | width 10 % | 8.7 | 36 | 0.97 | 51 | 51 | 99 | 0.64 | 0.28 |
| second | change | width 10 % | 10 | 36 | 0.97 | 45 | 44 | 86 | 0.69 | 0.39 |
| second | change | width 20 % | 4.4 | 36 | 0.94 | 155 | 192 | 244 | 0.19 | 0.08 |
| second | change | width 20 % | 8.7 | 36 | 0.94 | 78 | 97 | 123 | 0.39 | 0.19 |
| second | change | width 20 % | 10 | 36 | 0.94 | 68 | 85 | 107 | 0.39 | 0.19 |

## The six profiles pooled

Share of sweeps flagged, by place (0 is the sweep at the edge).

| setting | -6 | -5 | -4 | -3 | -2 | -1 | +0 | +1 | +2 | +3 | +4 | +5 | +6 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| sweeps counted | 103 | 218 | 306 | 388 | 480 | 480 | 480 | 480 | 480 | 377 | 262 | 174 | 92 |
| trace | 0.17 | 0.13 | 0.14 | 0.15 | 0.13 | 0.17 | 0.70 | 0.79 | 0.79 | 0.79 | 0.80 | 0.77 | 0.85 |
| second | 0.07 | 0.04 | 0.05 | 0.05 | 0.04 | 0.10 | 0.74 | 0.88 | 0.89 | 0.89 | 0.90 | 0.90 | 0.87 |

Edge error of one pass, km.

| setting | rule | passes | found | bias | std | robust | 95th |
|---|---|---|---|---|---|---|---|
| trace | first | 480 | 0.92 | -47.5 | 64.3 | 30.9 | 185.5 |
| trace | two | 480 | 0.85 | -20.1 | 55.1 | 20.3 | 145.8 |
| trace | change | 480 | 0.87 | -20.8 | 52.9 | 22.5 | 138.5 |
| trace | blind | 480 | 1.00 | -3.8 | 47.1 | 60.6 | 76.8 |
| second | first | 480 | 0.97 | -24.7 | 48.5 | 19.2 | 138.4 |
| second | two | 480 | 0.91 | -9.8 | 28.0 | 16.6 | 55.4 |
| second | change | 480 | 0.94 | -10.1 | 28.3 | 17.6 | 56.8 |

Drift error of a pair, m/s.

| setting | rule | case | dt (min) | pairs | both found | std | 68th | 95th | within 50 of all | within 25 |
|---|---|---|---|---|---|---|---|---|---|---|
| trace | first | rigid | 4.4 | 240 | 0.89 | 273 | 212 | 598 | 0.29 | 0.15 |
| trace | first | rigid | 8.7 | 240 | 0.89 | 138 | 107 | 303 | 0.45 | 0.29 |
| trace | first | rigid | 10 | 240 | 0.89 | 120 | 93 | 263 | 0.50 | 0.33 |
| trace | first | width 10 % | 4.4 | 72 | 0.86 | 310 | 295 | 665 | 0.15 | 0.04 |
| trace | first | width 10 % | 8.7 | 72 | 0.86 | 157 | 149 | 337 | 0.28 | 0.15 |
| trace | first | width 10 % | 10 | 72 | 0.86 | 137 | 130 | 293 | 0.33 | 0.18 |
| trace | first | width 20 % | 4.4 | 72 | 0.88 | 277 | 214 | 594 | 0.04 | 0.03 |
| trace | first | width 20 % | 8.7 | 72 | 0.88 | 140 | 108 | 300 | 0.12 | 0.04 |
| trace | first | width 20 % | 10 | 72 | 0.88 | 122 | 94 | 261 | 0.17 | 0.06 |
| trace | two | rigid | 4.4 | 240 | 0.81 | 207 | 116 | 478 | 0.33 | 0.15 |
| trace | two | rigid | 8.7 | 240 | 0.81 | 105 | 59 | 242 | 0.52 | 0.33 |
| trace | two | rigid | 10 | 240 | 0.81 | 91 | 51 | 210 | 0.54 | 0.38 |
| trace | two | width 10 % | 4.4 | 72 | 0.82 | 225 | 130 | 527 | 0.24 | 0.06 |
| trace | two | width 10 % | 8.7 | 72 | 0.82 | 114 | 66 | 266 | 0.46 | 0.24 |
| trace | two | width 10 % | 10 | 72 | 0.82 | 99 | 57 | 232 | 0.51 | 0.28 |
| trace | two | width 20 % | 4.4 | 72 | 0.82 | 225 | 202 | 486 | 0.04 | 0.03 |
| trace | two | width 20 % | 8.7 | 72 | 0.82 | 114 | 102 | 246 | 0.18 | 0.04 |
| trace | two | width 20 % | 10 | 72 | 0.82 | 99 | 89 | 214 | 0.19 | 0.06 |
| trace | change | rigid | 4.4 | 240 | 0.84 | 175 | 114 | 431 | 0.34 | 0.17 |
| trace | change | rigid | 8.7 | 240 | 0.84 | 89 | 58 | 218 | 0.55 | 0.33 |
| trace | change | rigid | 10 | 240 | 0.84 | 77 | 50 | 190 | 0.57 | 0.38 |
| trace | change | width 10 % | 4.4 | 72 | 0.82 | 163 | 152 | 377 | 0.22 | 0.06 |
| trace | change | width 10 % | 8.7 | 72 | 0.82 | 82 | 77 | 190 | 0.43 | 0.22 |
| trace | change | width 10 % | 10 | 72 | 0.82 | 72 | 67 | 166 | 0.49 | 0.25 |
| trace | change | width 20 % | 4.4 | 72 | 0.83 | 225 | 205 | 401 | 0.04 | 0.04 |
| trace | change | width 20 % | 8.7 | 72 | 0.83 | 114 | 104 | 203 | 0.17 | 0.04 |
| trace | change | width 20 % | 10 | 72 | 0.83 | 99 | 90 | 176 | 0.18 | 0.06 |
| trace | blind | rigid | 4.4 | 240 | 1.00 | 245 | 265 | 455 | 0.13 | 0.06 |
| trace | blind | rigid | 8.7 | 240 | 1.00 | 124 | 134 | 230 | 0.30 | 0.13 |
| trace | blind | rigid | 10 | 240 | 1.00 | 108 | 117 | 200 | 0.38 | 0.15 |
| trace | blind | width 10 % | 4.4 | 72 | 1.00 | 253 | 292 | 459 | 0.11 | 0.03 |
| trace | blind | width 10 % | 8.7 | 72 | 1.00 | 128 | 148 | 232 | 0.31 | 0.11 |
| trace | blind | width 10 % | 10 | 72 | 1.00 | 112 | 129 | 202 | 0.33 | 0.12 |
| trace | blind | width 20 % | 4.4 | 72 | 1.00 | 242 | 253 | 454 | 0.17 | 0.07 |
| trace | blind | width 20 % | 8.7 | 72 | 1.00 | 122 | 128 | 230 | 0.32 | 0.17 |
| trace | blind | width 20 % | 10 | 72 | 1.00 | 107 | 111 | 200 | 0.42 | 0.19 |
| second | first | rigid | 4.4 | 240 | 0.95 | 217 | 96 | 561 | 0.40 | 0.21 |
| second | first | rigid | 8.7 | 240 | 0.95 | 110 | 48 | 284 | 0.65 | 0.40 |
| second | first | rigid | 10 | 240 | 0.95 | 95 | 42 | 247 | 0.68 | 0.44 |
| second | first | width 10 % | 4.4 | 72 | 0.92 | 224 | 158 | 503 | 0.21 | 0.08 |
| second | first | width 10 % | 8.7 | 72 | 0.92 | 113 | 80 | 254 | 0.47 | 0.21 |
| second | first | width 10 % | 10 | 72 | 0.92 | 99 | 70 | 221 | 0.53 | 0.25 |
| second | first | width 20 % | 4.4 | 72 | 0.94 | 215 | 168 | 435 | 0.14 | 0.08 |
| second | first | width 20 % | 8.7 | 72 | 0.94 | 109 | 85 | 220 | 0.28 | 0.14 |
| second | first | width 20 % | 10 | 72 | 0.94 | 94 | 74 | 191 | 0.28 | 0.15 |
| second | two | rigid | 4.4 | 240 | 0.88 | 112 | 75 | 269 | 0.47 | 0.24 |
| second | two | rigid | 8.7 | 240 | 0.88 | 57 | 38 | 136 | 0.73 | 0.46 |
| second | two | rigid | 10 | 240 | 0.88 | 49 | 33 | 119 | 0.76 | 0.51 |
| second | two | width 10 % | 4.4 | 72 | 0.86 | 102 | 106 | 172 | 0.28 | 0.10 |
| second | two | width 10 % | 8.7 | 72 | 0.86 | 52 | 54 | 87 | 0.56 | 0.26 |
| second | two | width 10 % | 10 | 72 | 0.86 | 45 | 47 | 76 | 0.61 | 0.32 |
| second | two | width 20 % | 4.4 | 72 | 0.90 | 174 | 166 | 359 | 0.15 | 0.10 |
| second | two | width 20 % | 8.7 | 72 | 0.90 | 88 | 84 | 182 | 0.29 | 0.15 |
| second | two | width 20 % | 10 | 72 | 0.90 | 77 | 73 | 158 | 0.31 | 0.17 |
| second | change | rigid | 4.4 | 240 | 0.91 | 105 | 80 | 181 | 0.43 | 0.22 |
| second | change | rigid | 8.7 | 240 | 0.91 | 53 | 41 | 92 | 0.73 | 0.43 |
| second | change | rigid | 10 | 240 | 0.91 | 46 | 35 | 80 | 0.76 | 0.47 |
| second | change | width 10 % | 4.4 | 72 | 0.90 | 105 | 112 | 179 | 0.28 | 0.08 |
| second | change | width 10 % | 8.7 | 72 | 0.90 | 53 | 57 | 90 | 0.56 | 0.26 |
| second | change | width 10 % | 10 | 72 | 0.90 | 46 | 49 | 79 | 0.61 | 0.32 |
| second | change | width 20 % | 4.4 | 72 | 0.92 | 165 | 166 | 289 | 0.19 | 0.11 |
| second | change | width 20 % | 8.7 | 72 | 0.92 | 84 | 84 | 146 | 0.33 | 0.19 |
| second | change | width 20 % | 10 | 72 | 0.92 | 73 | 73 | 127 | 0.33 | 0.22 |

## Edge error by profile, km

| profile | setting | rule | passes | found | bias | std |
|---|---|---|---|---|---|---|
| eq_evening_max | trace | first | 240 | 0.95 | -25.9 | 48.5 |
| eq_evening_max | trace | two | 240 | 0.89 | -6.6 | 32.2 |
| eq_evening_max | trace | change | 240 | 0.90 | -6.4 | 28.6 |
| eq_evening_max | second | first | 240 | 0.99 | -29.7 | 43.4 |
| eq_evening_max | second | two | 240 | 0.96 | -15.1 | 30.2 |
| eq_evening_max | second | change | 240 | 0.97 | -16.1 | 22.5 |
| high_night | trace | first | 80 | 0.84 | -35.2 | 59.0 |
| high_night | trace | two | 80 | 0.61 | 24.8 | 58.3 |
| high_night | trace | change | 80 | 0.66 | 24.8 | 60.2 |
| high_night | second | first | 80 | 0.91 | -10.5 | 50.4 |
| high_night | second | two | 80 | 0.80 | 1.6 | 31.2 |
| high_night | second | change | 80 | 0.84 | 3.9 | 32.1 |
| mid_day_max | trace | first | 80 | 1.00 | -48.9 | 54.3 |
| mid_day_max | trace | two | 80 | 1.00 | -20.9 | 18.4 |
| mid_day_max | trace | change | 80 | 1.00 | -22.1 | 17.2 |
| mid_day_max | second | first | 80 | 1.00 | -38.1 | 44.8 |
| mid_day_max | second | two | 80 | 1.00 | -20.1 | 11.7 |
| mid_day_max | second | change | 80 | 1.00 | -21.3 | 14.0 |
| mid_day_min | trace | first | 80 | 0.97 | -71.3 | 70.8 |
| mid_day_min | trace | two | 80 | 0.95 | -48.5 | 63.5 |
| mid_day_min | trace | change | 80 | 0.95 | -47.4 | 64.8 |
| mid_day_min | second | first | 80 | 1.00 | -37.4 | 50.7 |
| mid_day_min | second | two | 80 | 1.00 | -13.5 | 20.7 |
| mid_day_min | second | change | 80 | 1.00 | -15.9 | 21.7 |
| mid_night_min | trace | first | 80 | 0.75 | -18.7 | 56.2 |
| mid_night_min | trace | two | 80 | 0.68 | -11.9 | 57.8 |
| mid_night_min | trace | change | 80 | 0.69 | -14.2 | 56.1 |
| mid_night_min | second | first | 80 | 0.93 | -9.5 | 59.6 |
| mid_night_min | second | two | 80 | 0.79 | 9.5 | 47.1 |
| mid_night_min | second | change | 80 | 0.85 | 10.0 | 42.5 |
| smoke | trace | first | 80 | 0.99 | -78.3 | 71.4 |
| smoke | trace | two | 80 | 0.94 | -42.2 | 57.9 |
| smoke | trace | change | 80 | 0.96 | -42.5 | 49.2 |
| smoke | second | first | 80 | 0.99 | -18.9 | 26.2 |
| smoke | second | two | 80 | 0.91 | -15.6 | 18.3 |
| smoke | second | change | 80 | 0.95 | -15.7 | 19.5 |

## Check of the rigid shortcut: the second pass again with the depletion moved

* `trace`: the same flag in 0.88 of 216 ionograms, the same edge in 0.62 of 24 passes.
* `second`: the same flag in 0.94 of 216 ionograms, the same edge in 0.71 of 24 passes.

---

Run 2026-12-17T15:34:01+00:00.  Provenance is in `manifest.json` next to this file.  Rerunning `tss study wp5_route_two_walls` from the same commit and the same configuration reproduces it.
