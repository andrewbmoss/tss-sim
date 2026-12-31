# wp7_p3_c3_route_two_900km_5m_defaults2

Route two at 900 km with the 5 m antenna (1,518 passes, 0.61 h) on the tracker defaults of 29 December 2026 plus `ring_partner`.  Strict at commit 383a3a7 of
`claude/wp7-5m-start-1798639736`, clean tree, 30 December 2026.  Stage `route5_defaults2` of `scripts/wp7_p3_run.py`.  A new folder: `wp7_p3_c3_route_two_900km` (rule off),
`wp7_p3_c3_route_two_900km_5m_rule` and `wp7_p3_c3_route_two_900km_5m_defaults` are untouched.

## Tracker shift rows (clutter on, all profiles)

| dt (s) | rule off: coverage / sigma_w | `_5m_defaults` | this pin |
|---|---|---|---|
| 60 | 0.996 / 148.5 | 0.985 / 145.1 | 0.985 / 145.1 |
| 120 | 0.996 / 64.3 | 0.977 / 68.4 | 0.977 / 68.4 |
| 264 | 0.998 / 29.5 | 0.973 / 31.1 | 0.973 / 31.1 |
| 522 | 0.991 / 12.7 | 0.980 / 14.1 | 0.980 / 12.7 |

(sigma_w in m/s.)  `ring_partner` moves nothing here except the 8.7 min sigma_w (14.05 to 12.73, robust 7.38 to 7.14).  `high_night` at 2 min is still 0.860 (rule off 0.976) and every other profile
is unchanged.  **The start is not the cause of the coverage loss.**  With the true start the `high_night` coverage is 0.868 against 0.984 with the rule off, so the start finder is not in play.

## What it is: `ox_gap`

One setting at a time on all ten seeds, `high_night`, shift at 2 min (coverage, true start / tracker start):

| setting | coverage |
|---|---|
| defaults | 0.868 / 0.860 |
| all start rules off (old) | 0.984 / 0.976 |
| `ox_gap` off | 0.984 / 0.976 |
| `ring_zero` off, `ring_partner` off, `start_agree` off, `start_support` off | 0.868 / 0.860 (no change) |
| `start_support_floor` on | 0.868 / 0.580 |
| `ox_gap_bridge` on (an option, off by default) | 0.936 / 0.928 |

Mechanism: the `high_night` O trace has a ledge (573 km at 1.53 MHz, then 647 to 653 km at 1.61 to 1.78 MHz, 675 to 685 km at 2.16 to 2.5 MHz); the X range implied by the samples below
reaches the ledge, so `ox_gap` takes its 3 to 7 samples off the O path (the noise-free pass drops 3 columns at 1.61 to 1.78 MHz too).  In 3 of 20 noisy passes the retrieval keeps 13 to 20
of 25 columns.  `ox_gap_bridge` keeps a run that the next run continues within 50 km; it recovers about 60 per cent of the loss but undoes the 20 m long-dwell gain of `ox_gap`
(100 design scenes, SCI-07 within 20 km 86 to 82, 11 of 12 changed runs worse), so it is not a default.  The decision to keep `ox_gap` on and to state the 5 m `high_night` cost as a limit is
the coordinator's and Andrew may change it.  Details: `docs/tracker.md`.
