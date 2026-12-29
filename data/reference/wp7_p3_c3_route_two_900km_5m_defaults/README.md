# wp7_p3_c3_route_two_900km_5m_defaults

Route two at 900 km with the 5 m antenna (1,518 passes, 0.60 h), the new tracker defaults.  Strict at commit 5b1cbe0 of `claude/wp7-start-defaults-1798550457`, clean tree,
29 December 2026 (08:29 to 09:04 Denver).  Stage `route5_defaults` of `scripts/wp7_p3_run.py`.  A new folder: the 5 m pin `wp7_p3_c3_route_two_900km` (start rule off) and the
diagnostic `wp7_p3_c3_route_two_900km_5m_rule` (start rule on, `start_support_floor` True) are untouched.

## Tracker shift rows (clutter on, all profiles)

| dt (s) | pin, rule off: coverage / sigma_w | rule on, floor True | defaults (this pin) |
|---|---|---|---|
| 60 | 0.996 / 148.5 | 0.944 / 168.0 | 0.985 / 145.1 |
| 120 | 0.996 / 64.3 | 0.943 / 107.8 | 0.977 / 68.4 |
| 264 | 0.998 / 29.5 | 0.947 / 36.0 | 0.973 / 31.1 |
| 522 | 0.991 / 12.7 | 0.939 / 17.3 | 0.980 / 14.1 |

(sigma_w in m/s; dt 60, 120, 264 and 522 s correspond to 1, 2, 4.4 and 8.7 min.)  The floor-off default restores most of the coverage the rule had cost, and the sigma_w
excess is mostly gone, but neither is back at the rule-off pin: coverage is 1 to 2.5 points lower and sigma_w 1 to 2 m/s higher at 4.4 and 8.7 min.

## `high_night`, dt 120 s

| | coverage | median abs (m/s) | p95 abs (m/s) |
|---|---|---|---|
| rule off | 0.976 | 75.6 | 408.6 |
| rule on, floor True | 0.696 | 33.2 | 1293.2 |
| defaults | 0.860 | 102.7 | 424.4 |

`high_night` coverage recovers from 0.70 to 0.86 and the p95 returns to the rule-off value, but 0.86 stays below 0.98.  `mid_day_min` is back to the rule-off row exactly (coverage
1.00, median abs 46.2).  `mid_night_min` median abs moves 12.1 to 13.4.  The other profiles are unchanged.  Noise-free rows are not affected by tracker settings.
