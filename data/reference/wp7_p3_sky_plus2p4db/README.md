# wp7_p3_sky_plus2p4db

Sky-noise sensitivity of the WP7 crossed grid: the 32 crossed cells at 700 and 900 km (four antennas 5, 10, 20, 40 m, O1 and O2, solar minimum and maximum) run again with
`sky_offset_db = 2.4`, i.e. the sky temperature multiplied by 10**0.24 at every frequency (the sky of Hartz 1969 is about 2.4 dB above the L2 default near 1 MHz).  100 scenes per cell on the
**stored scene sets of `wp7_p3_sweep`** (`full.scene_dir`), so the scenes, the orbit draws and the chain noise seeds (scene index + 1) are those of `wp7_p3_sweep_defaults2`; the tracker defaults
(including `ring_partner`) are the defaults2 ones.  3,200 chain runs, 0 failed, 1.59 h on 18 workers (16:37 to 18:12 UTC on 31 December 2026).  Strict, clean tree, commit 7c647b4 of
`claude/wp7-sky-offset-1798733997`.  Stage `sky_offset` of `scripts/wp7_p3_run.py`.  The L2 default sky and every existing pin are unchanged.  Raw IRI profiles and `cells_done` are not kept.
`summary.md` and the other `trade_space_*` files are the study's own output; `cells_vs_defaults2.csv` is the paired comparison (per cell: scenes, label, closes, firm, SCI-05, SCI-07 and INS-10 shares,
Wilson lower bounds, differences).

"Closes" is the label `closes at threshold where evaluated`; "firm" is closes with a Wilson 95 per cent lower bound of at least 0.95 on both SCI-05 and SCI-07.

## Result (against `wp7_p3_sweep_defaults2`, same 32 cells, 100 scenes)

| | defaults2 | +2.4 dB sky |
|---|---|---|
| closing cells of 32 | 26 | 28 |
| firm cells of 32 | 14 | 16 |

**Four of 32 cells change the closing label**: `wp7_a1_700km_5m_o1_min` closes to does-not-close (SCI-05 0.958 to 0.926, SCI-07 0.958 to 0.916); `wp7_a1_900km_20m_o1_min`,
`wp7_a1_900km_40m_o1_min` and `wp7_a1_900km_40m_o2_min` go from does-not-close to closes (SCI-07 0.926 to 0.958, 0.821 to 0.958, 0.873 to 0.979).  Two more cells, `wp7_a1_700km_40m_o1_max` and
`wp7_a1_700km_40m_o2_max`, keep closing and become firm (lower bound 0.946 to 0.963, 0.931 to 0.962).

**Largest share moves**: SCI-05 +0.053 (900 km 40 m O2 min, 0.947 to 1.000) and -0.033 (900 km 5 m O2 min, 0.926 to 0.893); SCI-07 +0.137 (900 km 40 m O1 min, 0.821 to 0.958) and -0.042
(700 km 5 m O1 min).  Over the 32 cells the mean SCI-07 share moves by +0.008; 15 cells have both shares unchanged.

**What it means.**  More sky noise does not degrade SCI-05 or SCI-07 in this design.  Per scene (3,178 scenes with both runs finite) 17 lose and 22 gain SCI-05 at the threshold, 23 lose and 44 gain SCI-07; the
paired median change of the SCI-07 error is -164 m.  The three cells that move toward closing are not a benefit of more noise: they sit near the 0.95 bar, where a few scenes decide the label, and with the same seed a changed noise level
changes which marginal detections succeed.  **Update after the 400-scene run** (`wp7_p3_sky_plus2p4db_400`, same 17 borderline cells, 400 scenes, with and without the offset): the two 900 km 40 m
solar-minimum shifts are reproducible, not draw jitter, and come with a higher lowest retrieved altitude, more scenes without a peak estimate and a larger coverage gap (SCI-07 is scored on what is
retrieved); `wp7_a1_700km_5m_o1_min` does not close at 400 scenes with or without the offset; only `wp7_a1_900km_20m_o1_min` changes its label at 400 scenes.  The sensitivity answer for the closing labels is therefore "not resolved at 100 scenes
in the cells near the bar"; the other 28 cells keep their labels.

INS-10 (logged, not scored) does respond: the share of scenes with at least 10 dB falls from 0.60 to 0.51 on average (largest drop 0.23 in one cell), and the median achieved SNR margin
falls by 1.2 dB on average per run (median 1.7 dB, between +1.0 and -2.7 dB at the 5th and 95th percentile of the paired change).  By group (mean change of the cell medians, dB): 700 km 5, 10, 20, 40 m
-1.7, -2.2, -1.3, -0.9; 900 km -1.3, -1.6, -1.7, -1.8.  Closing cells by antenna, defaults2 to +2.4 dB: 5 m 5 to 4, 10 m 8 to 8, 20 m 7 to 8, 40 m 6 to 8; by altitude 700 km 16 to 15, 900 km 10 to 13.

The 17 borderline cells were run again at 400 scenes with the same offset (stage `sky_offset_400`): see `data/reference/wp7_p3_sky_plus2p4db_400`.
