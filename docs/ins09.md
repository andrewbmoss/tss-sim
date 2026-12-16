# INS-09, ionogram mode (WP5 Phase 5)

INS-09 asks that the apparent-range bias left after processing be at most one range cell.  This note covers the
ionogram-mode part only: the Doppler shift of an echo, read by a linear sweep as a range error
`mu v f / K_f` (`docs/drift-mode.md` covers the drift mode).  The cell is the unwindowed `c / (2 K_i T_dwell)` of a
sample's own dwell, 1.0 km above 3 MHz on the A1 sweep.

## What the chain does

L3 takes `ionogram_doppler`: `off` (default), `estimate` or `correct`, and `doppler_tilt_bound_deg` (default 5).

| Setting | `virtual_range_m` | `doppler_mps` | `residual_range_bias_m` |
|---|---|---|---|
| `off` | unchanged | `None` | `None` |
| `estimate` | unchanged | rate of descent, from the ephemeris | predicted term plus tilt bound |
| `correct` | predicted term removed | rate of descent, from the ephemeris | tilt bound |

* Nothing is measured.  The closing speed of a vertical line of sight onto a level layer is the rate of descent, zero
  on a circular orbit.  The tilt bound is `v_h sin(tilt) f / K_f`: what a tilted layer can add, with nothing in the
  record to say whether it did.
* `mu_sat` is taken at its upper bound of 1, as `requirements.yaml` states INS-09.  Near the local plasma frequency the
  true shift is smaller.  With an eccentric orbit, `correct` then removes too much by the factor `1 - mu_sat`.
* `flags["residual_range_bias_cell_exceeded"]` marks the samples whose bound is over one cell.
* The WP6 bias budget takes the stated residual in place of its first-order `uncorrected_doppler` term, behind the same
  switch.  With the switch off the budget is as before.
* L5 counts each sample in its own cell and scores the worst one.  With the 5 degree bound that is over one cell above
  8.3 MHz, so a day-time scene fails on the bound although few of its samples are over (below).

## Against the drift-mode contract

`docs/drift-mode.md`, section 8, was written before this phase.  Where the code differs:

* One ephemeris velocity is used for the sweep, not one per step, and truth is taken at the sweep epoch, which the
  contract allows.  The change of range during the 4.26 s sweep under a tilt is geometry, and it is not simulated.
* `mu_sat` is 1 and not `mu_sat(f_i)`.  It matters only for an orbit with a radial velocity.
* The pair is flagged when its half difference is over one cell, not on a 3 sigma test against the prediction.
* The contract's noise-free check (corrected range within 1 m at 1 km/s) is not run.  The test run compares the
  predicted bias with the injected velocity to 1 %, which is what the approved plan asks.

## The pairing check

`tss.l3_signal.novel.sweep_pairing` pairs an up and a down sweep: the half sum of the two ranges is free of the
first-order bias, the half difference is the bias of the up sweep, and the residual from the acceleration between the
visits is stated.  `Pipeline.run_sequence` takes one sweep schedule per record.  The two visits of one frequency are
between zero and two sweep periods apart (top to bottom of the band).

A down sweep needed three changes in L3 before it gave an ionogram at all: ascending columns, the direction of the
chirp-rate search, and the sign of the dispersive echo lag the tracker removes.  Up sweeps are processed as before.

## Exit study

`tss study wp5_ins09`, reference `data/reference/wp5_ins09` (strict, 85093b9): the six `wp4_campaign` Chapman profiles,
five seeds, tilts of 0 to 5 degrees put into the echoes' Doppler, clutter on, `ionogram_doppler: correct`,
`leo_500km_single` (horizontal speed 7.69 km/s).  2868 samples; 7.4 min on 18 workers.  Figure: `tss figure wp5_ins09`.

| Set | samples | bias left within one cell |
|---|---|---|
| all, 0 to 5 degrees | 2868 | 99.5 % |
| 5 degrees | 475 | 96.8 % |
| 8.4 MHz and above | 729 | 97.9 % |
| `mid_day_max` at 5 degrees | 140 | 89.3 % |

* **The exit (95 % within one cell) holds pooled and at each tilt, not for every profile**: `mid_day_max` at 5 degrees,
  which reaches 11 MHz, is below it.
* **As a bound** (`mu_sat = 1`), one cell is reached at 41.7, 20.8, 13.9, 10.4 and 8.3 MHz for 1 to 5 degrees.  The
  Chapman profiles stop at 13 MHz; at 20 MHz and 5 degrees the bound is 2.4 cells, so INS-09 does not hold there by
  the ephemeris correction alone.
* **"Bias left" is computed**, from each echo's own Doppler shift, not read from the ionogram.  The chain keeps it: the
  median of the measured range shift over the computed one is 0.98.

### What one column can show

| Comparison | within one cell |
|---|---|
| measured shift of a tilted run against the computed one, same noise | 73 % |
| control: two level runs, other noise and clutter | 51 % |

The measured shift itself (tilted run less level run) is within one cell in 71 % of tilted samples.  With clutter
on, two soundings of the same level scene agree within one cell in only half of the columns: the picks
scatter by kilometres in the tail.  A one-cell Doppler bias therefore cannot be checked column by column.

The pairing check shows the same.  The median of the half difference over the computed bias is 0.92, so it recovers
the bias over many columns.  As a per-column flag it caught all 7 paired samples that were over one cell, and also
flagged 27 % of the 1974 that were not.

## On the campaign (15 December 2026)

`wp6_campaign` with the frozen tracker and the re-baseline simulator (echo Doppler in the samples), run with
`ionogram_doppler` off and `correct`; strict at 73e75b5, `data/reference/wp5_doppler_check_*`.

| 860 runs | off | `correct` |
|---|---|---|
| pass SCI-05 | 779 | 779 |
| pass SCI-07 | 789 | 789 |
| pass both | 767 | 767 |

All 860 runs, their samples and their retrieved levels are identical.  The campaign orbit is circular and its layers are
flat, so the echo Doppler is exactly zero.  This shows that the switch does no harm there.  It is no evidence that the
correction works; that is the exit study above.
