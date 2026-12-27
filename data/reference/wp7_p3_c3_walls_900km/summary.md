# wp5_route_two_walls

WP5 P6c: the entry edge of a depletion from the sweep sequence, and the drift from two passes

Status: **implemented**.  Work packages: WP5.  Claims: C3.  Requirements: SCI-23.

# wp5_route_two_walls: the entry edge of a depletion from two passes

972 ionograms on 18 workers, 21.3 min wall, 21.9 CPU-s each.  Sweep 4.26 s, 32.0 km apart.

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
| trace | 0.24 | 0.26 | 0.25 | 0.28 | 0.24 | 0.17 | 0.36 | 0.46 | 0.47 | 0.43 | 0.52 | 0.43 | 0.58 |
| second | 0.35 | 0.41 | 0.44 | 0.41 | 0.40 | 0.40 | 0.55 | 0.64 | 0.72 | 0.75 | 0.65 | 0.75 | 0.68 |

Edge error of one pass, km.

| setting | rule | passes | found | bias | std | robust | 95th |
|---|---|---|---|---|---|---|---|
| trace | first | 80 | 0.90 | -71.6 | 82.1 | 104.1 | 197.6 |
| trace | two | 80 | 0.62 | -25.6 | 99.2 | 97.1 | 199.4 |
| trace | change | 80 | 0.68 | 3.3 | 74.9 | 58.3 | 148.6 |
| trace | blind | 80 | 1.00 | -2.5 | 49.9 | 61.0 | 77.3 |
| second | first | 80 | 0.91 | -104.4 | 74.1 | 70.8 | 212.1 |
| second | two | 80 | 0.81 | -59.9 | 86.4 | 93.9 | 187.4 |
| second | change | 80 | 0.82 | -39.2 | 92.5 | 96.0 | 190.4 |

Drift error of a pair, m/s.

| setting | rule | case | dt (min) | pairs | both found | std | 68th | 95th | within 50 of all | within 25 |
|---|---|---|---|---|---|---|---|---|---|---|
| trace | first | rigid | 4.4 | 40 | 0.80 | 376 | 411 | 729 | 0.07 | 0.03 |
| trace | first | rigid | 8.7 | 40 | 0.80 | 190 | 208 | 368 | 0.07 | 0.07 |
| trace | first | rigid | 10 | 40 | 0.80 | 165 | 181 | 321 | 0.17 | 0.07 |
| trace | first | width 10 % | 4.4 | 12 | 0.83 | 365 | 334 | 620 | 0.08 | 0.08 |
| trace | first | width 10 % | 8.7 | 12 | 0.83 | 185 | 169 | 313 | 0.08 | 0.08 |
| trace | first | width 10 % | 10 | 12 | 0.83 | 161 | 147 | 273 | 0.17 | 0.08 |
| trace | first | width 20 % | 4.4 | 12 | 0.83 | 487 | 328 | 902 | 0.17 | 0.08 |
| trace | first | width 20 % | 8.7 | 12 | 0.83 | 246 | 166 | 456 | 0.25 | 0.17 |
| trace | first | width 20 % | 10 | 12 | 0.83 | 214 | 144 | 397 | 0.33 | 0.17 |
| trace | two | rigid | 4.4 | 40 | 0.42 | 535 | 566 | 910 | 0.03 | 0.00 |
| trace | two | rigid | 8.7 | 40 | 0.42 | 270 | 286 | 460 | 0.05 | 0.03 |
| trace | two | rigid | 10 | 40 | 0.42 | 235 | 249 | 401 | 0.10 | 0.03 |
| trace | two | width 10 % | 4.4 | 12 | 0.50 | 449 | 527 | 633 | 0.08 | 0.00 |
| trace | two | width 10 % | 8.7 | 12 | 0.50 | 227 | 267 | 320 | 0.08 | 0.08 |
| trace | two | width 10 % | 10 | 12 | 0.50 | 198 | 232 | 279 | 0.08 | 0.08 |
| trace | two | width 20 % | 4.4 | 12 | 0.50 | 757 | 813 | 1100 | 0.00 | 0.00 |
| trace | two | width 20 % | 8.7 | 12 | 0.50 | 383 | 411 | 556 | 0.00 | 0.00 |
| trace | two | width 20 % | 10 | 12 | 0.50 | 333 | 358 | 484 | 0.08 | 0.00 |
| trace | change | rigid | 4.4 | 40 | 0.53 | 373 | 405 | 705 | 0.07 | 0.00 |
| trace | change | rigid | 8.7 | 40 | 0.53 | 189 | 205 | 356 | 0.10 | 0.07 |
| trace | change | rigid | 10 | 40 | 0.53 | 164 | 178 | 310 | 0.12 | 0.07 |
| trace | change | width 10 % | 4.4 | 12 | 0.67 | 345 | 423 | 542 | 0.00 | 0.00 |
| trace | change | width 10 % | 8.7 | 12 | 0.67 | 174 | 214 | 274 | 0.17 | 0.00 |
| trace | change | width 10 % | 10 | 12 | 0.67 | 152 | 186 | 239 | 0.17 | 0.00 |
| trace | change | width 20 % | 4.4 | 12 | 0.58 | 541 | 705 | 724 | 0.00 | 0.00 |
| trace | change | width 20 % | 8.7 | 12 | 0.58 | 273 | 356 | 366 | 0.08 | 0.00 |
| trace | change | width 20 % | 10 | 12 | 0.58 | 238 | 310 | 318 | 0.08 | 0.00 |
| trace | blind | rigid | 4.4 | 40 | 1.00 | 276 | 294 | 484 | 0.17 | 0.10 |
| trace | blind | rigid | 8.7 | 40 | 1.00 | 140 | 148 | 245 | 0.20 | 0.17 |
| trace | blind | rigid | 10 | 40 | 1.00 | 122 | 129 | 213 | 0.25 | 0.17 |
| trace | blind | width 10 % | 4.4 | 12 | 1.00 | 251 | 277 | 371 | 0.08 | 0.00 |
| trace | blind | width 10 % | 8.7 | 12 | 1.00 | 127 | 140 | 188 | 0.17 | 0.08 |
| trace | blind | width 10 % | 10 | 12 | 1.00 | 110 | 122 | 163 | 0.17 | 0.08 |
| trace | blind | width 20 % | 4.4 | 12 | 1.00 | 311 | 354 | 490 | 0.33 | 0.17 |
| trace | blind | width 20 % | 8.7 | 12 | 1.00 | 157 | 179 | 248 | 0.33 | 0.33 |
| trace | blind | width 20 % | 10 | 12 | 1.00 | 137 | 156 | 216 | 0.42 | 0.33 |
| second | first | rigid | 4.4 | 40 | 0.90 | 365 | 321 | 741 | 0.07 | 0.03 |
| second | first | rigid | 8.7 | 40 | 0.90 | 185 | 163 | 375 | 0.17 | 0.07 |
| second | first | rigid | 10 | 40 | 0.90 | 161 | 141 | 326 | 0.30 | 0.07 |
| second | first | width 10 % | 4.4 | 12 | 0.92 | 311 | 282 | 532 | 0.08 | 0.00 |
| second | first | width 10 % | 8.7 | 12 | 0.92 | 157 | 143 | 269 | 0.25 | 0.08 |
| second | first | width 10 % | 10 | 12 | 0.92 | 137 | 124 | 234 | 0.25 | 0.08 |
| second | first | width 20 % | 4.4 | 12 | 1.00 | 426 | 385 | 716 | 0.08 | 0.00 |
| second | first | width 20 % | 8.7 | 12 | 1.00 | 216 | 195 | 362 | 0.17 | 0.08 |
| second | first | width 20 % | 10 | 12 | 1.00 | 188 | 170 | 315 | 0.25 | 0.08 |
| second | two | rigid | 4.4 | 40 | 0.75 | 386 | 357 | 665 | 0.03 | 0.03 |
| second | two | rigid | 8.7 | 40 | 0.75 | 195 | 181 | 336 | 0.12 | 0.03 |
| second | two | rigid | 10 | 40 | 0.75 | 170 | 157 | 293 | 0.20 | 0.03 |
| second | two | width 10 % | 4.4 | 12 | 0.83 | 450 | 532 | 693 | 0.08 | 0.00 |
| second | two | width 10 % | 8.7 | 12 | 0.83 | 227 | 269 | 351 | 0.17 | 0.08 |
| second | two | width 10 % | 10 | 12 | 0.83 | 198 | 234 | 305 | 0.17 | 0.08 |
| second | two | width 20 % | 4.4 | 12 | 0.83 | 429 | 373 | 809 | 0.08 | 0.00 |
| second | two | width 20 % | 8.7 | 12 | 0.83 | 217 | 188 | 409 | 0.17 | 0.08 |
| second | two | width 20 % | 10 | 12 | 0.83 | 189 | 164 | 356 | 0.25 | 0.17 |
| second | change | rigid | 4.4 | 40 | 0.78 | 353 | 354 | 583 | 0.03 | 0.00 |
| second | change | rigid | 8.7 | 40 | 0.78 | 179 | 179 | 295 | 0.17 | 0.03 |
| second | change | rigid | 10 | 40 | 0.78 | 155 | 156 | 257 | 0.25 | 0.05 |
| second | change | width 10 % | 4.4 | 12 | 0.92 | 338 | 217 | 659 | 0.08 | 0.00 |
| second | change | width 10 % | 8.7 | 12 | 0.92 | 171 | 110 | 333 | 0.25 | 0.08 |
| second | change | width 10 % | 10 | 12 | 0.92 | 149 | 95 | 290 | 0.25 | 0.17 |
| second | change | width 20 % | 4.4 | 12 | 0.75 | 323 | 327 | 552 | 0.17 | 0.00 |
| second | change | width 20 % | 8.7 | 12 | 0.75 | 164 | 165 | 279 | 0.17 | 0.17 |
| second | change | width 20 % | 10 | 12 | 0.75 | 142 | 144 | 243 | 0.25 | 0.17 |

## The six profiles pooled

Share of sweeps flagged, by place (0 is the sweep at the edge).

| setting | -6 | -5 | -4 | -3 | -2 | -1 | +0 | +1 | +2 | +3 | +4 | +5 | +6 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| sweeps counted | 17 | 34 | 52 | 61 | 80 | 80 | 80 | 80 | 80 | 63 | 46 | 28 | 19 |
| trace | 0.24 | 0.26 | 0.25 | 0.28 | 0.24 | 0.17 | 0.36 | 0.46 | 0.47 | 0.43 | 0.52 | 0.43 | 0.58 |
| second | 0.35 | 0.41 | 0.44 | 0.41 | 0.40 | 0.40 | 0.55 | 0.64 | 0.72 | 0.75 | 0.65 | 0.75 | 0.68 |

Edge error of one pass, km.

| setting | rule | passes | found | bias | std | robust | 95th |
|---|---|---|---|---|---|---|---|
| trace | first | 80 | 0.90 | -71.6 | 82.1 | 104.1 | 197.6 |
| trace | two | 80 | 0.62 | -25.6 | 99.2 | 97.1 | 199.4 |
| trace | change | 80 | 0.68 | 3.3 | 74.9 | 58.3 | 148.6 |
| trace | blind | 80 | 1.00 | -2.5 | 49.9 | 61.0 | 77.3 |
| second | first | 80 | 0.91 | -104.4 | 74.1 | 70.8 | 212.1 |
| second | two | 80 | 0.81 | -59.9 | 86.4 | 93.9 | 187.4 |
| second | change | 80 | 0.82 | -39.2 | 92.5 | 96.0 | 190.4 |

Drift error of a pair, m/s.

| setting | rule | case | dt (min) | pairs | both found | std | 68th | 95th | within 50 of all | within 25 |
|---|---|---|---|---|---|---|---|---|---|---|
| trace | first | rigid | 4.4 | 40 | 0.80 | 376 | 411 | 729 | 0.07 | 0.03 |
| trace | first | rigid | 8.7 | 40 | 0.80 | 190 | 208 | 368 | 0.07 | 0.07 |
| trace | first | rigid | 10 | 40 | 0.80 | 165 | 181 | 321 | 0.17 | 0.07 |
| trace | first | width 10 % | 4.4 | 12 | 0.83 | 365 | 334 | 620 | 0.08 | 0.08 |
| trace | first | width 10 % | 8.7 | 12 | 0.83 | 185 | 169 | 313 | 0.08 | 0.08 |
| trace | first | width 10 % | 10 | 12 | 0.83 | 161 | 147 | 273 | 0.17 | 0.08 |
| trace | first | width 20 % | 4.4 | 12 | 0.83 | 487 | 328 | 902 | 0.17 | 0.08 |
| trace | first | width 20 % | 8.7 | 12 | 0.83 | 246 | 166 | 456 | 0.25 | 0.17 |
| trace | first | width 20 % | 10 | 12 | 0.83 | 214 | 144 | 397 | 0.33 | 0.17 |
| trace | two | rigid | 4.4 | 40 | 0.42 | 535 | 566 | 910 | 0.03 | 0.00 |
| trace | two | rigid | 8.7 | 40 | 0.42 | 270 | 286 | 460 | 0.05 | 0.03 |
| trace | two | rigid | 10 | 40 | 0.42 | 235 | 249 | 401 | 0.10 | 0.03 |
| trace | two | width 10 % | 4.4 | 12 | 0.50 | 449 | 527 | 633 | 0.08 | 0.00 |
| trace | two | width 10 % | 8.7 | 12 | 0.50 | 227 | 267 | 320 | 0.08 | 0.08 |
| trace | two | width 10 % | 10 | 12 | 0.50 | 198 | 232 | 279 | 0.08 | 0.08 |
| trace | two | width 20 % | 4.4 | 12 | 0.50 | 757 | 813 | 1100 | 0.00 | 0.00 |
| trace | two | width 20 % | 8.7 | 12 | 0.50 | 383 | 411 | 556 | 0.00 | 0.00 |
| trace | two | width 20 % | 10 | 12 | 0.50 | 333 | 358 | 484 | 0.08 | 0.00 |
| trace | change | rigid | 4.4 | 40 | 0.53 | 373 | 405 | 705 | 0.07 | 0.00 |
| trace | change | rigid | 8.7 | 40 | 0.53 | 189 | 205 | 356 | 0.10 | 0.07 |
| trace | change | rigid | 10 | 40 | 0.53 | 164 | 178 | 310 | 0.12 | 0.07 |
| trace | change | width 10 % | 4.4 | 12 | 0.67 | 345 | 423 | 542 | 0.00 | 0.00 |
| trace | change | width 10 % | 8.7 | 12 | 0.67 | 174 | 214 | 274 | 0.17 | 0.00 |
| trace | change | width 10 % | 10 | 12 | 0.67 | 152 | 186 | 239 | 0.17 | 0.00 |
| trace | change | width 20 % | 4.4 | 12 | 0.58 | 541 | 705 | 724 | 0.00 | 0.00 |
| trace | change | width 20 % | 8.7 | 12 | 0.58 | 273 | 356 | 366 | 0.08 | 0.00 |
| trace | change | width 20 % | 10 | 12 | 0.58 | 238 | 310 | 318 | 0.08 | 0.00 |
| trace | blind | rigid | 4.4 | 40 | 1.00 | 276 | 294 | 484 | 0.17 | 0.10 |
| trace | blind | rigid | 8.7 | 40 | 1.00 | 140 | 148 | 245 | 0.20 | 0.17 |
| trace | blind | rigid | 10 | 40 | 1.00 | 122 | 129 | 213 | 0.25 | 0.17 |
| trace | blind | width 10 % | 4.4 | 12 | 1.00 | 251 | 277 | 371 | 0.08 | 0.00 |
| trace | blind | width 10 % | 8.7 | 12 | 1.00 | 127 | 140 | 188 | 0.17 | 0.08 |
| trace | blind | width 10 % | 10 | 12 | 1.00 | 110 | 122 | 163 | 0.17 | 0.08 |
| trace | blind | width 20 % | 4.4 | 12 | 1.00 | 311 | 354 | 490 | 0.33 | 0.17 |
| trace | blind | width 20 % | 8.7 | 12 | 1.00 | 157 | 179 | 248 | 0.33 | 0.33 |
| trace | blind | width 20 % | 10 | 12 | 1.00 | 137 | 156 | 216 | 0.42 | 0.33 |
| second | first | rigid | 4.4 | 40 | 0.90 | 365 | 321 | 741 | 0.07 | 0.03 |
| second | first | rigid | 8.7 | 40 | 0.90 | 185 | 163 | 375 | 0.17 | 0.07 |
| second | first | rigid | 10 | 40 | 0.90 | 161 | 141 | 326 | 0.30 | 0.07 |
| second | first | width 10 % | 4.4 | 12 | 0.92 | 311 | 282 | 532 | 0.08 | 0.00 |
| second | first | width 10 % | 8.7 | 12 | 0.92 | 157 | 143 | 269 | 0.25 | 0.08 |
| second | first | width 10 % | 10 | 12 | 0.92 | 137 | 124 | 234 | 0.25 | 0.08 |
| second | first | width 20 % | 4.4 | 12 | 1.00 | 426 | 385 | 716 | 0.08 | 0.00 |
| second | first | width 20 % | 8.7 | 12 | 1.00 | 216 | 195 | 362 | 0.17 | 0.08 |
| second | first | width 20 % | 10 | 12 | 1.00 | 188 | 170 | 315 | 0.25 | 0.08 |
| second | two | rigid | 4.4 | 40 | 0.75 | 386 | 357 | 665 | 0.03 | 0.03 |
| second | two | rigid | 8.7 | 40 | 0.75 | 195 | 181 | 336 | 0.12 | 0.03 |
| second | two | rigid | 10 | 40 | 0.75 | 170 | 157 | 293 | 0.20 | 0.03 |
| second | two | width 10 % | 4.4 | 12 | 0.83 | 450 | 532 | 693 | 0.08 | 0.00 |
| second | two | width 10 % | 8.7 | 12 | 0.83 | 227 | 269 | 351 | 0.17 | 0.08 |
| second | two | width 10 % | 10 | 12 | 0.83 | 198 | 234 | 305 | 0.17 | 0.08 |
| second | two | width 20 % | 4.4 | 12 | 0.83 | 429 | 373 | 809 | 0.08 | 0.00 |
| second | two | width 20 % | 8.7 | 12 | 0.83 | 217 | 188 | 409 | 0.17 | 0.08 |
| second | two | width 20 % | 10 | 12 | 0.83 | 189 | 164 | 356 | 0.25 | 0.17 |
| second | change | rigid | 4.4 | 40 | 0.78 | 353 | 354 | 583 | 0.03 | 0.00 |
| second | change | rigid | 8.7 | 40 | 0.78 | 179 | 179 | 295 | 0.17 | 0.03 |
| second | change | rigid | 10 | 40 | 0.78 | 155 | 156 | 257 | 0.25 | 0.05 |
| second | change | width 10 % | 4.4 | 12 | 0.92 | 338 | 217 | 659 | 0.08 | 0.00 |
| second | change | width 10 % | 8.7 | 12 | 0.92 | 171 | 110 | 333 | 0.25 | 0.08 |
| second | change | width 10 % | 10 | 12 | 0.92 | 149 | 95 | 290 | 0.25 | 0.17 |
| second | change | width 20 % | 4.4 | 12 | 0.75 | 323 | 327 | 552 | 0.17 | 0.00 |
| second | change | width 20 % | 8.7 | 12 | 0.75 | 164 | 165 | 279 | 0.17 | 0.17 |
| second | change | width 20 % | 10 | 12 | 0.75 | 142 | 144 | 243 | 0.25 | 0.17 |

## Edge error by profile, km

| profile | setting | rule | passes | found | bias | std |
|---|---|---|---|---|---|---|
| eq_evening_max | trace | first | 80 | 0.90 | -71.6 | 82.1 |
| eq_evening_max | trace | two | 80 | 0.62 | -25.6 | 99.2 |
| eq_evening_max | trace | change | 80 | 0.68 | 3.3 | 74.9 |
| eq_evening_max | second | first | 80 | 0.91 | -104.4 | 74.1 |
| eq_evening_max | second | two | 80 | 0.81 | -59.9 | 86.4 |
| eq_evening_max | second | change | 80 | 0.82 | -39.2 | 92.5 |

## Check of the rigid shortcut: the second pass again with the depletion moved

* `trace`: the same flag in 0.72 of 36 ionograms, the same edge in 0.25 of 4 passes.
* `second`: the same flag in 0.83 of 36 ionograms, the same edge in 0.50 of 4 passes.

---

Run 2026-12-27T06:21:12+00:00.  Provenance is in `manifest.json` next to this file.  Rerunning `tss study wp5_route_two_walls` from the same commit and the same configuration reproduces it.
