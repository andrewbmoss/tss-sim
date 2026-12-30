# wp7_p3_sweep_40m_startdefaults

The 16 crossed 40 m cells of the WP7 sweep (100 scenes each, 1,600 runs, 0 failed, 0.74 h on 18 workers) rerun with the new tracker defaults.  Strict at commit
5b1cbe0 of `claude/wp7-start-defaults-1798550457`, clean tree, 29 December 2026 (07:50 to 08:29 Denver).  Scene sets and seeds as in `wp7_p3_sweep_40m_startrule`
and `wp7_p3_sweep_40m_startfinder`.  This pin changes nothing that was pinned before: it is a new folder.

## Settings

Stage `s40_defaults` of `scripts/wp7_p3_run.py`: no tracker option is set, so the run uses the defaults of `TrackerSettings` as of 29 December 2026: `start_support` on,
`ring_zero` on, `start_agree` on, `ox_gap` on, `start_support_floor` False.  The settings record of each run holds them.  `startfinder` had `start_support_floor` True and
`ox_gap` off, so this pin differs from it by those two switches only.

## Against `wp7_p3_sweep_40m_startfinder` (same 1,600 scenes; old to new)

| Altitude (km), 400 scenes | wrong starts | SCI-05 at 0.15 or better | SCI-07 within 20 km |
|---|---|---|---|
| 500 | 0 to 0 | 399 to 399 | 399 to 399 |
| 700 | 4 to 4 | 395 to 396 | 390 to 390 |
| 900 | 3 to 4 | 381 to 386 | 350 to 358 |
| 1400 | 27 to 27 | 363 to 363 | 309 to 310 |

54 of 1,600 runs changed, 8 are worse (SCI-07 above +1 km or SCI-05 above +0.01), 1 passes SCI-07 in the old run and fails in the new, 1 passes SCI-05 in the old run and
fails in the new.  Closing crossed cells: 10 of 16 before and after.  The gains are at 900 km: `o1_min` SCI-05 90 to 93 and SCI-07 73 to 79, `o2_min` SCI-05 91 to 94 and
SCI-07 83 to 86.  The 1400 km wrong starts (24 of 27 are above 1.1, the upper limit) are not touched by these switches.

The worse runs (index = scene within the cell; SCI-05 relative, SCI-07 km):

| Cell, index | SCI-05 old to new | SCI-07 old to new | f0 method old to new |
|---|---|---|---|
| `wp7_a1_700km_40m_o1_min` 65 | 0.017 to 0.017 | 3.2 to 8.2 | resonance |
| `wp7_a1_900km_40m_o1_min` 65 | 0.077 to 0.072 | 12.2 to 14.3 | resonance |
| `wp7_a1_700km_40m_o1_max` 34 | 0.010 to 0.013 | 1.8 to 3.5 | resonance_pair |
| `wp7_a1_900km_40m_o1_max` 13 | 0.054 to 0.496 | 14.8 to 216.8 | trace_floor to lowest_o_offset (**new wrong start**) |
| `wp7_a1_1400km_40m_o1_max` 2, 53, 57 | 0.024, 0.030, 0.016 to 0.028, 0.042, 0.019 | 9.3, 9.0, 6.6 to 11.7, 10.8, 8.5 | resonance, resonance_pair |
| `wp7_a1_1400km_40m_o2_min` 70 | 0.020 to 0.029 | 8.1 to 13.2 | resonance_pair |

One real regression: `wp7_a1_900km_40m_o1_max` scene 13, whose old start came from the trace floor and now falls to the lowest-O fallback.  The other seven stay within the
thresholds or move by a few km.

## Against `wp7_p3_sweep_40m_startrule` (the rule-on pin that preceded the start finder)

Wrong starts 95 to 27 of 400 at 1400 km, 27 to 4 at 900 km, 16 to 4 at 700 km, 4 to 0 at 500 km; SCI-05 362 to 386 and SCI-07 327 to 358 of 400 at 900 km; 185 runs changed,
12 worse.  Closing crossed cells 5 to 10 of 16.

Replaces nothing.  The defaults themselves are the change that matters: `docs/tracker.md`, "Three start rules for the 40 m antenna", and `RESUME.md`.
