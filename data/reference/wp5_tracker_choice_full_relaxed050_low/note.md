# Tracker choice: third survivor on all of ISIS-1 (14 December 2026)

`relaxed050_low` (relaxed rise limit with `up_frac_relaxed` 0.50, and `preset: low_start`).  Made by `scripts/score_tracker_candidates.py` at 835435b (merged master), from a clean tree, on 18 workers, with no resumes.  One JSON line per run (`job`, `row`), gzipped.  Scored against `wp5_tracker_choice_baseline` by section 3.1 of the Dissertation's `Plans/WP5_rebaseline_plan.md`.

| Over 15,580 ISIS-1 runs | unchanged | relaxed050_low |
|---|---|---|
| pass both SCI-05 and SCI-07 | 13,134 | 13,962 |
| pass SCI-05 | 13,314 | 14,123 |
| pass SCI-07 | 14,227 | 14,596 |

880 runs gain a pass of both and 52 lose it.  It reaches less of the span in 577 runs (3,385 km in all, at
most 150 km in one run) and more in 2,358 runs (40,895 km in all).  No model-profile verdict is lost.
