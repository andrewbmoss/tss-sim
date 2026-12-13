# wp5_route_two_walls

WP5 P6c: the entry edge of a depletion from the sweep sequence, and the drift from two passes

Status: **implemented**.  Work packages: WP5.  Claims: C3.  Requirements: SCI-23.

# wp5_route_two_walls: the entry edge of a depletion from two passes

7704 ionograms on 18 workers, 161.2 min wall, 20.3 CPU-s each.  Sweep 4.26 s, 32.0 km apart.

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
| trace | 0.03 | 0.02 | 0.05 | 0.03 | 0.02 | 0.09 | 0.63 | 0.85 | 0.86 | 0.87 | 0.82 | 0.88 | 0.92 |
| second | 0.05 | 0.02 | 0.06 | 0.03 | 0.03 | 0.20 | 0.86 | 0.97 | 0.97 | 0.99 | 0.95 | 0.98 | 1.00 |

Edge error of one pass, km.

| setting | rule | passes | found | bias | std | robust | 95th |
|---|---|---|---|---|---|---|---|
| trace | first | 240 | 0.94 | -19.2 | 40.9 | 20.0 | 125.1 |
| trace | two | 240 | 0.90 | -5.6 | 24.2 | 17.6 | 44.9 |
| trace | change | 240 | 0.91 | -5.2 | 24.3 | 18.4 | 42.7 |
| trace | blind | 240 | 1.00 | -2.7 | 46.1 | 49.8 | 76.6 |
| second | first | 240 | 1.00 | -27.3 | 37.0 | 17.0 | 123.8 |
| second | two | 240 | 1.00 | -17.8 | 25.5 | 15.6 | 48.8 |
| second | change | 240 | 1.00 | -18.9 | 23.7 | 15.7 | 49.4 |

Drift error of a pair, m/s.

| setting | rule | case | dt (min) | pairs | both found | std | 68th | 95th | within 50 of all | within 25 |
|---|---|---|---|---|---|---|---|---|---|---|
| trace | first | rigid | 4.4 | 120 | 0.92 | 204 | 93 | 503 | 0.37 | 0.23 |
| trace | first | rigid | 8.7 | 120 | 0.92 | 103 | 47 | 254 | 0.65 | 0.36 |
| trace | first | rigid | 10 | 120 | 0.92 | 90 | 41 | 221 | 0.68 | 0.43 |
| trace | first | width 10 % | 4.4 | 36 | 0.92 | 252 | 162 | 605 | 0.17 | 0.06 |
| trace | first | width 10 % | 8.7 | 36 | 0.92 | 128 | 82 | 306 | 0.42 | 0.14 |
| trace | first | width 10 % | 10 | 36 | 0.92 | 111 | 71 | 266 | 0.50 | 0.28 |
| trace | first | width 20 % | 4.4 | 36 | 0.94 | 177 | 191 | 338 | 0.08 | 0.03 |
| trace | first | width 20 % | 8.7 | 36 | 0.94 | 90 | 97 | 171 | 0.33 | 0.08 |
| trace | first | width 20 % | 10 | 36 | 0.94 | 78 | 84 | 149 | 0.36 | 0.08 |
| trace | two | rigid | 4.4 | 120 | 0.87 | 111 | 86 | 222 | 0.36 | 0.18 |
| trace | two | rigid | 8.7 | 120 | 0.87 | 56 | 44 | 112 | 0.66 | 0.35 |
| trace | two | rigid | 10 | 120 | 0.87 | 49 | 38 | 98 | 0.70 | 0.42 |
| trace | two | width 10 % | 4.4 | 36 | 0.86 | 142 | 118 | 267 | 0.22 | 0.11 |
| trace | two | width 10 % | 8.7 | 36 | 0.86 | 72 | 60 | 135 | 0.47 | 0.19 |
| trace | two | width 10 % | 10 | 36 | 0.86 | 62 | 52 | 117 | 0.56 | 0.33 |
| trace | two | width 20 % | 4.4 | 36 | 0.89 | 176 | 193 | 331 | 0.08 | 0.03 |
| trace | two | width 20 % | 8.7 | 36 | 0.89 | 89 | 98 | 168 | 0.28 | 0.08 |
| trace | two | width 20 % | 10 | 36 | 0.89 | 77 | 85 | 146 | 0.31 | 0.08 |
| trace | change | rigid | 4.4 | 120 | 0.88 | 93 | 83 | 202 | 0.37 | 0.19 |
| trace | change | rigid | 8.7 | 120 | 0.88 | 47 | 42 | 102 | 0.68 | 0.36 |
| trace | change | rigid | 10 | 120 | 0.88 | 41 | 36 | 89 | 0.74 | 0.43 |
| trace | change | width 10 % | 4.4 | 36 | 0.86 | 127 | 116 | 206 | 0.25 | 0.14 |
| trace | change | width 10 % | 8.7 | 36 | 0.86 | 64 | 59 | 104 | 0.50 | 0.22 |
| trace | change | width 10 % | 10 | 36 | 0.86 | 56 | 51 | 91 | 0.58 | 0.36 |
| trace | change | width 20 % | 4.4 | 36 | 0.92 | 177 | 193 | 306 | 0.11 | 0.06 |
| trace | change | width 20 % | 8.7 | 36 | 0.92 | 89 | 98 | 155 | 0.31 | 0.11 |
| trace | change | width 20 % | 10 | 36 | 0.92 | 78 | 85 | 135 | 0.33 | 0.11 |
| trace | blind | rigid | 4.4 | 120 | 1.00 | 259 | 295 | 446 | 0.15 | 0.07 |
| trace | blind | rigid | 8.7 | 120 | 1.00 | 131 | 149 | 226 | 0.23 | 0.15 |
| trace | blind | rigid | 10 | 120 | 1.00 | 114 | 130 | 196 | 0.24 | 0.16 |
| trace | blind | width 10 % | 4.4 | 36 | 1.00 | 251 | 287 | 411 | 0.11 | 0.06 |
| trace | blind | width 10 % | 8.7 | 36 | 1.00 | 127 | 145 | 208 | 0.17 | 0.11 |
| trace | blind | width 10 % | 10 | 36 | 1.00 | 111 | 126 | 181 | 0.17 | 0.11 |
| trace | blind | width 20 % | 4.4 | 36 | 1.00 | 281 | 321 | 460 | 0.14 | 0.06 |
| trace | blind | width 20 % | 8.7 | 36 | 1.00 | 142 | 162 | 233 | 0.28 | 0.14 |
| trace | blind | width 20 % | 10 | 36 | 1.00 | 124 | 141 | 202 | 0.31 | 0.14 |
| second | first | rigid | 4.4 | 120 | 1.00 | 176 | 81 | 377 | 0.41 | 0.23 |
| second | first | rigid | 8.7 | 120 | 1.00 | 89 | 41 | 191 | 0.75 | 0.40 |
| second | first | rigid | 10 | 120 | 1.00 | 77 | 36 | 166 | 0.78 | 0.48 |
| second | first | width 10 % | 4.4 | 36 | 1.00 | 250 | 100 | 620 | 0.31 | 0.14 |
| second | first | width 10 % | 8.7 | 36 | 1.00 | 126 | 51 | 314 | 0.64 | 0.31 |
| second | first | width 10 % | 10 | 36 | 1.00 | 110 | 44 | 273 | 0.69 | 0.42 |
| second | first | width 20 % | 4.4 | 36 | 1.00 | 152 | 168 | 223 | 0.25 | 0.11 |
| second | first | width 20 % | 8.7 | 36 | 1.00 | 77 | 85 | 113 | 0.47 | 0.25 |
| second | first | width 20 % | 10 | 36 | 1.00 | 67 | 74 | 98 | 0.47 | 0.25 |
| second | two | rigid | 4.4 | 120 | 0.99 | 123 | 74 | 182 | 0.48 | 0.28 |
| second | two | rigid | 8.7 | 120 | 0.99 | 62 | 37 | 92 | 0.84 | 0.47 |
| second | two | rigid | 10 | 120 | 0.99 | 54 | 32 | 80 | 0.88 | 0.56 |
| second | two | width 10 % | 4.4 | 36 | 0.97 | 135 | 86 | 323 | 0.33 | 0.17 |
| second | two | width 10 % | 8.7 | 36 | 0.97 | 68 | 44 | 163 | 0.69 | 0.33 |
| second | two | width 10 % | 10 | 36 | 0.97 | 59 | 38 | 142 | 0.75 | 0.47 |
| second | two | width 20 % | 4.4 | 36 | 1.00 | 154 | 178 | 225 | 0.22 | 0.11 |
| second | two | width 20 % | 8.7 | 36 | 1.00 | 78 | 90 | 114 | 0.44 | 0.22 |
| second | two | width 20 % | 10 | 36 | 1.00 | 68 | 78 | 99 | 0.44 | 0.22 |
| second | change | rigid | 4.4 | 120 | 0.99 | 105 | 74 | 174 | 0.48 | 0.27 |
| second | change | rigid | 8.7 | 120 | 0.99 | 53 | 37 | 88 | 0.83 | 0.47 |
| second | change | rigid | 10 | 120 | 0.99 | 46 | 32 | 77 | 0.87 | 0.55 |
| second | change | width 10 % | 4.4 | 36 | 0.97 | 112 | 81 | 222 | 0.33 | 0.17 |
| second | change | width 10 % | 8.7 | 36 | 0.97 | 57 | 41 | 112 | 0.72 | 0.33 |
| second | change | width 10 % | 10 | 36 | 0.97 | 49 | 36 | 98 | 0.78 | 0.47 |
| second | change | width 20 % | 4.4 | 36 | 1.00 | 140 | 168 | 223 | 0.22 | 0.11 |
| second | change | width 20 % | 8.7 | 36 | 1.00 | 71 | 85 | 113 | 0.50 | 0.22 |
| second | change | width 20 % | 10 | 36 | 1.00 | 62 | 74 | 98 | 0.50 | 0.25 |

## The six profiles pooled

Share of sweeps flagged, by place (0 is the sweep at the edge).

| setting | -6 | -5 | -4 | -3 | -2 | -1 | +0 | +1 | +2 | +3 | +4 | +5 | +6 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| sweeps counted | 103 | 218 | 306 | 388 | 480 | 480 | 480 | 480 | 480 | 377 | 262 | 174 | 92 |
| trace | 0.11 | 0.08 | 0.07 | 0.10 | 0.09 | 0.10 | 0.61 | 0.75 | 0.77 | 0.77 | 0.77 | 0.72 | 0.80 |
| second | 0.03 | 0.04 | 0.02 | 0.02 | 0.02 | 0.09 | 0.73 | 0.86 | 0.87 | 0.85 | 0.86 | 0.82 | 0.85 |

Edge error of one pass, km.

| setting | rule | passes | found | bias | std | robust | 95th |
|---|---|---|---|---|---|---|---|
| trace | first | 480 | 0.86 | -35.6 | 56.9 | 24.7 | 170.0 |
| trace | two | 480 | 0.80 | -11.5 | 42.2 | 19.3 | 105.2 |
| trace | change | 480 | 0.81 | -12.5 | 38.9 | 20.4 | 89.3 |
| trace | blind | 480 | 1.00 | -3.8 | 47.1 | 60.6 | 76.8 |
| second | first | 480 | 0.94 | -16.7 | 39.7 | 17.4 | 101.2 |
| second | two | 480 | 0.89 | -10.3 | 28.6 | 16.5 | 52.4 |
| second | change | 480 | 0.90 | -10.1 | 27.0 | 17.0 | 52.5 |

Drift error of a pair, m/s.

| setting | rule | case | dt (min) | pairs | both found | std | 68th | 95th | within 50 of all | within 25 |
|---|---|---|---|---|---|---|---|---|---|---|
| trace | first | rigid | 4.4 | 240 | 0.82 | 247 | 157 | 602 | 0.30 | 0.15 |
| trace | first | rigid | 8.7 | 240 | 0.82 | 125 | 80 | 304 | 0.48 | 0.30 |
| trace | first | rigid | 10 | 240 | 0.82 | 109 | 69 | 265 | 0.52 | 0.33 |
| trace | first | width 10 % | 4.4 | 72 | 0.81 | 278 | 183 | 658 | 0.24 | 0.10 |
| trace | first | width 10 % | 8.7 | 72 | 0.81 | 141 | 93 | 333 | 0.43 | 0.22 |
| trace | first | width 10 % | 10 | 72 | 0.81 | 122 | 81 | 289 | 0.47 | 0.28 |
| trace | first | width 20 % | 4.4 | 72 | 0.83 | 228 | 189 | 411 | 0.06 | 0.03 |
| trace | first | width 20 % | 8.7 | 72 | 0.83 | 115 | 95 | 208 | 0.24 | 0.06 |
| trace | first | width 20 % | 10 | 72 | 0.83 | 100 | 83 | 181 | 0.26 | 0.08 |
| trace | two | rigid | 4.4 | 240 | 0.78 | 177 | 86 | 384 | 0.34 | 0.16 |
| trace | two | rigid | 8.7 | 240 | 0.78 | 89 | 44 | 194 | 0.56 | 0.33 |
| trace | two | rigid | 10 | 240 | 0.78 | 78 | 38 | 169 | 0.59 | 0.38 |
| trace | two | width 10 % | 4.4 | 72 | 0.74 | 138 | 85 | 229 | 0.26 | 0.08 |
| trace | two | width 10 % | 8.7 | 72 | 0.74 | 70 | 43 | 116 | 0.53 | 0.24 |
| trace | two | width 10 % | 10 | 72 | 0.74 | 61 | 38 | 101 | 0.57 | 0.32 |
| trace | two | width 20 % | 4.4 | 72 | 0.79 | 222 | 189 | 481 | 0.06 | 0.03 |
| trace | two | width 20 % | 8.7 | 72 | 0.79 | 112 | 96 | 243 | 0.22 | 0.06 |
| trace | two | width 20 % | 10 | 72 | 0.79 | 98 | 83 | 211 | 0.24 | 0.07 |
| trace | change | rigid | 4.4 | 240 | 0.79 | 149 | 89 | 310 | 0.33 | 0.16 |
| trace | change | rigid | 8.7 | 240 | 0.79 | 75 | 45 | 157 | 0.55 | 0.32 |
| trace | change | rigid | 10 | 240 | 0.79 | 65 | 39 | 136 | 0.58 | 0.37 |
| trace | change | width 10 % | 4.4 | 72 | 0.76 | 149 | 86 | 306 | 0.29 | 0.08 |
| trace | change | width 10 % | 8.7 | 72 | 0.76 | 75 | 43 | 155 | 0.54 | 0.26 |
| trace | change | width 10 % | 10 | 72 | 0.76 | 65 | 38 | 134 | 0.58 | 0.33 |
| trace | change | width 20 % | 4.4 | 72 | 0.79 | 209 | 189 | 404 | 0.08 | 0.06 |
| trace | change | width 20 % | 8.7 | 72 | 0.79 | 106 | 96 | 204 | 0.25 | 0.08 |
| trace | change | width 20 % | 10 | 72 | 0.79 | 92 | 83 | 178 | 0.26 | 0.10 |
| trace | blind | rigid | 4.4 | 240 | 1.00 | 245 | 265 | 455 | 0.13 | 0.06 |
| trace | blind | rigid | 8.7 | 240 | 1.00 | 124 | 134 | 230 | 0.30 | 0.13 |
| trace | blind | rigid | 10 | 240 | 1.00 | 108 | 117 | 200 | 0.38 | 0.15 |
| trace | blind | width 10 % | 4.4 | 72 | 1.00 | 253 | 292 | 459 | 0.11 | 0.03 |
| trace | blind | width 10 % | 8.7 | 72 | 1.00 | 128 | 148 | 232 | 0.31 | 0.11 |
| trace | blind | width 10 % | 10 | 72 | 1.00 | 112 | 129 | 202 | 0.33 | 0.12 |
| trace | blind | width 20 % | 4.4 | 72 | 1.00 | 242 | 253 | 454 | 0.17 | 0.07 |
| trace | blind | width 20 % | 8.7 | 72 | 1.00 | 122 | 128 | 230 | 0.32 | 0.17 |
| trace | blind | width 20 % | 10 | 72 | 1.00 | 107 | 111 | 200 | 0.42 | 0.19 |
| second | first | rigid | 4.4 | 240 | 0.93 | 171 | 75 | 451 | 0.47 | 0.25 |
| second | first | rigid | 8.7 | 240 | 0.93 | 86 | 38 | 228 | 0.75 | 0.46 |
| second | first | rigid | 10 | 240 | 0.93 | 75 | 33 | 198 | 0.76 | 0.51 |
| second | first | width 10 % | 4.4 | 72 | 0.92 | 183 | 116 | 459 | 0.26 | 0.10 |
| second | first | width 10 % | 8.7 | 72 | 0.92 | 93 | 59 | 232 | 0.57 | 0.25 |
| second | first | width 10 % | 10 | 72 | 0.92 | 81 | 51 | 202 | 0.61 | 0.32 |
| second | first | width 20 % | 4.4 | 72 | 0.92 | 162 | 161 | 294 | 0.11 | 0.07 |
| second | first | width 20 % | 8.7 | 72 | 0.92 | 82 | 81 | 149 | 0.26 | 0.11 |
| second | first | width 20 % | 10 | 72 | 0.92 | 71 | 71 | 129 | 0.29 | 0.14 |
| second | two | rigid | 4.4 | 240 | 0.87 | 92 | 67 | 194 | 0.49 | 0.26 |
| second | two | rigid | 8.7 | 240 | 0.87 | 47 | 34 | 98 | 0.76 | 0.48 |
| second | two | rigid | 10 | 240 | 0.87 | 41 | 29 | 85 | 0.78 | 0.53 |
| second | two | width 10 % | 4.4 | 72 | 0.83 | 107 | 101 | 199 | 0.26 | 0.08 |
| second | two | width 10 % | 8.7 | 72 | 0.83 | 54 | 51 | 101 | 0.56 | 0.25 |
| second | two | width 10 % | 10 | 72 | 0.83 | 47 | 44 | 88 | 0.60 | 0.32 |
| second | two | width 20 % | 4.4 | 72 | 0.88 | 152 | 159 | 222 | 0.11 | 0.07 |
| second | two | width 20 % | 8.7 | 72 | 0.88 | 77 | 81 | 112 | 0.25 | 0.11 |
| second | two | width 20 % | 10 | 72 | 0.88 | 67 | 70 | 98 | 0.28 | 0.14 |
| second | change | rigid | 4.4 | 240 | 0.89 | 85 | 68 | 174 | 0.49 | 0.26 |
| second | change | rigid | 8.7 | 240 | 0.89 | 43 | 34 | 88 | 0.77 | 0.48 |
| second | change | rigid | 10 | 240 | 0.89 | 37 | 30 | 76 | 0.80 | 0.53 |
| second | change | width 10 % | 4.4 | 72 | 0.83 | 102 | 101 | 199 | 0.28 | 0.10 |
| second | change | width 10 % | 8.7 | 72 | 0.83 | 51 | 51 | 101 | 0.56 | 0.26 |
| second | change | width 10 % | 10 | 72 | 0.83 | 45 | 44 | 88 | 0.60 | 0.33 |
| second | change | width 20 % | 4.4 | 72 | 0.89 | 170 | 166 | 297 | 0.11 | 0.07 |
| second | change | width 20 % | 8.7 | 72 | 0.89 | 86 | 84 | 150 | 0.24 | 0.11 |
| second | change | width 20 % | 10 | 72 | 0.89 | 75 | 73 | 131 | 0.26 | 0.12 |

## Edge error by profile, km

| profile | setting | rule | passes | found | bias | std |
|---|---|---|---|---|---|---|
| eq_evening_max | trace | first | 240 | 0.94 | -19.2 | 40.9 |
| eq_evening_max | trace | two | 240 | 0.90 | -5.6 | 24.2 |
| eq_evening_max | trace | change | 240 | 0.91 | -5.2 | 24.3 |
| eq_evening_max | second | first | 240 | 1.00 | -27.3 | 37.0 |
| eq_evening_max | second | two | 240 | 1.00 | -17.8 | 25.5 |
| eq_evening_max | second | change | 240 | 1.00 | -18.9 | 23.7 |
| high_night | trace | first | 80 | 0.56 | -12.6 | 43.3 |
| high_night | trace | two | 80 | 0.38 | 18.5 | 45.4 |
| high_night | trace | change | 80 | 0.39 | 18.3 | 43.7 |
| high_night | second | first | 80 | 0.84 | -1.1 | 31.4 |
| high_night | second | two | 80 | 0.70 | 4.7 | 28.8 |
| high_night | second | change | 80 | 0.72 | 3.6 | 26.8 |
| mid_day_max | trace | first | 80 | 1.00 | -34.5 | 45.2 |
| mid_day_max | trace | two | 80 | 1.00 | -13.7 | 21.6 |
| mid_day_max | trace | change | 80 | 1.00 | -16.1 | 20.6 |
| mid_day_max | second | first | 80 | 1.00 | -26.5 | 32.9 |
| mid_day_max | second | two | 80 | 1.00 | -19.7 | 11.7 |
| mid_day_max | second | change | 80 | 1.00 | -20.1 | 12.4 |
| mid_day_min | trace | first | 80 | 0.94 | -54.7 | 64.2 |
| mid_day_min | trace | two | 80 | 0.90 | -20.7 | 47.3 |
| mid_day_min | trace | change | 80 | 0.89 | -24.8 | 41.1 |
| mid_day_min | second | first | 80 | 1.00 | -29.8 | 48.0 |
| mid_day_min | second | two | 80 | 1.00 | -13.1 | 16.1 |
| mid_day_min | second | change | 80 | 1.00 | -15.5 | 17.5 |
| mid_night_min | trace | first | 80 | 0.75 | -16.9 | 53.9 |
| mid_night_min | trace | two | 80 | 0.68 | -11.9 | 57.2 |
| mid_night_min | trace | change | 80 | 0.69 | -6.1 | 41.7 |
| mid_night_min | second | first | 80 | 0.85 | -4.0 | 57.1 |
| mid_night_min | second | two | 80 | 0.72 | 2.1 | 57.3 |
| mid_night_min | second | change | 80 | 0.75 | 8.3 | 48.5 |
| smoke | trace | first | 80 | 0.95 | -65.1 | 66.6 |
| smoke | trace | two | 80 | 0.91 | -17.7 | 48.5 |
| smoke | trace | change | 80 | 0.94 | -19.2 | 51.6 |
| smoke | second | first | 80 | 0.96 | -13.1 | 29.8 |
| smoke | second | two | 80 | 0.93 | -9.4 | 18.9 |
| smoke | second | change | 80 | 0.96 | -9.3 | 19.3 |

## Check of the rigid shortcut: the second pass again with the depletion moved

* `trace`: the same flag in 0.90 of 216 ionograms, the same edge in 0.67 of 24 passes.
* `second`: the same flag in 0.95 of 216 ionograms, the same edge in 0.71 of 24 passes.

---

Run 2026-12-13T17:59:16+00:00.  Provenance is in `manifest.json` next to this file.  Rerunning `tss study wp5_route_two_walls` from the same commit and the same configuration reproduces it.
