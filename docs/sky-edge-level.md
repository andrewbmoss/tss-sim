# The sky level at the band edge, the peak step and the scene allocation of the WP7 trade study

Added 2026-12-26 for WP7 P3 preparation.  All three options are off by default.  Nothing pinned changes.

## Sky level (`sky_edge_k`)

The reference noise stops at 0.6 MHz and the band edge is 0.33 MHz, so WP12 brackets the sky there at 1e7 to 4e7 K
(`sky_noise_bracket`, `wp12_wind_sky_floor`).  The sky slice of the WP7 grid has to run the chain at the two ends of that
bracket.  Until now L2 took only a model name.

`BaselineInstrument(sky_edge_k=...)` takes the brightness temperature at 0.33 MHz in kelvin.  The default, `None`, is the
`sky_model` curve as it was.  The option is valid for `sky_model="franklin"` only and must be positive.

The curve (`tss.l2_instrument.linkbudget.sky_temperature(f_mhz, "franklin", edge_k=...)`):

* above 0.6 MHz, where Franklin and MacLean measured, the Franklin curve, unchanged;
* from 0.6 MHz down, a straight line in log-log through (0.6 MHz, the Franklin value, 2e7 K) and (0.33 MHz, `edge_k`),
  continued below 0.33 MHz with the same slope.

The bracket is a statement about the extrapolated part of the curve, so only that part moves.  At 4e7 K the line is
close to the Franklin extrapolation (4.37e7 K); at 1e7 K it falls towards the bottom of the band, which is the shape the
Wind result and Manning and Dulk point to.  A flat level across the whole band (as `sky_noise_bracket` holds it for its
margin) would put 1e7 K at 10 MHz, 20 times the measured sky there, and is not used in the chain.  At the band edge the
sky-dominance margin is the same either way, because it depends on the temperature at that frequency only.

In a campaign, set it in the `l2` entry of `tiers`:

```yaml
tiers:
  l2: {name: baseline, sky_edge_k: 1.0e7}
```

The record of the sweep (`describe()`) carries `sky_edge_k` only when it is set.

## Sky offset (`sky_offset_db`, 31 December 2026)

`BaselineInstrument(sky_offset_db=...)` adds a level in dB to the sky temperature at every frequency, `T_sky * 10**(offset / 10)`, on
whichever sky the other options give (the default curve, `sky_edge_k` or `sky_reference`).  The default, `None`, leaves the sky as it was and
the record without the key; the value must be finite.  It is the sensitivity run for the second sky of Hartz (1969), about 2.4 dB above the
L2 default near 1 MHz, and the sweep block sets it for every cell with `trade_space.full.sky_offset_db`.  The stages `sky_offset` (the 32 crossed
cells at 700 and 900 km, 100 scenes, the scenes and seeds of `wp7_p3_sweep_defaults2`, folder `wp7_p3_sky_plus2p4db`) and `sky_offset_400`
(the 17 borderline cells at 400 scenes, `wp7_p3_sky_plus2p4db_400`) of `scripts/wp7_p3_run.py` run it.  The L2 default and every existing pin
are unchanged.

In the trade study the pilot block crosses its cells with levels: `trade_space.pilot.sky_k: [null, 1.0e7, 4.0e7]`.  `null`
is the model as it is; a number adds `_sky1e07k` or `_sky4e07k` to the cell's name (the name
`feasibility.cell_name` gives a slice cell).  The scenes of a cell do not depend on the sky, so a slice reuses the scene
set of its crossed cell.

## Peak step (`trade_space.pilot.peak`)

`peak: {enabled: true}` runs the F2 peak step after L4 (`tss.l4_retrieval.peak`, the `wp6_peak` study's `peak` block) in
every chain run of the pilot.  Other keys of the block are settings of that module; none is set here, so the defaults
apply.  Without it the chain does not estimate NmF2, hmF2 and the topside scale height, and SCI-01 (Boolean:
`peak_estimate_delivered`) is not evaluated.  SCI-01 is logged, not scored, in the trade study (24 December 2026): its
record carries the counts and the share over the scenes that start.

With the step on, the run rows carry the `wp6_peak` columns and the cell table `sci01_delivered_share`,
`nmf2_error_median_abs_frac` and `hmf2_error_median_abs_m` (weighted share; medians over the scenes that start).  The
scene sets need nothing more: the replay tier gives the truth on the chain's altitude grid, which holds the F2 peak.

## Smoke runs

`trade_space.pilot.scene_dir` reads the stored scene sets of a pinned pilot (`data/reference/wp7_p2_pilot/scene_sets`)
instead of drawing, so a smoke run does not start MATLAB; `trade_space.pilot.max_scenes` keeps that many scenes of each
set, evenly spaced.  The kept scenes carry the weights of the full set, so the shares of such a run are for cost and for
checking the option, never for citing.

## Scene allocation (`trade_space.pilot.allocation`)

The pilot took 20 scenes from each plasma-frequency band, so a band that holds 5 % of the orbit got as much weight in
the sample as one that holds 86 %, and the weights of the scenes differed by a factor of 40.  Kish's effective size was
63 of 80 scenes at 500 km and 24 of 60 at 900 km.  Andrew chose proportional allocation with a floor of 5 per band for
the full sweep (26 December 2026).

* `allocation: equal` (the default): `per_band` scenes in each band, as in the pilot.  The pinned `wp7_p2_pilot` is
  reproduced.
* `allocation: proportional`: `total` scenes (default 100, the design note's scenes per set) shared by band probability
  with at least `floor` (default 5) in each band that has scenes and no more than the band holds
  (`trade_scenes.allocate_counts`).  A band whose proportional share is under the floor is held at the floor and the
  other bands share the rest, so their scenes carry equal weights (the band probability over its scenes).  Fractions go
  by the largest remainder.  The set is `total` scenes; the run count of the sweep (100 per set) does not change.

`trade_scenes.effective_size(band_prob, counts)` gives Kish's size of the scenes that start (bands 1 to 4).  On the
draws of the pilot (20,000 samples, seed 17):

| Set | Scenes per band, equal | Effective size | Scenes per band, proportional | Effective size |
|---|---|---|---|---|
| O1, 500 km, solar minimum | 0, 20, 20, 20, 20 (80) | 63.2 | 0, 31, 42, 18, 9 (100) | 100.0 |
| O1, 900 km, solar minimum | 20, 20, 20, 0, 0 (60, 40 start) | 24.1 | 5, 86, 9, 0, 0 (100, 95 start) | 95.0 |

A set saved before the option (every pilot file) loads as `equal`.

## The full sweep (`trade_space.mode="full"`)

The `full` block of `config/campaigns/trade_space.yaml` runs the 64 crossed cells and the 14 slice cells of the design note
on 16 scene sets, with proportional allocation, the peak step and the sky curve as above.  The slices are about the
governing cell (900 km, O1, solar minimum) at 5 and 20 m:

| Slice | Values | Reaches the chain through |
|---|---|---|
| power | 0.1, 0.25, 0.5 W (1.0 W governing) | `instrument_overrides.transmit.power_w` |
| dwell | 13.4, 40.2 ms (26.8 ms governing) | `sweep.step_dwell_s` (the active sweep is 2.13, 4.26 and 6.39 s) |
| sky | 1e7, 4e7 K at 0.33 MHz | the `l2` entry, `sky_edge_k` |

Cell names carry the slice (`_p0.5w`, `_d13.4ms`, `_sky1e07k`).  The 1400 km cells carry the note "goal altitude, expected
exceedance"; SCI-23 is scored in O2 cells only; `trade_space_o3.csv` pairs each O1 cell with its O2 cell.  Cost per run does
not change with power, dwell or sky level (23 to 27 CPU-s on the smoke cells).

The sky curve is an assumption: a log-log line from the Franklin value at 0.6 MHz to K at 0.33 MHz, Franklin above.  Its effect
is limited to scenes with a start below 0.6 MHz; the pilot's scenes show the median sigma moving 1 to 9 % with no trend.

Run it with `python scripts/wp7_p3_run.py` (sweep, then the 900 km C3 check).  A stopped run is resumed by running the same
command: finished cells are in `cells_done`, and the walls and route two studies keep their finished ionograms and passes in
`checkpoint.jsonl` and `checkpoint.pkl`.
