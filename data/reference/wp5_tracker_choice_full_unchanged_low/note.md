# Tracker choice: low_start alone, added after the screening (14 December 2026)

`unchanged_low` (`preset: low_start`, the rise limit unchanged) on all of ISIS-1.  Andrew asked for this run after the
screening, to separate the relaxed rise limit from `low_start`.  It is **not part of the rule** of section 3.1 of the
Dissertation's `Plans/WP5_rebaseline_plan.md`, and it does not change the rule's pick.  Made like the other runs
(835435b, clean tree, 18 workers, no resumes).

| Over 15,580 ISIS-1 runs | unchanged | unchanged_low (added) | relaxed060_low (the rule's pick) |
|---|---|---|---|
| pass both SCI-05 and SCI-07 | 13,134 | 13,914 | 13,985 |
| the same, clutter on (7,790) | 6,673 | 7,049 | 7,052 |
| the same, clutter off (7,790) | 6,461 | 6,865 | 6,933 |
| pass SCI-05 | 13,314 | 14,115 | 14,142 |
| pass SCI-07 | 14,227 | 14,547 | 14,620 |
| gained / lost against unchanged | | 792 / 12 | 907 / 56 |
| coverage lost against unchanged, summed over runs (km) | | 1,763 | 3,584 |

No model-profile verdict is lost.

**What the relaxed rise limit adds to low_start:** 131 runs gain and 60 lose, 71 net.  68 of the 71 are clutter-off
runs.  With clutter on it is 40 gained against 37 lost.  `low_start` gives 780 of the pick's 851 runs.
