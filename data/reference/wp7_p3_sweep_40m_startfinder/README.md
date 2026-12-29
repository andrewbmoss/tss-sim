# wp7_p3_sweep_40m_startfinder

The 16 crossed 40 m cells of the WP7 sweep (100 scenes each, 1,600 runs, 0 failed, 0.75 h on 18 workers) rerun with two tracker start rules on.  Strict at
commit d158423 of `claude/wp7-start-finder-1798401000`, clean tree, 28 December 2026 (22:10 to 22:55 Denver).  The scene sets and seeds are those of `wp7_p3_sweep`
(read from `wp7_p3_sweep/scene_sets`), as in `wp7_p3_sweep_40m_startrule`.  This pin changes nothing that was pinned before: it is a new folder.

## Settings

Stage `s40_start` of `scripts/wp7_p3_run.py`, that is `trade_space.full.tracker={"ring_zero": true, "start_agree": true}`, otherwise the settings of
`wp7_p3_sweep_40m_startrule`.  `ring_zero` and `start_agree` on (`ring_zero_m` 22 km, `ring_zero_fraction` 0.09, `start_agree_columns` 3);
`start_support` on and `start_support_floor` True (the defaults); `ox_gap` off.  The defaults of `TrackerSettings` are not changed: the options are off unless set,
so every other pin is reproduced as before.  The settings are in the settings record of each run.  Design and the held-out tests: `docs/tracker.md`, "Three start
rules for the 40 m antenna".

## Against `wp7_p3_sweep_40m_startrule` (same 1,600 scenes; old to new)

A wrong start is f0 below 0.8 or above 1.1 of the true plasma frequency at the spacecraft.  SCI-05 and SCI-07 are the shares of the 100 scenes meeting the
threshold (SCI-05 relative error 0.15 or better, SCI-07 height error 20 km or better).  137 of the 1,600 runs changed.

| Altitude (km), 400 scenes | n | wrong starts | SCI-05 at 0.15 or better | SCI-07 within 20 km |
|---|---|---|---|---|
| 500 | 400 | 4 to 0 | 394 to 399 | 394 to 399 |
| 700 | 400 | 16 to 4 | 382 to 395 | 377 to 390 |
| 900 | 400 | 27 to 3 | 362 to 381 | 327 to 350 |
| 1400 | 400 | 95 to 27 | 298 to 363 | 246 to 309 |

| Cell | wrong starts | SCI-05 | SCI-07 | verdict |
|---|---|---|---|---|
| `wp7_a1_500km_40m_o1_max` | 1 to 0 | 99 to 100 | 99 to 100 | closes to closes |
| `wp7_a1_500km_40m_o1_min` | 2 to 0 | 97 to 100 | 97 to 100 | closes to closes |
| `wp7_a1_500km_40m_o2_max` | 0 to 0 | 99 to 99 | 99 to 99 | closes to closes |
| `wp7_a1_500km_40m_o2_min` | 1 to 0 | 99 to 100 | 99 to 100 | closes to closes |
| `wp7_a1_700km_40m_o1_max` | 5 to 0 | 95 to 100 | 94 to 99 | does not close to closes |
| `wp7_a1_700km_40m_o1_min` | 5 to 2 | 94 to 97 | 92 to 95 | does not close to closes |
| `wp7_a1_700km_40m_o2_max` | 4 to 2 | 97 to 99 | 96 to 98 | closes to closes |
| `wp7_a1_700km_40m_o2_min` | 2 to 0 | 96 to 99 | 95 to 98 | does not close to closes |
| `wp7_a1_900km_40m_o1_max` | 6 to 0 | 94 to 100 | 91 to 97 | does not close to closes |
| `wp7_a1_900km_40m_o1_min` | 4 to 2 | 88 to 90 | 71 to 73 | does not close to does not close |
| `wp7_a1_900km_40m_o2_max` | 6 to 0 | 96 to 100 | 90 to 97 | does not close to closes |
| `wp7_a1_900km_40m_o2_min` | 11 to 1 | 84 to 91 | 75 to 83 | does not close to does not close |
| `wp7_a1_1400km_40m_o1_max` | 21 to 2 | 81 to 97 | 70 to 88 | does not close to does not close |
| `wp7_a1_1400km_40m_o1_min` | 16 to 14 | 77 to 79 | 58 to 60 | does not close to does not close |
| `wp7_a1_1400km_40m_o2_max` | 41 to 4 | 59 to 96 | 47 to 80 | does not close to does not close |
| `wp7_a1_1400km_40m_o2_min` | 17 to 7 | 81 to 91 | 71 to 81 | does not close to does not close |

Closing crossed cells of the 64: 35 with `wp7_p3_sweep_40m_startrule` in place of the 40 m rows of `wp7_p3_sweep`, 40 with this pin (the 40 m cells at 700 km O1 min, O1 max and O2 min and at 900 km O1 max
and O2 max close; the other 40 m cells at 900 and 1400 km still do not).  At 1400 km every 40 m cell fails SCI-07 and the two minimum cells also SCI-05.

### Runs that got worse

SCI-07 more than 1 km worse or SCI-05 more than 0.01 worse: 6 of the 137 changed runs.  One passes SCI-07 before and fails after (900 km O2 min index 19); the rest were
already failing or stay within 20 km.

| Cell | index | f0 / f_N | SCI-05 | SCI-07 (km) | start method |
|---|---|---|---|---|---|
| `wp7_a1_1400km_40m_o1_min` | 59 | 1.452 to 1.656 | 1.285 to 1.825 | 289.8 to 385.7 | resonance_uh to trace_floor |
| `wp7_a1_1400km_40m_o1_min` | 72 | 1.481 to 1.793 | 1.389 to 2.150 | 286.8 to 406.8 | resonance_uh to lowest_o_offset |
| `wp7_a1_900km_40m_o1_max` | 73 | 1.035 to 0.995 | 0.031 to 0.060 | 7.5 to 10.7 | lowest_o_offset to resonance_uh |
| `wp7_a1_1400km_40m_o1_max` | 55 | 1.016 to 0.999 | 0.027 to 0.031 | 8.3 to 9.3 | lowest_o_offset to resonance_pair |
| `wp7_a1_900km_40m_o2_min` | 19 | 1.082 to 0.982 | 0.093 to 0.123 | 19.2 to 23.2 | resonance_pair to resonance_pair |
| `wp7_a1_1400km_40m_o2_min` | 16 | 1.031 to 1.014 | 0.018 to 0.033 | 9.1 to 11.2 | lowest_o_offset to resonance_pair |

## Technical Volume tables it would affect

`tab:wp7closing` (the crossed grid: its 40 m rows and the count of closing cells, 35 of 64), `tab:wp7startrule` (the start rule rerun and its shares), the figures `wp7_p3_closing`
and `wp7_p3_40m_startrule`, and the closing-cell statements in the text of `tv_wp7.tex` (Sections on the closing grid and the start rule).  The TV is not changed by this pin.
Pinned for reading, in the same way as `wp7_p3_sweep_40m_startrule`: neither pin overwrites `wp7_p3_sweep`.  Whether the options become the default, and whether the
TV then cites this folder, is Andrew's decision.

Files: the same as `wp7_p3_sweep_40m_startrule` (the per-scene `cells_done` and `scene_sets` of the run are not kept; the scene sets are those of `wp7_p3_sweep`).
