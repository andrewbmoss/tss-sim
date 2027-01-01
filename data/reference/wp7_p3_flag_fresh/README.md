# wp7_p3_flag_fresh

A fresh scene draw for the peak-reliability flag (`tss.l4_retrieval.peak_flag`): the eight 10 m crossed cells at 500 and 700 km (O1 and O2, solar minimum and maximum), **200 scenes per
cell, 1,600 chain runs, 0 failed**, the tracker and peak defaults of `wp7_p3_sweep_defaults2`.  Strict at commit f42524e of `claude/project-thread-29bq6s`, clean tree, 1 January 2027
(22:07 to 23:14 Denver, 10 workers, 1.11 h; the scene sets took 15.4 min).  Stage `trade_space`, `mode: full`, `full.only` the eight cells, `full.sample_seed` 2027 (orbit samples;
the scene choice uses 2028, `wp7_p3_sweep_defaults2` used 17 and 18), `full.total` 200.  1,579 of the 1,600 runs are in band.

## Why it exists

The three flag rules (fit at its bound, cusp-fit rms, the combined ridge-logistic score of 21 reported quantities) were fitted on `wp7_p3_sweep_defaults2` and stored in
`data/exploratory/hmf2_misses/flag_rules_frozen.json` in the commit before this run (f42524e); nothing was changed afterwards.  This draw has none of the scenes, orbit
positions or noise of the fitting set, so it is the reference for what the flag does on scenes it has not seen.  It is not a test of the physics: it uses the same simulated
ionosphere (IRI) and clutter.  `docs/hmf2-misses.md`, section 5.

| on the fresh draw | combined, 10 % | combined, 20 % | cusp-fit rms, 20 % | fit at bound |
|---|---|---|---|---|
| misses over 50 km caught (137) | 97.0 % | 98.5 % | 73.4 % | 39.4 % |
| good scenes thrown away | 8.8 % | 18.6 % | 22.0 % | 0.6 % |
| share kept | 83.5 % | 74.5 % | 73.6 % | 96.1 % |

hmF2 RMS of all profiles 23.9 km (500 km) and 66.4 km (700 km); of the profiles the combined flag at 10 % keeps 11.1 and 16.1 km (92 and 75 % kept); foF2 RMS 6.0 and 17.4 %
against 2.0 and 3.0 %.  `flag_scores.md` has every rule, altitude and threshold.

## What is here

The files of `trade_space` (runs, levels, cells, bands, records, tilt, o3, `trade_space.json`, `summary.md`, `manifest.json`, `progress.log`) and the eight scene sets.  Raw IRI
profiles and `cells_done` are not kept.  The runs were made before the flag existed in the chain, so `trade_space_runs.csv` has no `peak_unreliable` column; it is computed from
the reported quantities of each row (`peak_flag.features_from_row`, plus the top of the retrieved plasma frequencies from the levels file), which is what
`tests/unit/test_peak_flag.py` does on a 159-row sample (`tests/fixtures/peak_flag_rows.csv`); all 1,579 in-band rows give the flag of the offline scoring.  A chain rerun of one
cell with the flag in the chain gives the same errors and the same flags (`docs/hmf2-misses.md`).

Rerun: `tss study trade_space --out results/<name> --strict --set 'trade_space.mode="full"' --set trade_space.full.sample_seed=2027 --set trade_space.full.total=200
--set 'trade_space.full.only=[...the eight cells...]'` (the eight names are in `trade_space.json`).
