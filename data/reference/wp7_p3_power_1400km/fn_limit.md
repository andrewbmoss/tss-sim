# The density limit of the 1400 km cells

Definitions.  A scored run is an in-band scene (`scene_band` of at least 1), weighted by `scene_weight`.  A run passes when `sci07_m` is at most 20 km;
a run with no `sci07_m` (no trace, no estimate) fails.  `f_N` is `scene_fn_sat_hz`, the plasma frequency at the spacecraft; `N_e = f^2 / 80.6` in m^-3
(`1.24e10 * f_MHz^2`).  `f_lim` at a rate r is the lowest `f_N` such that the scenes with `f_N` at or above it pass at a weighted rate of at least r (the cumulative pass
rate is scanned from the top down to the lowest `f_N` at which it is still at least r; it is not monotone, and failures at high `f_N` are not caused by
the density); `n_above` is the number of scenes at or above `f_lim`.  Table (d) is a straight interpolation of log f_N of the median against altitude between the four altitudes of the grid: an inference, not a run.
INS-14 stays at 1 W; the 2, 5 and 10 W rows are a survey.

O1 solar minimum has only 71 in-band scenes: its limits are coarse (a change of a few scenes moves them).

## (a) The lowest f_N that still passes SCI-07, by antenna

| set | antenna_m | power_w | n_scored | f_lim_0.90_mhz | ne_0.90_m3 | n_above_0.90 | rate_0.90 | f_lim_0.95_mhz | ne_0.95_m3 | n_above_0.95 | rate_0.95 | pass_rate_all | no_estimate_rate |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1400 km, four cases, 1 W | 5 | 1 | 342 | 0.7973 | 7.886e+09 | 183 | 0.9018 | 1.358 | 2.289e+10 | 45 | 0.9552 | 0.5381 | 0.3854 |
| 1400 km, four cases, 1 W | 10 | 1 | 342 | 0.4355 | 2.353e+09 | 302 | 0.9021 | 0.4894 | 2.972e+09 | 281 | 0.9504 | 0.8104 | 0.03152 |
| 1400 km, four cases, 1 W | 20 | 1 | 342 | 0.3576 | 1.587e+09 | 333 | 0.9025 | 0.4381 | 2.381e+09 | 301 | 0.9505 | 0.8819 | 0.002837 |
| 1400 km, four cases, 1 W | 40 | 1 | 342 | 0.4135 | 2.121e+09 | 314 | 0.9005 | 1.581 | 3.103e+10 | 7 | 1 | 0.86 | 0 |
| 1400 km, O1 solar minimum, 1 W | 5 | 1 | 71 | 0.9421 | 1.101e+10 | 5 | 1 | 0.9421 | 1.101e+10 | 5 | 1 | 0.1268 | 0.831 |
| 1400 km, O1 solar minimum, 1 W | 10 | 1 | 71 | 0.4894 | 2.972e+09 | 40 | 0.9 | 0.5323 | 3.516e+09 | 27 | 0.963 | 0.5493 | 0.1268 |
| 1400 km, O1 solar minimum, 1 W | 20 | 1 | 71 | 0.4324 | 2.319e+09 | 54 | 0.9074 | 0.4817 | 2.879e+09 | 43 | 0.9535 | 0.7324 | 0.01408 |
| 1400 km, O1 solar minimum, 1 W | 40 | 1 | 71 | 0.3873 | 1.861e+09 | 61 | 0.9016 | 0.4188 | 2.176e+09 | 57 | 0.9649 | 0.7887 | 0 |
| 1400 km, O1 solar minimum, survey | 5 | 2 | 71 | 0.5861 | 4.263e+09 | 21 | 0.9048 | 0.6439 | 5.143e+09 | 17 | 1 | 0.2676 | 0.6901 |
| 1400 km, O1 solar minimum, survey | 5 | 5 | 71 | 0.5446 | 3.68e+09 | 24 | 0.9167 | 0.5603 | 3.895e+09 | 23 | 0.9565 | 0.338 | 0.4648 |
| 1400 km, O1 solar minimum, survey | 5 | 10 | 71 | 0.529 | 3.472e+09 | 28 | 0.9286 | 0.5357 | 3.56e+09 | 26 | 0.9615 | 0.4366 | 0.2535 |
| 1400 km, O1 solar minimum, survey | 10 | 2 | 71 | 0.463 | 2.66e+09 | 44 | 0.9091 | 0.4892 | 2.969e+09 | 42 | 0.9524 | 0.6197 | 0.02817 |
| 1400 km, O1 solar minimum, survey | 10 | 5 | 71 | 0.4381 | 2.381e+09 | 52 | 0.9038 | 0.4817 | 2.879e+09 | 43 | 0.9535 | 0.662 | 0.01408 |
| 1400 km, O1 solar minimum, survey | 10 | 10 | 71 | 0.4381 | 2.381e+09 | 52 | 0.9038 | 0.4894 | 2.971e+09 | 41 | 0.9512 | 0.7183 | 0 |
| 1400 km, O1 solar minimum, survey | 20 | 2 | 71 | 0.3939 | 1.925e+09 | 60 | 0.9 | 0.4336 | 2.332e+09 | 53 | 0.9623 | 0.7746 | 0 |
| 1400 km, O1 solar minimum, survey | 20 | 5 | 71 | 0.3873 | 1.861e+09 | 61 | 0.9016 | 0.4324 | 2.319e+09 | 54 | 0.963 | 0.7887 | 0 |
| 1400 km, O1 solar minimum, survey | 20 | 10 | 71 | 0.4324 | 2.319e+09 | 54 | 0.9074 | 0.9441 | 1.106e+10 | 4 | 1 | 0.7324 | 0 |

## (b) Share of orbit samples below the 0.33 MHz band edge (not sounded), weighted

| altitude_km | cls | solar | season | n | n_below | share_below_edge |
|---|---|---|---|---|---|---|
| 500 | O1 | max | all | 100 | 0 | 0 |
| 500 | O1 | min | all | 100 | 0 | 0 |
| 500 | O2 | max | all | 100 | 0 | 0 |
| 500 | O2 | min | all | 100 | 0 | 0 |
| 700 | O1 | max | all | 100 | 0 | 0 |
| 700 | O1 | min | all | 100 | 5 | 0.00235 |
| 700 | O2 | max | all | 100 | 2 | 0.0001 |
| 700 | O2 | min | all | 100 | 1 | 5e-05 |
| 900 | O1 | max | all | 100 | 3 | 0.00015 |
| 900 | O1 | min | all | 100 | 5 | 0.047 |
| 900 | O2 | max | all | 100 | 5 | 0.00055 |
| 900 | O2 | min | all | 100 | 5 | 0.00945 |
| 1400 | O1 | max | all | 100 | 5 | 0.0062 |
| 1400 | O1 | min | all | 100 | 29 | 0.2937 |
| 1400 | O2 | max | all | 100 | 5 | 0.0037 |
| 1400 | O2 | min | all | 100 | 19 | 0.1894 |
| 1400 | O1 | max | DJF | 25 | 1 | 0.0049 |
| 1400 | O1 | max | JJA | 23 | 2 | 0.01115 |
| 1400 | O1 | max | MAM | 26 | 2 | 0.009829 |
| 1400 | O1 | max | SON | 26 | 0 | 0 |
| 1400 | O1 | min | DJF | 20 | 7 | 0.354 |
| 1400 | O1 | min | JJA | 19 | 3 | 0.1603 |
| 1400 | O1 | min | MAM | 30 | 7 | 0.2365 |
| 1400 | O1 | min | SON | 31 | 12 | 0.3913 |
| 1400 | O2 | max | DJF | 24 | 0 | 0 |
| 1400 | O2 | max | JJA | 32 | 3 | 0.007239 |
| 1400 | O2 | max | MAM | 25 | 1 | 0.002935 |
| 1400 | O2 | max | SON | 19 | 1 | 0.003904 |
| 1400 | O2 | min | DJF | 25 | 7 | 0.2791 |
| 1400 | O2 | min | JJA | 32 | 7 | 0.218 |
| 1400 | O2 | min | MAM | 22 | 2 | 0.09056 |
| 1400 | O2 | min | SON | 21 | 3 | 0.1423 |

## (c) 10, 50 and 90 per cent of f_N at the spacecraft

| altitude_km | solar | season | n | p10_mhz | p50_mhz | p90_mhz |
|---|---|---|---|---|---|---|
| 500 | max | all | 200 | 2.868 | 5.364 | 8.703 |
| 700 | max | all | 200 | 1.693 | 3.024 | 4.445 |
| 900 | max | all | 200 | 1.169 | 1.913 | 2.824 |
| 1400 | max | all | 200 | 0.6275 | 1.131 | 1.496 |
| 500 | max | DJF | 50 | 2.868 | 4.505 | 8.144 |
| 700 | max | DJF | 41 | 1.4 | 2.484 | 4.568 |
| 900 | max | DJF | 52 | 1.169 | 1.711 | 2.76 |
| 1400 | max | DJF | 49 | 0.6214 | 0.998 | 1.447 |
| 500 | max | JJA | 48 | 2.498 | 5.416 | 8.703 |
| 700 | max | JJA | 57 | 1.507 | 2.893 | 3.906 |
| 900 | max | JJA | 53 | 0.8597 | 1.746 | 2.706 |
| 1400 | max | JJA | 55 | 0.5496 | 1.131 | 1.373 |
| 500 | max | MAM | 59 | 3.686 | 6.139 | 9.58 |
| 700 | max | MAM | 60 | 1.848 | 3.089 | 4.496 |
| 900 | max | MAM | 54 | 1.315 | 2.299 | 2.999 |
| 1400 | max | MAM | 51 | 0.7043 | 1.204 | 1.584 |
| 500 | max | SON | 43 | 2.68 | 5.267 | 8.16 |
| 700 | max | SON | 42 | 1.939 | 3.416 | 4.669 |
| 900 | max | SON | 41 | 1.5 | 1.947 | 2.71 |
| 1400 | max | SON | 45 | 0.6832 | 1.199 | 1.477 |
| 500 | min | all | 200 | 1.088 | 2.198 | 4.403 |
| 700 | min | all | 200 | 0.6427 | 1.253 | 2.463 |
| 900 | min | all | 200 | 0.4485 | 0.8557 | 1.609 |
| 1400 | min | all | 200 | 0.2275 | 0.4744 | 0.8933 |
| 500 | min | DJF | 52 | 1.003 | 2.051 | 4.412 |
| 700 | min | DJF | 52 | 0.542 | 1.309 | 2.49 |
| 900 | min | DJF | 54 | 0.4463 | 0.8561 | 1.642 |
| 1400 | min | DJF | 45 | 0.1886 | 0.5 | 0.8547 |
| 500 | min | JJA | 52 | 1.221 | 2.05 | 3.687 |
| 700 | min | JJA | 48 | 0.7205 | 1.114 | 2.236 |
| 900 | min | JJA | 56 | 0.3756 | 0.7398 | 1.348 |
| 1400 | min | JJA | 51 | 0.2984 | 0.4694 | 0.7712 |
| 500 | min | MAM | 48 | 1.17 | 2.29 | 4.792 |
| 700 | min | MAM | 45 | 0.6427 | 1.065 | 2.09 |
| 900 | min | MAM | 39 | 0.4485 | 0.8244 | 1.517 |
| 1400 | min | MAM | 52 | 0.2819 | 0.4894 | 0.864 |
| 500 | min | SON | 48 | 1.242 | 2.397 | 4.656 |
| 700 | min | SON | 55 | 0.7311 | 1.408 | 2.691 |
| 900 | min | SON | 51 | 0.518 | 1.029 | 1.811 |
| 1400 | min | SON | 52 | 0.2273 | 0.4598 | 0.9943 |

## (d) Altitude at which the median f_N equals f_lim (0.90): an interpolation, an inference, not a run

| antenna_m | solar | season | f_lim_0.90_mhz | altitude_km | note |
|---|---|---|---|---|---|
| 5 | max | all | 0.7973 | 1732 | extrapolated above the highest altitude |
| 5 | max | DJF | 0.7973 | 1608 | extrapolated above the highest altitude |
| 5 | max | JJA | 0.7973 | 1802 | extrapolated above the highest altitude |
| 5 | max | MAM | 0.7973 | 1719 | extrapolated above the highest altitude |
| 5 | max | SON | 0.7973 | 1821 | extrapolated above the highest altitude |
| 5 | min | all | 0.7973 | 960 | interpolated |
| 5 | min | DJF | 0.7973 | 966.2 | interpolated |
| 5 | min | JJA | 0.7973 | 863.4 | interpolated |
| 5 | min | MAM | 0.7973 | 932.1 | interpolated |
| 5 | min | SON | 0.7973 | 1058 | interpolated |
| 10 | max | all | 0.4355 | 2307 | extrapolated above the highest altitude |
| 10 | max | DJF | 0.4355 | 2169 | extrapolated above the highest altitude |
| 10 | max | JJA | 0.4355 | 2499 | extrapolated above the highest altitude |
| 10 | max | MAM | 0.4355 | 2186 | extrapolated above the highest altitude |
| 10 | max | SON | 0.4355 | 2444 | extrapolated above the highest altitude |
| 10 | min | all | 0.4355 | 1473 | extrapolated above the highest altitude |
| 10 | min | DJF | 0.4355 | 1528 | extrapolated above the highest altitude |
| 10 | min | JJA | 0.4355 | 1482 | extrapolated above the highest altitude |
| 10 | min | MAM | 0.4355 | 1512 | extrapolated above the highest altitude |
| 10 | min | SON | 0.4355 | 1434 | extrapolated above the highest altitude |
| 20 | max | all | 0.3576 | 2495 | extrapolated above the highest altitude |
| 20 | max | DJF | 0.3576 | 2352 | extrapolated above the highest altitude |
| 20 | max | JJA | 0.3576 | 2726 | extrapolated above the highest altitude |
| 20 | max | MAM | 0.3576 | 2338 | extrapolated above the highest altitude |
| 20 | max | SON | 0.3576 | 2647 | extrapolated above the highest altitude |
| 20 | min | all | 0.3576 | 1640 | extrapolated above the highest altitude |
| 20 | min | DJF | 0.3576 | 1712 | extrapolated above the highest altitude |
| 20 | min | JJA | 0.3576 | 1699 | extrapolated above the highest altitude |
| 20 | min | MAM | 0.3576 | 1701 | extrapolated above the highest altitude |
| 20 | min | SON | 0.3576 | 1556 | extrapolated above the highest altitude |
| 40 | max | all | 0.4135 | 2357 | extrapolated above the highest altitude |
| 40 | max | DJF | 0.4135 | 2217 | extrapolated above the highest altitude |
| 40 | max | JJA | 0.4135 | 2558 | extrapolated above the highest altitude |
| 40 | max | MAM | 0.4135 | 2226 | extrapolated above the highest altitude |
| 40 | max | SON | 0.4135 | 2498 | extrapolated above the highest altitude |
| 40 | min | all | 0.4135 | 1516 | extrapolated above the highest altitude |
| 40 | min | DJF | 0.4135 | 1577 | extrapolated above the highest altitude |
| 40 | min | JJA | 0.4135 | 1539 | extrapolated above the highest altitude |
| 40 | min | MAM | 0.4135 | 1562 | extrapolated above the highest altitude |
| 40 | min | SON | 0.4135 | 1466 | extrapolated above the highest altitude |
