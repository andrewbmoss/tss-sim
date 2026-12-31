# wp7_p3_refine_borderline

The 17 borderline crossed cells of `wp7_p3_sweep_defaults2` run again with **400 scenes each instead of 100**, on the same tracker defaults (including `ring_partner`).  6,800 chain runs, 0 failed,
3.31 h on 18 workers (14 min of it the eight scene-set draws).  Strict at commit 78833a3 of `claude/wp7-p3-refine-borderline-1798680707`, clean tree, 30 December 2026 (18:37 to 21:56
on the PC).  Stage `refine_borderline` of `scripts/wp7_p3_run.py`.  `wp7_p3_sweep_defaults2` and every other pin are unchanged.  Raw IRI profiles and `cells_done` are not kept.
`cells_vs_sweep_defaults2.csv` lists, per cell, the old and new share, Wilson interval, label and the dot criterion.

## Why

At 100 scenes the 95 per cent Wilson interval of a share near 0.97 is about 0.07 wide, so 12 of the 42 closing crossed cells close on the point share only (lower bound below 0.95), and five
cells that do not close sit within 0.03 of the threshold.  Four times the scenes narrows the interval to about 0.03.  The 17 cells: the 12 closing cells whose lower bound is below 0.95 on SCI-05 or SCI-07,
and the 5 near-misses (point share 0.92 or more on either; 900 km 5 m O2 min, SCI-05 0.926 and SCI-07 0.873, was added to the four named in the brief).  They span all eight scene sets
(700 and 900 km, O1 and O2, solar minimum and maximum).

## How the scenes were drawn

`full.total=400`, `full.extend_total=100`, `full.extends_dir` the scene sets of `wp7_p3_sweep` (`draw_scene_set(..., extend_total=100)`).  The set drawn at 400 scenes holds the 100 scenes of the
stored set, in the stored order, followed by 300 more drawn per band from the orbit-draw members not yet used (second stream, seed + 2), under the same proportional allocation (floor 5 per band)
and the same orbit draw (20,000 samples, seed 17), so the weights are the band probabilities over the scenes in the band.  Each set was checked against the stored one (position, epoch and electron
density profile equal) before any run; none failed the check.  A reduced case, 18 evenly spaced scenes of 700 km 5 m O1 min on the stored set, matched `wp7_p3_sweep_defaults2` run for run.

**Disclosure:** the chain noise seed is the scene index plus 1.  Adding scenes moves the scene index of the stored scenes inside a band, so their profiles are the stored ones but their noise draws
are not: the 100-scene and 400-scene results are therefore independent noise draws on overlapping scenes, not a superset in the strict sense.  The change between old and new includes that noise.

## Result

Crossed cells closing at threshold, all 64 (the 47 untouched cells keep their `wp7_p3_sweep_defaults2` rows): **41 of 64** (was 42).  Closing with a Wilson 95 per cent lower bound of at least 0.95
on both SCI-05 and SCI-07 (the dotted cells of `wp7_p3_surfaces`): **39 of 64** (was 30).  By antenna, closing (with the bound, in brackets): 5 m 9 (9), was 9 (5); 10 m 11 (11), was 12 (10);
20 m 11 (10), was 11 (10); 40 m 10 (9), was 10 (5).

Of the 12 closing cells that were not sure: **8 now are** (700 km 40 m O1 min, 700 km 5 m O1 max, 700 km 40 m O1 max, 900 km 40 m O1 max, 700 km 5 m O2 min, 900 km 10 m O2 min, 700 km 40 m O2 max,
900 km 5 m O2 max), **2 still close on the point share only** (700 km 40 m O2 min, lower bound 0.948; 900 km 20 m O2 min, 0.945: SCI-07 0.970 and 0.967), and **2 no longer close** (700 km 5 m O1 min, SCI-07 0.958
to 0.937; 900 km 10 m O1 min, SCI-07 0.958 to 0.942).  Of the 5 near-misses, one closes (900 km 5 m O1 max: 0.949 to 0.975 on both, lower bound 0.954) and four stay open
(900 km 20 m O1 min SCI-07 0.924; 900 km 40 m O1 min 0.801; 900 km 5 m O2 min 0.914; 900 km 40 m O2 min 0.863).

| cell | SCI-05 share (100 to 400 scenes) | SCI-07 share | lower bound, min of the two | closes | sure at 400 |
|---|---|---|---|---|---|
| 700 km 5 m O1 min | 0.958 to 0.962 | 0.958 to 0.937 | 0.897 to 0.908 | closes to no | no |
| 700 km 40 m O1 min | 1.000 to 0.987 | 0.979 to 0.975 | 0.926 to 0.954 | closes to closes | yes |
| 900 km 10 m O1 min | 0.989 to 0.987 | 0.958 to 0.942 | 0.897 to 0.914 | closes to no | no |
| 900 km 20 m O1 min | 0.989 to 0.992 | 0.926 to 0.924 | 0.855 to 0.893 | no to no | no |
| 900 km 40 m O1 min | 0.947 to 0.932 | 0.821 to 0.801 | 0.732 to 0.758 | no to no | no |
| 700 km 5 m O1 max | 1.000 to 0.997 | 0.990 to 0.992 | 0.946 to 0.978 | closes to closes | yes |
| 700 km 40 m O1 max | 1.000 to 0.995 | 0.990 to 0.990 | 0.946 to 0.975 | closes to closes | yes |
| 900 km 5 m O1 max | 0.949 to 0.975 | 0.949 to 0.975 | 0.885 to 0.954 | no to closes | yes |
| 900 km 40 m O1 max | 0.990 to 0.995 | 0.979 to 0.990 | 0.928 to 0.974 | closes to closes | yes |
| 700 km 5 m O2 min | 0.980 to 0.982 | 0.980 to 0.980 | 0.929 to 0.961 | closes to closes | yes |
| 700 km 40 m O2 min | 0.990 to 0.990 | 0.980 to 0.970 | 0.929 to 0.948 | closes to closes | no |
| 900 km 5 m O2 min | 0.926 to 0.942 | 0.873 to 0.914 | 0.792 to 0.882 | no to no | no |
| 900 km 10 m O2 min | 1.000 to 1.000 | 0.989 to 0.997 | 0.943 to 0.986 | closes to closes | yes |
| 900 km 20 m O2 min | 0.989 to 0.990 | 0.979 to 0.967 | 0.926 to 0.945 | closes to closes | no |
| 900 km 40 m O2 min | 0.947 to 0.919 | 0.873 to 0.863 | 0.792 to 0.826 | no to no | no |
| 700 km 40 m O2 max | 0.992 to 0.992 | 0.982 to 0.987 | 0.931 to 0.971 | closes to closes | yes |
| 900 km 5 m O2 max | 0.989 to 0.992 | 0.989 to 0.990 | 0.943 to 0.974 | closes to closes | yes |

(The effective number of scenes behind each share is 381 to 400.  The 100-scene numbers are those of `wp7_p3_sweep_defaults2`.)

## Reading it

The three label changes (700 km 5 m O1 min, 900 km 10 m O1 min, 900 km 5 m O1 max) are cells whose 100-scene share sat within 0.01 of the 0.95 threshold, so they are statistical, not a change in the
chain.  Nothing in the chain changed (the 100-scene reduced case reproduced the stored runs exactly).  The 5 m antenna at 700 and 900 km solar maximum and O2 solar minimum closes with a bound
at or above 0.95; the open or point-share-only cells are the low-sun O1 cells at 900 km (the 20 and 40 m antennas and 5 m O2 min) and 700 km 5 m O1 min.

No number cited in the Technical Volume comes from this pin; the figures `wp7_p3_surfaces` and `wp7_p3_slices` still read `wp7_p3_sweep_defaults2` (the 400-scene cells would replace its 17 rows in a later figure revision).
