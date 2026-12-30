# wp5_route_two_walls

WP5 P6c: the entry edge of a depletion from the sweep sequence, and the drift from two passes

Status: **implemented**.  Work packages: WP5.  Claims: C3.  Requirements: SCI-23.

# wp5_route_two_walls: the entry edge of a depletion from two passes

7704 ionograms on 18 workers, 158.2 min wall, 21.4 CPU-s each.  Sweep 4.26 s, 32.0 km apart.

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
| trace | two | 240 | 0.89 | -7.1 | 31.8 | 19.7 | 49.7 |
| trace | change | 240 | 0.90 | -6.8 | 28.2 | 20.5 | 48.3 |
| trace | blind | 240 | 1.00 | -2.7 | 46.2 | 49.8 | 76.6 |
| second | first | 240 | 0.99 | -28.5 | 41.4 | 17.8 | 134.1 |
| second | two | 240 | 0.96 | -14.9 | 29.9 | 15.4 | 47.4 |
| second | change | 240 | 0.97 | -16.1 | 22.2 | 16.0 | 49.0 |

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
| trace | two | rigid | 4.4 | 120 | 0.87 | 145 | 80 | 306 | 0.40 | 0.23 |
| trace | two | rigid | 8.7 | 120 | 0.87 | 73 | 41 | 155 | 0.68 | 0.39 |
| trace | two | rigid | 10 | 120 | 0.87 | 64 | 35 | 134 | 0.72 | 0.47 |
| trace | two | width 10 % | 4.4 | 36 | 0.81 | 130 | 112 | 282 | 0.22 | 0.11 |
| trace | two | width 10 % | 8.7 | 36 | 0.81 | 66 | 57 | 143 | 0.47 | 0.22 |
| trace | two | width 10 % | 10 | 36 | 0.81 | 57 | 49 | 124 | 0.58 | 0.36 |
| trace | two | width 20 % | 4.4 | 36 | 0.86 | 172 | 191 | 288 | 0.14 | 0.03 |
| trace | two | width 20 % | 8.7 | 36 | 0.86 | 87 | 97 | 145 | 0.36 | 0.14 |
| trace | two | width 20 % | 10 | 36 | 0.86 | 76 | 84 | 127 | 0.39 | 0.14 |
| trace | change | rigid | 4.4 | 120 | 0.88 | 122 | 79 | 217 | 0.40 | 0.23 |
| trace | change | rigid | 8.7 | 120 | 0.88 | 62 | 40 | 110 | 0.68 | 0.39 |
| trace | change | rigid | 10 | 120 | 0.88 | 54 | 35 | 95 | 0.72 | 0.47 |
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
| second | first | rigid | 4.4 | 120 | 0.97 | 204 | 95 | 513 | 0.39 | 0.20 |
| second | first | rigid | 8.7 | 120 | 0.97 | 103 | 48 | 259 | 0.69 | 0.39 |
| second | first | rigid | 10 | 120 | 0.97 | 90 | 42 | 226 | 0.71 | 0.42 |
| second | first | width 10 % | 4.4 | 36 | 1.00 | 204 | 99 | 524 | 0.28 | 0.14 |
| second | first | width 10 % | 8.7 | 36 | 1.00 | 103 | 50 | 265 | 0.67 | 0.28 |
| second | first | width 10 % | 10 | 36 | 1.00 | 90 | 43 | 230 | 0.72 | 0.39 |
| second | first | width 20 % | 4.4 | 36 | 0.97 | 209 | 197 | 439 | 0.14 | 0.08 |
| second | first | width 20 % | 8.7 | 36 | 0.97 | 106 | 100 | 222 | 0.33 | 0.14 |
| second | first | width 20 % | 10 | 36 | 0.97 | 92 | 87 | 193 | 0.33 | 0.14 |
| second | two | rigid | 4.4 | 120 | 0.94 | 135 | 72 | 260 | 0.49 | 0.25 |
| second | two | rigid | 8.7 | 120 | 0.94 | 68 | 37 | 131 | 0.80 | 0.48 |
| second | two | rigid | 10 | 120 | 0.94 | 59 | 32 | 114 | 0.82 | 0.53 |
| second | two | width 10 % | 4.4 | 36 | 0.94 | 145 | 83 | 153 | 0.28 | 0.14 |
| second | two | width 10 % | 8.7 | 36 | 0.94 | 73 | 42 | 77 | 0.69 | 0.28 |
| second | two | width 10 % | 10 | 36 | 0.94 | 64 | 36 | 67 | 0.75 | 0.39 |
| second | two | width 20 % | 4.4 | 36 | 0.89 | 150 | 191 | 214 | 0.14 | 0.08 |
| second | two | width 20 % | 8.7 | 36 | 0.89 | 76 | 97 | 108 | 0.36 | 0.14 |
| second | two | width 20 % | 10 | 36 | 0.89 | 66 | 84 | 94 | 0.36 | 0.14 |
| second | change | rigid | 4.4 | 120 | 0.95 | 101 | 78 | 215 | 0.46 | 0.23 |
| second | change | rigid | 8.7 | 120 | 0.95 | 51 | 40 | 109 | 0.78 | 0.45 |
| second | change | rigid | 10 | 120 | 0.95 | 44 | 34 | 95 | 0.80 | 0.50 |
| second | change | width 10 % | 4.4 | 36 | 0.97 | 98 | 96 | 187 | 0.28 | 0.11 |
| second | change | width 10 % | 8.7 | 36 | 0.97 | 50 | 48 | 95 | 0.67 | 0.28 |
| second | change | width 10 % | 10 | 36 | 0.97 | 43 | 42 | 82 | 0.72 | 0.39 |
| second | change | width 20 % | 4.4 | 36 | 0.94 | 157 | 192 | 244 | 0.19 | 0.08 |
| second | change | width 20 % | 8.7 | 36 | 0.94 | 79 | 97 | 123 | 0.39 | 0.19 |
| second | change | width 20 % | 10 | 36 | 0.94 | 69 | 85 | 107 | 0.39 | 0.19 |

## The six profiles pooled

Share of sweeps flagged, by place (0 is the sweep at the edge).

| setting | -6 | -5 | -4 | -3 | -2 | -1 | +0 | +1 | +2 | +3 | +4 | +5 | +6 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| sweeps counted | 103 | 218 | 306 | 388 | 480 | 480 | 480 | 480 | 480 | 377 | 262 | 174 | 92 |
| trace | 0.15 | 0.12 | 0.13 | 0.15 | 0.13 | 0.16 | 0.71 | 0.79 | 0.80 | 0.80 | 0.80 | 0.77 | 0.85 |
| second | 0.06 | 0.03 | 0.04 | 0.05 | 0.04 | 0.10 | 0.74 | 0.88 | 0.89 | 0.90 | 0.90 | 0.90 | 0.87 |

Edge error of one pass, km.

| setting | rule | passes | found | bias | std | robust | 95th |
|---|---|---|---|---|---|---|---|
| trace | first | 480 | 0.92 | -45.5 | 62.7 | 29.7 | 184.7 |
| trace | two | 480 | 0.85 | -20.1 | 55.0 | 20.1 | 145.8 |
| trace | change | 480 | 0.87 | -20.8 | 52.9 | 22.0 | 138.5 |
| trace | blind | 480 | 1.00 | -3.8 | 47.2 | 60.6 | 76.8 |
| second | first | 480 | 0.97 | -22.9 | 45.8 | 19.1 | 128.8 |
| second | two | 480 | 0.91 | -9.4 | 29.3 | 16.9 | 56.7 |
| second | change | 480 | 0.94 | -9.9 | 29.0 | 17.7 | 58.0 |

Drift error of a pair, m/s.

| setting | rule | case | dt (min) | pairs | both found | std | 68th | 95th | within 50 of all | within 25 |
|---|---|---|---|---|---|---|---|---|---|---|
| trace | first | rigid | 4.4 | 240 | 0.89 | 258 | 192 | 575 | 0.31 | 0.15 |
| trace | first | rigid | 8.7 | 240 | 0.89 | 131 | 97 | 291 | 0.47 | 0.31 |
| trace | first | rigid | 10 | 240 | 0.89 | 114 | 85 | 253 | 0.52 | 0.35 |
| trace | first | width 10 % | 4.4 | 72 | 0.86 | 281 | 254 | 637 | 0.19 | 0.06 |
| trace | first | width 10 % | 8.7 | 72 | 0.86 | 142 | 128 | 322 | 0.33 | 0.19 |
| trace | first | width 10 % | 10 | 72 | 0.86 | 124 | 112 | 280 | 0.38 | 0.22 |
| trace | first | width 20 % | 4.4 | 72 | 0.88 | 280 | 214 | 594 | 0.04 | 0.03 |
| trace | first | width 20 % | 8.7 | 72 | 0.88 | 141 | 108 | 300 | 0.12 | 0.04 |
| trace | first | width 20 % | 10 | 72 | 0.88 | 123 | 94 | 261 | 0.17 | 0.06 |
| trace | two | rigid | 4.4 | 240 | 0.81 | 206 | 115 | 478 | 0.34 | 0.16 |
| trace | two | rigid | 8.7 | 240 | 0.81 | 104 | 58 | 242 | 0.52 | 0.33 |
| trace | two | rigid | 10 | 240 | 0.81 | 91 | 51 | 210 | 0.55 | 0.38 |
| trace | two | width 10 % | 4.4 | 72 | 0.81 | 229 | 130 | 527 | 0.24 | 0.06 |
| trace | two | width 10 % | 8.7 | 72 | 0.81 | 116 | 66 | 267 | 0.46 | 0.24 |
| trace | two | width 10 % | 10 | 72 | 0.81 | 101 | 57 | 232 | 0.50 | 0.28 |
| trace | two | width 20 % | 4.4 | 72 | 0.82 | 227 | 202 | 486 | 0.04 | 0.03 |
| trace | two | width 20 % | 8.7 | 72 | 0.82 | 115 | 102 | 246 | 0.18 | 0.04 |
| trace | two | width 20 % | 10 | 72 | 0.82 | 100 | 89 | 214 | 0.19 | 0.06 |
| trace | change | rigid | 4.4 | 240 | 0.84 | 172 | 111 | 427 | 0.34 | 0.17 |
| trace | change | rigid | 8.7 | 240 | 0.84 | 87 | 56 | 216 | 0.55 | 0.34 |
| trace | change | rigid | 10 | 240 | 0.84 | 75 | 49 | 188 | 0.57 | 0.38 |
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
| second | first | rigid | 4.4 | 240 | 0.95 | 200 | 95 | 481 | 0.40 | 0.21 |
| second | first | rigid | 8.7 | 240 | 0.95 | 101 | 48 | 243 | 0.66 | 0.40 |
| second | first | rigid | 10 | 240 | 0.95 | 88 | 42 | 212 | 0.69 | 0.44 |
| second | first | width 10 % | 4.4 | 72 | 0.92 | 181 | 148 | 368 | 0.24 | 0.10 |
| second | first | width 10 % | 8.7 | 72 | 0.92 | 92 | 75 | 186 | 0.53 | 0.24 |
| second | first | width 10 % | 10 | 72 | 0.92 | 80 | 65 | 162 | 0.57 | 0.28 |
| second | first | width 20 % | 4.4 | 72 | 0.94 | 195 | 166 | 309 | 0.15 | 0.10 |
| second | first | width 20 % | 8.7 | 72 | 0.94 | 99 | 84 | 156 | 0.29 | 0.15 |
| second | first | width 20 % | 10 | 72 | 0.94 | 86 | 73 | 136 | 0.29 | 0.17 |
| second | two | rigid | 4.4 | 240 | 0.88 | 111 | 75 | 260 | 0.47 | 0.24 |
| second | two | rigid | 8.7 | 240 | 0.88 | 56 | 38 | 131 | 0.73 | 0.46 |
| second | two | rigid | 10 | 240 | 0.88 | 49 | 33 | 114 | 0.76 | 0.51 |
| second | two | width 10 % | 4.4 | 72 | 0.86 | 102 | 103 | 172 | 0.29 | 0.11 |
| second | two | width 10 % | 8.7 | 72 | 0.86 | 52 | 52 | 87 | 0.57 | 0.28 |
| second | two | width 10 % | 10 | 72 | 0.86 | 45 | 45 | 76 | 0.61 | 0.33 |
| second | two | width 20 % | 4.4 | 72 | 0.90 | 176 | 166 | 359 | 0.15 | 0.10 |
| second | two | width 20 % | 8.7 | 72 | 0.90 | 89 | 84 | 182 | 0.29 | 0.15 |
| second | two | width 20 % | 10 | 72 | 0.90 | 77 | 73 | 158 | 0.31 | 0.17 |
| second | change | rigid | 4.4 | 240 | 0.91 | 102 | 80 | 181 | 0.44 | 0.22 |
| second | change | rigid | 8.7 | 240 | 0.91 | 51 | 40 | 91 | 0.74 | 0.43 |
| second | change | rigid | 10 | 240 | 0.91 | 45 | 35 | 79 | 0.77 | 0.48 |
| second | change | width 10 % | 4.4 | 72 | 0.90 | 104 | 112 | 179 | 0.29 | 0.10 |
| second | change | width 10 % | 8.7 | 72 | 0.90 | 53 | 57 | 90 | 0.57 | 0.28 |
| second | change | width 10 % | 10 | 72 | 0.90 | 46 | 49 | 79 | 0.61 | 0.33 |
| second | change | width 20 % | 4.4 | 72 | 0.92 | 165 | 163 | 289 | 0.19 | 0.11 |
| second | change | width 20 % | 8.7 | 72 | 0.92 | 83 | 82 | 146 | 0.35 | 0.19 |
| second | change | width 20 % | 10 | 72 | 0.92 | 73 | 72 | 127 | 0.35 | 0.22 |

## Edge error by profile, km

| profile | setting | rule | passes | found | bias | std |
|---|---|---|---|---|---|---|
| eq_evening_max | trace | first | 240 | 0.95 | -25.2 | 47.4 |
| eq_evening_max | trace | two | 240 | 0.89 | -7.1 | 31.8 |
| eq_evening_max | trace | change | 240 | 0.90 | -6.8 | 28.2 |
| eq_evening_max | second | first | 240 | 0.99 | -28.5 | 41.4 |
| eq_evening_max | second | two | 240 | 0.96 | -14.9 | 29.9 |
| eq_evening_max | second | change | 240 | 0.97 | -16.1 | 22.2 |
| high_night | trace | first | 80 | 0.82 | -26.8 | 51.0 |
| high_night | trace | two | 80 | 0.61 | 26.8 | 59.1 |
| high_night | trace | change | 80 | 0.66 | 26.6 | 61.1 |
| high_night | second | first | 80 | 0.91 | -7.4 | 43.4 |
| high_night | second | two | 80 | 0.80 | 5.6 | 36.9 |
| high_night | second | change | 80 | 0.82 | 6.6 | 35.6 |
| mid_day_max | trace | first | 80 | 1.00 | -45.7 | 51.6 |
| mid_day_max | trace | two | 80 | 1.00 | -20.9 | 18.5 |
| mid_day_max | trace | change | 80 | 1.00 | -22.1 | 17.3 |
| mid_day_max | second | first | 80 | 1.00 | -34.9 | 40.4 |
| mid_day_max | second | two | 80 | 1.00 | -20.1 | 11.7 |
| mid_day_max | second | change | 80 | 1.00 | -21.3 | 14.1 |
| mid_day_min | trace | first | 80 | 0.97 | -71.3 | 71.3 |
| mid_day_min | trace | two | 80 | 0.95 | -47.7 | 63.7 |
| mid_day_min | trace | change | 80 | 0.95 | -47.0 | 65.1 |
| mid_day_min | second | first | 80 | 1.00 | -37.4 | 51.0 |
| mid_day_min | second | two | 80 | 1.00 | -14.3 | 20.7 |
| mid_day_min | second | change | 80 | 1.00 | -16.3 | 22.1 |
| mid_night_min | trace | first | 80 | 0.75 | -19.3 | 56.5 |
| mid_night_min | trace | two | 80 | 0.68 | -12.5 | 58.3 |
| mid_night_min | trace | change | 80 | 0.69 | -14.8 | 56.5 |
| mid_night_min | second | first | 80 | 0.94 | -9.2 | 60.1 |
| mid_night_min | second | two | 80 | 0.79 | 9.5 | 47.4 |
| mid_night_min | second | change | 80 | 0.85 | 9.6 | 42.6 |
| smoke | trace | first | 80 | 0.99 | -78.7 | 71.3 |
| smoke | trace | two | 80 | 0.94 | -42.6 | 57.9 |
| smoke | trace | change | 80 | 0.96 | -42.9 | 49.1 |
| smoke | second | first | 80 | 0.99 | -18.9 | 26.4 |
| smoke | second | two | 80 | 0.91 | -15.6 | 18.5 |
| smoke | second | change | 80 | 0.95 | -15.7 | 19.6 |

## Check of the rigid shortcut: the second pass again with the depletion moved

* `trace`: the same flag in 0.89 of 216 ionograms, the same edge in 0.62 of 24 passes.
* `second`: the same flag in 0.94 of 216 ionograms, the same edge in 0.75 of 24 passes.

---

Run 2026-12-29T22:12:37+00:00.  Provenance is in `manifest.json` next to this file.  Rerunning `tss study wp5_route_two_walls` from the same commit and the same configuration reproduces it.
