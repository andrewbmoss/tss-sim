# Truth-trace route two at 900 km, 5, 10 and 20 m (diagnostic pins)

`wp7_p3_diag_route_two_900km_5m_truth`, `_10m_truth`, `_20m_truth`: `wp5_route_two` with `truth_trace=true` (stage `route5_truth`, `route10_truth`, `route20_truth`
of `scripts/wp7_p3_run.py`), configurations `wp7_a1_900km_5m`, `_10m` and `_20m`, six Chapman profiles, **one seed** (150 pairs per case and interval, 276 passes), strict at 4ba332e of
`claude/wp7-diag-1798396347`, clean tree, 28 December 2026, 22:55 to 23:13 Denver (about 6 min each on 18 workers).  Nothing already pinned is changed.

**What they are.**  Diagnostic runs, not a result of the chain as it flies: the noise-free passes invert the TRUE O and X ranges of the echoes (the starting priors and sample flags
as the tracker left them), to separate the trace the tracker reads from everything after it (geometry, inversion).  The noise-free passes do not depend on the seed or on the
antenna, which is why the three runs agree to the digit (42, 51, 45 and 53 m).

**What they are not.**  The `tracker` rows inside them are noisy passes of **one seed** with the start rule at its default (on): 150 pairs, against about 1,500 in the pins
(10 seeds), and at 5 m the start rule is on whereas the 5 m pin `wp7_p3_c3_route_two_900km` ran with it off.  They are **not like for like** with the pins and are not used here.
Only the truth-start (noise-free) rows are compared.

## Height-shift error, noise-free, truth start: median absolute error of z2 - z1 in m, at 1.0, 2.0, 4.4 and 8.7 min

| Antenna | Run | 1.0 min | 2.0 min | 4.4 min | 8.7 min |
|---|---|---|---|---|---|
| 5 m | truth trace | 42 | 51 | 45 | 53 |
| 5 m | pin `wp7_p3_c3_route_two_900km` | 1955 | 2589 | 2125 | 2247 |
| 10 m | truth trace | 42 | 51 | 45 | 53 |
| 10 m | pin `wp7_p3_c3_route_two_900km_10m` | 1443 | 2105 | 970 | 1110 |
| 20 m | truth trace | 42 | 51 | 45 | 53 |
| 20 m | pin `wp7_p3_c3_route_two_900km_20m` | 2997 | 961 | 1195 | 2778 |

For scale, the 500 km 5 m pin gives 254, 204, 68 and 132 m.  With the true trace the 900 km error is 42 to 53 m at every antenna length; with the tracker's trace it is 1.0 to 3.0 km.
The 900 km noise-free error is therefore the trace the tracker reads (its sample selection), not the geometry or the retrieval.

## Drift error, truth start: median absolute error in m/s (95th percentile in brackets)

| Antenna | Run | 1.0 min | 2.0 min | 4.4 min | 8.7 min |
|---|---|---|---|---|---|
| 5 m | truth trace | 23.0 (113) | 10.3 (143) | 6.4 (37) | 2.9 (13) |
| 5 m | pin | 44.2 (834) | 17.9 (134) | 9.1 (48) | 3.9 (25) |
| 10 m | truth trace | 23.8 (103) | 16.2 (75) | 4.6 (25) | 2.7 (21) |
| 10 m | pin | 32.2 (156) | 16.9 (74) | 6.9 (35) | 3.5 (19) |
| 20 m | truth trace | 40.1 (324) | 24.3 (107) | 13.9 (48) | 3.5 (38) |
| 20 m | pin | 43.9 (198) | 21.6 (105) | 10.5 (42) | 4.5 (28) |

The true trace helps the drift error clearly only at 5 m, a little at 10 m, and not at 20 m, so most of the drift error at these intervals is not the trace.

## sigma_w

Not computed for these runs, and the estimator does not apply: `sigma_w` and `sigma_w_robust` of `wp5_route_two` are the standard deviation and 1.4826 times the median absolute deviation
of the drift error **down the seeds**, and `_nanmad` needs at least three seeds (`_nanstd` two) at each position.  These runs have one seed, and the noise-free truth passes do not vary
with the seed, so their spread across seeds is zero by construction.  The robust sigma_w of the pins, for reference (median over positions, m/s, 1.0, 2.0, 4.4 and 8.7 min; truth-start rows of the
pins):

| Antenna | Run | 1.0 min | 2.0 min | 4.4 min | 8.7 min |
|---|---|---|---|---|---|
| 5 m | pin | 66.0 | 24.8 | 12.5 | 5.2 |
| 10 m | pin | 48.4 | 23.5 | 11.6 | 5.4 |
| 20 m | pin | 64.8 | 26.7 | 15.7 | 7.4 |

To get a sigma_w of the tracker's trace with the true start, use the pins; to get one for the true trace, the noise would have to be on, which is a different diagnostic (route two with noise and `truth_trace`, three or more seeds, about 6 min per seed on 18 workers).
