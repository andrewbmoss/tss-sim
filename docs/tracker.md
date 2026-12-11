# The trace tracker (WP4 Phase 4)

Status: implemented 2026-10-31.  The module is `src/tss/l3_signal/tracker.py`;
it is the default extractor of the baseline L3 tier (`extractor: tracker`), and
the threshold-and-connect extractor stays as `extractor: legacy` (the smoke
campaign is pinned to it).  Plan and decisions: project notes
`claude/wp4-plan.md` and `claude/wp4-p4-tracker.md`.

## Decisions (Andrew, 2026-10-31)

| Question | Decision |
|---|---|
| Architecture | **Track-before-detect, O and X labelled by self-consistency** |
| What the tracker may know | **Onboard information only**: the spacecraft position (so the IGRF field) and the ionogram itself |
| Gate G4, blended O and X | **Build the options, decide on data** |
| P3's rate capture | **Fix it first**: a rate per detection |

## Step 0: a rate per detection (P3 hand-off)

P3's rate search kept one chirp rate per column, chosen by the column's
highest peak, so a weaker echo with a different slope was transformed at the
wrong rate (rate capture).  `ionogram.assign_rates` now keeps every rate's
transform and starts the column from the best rate; the local maxima of the
per-cell maximum over rates are then accepted, strongest first, when they lie
outside every stronger echo's smear wedge (`|dr| <= 3|dj|/4 + 2` cells) and
are not more than 30 dB under it within its skirt; each accepted echo's
neighbourhood takes its own rate.  `rate_hz_per_s2` is now per cell.

- A weak undispersed echo beside a strong one sliding 40 cells reads
  -20.0 dB (its true level) against -30.0 dB per column.
- The detector keeps 1e-4 per cell with 15 effective looks (0.22 per rate),
  calibrated on operational records (leakage and canceller on): 0.96 to 1.05
  of the stated P_fa on two sets of six records; 0.63 to 0.72 with leakage off.
- `rate_assign: column` keeps the P3 rule.

## The tracker

1. **Onboard priors.**  f_H at the spacecraft from the field model at its
   position.  The local plasma frequency f_N from the ionogram: the plasma
   resonances ring through a whole column from zero range, so the lowest such
   column that is not a gyroharmonic is f_N (checked against f_UH when both are
   seen); with no resonance, the lowest strong near-range echo that a trace
   follows.  The X cut-off at the spacecraft is
   `f_x = f_H/2 + sqrt(f_H^2/4 + f_N^2)`.
2. **The image.**  Each column's power over its noise floor, max-pooled onto a
   2 km grid to 1050 km, with the range dependence of the background divided
   out (median over columns), and a 12 dB shadow test: a cell more than 12 dB
   under the strongest cell in the 100 km nearer than it is noise to the
   tracker (spread F, sidelobes).
3. **Masks.**  Streak columns (resonances, broadcast carriers).  The ground
   echo: tracked from the top of the band down (its range rises towards
   foF2), accepted when it reaches the top 15 % of the band and is mostly over
   the threshold, started at the first point after which it is; every cell at
   or beyond it (30 km margin) is masked.  Its branches give foF2 and fxF2,
   which cap the O and X searches.
4. **Track-before-detect.**  A Viterbi search for the path that maximises the
   summed evidence `min(z, 1000) - 6` (`z` the SNR as a power ratio), range
   non-decreasing with frequency (4 km tolerance), rising at most
   `max(60 km, 0.35 r)` per column (150 km cap), up to 3 columns skipped at a
   cost of 1 each; the path's ends are trimmed to its maximum-sum run.  The
   bias of 6 makes a path through noise lose evidence: the search picks, in
   effect, the best of a few tens of cells per column.
5. **O and X by self-consistency.**  At one frequency the X echo is nearer
   than the O echo, so the two paths are found with that ordering, each
   started near its own cut-off.  The O path is inverted (the magnetoionic
   lamination, with the field model) and the X trace it implies is predicted
   (`predict_x_range_m`: the X reflection height solves
   `f_p^2 = f (f - f_H)`, the virtual range integrates the X group index with
   the square-root singularity taken out); the X path is gated on the
   prediction (`max(5 km, 0.03 r)` plus half its change per column), the O
   path kept out of it where X was not found, and the two iterated.
6. **Samples.**  Each path point is refined to its detector run: the peak
   nearest the path, the run split at a 6 dB valley in front of it, and the
   edge at the first cell within 15 dB of the peak (for an echo under about
   25 dB SNR, the detector's first cell as before).  A track-only point (no
   cell over the threshold) is kept and flagged.  Range sigma:
   `sqrt((cell / 2 sqrt(SNR))^2 + cell^2 / 12)`.
7. **Cusp model.**  The top of the O trace is fitted with a parabolic layer's
   virtual range near its critical frequency, `a + b x ln((1+x)/(1-x))/2`,
   `x = f / foF2`, dropping up to three trailing points that flatten instead of
   rising; O samples at or above the fitted foF2 are removed; outliers are
   flagged (`cusp_policy: flag`) or replaced by the fit (`replace`).
8. **Gate G4** (`blend_policy`): where a column's O and X samples are within
   two range cells, `reject` drops the O sample, `inflate` raises its sigma to
   the overlap, and `separate` fits two echoes to the column's power (after
   Paul 1983).

**Quality bits** per sample (`flags["sample_quality"]`): 1 track-only,
2 blended, 4 spread, 8 cusp, 16 compressed at the edge of the rate-search span
(N > 64), 32 labelling confidence under 0.5, 64 rejected.  The ionogram also
carries `range_sigma_m`, `label_confidence` and the tracker's report
(`flags["tracker"]`: priors, ground echo, X consistency, cusp fit, iterations).

**Labelling is a model, not a measurement.**  `mode_discrimination` stays
False and INS-08 still fails on a scalar receiver; WP11's vector receive is
what measures polarisation.

## Results (`wp4_campaign`, 30 runs; `data/reference/wp4_p4_clutter`, `wp4_p4_clutter_off`)

At 62076e6, with G4 set to reject + flag.

| | P0 baseline, clutter off | P3, clutter on | **P4, clutter on** | **P4, clutter off** |
|---|---|---|---|---|
| SCI-05 median (worst) | 0.176 (1.17) | 2.34 (22.6) | **0.063 (0.114)** | **0.031 (0.065)** |
| SCI-05 verdicts | 15 fail | 26 fail | **25 goal, 5 threshold** | **30 goal** |
| SCI-07 km median (worst) | 18.8 | 51.6 (106.6) | **7.9 (12.1)** | **5.1 (12.2)** |
| SCI-07 verdicts | 14 fail | 5 fail, 21 not evaluated | **24 goal, 6 threshold** | **20 goal, 10 threshold** |
| O completeness, median | 0.14 | 0.00 | **0.67** | **0.95** |
| Labelling error, pooled | (O on X in 51 % of O columns) | — | **5.7 %** | **0.4 %** |
| Lowest retrieved height above hmF2, median (worst) | — | — | 27 km (116) | 27 km (59) |
| INS-10 fails | 5 | 5 | 5 | 2 |

**The exit criterion is met.** The criterion is SCI-05 and SCI-07 on the O trace, with clutter on, at or better than the P0 baseline. Every run is at goal or threshold on both. The labelling error is reported above.

**Where the gain comes from.** It comes from no longer mixing X samples, the ground echo, and spread F into the O inversion. It does not come from scoring a shorter profile. SCI-05 and SCI-07 are scored only from the true peak up to the lowest height the retrieval reaches (`coverage_gap_m`). On the same runs, P3 and P4 reach comparably close to hmF2:
- mid-latitude noon: 22–24 km under both;
- high-latitude night: 37 km under P4, against 58 km under P3;
- mid-latitude night: 59 km under P4, against 27 km under P3. P4 drops the cusp samples here (see the open items).

**INS-10.**
- **Clutter on:** all 5 fails are mid-latitude night, as in P2 and P3. The echo just above f_N shares its column and its range with the f_N resonance.
- **Clutter off:** the 2 fails left are rate capture inside the X echo's true smear wedge, at 8.1 and 9.8 dB. A rate per detection clears the third (11.3 dB). The other two cannot be separated by rate assignment.

## Gate G4 (Andrew, 2026-10-31): reject + flag

Clutter on, 30 runs per variant:

| blend_policy, cusp_policy | SCI-05 median (worst) | SCI-07 km median (worst) | Labelling error |
|---|---|---|---|
| **reject, flag** | 0.064 (0.111) | 7.9 (12.1) | 6.2 % |
| inflate, flag | 0.064 (0.110) | 7.9 (13.5) | 6.8 % |
| separate, flag | 0.064 (0.110) | 7.9 (13.5) | 6.8 % |
| reject, replace | 0.063 (0.111) | 7.9 (12.5) | 6.2 % |

All four have the same medians. Topside O and X traces stay more than two cells apart except near their starts, so blended samples are rare. Reject has the best worst cases and is the simplest to defend.

This comparison was run at 1cbbcc3, before the wedge revert of 62076e6. The revert changes the rate search, not the G4 rule.

## Open items

- **Close traces under heavy spread F.** Mid-latitude noon at solar minimum and the smoke profile have labelling errors of 10 % and 12 %. Their O and X traces are 13–20 km apart, and the clutter model puts spread F behind every echo. The O samples there read between the two truths. The "X bias" column of `wp4_campaign` is those samples, not the X trace.
- **Coverage.**
  - **Mid-latitude night:** the retrieval stops 59 km above hmF2, because the cusp fit removes the top O samples. Look at the trailing-point rule.
  - **High-latitude night, one run with clutter on:** the retrieval stops 116 km above hmF2.
- **f_N from the trace start** can fail (high-latitude night with clutter off). The tracker then falls back to the bottom of the band. The trace is still found.  With the start check (on by default since 2026-12-05, last section) a trace-start f_N more than 12 steps under the lowest O sample is replaced.
- **Gate G6** (draft INS-32): re-verify the echo-level numbers at P6 with the rate-per-detection default and O and X together.
- **Cost:** the tracker adds about 0.5–1 s per record (reported, not gated).
- **The late start on low-f_N ISIS-1 runs (follow-on, added 2026-12-07).**  In the 23 ISIS-1 clutter-on runs whose first retrieved level is at 1.2 f0 or more (true f0), the truth's first O echo is at a median 1.02 f0 and the chain starts 8 to 12 low echoes late.  These runs fail SCI-05 at 92 to 100 % (22 of the 54 clutter-on SCI-05 failures; 15 of 64 clutter off).  The start check does not catch them, because the trace-floor start follows the late trace (a median 1.6 times the true f_N in the 9 runs the first-lamina flag misses).  The fix is here, in the start check and the low end of the trace, and it is probably the same cause as the steep starts and ledges of `docs/m2.md` (the dropped columns rise more steeply than the kept ones, with falls among them).  Listed under the follow-on code enhancements in `docs/work-packages.md`; numbers in `docs/error-budget.md`, first-lamina sections.  **Diagnosed 2026-12-11** (last section): several causes, not the start check alone; the preset `low_start` (off by default) addresses two of them.
- **Real ISIS-2 pulse ionograms (follow-on, held off 2026-12-07).**  Stage B of the scaled-F2 test ran this tracker through an adapter (`tss.l3_signal.isis_tracking`) on 8 OS2 ionograms and it is not workable as built: 0 to 37 % of TOPIST's O samples within a cell, f_N always the first column, cusp foF2 2 to 26 MHz.  Needs a start rule that knows resonance ringing, a stop-at-loss that does not use a ground echo, O and X ordering that follows the forward model (X is farther than O above about 2.4 MHz on a real pass) and a known amplitude scale; listed under the follow-on code enhancements in `docs/work-packages.md`.

## Range bias and start frequency: fixes 1 and 2 (2026-12-02; on by default 2026-12-05)

Approved by Andrew on 3 December 2026 ("implement 1 and 2 and see where that gets
us"), after WP6 Phase 1b found the trace reading 3.8 km short (median) and two
wrong-start draws in the Monte Carlo.  Pull request 29 (branch
`claude/tracker-edge-and-start`, reference runs `data/reference/trk_*` at
f8bcf56) added them as options, off.  **They are on by default from 8d00df5**
(Andrew, 5 December 2026: "Yes, turn the fixes on by default and make the
updates"): `TrackerSettings()` is `edge_policy="centroid"`,
`dispersion_correction=True`, `f0_check=True` (12 steps, 0.65-step offset).

`TrackerSettings(preset="legacy")` gives back the P4 reading (`leading_edge`, no
correction, no check), and giving one of the three fields with it as well is an
error.  `tests/unit/test_wp6_campaign.py` runs one pinned chain run each way and
reproduces `wp6_baseline` with the legacy preset and `trk_both_campaign` with the
defaults.  The current and superseded reference folders are listed in
`data/reference/README.md`.

### Fix 1: where the sample is read, and the dispersion within a dwell

`edge_policy` chooses the range read from a column's echo
(`echo_range_m`):

| Policy | Reads | Point echo, Hann, pad 8 |
|---|---|---|
| `leading_edge` (P4; preset `legacy`) | first cell within 15 dB of the peak | 0.94 cell short |
| `half_power` | first cell within 3 dB | short, by less |
| `peak` | parabolic vertex of the peak in dB | unbiased |
| `centroid` (default) | power-weighted range of the contiguous cells within `centroid_db` (6 dB) | unbiased |

`dispersion_correction` adds two terms, each from onboard quantities only:
the trace's slope dR/df (from the tracked samples of the mode), the sweep rate
K and the dwell T (from the spectrum's axes, `dwell_of`), and the rate the
rate search chose for the column.

1. **The echo lag.**  The echo heard at the centre of a dwell left the
   spacecraft 2R/c earlier, at a frequency K 2R/c lower, so the sample reads
   the range of that lower frequency: short by `dR/df K 2R/c`
   (`echo_lag_m`), about 0.4 cell mid-trace and more towards the cusp.  This
   is what was left (about -0.95 km) after the peak or centroid policy.
2. **The smear** (edge policies only).  The echo moves by
   `|dR/df - rate c / (2 K^2)| K T` over a dwell, less what the rate search
   took out.  Peak and centroid do not move under a linear smear; the leading
   edge moves by a window-dependent share of it, measured for Hann and tabled
   in `EDGE_SMEAR_FRACTION` (`smear_correction_m`).

The correction is capped at `dispersion_cap_m` (10 km).  Diagnostic on the
22,455-sample development set (same spectra, every variant):

| Variant | Median residual (m) | Robust sigma (m) |
|---|---|---|
| leading edge (today) | -3771 | 3357 |
| leading edge + correction | -1658 | |
| half power + correction | -622 | |
| peak | -1343 | 2237 |
| centroid | -1327 | 2160 |
| peak + correction | -62 | 1076 |
| **centroid + correction** | **-60** | **995** |

Fix 1 is `edge_policy: centroid` with `dispersion_correction: true`.

### Fix 2: the start frequency

`f0_check` (`check_start`) checks the onboard f_N against the lowest traced O
sample f_lo (and the trace floor, half a step above it, when that is lower):

* f_N missing, or at or above f_lo: L4 used to fall back to f_lo itself,
  which reads a median 0.647 steps high; the check takes
  `f_lo - f0_offset_steps x step` (0.65) instead (`lowest_o_offset`).
* a resonance or trace-start f_N more than `f0_check_steps` (12) under the
  bound: replaced by the trace floor if there is one, otherwise by
  `f_lo - 0.65 step`.

The threshold and the offset are measured by the study `wp6_f0_threshold`
(strict, `data/reference/trk_f0_threshold`) on the 860 runs of the development
sample (`wp6_baseline`, no check).  Of 393 single resonances and trace starts
under the lowest O sample, 382 are good (within 2 steps of the true f_N), 2 gross
and 9 late.  The good ones lay at most 9.62 steps under the lowest O sample; the
two gross wrong starts (-64 and -157 steps) at 17.83 and 19.95.  Any threshold
from 9.7 to 17.8 separates them, and 12 is inside that window; the corrected
reading (`trk_fix1_campaign`) gives the same gaps.  Both gross starts are ISIS-1
runs: Chapman has none, so a threshold fitted on Chapman alone (its largest good
gap, 1.5, plus one step) would refuse 6 of 337 good ISIS-1 starts.  Fitted on
ISIS-1 and tested on Chapman, and at 12 both ways, nothing is lost.  From 9.62 to
15 steps the SCI-05 and SCI-07 medians do not move; below 9.62 one good ISIS-1
start is refused.

The offset: over the 136 runs that fell back on the lowest O sample (135 of them
ISIS-1) it lies a median 0.647 steps above the truth (quartiles 0.35 to 0.91).
0.65 puts 68 % of them within half a step of the truth, against 24 % with no
offset; 0.5 gives 70 %.  It is measured on ISIS-1 alone.  The one Chapman
fallback is the regression `chapman:high_night:4:off`, whose lowest O sample is
0.09 step under the truth at 138 km: the offset takes it to -0.74 step, and
SCI-07 from 0.98 to 5.00 km.  An offset of at most 0.41 step would keep it, at
some cost to the others; no offset for near ranges (100, 150 or 200 km) does
worse overall and does not reach it.  Reported, not changed.

Resonance pairs and trace-floor starts are right up to 39 steps under the lowest
O sample, so they are not checked.  A start that is late (the O trace begins
above the truth) cannot be caught by an upper bound.

### Results (`wp6_campaign`, 860 runs, strict, f8bcf56)

Range residual against the truth virtual range: median -3.81 km to -0.07 km
(clean samples -3.62 km to -0.09 km), robust sigma 3.76 to 1.30 km (clean
2.58 to 0.66 km).

Start error (steps): rms 6.02 to 1.65, within half a step 0.80 to 0.87,
|e| > 2 in 33 runs to 29.  trace_start rms 12.6 to 0.46, resonance 4.6 to 1.8,
the fallback median +0.66 to 0.00.

SCI-05 / SCI-07 medians, baseline, fix 1, fix 2, both:

| Set | SCI-05 | SCI-07 (km) |
|---|---|---|
| ISIS-1 off | 0.0506, 0.0402, 0.0445, 0.0332 | 8.71, 6.91, 7.28, 5.53 |
| ISIS-1 on | 0.0394, 0.0304, 0.0393, 0.0302 | 6.76, 5.64, 6.75, 5.60 |
| Chapman off | 0.0195, 0.0110, 0.0205, 0.0156 | 2.26, 1.27, 2.38, 1.77 |
| Chapman on | 0.0163, 0.0108, 0.0163, 0.0108 | 2.65, 1.37, 2.65, 1.37 |

Fix 2 moves one Chapman run (high_night seed 4, clutter off): its lowest O
sample was within 0.1 step of the truth, and the 0.65-step offset took it to
-0.76 steps (SCI-07 0.98 to 5.0 km).  That one run crosses the median of 30.

### The error budget with both fixes (`trk_both_*`)

| Quantity | Baseline (Phase 1b) | Both fixes |
|---|---|---|
| Calibrated scale, all / clean | 7.6 / 5.2 | 2.5 / 1.2 |
| Lag-1 correlation (band if over 0.3) | 0.47 (band) | 0.12 (no band) |
| Outliers beyond 3 sigma, clean | 11.7 % | 21.4 % |
| Pooled share within 2 calibrated sigma | 0.81 | 0.74 |
| SCI-18 within 1 sigma, quad_half_step: Chapman off, on | 0.73, 0.43 | 0.84, 0.63 |
| SCI-18 within 1 sigma, quad_half_step: ISIS-1 off, on | 0.38, 0.39 | 0.59, 0.44 |
| `wp6_mc` spread / model: mid_day_max off, high_night off | 12.75, 7.49 | 1.33, 2.63 |
| `wp6_mc` spread / model in 0.8 to 1.3 | 8 of 12 cells | 2 of 12 (10 cells 1.3 to 2.9) |
| Route two sigma_z: true start, tracker's bound | 490, 552 m | 75, 192 m |
| Route two sigma_w at 4.4 min: true start, tracker's bound | 2.62, 2.95 m/s | 0.40, 1.03 m/s |
| Whole-chain steady bias, 0 to 80 degrees | +1.0 to +5.0 km | -0.7 to +3.3 km |

The core of the residual shrinks and its tails do not, so the outlier share
rises.  The wrong-start draws of the Monte Carlo are gone (start spread over
draws 51.8 and 7.2 steps to 0.11 and 0.16), and the total height error falls
in 10 of the 12 cells; it rises in mid_night_min clutter off (2.80 to 3.87 km,
the known cusp case) and eq_evening_max clutter on (1.73 to 2.27 km).  The
calibrated model is now smaller than the seed-to-seed spread by a factor of
about 2 in most cells, so route two's sigma_z is optimistic by about that.
With the dispersion of the instrument switched off the correction
over-corrects (+0.7 to +1.5 km in `wp6_bias`), as it should: it models the
dispersion the instrument has.

### M2 with both fixes (`trk_m2_*`, strict, f8bcf56)

The full M2 campaign (`docs/m2.md`) with both fixes on: the six Chapman
profiles x five seeds and all 7,790 usable ISIS-1 records, clutter on and off
(ISIS-1 4.3 h on 17 workers).  Pinned: `wp4_m2_*`.  Median, and the share at
threshold or better; the span is the gate.

| Set / clutter | Scope | SCI-05 pinned | SCI-05 both | SCI-07 pinned | SCI-07 both |
|---|---|---|---|---|---|
| ISIS-1 off | span | 0.049, 81.8 % | 0.032, 84.2 % | 7.1 km, 87.3 % | 4.4 km, 90.7 % |
| ISIS-1 off | full | 0.051, 80.9 % | 0.035, 83.1 % | 8.3 km, 83.1 % | 5.7 km, 86.6 % |
| ISIS-1 on | span | 0.037, 84.6 % | 0.028, 85.6 % | 5.6 km, 89.3 % | 4.3 km, 90.2 % |
| ISIS-1 on | full | 0.038, 83.8 % | 0.030, 84.8 % | 6.6 km, 85.7 % | 5.3 km, 87.1 % |
| Chapman off | | 0.0195, 30 at goal | 0.0156, 30 at goal | 2.26 km, 30 at goal | 1.77 km, 30 at goal |
| Chapman on | | 0.0163, 30 at goal | 0.0108, 30 at goal | 2.65 km, 30 at goal | 1.37 km, 30 at goal |

O completeness: ISIS-1 0.47 to 0.48 (off) and 0.40 to 0.43 (on); Chapman 0.98
to 1.00 (off) and 0.73 to 0.79 (on).  The ISIS-1 coverage gap falls from 24 to
20 km (off) and 14 to 11 km (on).  The failures still gather where f_N at the
spacecraft is under 1.5 MHz (SCI-05 span fails 942 to 850 clutter off, 819 to
788 on, of 2,295): the fixes move the range and the start, not the steep
starts and ledges of measured traces (follow-on item).  Each fix alone was run
on the development sample only (the table under Results above).

### On by default (2026-12-05)

Andrew turned them on.  With the new defaults a smoke run (10 runs) is identical
to the both-fixes smoke, and a strict reduced rerun of the harness
(`trk_default_check_campaign`, 8a5dee0: two Chapman profiles x five seeds and 20
ISIS-1 records, clutter on and off, 60 runs) equals `trk_both_campaign` row for
row, so the `trk_*` runs stand as the current references.  The calibration and
bias tables in `config/uncertainty/` are reinstalled from them
(`docs/error-budget.md`, last section).  The `wp4_m2_*` and Phase 1b folders
are superseded and kept in place.

The one regression stays and is stated wherever the M2 numbers are:
chapman:high_night:4:off, SCI-07 0.98 to 5.0 km (still at goal).  What the
corrections do not fix: the steep starts and ledges of measured traces (the
f_N < 1.5 MHz failures), the cusp and track-only samples (still a median 3.8
and 19.7 km short), and a late start, which an upper bound cannot catch.

## The low end: late starts and ledges (WP6 follow-on, 2026-12-11)

Plan: `Plans/WP6_followon_tracker_plan.md` (Dissertation).  The preset described
here is **off by default**; no reference, table or cited number has changed.

### Where the first echoes are lost (`wp6_late_start`, `data/reference/wp6_late_start`)

The 23 ISIS-1 clutter-on runs whose first retrieved level is at 1.2 f_N or more
(true f_N at the spacecraft), their clutter-off twins, and 23 controls matched by
f_N band and nearest f_N, each clutter on and off, with the tracker unchanged.
Every truth O echo under the first level gets one cause.  All 92 first levels
equal those of the pinned runs.

| Cause | Late, clutter on | Late, off | Control, on | Control, off |
|---|---|---|---|---|
| Too weak: no cell over 7.8 dB within 8 km of the echo | 93 | 84 | 0 | 1 |
| Fall: the trace drops past a ledge, more than the 4 km a path may fall | 48 | 43 | 0 | 19 |
| Streak: the column is masked as a resonance or carrier | 48 | 0 | 12 | 0 |
| Region: the onboard f_N start is above the echo | 38 | 0 | 0 | 0 |
| The X path took the cell | 18 | 0 | 0 | 0 |
| Other (steep rise, gap, outscored, beyond range) | 8 | 4 | 0 | 0 |
| All | 253 | 131 | 12 | 20 |

There is no single cause.

* **The start value is mostly right.**  In 15 of the 23 clutter-on runs the f_N
  used is within 5 % of the truth; in the other 8 it is 1.16 to 8.4 times it.
  The earlier reading here, that the start check misses these runs because the
  trace-floor start follows the late trace, does not hold for most of them.
* **Ledges.**  The falls are a median 67 km (10th to 90th percentile 22 to
  140 km) and touch 14 of the 23 runs.  They are in the truth traces of the
  ISIS-1 profiles; whether the real topside has them or the interpolation of
  the scaled points makes them has not been checked.
* **Weak echoes** are 43 of 93 in two records with f_N near 0.2 and 0.14 MHz.
  This is sensitivity, not tracking.
* **Streak columns** cost the controls one echo each, at the start.

### The preset `low_start`

`TrackerSettings(preset="low_start")`, or in a configuration
`tiers.l3: {name: baseline, tracker: {preset: low_start}}`:

* a second O search that may fall up to 160 km (cost 50), never onto the found
  or predicted X trace.  What it finds is added where the O trace has no point
  and, if it starts lower, below the first point where the two join
  (`merge_ledges`).  An end cut off by a fall needs 3 points;
* the trace is then carried down from its first point over cells above 7.8 dB
  (`extend_low`).

The X path, and every O point above the join, are not moved or dropped.  With
the preset off the output is bit for bit what it was (24 runs compared with
ae1daef: arrays, tracker info and levels).

The first form took the falls inside the O/X iteration.  It gained more on the
late runs (SCI-05 fails 22 to 15 instead of 17) but on the Chapman profiles,
which have no ledge, the path left the trace and came back: median coverage gap
with clutter on 6.7 to 21.6 km (17.4 km with the X rule added) and O
completeness 0.79 to 0.69.  It was replaced (exploratory runs, not pinned;
d825c6a).

### Preset off and on (`wp6_low_start`, `data/reference/wp6_low_start`)

| Set, clutter | Preset | f1/f_N >= 1.2 | Flagged | SCI-05 fail | SCI-07 fail | Coverage gap, km | O completeness | Wrong samples |
|---|---|---|---|---|---|---|---|---|
| Late (23), on | off | 23 | 14 | 22 | 22 | 59.5 | 0.28 | 32.5 % |
| Late (23), on | on | 17 | 10 | 17 | 17 | 45.8 | 0.32 | 31.9 % |
| Late (23), off | off | 11 | 1 | 19 | 17 | 53.4 | 0.36 | 21.2 % |
| Late (23), off | on | 10 | 0 | 18 | 16 | 53.4 | 0.37 | 21.9 % |
| Control (23), on | off | 0 | 0 | 5 | 3 | 23.9 | 0.49 | 16.9 % |
| Control (23), on | on | 0 | 0 | 3 | 3 | 15.7 | 0.49 | 18.5 % |
| Control (23), off | off | 2 | 0 | 7 | 5 | 15.5 | 0.54 | 13.4 % |
| Control (23), off | on | 2 | 0 | 6 | 5 | 14.7 | 0.55 | 14.4 % |
| Chapman (30), on | off | 0 | 0 | 0 | 0 | 6.7 | 0.79 | 8.2 % |
| Chapman (30), on | on | 0 | 0 | 0 | 0 | 6.7 | 0.79 | 8.6 % |
| Chapman (30), off | off | 0 | 0 | 0 | 0 | 22.3 | 1.00 | 4.7 % |
| Chapman (30), off | on | 0 | 0 | 0 | 0 | 22.3 | 1.00 | 4.7 % |

A wrong sample lies more than 20 km from the truth echo of its frequency, or
where there is none; the share is of all O samples.  SCI-05 moves by more than
0.02 in 32 of 152 runs, for the better in 31; 9 go from fail to pass and none
from pass to fail.  With the preset off the scores are those of the pinned
`trk_both_campaign` in all 152.  The pinned regression chapman:high_night:4:off
is not touched.

![Four runs: truth, preset off and low_start](figures/wp6_low_start.png)

*The three late-start runs that gain most correct samples with the preset, and
(last) the run that loses most, where the preset adds samples off the trace.*

### What it does not fix

164 of the 253 echoes are still lost on the late runs with the preset on
(`data/reference/wp6_late_start_low_start`): weak 83, streak 36, fall 19, region
17.  The last needs a better start from the resonances (the same problem as the
resonance-ringing start rule for ISIS-2); weak echoes need sensitivity.  The
falls and the extension both matter: alone they leave 202 and 191 echoes lost,
and only the falls change SCI-05 pass counts (22 to 19; exploratory).

The gain is likely optimistic: the design and the two parameters were chosen on
these ISIS-1 runs (cost 20 and 100, a largest fall of 80 km and a 6 dB
extension threshold were tried on the first form and gave the same picture).
The full ISIS-1 sample has not been run (about 4.2 hours).
