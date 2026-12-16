# Tracker choice, second round: relaxed 0.80 with low_start, and the round's result (15 December 2026)

`relaxed080_low` on all of ISIS-1.  Made by `scripts/score_tracker_candidates.py full --second` at 9375f9f, from a clean tree, on 18 workers, with no resumes and no errors.  Declared in section 8.1 of the Dissertation's `Plans/WP5_rebaseline_plan.md`.

| Over 15,580 ISIS-1 runs | unchanged | unchanged_low | relaxed060_low | relaxed070_low | relaxed080_low |
|---|---|---|---|---|---|
| pass both SCI-05 and SCI-07 | 13,134 | 13,914 | 13,985 | 13,990 | 13,993 |
| the same, clutter on (7,790) | 6,673 | 7,049 | 7,052 | 7,057 | 7,057 |
| the same, clutter off (7,790) | 6,461 | 6,865 | 6,933 | 6,933 | 6,936 |
| gained / lost against unchanged | | 792 / 12 | 907 / 56 | 922 / 66 | 927 / 68 |
| coverage lost against unchanged, summed over runs (km) | | 1,763 | 3,584 | 4,007 | 4,024 |
| model-profile verdicts lost | | 0 | 0 | 0 | 0 |

**By the rule, among the new candidates and relaxed060_low: `relaxed080_low`.**  All three keep every model-profile
verdict (a), and it passes the most (b).

**The best sits at the edge of the new range.**  The range was not extended.  The gain has flattened: 0.60 to 0.70 adds
5 runs and 0.70 to 0.80 adds 3.  Against `relaxed060_low` the pick gains 30 runs and loses 22, which is within chance
for paired runs, and it loses 440 km more coverage.
