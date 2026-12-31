# wp7_p3_sky_plus2p4db_400

The 17 borderline crossed cells of `wp7_p3_refine_borderline` run again with **`sky_offset_db = 2.4`** (sky temperature times 10**0.24 at every frequency, the sky of Hartz 1969 about 2.4 dB above the L2
default near 1 MHz), **400 scenes each** on the scene sets of `wp7_p3_refine_borderline` (the stored 100 scenes first, then 300 more; `full.total` 400, `full.extend_total` 100, `full.extends_dir`
the scene sets of `wp7_p3_sweep`), the tracker defaults of that pin.  6,800 chain runs, 0 failed, 3.35 h on 18 workers (18:14 to 21:35 UTC on 31 December 2026, 15.6 min of it the scene-set draws).
Strict, clean tree, commit 00217bc of `claude/wp7-sky-offset-1798733997`.  Stage `sky_offset_400` of `scripts/wp7_p3_run.py`.  Every existing pin is unchanged.  Raw IRI profiles and `cells_done` are not kept.

`cells_vs_refine_borderline.csv` is the paired comparison with the same 17 cells without the offset (`wp7_p3_refine_borderline`: same scenes, same noise seeds, 400 scenes each);
`cells_vs_defaults2.csv` compares with the 100-scene rows of `wp7_p3_sweep_defaults2`.  "Closes" is the label `closes at threshold where evaluated`; "firm" is closes with a Wilson 95 per cent lower
bound of at least 0.95 on both SCI-05 and SCI-07.

## Result against `wp7_p3_refine_borderline` (17 cells, 400 scenes)

| | no offset | +2.4 dB sky |
|---|---|---|
| closing cells of 17 | 11 | 12 |
| firm cells of 17 | 9 | 9 |

**One cell changes the closing label**: `wp7_a1_900km_20m_o1_min`, does not close to closes (SCI-07 0.924 to 0.966, lower bound 0.893 to 0.943; it is not firm).  The other 16 keep their label.
Firm labels change in four cells, two each way: lost `wp7_a1_900km_5m_o1_max` (lower bound 0.954 to 0.948) and `wp7_a1_700km_5m_o2_min` (0.961 to 0.930); gained `wp7_a1_700km_40m_o2_min` (0.948 to 0.968)
and `wp7_a1_900km_20m_o2_min` (0.945 to 0.971).  The 100-scene flip of `wp7_a1_700km_5m_o1_min` (closes to does not close) does not appear against the 400-scene row: that cell does not close at
400 scenes with or without the offset (SCI-07 0.937 to 0.914).  Together with the 15 untouched cells of the 32 (`wp7_p3_sky_plus2p4db`, 100 scenes), the final state at 700 and 900 km reads
**25 of 32 closing without the offset, 26 with it; 23 firm in both**.

**Largest share moves** (400 scenes): SCI-05 +0.068 (900 km 40 m O2 min, 0.919 to 0.987) and -0.049 (900 km 5 m O2 min, 0.942 to 0.892); SCI-07 +0.115 (900 km 40 m O1 min, 0.801 to 0.916) and
-0.047 (900 km 5 m O2 min, 0.914 to 0.867).  Mean SCI-07 share move over the 17 cells: +0.010.  The 5 m cells lose a little (mean SCI-07 -0.019), the 20 m and 40 m cells gain (+0.031, +0.035).

## What the move is, and what it is not

The two 900 km 40 m solar-minimum cells improve at 400 scenes too (SCI-07 0.801 to 0.916 and 0.863 to 0.949), by about four standard errors, so this is not draw jitter.  It is also not a benefit
of more noise.  In `wp7_a1_900km_40m_o1_min` the number of scenes that fail SCI-07 (error above 20 km) falls from 88 to 44 (49 scenes fixed, 5 broken) while the lowest altitude of the retrieved profile
rises in those scenes from a median of 254 to 510 km, the profile has fewer levels (24 to 14), the scenes without a peak estimate go from 10 to 19, and the mean `hmf2_error_m` goes from 2 to 43 km.
Over all 17 cells the noise costs the low-frequency end: scenes without a peak estimate 155 to 255 of 6,800, scenes with a large coverage gap 161 to 195, the mean coverage gap 25.9 to 34.5 km, the
mean lowest retrieved altitude 295 to 304 km.  The reading that fits these numbers is that the more difficult low-altitude part of the profile is no longer retrieved, and SCI-07, scored on what is
retrieved, is easier to meet; this was read off the run records, not isolated by a test.  Read the closing labels of the 900 km 40 m cells with the coverage and peak-estimate counts, not alone.

INS-10 (logged, not scored): the share of scenes at or above 10 dB falls from 0.55 to 0.45 over the 17 cells (median change of the achieved value -1.3 dB on average, -2.1 dB at most), at 700 km 40 m
the change is between +0.1 and -1.9 dB.

## Reading for the sky question

At 400 scenes 2.4 dB more sky noise leaves the closing count of the 700 and 900 km crossed cells at 25 to 26 of 32 and the firm count at 23, so the Hartz 1969 sky does not take the SCI-05 and SCI-07
closure away.  What it does cost is INS-10 margin (about 1.3 to 1.7 dB), peak estimates (2.3 to 3.8 per cent of the borderline runs lose them) and low-altitude coverage.
