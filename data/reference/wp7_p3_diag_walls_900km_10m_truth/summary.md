# wp5_route_two_walls

WP5 P6c: the entry edge of a depletion from the sweep sequence, and the drift from two passes

Status: **implemented**.  Work packages: WP5.  Claims: C3.  Requirements: SCI-23.

# wp5_route_two_walls: the entry edge of a depletion from two passes

972 ionograms on 14 workers, 6.6 min wall, 5.5 CPU-s each.  Sweep 4.26 s, 32.0 km apart.

The verdict rests on the screen on the tracker's trace (`trace`, the default) with the `change`
rule, on the 40 cases of `eq_evening_max`.  The pool of the six profiles
(40 cases each) is beside it.  `second` is the improved case: the second reading is a small
network trained on simulated cases of the same kind, and its result on other ionospheres or recorded
data is not shown.  Each window holds the true edge: finding the depletion along the track is not scored,
only placing its edge.  `blind` takes the middle of the window whatever the flags say.

**Diagnostic run**, not a result of the chain as it flies.  No thermal noise and no clutter.  `second` is the same screen on the TRUE O trace, not the second reading; the levels are still inverted from the tracker's trace.  `trace` is the screen on the tracker's trace.  The `trace_check` table says how much of the true O trace the tracker read.

For a rigid depletion the drift speed does not enter, so the drift errors below hold at 75, 150 and
250 m/s alike.

## Headline: eq_evening_max

Share of sweeps flagged, by place (0 is the sweep at the edge).

| setting | -6 | -5 | -4 | -3 | -2 | -1 | +0 | +1 | +2 | +3 | +4 | +5 | +6 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| sweeps counted | 17 | 34 | 52 | 61 | 80 | 80 | 80 | 80 | 80 | 63 | 46 | 28 | 19 |
| trace | 0.29 | 0.15 | 0.27 | 0.15 | 0.19 | 0.31 | 0.76 | 0.82 | 0.84 | 0.81 | 0.87 | 0.86 | 0.84 |
| second | 0.41 | 0.29 | 0.37 | 0.26 | 0.33 | 0.53 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 |

Edge error of one pass, km.

| setting | rule | passes | found | bias | std | robust | 95th |
|---|---|---|---|---|---|---|---|
| trace | first | 80 | 1.00 | -71.2 | 66.8 | 59.6 | 193.1 |
| trace | two | 80 | 0.94 | -20.6 | 56.0 | 30.2 | 126.1 |
| trace | change | 80 | 0.99 | -18.8 | 47.9 | 35.4 | 99.3 |
| trace | blind | 80 | 1.00 | -2.5 | 49.9 | 61.0 | 77.3 |
| second | first | 80 | 1.00 | -96.3 | 62.8 | 74.8 | 213.4 |
| second | two | 80 | 1.00 | -55.2 | 51.9 | 24.9 | 185.2 |
| second | change | 80 | 1.00 | -59.2 | 45.4 | 29.8 | 179.6 |

Drift error of a pair, m/s.

| setting | rule | case | dt (min) | pairs | both found | std | 68th | 95th | within 50 of all | within 25 |
|---|---|---|---|---|---|---|---|---|---|---|
| trace | first | rigid | 4.4 | 40 | 1.00 | 373 | 390 | 697 | 0.07 | 0.03 |
| trace | first | rigid | 8.7 | 40 | 1.00 | 189 | 197 | 353 | 0.28 | 0.07 |
| trace | first | rigid | 10 | 40 | 1.00 | 164 | 171 | 307 | 0.30 | 0.12 |
| trace | first | width 10 % | 4.4 | 12 | 1.00 | 400 | 374 | 694 | 0.08 | 0.00 |
| trace | first | width 10 % | 8.7 | 12 | 1.00 | 202 | 189 | 351 | 0.25 | 0.08 |
| trace | first | width 10 % | 10 | 12 | 1.00 | 176 | 165 | 305 | 0.25 | 0.08 |
| trace | first | width 20 % | 4.4 | 12 | 1.00 | 411 | 478 | 696 | 0.00 | 0.00 |
| trace | first | width 20 % | 8.7 | 12 | 1.00 | 208 | 242 | 352 | 0.00 | 0.00 |
| trace | first | width 20 % | 10 | 12 | 1.00 | 181 | 210 | 306 | 0.00 | 0.00 |
| trace | two | rigid | 4.4 | 40 | 0.88 | 309 | 180 | 658 | 0.25 | 0.15 |
| trace | two | rigid | 8.7 | 40 | 0.88 | 156 | 91 | 333 | 0.47 | 0.25 |
| trace | two | rigid | 10 | 40 | 0.88 | 136 | 79 | 289 | 0.47 | 0.28 |
| trace | two | width 10 % | 4.4 | 12 | 0.92 | 343 | 301 | 645 | 0.25 | 0.00 |
| trace | two | width 10 % | 8.7 | 12 | 0.92 | 174 | 152 | 326 | 0.33 | 0.25 |
| trace | two | width 10 % | 10 | 12 | 0.92 | 151 | 132 | 284 | 0.42 | 0.25 |
| trace | two | width 20 % | 4.4 | 12 | 0.92 | 277 | 214 | 519 | 0.33 | 0.08 |
| trace | two | width 20 % | 8.7 | 12 | 0.92 | 140 | 108 | 262 | 0.42 | 0.33 |
| trace | two | width 20 % | 10 | 12 | 0.92 | 122 | 94 | 228 | 0.42 | 0.33 |
| trace | change | rigid | 4.4 | 40 | 0.97 | 278 | 149 | 536 | 0.30 | 0.12 |
| trace | change | rigid | 8.7 | 40 | 0.97 | 140 | 75 | 271 | 0.47 | 0.30 |
| trace | change | rigid | 10 | 40 | 0.97 | 122 | 66 | 236 | 0.50 | 0.35 |
| trace | change | width 10 % | 4.4 | 12 | 1.00 | 284 | 184 | 575 | 0.25 | 0.00 |
| trace | change | width 10 % | 8.7 | 12 | 1.00 | 144 | 93 | 291 | 0.33 | 0.25 |
| trace | change | width 10 % | 10 | 12 | 1.00 | 125 | 81 | 253 | 0.42 | 0.25 |
| trace | change | width 20 % | 4.4 | 12 | 1.00 | 289 | 270 | 537 | 0.17 | 0.00 |
| trace | change | width 20 % | 8.7 | 12 | 1.00 | 146 | 136 | 271 | 0.25 | 0.17 |
| trace | change | width 20 % | 10 | 12 | 1.00 | 127 | 119 | 236 | 0.25 | 0.17 |
| trace | blind | rigid | 4.4 | 40 | 1.00 | 276 | 294 | 484 | 0.17 | 0.10 |
| trace | blind | rigid | 8.7 | 40 | 1.00 | 140 | 148 | 245 | 0.20 | 0.17 |
| trace | blind | rigid | 10 | 40 | 1.00 | 122 | 129 | 213 | 0.25 | 0.17 |
| trace | blind | width 10 % | 4.4 | 12 | 1.00 | 251 | 277 | 371 | 0.08 | 0.00 |
| trace | blind | width 10 % | 8.7 | 12 | 1.00 | 127 | 140 | 188 | 0.17 | 0.08 |
| trace | blind | width 10 % | 10 | 12 | 1.00 | 110 | 122 | 163 | 0.17 | 0.08 |
| trace | blind | width 20 % | 4.4 | 12 | 1.00 | 311 | 354 | 490 | 0.33 | 0.17 |
| trace | blind | width 20 % | 8.7 | 12 | 1.00 | 157 | 179 | 248 | 0.33 | 0.33 |
| trace | blind | width 20 % | 10 | 12 | 1.00 | 137 | 156 | 216 | 0.42 | 0.33 |
| second | first | rigid | 4.4 | 40 | 1.00 | 328 | 363 | 601 | 0.12 | 0.10 |
| second | first | rigid | 8.7 | 40 | 1.00 | 166 | 184 | 304 | 0.23 | 0.12 |
| second | first | rigid | 10 | 40 | 1.00 | 145 | 160 | 264 | 0.28 | 0.15 |
| second | first | width 10 % | 4.4 | 12 | 1.00 | 405 | 393 | 722 | 0.08 | 0.00 |
| second | first | width 10 % | 8.7 | 12 | 1.00 | 205 | 199 | 365 | 0.25 | 0.08 |
| second | first | width 10 % | 10 | 12 | 1.00 | 178 | 173 | 318 | 0.25 | 0.08 |
| second | first | width 20 % | 4.4 | 12 | 1.00 | 317 | 335 | 517 | 0.25 | 0.25 |
| second | first | width 20 % | 8.7 | 12 | 1.00 | 160 | 169 | 262 | 0.25 | 0.25 |
| second | first | width 20 % | 10 | 12 | 1.00 | 139 | 147 | 228 | 0.33 | 0.25 |
| second | two | rigid | 4.4 | 40 | 1.00 | 252 | 114 | 685 | 0.33 | 0.23 |
| second | two | rigid | 8.7 | 40 | 1.00 | 127 | 58 | 346 | 0.65 | 0.33 |
| second | two | rigid | 10 | 40 | 1.00 | 111 | 50 | 301 | 0.68 | 0.38 |
| second | two | width 10 % | 4.4 | 12 | 1.00 | 339 | 179 | 725 | 0.33 | 0.08 |
| second | two | width 10 % | 8.7 | 12 | 1.00 | 172 | 91 | 367 | 0.42 | 0.33 |
| second | two | width 10 % | 10 | 12 | 1.00 | 149 | 79 | 319 | 0.50 | 0.33 |
| second | two | width 20 % | 4.4 | 12 | 1.00 | 277 | 237 | 477 | 0.17 | 0.17 |
| second | two | width 20 % | 8.7 | 12 | 1.00 | 140 | 120 | 241 | 0.25 | 0.17 |
| second | two | width 20 % | 10 | 12 | 1.00 | 122 | 104 | 210 | 0.25 | 0.17 |
| second | change | rigid | 4.4 | 40 | 1.00 | 200 | 126 | 492 | 0.30 | 0.15 |
| second | change | rigid | 8.7 | 40 | 1.00 | 101 | 64 | 249 | 0.62 | 0.30 |
| second | change | rigid | 10 | 40 | 1.00 | 88 | 56 | 216 | 0.62 | 0.35 |
| second | change | width 10 % | 4.4 | 12 | 1.00 | 279 | 157 | 535 | 0.42 | 0.08 |
| second | change | width 10 % | 8.7 | 12 | 1.00 | 141 | 79 | 271 | 0.50 | 0.42 |
| second | change | width 10 % | 10 | 12 | 1.00 | 123 | 69 | 236 | 0.50 | 0.42 |
| second | change | width 20 % | 4.4 | 12 | 1.00 | 247 | 259 | 426 | 0.33 | 0.17 |
| second | change | width 20 % | 8.7 | 12 | 1.00 | 125 | 131 | 215 | 0.33 | 0.33 |
| second | change | width 20 % | 10 | 12 | 1.00 | 109 | 114 | 187 | 0.33 | 0.33 |

## The six profiles pooled

Share of sweeps flagged, by place (0 is the sweep at the edge).

| setting | -6 | -5 | -4 | -3 | -2 | -1 | +0 | +1 | +2 | +3 | +4 | +5 | +6 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| sweeps counted | 17 | 34 | 52 | 61 | 80 | 80 | 80 | 80 | 80 | 63 | 46 | 28 | 19 |
| trace | 0.29 | 0.15 | 0.27 | 0.15 | 0.19 | 0.31 | 0.76 | 0.82 | 0.84 | 0.81 | 0.87 | 0.86 | 0.84 |
| second | 0.41 | 0.29 | 0.37 | 0.26 | 0.33 | 0.53 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 |

Edge error of one pass, km.

| setting | rule | passes | found | bias | std | robust | 95th |
|---|---|---|---|---|---|---|---|
| trace | first | 80 | 1.00 | -71.2 | 66.8 | 59.6 | 193.1 |
| trace | two | 80 | 0.94 | -20.6 | 56.0 | 30.2 | 126.1 |
| trace | change | 80 | 0.99 | -18.8 | 47.9 | 35.4 | 99.3 |
| trace | blind | 80 | 1.00 | -2.5 | 49.9 | 61.0 | 77.3 |
| second | first | 80 | 1.00 | -96.3 | 62.8 | 74.8 | 213.4 |
| second | two | 80 | 1.00 | -55.2 | 51.9 | 24.9 | 185.2 |
| second | change | 80 | 1.00 | -59.2 | 45.4 | 29.8 | 179.6 |

Drift error of a pair, m/s.

| setting | rule | case | dt (min) | pairs | both found | std | 68th | 95th | within 50 of all | within 25 |
|---|---|---|---|---|---|---|---|---|---|---|
| trace | first | rigid | 4.4 | 40 | 1.00 | 373 | 390 | 697 | 0.07 | 0.03 |
| trace | first | rigid | 8.7 | 40 | 1.00 | 189 | 197 | 353 | 0.28 | 0.07 |
| trace | first | rigid | 10 | 40 | 1.00 | 164 | 171 | 307 | 0.30 | 0.12 |
| trace | first | width 10 % | 4.4 | 12 | 1.00 | 400 | 374 | 694 | 0.08 | 0.00 |
| trace | first | width 10 % | 8.7 | 12 | 1.00 | 202 | 189 | 351 | 0.25 | 0.08 |
| trace | first | width 10 % | 10 | 12 | 1.00 | 176 | 165 | 305 | 0.25 | 0.08 |
| trace | first | width 20 % | 4.4 | 12 | 1.00 | 411 | 478 | 696 | 0.00 | 0.00 |
| trace | first | width 20 % | 8.7 | 12 | 1.00 | 208 | 242 | 352 | 0.00 | 0.00 |
| trace | first | width 20 % | 10 | 12 | 1.00 | 181 | 210 | 306 | 0.00 | 0.00 |
| trace | two | rigid | 4.4 | 40 | 0.88 | 309 | 180 | 658 | 0.25 | 0.15 |
| trace | two | rigid | 8.7 | 40 | 0.88 | 156 | 91 | 333 | 0.47 | 0.25 |
| trace | two | rigid | 10 | 40 | 0.88 | 136 | 79 | 289 | 0.47 | 0.28 |
| trace | two | width 10 % | 4.4 | 12 | 0.92 | 343 | 301 | 645 | 0.25 | 0.00 |
| trace | two | width 10 % | 8.7 | 12 | 0.92 | 174 | 152 | 326 | 0.33 | 0.25 |
| trace | two | width 10 % | 10 | 12 | 0.92 | 151 | 132 | 284 | 0.42 | 0.25 |
| trace | two | width 20 % | 4.4 | 12 | 0.92 | 277 | 214 | 519 | 0.33 | 0.08 |
| trace | two | width 20 % | 8.7 | 12 | 0.92 | 140 | 108 | 262 | 0.42 | 0.33 |
| trace | two | width 20 % | 10 | 12 | 0.92 | 122 | 94 | 228 | 0.42 | 0.33 |
| trace | change | rigid | 4.4 | 40 | 0.97 | 278 | 149 | 536 | 0.30 | 0.12 |
| trace | change | rigid | 8.7 | 40 | 0.97 | 140 | 75 | 271 | 0.47 | 0.30 |
| trace | change | rigid | 10 | 40 | 0.97 | 122 | 66 | 236 | 0.50 | 0.35 |
| trace | change | width 10 % | 4.4 | 12 | 1.00 | 284 | 184 | 575 | 0.25 | 0.00 |
| trace | change | width 10 % | 8.7 | 12 | 1.00 | 144 | 93 | 291 | 0.33 | 0.25 |
| trace | change | width 10 % | 10 | 12 | 1.00 | 125 | 81 | 253 | 0.42 | 0.25 |
| trace | change | width 20 % | 4.4 | 12 | 1.00 | 289 | 270 | 537 | 0.17 | 0.00 |
| trace | change | width 20 % | 8.7 | 12 | 1.00 | 146 | 136 | 271 | 0.25 | 0.17 |
| trace | change | width 20 % | 10 | 12 | 1.00 | 127 | 119 | 236 | 0.25 | 0.17 |
| trace | blind | rigid | 4.4 | 40 | 1.00 | 276 | 294 | 484 | 0.17 | 0.10 |
| trace | blind | rigid | 8.7 | 40 | 1.00 | 140 | 148 | 245 | 0.20 | 0.17 |
| trace | blind | rigid | 10 | 40 | 1.00 | 122 | 129 | 213 | 0.25 | 0.17 |
| trace | blind | width 10 % | 4.4 | 12 | 1.00 | 251 | 277 | 371 | 0.08 | 0.00 |
| trace | blind | width 10 % | 8.7 | 12 | 1.00 | 127 | 140 | 188 | 0.17 | 0.08 |
| trace | blind | width 10 % | 10 | 12 | 1.00 | 110 | 122 | 163 | 0.17 | 0.08 |
| trace | blind | width 20 % | 4.4 | 12 | 1.00 | 311 | 354 | 490 | 0.33 | 0.17 |
| trace | blind | width 20 % | 8.7 | 12 | 1.00 | 157 | 179 | 248 | 0.33 | 0.33 |
| trace | blind | width 20 % | 10 | 12 | 1.00 | 137 | 156 | 216 | 0.42 | 0.33 |
| second | first | rigid | 4.4 | 40 | 1.00 | 328 | 363 | 601 | 0.12 | 0.10 |
| second | first | rigid | 8.7 | 40 | 1.00 | 166 | 184 | 304 | 0.23 | 0.12 |
| second | first | rigid | 10 | 40 | 1.00 | 145 | 160 | 264 | 0.28 | 0.15 |
| second | first | width 10 % | 4.4 | 12 | 1.00 | 405 | 393 | 722 | 0.08 | 0.00 |
| second | first | width 10 % | 8.7 | 12 | 1.00 | 205 | 199 | 365 | 0.25 | 0.08 |
| second | first | width 10 % | 10 | 12 | 1.00 | 178 | 173 | 318 | 0.25 | 0.08 |
| second | first | width 20 % | 4.4 | 12 | 1.00 | 317 | 335 | 517 | 0.25 | 0.25 |
| second | first | width 20 % | 8.7 | 12 | 1.00 | 160 | 169 | 262 | 0.25 | 0.25 |
| second | first | width 20 % | 10 | 12 | 1.00 | 139 | 147 | 228 | 0.33 | 0.25 |
| second | two | rigid | 4.4 | 40 | 1.00 | 252 | 114 | 685 | 0.33 | 0.23 |
| second | two | rigid | 8.7 | 40 | 1.00 | 127 | 58 | 346 | 0.65 | 0.33 |
| second | two | rigid | 10 | 40 | 1.00 | 111 | 50 | 301 | 0.68 | 0.38 |
| second | two | width 10 % | 4.4 | 12 | 1.00 | 339 | 179 | 725 | 0.33 | 0.08 |
| second | two | width 10 % | 8.7 | 12 | 1.00 | 172 | 91 | 367 | 0.42 | 0.33 |
| second | two | width 10 % | 10 | 12 | 1.00 | 149 | 79 | 319 | 0.50 | 0.33 |
| second | two | width 20 % | 4.4 | 12 | 1.00 | 277 | 237 | 477 | 0.17 | 0.17 |
| second | two | width 20 % | 8.7 | 12 | 1.00 | 140 | 120 | 241 | 0.25 | 0.17 |
| second | two | width 20 % | 10 | 12 | 1.00 | 122 | 104 | 210 | 0.25 | 0.17 |
| second | change | rigid | 4.4 | 40 | 1.00 | 200 | 126 | 492 | 0.30 | 0.15 |
| second | change | rigid | 8.7 | 40 | 1.00 | 101 | 64 | 249 | 0.62 | 0.30 |
| second | change | rigid | 10 | 40 | 1.00 | 88 | 56 | 216 | 0.62 | 0.35 |
| second | change | width 10 % | 4.4 | 12 | 1.00 | 279 | 157 | 535 | 0.42 | 0.08 |
| second | change | width 10 % | 8.7 | 12 | 1.00 | 141 | 79 | 271 | 0.50 | 0.42 |
| second | change | width 10 % | 10 | 12 | 1.00 | 123 | 69 | 236 | 0.50 | 0.42 |
| second | change | width 20 % | 4.4 | 12 | 1.00 | 247 | 259 | 426 | 0.33 | 0.17 |
| second | change | width 20 % | 8.7 | 12 | 1.00 | 125 | 131 | 215 | 0.33 | 0.33 |
| second | change | width 20 % | 10 | 12 | 1.00 | 109 | 114 | 187 | 0.33 | 0.33 |

## Edge error by profile, km

| profile | setting | rule | passes | found | bias | std |
|---|---|---|---|---|---|---|
| eq_evening_max | trace | first | 80 | 1.00 | -71.2 | 66.8 |
| eq_evening_max | trace | two | 80 | 0.94 | -20.6 | 56.0 |
| eq_evening_max | trace | change | 80 | 0.99 | -18.8 | 47.9 |
| eq_evening_max | second | first | 80 | 1.00 | -96.3 | 62.8 |
| eq_evening_max | second | two | 80 | 1.00 | -55.2 | 51.9 |
| eq_evening_max | second | change | 80 | 1.00 | -59.2 | 45.4 |

## Check of the rigid shortcut: the second pass again with the depletion moved

* `trace`: the same flag in 0.83 of 36 ionograms, the same edge in 0.75 of 4 passes.
* `second`: the same flag in 0.94 of 36 ionograms, the same edge in 1.00 of 4 passes.

## How much of the true O trace the tracker read (by sweep place against the edge)

| place | ionograms | read share | median error (m) | `trace` flagged | truth flagged |
|---|---|---|---|---|---|
| -6 | 17 | 0.37 | 259 | 0.29 | 0.41 |
| -5 | 34 | 0.34 | 302 | 0.15 | 0.29 |
| -4 | 52 | 0.34 | 289 | 0.27 | 0.37 |
| -3 | 61 | 0.34 | 278 | 0.15 | 0.26 |
| -2 | 80 | 0.34 | 283 | 0.19 | 0.33 |
| -1 | 80 | 0.31 | 309 | 0.31 | 0.53 |
| +0 | 80 | 0.28 | 554 | 0.76 | 1.00 |
| +1 | 80 | 0.28 | 589 | 0.82 | 1.00 |
| +2 | 80 | 0.28 | 566 | 0.84 | 1.00 |
| +3 | 63 | 0.28 | 824 | 0.81 | 1.00 |
| +4 | 46 | 0.27 | 682 | 0.87 | 1.00 |
| +5 | 28 | 0.28 | 710 | 0.86 | 1.00 |
| +6 | 19 | 0.29 | 941 | 0.84 | 1.00 |

---

Run 2026-12-27T18:51:19+00:00.  Provenance is in `manifest.json` next to this file.  Rerunning `tss study wp5_route_two_walls` from the same commit and the same configuration reproduces it.
