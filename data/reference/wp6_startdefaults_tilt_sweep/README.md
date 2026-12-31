# wp6_startdefaults_tilt_sweep

The tilt sweep of `wp6_tilt_sweep` re-evaluated on the levels of `wp6_startdefaults_budget` (tracker defaults of 29 December 2026, tilt of the lateral term 10 degrees) instead of
`wp6_p6d_budget`.  Closed form, no chain run, strict at c50be54 of `claude/wp6-startdefaults-figures-*`, clean tree, 30 December 2026:
`tss study wp6_tilt_sweep --out results/wp6_startdefaults_tilt_sweep --strict --set wp6_tilt_sweep.pin='"wp6_startdefaults_budget"'`.  The check against the pinned table holds (largest
difference 3.6e-12 m at 10 degrees and 1.8e-12 m at 0).  `wp6_tilt_sweep` is untouched; `tss.l4_retrieval.tilt_sweep.sweep_folder()` and the figure `wp6_tilt_sweep` read this folder.

Median total height sigma (m), six Chapman profiles, clutter on, sweep A1 (old pin `wp6_tilt_sweep` in brackets):

| Configuration | 0 deg | 1 deg | 3 deg | 5 deg | 10 deg | 10 % above 0 deg at | lateral = rest at |
|---|---|---|---|---|---|---|---|
| 500 km, 5 m | 1170 (1172) | 1199 (1204) | 1481 (1483) | 1939 (1944) | 3270 (3272) | 1.8 (1.8) | 4.0 (4.0) |
| 900 km, 5 m | 3567 (3649) | 3596 (3668) | 3886 (3947) | 4677 (4699) | 6897 (7028) | 3.2 (3.3) | 7.8 (8.0) |
| 900 km, 10 m | 1581 (1592) | 1671 (1693) | 2266 (2281) | 2946 (2960) | 5106 (5124) | 1.3 (1.3) | 3.5 (3.5) |
| 900 km, 20 m | 1324 (1345) | 1434 (1439) | 1958 (1965) | 2755 (2760) | 4918 (4918) | 1.1 (1.2) | 3.0 (3.1) |
| 900 km, 40 m | 1148 (1138) | 1251 (1248) | 1812 (1824) | 2614 (2641) | 4752 (4765) | 1.0 (1.0) | 2.7 (2.6) |
| 1400 km, 5 m | 12158 (10870) | 12223 (10937) | 12811 (11544) | 14099 (12918) | 18717 (16891) | 4.1 (3.7) | 14.0 (14.1) |
| 1400 km, 10 m | 10748 (10591) | 10806 (10658) | 11398 (11148) | 12239 (12157) | 15825 (15651) | 4.2 (4.1) | 10.5 (10.3) |
| 1400 km, 20 m | 3536 (3511) | 3807 (3762) | 5368 (5319) | 6596 (6587) | 11204 (11130) | 1.1 (1.1) | 3.6 (3.6) |
| 1400 km, 40 m | 3214 (3415) | 3532 (3762) | 5176 (5233) | 6343 (6489) | 11141 (11202) | 1.0 (1.0) | 3.3 (3.5) |

The old values reproduce the table of the Technical Volume (`tab:wp6tilt`).  Growth from 0 to 10 degrees: 1.54 and 1.47 times at 1400 km with 5 and 10 m (1.55 and 1.48); 900 km 40 m 4.14 (4.19);
1400 km 40 m 3.47 (3.28).  Share within one total sigma at 0, 3 and 10 degrees for 900 km 20 m: 0.17, 0.21, 0.32 (0.16, 0.20, 0.32); beyond three sigma 0.67 at 0 and 0.30 at 10 (0.68 and 0.30).
