# wp7_p3_power_1400km

A **survey**, not a design change: the 1400 km cells `wp7_a1_1400km_{5,10,20}m_o1_min` (O1, solar minimum) at **2, 5 and 10 W** instead of 1 W, 100 scenes each, 9 cells, 900 chain runs, 0 failed,
0.41 h on 18 workers (15:03 to 15:27 Mountain, 22:03 to 22:27 UTC, 31 December 2026).  Strict, clean tree, commit 8e31412 of `claude/wp7-power-1400-1798754437`.  Stage `power_1400` of
`scripts/wp7_p3_run.py` (`trade_space.full.power_w`).  The scene sets and seeds are those of `wp7_p3_sweep_defaults2`, so each cell is paired with its 1 W row there (not rerun); everything else is the
default (26.8 ms dwell, default sky, tracker defaults).  **INS-14 stays at 1 W**: a cell above 1 W fails INS-14 by definition, which is why the label column of these cells names INS-14 as binding;
read the SCI-05 and SCI-07 shares, not the label.  `wp7_p3_sweep_defaults2` and every other pin are unchanged.  Raw IRI profiles and `cells_done` are not kept.

Files: `cells_vs_defaults2.csv` (per cell: shares at threshold with Wilson 95 per cent bounds, closes, wrong starts, runs with no trace, INS-10 share at 10 dB and median, each beside the paired
1 W value; made by `scripts/wp7_power_1400_compare.py`), `fn_limit.csv` and `fn_limit.md` (the density limit, below), the study's own `summary.md` and `trade_space_*` files.
The figure is `tss figure wp7_1400km_fn_limit` (`src/tss/figures/wp7_fn_limit.py`).

## What more power does at 1400 km (O1 solar minimum, 100 scenes, 71 of them in band)

No cell meets SCI-05 and SCI-07 together at any power.  Runs with no trace (of 100; the 29 out-of-band scenes have none by construction) and the median INS-10 margin:

| antenna | 1 W | 2 W | 5 W | 10 W |
|---|---|---|---|---|
| 5 m, no trace | 88 | 77 | 61 | 45 |
| 10 m, no trace | 29 | 19 | 15 | 12 |
| 20 m, no trace | 15 | 5 | 1 | 0 |
| 5 m, SCI-07 within 20 km (share of the scenes that have an estimate) | 0.750 | 0.864 | 0.632 | 0.585 |
| 10 m, same | 0.629 | 0.638 | 0.671 | 0.718 |
| 20 m, same | 0.743 | 0.775 | 0.789 | 0.732 |
| 5 m, SCI-05 within 0.15 | 0.917 | 0.955 | 0.737 | 0.717 |
| 10 m, SCI-05 | 0.790 | 0.812 | 0.843 | 0.873 |
| 20 m, SCI-05 | 0.943 | 0.972 | 0.986 | 0.958 |
| median INS-10 (dB), 5 / 10 / 20 m | -0.8 / 2.2 / 6.4 | -0.2 / 3.6 / 7.0 | 0.7 / 5.2 / 7.1 | 1.2 / 6.2 / 6.2 |

Power buys detection (fewer runs with no trace) and INS-10 margin (10 m: median +1.4 to +4.0 dB), but not closure.  The scenes that more power newly traces are the low-density ones, and the
share of SCI-07 among the traced scenes does not rise (5 m: 0.75 to 0.86 at 2 W, then down to 0.59 at 10 W), which is what newly traced scenes with errors above 20 km would do; this was not
checked scene by scene.  Wrong starts of the 20 m antenna rise (4, 10, 15, 15 at 1, 2, 5, 10 W), those of the 5 and 10 m antennas stay at 0 to 4.  The 20 m shares stop moving after 2 W.

## Where 1400 km fails, and why (reading of the run records; the mechanism was not isolated with a test)

**Where.**  Not across the band: at the low plasma frequencies.  With the in-band scenes of the four 1400 km cases at 1 W (342 scenes, weighted), the SCI-07 failure rate by plasma frequency at the
spacecraft is, for 10, 20 and 40 m, 92, 77 and 58 per cent at 0.4 MHz or below, 43, 14 and 6 per cent from 0.4 to 0.6 MHz, and 2 to 5 per cent from 0.6 to 0.9 MHz; above 0.9 MHz it is 3 to 8 per cent for
10 and 20 m and 15 to 16 per cent for 40 m (a start error of a different kind, not a density limit).  The 5 m antenna fails higher up: 100 per cent to 0.6 MHz, 51 per cent from 0.6 to 0.9 MHz and 7 to 8 per
cent above.  The lowest f_N that still passes at a weighted rate of 0.90, **f_lim**: 5 m 0.80 MHz, 10 m 0.44, 20 m 0.36, 40 m 0.41 MHz (N_e 7.9e9, 2.4e9, 1.6e9 and 2.1e9 m^-3), which is at or just above the
0.33 MHz band edge for 10, 20 and 40 m.  For O1 solar minimum alone (71 in-band scenes, coarse): 0.94 (5 scenes), 0.49, 0.43 and 0.39 MHz.  At 0.95 the limits of 10 and 20 m are 0.49 and 0.44 MHz; 5 m and 40 m
reach 0.95 only above 1.36 MHz (45 scenes) and 1.58 MHz (7 scenes) (`fn_limit.md`).

**Why.**  Two causes, in this order.  (1) *No echo is detected* in the low-density scenes: 5 m, 1 W has no trace in 38 per cent of the in-band scenes of the four cases (83 per cent in O1 solar minimum),
96 per cent of the scenes at 0.6 MHz or below and 36 per cent from 0.6 to 0.9 MHz; 10 m has 3 per cent (13 per cent in O1 solar minimum, 20 per cent at or below 0.4 MHz); 20 and 40 m almost none.  The
echo from a low plasma frequency lies at the bottom of the sweep, where the sounding is weakest at 1400 km (a reading, not tested here; more power recovers traces, see above).  (2) *Where a trace is
found it is inaccurate*: for 20 and 40 m almost every failure at or below 0.6 MHz is a traced profile whose SCI-07 error is above 20 km (no trace in 4 per cent of the scenes at or below 0.4 MHz for 20 m, none
for 40 m), not a missing echo.  Separately, 29 per cent of the orbit
samples of O1 at solar minimum and 19 per cent of O2 lie **below the 0.33 MHz band edge** and are not sounded at all (INS-01a coverage 0.706 and 0.811), against 0.6 per cent at solar maximum (`fn_limit.md`, table b);
this is a coverage limit, not a retrieval failure.

**Altitude.**  Table (d) of `fn_limit.md` interpolates `log f_N` of the median against altitude (an inference from four altitudes, not a run).  For 5 m the median f_N equals its 0.90 limit at about 960 km
in solar minimum (about 1,730 km in solar maximum, an extrapolation above the grid); for 10, 20 and 40 m the limits are below the 1400 km median, so the crossing lies above 1400 km (extrapolated,
about 1,470 to 1,640 km in solar minimum and 2,300 to 2,500 km in solar maximum; 1,430 to 1,710 and 2,170 to 2,730 km by season).

**Reading for the dissertation** (Andrew, 31 December 2026): 1400 km is kept and does not close.  It remains a viable altitude: the 10, 20 and 40 m antennas sound and track the profile where the
plasma frequency at the spacecraft is above about 0.4 to 0.6 MHz (N_e above about 2 to 4e9 m^-3), and lose the returns below that, so the instrument has a lower bound on the density it senses and tracks
there, which bounds the ionospheres it can sound from 1400 km.  More power moves that bound mainly for the 5 m antenna (O1 solar minimum f_lim 0.94 to 0.59, 0.55 and 0.53 MHz at 2, 5 and 10 W; 10 m 0.49 to 0.44; 20 m no change).
