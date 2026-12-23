# wp6_f4_stage_b

WP6, F4: the tracker on ISIS-2 ionograms against TOPIST's O trace, one row per setting of the F4 switches, scored on the exit lines

Status: **implemented**.  Work packages: WP6.  Claims: C2.  Requirements: SCI-05, SCI-07.

46 passes tracked under 8 rows (368 runs, 18 workers, 1.3 min).  Each line is a share of passes or of samples, scored against TOPIST's hand scaling (not truth).  Lines: found_median >= 50 %; found_q25 >= 25 %; above_top <= 20 %; start >= 60 %; fof2 >= 60 %.

| Row | found_median | found_q25 | above_top | start | fof2 | found, mean | no sample found | f_N old line | lines met |
|---|---|---|---|---|---|---|---|---|---|
| as_built | 21.5 % ✗ | 0.0 % ✗ | 83.5 % ✗ | 30.4 % ✗ | 7.3 % ✗ | 24.1 % | 16 of 46 | 2.2 % | 0 of 5 |
| xo_order | 15.3 % ✗ | 0.0 % ✗ | 86.6 % ✗ | 28.3 % ✗ | 7.5 % ✗ | 26.8 % | 13 of 46 | 2.2 % | 0 of 5 |
| streak_bridge | 26.6 % ✗ | 1.9 % ✗ | 74.0 % ✗ | 4.3 % ✗ | 7.3 % ✗ | 29.6 % | 10 of 46 | 2.2 % | 0 of 5 |
| moving_trace | 22.6 % ✗ | 0.0 % ✗ | 83.6 % ✗ | 32.6 % ✗ | 7.5 % ✗ | 26.4 % | 17 of 46 | 4.3 % | 0 of 5 |
| xo_bridge | 29.2 % ✗ | 1.9 % ✗ | 70.6 % ✗ | 4.3 % ✗ | 7.3 % ✗ | 32.3 % | 10 of 46 | 2.2 % | 0 of 5 |
| xo_bridge_moving | 36.2 % ✗ | 1.9 % ✗ | 75.0 % ✗ | 19.6 % ✗ | 7.3 % ✗ | 33.0 % | 11 of 46 | 8.7 % | 0 of 5 |
| trace_end | 21.5 % ✗ | 0.0 % ✗ | 80.7 % ✗ | 30.4 % ✗ | 7.9 % ✗ | 24.1 % | 16 of 46 | 2.2 % | 0 of 5 |
| xo_bridge_moving_trace_end | 36.2 % ✗ | 1.9 % ✗ | 70.6 % ✗ | 19.6 % ✗ | 10.3 % ✗ | 33.0 % | 11 of 46 | 8.7 % | 0 of 5 |

✗ marks a line that is not met.  The cusp foF2 line is over the passes that have a fit (counts in the JSON).

---

Run 2026-12-23T01:38:16+00:00.  Provenance is in `manifest.json` next to this file.  Rerunning `tss study wp6_f4_stage_b` from the same commit and the same configuration reproduces it.
