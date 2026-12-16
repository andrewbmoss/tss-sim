# Tracker choice: the screening (13 to 14 December 2026)

All 16 candidates on the 60 model-profile runs and 200 ISIS-1 records (seed 1), clutter on and off.  Made by `scripts/score_tracker_candidates.py` at 835435b (merged master), from a clean tree, on 18 workers, with no resumes.  Each row file holds one JSON line per run (`job`, `row`), gzipped.  The rule and the candidates are section 3.1 of the Dissertation's `Plans/WP5_rebaseline_plan.md`, written before any run.

| candidate | ISIS-1 runs passing both | of | errors | missing | coverage lost (km) | Chapman verdicts lost |
|---|---|---|---|---|---|---|
| relaxed060_low | 358 | 400 | 0 | 0 | 24 | 0 |
| relaxed040_low | 357 | 400 | 0 | 0 | 18 | 0 |
| relaxed050_low | 357 | 400 | 0 | 0 | 20 | 0 |
| relaxed045_low | 357 | 400 | 0 | 0 | 48 | 0 |
| both_low | 357 | 400 | 0 | 0 | 309 | 0 |
| guarded_low | 356 | 400 | 0 | 0 | 311 | 0 |
| unchanged_low | 355 | 400 | 0 | 0 | 18 | 0 |
| per_gap_low | 355 | 400 | 0 | 0 | 309 | 0 |
| relaxed060 | 335 | 400 | 0 | 0 | 10 | 0 |
| relaxed050 | 333 | 400 | 0 | 0 | 6 | 0 |
| both | 332 | 400 | 0 | 0 | 451 | 0 |
| relaxed045 | 331 | 400 | 0 | 0 | 36 | 0 |
| guarded | 331 | 400 | 0 | 0 | 419 | 0 |
| per_gap | 331 | 400 | 0 | 0 | 440 | 0 |
| unchanged | 329 | 400 | 0 | 0 | 0 | 0 |
| relaxed040 | 329 | 400 | 0 | 0 | 4 | 0 |

Pinned Chapman verdicts the new simulator alone loses: 0


Go on to all of ISIS-1: relaxed060_low, relaxed040_low, relaxed050_low, relaxed045_low

## How the rule was applied

* (a) No model-profile verdict that the unchanged tracker passes is lost: all 16 meet it.
* (b) A candidate goes on if it passes at least as many sample runs as the unchanged tracker (329 of 400); the four
  highest go.  relaxed060_low passes 358.
* (c) Ties go to the smaller coverage loss.  relaxed040_low, relaxed050_low, relaxed045_low and both_low pass 357
  each.  Coverage lost (18, 20, 48 and 309 km) puts the first three in and leaves both_low out.

**Close calls.**  The cut after the fourth candidate was made by (c).  `unchanged_low` (355) did not go on, although
`preset: low_start` alone gives 26 of the 29 runs that relaxed060_low gains on the sample, with none lost.  The full
runs therefore do not separate the effect of `low_start` from that of the relaxed rise limit.
