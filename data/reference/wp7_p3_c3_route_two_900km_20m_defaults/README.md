# wp7_p3_c3_route_two_900km_20m_defaults

Route two at 900 km with the 20 m antenna (0.66 h, stage `route20_defaults`).  Strict at commit e506d76 of `claude/wp7-start-defaults-1798550457`, clean tree, 29 to 30 December 2026.  A new folder: the pins it is compared with are untouched.  Tracker defaults: `start_support`, `ring_zero`, `start_agree`, `ox_gap` on, `start_support_floor` off.  Compared with the pin `wp7_p3_c3_route_two_900km_20m`, which ran with the start rule on and `start_support_floor` True.

## Tracker shift rows (clutter on, all profiles)

| dt (s) | pin: coverage / sigma_w / robust | defaults (this pin) |
|---|---|---|
| 60 | 1.000 / 72.7 / 64.5 | 1.000 / 70.6 / 63.7 |
| 120 | 1.000 / 39.9 / 26.2 | 1.000 / 36.3 / 25.3 |
| 264 | 1.000 / 17.5 / 15.7 | 1.000 / 16.6 / 14.2 |
| 522 | 1.000 / 8.9 / 7.5 | 1.000 / 8.5 / 6.7 |

(sigma_w in m/s; dt 60, 120, 264 and 522 s correspond to 1, 2, 4.4 and 8.7 min.)  p95 abs: 199 to 167, 104 to 76, 43 to 37, 31 to 26 m/s.  Every row is better or equal and no
profile has a coverage drop or a p95 increase.  At 120 s `high_night` median abs falls 27.3 to 11.1 and p95 169 to 87; `mid_day_min` median abs 33.4 to 25.7, p95 105 to 67.
