# Tracker choice: first survivor on all of ISIS-1 (14 December 2026)

`relaxed060_low` (relaxed rise limit with `up_frac_relaxed` 0.60, and `preset: low_start`) on the runs of
`wp5_tracker_choice_baseline`, against which it is scored.  Made by `scripts/score_tracker_candidates.py` at 835435b (merged master), from a clean tree, on 18 workers, with no resumes.  Each row file holds one JSON line per run (`job`, `row`), gzipped.  The rule and the candidates are section 3.1 of the Dissertation's `Plans/WP5_rebaseline_plan.md`, written before any run.

| Over 15,580 ISIS-1 runs | unchanged | relaxed060_low |
|---|---|---|
| pass both SCI-05 and SCI-07 | 13,134 | 13,985 |
| pass SCI-05 | 13,314 | 14,142 |
| pass SCI-07 | 14,227 | 14,620 |

907 runs gain a pass of both and 56 lose it.  It reaches less of the span in 597 runs (3,584 km in all, at most
150 km in one run) and more in 2,375 runs (41,108 km in all).  No model-profile verdict is lost.

This is one of four survivors.  The choice by the rule waits for the other three.
