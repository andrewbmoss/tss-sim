# wp5_route_two_walls

WP5 P6c: the entry edge of a depletion from the sweep sequence, and the drift from two passes

Status: **implemented**.  Work packages: WP5.  Claims: C3.  Requirements: SCI-23.

# wp5_route_two_walls: the entry edge of a depletion from two passes

972 ionograms on 18 workers, 22.0 min wall, 22.2 CPU-s each.  Sweep 4.26 s, 32.0 km apart.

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
| trace | 0.41 | 0.47 | 0.42 | 0.57 | 0.46 | 0.51 | 0.68 | 0.59 | 0.68 | 0.57 | 0.70 | 0.71 | 0.63 |
| second | 0.82 | 0.82 | 0.73 | 0.82 | 0.82 | 0.81 | 0.86 | 0.81 | 0.95 | 0.84 | 0.87 | 0.96 | 1.00 |

Edge error of one pass, km.

| setting | rule | passes | found | bias | std | robust | 95th |
|---|---|---|---|---|---|---|---|
| trace | first | 80 | 1.00 | -111.9 | 60.5 | 66.2 | 205.6 |
| trace | two | 80 | 0.94 | -51.7 | 92.1 | 83.2 | 191.4 |
| trace | change | 80 | 0.88 | -50.2 | 89.3 | 83.7 | 191.6 |
| trace | blind | 80 | 1.00 | -2.5 | 49.9 | 61.0 | 77.3 |
| second | first | 80 | 1.00 | -140.7 | 49.2 | 63.6 | 216.9 |
| second | two | 80 | 1.00 | -121.1 | 68.5 | 66.6 | 215.6 |
| second | change | 80 | 0.99 | -117.8 | 68.0 | 63.7 | 213.6 |

Drift error of a pair, m/s.

| setting | rule | case | dt (min) | pairs | both found | std | 68th | 95th | within 50 of all | within 25 |
|---|---|---|---|---|---|---|---|---|---|---|
| trace | first | rigid | 4.4 | 40 | 1.00 | 324 | 338 | 658 | 0.17 | 0.07 |
| trace | first | rigid | 8.7 | 40 | 1.00 | 164 | 171 | 333 | 0.25 | 0.17 |
| trace | first | rigid | 10 | 40 | 1.00 | 143 | 149 | 289 | 0.25 | 0.17 |
| trace | first | width 10 % | 4.4 | 12 | 1.00 | 320 | 287 | 620 | 0.33 | 0.00 |
| trace | first | width 10 % | 8.7 | 12 | 1.00 | 162 | 145 | 314 | 0.42 | 0.33 |
| trace | first | width 10 % | 10 | 12 | 1.00 | 141 | 126 | 273 | 0.42 | 0.33 |
| trace | first | width 20 % | 4.4 | 12 | 1.00 | 251 | 274 | 428 | 0.17 | 0.08 |
| trace | first | width 20 % | 8.7 | 12 | 1.00 | 127 | 139 | 216 | 0.42 | 0.17 |
| trace | first | width 20 % | 10 | 12 | 1.00 | 111 | 121 | 188 | 0.50 | 0.17 |
| trace | two | rigid | 4.4 | 40 | 0.88 | 443 | 554 | 748 | 0.07 | 0.03 |
| trace | two | rigid | 8.7 | 40 | 0.88 | 224 | 280 | 378 | 0.15 | 0.07 |
| trace | two | rigid | 10 | 40 | 0.88 | 195 | 244 | 329 | 0.15 | 0.10 |
| trace | two | width 10 % | 4.4 | 12 | 0.92 | 319 | 216 | 630 | 0.25 | 0.00 |
| trace | two | width 10 % | 8.7 | 12 | 0.92 | 161 | 109 | 319 | 0.25 | 0.25 |
| trace | two | width 10 % | 10 | 12 | 0.92 | 140 | 95 | 277 | 0.33 | 0.25 |
| trace | two | width 20 % | 4.4 | 12 | 0.92 | 424 | 361 | 834 | 0.00 | 0.00 |
| trace | two | width 20 % | 8.7 | 12 | 0.92 | 214 | 183 | 422 | 0.17 | 0.00 |
| trace | two | width 20 % | 10 | 12 | 0.92 | 187 | 159 | 367 | 0.17 | 0.00 |
| trace | change | rigid | 4.4 | 40 | 0.80 | 401 | 483 | 647 | 0.10 | 0.05 |
| trace | change | rigid | 8.7 | 40 | 0.80 | 203 | 244 | 327 | 0.20 | 0.10 |
| trace | change | rigid | 10 | 40 | 0.80 | 177 | 212 | 285 | 0.23 | 0.12 |
| trace | change | width 10 % | 4.4 | 12 | 0.75 | 239 | 196 | 592 | 0.33 | 0.08 |
| trace | change | width 10 % | 8.7 | 12 | 0.75 | 121 | 99 | 300 | 0.42 | 0.33 |
| trace | change | width 10 % | 10 | 12 | 0.75 | 105 | 86 | 261 | 0.42 | 0.33 |
| trace | change | width 20 % | 4.4 | 12 | 0.92 | 401 | 403 | 714 | 0.17 | 0.08 |
| trace | change | width 20 % | 8.7 | 12 | 0.92 | 203 | 204 | 361 | 0.17 | 0.17 |
| trace | change | width 20 % | 10 | 12 | 0.92 | 177 | 177 | 314 | 0.17 | 0.17 |
| trace | blind | rigid | 4.4 | 40 | 1.00 | 276 | 294 | 484 | 0.17 | 0.10 |
| trace | blind | rigid | 8.7 | 40 | 1.00 | 140 | 148 | 245 | 0.20 | 0.17 |
| trace | blind | rigid | 10 | 40 | 1.00 | 122 | 129 | 213 | 0.25 | 0.17 |
| trace | blind | width 10 % | 4.4 | 12 | 1.00 | 251 | 277 | 371 | 0.08 | 0.00 |
| trace | blind | width 10 % | 8.7 | 12 | 1.00 | 127 | 140 | 188 | 0.17 | 0.08 |
| trace | blind | width 10 % | 10 | 12 | 1.00 | 110 | 122 | 163 | 0.17 | 0.08 |
| trace | blind | width 20 % | 4.4 | 12 | 1.00 | 311 | 354 | 490 | 0.33 | 0.17 |
| trace | blind | width 20 % | 8.7 | 12 | 1.00 | 157 | 179 | 248 | 0.33 | 0.33 |
| trace | blind | width 20 % | 10 | 12 | 1.00 | 137 | 156 | 216 | 0.42 | 0.33 |
| second | first | rigid | 4.4 | 40 | 1.00 | 277 | 288 | 484 | 0.20 | 0.10 |
| second | first | rigid | 8.7 | 40 | 1.00 | 140 | 146 | 245 | 0.23 | 0.20 |
| second | first | rigid | 10 | 40 | 1.00 | 122 | 127 | 213 | 0.28 | 0.20 |
| second | first | width 10 % | 4.4 | 12 | 1.00 | 252 | 250 | 424 | 0.17 | 0.00 |
| second | first | width 10 % | 8.7 | 12 | 1.00 | 127 | 127 | 214 | 0.25 | 0.17 |
| second | first | width 10 % | 10 | 12 | 1.00 | 111 | 110 | 186 | 0.25 | 0.17 |
| second | first | width 20 % | 4.4 | 12 | 1.00 | 302 | 354 | 490 | 0.33 | 0.17 |
| second | first | width 20 % | 8.7 | 12 | 1.00 | 153 | 179 | 248 | 0.33 | 0.33 |
| second | first | width 20 % | 10 | 12 | 1.00 | 133 | 156 | 216 | 0.42 | 0.33 |
| second | two | rigid | 4.4 | 40 | 1.00 | 389 | 357 | 817 | 0.15 | 0.07 |
| second | two | rigid | 8.7 | 40 | 1.00 | 197 | 180 | 413 | 0.20 | 0.15 |
| second | two | rigid | 10 | 40 | 1.00 | 171 | 157 | 359 | 0.23 | 0.17 |
| second | two | width 10 % | 4.4 | 12 | 1.00 | 193 | 170 | 327 | 0.25 | 0.08 |
| second | two | width 10 % | 8.7 | 12 | 1.00 | 98 | 86 | 165 | 0.42 | 0.25 |
| second | two | width 10 % | 10 | 12 | 1.00 | 85 | 75 | 144 | 0.42 | 0.33 |
| second | two | width 20 % | 4.4 | 12 | 1.00 | 419 | 387 | 778 | 0.33 | 0.17 |
| second | two | width 20 % | 8.7 | 12 | 1.00 | 212 | 196 | 394 | 0.33 | 0.33 |
| second | two | width 20 % | 10 | 12 | 1.00 | 184 | 170 | 342 | 0.42 | 0.33 |
| second | change | rigid | 4.4 | 40 | 0.97 | 368 | 292 | 622 | 0.12 | 0.05 |
| second | change | rigid | 8.7 | 40 | 0.97 | 186 | 148 | 315 | 0.20 | 0.12 |
| second | change | rigid | 10 | 40 | 0.97 | 162 | 129 | 274 | 0.23 | 0.12 |
| second | change | width 10 % | 4.4 | 12 | 1.00 | 318 | 251 | 619 | 0.17 | 0.00 |
| second | change | width 10 % | 8.7 | 12 | 1.00 | 161 | 127 | 313 | 0.25 | 0.17 |
| second | change | width 10 % | 10 | 12 | 1.00 | 140 | 110 | 272 | 0.25 | 0.17 |
| second | change | width 20 % | 4.4 | 12 | 1.00 | 287 | 324 | 466 | 0.33 | 0.17 |
| second | change | width 20 % | 8.7 | 12 | 1.00 | 145 | 164 | 236 | 0.33 | 0.33 |
| second | change | width 20 % | 10 | 12 | 1.00 | 126 | 143 | 205 | 0.42 | 0.33 |

## The six profiles pooled

Share of sweeps flagged, by place (0 is the sweep at the edge).

| setting | -6 | -5 | -4 | -3 | -2 | -1 | +0 | +1 | +2 | +3 | +4 | +5 | +6 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| sweeps counted | 17 | 34 | 52 | 61 | 80 | 80 | 80 | 80 | 80 | 63 | 46 | 28 | 19 |
| trace | 0.41 | 0.47 | 0.42 | 0.57 | 0.46 | 0.51 | 0.68 | 0.59 | 0.68 | 0.57 | 0.70 | 0.71 | 0.63 |
| second | 0.82 | 0.82 | 0.73 | 0.82 | 0.82 | 0.81 | 0.86 | 0.81 | 0.95 | 0.84 | 0.87 | 0.96 | 1.00 |

Edge error of one pass, km.

| setting | rule | passes | found | bias | std | robust | 95th |
|---|---|---|---|---|---|---|---|
| trace | first | 80 | 1.00 | -111.9 | 60.5 | 66.2 | 205.6 |
| trace | two | 80 | 0.94 | -51.7 | 92.1 | 83.2 | 191.4 |
| trace | change | 80 | 0.88 | -50.2 | 89.3 | 83.7 | 191.6 |
| trace | blind | 80 | 1.00 | -2.5 | 49.9 | 61.0 | 77.3 |
| second | first | 80 | 1.00 | -140.7 | 49.2 | 63.6 | 216.9 |
| second | two | 80 | 1.00 | -121.1 | 68.5 | 66.6 | 215.6 |
| second | change | 80 | 0.99 | -117.8 | 68.0 | 63.7 | 213.6 |

Drift error of a pair, m/s.

| setting | rule | case | dt (min) | pairs | both found | std | 68th | 95th | within 50 of all | within 25 |
|---|---|---|---|---|---|---|---|---|---|---|
| trace | first | rigid | 4.4 | 40 | 1.00 | 324 | 338 | 658 | 0.17 | 0.07 |
| trace | first | rigid | 8.7 | 40 | 1.00 | 164 | 171 | 333 | 0.25 | 0.17 |
| trace | first | rigid | 10 | 40 | 1.00 | 143 | 149 | 289 | 0.25 | 0.17 |
| trace | first | width 10 % | 4.4 | 12 | 1.00 | 320 | 287 | 620 | 0.33 | 0.00 |
| trace | first | width 10 % | 8.7 | 12 | 1.00 | 162 | 145 | 314 | 0.42 | 0.33 |
| trace | first | width 10 % | 10 | 12 | 1.00 | 141 | 126 | 273 | 0.42 | 0.33 |
| trace | first | width 20 % | 4.4 | 12 | 1.00 | 251 | 274 | 428 | 0.17 | 0.08 |
| trace | first | width 20 % | 8.7 | 12 | 1.00 | 127 | 139 | 216 | 0.42 | 0.17 |
| trace | first | width 20 % | 10 | 12 | 1.00 | 111 | 121 | 188 | 0.50 | 0.17 |
| trace | two | rigid | 4.4 | 40 | 0.88 | 443 | 554 | 748 | 0.07 | 0.03 |
| trace | two | rigid | 8.7 | 40 | 0.88 | 224 | 280 | 378 | 0.15 | 0.07 |
| trace | two | rigid | 10 | 40 | 0.88 | 195 | 244 | 329 | 0.15 | 0.10 |
| trace | two | width 10 % | 4.4 | 12 | 0.92 | 319 | 216 | 630 | 0.25 | 0.00 |
| trace | two | width 10 % | 8.7 | 12 | 0.92 | 161 | 109 | 319 | 0.25 | 0.25 |
| trace | two | width 10 % | 10 | 12 | 0.92 | 140 | 95 | 277 | 0.33 | 0.25 |
| trace | two | width 20 % | 4.4 | 12 | 0.92 | 424 | 361 | 834 | 0.00 | 0.00 |
| trace | two | width 20 % | 8.7 | 12 | 0.92 | 214 | 183 | 422 | 0.17 | 0.00 |
| trace | two | width 20 % | 10 | 12 | 0.92 | 187 | 159 | 367 | 0.17 | 0.00 |
| trace | change | rigid | 4.4 | 40 | 0.80 | 401 | 483 | 647 | 0.10 | 0.05 |
| trace | change | rigid | 8.7 | 40 | 0.80 | 203 | 244 | 327 | 0.20 | 0.10 |
| trace | change | rigid | 10 | 40 | 0.80 | 177 | 212 | 285 | 0.23 | 0.12 |
| trace | change | width 10 % | 4.4 | 12 | 0.75 | 239 | 196 | 592 | 0.33 | 0.08 |
| trace | change | width 10 % | 8.7 | 12 | 0.75 | 121 | 99 | 300 | 0.42 | 0.33 |
| trace | change | width 10 % | 10 | 12 | 0.75 | 105 | 86 | 261 | 0.42 | 0.33 |
| trace | change | width 20 % | 4.4 | 12 | 0.92 | 401 | 403 | 714 | 0.17 | 0.08 |
| trace | change | width 20 % | 8.7 | 12 | 0.92 | 203 | 204 | 361 | 0.17 | 0.17 |
| trace | change | width 20 % | 10 | 12 | 0.92 | 177 | 177 | 314 | 0.17 | 0.17 |
| trace | blind | rigid | 4.4 | 40 | 1.00 | 276 | 294 | 484 | 0.17 | 0.10 |
| trace | blind | rigid | 8.7 | 40 | 1.00 | 140 | 148 | 245 | 0.20 | 0.17 |
| trace | blind | rigid | 10 | 40 | 1.00 | 122 | 129 | 213 | 0.25 | 0.17 |
| trace | blind | width 10 % | 4.4 | 12 | 1.00 | 251 | 277 | 371 | 0.08 | 0.00 |
| trace | blind | width 10 % | 8.7 | 12 | 1.00 | 127 | 140 | 188 | 0.17 | 0.08 |
| trace | blind | width 10 % | 10 | 12 | 1.00 | 110 | 122 | 163 | 0.17 | 0.08 |
| trace | blind | width 20 % | 4.4 | 12 | 1.00 | 311 | 354 | 490 | 0.33 | 0.17 |
| trace | blind | width 20 % | 8.7 | 12 | 1.00 | 157 | 179 | 248 | 0.33 | 0.33 |
| trace | blind | width 20 % | 10 | 12 | 1.00 | 137 | 156 | 216 | 0.42 | 0.33 |
| second | first | rigid | 4.4 | 40 | 1.00 | 277 | 288 | 484 | 0.20 | 0.10 |
| second | first | rigid | 8.7 | 40 | 1.00 | 140 | 146 | 245 | 0.23 | 0.20 |
| second | first | rigid | 10 | 40 | 1.00 | 122 | 127 | 213 | 0.28 | 0.20 |
| second | first | width 10 % | 4.4 | 12 | 1.00 | 252 | 250 | 424 | 0.17 | 0.00 |
| second | first | width 10 % | 8.7 | 12 | 1.00 | 127 | 127 | 214 | 0.25 | 0.17 |
| second | first | width 10 % | 10 | 12 | 1.00 | 111 | 110 | 186 | 0.25 | 0.17 |
| second | first | width 20 % | 4.4 | 12 | 1.00 | 302 | 354 | 490 | 0.33 | 0.17 |
| second | first | width 20 % | 8.7 | 12 | 1.00 | 153 | 179 | 248 | 0.33 | 0.33 |
| second | first | width 20 % | 10 | 12 | 1.00 | 133 | 156 | 216 | 0.42 | 0.33 |
| second | two | rigid | 4.4 | 40 | 1.00 | 389 | 357 | 817 | 0.15 | 0.07 |
| second | two | rigid | 8.7 | 40 | 1.00 | 197 | 180 | 413 | 0.20 | 0.15 |
| second | two | rigid | 10 | 40 | 1.00 | 171 | 157 | 359 | 0.23 | 0.17 |
| second | two | width 10 % | 4.4 | 12 | 1.00 | 193 | 170 | 327 | 0.25 | 0.08 |
| second | two | width 10 % | 8.7 | 12 | 1.00 | 98 | 86 | 165 | 0.42 | 0.25 |
| second | two | width 10 % | 10 | 12 | 1.00 | 85 | 75 | 144 | 0.42 | 0.33 |
| second | two | width 20 % | 4.4 | 12 | 1.00 | 419 | 387 | 778 | 0.33 | 0.17 |
| second | two | width 20 % | 8.7 | 12 | 1.00 | 212 | 196 | 394 | 0.33 | 0.33 |
| second | two | width 20 % | 10 | 12 | 1.00 | 184 | 170 | 342 | 0.42 | 0.33 |
| second | change | rigid | 4.4 | 40 | 0.97 | 368 | 292 | 622 | 0.12 | 0.05 |
| second | change | rigid | 8.7 | 40 | 0.97 | 186 | 148 | 315 | 0.20 | 0.12 |
| second | change | rigid | 10 | 40 | 0.97 | 162 | 129 | 274 | 0.23 | 0.12 |
| second | change | width 10 % | 4.4 | 12 | 1.00 | 318 | 251 | 619 | 0.17 | 0.00 |
| second | change | width 10 % | 8.7 | 12 | 1.00 | 161 | 127 | 313 | 0.25 | 0.17 |
| second | change | width 10 % | 10 | 12 | 1.00 | 140 | 110 | 272 | 0.25 | 0.17 |
| second | change | width 20 % | 4.4 | 12 | 1.00 | 287 | 324 | 466 | 0.33 | 0.17 |
| second | change | width 20 % | 8.7 | 12 | 1.00 | 145 | 164 | 236 | 0.33 | 0.33 |
| second | change | width 20 % | 10 | 12 | 1.00 | 126 | 143 | 205 | 0.42 | 0.33 |

## Edge error by profile, km

| profile | setting | rule | passes | found | bias | std |
|---|---|---|---|---|---|---|
| eq_evening_max | trace | first | 80 | 1.00 | -111.9 | 60.5 |
| eq_evening_max | trace | two | 80 | 0.94 | -51.7 | 92.1 |
| eq_evening_max | trace | change | 80 | 0.88 | -50.2 | 89.3 |
| eq_evening_max | second | first | 80 | 1.00 | -140.7 | 49.2 |
| eq_evening_max | second | two | 80 | 1.00 | -121.1 | 68.5 |
| eq_evening_max | second | change | 80 | 0.99 | -117.8 | 68.0 |

## Check of the rigid shortcut: the second pass again with the depletion moved

* `trace`: the same flag in 0.78 of 36 ionograms, the same edge in 0.50 of 4 passes.
* `second`: the same flag in 0.81 of 36 ionograms, the same edge in 0.50 of 4 passes.

---

Run 2026-12-27T17:34:53+00:00.  Provenance is in `manifest.json` next to this file.  Rerunning `tss study wp5_route_two_walls` from the same commit and the same configuration reproduces it.
