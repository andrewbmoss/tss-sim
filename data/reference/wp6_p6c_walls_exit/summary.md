# wp5_route_two_walls_exit

WP5 P6d: both edges of a depletion, the drift from their mean and the width change from their difference

Status: **implemented**.  Work packages: WP5.  Claims: C3.  Requirements: SCI-23.

# wp5_route_two_walls_exit: both edges of a depletion from two passes

14917 ionograms on 18 workers, 310.1 min wall, 21.2 CPU-s each.  Sweep 4.26 s, 32.0 km apart.

The verdict rests on the screen on the tracker's trace (`trace`, the default), the change-point rule at
each edge, and the `mean` estimator, chosen before any run.  `entry_same` is the entry edge alone on the
pairs `mean` used.  Each window holds its edge: finding the depletion is not scored.  A drift error of an
evolved pair from one edge includes the edge's own move.

## Headline: eq_evening_max

Error of one edge of one pass, km.

| setting | edge | passes | found | bias | std | robust | 95th |
|---|---|---|---|---|---|---|---|
| trace | entry | 240 | 0.90 | -6.4 | 28.7 | 20.7 | 48.9 |
| trace | exit | 240 | 0.91 | 2.1 | 26.1 | 18.6 | 42.4 |
| second | entry | 240 | 0.97 | -16.0 | 22.3 | 16.1 | 49.0 |
| second | exit | 240 | 0.97 | 9.2 | 24.1 | 16.4 | 47.3 |

Drift error of a pair, m/s.  `mean` carries the verdict.

| setting | case | estimator | dt (min) | pairs | used | std | rmse | 68th | 95th | within 50 of all | within 25 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| trace | rigid | mean | 4.4 | 120 | 0.86 | 75 | 74 | 55 | 145 | 0.52 | 0.34 |
| trace | rigid | mean | 8.7 | 120 | 0.86 | 38 | 38 | 28 | 74 | 0.73 | 0.51 |
| trace | rigid | mean | 10 | 120 | 0.86 | 33 | 33 | 24 | 64 | 0.76 | 0.59 |
| trace | rigid | entry_same | 4.4 | 120 | 0.86 | 107 | 106 | 79 | 211 | 0.39 | 0.23 |
| trace | rigid | entry_same | 8.7 | 120 | 0.86 | 54 | 54 | 40 | 107 | 0.68 | 0.38 |
| trace | rigid | entry_same | 10 | 120 | 0.86 | 47 | 47 | 35 | 93 | 0.72 | 0.46 |
| trace | rigid | entry | 4.4 | 120 | 0.88 | 127 | 127 | 80 | 259 | 0.39 | 0.23 |
| trace | rigid | entry | 8.7 | 120 | 0.88 | 64 | 64 | 41 | 131 | 0.68 | 0.38 |
| trace | rigid | entry | 10 | 120 | 0.88 | 56 | 56 | 35 | 114 | 0.72 | 0.46 |
| trace | rigid | exit | 4.4 | 120 | 0.89 | 108 | 109 | 83 | 245 | 0.38 | 0.17 |
| trace | rigid | exit | 8.7 | 120 | 0.89 | 55 | 55 | 42 | 124 | 0.69 | 0.37 |
| trace | rigid | exit | 10 | 120 | 0.89 | 48 | 48 | 37 | 108 | 0.72 | 0.47 |
| trace | rigid | blind | 4.4 | 120 | 1.00 | 180 | 179 | 194 | 352 | 0.23 | 0.12 |
| trace | rigid | blind | 8.7 | 120 | 1.00 | 91 | 91 | 98 | 178 | 0.42 | 0.22 |
| trace | rigid | blind | 10 | 120 | 1.00 | 79 | 79 | 85 | 155 | 0.44 | 0.26 |
| trace | width 10 % | mean | 4.4 | 36 | 0.83 | 60 | 60 | 53 | 130 | 0.53 | 0.36 |
| trace | width 10 % | mean | 8.7 | 36 | 0.83 | 30 | 30 | 27 | 66 | 0.72 | 0.53 |
| trace | width 10 % | mean | 10 | 36 | 0.83 | 26 | 26 | 23 | 57 | 0.78 | 0.61 |
| trace | width 10 % | entry_same | 4.4 | 36 | 0.83 | 116 | 118 | 123 | 222 | 0.22 | 0.11 |
| trace | width 10 % | entry_same | 8.7 | 36 | 0.83 | 59 | 60 | 62 | 112 | 0.44 | 0.22 |
| trace | width 10 % | entry_same | 10 | 36 | 0.83 | 51 | 52 | 54 | 97 | 0.56 | 0.36 |
| trace | width 10 % | entry | 4.4 | 36 | 0.83 | 116 | 118 | 123 | 222 | 0.22 | 0.11 |
| trace | width 10 % | entry | 8.7 | 36 | 0.83 | 59 | 60 | 62 | 112 | 0.44 | 0.22 |
| trace | width 10 % | entry | 10 | 36 | 0.83 | 51 | 52 | 54 | 97 | 0.56 | 0.36 |
| trace | width 10 % | exit | 4.4 | 36 | 0.89 | 129 | 129 | 125 | 268 | 0.28 | 0.19 |
| trace | width 10 % | exit | 8.7 | 36 | 0.89 | 65 | 65 | 63 | 135 | 0.58 | 0.25 |
| trace | width 10 % | exit | 10 | 36 | 0.89 | 57 | 57 | 55 | 118 | 0.58 | 0.33 |
| trace | width 10 % | blind | 4.4 | 36 | 1.00 | 182 | 180 | 201 | 295 | 0.11 | 0.08 |
| trace | width 10 % | blind | 8.7 | 36 | 1.00 | 92 | 91 | 102 | 149 | 0.31 | 0.11 |
| trace | width 10 % | blind | 10 | 36 | 1.00 | 80 | 79 | 89 | 130 | 0.33 | 0.17 |
| trace | width 20 % | mean | 4.4 | 36 | 0.83 | 77 | 76 | 59 | 151 | 0.44 | 0.25 |
| trace | width 20 % | mean | 8.7 | 36 | 0.83 | 39 | 38 | 30 | 76 | 0.69 | 0.44 |
| trace | width 20 % | mean | 10 | 36 | 0.83 | 34 | 33 | 26 | 66 | 0.75 | 0.53 |
| trace | width 20 % | entry_same | 4.4 | 36 | 0.83 | 166 | 165 | 192 | 284 | 0.11 | 0.03 |
| trace | width 20 % | entry_same | 8.7 | 36 | 0.83 | 84 | 84 | 97 | 143 | 0.33 | 0.11 |
| trace | width 20 % | entry_same | 10 | 36 | 0.83 | 73 | 73 | 85 | 125 | 0.36 | 0.11 |
| trace | width 20 % | entry | 4.4 | 36 | 0.86 | 163 | 163 | 191 | 280 | 0.14 | 0.03 |
| trace | width 20 % | entry | 8.7 | 36 | 0.86 | 83 | 82 | 97 | 141 | 0.36 | 0.14 |
| trace | width 20 % | entry | 10 | 36 | 0.86 | 72 | 72 | 84 | 123 | 0.39 | 0.14 |
| trace | width 20 % | exit | 4.4 | 36 | 0.86 | 154 | 151 | 171 | 254 | 0.22 | 0.08 |
| trace | width 20 % | exit | 8.7 | 36 | 0.86 | 78 | 77 | 86 | 128 | 0.36 | 0.22 |
| trace | width 20 % | exit | 10 | 36 | 0.86 | 68 | 67 | 75 | 112 | 0.39 | 0.22 |
| trace | width 20 % | blind | 4.4 | 36 | 1.00 | 207 | 206 | 197 | 415 | 0.17 | 0.08 |
| trace | width 20 % | blind | 8.7 | 36 | 1.00 | 105 | 104 | 100 | 210 | 0.33 | 0.17 |
| trace | width 20 % | blind | 10 | 36 | 1.00 | 91 | 91 | 87 | 182 | 0.39 | 0.17 |
| second | rigid | mean | 4.4 | 120 | 0.93 | 73 | 73 | 61 | 173 | 0.57 | 0.31 |
| second | rigid | mean | 8.7 | 120 | 0.93 | 37 | 37 | 31 | 88 | 0.81 | 0.57 |
| second | rigid | mean | 10 | 120 | 0.93 | 32 | 32 | 27 | 76 | 0.83 | 0.62 |
| second | rigid | entry_same | 4.4 | 120 | 0.93 | 95 | 96 | 78 | 187 | 0.45 | 0.22 |
| second | rigid | entry_same | 8.7 | 120 | 0.93 | 48 | 48 | 39 | 95 | 0.77 | 0.44 |
| second | rigid | entry_same | 10 | 120 | 0.93 | 42 | 42 | 34 | 82 | 0.79 | 0.49 |
| second | rigid | entry | 4.4 | 120 | 0.95 | 98 | 99 | 78 | 197 | 0.46 | 0.23 |
| second | rigid | entry | 8.7 | 120 | 0.95 | 50 | 50 | 40 | 100 | 0.78 | 0.45 |
| second | rigid | entry | 10 | 120 | 0.95 | 43 | 43 | 34 | 87 | 0.80 | 0.50 |
| second | rigid | exit | 4.4 | 120 | 0.95 | 113 | 112 | 80 | 235 | 0.44 | 0.23 |
| second | rigid | exit | 8.7 | 120 | 0.95 | 57 | 57 | 40 | 119 | 0.77 | 0.44 |
| second | rigid | exit | 10 | 120 | 0.95 | 50 | 49 | 35 | 103 | 0.79 | 0.51 |
| second | width 10 % | mean | 4.4 | 36 | 0.94 | 68 | 68 | 46 | 144 | 0.67 | 0.42 |
| second | width 10 % | mean | 8.7 | 36 | 0.94 | 34 | 34 | 23 | 73 | 0.83 | 0.67 |
| second | width 10 % | mean | 10 | 36 | 0.94 | 30 | 30 | 20 | 63 | 0.83 | 0.69 |
| second | width 10 % | entry_same | 4.4 | 36 | 0.94 | 102 | 101 | 97 | 199 | 0.28 | 0.11 |
| second | width 10 % | entry_same | 8.7 | 36 | 0.94 | 52 | 51 | 49 | 101 | 0.64 | 0.28 |
| second | width 10 % | entry_same | 10 | 36 | 0.94 | 45 | 44 | 43 | 88 | 0.69 | 0.39 |
| second | width 10 % | entry | 4.4 | 36 | 0.97 | 103 | 102 | 100 | 197 | 0.28 | 0.11 |
| second | width 10 % | entry | 8.7 | 36 | 0.97 | 52 | 51 | 51 | 99 | 0.64 | 0.28 |
| second | width 10 % | entry | 10 | 36 | 0.97 | 45 | 45 | 44 | 86 | 0.69 | 0.39 |
| second | width 10 % | exit | 4.4 | 36 | 0.97 | 118 | 117 | 110 | 222 | 0.31 | 0.08 |
| second | width 10 % | exit | 8.7 | 36 | 0.97 | 59 | 59 | 56 | 112 | 0.64 | 0.28 |
| second | width 10 % | exit | 10 | 36 | 0.97 | 52 | 51 | 48 | 98 | 0.67 | 0.36 |
| second | width 20 % | mean | 4.4 | 36 | 0.94 | 54 | 54 | 49 | 99 | 0.67 | 0.22 |
| second | width 20 % | mean | 8.7 | 36 | 0.94 | 27 | 27 | 25 | 50 | 0.89 | 0.64 |
| second | width 20 % | mean | 10 | 36 | 0.94 | 24 | 24 | 21 | 43 | 0.89 | 0.75 |
| second | width 20 % | entry_same | 4.4 | 36 | 0.94 | 157 | 155 | 192 | 244 | 0.19 | 0.08 |
| second | width 20 % | entry_same | 8.7 | 36 | 0.94 | 79 | 78 | 97 | 123 | 0.39 | 0.19 |
| second | width 20 % | entry_same | 10 | 36 | 0.94 | 69 | 68 | 85 | 107 | 0.39 | 0.19 |
| second | width 20 % | entry | 4.4 | 36 | 0.94 | 157 | 155 | 192 | 244 | 0.19 | 0.08 |
| second | width 20 % | entry | 8.7 | 36 | 0.94 | 79 | 78 | 97 | 123 | 0.39 | 0.19 |
| second | width 20 % | entry | 10 | 36 | 0.94 | 69 | 68 | 85 | 107 | 0.39 | 0.19 |
| second | width 20 % | exit | 4.4 | 36 | 0.94 | 147 | 145 | 168 | 249 | 0.17 | 0.08 |
| second | width 20 % | exit | 8.7 | 36 | 0.94 | 75 | 74 | 85 | 126 | 0.47 | 0.17 |
| second | width 20 % | exit | 10 | 36 | 0.94 | 65 | 64 | 74 | 109 | 0.50 | 0.17 |

Change of width from the two edges, error in km.

| setting | case | pairs | used | bias | std | 68th | correlation of the two shifts |
|---|---|---|---|---|---|---|---|
| trace | rigid | 120 | 0.86 | 3.1 | 39.1 | 32.0 | 0.01 |
| trace | width 10 % | 36 | 0.83 | 11.6 | 45.4 | 33.9 | nan |
| trace | width 20 % | 36 | 0.83 | 8.5 | 49.1 | 35.9 | nan |
| second | rigid | 120 | 0.93 | 4.3 | 33.1 | 32.0 | 0.15 |
| second | width 10 % | 36 | 0.94 | -10.3 | 21.9 | 30.0 | nan |
| second | width 20 % | 36 | 0.94 | 8.2 | 35.8 | 35.9 | nan |

## The six profiles pooled

Error of one edge of one pass, km.

| setting | edge | passes | found | bias | std | robust | 95th |
|---|---|---|---|---|---|---|---|
| trace | entry | 480 | 0.87 | -20.7 | 53.0 | 22.4 | 138.5 |
| trace | exit | 480 | 0.88 | 21.7 | 53.7 | 22.9 | 135.1 |
| second | entry | 480 | 0.94 | -9.7 | 29.4 | 17.7 | 58.0 |
| second | exit | 480 | 0.94 | 15.2 | 36.2 | 17.1 | 77.2 |

Drift error of a pair, m/s.  `mean` carries the verdict.

| setting | case | estimator | dt (min) | pairs | used | std | rmse | 68th | 95th | within 50 of all | within 25 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| trace | rigid | mean | 4.4 | 240 | 0.82 | 117 | 117 | 85 | 280 | 0.38 | 0.20 |
| trace | rigid | mean | 8.7 | 240 | 0.82 | 59 | 59 | 43 | 141 | 0.59 | 0.38 |
| trace | rigid | mean | 10 | 240 | 0.82 | 52 | 51 | 37 | 123 | 0.63 | 0.43 |
| trace | rigid | entry_same | 4.4 | 240 | 0.82 | 175 | 174 | 105 | 435 | 0.33 | 0.16 |
| trace | rigid | entry_same | 8.7 | 240 | 0.82 | 88 | 88 | 53 | 220 | 0.54 | 0.33 |
| trace | rigid | entry_same | 10 | 240 | 0.82 | 77 | 77 | 46 | 191 | 0.56 | 0.37 |
| trace | rigid | entry | 4.4 | 240 | 0.84 | 175 | 175 | 114 | 431 | 0.34 | 0.17 |
| trace | rigid | entry | 8.7 | 240 | 0.84 | 88 | 88 | 58 | 218 | 0.55 | 0.33 |
| trace | rigid | entry | 10 | 240 | 0.84 | 77 | 77 | 50 | 190 | 0.57 | 0.38 |
| trace | rigid | exit | 4.4 | 240 | 0.85 | 195 | 195 | 131 | 457 | 0.28 | 0.13 |
| trace | rigid | exit | 8.7 | 240 | 0.85 | 99 | 99 | 66 | 231 | 0.50 | 0.27 |
| trace | rigid | exit | 10 | 240 | 0.85 | 86 | 86 | 57 | 201 | 0.53 | 0.33 |
| trace | rigid | blind | 4.4 | 240 | 1.00 | 173 | 173 | 179 | 345 | 0.21 | 0.09 |
| trace | rigid | blind | 8.7 | 240 | 1.00 | 88 | 87 | 90 | 174 | 0.41 | 0.21 |
| trace | rigid | blind | 10 | 240 | 1.00 | 76 | 76 | 79 | 152 | 0.47 | 0.25 |
| trace | width 10 % | mean | 4.4 | 72 | 0.82 | 110 | 109 | 74 | 266 | 0.51 | 0.28 |
| trace | width 10 % | mean | 8.7 | 72 | 0.82 | 55 | 55 | 37 | 135 | 0.58 | 0.51 |
| trace | width 10 % | mean | 10 | 72 | 0.82 | 48 | 48 | 32 | 117 | 0.64 | 0.51 |
| trace | width 10 % | entry_same | 4.4 | 72 | 0.82 | 163 | 163 | 152 | 377 | 0.24 | 0.07 |
| trace | width 10 % | entry_same | 8.7 | 72 | 0.82 | 83 | 82 | 77 | 190 | 0.44 | 0.24 |
| trace | width 10 % | entry_same | 10 | 72 | 0.82 | 72 | 72 | 67 | 166 | 0.49 | 0.26 |
| trace | width 10 % | entry | 4.4 | 72 | 0.82 | 163 | 163 | 152 | 377 | 0.24 | 0.07 |
| trace | width 10 % | entry | 8.7 | 72 | 0.82 | 83 | 82 | 77 | 190 | 0.44 | 0.24 |
| trace | width 10 % | entry | 10 | 72 | 0.82 | 72 | 72 | 67 | 166 | 0.49 | 0.26 |
| trace | width 10 % | exit | 4.4 | 72 | 0.85 | 189 | 187 | 119 | 425 | 0.19 | 0.07 |
| trace | width 10 % | exit | 8.7 | 72 | 0.85 | 95 | 95 | 60 | 215 | 0.54 | 0.18 |
| trace | width 10 % | exit | 10 | 72 | 0.85 | 83 | 82 | 52 | 187 | 0.56 | 0.24 |
| trace | width 10 % | blind | 4.4 | 72 | 1.00 | 183 | 183 | 186 | 349 | 0.21 | 0.08 |
| trace | width 10 % | blind | 8.7 | 72 | 1.00 | 93 | 93 | 94 | 176 | 0.28 | 0.21 |
| trace | width 10 % | blind | 10 | 72 | 1.00 | 81 | 81 | 82 | 154 | 0.36 | 0.21 |
| trace | width 20 % | mean | 4.4 | 72 | 0.82 | 112 | 113 | 77 | 267 | 0.44 | 0.22 |
| trace | width 20 % | mean | 8.7 | 72 | 0.82 | 57 | 57 | 39 | 135 | 0.61 | 0.44 |
| trace | width 20 % | mean | 10 | 72 | 0.82 | 49 | 50 | 34 | 118 | 0.64 | 0.49 |
| trace | width 20 % | entry_same | 4.4 | 72 | 0.82 | 228 | 230 | 204 | 405 | 0.04 | 0.04 |
| trace | width 20 % | entry_same | 8.7 | 72 | 0.82 | 115 | 116 | 103 | 205 | 0.17 | 0.04 |
| trace | width 20 % | entry_same | 10 | 72 | 0.82 | 100 | 101 | 90 | 178 | 0.18 | 0.06 |
| trace | width 20 % | entry | 4.4 | 72 | 0.83 | 227 | 230 | 205 | 401 | 0.04 | 0.04 |
| trace | width 20 % | entry | 8.7 | 72 | 0.83 | 115 | 116 | 104 | 203 | 0.17 | 0.04 |
| trace | width 20 % | entry | 10 | 72 | 0.83 | 100 | 101 | 90 | 176 | 0.18 | 0.06 |
| trace | width 20 % | exit | 4.4 | 72 | 0.82 | 172 | 170 | 144 | 284 | 0.14 | 0.06 |
| trace | width 20 % | exit | 8.7 | 72 | 0.82 | 87 | 86 | 73 | 144 | 0.38 | 0.14 |
| trace | width 20 % | exit | 10 | 72 | 0.82 | 76 | 75 | 63 | 125 | 0.46 | 0.18 |
| trace | width 20 % | blind | 4.4 | 72 | 1.00 | 171 | 172 | 153 | 367 | 0.18 | 0.07 |
| trace | width 20 % | blind | 8.7 | 72 | 1.00 | 86 | 87 | 78 | 185 | 0.44 | 0.18 |
| trace | width 20 % | blind | 10 | 72 | 1.00 | 75 | 76 | 67 | 161 | 0.53 | 0.24 |
| second | rigid | mean | 4.4 | 240 | 0.89 | 84 | 83 | 54 | 183 | 0.57 | 0.32 |
| second | rigid | mean | 8.7 | 240 | 0.89 | 42 | 42 | 27 | 93 | 0.77 | 0.56 |
| second | rigid | mean | 10 | 240 | 0.89 | 37 | 37 | 24 | 81 | 0.79 | 0.61 |
| second | rigid | entry_same | 4.4 | 240 | 0.89 | 105 | 105 | 80 | 181 | 0.42 | 0.22 |
| second | rigid | entry_same | 8.7 | 240 | 0.89 | 53 | 53 | 40 | 91 | 0.72 | 0.42 |
| second | rigid | entry_same | 10 | 240 | 0.89 | 46 | 46 | 35 | 80 | 0.75 | 0.46 |
| second | rigid | entry | 4.4 | 240 | 0.91 | 105 | 105 | 80 | 181 | 0.43 | 0.22 |
| second | rigid | entry | 8.7 | 240 | 0.91 | 53 | 53 | 40 | 91 | 0.73 | 0.42 |
| second | rigid | entry | 10 | 240 | 0.91 | 46 | 46 | 35 | 79 | 0.76 | 0.47 |
| second | rigid | exit | 4.4 | 240 | 0.92 | 124 | 124 | 83 | 248 | 0.42 | 0.23 |
| second | rigid | exit | 8.7 | 240 | 0.92 | 63 | 63 | 42 | 125 | 0.70 | 0.42 |
| second | rigid | exit | 10 | 240 | 0.92 | 55 | 55 | 36 | 109 | 0.73 | 0.47 |
| second | width 10 % | mean | 4.4 | 72 | 0.89 | 63 | 63 | 50 | 132 | 0.60 | 0.39 |
| second | width 10 % | mean | 8.7 | 72 | 0.89 | 32 | 32 | 26 | 67 | 0.76 | 0.60 |
| second | width 10 % | mean | 10 | 72 | 0.89 | 28 | 28 | 22 | 58 | 0.79 | 0.61 |
| second | width 10 % | entry_same | 4.4 | 72 | 0.89 | 105 | 106 | 114 | 179 | 0.28 | 0.10 |
| second | width 10 % | entry_same | 8.7 | 72 | 0.89 | 53 | 53 | 58 | 90 | 0.56 | 0.26 |
| second | width 10 % | entry_same | 10 | 72 | 0.89 | 46 | 47 | 50 | 79 | 0.60 | 0.32 |
| second | width 10 % | entry | 4.4 | 72 | 0.90 | 104 | 105 | 112 | 179 | 0.29 | 0.10 |
| second | width 10 % | entry | 8.7 | 72 | 0.90 | 53 | 53 | 57 | 90 | 0.57 | 0.28 |
| second | width 10 % | entry | 10 | 72 | 0.90 | 46 | 46 | 49 | 79 | 0.61 | 0.33 |
| second | width 10 % | exit | 4.4 | 72 | 0.90 | 113 | 113 | 91 | 197 | 0.26 | 0.08 |
| second | width 10 % | exit | 8.7 | 72 | 0.90 | 57 | 57 | 46 | 99 | 0.67 | 0.25 |
| second | width 10 % | exit | 10 | 72 | 0.90 | 50 | 50 | 40 | 86 | 0.67 | 0.32 |
| second | width 20 % | mean | 4.4 | 72 | 0.92 | 95 | 96 | 53 | 224 | 0.60 | 0.24 |
| second | width 20 % | mean | 8.7 | 72 | 0.92 | 48 | 48 | 27 | 113 | 0.79 | 0.57 |
| second | width 20 % | mean | 10 | 72 | 0.92 | 42 | 42 | 23 | 99 | 0.81 | 0.65 |
| second | width 20 % | entry_same | 4.4 | 72 | 0.92 | 167 | 166 | 166 | 289 | 0.19 | 0.11 |
| second | width 20 % | entry_same | 8.7 | 72 | 0.92 | 84 | 84 | 84 | 146 | 0.33 | 0.19 |
| second | width 20 % | entry_same | 10 | 72 | 0.92 | 73 | 73 | 73 | 127 | 0.33 | 0.22 |
| second | width 20 % | entry | 4.4 | 72 | 0.92 | 167 | 166 | 166 | 289 | 0.19 | 0.11 |
| second | width 20 % | entry | 8.7 | 72 | 0.92 | 84 | 84 | 84 | 146 | 0.33 | 0.19 |
| second | width 20 % | entry | 10 | 72 | 0.92 | 73 | 73 | 73 | 127 | 0.33 | 0.22 |
| second | width 20 % | exit | 4.4 | 72 | 0.93 | 168 | 169 | 158 | 272 | 0.11 | 0.06 |
| second | width 20 % | exit | 8.7 | 72 | 0.93 | 85 | 85 | 80 | 137 | 0.35 | 0.11 |
| second | width 20 % | exit | 10 | 72 | 0.93 | 74 | 74 | 70 | 119 | 0.46 | 0.15 |

Change of width from the two edges, error in km.

| setting | case | pairs | used | bias | std | 68th | correlation of the two shifts |
|---|---|---|---|---|---|---|---|
| trace | rigid | 240 | 0.82 | 4.9 | 75.5 | 63.9 | -0.20 |
| trace | width 10 % | 72 | 0.82 | -5.3 | 66.7 | 33.9 | nan |
| trace | width 20 % | 72 | 0.82 | 12.4 | 73.9 | 63.4 | nan |
| second | rigid | 240 | 0.89 | 4.8 | 41.0 | 32.0 | 0.07 |
| second | width 10 % | 72 | 0.89 | -6.5 | 33.4 | 30.0 | nan |
| second | width 20 % | 72 | 0.92 | -0.7 | 43.3 | 35.9 | nan |

## Check of the rigid shortcut: the second pass again with the depletion moved

* `trace`, entry edge: the same flag in 0.88 of 216 ionograms, the same edge in 0.62 of 24 passes.
* `trace`, exit edge: the same flag in 0.92 of 216 ionograms, the same edge in 0.71 of 24 passes.
* `second`, entry edge: the same flag in 0.94 of 216 ionograms, the same edge in 0.71 of 24 passes.
* `second`, exit edge: the same flag in 0.98 of 216 ionograms, the same edge in 0.88 of 24 passes.

---

Run 2026-12-26T12:06:35+00:00.  Provenance is in `manifest.json` next to this file.  Rerunning `tss study wp5_route_two_walls_exit` from the same commit and the same configuration reproduces it.
