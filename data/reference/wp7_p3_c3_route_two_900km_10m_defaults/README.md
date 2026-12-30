# wp7_p3_c3_route_two_900km_10m_defaults

Route two at 900 km with the 10 m antenna (0.61 h, stage `route10_defaults`).  Strict at commit e506d76 of `claude/wp7-start-defaults-1798550457`, clean tree, 29 to 30 December 2026.  A new folder: the pins it is compared with are untouched.  Tracker defaults: `start_support`, `ring_zero`, `start_agree`, `ox_gap` on, `start_support_floor` off.  Compared with the pin `wp7_p3_c3_route_two_900km_10m`, which ran with the start rule on and `start_support_floor` True.

## Tracker shift rows (clutter on, all profiles)

| dt (s) | pin: coverage / sigma_w / robust | defaults (this pin) |
|---|---|---|
| 60 | 0.993 / 59.6 / 48.1 | 0.993 / 58.6 / 48.1 |
| 120 | 0.993 / 28.7 / 23.2 | 0.993 / 29.7 / 24.7 |
| 264 | 0.992 / 14.8 / 11.4 | 0.992 / 13.6 / 10.9 |
| 522 | 0.993 / 6.4 / 5.4 | 0.986 / 6.5 / 5.3 |

(sigma_w in m/s; dt 60, 120, 264 and 522 s correspond to 1, 2, 4.4 and 8.7 min.)  p95 abs: 159 to 147, 74 to 78, 35 to 34, 19 to 17 m/s.  Two things got worse: coverage at 8.7 min
0.993 to 0.986 (11 pairs), and sigma_w at 2 min 28.7 to 29.7 m/s (robust 23.2 to 24.7).

By profile at 120 s: `high_night` p95 abs 103 to 138 m/s (coverage 0.96 either way, median abs 11.1 to 9.6); `mid_night_min` median abs 7.2 to 9.0 and p95 37 to 50; `mid_day_min` median abs
24.6 to 22.8, p95 74 to 79.  Four profiles are identical.
