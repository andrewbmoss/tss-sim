# wp5_route_two_walls

WP5 P6c: the entry edge of a depletion from the sweep sequence, and the drift from two passes

Status: **implemented**.  Work packages: WP5.  Claims: C3.  Requirements: SCI-23.

# wp5_route_two_walls: the entry edge of a depletion from two passes

972 ionograms on 18 workers, 25.0 min wall, 26.6 CPU-s each.  Sweep 4.26 s, 32.0 km apart.

The verdict rests on the screen on the tracker's trace (`trace`, the default) with the `change`
rule, on the 40 cases of `eq_evening_max`.  The pool of the six profiles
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
| sweeps counted | 17 | 34 | 52 | 61 | 80 | 80 | 80 | 80 | 80 | 63 | 46 | 28 | 19 |
| trace | 0.29 | 0.41 | 0.50 | 0.39 | 0.54 | 0.53 | 0.64 | 0.57 | 0.68 | 0.56 | 0.65 | 0.61 | 0.63 |
| second | 0.65 | 0.68 | 0.69 | 0.79 | 0.76 | 0.85 | 0.86 | 0.81 | 0.89 | 0.84 | 0.85 | 0.86 | 0.89 |

Edge error of one pass, km.

| setting | rule | passes | found | bias | std | robust | 95th |
|---|---|---|---|---|---|---|---|
| trace | first | 80 | 1.00 | -109.5 | 60.8 | 67.3 | 194.1 |
| trace | two | 80 | 0.90 | -50.9 | 87.1 | 87.0 | 189.3 |
| trace | change | 80 | 0.84 | -44.9 | 88.6 | 100.5 | 178.3 |
| trace | blind | 80 | 1.00 | -2.5 | 49.9 | 61.0 | 77.3 |
| second | first | 80 | 1.00 | -133.9 | 52.8 | 63.4 | 216.5 |
| second | two | 80 | 0.99 | -113.0 | 66.4 | 55.7 | 215.7 |
| second | change | 80 | 0.99 | -111.4 | 73.0 | 55.2 | 215.7 |

Drift error of a pair, m/s.

| setting | rule | case | dt (min) | pairs | both found | std | 68th | 95th | within 50 of all | within 25 |
|---|---|---|---|---|---|---|---|---|---|---|
| trace | first | rigid | 4.4 | 40 | 1.00 | 291 | 325 | 540 | 0.15 | 0.07 |
| trace | first | rigid | 8.7 | 40 | 1.00 | 147 | 164 | 273 | 0.25 | 0.15 |
| trace | first | rigid | 10 | 40 | 1.00 | 128 | 143 | 238 | 0.33 | 0.15 |
| trace | first | width 10 % | 4.4 | 12 | 1.00 | 258 | 303 | 374 | 0.17 | 0.00 |
| trace | first | width 10 % | 8.7 | 12 | 1.00 | 130 | 153 | 189 | 0.17 | 0.17 |
| trace | first | width 10 % | 10 | 12 | 1.00 | 113 | 133 | 165 | 0.17 | 0.17 |
| trace | first | width 20 % | 4.4 | 12 | 1.00 | 241 | 197 | 425 | 0.00 | 0.00 |
| trace | first | width 20 % | 8.7 | 12 | 1.00 | 122 | 100 | 215 | 0.25 | 0.00 |
| trace | first | width 20 % | 10 | 12 | 1.00 | 106 | 87 | 187 | 0.33 | 0.00 |
| trace | two | rigid | 4.4 | 40 | 0.82 | 460 | 428 | 939 | 0.03 | 0.03 |
| trace | two | rigid | 8.7 | 40 | 0.82 | 233 | 216 | 475 | 0.07 | 0.03 |
| trace | two | rigid | 10 | 40 | 0.82 | 203 | 188 | 413 | 0.10 | 0.03 |
| trace | two | width 10 % | 4.4 | 12 | 0.92 | 464 | 341 | 824 | 0.17 | 0.00 |
| trace | two | width 10 % | 8.7 | 12 | 0.92 | 235 | 172 | 417 | 0.17 | 0.17 |
| trace | two | width 10 % | 10 | 12 | 0.92 | 204 | 150 | 363 | 0.17 | 0.17 |
| trace | two | width 20 % | 4.4 | 12 | 0.75 | 406 | 378 | 669 | 0.08 | 0.08 |
| trace | two | width 20 % | 8.7 | 12 | 0.75 | 205 | 191 | 338 | 0.17 | 0.08 |
| trace | two | width 20 % | 10 | 12 | 0.75 | 178 | 166 | 294 | 0.17 | 0.08 |
| trace | change | rigid | 4.4 | 40 | 0.70 | 403 | 308 | 864 | 0.07 | 0.03 |
| trace | change | rigid | 8.7 | 40 | 0.70 | 204 | 156 | 437 | 0.10 | 0.07 |
| trace | change | rigid | 10 | 40 | 0.70 | 177 | 136 | 380 | 0.10 | 0.07 |
| trace | change | width 10 % | 4.4 | 12 | 0.75 | 474 | 332 | 851 | 0.08 | 0.00 |
| trace | change | width 10 % | 8.7 | 12 | 0.75 | 240 | 168 | 430 | 0.25 | 0.08 |
| trace | change | width 10 % | 10 | 12 | 0.75 | 209 | 146 | 374 | 0.25 | 0.08 |
| trace | change | width 20 % | 4.4 | 12 | 0.83 | 324 | 460 | 534 | 0.00 | 0.00 |
| trace | change | width 20 % | 8.7 | 12 | 0.83 | 164 | 232 | 270 | 0.08 | 0.00 |
| trace | change | width 20 % | 10 | 12 | 0.83 | 142 | 202 | 235 | 0.08 | 0.00 |
| trace | blind | rigid | 4.4 | 40 | 1.00 | 276 | 294 | 484 | 0.17 | 0.10 |
| trace | blind | rigid | 8.7 | 40 | 1.00 | 140 | 148 | 245 | 0.20 | 0.17 |
| trace | blind | rigid | 10 | 40 | 1.00 | 122 | 129 | 213 | 0.25 | 0.17 |
| trace | blind | width 10 % | 4.4 | 12 | 1.00 | 251 | 277 | 371 | 0.08 | 0.00 |
| trace | blind | width 10 % | 8.7 | 12 | 1.00 | 127 | 140 | 188 | 0.17 | 0.08 |
| trace | blind | width 10 % | 10 | 12 | 1.00 | 110 | 122 | 163 | 0.17 | 0.08 |
| trace | blind | width 20 % | 4.4 | 12 | 1.00 | 311 | 354 | 490 | 0.33 | 0.17 |
| trace | blind | width 20 % | 8.7 | 12 | 1.00 | 157 | 179 | 248 | 0.33 | 0.33 |
| trace | blind | width 20 % | 10 | 12 | 1.00 | 137 | 156 | 216 | 0.42 | 0.33 |
| second | first | rigid | 4.4 | 40 | 1.00 | 269 | 282 | 484 | 0.15 | 0.07 |
| second | first | rigid | 8.7 | 40 | 1.00 | 136 | 143 | 245 | 0.25 | 0.15 |
| second | first | rigid | 10 | 40 | 1.00 | 118 | 124 | 213 | 0.30 | 0.15 |
| second | first | width 10 % | 4.4 | 12 | 1.00 | 211 | 231 | 303 | 0.17 | 0.00 |
| second | first | width 10 % | 8.7 | 12 | 1.00 | 107 | 117 | 153 | 0.17 | 0.17 |
| second | first | width 10 % | 10 | 12 | 1.00 | 93 | 102 | 133 | 0.17 | 0.17 |
| second | first | width 20 % | 4.4 | 12 | 1.00 | 304 | 324 | 490 | 0.25 | 0.17 |
| second | first | width 20 % | 8.7 | 12 | 1.00 | 154 | 164 | 248 | 0.42 | 0.25 |
| second | first | width 20 % | 10 | 12 | 1.00 | 134 | 143 | 216 | 0.42 | 0.25 |
| second | two | rigid | 4.4 | 40 | 0.97 | 297 | 292 | 531 | 0.12 | 0.07 |
| second | two | rigid | 8.7 | 40 | 0.97 | 150 | 148 | 268 | 0.20 | 0.12 |
| second | two | rigid | 10 | 40 | 0.97 | 131 | 128 | 234 | 0.23 | 0.12 |
| second | two | width 10 % | 4.4 | 12 | 0.92 | 305 | 241 | 511 | 0.17 | 0.00 |
| second | two | width 10 % | 8.7 | 12 | 0.92 | 154 | 122 | 259 | 0.17 | 0.17 |
| second | two | width 10 % | 10 | 12 | 0.92 | 134 | 106 | 225 | 0.17 | 0.17 |
| second | two | width 20 % | 4.4 | 12 | 1.00 | 309 | 330 | 453 | 0.08 | 0.08 |
| second | two | width 20 % | 8.7 | 12 | 1.00 | 156 | 167 | 229 | 0.25 | 0.08 |
| second | two | width 20 % | 10 | 12 | 1.00 | 136 | 145 | 200 | 0.25 | 0.08 |
| second | change | rigid | 4.4 | 40 | 0.97 | 319 | 357 | 531 | 0.12 | 0.07 |
| second | change | rigid | 8.7 | 40 | 0.97 | 161 | 181 | 268 | 0.20 | 0.12 |
| second | change | rigid | 10 | 40 | 0.97 | 140 | 157 | 234 | 0.25 | 0.12 |
| second | change | width 10 % | 4.4 | 12 | 1.00 | 243 | 234 | 381 | 0.17 | 0.00 |
| second | change | width 10 % | 8.7 | 12 | 1.00 | 123 | 119 | 193 | 0.25 | 0.17 |
| second | change | width 10 % | 10 | 12 | 1.00 | 107 | 103 | 168 | 0.25 | 0.17 |
| second | change | width 20 % | 4.4 | 12 | 1.00 | 294 | 324 | 432 | 0.08 | 0.08 |
| second | change | width 20 % | 8.7 | 12 | 1.00 | 149 | 164 | 218 | 0.25 | 0.08 |
| second | change | width 20 % | 10 | 12 | 1.00 | 129 | 143 | 190 | 0.33 | 0.08 |

## The six profiles pooled

Share of sweeps flagged, by place (0 is the sweep at the edge).

| setting | -6 | -5 | -4 | -3 | -2 | -1 | +0 | +1 | +2 | +3 | +4 | +5 | +6 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| sweeps counted | 17 | 34 | 52 | 61 | 80 | 80 | 80 | 80 | 80 | 63 | 46 | 28 | 19 |
| trace | 0.29 | 0.41 | 0.50 | 0.39 | 0.54 | 0.53 | 0.64 | 0.57 | 0.68 | 0.56 | 0.65 | 0.61 | 0.63 |
| second | 0.65 | 0.68 | 0.69 | 0.79 | 0.76 | 0.85 | 0.86 | 0.81 | 0.89 | 0.84 | 0.85 | 0.86 | 0.89 |

Edge error of one pass, km.

| setting | rule | passes | found | bias | std | robust | 95th |
|---|---|---|---|---|---|---|---|
| trace | first | 80 | 1.00 | -109.5 | 60.8 | 67.3 | 194.1 |
| trace | two | 80 | 0.90 | -50.9 | 87.1 | 87.0 | 189.3 |
| trace | change | 80 | 0.84 | -44.9 | 88.6 | 100.5 | 178.3 |
| trace | blind | 80 | 1.00 | -2.5 | 49.9 | 61.0 | 77.3 |
| second | first | 80 | 1.00 | -133.9 | 52.8 | 63.4 | 216.5 |
| second | two | 80 | 0.99 | -113.0 | 66.4 | 55.7 | 215.7 |
| second | change | 80 | 0.99 | -111.4 | 73.0 | 55.2 | 215.7 |

Drift error of a pair, m/s.

| setting | rule | case | dt (min) | pairs | both found | std | 68th | 95th | within 50 of all | within 25 |
|---|---|---|---|---|---|---|---|---|---|---|
| trace | first | rigid | 4.4 | 40 | 1.00 | 291 | 325 | 540 | 0.15 | 0.07 |
| trace | first | rigid | 8.7 | 40 | 1.00 | 147 | 164 | 273 | 0.25 | 0.15 |
| trace | first | rigid | 10 | 40 | 1.00 | 128 | 143 | 238 | 0.33 | 0.15 |
| trace | first | width 10 % | 4.4 | 12 | 1.00 | 258 | 303 | 374 | 0.17 | 0.00 |
| trace | first | width 10 % | 8.7 | 12 | 1.00 | 130 | 153 | 189 | 0.17 | 0.17 |
| trace | first | width 10 % | 10 | 12 | 1.00 | 113 | 133 | 165 | 0.17 | 0.17 |
| trace | first | width 20 % | 4.4 | 12 | 1.00 | 241 | 197 | 425 | 0.00 | 0.00 |
| trace | first | width 20 % | 8.7 | 12 | 1.00 | 122 | 100 | 215 | 0.25 | 0.00 |
| trace | first | width 20 % | 10 | 12 | 1.00 | 106 | 87 | 187 | 0.33 | 0.00 |
| trace | two | rigid | 4.4 | 40 | 0.82 | 460 | 428 | 939 | 0.03 | 0.03 |
| trace | two | rigid | 8.7 | 40 | 0.82 | 233 | 216 | 475 | 0.07 | 0.03 |
| trace | two | rigid | 10 | 40 | 0.82 | 203 | 188 | 413 | 0.10 | 0.03 |
| trace | two | width 10 % | 4.4 | 12 | 0.92 | 464 | 341 | 824 | 0.17 | 0.00 |
| trace | two | width 10 % | 8.7 | 12 | 0.92 | 235 | 172 | 417 | 0.17 | 0.17 |
| trace | two | width 10 % | 10 | 12 | 0.92 | 204 | 150 | 363 | 0.17 | 0.17 |
| trace | two | width 20 % | 4.4 | 12 | 0.75 | 406 | 378 | 669 | 0.08 | 0.08 |
| trace | two | width 20 % | 8.7 | 12 | 0.75 | 205 | 191 | 338 | 0.17 | 0.08 |
| trace | two | width 20 % | 10 | 12 | 0.75 | 178 | 166 | 294 | 0.17 | 0.08 |
| trace | change | rigid | 4.4 | 40 | 0.70 | 403 | 308 | 864 | 0.07 | 0.03 |
| trace | change | rigid | 8.7 | 40 | 0.70 | 204 | 156 | 437 | 0.10 | 0.07 |
| trace | change | rigid | 10 | 40 | 0.70 | 177 | 136 | 380 | 0.10 | 0.07 |
| trace | change | width 10 % | 4.4 | 12 | 0.75 | 474 | 332 | 851 | 0.08 | 0.00 |
| trace | change | width 10 % | 8.7 | 12 | 0.75 | 240 | 168 | 430 | 0.25 | 0.08 |
| trace | change | width 10 % | 10 | 12 | 0.75 | 209 | 146 | 374 | 0.25 | 0.08 |
| trace | change | width 20 % | 4.4 | 12 | 0.83 | 324 | 460 | 534 | 0.00 | 0.00 |
| trace | change | width 20 % | 8.7 | 12 | 0.83 | 164 | 232 | 270 | 0.08 | 0.00 |
| trace | change | width 20 % | 10 | 12 | 0.83 | 142 | 202 | 235 | 0.08 | 0.00 |
| trace | blind | rigid | 4.4 | 40 | 1.00 | 276 | 294 | 484 | 0.17 | 0.10 |
| trace | blind | rigid | 8.7 | 40 | 1.00 | 140 | 148 | 245 | 0.20 | 0.17 |
| trace | blind | rigid | 10 | 40 | 1.00 | 122 | 129 | 213 | 0.25 | 0.17 |
| trace | blind | width 10 % | 4.4 | 12 | 1.00 | 251 | 277 | 371 | 0.08 | 0.00 |
| trace | blind | width 10 % | 8.7 | 12 | 1.00 | 127 | 140 | 188 | 0.17 | 0.08 |
| trace | blind | width 10 % | 10 | 12 | 1.00 | 110 | 122 | 163 | 0.17 | 0.08 |
| trace | blind | width 20 % | 4.4 | 12 | 1.00 | 311 | 354 | 490 | 0.33 | 0.17 |
| trace | blind | width 20 % | 8.7 | 12 | 1.00 | 157 | 179 | 248 | 0.33 | 0.33 |
| trace | blind | width 20 % | 10 | 12 | 1.00 | 137 | 156 | 216 | 0.42 | 0.33 |
| second | first | rigid | 4.4 | 40 | 1.00 | 269 | 282 | 484 | 0.15 | 0.07 |
| second | first | rigid | 8.7 | 40 | 1.00 | 136 | 143 | 245 | 0.25 | 0.15 |
| second | first | rigid | 10 | 40 | 1.00 | 118 | 124 | 213 | 0.30 | 0.15 |
| second | first | width 10 % | 4.4 | 12 | 1.00 | 211 | 231 | 303 | 0.17 | 0.00 |
| second | first | width 10 % | 8.7 | 12 | 1.00 | 107 | 117 | 153 | 0.17 | 0.17 |
| second | first | width 10 % | 10 | 12 | 1.00 | 93 | 102 | 133 | 0.17 | 0.17 |
| second | first | width 20 % | 4.4 | 12 | 1.00 | 304 | 324 | 490 | 0.25 | 0.17 |
| second | first | width 20 % | 8.7 | 12 | 1.00 | 154 | 164 | 248 | 0.42 | 0.25 |
| second | first | width 20 % | 10 | 12 | 1.00 | 134 | 143 | 216 | 0.42 | 0.25 |
| second | two | rigid | 4.4 | 40 | 0.97 | 297 | 292 | 531 | 0.12 | 0.07 |
| second | two | rigid | 8.7 | 40 | 0.97 | 150 | 148 | 268 | 0.20 | 0.12 |
| second | two | rigid | 10 | 40 | 0.97 | 131 | 128 | 234 | 0.23 | 0.12 |
| second | two | width 10 % | 4.4 | 12 | 0.92 | 305 | 241 | 511 | 0.17 | 0.00 |
| second | two | width 10 % | 8.7 | 12 | 0.92 | 154 | 122 | 259 | 0.17 | 0.17 |
| second | two | width 10 % | 10 | 12 | 0.92 | 134 | 106 | 225 | 0.17 | 0.17 |
| second | two | width 20 % | 4.4 | 12 | 1.00 | 309 | 330 | 453 | 0.08 | 0.08 |
| second | two | width 20 % | 8.7 | 12 | 1.00 | 156 | 167 | 229 | 0.25 | 0.08 |
| second | two | width 20 % | 10 | 12 | 1.00 | 136 | 145 | 200 | 0.25 | 0.08 |
| second | change | rigid | 4.4 | 40 | 0.97 | 319 | 357 | 531 | 0.12 | 0.07 |
| second | change | rigid | 8.7 | 40 | 0.97 | 161 | 181 | 268 | 0.20 | 0.12 |
| second | change | rigid | 10 | 40 | 0.97 | 140 | 157 | 234 | 0.25 | 0.12 |
| second | change | width 10 % | 4.4 | 12 | 1.00 | 243 | 234 | 381 | 0.17 | 0.00 |
| second | change | width 10 % | 8.7 | 12 | 1.00 | 123 | 119 | 193 | 0.25 | 0.17 |
| second | change | width 10 % | 10 | 12 | 1.00 | 107 | 103 | 168 | 0.25 | 0.17 |
| second | change | width 20 % | 4.4 | 12 | 1.00 | 294 | 324 | 432 | 0.08 | 0.08 |
| second | change | width 20 % | 8.7 | 12 | 1.00 | 149 | 164 | 218 | 0.25 | 0.08 |
| second | change | width 20 % | 10 | 12 | 1.00 | 129 | 143 | 190 | 0.33 | 0.08 |

## Edge error by profile, km

| profile | setting | rule | passes | found | bias | std |
|---|---|---|---|---|---|---|
| eq_evening_max | trace | first | 80 | 1.00 | -109.5 | 60.8 |
| eq_evening_max | trace | two | 80 | 0.90 | -50.9 | 87.1 |
| eq_evening_max | trace | change | 80 | 0.84 | -44.9 | 88.6 |
| eq_evening_max | second | first | 80 | 1.00 | -133.9 | 52.8 |
| eq_evening_max | second | two | 80 | 0.99 | -113.0 | 66.4 |
| eq_evening_max | second | change | 80 | 0.99 | -111.4 | 73.0 |

## Check of the rigid shortcut: the second pass again with the depletion moved

* `trace`: the same flag in 0.75 of 36 ionograms, the same edge in 0.00 of 4 passes.
* `second`: the same flag in 0.72 of 36 ionograms, the same edge in 0.50 of 4 passes.

---

Run 2026-12-30T06:33:03+00:00.  Provenance is in `manifest.json` next to this file.  Rerunning `tss study wp5_route_two_walls` from the same commit and the same configuration reproduces it.
