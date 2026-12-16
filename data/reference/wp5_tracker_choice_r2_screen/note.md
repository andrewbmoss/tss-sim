# Tracker choice, second round: the screening (15 December 2026)

Larger rise limits, declared before the round in section 8.1 of the Dissertation's `Plans/WP5_rebaseline_plan.md`:
`relaxed070_low`, `relaxed080_low` and `unbounded_low` (`up_max_m` and `up_cap_m` both 1.05 Mm, no rise limit), each
with `preset: low_start`.  200 ISIS-1 records (seed 1) and the 60 Chapman runs, clutter on and off.  Made by
`scripts/score_tracker_candidates.py screen --second` at 9375f9f (`claude/project-thread-cgjbsr-round2`), from a clean
tree, with no resumes.  The rows of the three comparators are those of the first round (`wp5_tracker_choice_screen`)
and are not repeated here.

| candidate | ISIS-1 runs passing both | of | errors | missing | coverage lost (km) | Chapman verdicts lost |
|---|---|---|---|---|---|---|
| relaxed060_low | 358 | 400 | 0 | 0 | 24 | 0 |
| relaxed080_low | 358 | 400 | 0 | 0 | 42 | 0 |
| relaxed070_low | 358 | 400 | 0 | 0 | 42 | 0 |
| unbounded_low | 356 | 400 | 0 | 0 | 370 | 0 |
| unchanged_low | 355 | 400 | 0 | 0 | 18 | 0 |
| unchanged | 329 | 400 | 0 | 0 | 0 | 0 |

## How the rule was applied

* (a) No model-profile verdict is lost by any candidate.
* The floor is `unchanged_low` (355 of 400), and at most two go on.  All three new candidates pass it.
* `relaxed070_low` and `relaxed080_low` tie at 358 passes and 42 km of coverage lost.  `unbounded_low` passes 356 and
  loses 370 km.  It is third and does not go on.

The sample does not separate them (358, 358, 356 of 400).  The choice is made on all of ISIS-1.
