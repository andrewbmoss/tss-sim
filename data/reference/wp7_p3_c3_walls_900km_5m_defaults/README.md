# wp7_p3_c3_walls_900km_5m_defaults

Walls at 900 km with the 5 m antenna (972 ionograms, 0.41 h, stage `walls5_defaults`).  Strict at commit e506d76 of `claude/wp7-start-defaults-1798550457`, clean tree, 29 to 30 December 2026.  A new folder: the pins it is compared with are untouched.  Tracker defaults: `start_support`, `ring_zero`, `start_agree`, `ox_gap` on, `start_support_floor` off.

The pass, pair and sweep tables are identical, value for value, to the pin `wp7_p3_c3_walls_900km`: pairs 144 cells, passes 16 rows, sweeps 52 cells, 0 values changed.  The depletion-wall study is not moved by the start defaults at 900 km, and the 5 m pin `wp7_p3_c3_walls_900km_5m_rule` (start rule on, floor True) was already identical to it.  I did not trace why; the sweep flags come from the tracker's trace, so a start that never changes on these scenes would give this.

Drift error of a pair (eq_evening_max, trace, rigid) at 4.4, 8.7 and 10 min, and the share of pairs with both passes found, are therefore the values of the old pin.
