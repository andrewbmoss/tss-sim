# wp6_f0_threshold

WP6: the start check's 12-step threshold and 0.65-step offset, from the pinned campaign outputs

Status: **implemented**.  Work packages: WP6, WP4.  Claims: C2.  Requirements: SCI-05, SCI-07, SCI-18.

## (a) The window

860 runs of `data/reference/wp6_baseline` with a trace; 393 have a single resonance or a trace start below the lowest traced O sample, which is what the far-low rule checks.  Good: the prior within 2 steps of the true f_N; gross: more than that below it; late: more than that above it (an upper bound cannot catch those).

| | Runs | Largest good gap (steps) | Gross gaps (steps) | Late |
|---|---|---|---|---|
| all | 393 (382 good, 2 gross) | 9.62 | 17.83, 19.95 | 9 |

Thresholds from 9.62 to 17.83 steps refuse every gross start and keep every good one.  **12 steps is inside the window.**  With a tolerance of half a step the largest good gap is 9.62.  The TV quotes 9.6 and 17.8 and 19.9 steps: the same.

With the corrected reading and no check (`data/reference/trk_fix1_campaign`): largest good gap 9.62, gross gaps 17.83, 19.95.  With the check at 12 (`data/reference/trk_both_campaign`) the far-low rule replaced `isis:1759:1760:off`, `isis:2489:2490:on`; the gross runs are `isis:1759:1760:off`, `isis:2489:2490:on`.

## (b) Split sample

The threshold chosen on the fitting set is the middle of its window when it has gross starts, and its largest good gap plus 1 step when it has none.

| Fit on | Test on | Fit window (steps) | Chosen | Test: good refused / gross missed (chosen) | Test: good refused / gross missed (12) |
|---|---|---|---|---|---|
| chapman | isis1 | 1.50 to none gross | 2.50 | 6 of 337 / 0 of 2 | 0 of 337 / 0 of 2 |
| isis1 | chapman | 9.62 to 17.83 | 13.73 | 0 of 45 / 0 of 0 | 0 of 45 / 0 of 0 |

## (c) The threshold from 8 to 15 steps

SCI-05 and SCI-07 medians with the defaults, assembled from the existing outputs: every run takes its `data/reference/trk_both_campaign` scores (both fixes, the check at 12), except a run the far-low rule refuses at 12 but not at the threshold, which takes its `data/reference/trk_fix1_campaign` scores (the unchecked prior, same reading).  A good start refused below 9.62 steps has no output; the median is then the range one changed value allows.

| Threshold (steps) | Good refused | Gross caught | chapman/off: SCI-05 / SCI-07 km | chapman/on: SCI-05 / SCI-07 km | isis1/off: SCI-05 / SCI-07 km | isis1/on: SCI-05 / SCI-07 km |
|---|---|---|---|---|---|---|
| 8 | 1 | 2 of 2 | 0.0156 / 1.77 | 0.0108 / 1.37 | 0.0332 / 5.53 | 0.0301 to 0.0302 / 5.58 to 5.60 |
| 8.5 | 1 | 2 of 2 | 0.0156 / 1.77 | 0.0108 / 1.37 | 0.0332 / 5.53 | 0.0301 to 0.0302 / 5.58 to 5.60 |
| 9 | 1 | 2 of 2 | 0.0156 / 1.77 | 0.0108 / 1.37 | 0.0332 / 5.53 | 0.0301 to 0.0302 / 5.58 to 5.60 |
| 9.5 | 1 | 2 of 2 | 0.0156 / 1.77 | 0.0108 / 1.37 | 0.0332 / 5.53 | 0.0301 to 0.0302 / 5.58 to 5.60 |
| 10 | 0 | 2 of 2 | 0.0156 / 1.77 | 0.0108 / 1.37 | 0.0332 / 5.53 | 0.0302 / 5.60 |
| 10.5 | 0 | 2 of 2 | 0.0156 / 1.77 | 0.0108 / 1.37 | 0.0332 / 5.53 | 0.0302 / 5.60 |
| 11 | 0 | 2 of 2 | 0.0156 / 1.77 | 0.0108 / 1.37 | 0.0332 / 5.53 | 0.0302 / 5.60 |
| 11.5 | 0 | 2 of 2 | 0.0156 / 1.77 | 0.0108 / 1.37 | 0.0332 / 5.53 | 0.0302 / 5.60 |
| 12 | 0 | 2 of 2 | 0.0156 / 1.77 | 0.0108 / 1.37 | 0.0332 / 5.53 | 0.0302 / 5.60 |
| 12.5 | 0 | 2 of 2 | 0.0156 / 1.77 | 0.0108 / 1.37 | 0.0332 / 5.53 | 0.0302 / 5.60 |
| 13 | 0 | 2 of 2 | 0.0156 / 1.77 | 0.0108 / 1.37 | 0.0332 / 5.53 | 0.0302 / 5.60 |
| 13.5 | 0 | 2 of 2 | 0.0156 / 1.77 | 0.0108 / 1.37 | 0.0332 / 5.53 | 0.0302 / 5.60 |
| 14 | 0 | 2 of 2 | 0.0156 / 1.77 | 0.0108 / 1.37 | 0.0332 / 5.53 | 0.0302 / 5.60 |
| 14.5 | 0 | 2 of 2 | 0.0156 / 1.77 | 0.0108 / 1.37 | 0.0332 / 5.53 | 0.0302 / 5.60 |
| 15 | 0 | 2 of 2 | 0.0156 / 1.77 | 0.0108 / 1.37 | 0.0332 / 5.53 | 0.0302 / 5.60 |

Without the far-low rule (the runs it refuses at 12 from `data/reference/trk_fix1_campaign`): chapman/off 0.0156 / 1.77 km; chapman/on 0.0108 / 1.37 km; isis1/off 0.0335 / 5.57 km; isis1/on 0.0302 / 5.60 km.  Without either rule (every run from `data/reference/trk_fix1_campaign`): chapman/off 0.0110 / 1.27 km; chapman/on 0.0108 / 1.37 km; isis1/off 0.0402 / 6.91 km; isis1/on 0.0304 / 5.64 km.

## (d) The fallback offset

How far the lowest traced O sample lies above the true f_N, in steps: over the runs whose start fell back on it (`f0_source` `lowest_trace`, where the offset applies) and over every run with a trace.

| Runs | Set | n | Median | Quartiles | 5th to 95th |
|---|---|---|---|---|---|
| fallback | chapman | 1 | -0.093 | -0.09 to -0.09 | -0.09 to -0.09 |
| fallback | isis1 | 135 | 0.648 | 0.36 to 0.91 | -0.64 to 4.10 |
| fallback | all | 136 | 0.647 | 0.35 to 0.91 | -0.64 to 4.02 |
| every run | chapman | 60 | 0.976 | 0.37 to 1.10 | 0.05 to 1.95 |
| every run | isis1 | 800 | 0.914 | 0.55 to 1.54 | 0.08 to 3.31 |
| every run | all | 860 | 0.921 | 0.55 to 1.49 | 0.07 to 3.07 |

The offset over the fallback runs (error is the start less the truth):

| Offset (steps) | Within half a step | RMS (steps) | Median error (steps) |
|---|---|---|---|
| 0 | 24 % | 2.98 | +0.65 |
| 0.25 | 51 % | 2.90 | +0.40 |
| 0.4 | 65 % | 2.86 | +0.25 |
| 0.5 | 70 % | 2.83 | +0.15 |
| 0.65 | 68 % | 2.80 | -0.00 |
| 0.8 | 62 % | 2.78 | -0.15 |
| 1 | 56 % | 2.76 | -0.35 |

## (e) The regression `chapman:high_night:4:off`

The prior (trace_floor) was +0.41 steps from the truth and at or above the lowest O sample, so the start fell back on that sample, which lay -0.09 steps from the truth at a range of 138 km.  The offset of 0.65 took it to -0.74 steps.  SCI-05 0.0051 to 0.0401, SCI-07 0.98 to 5.00 km (without and with the check).

An offset of at most 0.41 steps keeps this run within half a step; the offset table of (d) gives what a smaller offset costs the other fallback runs.  No offset where the lowest O sample is near (report only):

| Near range (km) | Runs with no offset | Within half a step | RMS (steps) |
|---|---|---|---|
| 100 | 24 | 64 % | 2.79 |
| 150 | 48 | 55 % | 2.80 |
| 200 | 78 | 43 % | 2.82 |

(The regression run's lowest O sample is at 138 km.)

## Verdict

12 steps is inside the window and passes the split-sample test both ways: the threshold stands.

---

Run 2026-12-05T02:21:47+00:00.  Provenance is in `manifest.json` next to this file.  Rerunning `tss study wp6_f0_threshold` from the same commit and the same configuration reproduces it.
