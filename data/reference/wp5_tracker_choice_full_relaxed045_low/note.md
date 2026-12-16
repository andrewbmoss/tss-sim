# Tracker choice: fourth survivor, and the block's result (14 December 2026)

`relaxed045_low` (relaxed rise limit with `up_frac_relaxed` 0.45, and `preset: low_start`).  Made by
`scripts/score_tracker_candidates.py` at 835435b (merged master), from a clean tree, on 18 workers, with no resumes.
It passes SCI-05 and SCI-07 in 13,951 of 15,580 ISIS-1 runs (867 gained and 50 lost against the unchanged tracker).

## The rule's table on all of ISIS-1

| candidate | ISIS-1 runs passing both | of | errors | missing | coverage lost (km) | Chapman verdicts lost |
|---|---|---|---|---|---|---|
| relaxed060_low | 13985 | 15580 | 0 | 0 | 3584 | 0 |
| relaxed050_low | 13962 | 15580 | 0 | 0 | 3385 | 0 |
| relaxed045_low | 13951 | 15580 | 0 | 0 | 3128 | 0 |
| relaxed040_low | 13932 | 15580 | 0 | 0 | 2600 | 0 |
| unchanged | 13134 | 15580 | 0 | 0 | 0 | 0 |

Pinned Chapman verdicts the new simulator alone loses: 0


By the rule: relaxed060_low

All four survivors keep every model-profile verdict (a), so (b) decides: relaxed060_low passes the most.  It leads
relaxed050_low by 23 runs (49 gained, 26 lost), relaxed045_low by 34 and relaxed040_low by 53.  (c) was not needed
here; it decided the fourth place in the screening.
