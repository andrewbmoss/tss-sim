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

## The start frequency that comes out too high (WP6 follow-on, 2026-12-11)

Two switches: the tracker's `uh_start` (the preset `start_fix`) and the clutter model's
`clutter.plasma_resonances.row_jitter`, which stays **off**.  When this section was written both were off and no
reference, table or cited number had changed.  **`uh_start` has been on by default since 12 December 2026** (Andrew's
decision, see "On by default" at the end of this section); `uh_start=False` gives the earlier tracker.  With both off the output is bit
for bit what it was (28 runs compared with 0eea368: 14 ISIS-1 records including 863 and 3873, clutter on and off, and 6
Chapman runs, arrays, tracker info, levels and run rows).

### What goes wrong

The earlier reading (above) was that 8 of the 23 late runs start at 1.16 to 8.4 times the true f_N, and that
`check_start` does not catch it because it only refuses starts that are too low.  Both hold; the cause is two-fold.

* **A fault in the simulator, not in the tracker.**  `clutter.py` writes each plasma resonance as rows 3 km apart in the
  same phase.  The stepped-sweep receiver adds them coherently only where the frequency swept in a step passes a multiple
  of c/(2 x 3 km) = 49.97 kHz.  Below about 1.2 MHz a step is narrower than 50 kHz, so a resonance whose step holds no
  multiple is not seen (a comb filter), while the f_UH and gyro-harmonic resonances in other steps show.  The tracker
  then takes the f_UH line for f_N and the start reads sqrt(f_N^2 + f_H^2).  Runs 606, 863, 4837, 5035 and 5705 are of
  this kind (starts 1.16, 1.24, 1.57, 2.93, 2.32).  Isolating the f_N rows in a scratch run showed no power in the
  step; jittering the row delays (the switch below) restored the line in 606, 863 and 4837 (start 1.00 to 1.02, method
  `resonance_pair`).
* **No resonance to find.**  7709 and 7738 have f_N (204 and 140 kHz) below the sweep start (330 kHz), which is real and
  not fixable from the trace.  3873 has f_N close to f_H, and 177, 391, 981 and 6973 (starts 1.10 to 1.14) have f_N hidden
  in the 2 f_H gyro column.

Counts (exploratory, from scratch scripts, not citable; the pinned runs below are): in the development sample of
`wp6_baseline` without the start check, ISIS-1 clutter on, 7 of 400 start more than 1.2 times high (5 `resonance`, 2
`trace_floor`); with clutter off 12 of 400, all `trace_floor`, a weak-trace problem that neither switch touches.  The 8 of
the late runs are not typical of the sample: in the pinned `trk_both_campaign` 6 of 400 clutter-on runs start above
1.2 times (12 above 1.08).

### Decision (Andrew, 2026-12-11)

* A separate preset, `start_fix`, off by default at the time (now on, see the end of this section), usable alone or with `low_start`
  (`TrackerSettings(preset="low_start", uh_start=True)`).
* **No IRI or model prior.**  The fix uses only the trace and the resonance pattern.  His reason: an instrument on
  orbit would be unlikely to have a model loaded locally.
* Scored on runs different from the design runs.
* Added on the go (his card answer): the simulator's resonance fault as a separate off-by-default switch, so each effect
  is measured alone and together.

### The preset `start_fix` (`uh_start`)

The lowest non-gyro resonance line c is read as the upper hybrid, f_N = sqrt(c^2 - f_H^2), method `resonance_uh`
(`check_start` does not refuse it for being low), unless the pattern leaves it open that c is f_N itself:

* c less its half step is at or below f_H (it cannot be f_UH);
* the reading is above the trace floor plus a half step (no echo returns below f_N);
* a line is within two steps of 2, 3 or 4 f_H (a harmonic the mask missed; the width the trace floor already uses);
* where f_UH would be if c were f_N, a non-gyro line or a gyro column lies within two steps (a visible pair, or one the
  column quantisation cannot separate).

A start already found as a `resonance_pair` is left alone.  Only the instrument's own measurements are used.  The rule
and its two refinements were made on the development runs and the first unseen draw (below); each refinement was a test
written first and shown failing.

### The switch `row_jitter`

`clutter.plasma_resonances.row_jitter` (0 to 1, in row spacings; 1.0 used) moves each resonance row by a uniform draw, so
the rows no longer add coherently on the 50 kHz comb.  It is deliberately not in `DEFAULTS` (the settings record and
`describe()` are unchanged).  It uses its own random stream, so the carriers and the other clutter are not disturbed.
Where it is on it changes the simulated clutter of every run, so it is a change of the simulator and not only of the
fault: every clutter-on number would need re-running if it were adopted.

### What each moves (`wp6_start_fix`, `wp6_start_unseen`; strict, d4f2393)

ISIS-1 clutter on, `wp6_campaign` with each switch, against the pinned `trk_both_campaign` (the development part is the
late runs, their controls and every run with an off start above 1.1 times truth: 50 runs; the held-out part is the other
350).  SCI-05 limit 0.15, SCI-07 limit 20 km.

| Group | Switch | Runs | Start above 1.2x | SCI-05 pass | SCI-07 pass | SCI-07 median, km | SCI-05 better / worse | Fail to pass / pass to fail |
|---|---|---|---|---|---|---|---|---|
| All ISIS-1 | off | 400 | 6 | 346 | 360 | 4.44 | | |
| All ISIS-1 | start_fix | 400 | 3 | 345 | 364 | 4.21 | 11 / 2 | 0 / 1 |
| All ISIS-1 | jitter | 400 | 6 | 343 | 359 | 4.40 | 10 / 12 | 1 / 4 |
| All ISIS-1 | both | 400 | 2 | 343 | 363 | 4.23 | 19 / 12 | 2 / 5 |
| Development | off | 50 | 6 | 21 | 23 | 26.0 | | |
| Development | start_fix | 50 | 3 | 21 | 28 | 10.3 | 9 / 0 | 0 / 0 |
| Held out | off | 350 | 0 | 325 | 337 | 4.14 | | |
| Held out | start_fix | 350 | 0 | 324 | 336 | 4.01 | 2 / 2 | 0 / 1 |
| Held out | jitter | 350 | 0 | 323 | 337 | 4.20 | 6 / 8 | 1 / 3 |
| Held out | both | 350 | 0 | 321 | 336 | 4.04 | 8 / 10 | 1 / 5 |
| Unseen, 200 records | off | 200 | 21 | 118 | 146 | 8.86 | | |
| Unseen | start_fix | 200 | 4 | 133 | 160 | 7.86 | 28 / 2 | 15 / 0 |
| Unseen | jitter | 200 | 20 | 119 | 147 | 8.90 | 12 / 13 | 4 / 3 |
| Unseen | both | 200 | 3 | 128 | 159 | 7.97 | 31 / 13 | 12 / 2 |
| Chapman (30) | all four | 30 | 0 | 30 | 30 | 1.37 | 0 / 0 | 0 / 0 |

* **The held-out part of the 860-run sample cannot show a gain**: every run with a start above 1.1 times was used in the
  design, so none is left.  It shows only that `start_fix` does little harm (one SCI-05 pass lost in 350).  The gain is
  therefore measured on **200 unseen records** with an archive f_N under 1.2 MHz (`wp6_start_unseen`, seed 20261212, 1177
  such records outside the sample, a second draw that leaves out the first one).  The first draw (seed 20261211) was used
  to find the two last refinements (3452 read at 0.24 times from a harmonic; 6311 and 6480 where the line and its
  partner were not separable); it is kept as `wp6_start_unseen_first` in the scratch results and not pinned.
* On the unseen records `start_fix` takes the starts above 1.2 times from 21 to 4 and SCI-05 passes from 118 to 133
  (15 gained, none lost), SCI-07 from 146 to 160.  Three starts go below 0.9 times (one before).  Three runs start
  further from the truth (1111: 0.98 to 1.10 times; 1669: 1.06 to 0.84; 4163: 0.98 to 1.06); only 4163 scores worse,
  and only by 0.02 (SCI-05 0.444 to 0.464, a fail either way).
* `jitter` alone does little to the scores (SCI-05 12 better, 13 worse on the unseen records): it fixes the comb-missed
  runs only where the line was the whole problem (606, 863, 4837, none of 5035 and 5705, whose line is only partly
  restored), and it is a different draw of the clutter everywhere else.  `both` is not better than `start_fix` alone on
  the unseen or the held-out runs.
* The gain on the 50 development runs is optimistic (the rule was designed on them); the clutter-off start errors (12 of
  400) are a weak-trace problem and are unchanged by both switches (clutter-off rows identical to the pinned ones in all
  430 runs of each variant).

![Start used over true f_N and SCI-05 with each switch (unseen records)](figures/wp6_start_unseen.png)

*Left: start over true f_N on the 200 unseen records; the two records below the sweep (about 100 and 150 kHz) stay 6 to
8 times high.  Right: SCI-05 with each switch against SCI-05 off.*

![The same on the 400 ISIS-1 and 30 Chapman runs](figures/wp6_start_fix.png)

### What `row_jitter` moves downstream (the whole chain re-run with the switch on, strict at 667c44a)

`data/reference/wp6_resonance_jitter_*`, against the pinned `trk_both_*`, `wp6_peak_*` and `wp6_first_lamina`.  These are
the clutter-on cells; clutter-off cells do not use the resonance rows and are identical.

| Reference (table) | Quantity | Pinned | With `row_jitter` |
|---|---|---|---|
| `trk_both_campaign` | SCI-05 median, ISIS-1 clutter on | 0.0302 | 0.0298 |
| | SCI-07 median, ISIS-1 clutter on, km | 5.60 | 5.60 |
| | SCI-05, SCI-07 medians, Chapman clutter on | 0.0108, 1.37 km | 0.0108, 1.37 km |
| `trk_both_sigma_calibration` (`tab:wp6calib`) | robust sigma over the tracker's, overall | 2.5 | 2.6 |
| | median calibrated sigma, m | 1110 | 1117 |
| | scale of the clean class, calibrated sigma | 1.2, 508 m | 1.2, 512 m |
| | scale, ISIS-1 clutter on / Chapman clutter on | 6.4 / 2.6 | 6.6 / 2.2 |
| `trk_both_coverage` (`tab:wp6cover`) | within 1 sigma, `quad_half_step`: ISIS-1 on / Chapman on / all | 0.44 / 0.63 / 0.53 | 0.44 / 0.61 / 0.52 |
| `trk_both_mc` (`tab:wp6mc`) | clean scale of the range sigma | 1.15 (502 m) | 1.16 (507 m) |
| route two | sigma_z of a level, median of profiles, true start | 75 m | 76 m |
| | sigma_w at 1 min, true start, m/s | 1.77 | 1.79 |
| | other starting-value rows (0.5 %, uniform, half step) | 140 / 192 / 239 m | 140 / 192 / 239 m |
| `wp6_peak_chapman` | hmF2 error, median over the 30 runs, km | 4.8 | 5.9 |
| | NmF2 error, median, % | 1.0 | 1.7 |
| `wp6_peak_isis1` | hmF2 / NmF2 error, ISIS-1 clutter on, median | 57.3 km / 18.6 % | 54.8 km / 18.1 % |
| `wp6_first_lamina` | f1/f0 over ISIS-1 clutter on; share at or above 2.0 | 1.06; 0.01 | 1.06; 0.02 |

The Chapman peak cell moves because one of the six profiles (`smoke`, hmF2 1.3 to 4.4 km) is a different clutter draw;
both meet the exit criterion (20 km, 15 %).  `start_fix` was run through the campaign only (it touches none of the 30
Chapman runs); the sigma calibration, coverage, Monte Carlo and peak runs were not repeated with it.  The first-lamina
rows are an exploratory run of `wp6_first_lamina` with `reference_root` pointed at the new folders (not pinned).

### What is not fixed

* Records with f_N below the sweep start (330 kHz): the start stays 6 to 8 times high (7738 at 8.35, two unseen records).
* A weak trace giving the clutter-off start errors (12 of 400 ISIS-1 runs).
* A resonance not seen at all (hot fraction under 0.8 after jitter): 5035 and 5705 only partly.
* Where f_UH is the only line and its partner is not separable, the rule declines, so a few starts stay high.

### Choices made on Andrew's behalf

A separate preset (not a change to `current`); the development set is the late and control runs plus every off start
above 1.1 times; the unseen draw is 200 records with f_N under 1.2 MHz outside the sample (seed 20261212; the first draw
used to refine the rule); `row_jitter` = 1.0 row spacing; the two refinements above; scoring on SCI-05 at 0.15 and
SCI-07 at 20 km; the pinned folders named `wp6_start_fix*`, `wp6_start_unseen` and `wp6_resonance_jitter_*`.

### For Andrew

Whether to turn `start_fix` on by default (it would move `tab:m2`'s ISIS-1 rows, `tab:wp6calib`, `tab:wp6cover`,
`tab:wp6mc` for ISIS-1, and the ISIS-1 peak and first-lamina references; the Chapman rows would not move); whether
`row_jitter` is adopted as the clutter model (it changes every clutter-on realisation; the measured movement above is
small and in both directions); and whether the full ISIS-1 sample (about 4.2 hours) is to be run for either.

A possible follow-up, not verified: `clutter._append` does not extend `EchoSet.phase_delay_s`, so with facet echoes and
clutter the receiver may silently drop the phase-path correction.

### On by default (Andrew, 2026-12-12)

Andrew approved turning `uh_start` on by default, with `low_start` and `row_jitter` staying off, and the full ISIS-1 run.
Branch `claude/wp6-start-fix-default`.

* `TrackerSettings()` now has `uh_start=True`.  `uh_start=False` gives the earlier start (`trk_both_*` and the
  references built on it); `preset="legacy"` sets it off with the rest of the P4 reading.  `preset="start_fix"` is kept
  and equals the default.  The settings record carries `uh_start` while it is on.
* Tests: the pinned-run reproduction in `test_wp6_campaign.py` now checks `uh_start: false` against `trk_both_campaign`
  and the defaults against `wp6_start_fix_campaign`; `wp6_start_unseen` names the switch in each of its variants.
* The clutter `_append` fix (`claude/wp6-clutter-phase-path`, dd8874c) moves no number and is under this branch.

#### Pinned and installed (Andrew's go, 2026-12-12)

The runs below were repeated or copied into `data/reference/wp6_default_*` (`data/reference/README.md`), the range-sigma
and bias tables were installed from them, and the Technical Volume was updated (Dissertation branch
`claude/tv-start-fix-update`).  Branch `claude/wp6-start-fix-repin`.  Two things moved that the first comparison did
not cover: the starting-frequency study (`wp6_f0`: within half a step 87 to 88 %, more than two steps off 29 to 22
runs) and the Chapman peak with the new tables (median hmF2 error 4.8 to 4.7 km).

#### What the new default moves (first comparison, strict at ce82eb8)

Every step of the chain exited 0; the full ISIS-1 run (7,790 records, clutter on and off) took 4.1 h on 18 workers.
Chapman is unchanged run for run
(`wp4_campaign` 30 runs each, clutter on and off; the 30 campaign and 30 peak runs).  Clutter off is all but unchanged
(2 of 7,790 records differ, both for the worse).

**`tab:m2`** (full ISIS-1, clutter on; `isis1_retrieval`; pinned `trk_m2_isis1`)

| Cell | Pinned | New default |
|---|---|---|
| SCI-05 / SCI-07 at threshold or better, measured span | 85.6 % / 90.2 % | 86.6 % / 92.0 % |
| Medians, measured span | 0.028; 4.3 km | 0.027; 4.2 km |
| Clutter off, both rows | 84.2 % / 90.7 %; 0.032; 4.4 km | the same |
| Model profiles, clutter on | goal; 0.011; 1.4 km | the same |

Not in `tab:m2` but of the same run, clutter on, full profile: SCI-05 fails 1,179 to 1,093 (92 records gained, 6 lost),
SCI-07 fails 1,002 to 885 (127 gained, 10 lost); 730 records differ.  By f_N, SCI-05 fails 813 to 747 under 1.5 MHz,
296 to 276 from 1.5 to 2.5 MHz, unchanged above.  The M2 gate passes both ways.

**`tab:wp6calib`** (`wp6_sigma_calibration` on the new campaign; pinned `trk_sigma_calibration`).  Samples 22,612 to
22,653.

| Group | Samples | Median residual, km | Scale | Calibrated sigma, km | Outliers, % |
|---|---|---|---|---|---|
| Clean | 9,901 to 9,899 | -0.09 | 1.2 | 0.51 | 21.4 |
| Blended | 613 to 614 | -0.31 to -0.32 | 3.1 to 3.2 | 1.4 | 16.8 |
| Low confidence | 7,181 to 7,197 | +0.03 | 7.2 to 7.3 | 3.1 to 3.2 | 20.8 |
| Spread | 3,095 | -0.10 | 1.9 | 0.84 | 16.2 |
| Over span | 275 to 276 | -4.1 to -4.2 | 10.9 to 10.7 | 5.9 to 5.8 | 20.4 to 20.3 |
| Cusp | 228 | -3.8 | 19.3 | 8.5 | 34.6 to 35.1 |
| Track only | 1,319 to 1,344 | -19.7 to -18.9 | 90.4 to 88.5 | 55.9 to 54.9 | 5.5 to 6.1 |

**`tab:wp6cover`** (`wp6_coverage`, `quad_half_step`).  The study's code has changed since the pinned run (f4c797c,
8ba83ba, 408aab2), so a control run with the switch off and the same new tables separates the two effects.

| Set, clutter | Points | Within 1 / 2 sigma | Debiased | Mean error | Predicted bias |
|---|---|---|---|---|---|
| Chapman off: pinned, control, new | 535 | 0.84 / 0.98 in all three | 0.83 | 74 m | 51, 50, 50 m |
| Chapman on | 464 | 0.63 / 0.93 in all three | 0.64 | 916 m | 48 m |
| ISIS-1 off: pinned | 10,777 | 0.59 / 0.80 | 0.60 | 9.0 km | 1.55 km |
| ISIS-1 off: control and new | 10,777 | 0.59 / 0.80 | 0.59 | 9.0 km | 1.49 km |
| ISIS-1 on: pinned | 10,855 | 0.44 / 0.72 | 0.45 | 7.68 km | 0.575 km |
| ISIS-1 on: control | 10,855 | 0.44 / 0.72 | 0.45 | 7.68 km | 0.553 km |
| ISIS-1 on: new default | 10,897 | 0.45 / 0.72 | 0.46 | 6.53 km | 0.598 km |

The default change itself moves only the ISIS-1 clutter-on row: 42 more points, 0.44 to 0.45 within one sigma and a
mean error 15 % lower.  The ISIS-1 clutter-off differences from the pinned run come from the later code.

**`tab:wp6mc`** (`wp6_mc`, 1,200 runs).  The empirical spreads are unchanged.  The model sigma moves by at most 7 m
(85 to 83, 357 to 350, 342 to 335, 353 to 346 m with clutter off; 172 to 171, 286 to 283, 374 to 371 m with it on) and
the ratios by at most 0.05.

**Route two** (`tab:wp6routetwo`): all sigma_w entries unchanged; sigma_z moves only in the uniform-bound row (192 to
191 m) and the lower end of the true-start range (50 to 49 m).

**ISIS-1 peak** (`wp6_peak`, 400 records, clutter on; pinned `wp6_peak_isis1`): hmF2 median 57.3 to 56.5 km, NmF2 18.6
to 18.4 %, 392 to 391 estimated; under 1.5 MHz NmF2 18.9 to 17.9 %.  Chapman peak unchanged (4.8 km, 1.0 %).

**First lamina** (`wp6_first_lamina`, exploratory run with `reference_root` at the new folders): ISIS-1 clutter on, share
with f1/f0 at or above 1.2 falls from 6 % to 5 %, at 1.6 from 3 % to 2 %; 2.0 stays at 1 %.  Clutter off unchanged.

**TV text that would follow** (`tv_uncertainty.tex`): 22,612 traced samples (22,653); "3.8 and 19.7 km short" for cusp
and track-only (3.8 and 18.9); "6 % of the ISIS-1 runs with clutter on" reaching a ratio of 1.2 (5 %); the ISIS-1 peak
NmF2 of 18.6 % (18.4 %); the predicted bias "1.6 km against 9.0 km and 0.6 km against 7.7 km" (1.5 against 9.0 and 0.6
against 6.5); the ISIS-1 coverage rows above.

## The rise limit (13 December 2026)

From one point of its path to the next, `viterbi_path` lets the range rise by at most `max(up_max_m, up_frac * r)`,
capped at `up_cap_m`, with `up_frac` 0.35.  The same limit is in `extend_low`.  A column without a point gives no
further allowance.  P6a found that at 2.625 MHz this makes the mid-latitude night profile read one sounding 10 to
60 km short (`docs/route-two.md`).

Two switches were added to be scored.  **Since the freeze of 15 December 2026 `rise_relaxed` is on by default, at
0.60** (last section), and `rise_per_gap` is off.  With both off the path is the one of before.

| Switch | What it does |
|---|---|
| `rise_relaxed` | `up_frac_relaxed` (0.60; 0.45 until 15 December) in place of `up_frac` |
| `rise_per_gap` | the limit and its cap count once for each sounding stepped, so one column skipped doubles them |
| `rise_per_gap_most` | the guarded form of `rise_per_gap`: they count at most this many times (0, no bound) |

The guarded form (13 December 2026) is a candidate of the re-baseline, at 2: the P6a fault is one empty column, and the
allowance then stops growing with a longer gap.  It has not been scored.  With 0 the path is that of `rise_per_gap`
alone.

A run turns one on in its `tiers.l3.tracker` block, for example `{rise_per_gap: true}`.  A switch's fields are in the
settings record only while it is on.  With `rise_per_gap` the search keeps one path per range cell, the best one, so a
second path with a lower score and a longer gap is not carried.

### Scored on the M2 samples (exploratory, not to be cited)

13 December 2026, `python scripts/score_rise_limit.py results/rise_score`, commit 99b78c9, not run with `--strict`.
Every run was repeated under each setting.  The samples are the 30 Chapman runs of each clutter setting and 200 of
the 7,790 ISIS-1 records (clutter on, seed 1).  Counts of better and worse, and coverage, are against both off.

| Set and setting | Traces changed | Median SCI-05 | SCI-07 better, worse | Coverage lost, gained (km) |
|---|---|---|---|---|
| Chapman, clutter on: off | | 0.0108 | | |
| relaxed | 8 of 30 | 0.0097 | 1, 5 | 1.3, 0.8 |
| per gap | 11 of 30 | 0.0097 | 2, 6 | 3.3, 14.0 |
| both | 11 of 30 | 0.0097 | 3, 6 | 3.1, 14.0 |
| Chapman, clutter off: off | | 0.0156 | | |
| relaxed | 5 of 30 | 0.0084 | 5, 0 | 103.3, 1.7 |
| per gap | 8 of 30 | 0.0148 | 4, 2 | 6.4, 32.8 |
| both | 17 of 30 | 0.0125 | 9, 6 | 7.4, 276.3 |
| ISIS-1, clutter on: off | | 0.0298 | | |
| relaxed | 71 of 200 | 0.0290 | 30, 14 | 9.8, 17.1 |
| per gap | 95 of 200 | 0.0284 | 35, 23 | 499.1, 256.5 |
| both | 111 of 200 | 0.0285 | 44, 24 | 503.5, 257.6 |

The coverage columns are sums over the runs of the change in the coverage gap.

Paired change of SCI-05 over the changed ISIS-1 records:

| Setting | Records changed | Median (95 % bootstrap) | Mean | Worst, best |
|---|---|---|---|---|
| relaxed | 44 | -0.0005 (-0.0014 to -0.0001) | -0.008 | +0.08, -0.11 |
| per gap | 59 | -0.0007 (-0.0053 to +0.0001) | -0.041 | +4.03, -3.66 |
| both | 69 | -0.0005 (-0.0016 to -0.0001) | -0.034 | +4.03, -3.66 |

* **The P6a fault.**  At 2.625 MHz in the mid-latitude night second pass, 29 of 30 seeds (2 min) and 28 of 30
  (4.4 min) are read more than 10 km short with both off.  Each switch, alone or together, gives 0 of 30.
* **On these samples `rise_relaxed` looks the better of the two.**  It changes fewer traces.  On ISIS-1 it loses
  little coverage and makes no gross error.
* **Against that:**  it loses 52 km of coverage in each of two clutter-off Chapman runs.  `rise_per_gap` is the
  lower of the two on more ISIS-1 records where they differ (SCI-05 27 to 24, SCI-07 27 to 23) and has the larger
  mean gain.  0.45 was picked from the very case P6a found.  `rise_per_gap` has no number to pick.
* **`rise_per_gap` has gross cases.**  One ISIS-1 record goes from SCI-05 0.18 to 4.2.  Another goes from 3.7 to
  0.006, and loses 256 km of its span.
* Not scored: ISIS-1 with clutter off, a value of `up_frac_relaxed` other than 0.45, and the walls, depletion,
  INS-09 and field inversion runs.

**Unchanged with both off.**  The 260 sample runs equal their pinned rows (4,220 values).  The `wp6_campaign` study
(860 runs, same configuration hash as `wp6_default_campaign`) equals the pinned run in every value but the run times.
No default has been changed.

## The frozen tracker (Andrew, 15 December 2026)

`TrackerSettings()` has the preset `low_start` on and the rise limit relaxed to `up_frac` 0.60.  The candidates, the rule
and both rounds of scoring are in the Dissertation's `Plans/WP5_rebaseline_plan.md`, sections 3.1 and 8; the rows are
pinned in `data/reference/wp5_tracker_choice_*`.  All ISIS-1 records, clutter on and off, on the re-baseline simulator:

| Over 15,580 ISIS-1 runs | before | `low_start` alone | **0.60 (frozen)** | 0.70 | 0.80 (the rule's pick) |
|---|---|---|---|---|---|
| pass SCI-05 and SCI-07 | 13,134 | 13,914 | **13,985** | 13,990 | 13,993 |
| coverage lost, summed over runs (km) | | 1,763 | **3,584** | 4,007 | 4,024 |
| model-profile verdicts lost (60 runs) | | 0 | **0** | 0 | 0 |

The rule fixed before the runs picks 0.80, at the edge of the second round's range.  Andrew took 0.60: it is within chance
of 0.80 and loses 440 km less coverage.  These runs do not distinguish the three values.  `low_start` gives most of the
gain.

Earlier trackers by name:

| To get | Give |
|---|---|
| the default of 12 to 15 December (`wp6_default_*`, `wp6_start_fix_*`) | `preset: pre_freeze` |
| the default of 5 to 12 December (`trk_both_*`) | `preset: pre_freeze`, `uh_start: false` |
| the P4 reading | `preset: legacy` |
| `low_start` without the relaxed limit | `preset: low_start` |

Every preset but `current` keeps the rise limit at 0.35 unless `rise_relaxed` is given.  Only the tracker's defaults
changed.  The simulator preset, `ionogram_doppler`, the depletion screen and the uncertainty outputs are as they were.
The installed sigma and bias tables were made with the earlier trace and are rebuilt when the chain is pinned again.

## F4 diagnosis: the tracker on all 46 ISIS-2 ionograms (22 December 2026, exploratory)

Stage B of the scaled-F2 test again, on every pass `wp6_scaled_f2` selects (46) instead of the 8 of 7 December.  Andrew's
yes of 15 December covered the download: the 38 further OS2 ionograms were fetched from the PC with
`scripts/fetch_topist_sample.py os2` (38 files, 8.5 MB; the raw files are in the git-ignored cache, only the small
`.meta.json` sidecars are committed).  `scripts/wp6_f4_diagnose.py` runs the tracker through the adapter
(`tss.l3_signal.isis_tracking`, settings of `wp6_scaled_f2`) and scores it against TOPIST's O trace with the adapter's
15 km cell.  **The numbers are exploratory (`results/`, not pinned): they are not citable.**

### Correction of the same day: the scoring looked at one scan line, not the nearest

The first version of this section (merged as PR 91) gave 11.8 % of TOPIST's O samples found (median 11.5 %).  That was
wrong by about a factor of two.  `trace_agreement` looked up each TOPIST frequency in the scan lines with `searchsorted`,
which returns the line **above**, and then required it to lie within 0.1 %.  TOPIST's frequencies sit a few parts in
10,000 either side of the lines, so about half of the samples (50.6 %) were counted as off the grid and as not found.  The
same lookup was in the 7 December run of `wp6_scaled_f2` (the pinned `wp5_rebaseline_scaled_f2/wp6_scaled_f2_tracker.csv`
has `n_on_grid` of about half of `n_topist_o`).  Fixed in `wp6_scaled_f2.nearest_line` (test first,
`test_the_scan_line_lookup_takes_the_nearest_line_on_either_side`, failing before the fix), used by `trace_agreement` and by
both F4 scripts.  The pinned folder was not regenerated (rule 3 of CLAUDE.md); a rerun would go to a new folder.  On the
8 passes of 7 December the found share changes from 0 to 36.7 % to 0 to 70.0 %.  The 7 December and the first 22 December
numbers must not be quoted; the Technical Volume text (`tv_uncertainty.tex`, `tab:f4blockers` and the paragraphs around it) is
corrected in the Dissertation repo on branch `claude/tv-wp6-p6a-f4`.  The exit criterion of Andrew's card was set on the
understated baseline (median 11.5 %, now 21.5 %).

### The fraction of TOPIST's O samples found (corrected)

Within one cell, as built: mean 24.1 %, median 21.5 %, lower quartile 0 %, upper quartile 44.9 %, largest 70.0 %; 16 of 46
passes find none.  Within three cells the mean is 32.2 %; in either the O or the X column (one cell) 29.3 %, of which the X
column alone adds 5.2 %.  By class (median): high latitude 0 % (6 passes), low 10.3 % (19), mid 40.0 % (21); day 33.7 %
(30), night 11.4 % (10), twilight 0 % (6).

### The four blockers, with what the 46 say

1. **Start rule for resonance ringing.**  The tracker's f_N is 0.45 of TOPIST's (median; tenth to ninetieth percentile
   0.34 to 0.77) and within 10 % in 1 pass of 46.  In 27 it is the first column given to the tracker (0.5 MHz; 23 of these by
   `trace_floor`).  Methods: `trace_floor` 26, `resonance` 13, `trace_start` 6, `resonance_uh` 1.  Columns with more than a
   quarter of their cells over 10 dB (ringing) are 5.5 % of all columns (1695 of 31099; 35 per pass, median), about half of them
   below TOPIST's first O sample.  The tracker's first O sample is at 1.11 of TOPIST's first (median).  **It is the largest
   single loss:** of the 3758 TOPIST O samples 26.6 % are matched, 36.7 % have no tracked O at all, and of those 1103 of 1381
   lie below the tracker's first O sample (81 above its last, 197 in gaps), that is 29 % of all samples lost to a late start.
2. **Stop without a ground echo.**  The tracker traces 4.9 times as many O samples as TOPIST (median; up to 28 times), 84 %
   of them above TOPIST's highest O frequency, and its highest O sample is 5.3 times TOPIST's.  The cusp fit gives foF2 2.3
   times TOPIST's (median ratio, 41 passes with a fit; tenth percentile 1.1).  The ground-echo branch is off in this test
   (`ground_min_frac_hsat` 9), and the loss rule needs one.
3. **O and X order.**  **The count of 707 of 707 columns with X no farther than O, given in the first version, was
   circular and is withdrawn**: the tracker's ordering mask forces O beyond X, so its own output cannot disagree.  The test
   that means something is the forward model: the X trace that the tracker's own `predict_x_range_m` implies from TOPIST's
   O profile is **farther than O (by more than a cell) at 1831 of 3419 samples (54 %)**, 81 % above 2.4 MHz, 38 % from 1.5 to
   2.4 MHz, 24 % under 1.5 MHz, and 61 of 61 once the frequency reaches 0.9 of foF2; where it is the farther trace the gap
   is a median 6.9 cells (quartiles 3.6 and 12.6).  The rule that O is always beyond X therefore contradicts the
   physics over half of the samples.  The tracker's X trace lies on TOPIST's O trace for 4.1 % of TOPIST's samples.
4. **Amplitude scale.**  Detection is not the limit: 97 % of TOPIST's O samples are at least 10 dB over the adapter's
   floor (99 % at 6 dB), with a median excess of 46 dB, and the scale (0.21 to 0.75 dB per count, median 0.54) is set from
   the noise spread of each column, not measured.  TOPIST's O sample is the brightest cell of its column in 33 % of the
   cases (the tracked O in 41 %), with 16 cells over threshold per column (median), so a score that rewards brightness
   follows other ridges.

### The path-level look (`scripts/wp6_f4_path.py`)

Each of the 3758 TOPIST O samples is put in a class by the tracked O at the same scan line: `match` 26.6 %, `none` 36.7 %,
`beyond` (farther than TOPIST, not on the predicted X) 15.6 %, `nearer` 12.3 %, `on_x` (within 1.5 cells of the X trace
that TOPIST's O profile implies) 8.5 %.  Of the samples that do have a tracked O: 42 % match, 25 % lie beyond, 20 % nearer,
13.5 % on the predicted X.  In 43 of 45 passes the first departure from TOPIST's trace is at its first sample (the tracked
O does not begin where TOPIST's does), at a median 1.5 MHz.  So the first thing the tracker loses is the start, the second
is its overshoot above the cusp, and the labelling the third.

### Blocker 3 taken in code: `xo_order="predicted"` (branch `claude/wp6-f4-blocker3`)

`TrackerSettings.xo_order` (default `"o_beyond"`, the frozen tracker; recorded in the settings only while it is on).
With `"predicted"` the O and X paths are kept one `order_sep_m` apart in either order, O is searched first (an X path found
first, with nothing to tell it from O, may follow the O trace) and the X path is then taken on the trace that O implies;
the G4 blend test uses the absolute separation.  Nothing is tuned: no constant was fitted to the 46 passes.  Tests first
(`tests/unit/test_tracker_xo_order.py`, shown failing): on a synthetic scene with the forward model's X trace beyond O
(6 cells median above 2.4 MHz) the default finds X on 7 % of the 54 samples where it is farther, the switch on 87 %, and
O 87 % against 93 %.  With the switch off the chain is bit for bit as before: `wp6_campaign` on the smoke, mid-day-maximum
and high-night profiles (two seeds, clutter on and off) gives identical level, sample and exponential files on master and
on the branch (only the run times in `wp6_campaign_runs.csv` differ).  The 83 tracker tests pass.

### Against the exit criterion (46 passes, one cell; the tracker as built and with `xo_order="predicted"`)

| Line (Andrew's card, 22 Dec) | Needed | As built | `predicted` |
|---|---|---|---|
| Found, median pass | at least 50 % | 21.5 % | 15.3 % |
| Found, lower quartile pass | at least 25 % | 0 % | 0 % |
| Tracked O above TOPIST's highest | at most 20 % (median pass) | 83.5 % | 86.6 % |
| f_N within 10 % of TOPIST's | at least 60 % of passes | 2.2 % (1 of 46) | 2.2 % |
| Cusp foF2 within 15 % of TOPIST's | at least 60 % of passes with a fit | 7.3 % (3 of 41) | 7.5 % (3 of 40) |

None is met by either.  The switch raises the mean found share (24.1 % to 26.8 %) and cuts the passes with none from 16 to
13, but lowers the median (21.5 % to 15.3 %); X now lies on the far trace, but the O path still starts late and runs on
above the cusp, so the passes that fail still fail.  Probes through options the tracker already has (median found, one
cell): `near_start` 22.1 %; `stop_at_loss` 3.9 %; TOPIST's own f_N as the prior 9.3 % (f_N within 10 % in 44 of 46, so the
prior works, but the found share falls); that plus `stop_at_loss` 0.4 %; `predicted` with `near_start` 15.3 %, with
`stop_at_loss` 3.8 %, with TOPIST's f_N 18.5 %.  The fall with the right f_N says the late start is not the start rule
alone: the loss before the first tracked O sample (29 % of the samples) is the search itself not beginning there, for a
reason this look does not yet show (the first column given to the tracker is 0.5 MHz, TOPIST's first O is at 1.0 to 1.4 MHz;
the Viterbi start cost, the 60 % rise limit and the ringing columns are the candidates).

### What next (for Andrew)

* The criterion still stands as set, but its median line (50 %) now sits 28 points above the as-built 21.5 %, not 38 points
  above an 11.5 % that was wrong; it is neither more nor less reachable than before, and it may be worth setting the lower
  quartile line (25 %) against the 16 passes that find none, which is a start problem.
* Next in code: the start (blocker 1), because 29 % of the samples are lost before the first tracked O sample; then the
  stop (blocker 2, a stop rule is its own switch), then the amplitude score (4).  Each behind its own switch, off by default.
* Not covered: TOPIST's trace is an automatic scaling, not a measurement; the 46 are the passes that clear the selection of
  `wp6_scaled_f2`; the scores use a one-cell tolerance on the 15 km grid and no weighting by frequency; the exit numbers were
  read on the same 46 passes the criterion is for, and any further gain made on them must be called optimistic.

### Blocker 1, the late start: the cause and `streak_bridge` (22 December 2026, branch `claude/wp6-f4-start`)

**Cause.**  Andrew chose to continue with the start.  The probes through the options the tracker already has change nothing
(`late_start_cost` 0 or 2, `far_start_cost` 0, `start_max_m` 800 km, `up_frac_relaxed` 1.0: identical to the `xo_order` run on all
46 passes), and a first column placed at TOPIST's first O sample makes it worse (median found 10.9 %).  The tracker's first O
sample is 1.11 of TOPIST's first (median), and in pass 3 the columns from 0.55 MHz (TOPIST's first O, 847 km) to the tracker's first O
at 1.12 MHz have a cell over 10 dB at TOPIST's range in 50 of 71 columns, and the rest are ringing columns.  Over all 46
passes (`scripts/wp6_f4_start_cause.py`), of the 1584 columns between TOPIST's first O sample and the tracker's first, **657
(41 %) are ringing columns** (`streak_columns`) that the search leaves out, and 927 are open to it.  The search is one path and
may skip only `max_gap` (3) columns, so a run of ringing columns longer than that ends the path: the trace starts after the last
long run and everything below it is lost.  `max_gap` 12 alone lifts the median found share from 21.5 % to 35.9 % (33.6 % with
`xo_order`).  It is not taken: it lets a path cross any gap, ringing or not.

**Switch.**  `TrackerSettings.streak_bridge` (default `False`, the frozen tracker; recorded in the settings only while on).  On,
a ringing column costs no `gap_cost` and does not count against `max_gap` (it carries no evidence either way), `_trim` charges only
the columns that were not ringing, and the rise limit counts each ringing column crossed as one sounding (a trace rises across
them).  No range is reported in a ringing column.  Implemented in `viterbi_path` through `free_cols`, passed for the O, the X and
the ledge searches (not the ground echo).  Tests first (`tests/unit/test_tracker_streak_bridge.py`: 5 failing, with the switch
unknown); on a synthetic trace with 8 ringing columns after 30 trace columns the default (with `xo_order="predicted"`) loses the
early part (found 0 %) and the switch finds it (100 %), the later part is kept, and a scene without ringing, and the default
named, give identical traces.  One test scene had to be changed after the implementation (the first scene did not make the path
choose the later part, because the default tracker's X path followed the O trace; the scene now uses `xo_order="predicted"` and
a shorter lead): the switch was not adjusted to the test.  **Bit for bit with the switch off:** `wp6_campaign` on the smoke,
mid-day-maximum and high-night profiles, two seeds, clutter on and off, `isis_sample` 0, gives levels, samples and exponential
files identical to master (only `run_s` and `wall_s` differ).  120 tracker and scaled-F2 tests pass.

**Against the exit criterion (46 passes, one cell, the first four lines of Andrew's card).**  Optimistic: the switch was chosen
after looking at these 46 passes, and nothing was fitted to them (no constant was introduced), but any further gain made here
must be called optimistic.

| Line | Needed | As built | `xo_order` | `streak_bridge` | both |
|---|---|---|---|---|---|
| Found, median pass | at least 50 % | 21.5 % | 15.3 % | 26.6 % | 29.2 % |
| Found, lower quartile pass | at least 25 % | 0 % | 0 % | 1.9 % | 1.9 % |
| Tracked O above TOPIST's highest (median pass) | at most 20 % | 83.5 % | 86.6 % | 74.0 % | 70.6 % |
| f_N within 10 % of TOPIST's | at least 60 % of passes | 2.2 % | 2.2 % | 2.2 % | 2.2 % |
| Cusp foF2 within 15 % of TOPIST's | at least 60 % of passes with a fit | 7.3 % | 7.5 % | 7.3 % | 7.3 % |

None is met.  Mean found share 24.1 %, 26.8 %, 29.6 %, 32.3 %; passes with none 16, 13, 10, 10; upper quartile 44.9 %, 50.5 %,
53.3 %, 54.5 %.  With `near_start` as well the median is 33.6 %, and with TOPIST's own f_N given as the prior 34.6 %
(f_N within 10 % in 78 % of passes by construction).  With `stop_at_loss` it falls to 4.1 %, as before.

**What this says.**  The first line has gone from 21.5 % to 29.2 % (27 % of the way from 21.5 % to the 50 % line), and the late start is
mostly this one cause, but it is not the whole of it: ten passes still find none.  The f_N line is the *prior* (`onboard_priors`:
first column 0.5 MHz in 27 of 46 passes), which no switch of this work changes, and the two lines on the stop (tracked O above
TOPIST's highest, foF2) belong to blocker 2, the SCI-01 thread's `trace_end` work.  The f_N prior is the next start item: the
resonance rule finds f_N in 13 passes and the first column is it in 27.  Not looked at: the ten passes with none, and the
rise limit across ringing columns on real data (the rise across a bridged run is not bounded).

### The f_N prior and the ten passes with none (22 December 2026, same branch; no switch added)

**The f_N prior is not fixed by a cheap rule, and no switch was kept.**  The prior is the trace floor (`fn_prior="trace_floor"`,
the default): the lowest column with a cell over `design_snr_db + 2` dB (12 dB) that persists in at least 2 of the next 3
columns, at any range.  It is the first 0.50 to 0.55 MHz column of the sweep in 40 of 46 passes (median 0.52 MHz against TOPIST's
f_N of 1.15 MHz; ratio 0.45, within 10 % in 2 %, within 25 % in 15 %), because the ISIS-2 columns hold narrow, strong, persistent
cells everywhere at low frequency (fixed-range spurs near 1700, 2700 to 2800 and 3300 km, the diffuse echo and the ringing
bars below the trace) and the rule asks only that a cell persist, not that it move as a trace does.  Two principled changes were
tried offline (inline analysis, not kept, not tuned): counting only cells whose run of cells over the threshold in their column is
at most 90 km (a pulse and a little spread; a smear is longer), and leaving out range cells that are hot in more than 30 % of the
columns (a fixed-range line; 14 of the 46 passes have one).  Neither moved it: median ratio to TOPIST's f_N 0.45 for both,
within 10 % in 4 % of passes, within 25 % in 15 to 17 %.  A tracker switch for the narrow-echo filter (`floor_narrow_m`, tests
first) was written, run on all 46 passes at 90, 150 and 300 km, found identical to `xo_bridge` on every pass, and removed.  The
`resonance` prior (13 passes) is no better: it takes the highest ringing line not above the floor, so it inherits the floor (median
ratio 0.47).  The prior needs a different principle (the start of a path that keeps moving, or the resonance lines read without the
floor), which is a design question for Andrew, not a constant.  The f_N exit line therefore stays at 2 %.

**The ten passes with none (`xo_order` and `streak_bridge` on; `scripts/wp6_f4_none_plots.py` for the images,
`scripts/wp6_f4_path.py --variant xo_bridge` for the classes).**  What they have in common:

* In all ten the tracked O begins at the first column of the sweep (0.50 to 0.55 MHz; prior `trace_floor` in eight, `trace_start`
  in two, all within 0.55 MHz), and in seven the tracker has no O at TOPIST's first sample at all (first departure class "none").
  TOPIST's first O sample is at 0.68 to 1.98 MHz.  Not one of their 451 O samples is matched (the others: 41 %).
* Of TOPIST's samples on them: 35 % have a tracked O nearer by more than a cell, 22 % beyond, 29 % none, 14 % on the X trace that
  TOPIST's O implies (the others: nearer 12 %, beyond 18 %, none 20 %, on X 9 %).  In the images the tracked O follows the visible
  trace from its start up the ionogram, offset by tens of kilometres from TOPIST's, and where it lies nearer the tracked X often
  lies on the farther ridge: it is the O and X labelling and offset again, not a path through noise, in most of them (the two
  exceptions are 1975268T004359 and 1979114T153538, where the tracked O leaves the trace for the clutter above or the
  ground echo and the X goes to the top of the range).
* TOPIST's traces on them are short (median 49 samples against 78.5 on the others) and the tracker traces 11 times as many O
  samples as TOPIST (4.9 times on the others): the tracker follows the visible trace beyond where TOPIST stopped, which the score
  cannot reward.  Seven of ten are day passes, five at low and four at mid latitude, one at high; none at night.

So the passes with none are not one failure: a late or wrong start (the prior), an O that takes the nearer ridge, and a trace that
runs on where TOPIST's reference stops.

### The f_N prior: `fn_prior="moving_trace"` (22 December 2026, same branch; Andrew chose "Keep going, new f_N prior")

**Principle (stated before it was tested).**  The group delay of the O echo grows with frequency from the plasma frequency up to
the cusp, so its virtual range *rises* from one scan line to the next.  A fixed-range spur does not rise, a ringing bar fills a
column, and scattered cells seldom line up.  The start is the lowest column from which a chain of narrow hot cells rises step after
step (`moving_start_index`).  Every constant is the tracker's own: a step rises by at least one cell and by at most the search's
rise limit (`up_max_m`, `rise_frac`, `up_cap_m`); a hot cell is over `design_snr_db + 2` dB with a run of hot cells in its column of at
most `start_max_m` (the width of a near-range start cell); the chain has `start_steps` (4) steps; ringing and gyroharmonic columns
are skipped.  Nothing was fitted to the 46 passes.

**Candidates, one at a time (offline, `results/wp6_f4_fn_prior/`, scripts `wp6_f4_fn_lines.py`, `wp6_f4_moving_start.py`).**

* *The resonance lines read without the floor* (f_N, the upper hybrid sqrt(f_N^2 + f_H^2), the gyroharmonics).  Rejected: a pass has
  a median 31 ringing lines (interference carriers, harmonics, smears); a line is at TOPIST's f_N in 31 of 46 and at the upper
  hybrid in 34, which is what chance gives with so many lines.  With the trace start given by TOPIST (an oracle), the highest
  line below it is within 10 % of f_N in 4 of 45 passes and the lowest pair obeying f_UH^2 = f_N^2 + f_H^2 in 7 (25 within 25 %).
* *The trace start itself as f_N* (oracle, TOPIST's first O sample): within 10 % of f_N in 1 pass, within 25 % in 14, because the
  first O sample is a median 1.33 f_N (quartiles 1.22 and 1.45).  **So an f_N within 10 % cannot be read from where the trace
  starts, and the f_N exit line (60 % of passes) is out of reach of any start rule that does.**
* *The moving-trace chain* (this section): the prior moves from 0.45 of TOPIST's f_N (floor) to 0.81 at four steps; with the oracle
  start the same comparison for TOPIST's first O sample gives a median 0.60 (chains of 4 steps arise by chance in 26 passes), 1.15
  at 8 steps (37 passes find one), so the chain length is a real knob and a chance-chain test would be needed to fix it.

**On the 46 passes through the tracker (one worker; `xo_order` and `streak_bridge` on).**  Chain length 4 (`start_steps`, the pre-set
choice): median found 36.2 %, lower quartile 1.9 %, mean 33.0 %, 11 passes with none, tracked O above TOPIST's top 75.0 %, f_N
within 10 % in 8.7 % of passes (4 of 46; within 25 %: 35 %), foF2 within 15 % 7.3 %.  Sensitivity, not a choice: length 8 gives
25.9 % (fewer passes find a chain: the floor stands in 7), length 12 gives 37.1 %; the median found share is not monotone in the
chain length (36.2, 25.9, 37.1 %), so no setting is robust, and any of them picked from these 46 would be optimistic.  Without the
two earlier switches the moving start alone gives 22.6 % (as built 21.5 %).  The prior the search used is replaced afterwards by the
f0 check with the lowest O sample (34 of 46 passes), which is how the reported f_N ends up at 0.68 of TOPIST's (median).

**Switch.**  `TrackerSettings.fn_prior="moving_trace"` (default `"trace_floor"`, unchanged; the floor is still computed and stands
where no chain is found).  Tests first (`tests/unit/test_tracker_moving_start.py`, 4 failing, then 5 passing): a synthetic trace with
two fixed-range spurs below it gives a floor under 0.6 MHz by default and 1.02 MHz with the switch; a trace that rises is found; an
ionogram without echo keeps the floor prior; the default named gives the same traces.  **Bit for bit with the default:**
`wp6_campaign` on the smoke, mid-day-maximum and high-night profiles, two seeds, clutter on and off, gives levels, samples and
exponential files identical to master (only `run_s` and `wall_s` differ).  125 tracker and scaled-F2 tests pass.  Built in the tracker, the switch
reproduces the exploratory run exactly.
## F4 closed: the exit lines on the pinned study (23 December 2026)

Andrew chose "Redefine f_N line, then close" on 23 December 2026: score the start against TOPIST's first O sample and not its
f_N, keep the other lines, test `trace_end` for the stop lines, and close F4 with every switch off by default.

**The f_N line, redefined (Andrew, 23 December 2026).**  The line was "f_N within 10 % of TOPIST's in at least 60 % of passes".
It is now **the tracker's lowest O frequency (its start) within 10 % of TOPIST's first O sample, in at least 60 % of
passes.**  The reason: TOPIST's first O sample is a median 1.33 times its f_N (quartiles 1.22 and 1.45), so no start taken
from the trace can be within 10 % of f_N, and the resonance lines are too dense to read it from them (above).  The old line
is still computed and reported (`fn_old`).  The other four lines stand as approved on 22 December: at least 50 % of TOPIST's O
samples found within one 15 km cell at the median pass, at least 25 % at the lower quartile pass, at most 20 % of tracked O
samples above TOPIST's top O frequency (median pass), and the cusp foF2 within 15 % of TOPIST's in at least 60 % of the
passes that have a fit.

**The study.**  `tss study wp6_f4_stage_b` (`src/tss/studies/wp6_f4_stage_b.py`) tracks the 46 passes of
`wp6_scaled_f2` that have an OS2 ionogram under eight settings (rows) and scores each on the five lines.  Pinned in
`data/reference/wp6_f4_stage_b` (strict, commit `6d66f1e`, clean tree; 368 runs, 1.3 min on 18 workers).  The scoring is that
of `scripts/wp6_f4_diagnose.py`, including the lookup fix (`nearest_line`: the scan line nearest to TOPIST's frequency, not the
one above).  The rows reproduce the exploratory numbers of the sections above to the digit.  `trace_end` is not in master at
the time of writing; the branch was cut from master with `claude/trace-end-default` (PR 96) merged in, where `trace_end` is
on by default and `ISIS_SETTINGS` keeps it off.  The `trace_end` rows set it on (`trace_end_max_cut` 0.15,
`trace_end_run` 1, the SCI-01 thread's setting); every other row has it off, as in the adapter.

| Row | found, median (50 %) | found, lower quartile (25 %) | O above top (20 %) | start within 10 % (60 %) | foF2 within 15 % (60 %) | none found | f_N, old line |
|---|---|---|---|---|---|---|---|
| as built | 21.5 % | 0.0 % | 83.5 % | 30.4 % | 7.3 % (3 of 41) | 16 of 46 | 2.2 % |
| `xo_order` | 15.3 % | 0.0 % | 86.6 % | 28.3 % | 7.5 % | 13 | 2.2 % |
| `streak_bridge` | 26.6 % | 1.9 % | 74.0 % | 4.3 % | 7.3 % | 10 | 2.2 % |
| `moving_trace` | 22.6 % | 0.0 % | 83.6 % | 32.6 % | 7.5 % | 17 | 4.3 % |
| `xo_order` + `streak_bridge` | 29.2 % | 1.9 % | 70.6 % | 4.3 % | 7.3 % | 10 | 2.2 % |
| the three start and order switches | 36.2 % | 1.9 % | 75.0 % | 19.6 % | 7.3 % | 11 | 8.7 % |
| `trace_end` alone | 21.5 % | 0.0 % | 80.7 % | 30.4 % | 7.9 % | 16 | 2.2 % |
| the three switches and `trace_end` | 36.2 % | 1.9 % | 70.6 % | 19.6 % | 10.3 % (4 of 39) | 11 | 8.7 % |

**Result: no row meets any of the five lines (0 of 5 in all eight rows).**  The best median found share is 36.2 % (50 % needed),
the best lower quartile 1.9 % (25 %), the lowest tracked-O-above-top share 70.6 % (20 %), the best start 32.6 % (60 %), the
best foF2 10.3 % (60 %).  These are optimistic: the switches were designed on these 46 passes and nothing was held out.

**What the start line shows.**  As built the tracker's first O sample is a median 1.11 times TOPIST's first (quartiles 1.01
and 1.27): it starts a little late, and 30.4 % of passes are within 10 %.  `streak_bridge` lets the path run through the
ringing columns, and then it starts at the first column (0.50 to 0.56 MHz) in 44 of 46 passes, at 0.35 times TOPIST's first
O (quartiles 0.29 and 0.40), so the start line falls to 4.3 % while the found share rises.  With the moving-trace prior
the start is at the first column in 27 of 46 and the median ratio is 0.46.  The bridge and the late start trade one error
for the other; neither reaches TOPIST's start.

**`trace_end`.**  It lowers the above-top share by 3 to 4 points (83.5 to 80.7 %, 75.0 to 70.6 %) and the median cusp foF2
ratio from about 2.3 to 2.1, removes the cusp fit from 2 or 3 passes, and leaves the found share and the start unchanged, as
a stop rule should.  It does not bring either line near.

**Status.**  F4 closes here as a **documented limit, not a pass**.  The tracker through the ISIS-2 adapter does not follow
TOPIST's hand scaling to the exit lines on these passes, with or without the four switches.  Every switch stays off by
default (`xo_order="o_beyond"`, `streak_bridge=False`, `fn_prior="trace_floor"`, `trace_end` off in `ISIS_SETTINGS`), so no
pinned result changes.  The study is the record: rerun `tss study wp6_f4_stage_b` into a new folder to compare.  Open, and
not part of this close: the incoherent-scatter-radar coincidence search of the SCI-01 thread may later give a truth
independent of TOPIST to score the trace against.

## `trace_end`: cutting the O trace before the cusp fit (on by default, 22 December 2026)

The cusp fit reads foF2 from the top of the O trace, and it can only read above the highest sample.  A sample tracked past
the O penetration frequency therefore lifts the estimate.  With `trace_end` the O trace ends at the first track-only
sample at or above the fraction `trace_end_from` (0.5) of its frequency span, and the cut is made before the cusp fit and
the inversion.  A cut that would remove more than `trace_end_max_cut` (0.15) of the trace is not made.  `trace_end_run`
(1) asks for that many track-only samples in a row.  `stop_at_loss` differs in that it needs an unbroken tail and acts
after the cusp fit.  Andrew turned it on by default on 22 December 2026.  Every preset but `current` keeps it off, and
`trace_end: false` gives the tracker of 15 December.

**How it was chosen (exploratory, not citable).**  The first form, with no limit on the cut, was chosen on 182
ground-anchored ISIS-1 runs.  It failed with the clutter off, where it raised the NmF2 error from 16 to 32 %.  The limit
was then chosen on 200 records of passes used for nothing before, and judged on 400 further records under a rule written
first.  Median absolute errors against the scene truth, peak fit on 8 points, off to on:

| Set | Clutter | hmF2 (km) | NmF2 (%) |
|---|---|---|---|
| ISIS-1 test (392, 400 runs) | on | 63.1 to 54.5 | 19.2 to 16.7 |
| ISIS-1 test | off | 37.1 to 32.7 | 11.9 to 11.9 |
| Chapman (30 runs) | on | 4.7 to 4.7 | 1.1 to 1.1 |
| Chapman | off | 4.3 to 3.5 | 2.4 to 2.0 |

The SCI-05 and SCI-07 profile scores did not get worse in any cell (same records), with 1 to 3 % fewer retrieved levels.

**Off for ISIS-2.**  The ISIS-2 adapter (`ISIS_SETTINGS`) keeps `trace_end` off.  On the 46 TOPIST passes the cut changed
little: tracked O above TOPIST's top 83.5 to 80.7 % (median pass), cusp foF2 over TOPIST's 2.33 to 2.07, the found share
unchanged, and 3 fewer cusp fits.  On the synthetic ionogram of `tests/unit/test_tracker_xo_order.py`, where the true
trace is known, it removes correct O trace: the share of O found above 2.4 MHz falls from 0.87 to 0.63, and from 0.93 to
0.65 with `xo_order="predicted"`.  The F4 numbers above therefore still describe the adapter.

**Pinned results are not rerun.**  Every result pinned before 22 December 2026 was made with the cut off, as were the
installed range sigma and bias tables (`data/reference/README.md`).

## Peak stop: ending the O trace where the echo is lost (23 December 2026, prototype, off by default)

The radar test (Dissertation, `Plans/retrieval_test_datasets_2026-12-21.md`) showed that with the three F4 switches on
the O path often runs past foF2.  Above TOPIST's foF2 the path has no O echo to follow, and its detector SNR falls from
tens of dB to near the noise.  `peak_stop` is a candidate switch that cuts the O trace there.

**Design and test, written before any candidate was scored.**

- Ionograms: the 46 ISIS-2 ionograms of `wp6_f4_stage_b`, split by date.  The sorted dates are taken alternately, which
  gives 24 ionograms (19 dates) for design and 22 (18 dates) held out.  None is in the radar set.
- Rule: walking up in frequency, once `peak_stop_warm` = 8 samples at or above T dB have been seen, the trace is cut at
  the first run of k samples under T.
- Candidates: T of 10, 12, 15 and 20 dB, and k of 1, 2, 3, 4 and 6.  The tracker runs with `fn_prior="moving_trace"`,
  `streak_bridge=True`, `xo_order="predicted"` and `ground_min_frac_hsat=9.0`.
- Choice on the design set: the most ionograms with a cusp foF2 within 15 % of TOPIST's.  Ties go to the most ionograms
  whose highest kept frequency is at most 1.05 times TOPIST's foF2.  The median share of TOPIST O samples found may not
  fall by more than 2 points against no stop.
- Pass rule on the held-out set, against no stop: more ionograms end at or below 1.05 times foF2, no fewer have the cusp
  foF2 within 15 %, and the median found share falls by no more than 2 points.
- The radar ionograms are then scored once, under the rule committed for that test, whether or not the held-out rule is
  met.

TOPIST is a hand scaling and not truth.  The pattern that suggested the rule was seen on the design set only.

**Result (exploratory, not to be cited).**  The first rule form, the first run of k samples under T, was tried on the design
set and dropped: the path has weak stretches low in the trace, and the median share of TOPIST samples found fell to
between 0 and 0.23.  It was replaced, before the held-out set was touched, by the best-run rule now in
:func:`peak_stop`: +1 for a strong sample, minus `peak_stop_penalty` for any other, cut after the contiguous stretch with
the largest total.  The candidates became T of 10, 12, 15, 20 and 25 dB and a penalty of 0.25, 0.5, 1, 2 and 4, under
the same choice rule, which gave T = 10 dB and a penalty of 2.  Some settings that lose more trace scored better on
foF2 (25 dB, penalty 2: 12 ionograms, median found 0.42).

| Set | Ionograms | Cusp foF2 within 15 % | Ends at or below 1.05 foF2 | Median found |
|---|---|---|---|---|
| Design, no stop to stop | 24 | 1 to 9 | 0 to 12 | 0.500 to 0.497 |
| Held out, no stop to stop | 22 | 2 to 7 | 1 to 8 | 0.124 to 0.124 |

The held-out pass rule is met.  The radar scores are in the Dissertation note; the stop improves NmF2 and the number of
estimates there, and does not bring the chain to 20 km in hmF2 or 15 % in NmF2.  The switch stays off.

## The radar echo census (23 December 2026)

`tss study isr_echo_census` asks what the 170 radar-coincident ISIS ionograms can test and how far the tracker (the F4
switches and the peak stop on) follows the echo in them.  The end of each visible echo was read by eye by one reader
(`config/studies/isr_echo_census_cases.csv`), so the study is `partial`.  Pinned in `data/reference/isr_echo_census`
(strict at 41a96b3):

* The echo reaches 0.85 of the radar's foF2 on 63; it ends lower on 35, none is visible on 38, the recorded sweep stops
  short on 15 and 19 files have no frequency values.
* On the 106 with an echo, the tracked end is within 15 % of the visible end on 76, and the median share of tracked
  samples on coherent echo is 0.89.
* A foF2 is given on 41 of the 45 ionograms that have data and no visible echo.  The tracker has no "no trace" test.

Neither measure says which branch was followed or how much echo was missed.  Against NASA's scaled O samples the found
share is far lower (see "Peak stop" above).  `tss figure isr_echo_census` and `tss figure isr_echo_examples` draw it.

## O and X: sorting the jumps, the pair switch and a switching cost (23 December 2026, branch `claude/project-thread-5rlomw`)

Many tracked O paths jump between reflection traces.  Andrew asked for three steps, tested one at a time: sort the jumps, track
the O and X traces as a pair, make switching costly.  Every switch is off by default, so no cited number changes.  Design on the 46
ISIS-2 passes with a TOPIST profile (TOPIST scaled an O and an X trace by hand; it is a reading, not truth); the 170 radar-coincident
ionograms were scored once per step and not tuned on.  The radar echo ends were read by eye by the Claude in the thread "Find
recorded datasets to test retrieval", not by Andrew.

**Step 1, the sort** (`tss.l3_signal.ox_jumps`, study `ox_jump_sort`, `partial`).  A jump is a step of the O path of more than 45 km
and more than three times the local median step.  Each is labelled `ox` (the jump lands on a second echo and the two traces fit one
density profile and the onboard field), `multiple` (range ratio about 2 or 0.5), `two_echoes` (lands on a second echo, the test does
not decide), `other_echo` (a coherent run that is neither O/X nor a multiple, such as an oblique or ducted path), `clutter`, or
`untested`.  On the 46 passes there are 402 jumps inside the echo: ox 79, multiple 8, two_echoes 71, other_echo 68, clutter 176.
Against TOPIST, 37 jumps go from one of its traces to the other; the sort calls 16 of them `ox`, 18 `two_echoes`, 3 `other_echo`.
The tracked O path lies on TOPIST's X trace for 25 % of TOPIST's O samples (22 of 46 passes over 20 %), and the found share is 0.33
(median 0.36), so an O/X fix has up to about 25 points to gain.  On the radar set the O echo can be identified on only 20 of 151
ionograms (19 more files have no frequency values); there the path is on the other echo for 37 % of the columns (13 over 20 %).
The one-profile test is not always decisive: TOPIST's own O trace predicts its X trace to 5 to 30 km on about half the passes and
misses by 100 to 470 km on the rest.

**Step 2, the pair** (`ox_pair`, `tss.l3_signal.ox_pair`).  One density profile fixes both traces, so each O path predicts where
X must be.  The echoes of the ionogram are joined into two curves by continuity; the nearer 250 km is dropped, the candidate O
curve is smoothed (running median of 25 columns), the other curve is predicted from it, and the reading with the smaller residual
wins when it is within 200 km and at most half the other's.  Otherwise the tracker's paths stand and the ionogram is flagged
`info["ox_ambiguous"]` (O and X cannot be told apart).  Start and end frequencies were tried as a vote for the single-trace case
and were worse than no decision, so they are not used.

| 46 ISIS-2 passes | base | `ox_pair` |
|---|---|---|
| found share, mean / median / lower quartile | 0.330 / 0.362 / 0.019 | 0.394 / 0.464 / 0.074 |
| tracked O on TOPIST's X, mean | 0.253 | 0.159 |
| passes decided / left undecided | | 14 / 32 |

On the 14 decided passes the gains are large (pass 19 from 0 to 0.65, pass 20 from 0.13 to 0.81, pass 26 from 0.04 to 0.49); four
lose a little (passes 7, 24, 27, 32).  The median 0.464 is still under the F4 exit line of 0.50.  The figure
`docs/figures/ox_pair_before_after.png` shows four passes before and after.  On the radar set (`ox_step2/both`) the
estimated share of the tracked path on the other echo, over the 21 ionograms where the test decides, goes from a median 0.42
(mean 0.37) to 0.25 (0.28); there is no radar truth of the O trace, so this is the only radar measure.

**Step 3, a switching cost** (`ox_switch_cost`, `ox_switch_cells`).  A rise of more than `ox_switch_cells` cells (3 = 45 km) costs
`ox_switch_cost`, unless the path skips a column there (a real gap in the echo, or a ringing column under `streak_bridge`).
It did not help: costs of 10 to 100 on the 46 passes lowered the found share from 0.330 to 0.325 to 0.318, with `ox_pair` from
0.394 to 0.364; hops of 6 and 10 cells changed nothing.  The O path stays on the X trace through steps of under 45 km, so the
mistake is not a hop the search makes but a ridge it follows for a stretch.  The switch stays off; the flag above is the part of
step 3 that is useful.

What would help next: a pass-level decision from more than one ionogram, and a better test than one profile where TOPIST's own
two traces disagree (the half that miss by 100 km or more).

### Pass-level decision: one answer for a run of ionograms (23 December 2026, branch `claude/ox-pass-level`, off by default)

`tss.l3_signal.ox_pass` pools the one-profile tests of the ionograms of a run (consecutive, no more than 60 s apart, same
satellite) and uses the pooled answer for every member (`ox_pair_force`).  The rule is the single-ionogram rule applied to the
weighted medians of the residuals, so it adds no threshold: the reading within 200 km and at most half the other's wins.  An
ionogram that decided against the run, or did not decide, is tracked again with the run's answer; when the run does not decide,
every ionogram keeps its own result.  A function (`track_runs`), not a tracker switch: the tracker sees one ionogram at a time.

**What the 0.33 to 0.39 gain above rests on.**  It was measured on the same 46 ISIS-2 passes that the design used (the ratio of
0.5, the 200 km, the smoothing and the 250 km cut were chosen on them), so it is an optimistic figure.  No other TOPIST-scaled
pass can score it: only these 46 of the 160 TOPIST passes have an OS2 ionogram on this machine, and none was held out.  The radar
set has no scaled O trace.  The radar measure of the share of the path on the other echo uses the same one-profile test that
`ox_pair` uses to choose, so it is not independent of the choice; read it as a check that the stage moves the path, not as an accuracy.

**Checks that can be made** (`scripts/ox_pass_runs.py`, run folder `ox_pass`; no `data/reference` touched; the radar run was made
once, after the method was fixed on the TOPIST pairs and the rule above, with nothing tuned on it):

* *The assumption holds where it can be seen.*  The 170 radar ionograms form 29 runs (sizes 1 to 13, mostly 14 to 22 s apart).  In
  the 19 runs that have an ionogram that decides for itself, no two deciding ionograms disagree (nearer echo is O, or farther is O).
* *Coverage.*  32 ionograms decide alone; the pooled test decides 6 of the 29 runs and settles 18 ionograms that could not decide
  alone.  The 23 ionograms that decided alone in runs the pooled test does not decide keep their own result.
* *Leave one out* is weak: the others of a run decide in only 3 cases (3 agree).
* *Against truth.*  Five pairs of TOPIST ionograms are 4 to 8 minutes apart.  The pooled test decides one pair, and forcing the
  second ionogram of it changes its found share from 0.00 to 0.00, so there is nothing to see.
* *The radar measure* (share of the tracked path on the other echo, over the 22 ionograms where the test says which is O): median
  0.23, mean 0.28, 12 over 20 %, against 0.25, 0.28 and 12 for `ox_pair` alone (21 identified) and 0.42, 0.37 and 13 with no pair stage.

Reading: the run assumption looks right, and pooling extends the decision to 18 more ionograms, but nothing on this machine can show
whether those decisions are correct, or that the found share improves.  Turning it on is not supported by evidence yet.  What would
settle it is a second TOPIST sample with images and several consecutive ionograms from one pass, which the machine does not have.

### Held-out test of `ox_pair` and the pass-level decision (23 December 2026, branch `claude/ox-pass-level`)

A second TOPIST sample, fetched on Andrew's yes (23 December), for passes that neither method was designed on.  Chosen from the
SPDF listing by position before any file was read (`scripts/fetch_topist_sample.py candidates2`): per station-year, 8 runs of 5
consecutive listing entries (22 s apart at Ottawa), with the run starts half a step from the first sample and no file in common with
it.  160 TOPIST files (1.4 MB) in `data/external/spdf_topist/files_b`, and 100 ionograms (20.7 MB, the runs with at least one usable
pass) in `os2_b`; the first sample's folders were not touched.  49 files pass the quality filter of the first sample (`min_quality=2`)
and have an ionogram; two more could not be read (a fixed-width field runs together in the file).  Scoring: `scripts/ox_heldout.py`,
census tracker settings, no setting chosen on this sample; results in `runs/ox_heldout`.

| held-out, 49 passes | found mean / median | on X mean / median |
|---|---|---|
| `ox_pair` off | 0.362 / 0.432 | 0.200 / 0.097 |
| `ox_pair` on | 0.343 / 0.429 | 0.179 / 0.053 |
| pooled over each run (`ox_pass`) | 0.346 / 0.429 | 0.176 / 0.049 |

![Per-pass share found with ox_pair off and on, design set and held-out sample](figures/ox_pair_heldout.png)

* **The gain does not hold.**  The found share falls by 0.019 on average (bootstrap 95 % interval -0.043 to +0.003): 2 passes
  better by more than 0.02, 8 worse, 39 unchanged.  On the design set the same switch gave +0.064.  The design gain came from a few
  passes where the tracker sat on the X trace for most of the pass (found 0.00 to 0.13, rising to 0.5 to 0.8); the new sample has
  almost none of those, and the passes the test does decide are ones the tracker already did well on (found 0.48 before, 0.42 after).
* **The O/X decision itself is right.**  When the one-profile test decides, it names the same nearer echo as TOPIST's own O trace in
  10 of 11 held-out ionograms and 12 of 13 on the design set.  So the loss is not a wrong choice of O: it is what rebuilding the path
  does to a path that was already right (the curve smoothing and the 250 km cut move samples off TOPIST's O by more than a cell).
* **Pooling over a run adds nothing measurable.**  It decides 3 more passes (17 against 14) and changes the found share by +0.003 over
  `ox_pair` alone, 0.000 to +0.008.  The runs here have 1 to 5 ionograms; 16 runs hold two or more scored passes.
* **Verdict.**  `ox_pair` and `ox_pass` stay off.  The design-set gain of 0.33 to 0.39 was optimistic and is not to be cited; the
  honest figure on passes outside the design is no gain (-0.02).  What survives is the diagnosis (the O path is on TOPIST's X trace
  for 20 to 25 % of samples, and the one-profile test can name the O echo on about a quarter of ionograms, correctly about 90 %) and
  the ambiguity flag.  A version that keeps the tracker's path and only swaps it for the X-side path when the test decides *and* the
  tracked path is on the other echo would not lose the passes that were already right; it has not been tried and would be a design
  change to test on this sample first, then on a third.

### The narrower form of `ox_pair` (`ox_pair_swap`, 23 December 2026, branch `claude/ox-pair-swap`, off by default)

Built after the held-out result above.  With `ox_pair_swap` the tracker's paths are kept except in the columns where the tracked O
sample is on the echo of the curve that the decision calls X (within 2 cells) and the O curve has an echo in that column; there the
O path moves to the O curve and the X path takes the echo that the O path left.  A pass the tracker had right is not rebuilt.

**Not held out.**  The idea came from looking at the 49 passes of the second sample, so scores on them are design scores for this
form; the 46 of the first sample are design scores too.  No pass has been scored that this form was not designed on, and no third sample
was fetched.  Same scorer as above (`scripts/ox_heldout.py --sample a|b`), census tracker settings, nothing tuned.

| found share, mean / median | 46 passes (sample a) | 49 passes (sample b) |
|---|---|---|
| `ox_pair` off | 0.330 / 0.362 | 0.362 / 0.432 |
| `ox_pair` (replace) | 0.394 / 0.464 | 0.343 / 0.429 |
| `ox_pair` + `ox_pair_swap` | 0.398 / 0.464 | 0.355 / 0.487 |
| swap, pooled over each run | 0.398 / 0.464 | 0.360 / 0.487 |
| swap only where the tracked X is on the O curve too | 0.332 / 0.362 | 0.357 / 0.432 |

* Against `ox_pair` off the paired difference of the swap is +0.068 (interval 0.019 to 0.124; 9 passes better, 3 worse) on sample a and
  -0.006 (-0.024 to +0.012; 3 better, 6 worse) on sample b.  It loses less than the replacement (-0.019 on b) and keeps the sample-a
  gain, but on sample b it is no gain.  Pooling over a run adds +0.004 at most.
* Why it still loses on b: the share of TOPIST's O that sits on X falls (0.121 to 0.068 on the 14 passes it changes) but the share found
  does not rise, because on the passes the tracker had right (pass 1976270T154415: found 0.92) the curves from continuity put the
  tracker's right path on the "X curve" over 85 columns.  The decision is per pass; the curves are not right in every column where the two
  traces cross or fade.  The stricter form, which swaps only where the tracked X is on the O curve as well, fires on few columns (the
  tracker's X path is rarely the exchanged O) and changes nothing (+0.001 and -0.005).
* **Sample size to show a gain** (paired differences, 80 % power, 5 % level; spread of the per-pass difference 0.06 to 0.18, about 0.13
  pooled): a gain of 0.05 needs about 55 independent passes, a gain of 0.03 about 140.  Passes of one run (22 s apart) are not
  independent, so count runs: take one scored pass per run.  About 60 usable runs is 80 runs of 3 consecutive files (240 TOPIST files,
  about 2 MB, and about 150 ionograms, 30 MB, about 400 requests 2 s apart, 14 minutes).
* Verdict: the form stays off.  It is the better of the two on the evidence, but no gain has been shown on a pass it was not designed on.

**Where the lost samples go** (23 December 2026; counts of TOPIST O samples that the tracker had found with `ox_pair` off and no longer
found with it on, over the passes that lost more than 0.02: 8 of the second sample, 4 of the first; cell = 15 km).  An earlier
reading of the figure said that replacement moves the O onto TOPIST's X trace; the counts do not support that.

| lost samples | no tracked point | stray, more than 3 cells from TOPIST O and not on X | on TOPIST's X | 1 to 3 cells off |
|---|---|---|---|---|
| replace, 260 samples in 12 passes | 108 (42 %) | 64 (25 %) | 78 (30 %) | 10 (4 %) |
| swap, 148 samples in 9 passes | 13 (9 %) | 62 (42 %) | 64 (43 %) | 9 (6 %) |

The gaps come from the rule of the replacement that blanks a column where the chosen curve has no echo and the tracker's sample was on
the other curve; the swap does not blank, which is why its gaps nearly vanish.  The strays are the O path put on a nearer coherent echo:
in pass 1976270T154415 (found 0.92 off, 0.61 replace, 0.73 swap) 34 samples between 1.5 and 4.6 MHz lie a median 72 km (up to 400 km)
nearer than TOPIST's O and not on its X.  So, with the decision right in 10 of 11 ionograms, the loss is mostly the rebuild
(gaps and a wrong near echo), and about a third of it is the O still on X where the traces cross.

**The repair of the rebuild, and the X path** (24 December 2026, branch `claude/ox-pair-repair`, **not held out**: both TOPIST samples were
looked at while the pairing was built; 95 scored passes, 46 + 49, 8123 O and 17153 X samples of TOPIST; `scripts/ox_xo_score.py`,
`scripts/ox_xo_figure.py`, figure `docs/figures/ox_xo_score.png`).  Two more switches, both off and both written to the record only with
`ox_pair`: `ox_pair_keep` (a column the chosen curve does not reach keeps the search's sample instead of being blanked) and
`ox_pair_tracked` (the curves are built from the tracked O and X samples only, no coherent echo the search did not pick).

*Scores.*  Every TOPIST sample of a trace is put in one class by the tracked path of that trace: on the trace (within one 15 km cell), on
TOPIST's other trace, within three cells, stray, or no tracked sample at that frequency.  The X samples are split at the highest
frequency of TOPIST's O trace (the X trace continues above the O peak, and 60 % of TOPIST's X samples are there).  Shares are pooled over
all samples; the mean over passes of the found share is given for the paired comparison (difference from `ox_pair` off, bootstrap
interval over passes, passes counted better or worse at 0.02).

| path, TOPIST samples | off | replace | replace, `ox_pair_keep` | swap | `keep` + `ox_pair_tracked` |
|---|---|---|---|---|---|
| **O** found (pooled) | 0.400 | 0.419 | 0.430 | 0.434 | 0.393 |
| O: on TOPIST's X / no tracked sample / stray | 0.23 / 0.21 / 0.11 | 0.16 / 0.27 / 0.11 | 0.17 / 0.24 / 0.11 | 0.17 / 0.23 / 0.12 | 0.24 / 0.21 / 0.12 |
| O, paired change in found (95 passes) | | +0.021 (-0.006, +0.053; 11 better, 12 worse) | +0.028 (+0.001, +0.058; 12, 11) | +0.030 (+0.003, +0.060; 12, 9) | -0.005 (-0.012, +0.001; 2, 6) |
| **X** found, up to the O peak (pooled) | 0.178 | 0.333 | 0.324 | 0.234 | 0.173 |
| X: on TOPIST's O / no tracked sample / stray | 0.05 / 0.50 / 0.26 | 0.08 / 0.36 / 0.20 | 0.07 / 0.37 / 0.21 | 0.06 / 0.43 / 0.26 | 0.06 / 0.50 / 0.25 |
| X, paired change in found | | +0.122 (+0.071, +0.177; 24 better, 0 worse) | +0.115 (+0.067, +0.169; 24, 0) | +0.044 (+0.021, +0.072; 19, 2) | -0.004 (-0.012, +0.001; 2, 4) |
| **X** found, above the O peak (pooled) | 0.244 | 0.330 | 0.260 | 0.258 | 0.225 |
| tracked X on TOPIST's X, of those with a TOPIST X sample there | 0.326 | 0.479 | 0.474 | 0.377 | 0.319 |

By sample (paired change in the found share): O with `keep` is +0.066 (0.017, 0.123) on the first sample and -0.009 (-0.028, +0.011) on
the second; X with `keep` is +0.160 on the first and +0.071 (0.027, 0.123; 11 better, 0 worse) on the second.

* **`ox_pair_keep` is the part of the repair that works.**  Not blanking a column recovers some of what the replacement loses on the O
  path (no tracked sample 0.267 to 0.244; the pooled found share 0.419 to 0.430) and costs nothing on X.  On the second sample the O path
  is still not better than off (-0.009, interval including 0), as the swap is (-0.006).
* **`ox_pair_tracked` does not work.**  With the curves built from the tracked samples alone the pairing has almost nothing to move:
  the tracked X path is rarely on the echo that the tracked O path left (O on X is 0.235 of TOPIST's O samples, the same as with
  the pairing off at 0.232), so the O path stays on X.  The gain of the replacement comes from the coherent echoes the search did not
  pick, and so do its strays; the two cannot be separated this way.  Kept as a switch for the record, off.
* **The X path gains far more than the O path.**  The tracker's X found only 0.178 of TOPIST's X samples up to the O peak (0.115 on
  the first sample, 0.228 on the second), and 0.50 had no tracked sample; with `ox_pair` on it finds 0.33 and the passes
  that get worse are none of 91 (24 better, 67 within 0.02).  This holds on both samples.  Of the tracked X samples at a frequency
  where TOPIST has an X sample, 0.326 lie on it (0.479 with `ox_pair` on, 0.474 with `keep`), 0.075 on TOPIST's O, 0.38 stray.
* **Where the rest of the X path goes** (pairing off, shares of TOPIST's X samples): up to the O peak 0.178 found, 0.049 on TOPIST's O,
  0.017 within three cells, 0.255 stray and 0.501 with no tracked X sample.  Above the O peak the figures are 0.244, 0.0, 0.057, 0.208 and
  0.491.  With `keep` they are 0.324 / 0.075 / 0.022 / 0.208 / 0.371 and 0.260 / 0 / 0.067 / 0.225 / 0.447.
* **The tracked paths are far longer than TOPIST's** (pairing off, 95 passes): 25143 tracked O samples against 8123 TOPIST O samples,
  and 70 % of them have no TOPIST O sample at their frequency: 13037 above the top of TOPIST's O trace (5646 of them on TOPIST's X trace,
  7391 elsewhere) and 4503 below its first sample.  Of the 15428 tracked X samples above the O peak, 59 % are at a frequency where
  TOPIST has no X sample (9100 above the top of TOPIST's X trace, 1538 below its first sample).  The pairing does not change this
  (`keep`: 6910 + 5496 above for O, 10504 above for X).  Cutting the paths at the penetration edge is a separate switch (`trace_end`).
* **Verdict.**  The O path: no gain that holds on the second sample; both repairs stay off.  The X path: `ox_pair` with `ox_pair_keep`
  roughly doubles the share of TOPIST's X samples found and the share of tracked X samples on TOPIST's X goes from about 0.33 to 0.47, on
  both samples and on no pass worse.  That is the setting to try for a retrieval that uses X: `ox_pair=True, ox_pair_keep=True` on the
  census tracker.  About two thirds of TOPIST's X samples are still missed (0.37 no tracked sample, 0.21 stray, 0.07 on TOPIST's O).

**Handing the samples above the end of O to X** (24 December 2026, branch `claude/ox-handoff`, **not held out**, 95 passes; stacked on
`claude/ox-pair-repair`; `scripts/ox_handoff_study.py`).  Above the highest O frequency of TOPIST's scaling the tracked O path runs on
(25143 tracked O samples against 8123 TOPIST O samples; 13037 of them above TOPIST's top, 5646 of those on TOPIST's X trace).  The idea:
end the O path where O ends and name what follows X.  Nothing may use TOPIST's top; only what is in flight.

* **The ceiling, with the end of O given** (oracle: TOPIST's top frequency, only to find what the idea can reach): ending the O path
  there and giving every tracked O sample above it to X lifts the share of TOPIST's X samples above the top that are found from 0.244 to
  **0.696** (0.683 on top of `ox_pair_keep`), with the strays at 0.157 and no tracked sample falling from 0.49 to 0.05.  So the echo is
  already tracked, under the wrong name; what is missing is the end of O.
* **Rule 1, the end of the chosen O curve** (`ox_pair_handoff`, removed again): end the O path at the last column of the O curve that
  `ox_pair` chose, and give the later samples that lie on the X curve to X.  Scored on the three forms (replace, `keep`, swap), it
  changes nothing to the digit.  The reason: the curves are joined from the tracked samples, so the O curve runs on for as long as the
  tracked O path does (a single echo goes to the nearer curve), and its last column is the path's last column.
* **Rule 2, a scan for the end by profile** (`scan` in `scripts/ox_handoff_study.py`): for each cut in the upper part of the tracked O
  path, invert the samples below to a profile and predict the X trace; the cut where most of the samples above match the prediction
  (within 60 km, at least 8 and at least twice the mismatches) is the end, and the matching samples go to X.  It finds a cut in 67
  passes (71 on top of `keep`), and the cut is within 0.5 MHz of TOPIST's top in 15 of 67, more than 0.5 MHz below it in 14 (true O
  samples then go to X) and more than 0.5 MHz above it in 38.

| scored as before | off | `keep` | scan from off | scan from `keep` | oracle from `keep` |
|---|---|---|---|---|---|
| O found | 0.400 | 0.430 | 0.345 | 0.366 | 0.430 |
| X found, up to TOPIST's top O | 0.178 | 0.324 | 0.163 | 0.303 | 0.324 |
| X found, above TOPIST's top O | 0.244 | 0.260 | 0.290 | 0.309 | 0.683 |
| true O samples found with pairing off and then lost | | 248 of 3247 | 442 (13.6 %) | 736 (22.7 %) | 248 |
| of those, X sits on them | | 247 | 223 | 472 | 247 |

* **Verdict: the in-flight hand-over does not work.**  The scan lifts X above the top by 0.03 to 0.05 and costs 0.03 to 0.06 of the O
  samples (13.6 to 22.7 % of the true O samples that were found), and lowers X below the top.  The reason is the one of the closed F4
  limit: where O ends is the unsolved part (the tracked O is above TOPIST's top in 70 to 83 % of passes, `trace_end` moves that by 3
  to 4 points).  The oracle shows what finding it would be worth: the X path above O would be found for 0.68 of TOPIST's samples
  instead of 0.26.  A rule for the end of O that is right to within 0.5 MHz in most passes would pay for itself; none of the two tried
  does, and the in-flight cut must not be given more than the ionogram holds.
* Nothing is added to the tracker; `ox_pair_handoff` was removed after rule 1 showed no effect.

## No trace where there is no echo: `no_echo_reject` (23 December 2026, off by default)

The radar census found a foF2 on 41 of 45 ionograms that show no echo (peak stop and the F4 switches on).  The search
returns a path through any image, so the tracker needs a test of whether there is an echo under it.

**Rule.**  Walking up the O path in frequency, count the samples in a row with an SNR of at least 20 dB at a range
beyond 200 km.  If no run reaches 5, report no trace: both traces are rejected, no foF2 is fitted, and
`info["no_echo"]` is set.  `tss.l3_signal.tracker.longest_echo_run` reads the run, on the path as the search made it,
before any other cut.

**How it was chosen.**  The radar passes were split alternately into a design and a test half.  On the design half,
several statistics of the tracked path and of the image were compared, and the one that dropped the most ionograms
without an echo while dropping none with one was taken.  The test-half numbers of the leading candidates were on screen
before the switch was written, so the test half is not blind in the strict sense.  The thresholds were not moved.

`tss study isr_no_echo` (pinned in `data/reference/isr_no_echo`, strict at 74a3168; `partial`, since the echo labels
were read by eye by one reader):

| Tracker | Half | With an echo, rejected | Without an echo, rejected |
|---|---|---|---|
| F4 switches and peak stop | design | 0 of 64 | 24 of 27 |
| F4 switches and peak stop | test | 0 of 42 | 10 of 18 |
| F4 switches and peak stop | all | 0 of 106 | 34 of 45 |
| default | design | 25 of 64 | 24 of 27 |
| default | test | 21 of 42 | 18 of 18 |
| default | all | 46 of 106 | 42 of 45 |

![Longest strong run with and without a visible echo](figures/no_echo_reject.png)

* **Cost.**  With the F4 switches nothing with an echo is lost.  The catch is weaker on the test half than on the design
  half: many test ionograms without an echo have a longest run of exactly 5.
* **On the default tracker the switch rejects the trace, not the ionogram.**  It drops 46 ionograms that do have an
  echo, but the default path was at least half on that echo in only 5 of them (median share 0.11).  It should be read
  there as "this trace does not follow an echo".
* **Check on passes with a known echo** (exploratory, not pinned).  TOPIST scaled an O trace on 129 of 146 cached
  ISIS-2 passes, 83 of them not used by any earlier tracker design.  With the F4 switches the rule rejects none of the 129.
  On the default tracker it rejects 2, one with 70 % of TOPIST's O samples found and one with none.
* It has not been tried on FMCW scenes, whose SNR scale is not that of the film-digitised ionograms.


## Cleaning the scattered paths: what a clean-up could give (24 December 2026, branch `claude/path-cleanup`, nothing added to the tracker)

Andrew asked for the scattered tracked paths to be cleaned up, since they were thought to hold back the whole-ionogram checker and the use of X.  The
first step was to ask how much a perfect clean-up could give.  Exploratory, not strict, not citable; every score is "not held out".  The branch is
`claude/ox-handoff` with master merged, plus `scripts/path_cleanup_score.py`, `path_cleanup_figure.py` and `path_cleanup_proto.py`.  **No tracker
switch was added, because none of the in-flight rules tried helps on the whole radar set.**

**What the paths look like.**  `scripts/path_cleanup_score.py` tracks the 170 radar-coincident ionograms (126 give a layered estimate; the
census settings, `ox_pair` and `ox_pair_keep` as the `pair` variant, `f4` without) and compares the paths with the radar and, on the 28 that have
a TOPIST O trace of at least 40 samples, with TOPIST's traces (within 45 km).  `docs/figures/path_cleanup_examples.png` shows four of them.

* Against the radar, few O samples are above foF2: 2.7 % pooled (1.5 % above 1.1 foF2).  The scatter is not a path running on past
  penetration in these ionograms.  The tracked O path ends at a median 0.72 of the radar foF2 (quartiles 0.46 and 0.97).
* The census reading by eye splits the 170 into 64 with no visible echo, 43 whose echo ends below 0.85 of foF2 and 63 that reach it.  The layered
  hmF2 error (pass-free, per ionogram median) is 289, 227 and 95 km for the three (`pair`; 275, 218, 117 km for `f4`), so about two thirds of
  the ionograms in the 126 cannot give a peak whatever the path looks like.  The pairing helps in the 63 (117 to 95 km, 18 to 20 within 60 km).
  Any test of the checker on all 126 is dominated by cases with nothing to follow; it should be scored on the 63, and the no-echo ionograms
  rejected (`no_echo_reject`).
* On the 28, the tracked O samples (5343) lie 17 % on TOPIST's O, 5 % on its X, 35 % below the frequency where TOPIST starts, 18 % above the
  top of TOPIST's O but on TOPIST's X, 14 % above it and on neither, and 11 % inside its span but off both.  TOPIST starts at a median 1.33 f_N, and the trace below that appears
  in the image (figure), so "below the start" is not scatter.  The one-mode strays (the O column on X above the end of O) and the
  isolated samples are real but are a minority.  Most of the apparent scatter is a path that has jumped (6.7 % of the samples are over 150 km from
  a 21-sample running median; their SNR median is 12 dB against 29 dB for the rest).

**The ceiling** (`scripts/path_cleanup_proto.py`, 28 ionograms on 7 passes; the paths are cleaned offline, the cusp refitted as the tracker does,
the layered chain rerun with the peak fit on 8 points as in the X thread).  `oracle_all` removes every sample that is not within 45 km of
TOPIST's O or X trace.  It uses TOPIST's answer, so it says how much a perfect clean-up could give and is not an in-flight rule.  Pass median
absolute hmF2 error against radar (km); "better/worse" counts the ionograms moved by more than 5 km (paired).  The foF2 prior is the refitted cusp
of the tracker, TOPIST's foF2 or the radar's.

| Inversion | foF2 prior | no clean-up | `oracle_all` | better / worse |
|---|---|---|---|---|
| O only | tracker cusp | 73.0 | 94.9 | 14 / 9 |
| O only | TOPIST | 58.7 | 61.3 | 16 / 9 |
| O only | radar | 90.6 | 68.9 | 10 / 10 |
| O and X | tracker cusp | 67.5 (21 fits) | 82.8 | 12 / 8 |
| O and X | TOPIST | 85.7 | 47.6 | 17 / 7 |
| O and X | radar | 89.8 | 60.0 | 13 / 7 |

A perfect clean-up helps the O-only inversion on no consistent footing and the O and X inversion only when the foF2 prior is good (86 to 48 km with
TOPIST's foF2, 90 to 60 km with the radar's).  With the tracker's own cusp foF2 it does not help.  The best that cleaning can do on this set is about 30 to 40 km.
The X thread's TOPIST traces give 31 km only with TOPIST's own foF2 and its own profile, and `docs/whole-fit.md` shows the checker is already `inconsistent`
on 22 of 29 ionograms with TOPIST's own traces, so a clean path is not what the checker lacks.

**In-flight rules tried** (offline on the saved `pair` paths, O and X inverted together, TOPIST's foF2 as the prior, 28 ionograms): a spike
filter (running median of 21 samples, 150 km), dropping samples under 10 dB, dropping runs shorter than 10 columns, and dropping X samples more
than `x` km from the X range that the O path predicts (`x_pred_km` of the tracker).  The three that act on the O column move the pass median
by a few km (85.7 to 78.5, 81.2 and 86.0 km) with about as many ionograms worse as better.  The X rule, at 30 to 50 km, helps the 28: 86 to 63 to
67 km (8 better, 3 worse).  With the tracker's cusp as the prior it is mixed (8 better, 3 worse, but the pass median rises, 68 to 88 km, over
different sets of fits).  On all 126 radar ionograms it is neutral (50 km: 28 better, 31 worse; 30 km: 31 and 33), so it is **not** built into
the tracker.  The four rules together raise the share of kept samples that lie on a TOPIST trace (inside its span) from 0.66 to 0.73 (O) and from
0.62 to 0.73 (X), against 1.00 for the oracle.

**What this says.**  The first line has gone from 21.5 % to 29.2 % (27 % of the way from 21.5 % to the 50 % line), and the late start is
mostly this one cause, but it is not the whole of it: ten passes still find none.  The f_N line is the *prior* (`onboard_priors`:
first column 0.5 MHz in 27 of 46 passes), which no switch of this work changes, and the two lines on the stop (tracked O above
TOPIST's highest, foF2) belong to blocker 2, the SCI-01 thread's `trace_end` work.  The f_N prior is the next start item: the
resonance rule finds f_N in 13 passes and the first column is it in 27.  Not looked at: the ten passes with none, and the
rise limit across ringing columns on real data (the rise across a bridged run is not bounded).

### The f_N prior and the ten passes with none (22 December 2026, same branch; no switch added)

**The f_N prior is not fixed by a cheap rule, and no switch was kept.**  The prior is the trace floor (`fn_prior="trace_floor"`,
the default): the lowest column with a cell over `design_snr_db + 2` dB (12 dB) that persists in at least 2 of the next 3
columns, at any range.  It is the first 0.50 to 0.55 MHz column of the sweep in 40 of 46 passes (median 0.52 MHz against TOPIST's
f_N of 1.15 MHz; ratio 0.45, within 10 % in 2 %, within 25 % in 15 %), because the ISIS-2 columns hold narrow, strong, persistent
cells everywhere at low frequency (fixed-range spurs near 1700, 2700 to 2800 and 3300 km, the diffuse echo and the ringing
bars below the trace) and the rule asks only that a cell persist, not that it move as a trace does.  Two principled changes were
tried offline (inline analysis, not kept, not tuned): counting only cells whose run of cells over the threshold in their column is
at most 90 km (a pulse and a little spread; a smear is longer), and leaving out range cells that are hot in more than 30 % of the
columns (a fixed-range line; 14 of the 46 passes have one).  Neither moved it: median ratio to TOPIST's f_N 0.45 for both,
within 10 % in 4 % of passes, within 25 % in 15 to 17 %.  A tracker switch for the narrow-echo filter (`floor_narrow_m`, tests
first) was written, run on all 46 passes at 90, 150 and 300 km, found identical to `xo_bridge` on every pass, and removed.  The
`resonance` prior (13 passes) is no better: it takes the highest ringing line not above the floor, so it inherits the floor (median
ratio 0.47).  The prior needs a different principle (the start of a path that keeps moving, or the resonance lines read without the
floor), which is a design question for Andrew, not a constant.  The f_N exit line therefore stays at 2 %.

**The ten passes with none (`xo_order` and `streak_bridge` on; `scripts/wp6_f4_none_plots.py` for the images,
`scripts/wp6_f4_path.py --variant xo_bridge` for the classes).**  What they have in common:

* In all ten the tracked O begins at the first column of the sweep (0.50 to 0.55 MHz; prior `trace_floor` in eight, `trace_start`
  in two, all within 0.55 MHz), and in seven the tracker has no O at TOPIST's first sample at all (first departure class "none").
  TOPIST's first O sample is at 0.68 to 1.98 MHz.  Not one of their 451 O samples is matched (the others: 41 %).
* Of TOPIST's samples on them: 35 % have a tracked O nearer by more than a cell, 22 % beyond, 29 % none, 14 % on the X trace that
  TOPIST's O implies (the others: nearer 12 %, beyond 18 %, none 20 %, on X 9 %).  In the images the tracked O follows the visible
  trace from its start up the ionogram, offset by tens of kilometres from TOPIST's, and where it lies nearer the tracked X often
  lies on the farther ridge: it is the O and X labelling and offset again, not a path through noise, in most of them (the two
  exceptions are 1975268T004359 and 1979114T153538, where the tracked O leaves the trace for the clutter above or the
  ground echo and the X goes to the top of the range).
* TOPIST's traces on them are short (median 49 samples against 78.5 on the others) and the tracker traces 11 times as many O
  samples as TOPIST (4.9 times on the others): the tracker follows the visible trace beyond where TOPIST stopped, which the score
  cannot reward.  Seven of ten are day passes, five at low and four at mid latitude, one at high; none at night.

So the passes with none are not one failure: a late or wrong start (the prior), an O that takes the nearer ridge, and a trace that
runs on where TOPIST's reference stops.

### The f_N prior: `fn_prior="moving_trace"` (22 December 2026, same branch; Andrew chose "Keep going, new f_N prior")

**Principle (stated before it was tested).**  The group delay of the O echo grows with frequency from the plasma frequency up to
the cusp, so its virtual range *rises* from one scan line to the next.  A fixed-range spur does not rise, a ringing bar fills a
column, and scattered cells seldom line up.  The start is the lowest column from which a chain of narrow hot cells rises step after
step (`moving_start_index`).  Every constant is the tracker's own: a step rises by at least one cell and by at most the search's
rise limit (`up_max_m`, `rise_frac`, `up_cap_m`); a hot cell is over `design_snr_db + 2` dB with a run of hot cells in its column of at
most `start_max_m` (the width of a near-range start cell); the chain has `start_steps` (4) steps; ringing and gyroharmonic columns
are skipped.  Nothing was fitted to the 46 passes.

**Candidates, one at a time (offline, `results/wp6_f4_fn_prior/`, scripts `wp6_f4_fn_lines.py`, `wp6_f4_moving_start.py`).**

* *The resonance lines read without the floor* (f_N, the upper hybrid sqrt(f_N^2 + f_H^2), the gyroharmonics).  Rejected: a pass has
  a median 31 ringing lines (interference carriers, harmonics, smears); a line is at TOPIST's f_N in 31 of 46 and at the upper
  hybrid in 34, which is what chance gives with so many lines.  With the trace start given by TOPIST (an oracle), the highest
  line below it is within 10 % of f_N in 4 of 45 passes and the lowest pair obeying f_UH^2 = f_N^2 + f_H^2 in 7 (25 within 25 %).
* *The trace start itself as f_N* (oracle, TOPIST's first O sample): within 10 % of f_N in 1 pass, within 25 % in 14, because the
  first O sample is a median 1.33 f_N (quartiles 1.22 and 1.45).  **So an f_N within 10 % cannot be read from where the trace
  starts, and the f_N exit line (60 % of passes) is out of reach of any start rule that does.**
* *The moving-trace chain* (this section): the prior moves from 0.45 of TOPIST's f_N (floor) to 0.81 at four steps; with the oracle
  start the same comparison for TOPIST's first O sample gives a median 0.60 (chains of 4 steps arise by chance in 26 passes), 1.15
  at 8 steps (37 passes find one), so the chain length is a real knob and a chance-chain test would be needed to fix it.

**On the 46 passes through the tracker (one worker; `xo_order` and `streak_bridge` on).**  Chain length 4 (`start_steps`, the pre-set
choice): median found 36.2 %, lower quartile 1.9 %, mean 33.0 %, 11 passes with none, tracked O above TOPIST's top 75.0 %, f_N
within 10 % in 8.7 % of passes (4 of 46; within 25 %: 35 %), foF2 within 15 % 7.3 %.  Sensitivity, not a choice: length 8 gives
25.9 % (fewer passes find a chain: the floor stands in 7), length 12 gives 37.1 %; the median found share is not monotone in the
chain length (36.2, 25.9, 37.1 %), so no setting is robust, and any of them picked from these 46 would be optimistic.  Without the
two earlier switches the moving start alone gives 22.6 % (as built 21.5 %).  The prior the search used is replaced afterwards by the
f0 check with the lowest O sample (34 of 46 passes), which is how the reported f_N ends up at 0.68 of TOPIST's (median).

**Switch.**  `TrackerSettings.fn_prior="moving_trace"` (default `"trace_floor"`, unchanged; the floor is still computed and stands
where no chain is found).  Tests first (`tests/unit/test_tracker_moving_start.py`, 4 failing, then 5 passing): a synthetic trace with
two fixed-range spurs below it gives a floor under 0.6 MHz by default and 1.02 MHz with the switch; a trace that rises is found; an
ionogram without echo keeps the floor prior; the default named gives the same traces.  **Bit for bit with the default:**
`wp6_campaign` on the smoke, mid-day-maximum and high-night profiles, two seeds, clutter on and off, gives levels, samples and
exponential files identical to master (only `run_s` and `wall_s` differ).  125 tracker and scaled-F2 tests pass.  Built in the tracker, the switch
reproduces the exploratory run exactly.
## F4 closed: the exit lines on the pinned study (23 December 2026)

Andrew chose "Redefine f_N line, then close" on 23 December 2026: score the start against TOPIST's first O sample and not its
f_N, keep the other lines, test `trace_end` for the stop lines, and close F4 with every switch off by default.

**The f_N line, redefined (Andrew, 23 December 2026).**  The line was "f_N within 10 % of TOPIST's in at least 60 % of passes".
It is now **the tracker's lowest O frequency (its start) within 10 % of TOPIST's first O sample, in at least 60 % of
passes.**  The reason: TOPIST's first O sample is a median 1.33 times its f_N (quartiles 1.22 and 1.45), so no start taken
from the trace can be within 10 % of f_N, and the resonance lines are too dense to read it from them (above).  The old line
is still computed and reported (`fn_old`).  The other four lines stand as approved on 22 December: at least 50 % of TOPIST's O
samples found within one 15 km cell at the median pass, at least 25 % at the lower quartile pass, at most 20 % of tracked O
samples above TOPIST's top O frequency (median pass), and the cusp foF2 within 15 % of TOPIST's in at least 60 % of the
passes that have a fit.

**The study.**  `tss study wp6_f4_stage_b` (`src/tss/studies/wp6_f4_stage_b.py`) tracks the 46 passes of
`wp6_scaled_f2` that have an OS2 ionogram under eight settings (rows) and scores each on the five lines.  Pinned in
`data/reference/wp6_f4_stage_b` (strict, commit `6d66f1e`, clean tree; 368 runs, 1.3 min on 18 workers).  The scoring is that
of `scripts/wp6_f4_diagnose.py`, including the lookup fix (`nearest_line`: the scan line nearest to TOPIST's frequency, not the
one above).  The rows reproduce the exploratory numbers of the sections above to the digit.  `trace_end` is not in master at
the time of writing; the branch was cut from master with `claude/trace-end-default` (PR 96) merged in, where `trace_end` is
on by default and `ISIS_SETTINGS` keeps it off.  The `trace_end` rows set it on (`trace_end_max_cut` 0.15,
`trace_end_run` 1, the SCI-01 thread's setting); every other row has it off, as in the adapter.

| Row | found, median (50 %) | found, lower quartile (25 %) | O above top (20 %) | start within 10 % (60 %) | foF2 within 15 % (60 %) | none found | f_N, old line |
|---|---|---|---|---|---|---|---|
| as built | 21.5 % | 0.0 % | 83.5 % | 30.4 % | 7.3 % (3 of 41) | 16 of 46 | 2.2 % |
| `xo_order` | 15.3 % | 0.0 % | 86.6 % | 28.3 % | 7.5 % | 13 | 2.2 % |
| `streak_bridge` | 26.6 % | 1.9 % | 74.0 % | 4.3 % | 7.3 % | 10 | 2.2 % |
| `moving_trace` | 22.6 % | 0.0 % | 83.6 % | 32.6 % | 7.5 % | 17 | 4.3 % |
| `xo_order` + `streak_bridge` | 29.2 % | 1.9 % | 70.6 % | 4.3 % | 7.3 % | 10 | 2.2 % |
| the three start and order switches | 36.2 % | 1.9 % | 75.0 % | 19.6 % | 7.3 % | 11 | 8.7 % |
| `trace_end` alone | 21.5 % | 0.0 % | 80.7 % | 30.4 % | 7.9 % | 16 | 2.2 % |
| the three switches and `trace_end` | 36.2 % | 1.9 % | 70.6 % | 19.6 % | 10.3 % (4 of 39) | 11 | 8.7 % |

**Result: no row meets any of the five lines (0 of 5 in all eight rows).**  The best median found share is 36.2 % (50 % needed),
the best lower quartile 1.9 % (25 %), the lowest tracked-O-above-top share 70.6 % (20 %), the best start 32.6 % (60 %), the
best foF2 10.3 % (60 %).  These are optimistic: the switches were designed on these 46 passes and nothing was held out.

**What the start line shows.**  As built the tracker's first O sample is a median 1.11 times TOPIST's first (quartiles 1.01
and 1.27): it starts a little late, and 30.4 % of passes are within 10 %.  `streak_bridge` lets the path run through the
ringing columns, and then it starts at the first column (0.50 to 0.56 MHz) in 44 of 46 passes, at 0.35 times TOPIST's first
O (quartiles 0.29 and 0.40), so the start line falls to 4.3 % while the found share rises.  With the moving-trace prior
the start is at the first column in 27 of 46 and the median ratio is 0.46.  The bridge and the late start trade one error
for the other; neither reaches TOPIST's start.

**`trace_end`.**  It lowers the above-top share by 3 to 4 points (83.5 to 80.7 %, 75.0 to 70.6 %) and the median cusp foF2
ratio from about 2.3 to 2.1, removes the cusp fit from 2 or 3 passes, and leaves the found share and the start unchanged, as
a stop rule should.  It does not bring either line near.

**Status.**  F4 closes here as a **documented limit, not a pass**.  The tracker through the ISIS-2 adapter does not follow
TOPIST's hand scaling to the exit lines on these passes, with or without the four switches.  Every switch stays off by
default (`xo_order="o_beyond"`, `streak_bridge=False`, `fn_prior="trace_floor"`, `trace_end` off in `ISIS_SETTINGS`), so no
pinned result changes.  The study is the record: rerun `tss study wp6_f4_stage_b` into a new folder to compare.  Open, and
not part of this close: the incoherent-scatter-radar coincidence search of the SCI-01 thread may later give a truth
independent of TOPIST to score the trace against.

## `trace_end`: cutting the O trace before the cusp fit (on by default, 22 December 2026)

The cusp fit reads foF2 from the top of the O trace, and it can only read above the highest sample.  A sample tracked past
the O penetration frequency therefore lifts the estimate.  With `trace_end` the O trace ends at the first track-only
sample at or above the fraction `trace_end_from` (0.5) of its frequency span, and the cut is made before the cusp fit and
the inversion.  A cut that would remove more than `trace_end_max_cut` (0.15) of the trace is not made.  `trace_end_run`
(1) asks for that many track-only samples in a row.  `stop_at_loss` differs in that it needs an unbroken tail and acts
after the cusp fit.  Andrew turned it on by default on 22 December 2026.  Every preset but `current` keeps it off, and
`trace_end: false` gives the tracker of 15 December.

**How it was chosen (exploratory, not citable).**  The first form, with no limit on the cut, was chosen on 182
ground-anchored ISIS-1 runs.  It failed with the clutter off, where it raised the NmF2 error from 16 to 32 %.  The limit
was then chosen on 200 records of passes used for nothing before, and judged on 400 further records under a rule written
first.  Median absolute errors against the scene truth, peak fit on 8 points, off to on:

| Set | Clutter | hmF2 (km) | NmF2 (%) |
|---|---|---|---|
| ISIS-1 test (392, 400 runs) | on | 63.1 to 54.5 | 19.2 to 16.7 |
| ISIS-1 test | off | 37.1 to 32.7 | 11.9 to 11.9 |
| Chapman (30 runs) | on | 4.7 to 4.7 | 1.1 to 1.1 |
| Chapman | off | 4.3 to 3.5 | 2.4 to 2.0 |

The SCI-05 and SCI-07 profile scores did not get worse in any cell (same records), with 1 to 3 % fewer retrieved levels.

**Off for ISIS-2.**  The ISIS-2 adapter (`ISIS_SETTINGS`) keeps `trace_end` off.  On the 46 TOPIST passes the cut changed
little: tracked O above TOPIST's top 83.5 to 80.7 % (median pass), cusp foF2 over TOPIST's 2.33 to 2.07, the found share
unchanged, and 3 fewer cusp fits.  On the synthetic ionogram of `tests/unit/test_tracker_xo_order.py`, where the true
trace is known, it removes correct O trace: the share of O found above 2.4 MHz falls from 0.87 to 0.63, and from 0.93 to
0.65 with `xo_order="predicted"`.  The F4 numbers above therefore still describe the adapter.

**Pinned results are not rerun.**  Every result pinned before 22 December 2026 was made with the cut off, as were the
installed range sigma and bias tables (`data/reference/README.md`).

## Peak stop: ending the O trace where the echo is lost (23 December 2026, prototype, off by default)

The radar test (Dissertation, `Plans/retrieval_test_datasets_2026-12-21.md`) showed that with the three F4 switches on
the O path often runs past foF2.  Above TOPIST's foF2 the path has no O echo to follow, and its detector SNR falls from
tens of dB to near the noise.  `peak_stop` is a candidate switch that cuts the O trace there.

**Design and test, written before any candidate was scored.**

- Ionograms: the 46 ISIS-2 ionograms of `wp6_f4_stage_b`, split by date.  The sorted dates are taken alternately, which
  gives 24 ionograms (19 dates) for design and 22 (18 dates) held out.  None is in the radar set.
- Rule: walking up in frequency, once `peak_stop_warm` = 8 samples at or above T dB have been seen, the trace is cut at
  the first run of k samples under T.
- Candidates: T of 10, 12, 15 and 20 dB, and k of 1, 2, 3, 4 and 6.  The tracker runs with `fn_prior="moving_trace"`,
  `streak_bridge=True`, `xo_order="predicted"` and `ground_min_frac_hsat=9.0`.
- Choice on the design set: the most ionograms with a cusp foF2 within 15 % of TOPIST's.  Ties go to the most ionograms
  whose highest kept frequency is at most 1.05 times TOPIST's foF2.  The median share of TOPIST O samples found may not
  fall by more than 2 points against no stop.
- Pass rule on the held-out set, against no stop: more ionograms end at or below 1.05 times foF2, no fewer have the cusp
  foF2 within 15 %, and the median found share falls by no more than 2 points.
- The radar ionograms are then scored once, under the rule committed for that test, whether or not the held-out rule is
  met.

TOPIST is a hand scaling and not truth.  The pattern that suggested the rule was seen on the design set only.

**Result (exploratory, not to be cited).**  The first rule form, the first run of k samples under T, was tried on the design
set and dropped: the path has weak stretches low in the trace, and the median share of TOPIST samples found fell to
between 0 and 0.23.  It was replaced, before the held-out set was touched, by the best-run rule now in
:func:`peak_stop`: +1 for a strong sample, minus `peak_stop_penalty` for any other, cut after the contiguous stretch with
the largest total.  The candidates became T of 10, 12, 15, 20 and 25 dB and a penalty of 0.25, 0.5, 1, 2 and 4, under
the same choice rule, which gave T = 10 dB and a penalty of 2.  Some settings that lose more trace scored better on
foF2 (25 dB, penalty 2: 12 ionograms, median found 0.42).

| Set | Ionograms | Cusp foF2 within 15 % | Ends at or below 1.05 foF2 | Median found |
|---|---|---|---|---|
| Design, no stop to stop | 24 | 1 to 9 | 0 to 12 | 0.500 to 0.497 |
| Held out, no stop to stop | 22 | 2 to 7 | 1 to 8 | 0.124 to 0.124 |

The held-out pass rule is met.  The radar scores are in the Dissertation note; the stop improves NmF2 and the number of
estimates there, and does not bring the chain to 20 km in hmF2 or 15 % in NmF2.  The switch stays off.

## The radar echo census (23 December 2026)

`tss study isr_echo_census` asks what the 170 radar-coincident ISIS ionograms can test and how far the tracker (the F4
switches and the peak stop on) follows the echo in them.  The end of each visible echo was read by eye by one reader
(`config/studies/isr_echo_census_cases.csv`), so the study is `partial`.  Pinned in `data/reference/isr_echo_census`
(strict at 41a96b3):

* The echo reaches 0.85 of the radar's foF2 on 63; it ends lower on 35, none is visible on 38, the recorded sweep stops
  short on 15 and 19 files have no frequency values.
* On the 106 with an echo, the tracked end is within 15 % of the visible end on 76, and the median share of tracked
  samples on coherent echo is 0.89.
* A foF2 is given on 41 of the 45 ionograms that have data and no visible echo.  The tracker has no "no trace" test.

Neither measure says which branch was followed or how much echo was missed.  Against NASA's scaled O samples the found
share is far lower (see "Peak stop" above).  `tss figure isr_echo_census` and `tss figure isr_echo_examples` draw it.

## O and X: sorting the jumps, the pair switch and a switching cost (23 December 2026, branch `claude/project-thread-5rlomw`)

Many tracked O paths jump between reflection traces.  Andrew asked for three steps, tested one at a time: sort the jumps, track
the O and X traces as a pair, make switching costly.  Every switch is off by default, so no cited number changes.  Design on the 46
ISIS-2 passes with a TOPIST profile (TOPIST scaled an O and an X trace by hand; it is a reading, not truth); the 170 radar-coincident
ionograms were scored once per step and not tuned on.  The radar echo ends were read by eye by the Claude in the thread "Find
recorded datasets to test retrieval", not by Andrew.

**Step 1, the sort** (`tss.l3_signal.ox_jumps`, study `ox_jump_sort`, `partial`).  A jump is a step of the O path of more than 45 km
and more than three times the local median step.  Each is labelled `ox` (the jump lands on a second echo and the two traces fit one
density profile and the onboard field), `multiple` (range ratio about 2 or 0.5), `two_echoes` (lands on a second echo, the test does
not decide), `other_echo` (a coherent run that is neither O/X nor a multiple, such as an oblique or ducted path), `clutter`, or
`untested`.  On the 46 passes there are 402 jumps inside the echo: ox 79, multiple 8, two_echoes 71, other_echo 68, clutter 176.
Against TOPIST, 37 jumps go from one of its traces to the other; the sort calls 16 of them `ox`, 18 `two_echoes`, 3 `other_echo`.
The tracked O path lies on TOPIST's X trace for 25 % of TOPIST's O samples (22 of 46 passes over 20 %), and the found share is 0.33
(median 0.36), so an O/X fix has up to about 25 points to gain.  On the radar set the O echo can be identified on only 20 of 151
ionograms (19 more files have no frequency values); there the path is on the other echo for 37 % of the columns (13 over 20 %).
The one-profile test is not always decisive: TOPIST's own O trace predicts its X trace to 5 to 30 km on about half the passes and
misses by 100 to 470 km on the rest.

**Step 2, the pair** (`ox_pair`, `tss.l3_signal.ox_pair`).  One density profile fixes both traces, so each O path predicts where
X must be.  The echoes of the ionogram are joined into two curves by continuity; the nearer 250 km is dropped, the candidate O
curve is smoothed (running median of 25 columns), the other curve is predicted from it, and the reading with the smaller residual
wins when it is within 200 km and at most half the other's.  Otherwise the tracker's paths stand and the ionogram is flagged
`info["ox_ambiguous"]` (O and X cannot be told apart).  Start and end frequencies were tried as a vote for the single-trace case
and were worse than no decision, so they are not used.

| 46 ISIS-2 passes | base | `ox_pair` |
|---|---|---|
| found share, mean / median / lower quartile | 0.330 / 0.362 / 0.019 | 0.394 / 0.464 / 0.074 |
| tracked O on TOPIST's X, mean | 0.253 | 0.159 |
| passes decided / left undecided | | 14 / 32 |

On the 14 decided passes the gains are large (pass 19 from 0 to 0.65, pass 20 from 0.13 to 0.81, pass 26 from 0.04 to 0.49); four
lose a little (passes 7, 24, 27, 32).  The median 0.464 is still under the F4 exit line of 0.50.  The figure
`docs/figures/ox_pair_before_after.png` shows four passes before and after.  On the radar set (`ox_step2/both`) the
estimated share of the tracked path on the other echo, over the 21 ionograms where the test decides, goes from a median 0.42
(mean 0.37) to 0.25 (0.28); there is no radar truth of the O trace, so this is the only radar measure.

**Step 3, a switching cost** (`ox_switch_cost`, `ox_switch_cells`).  A rise of more than `ox_switch_cells` cells (3 = 45 km) costs
`ox_switch_cost`, unless the path skips a column there (a real gap in the echo, or a ringing column under `streak_bridge`).
It did not help: costs of 10 to 100 on the 46 passes lowered the found share from 0.330 to 0.325 to 0.318, with `ox_pair` from
0.394 to 0.364; hops of 6 and 10 cells changed nothing.  The O path stays on the X trace through steps of under 45 km, so the
mistake is not a hop the search makes but a ridge it follows for a stretch.  The switch stays off; the flag above is the part of
step 3 that is useful.

What would help next: a pass-level decision from more than one ionogram, and a better test than one profile where TOPIST's own
two traces disagree (the half that miss by 100 km or more).

### Pass-level decision: one answer for a run of ionograms (23 December 2026, branch `claude/ox-pass-level`, off by default)

`tss.l3_signal.ox_pass` pools the one-profile tests of the ionograms of a run (consecutive, no more than 60 s apart, same
satellite) and uses the pooled answer for every member (`ox_pair_force`).  The rule is the single-ionogram rule applied to the
weighted medians of the residuals, so it adds no threshold: the reading within 200 km and at most half the other's wins.  An
ionogram that decided against the run, or did not decide, is tracked again with the run's answer; when the run does not decide,
every ionogram keeps its own result.  A function (`track_runs`), not a tracker switch: the tracker sees one ionogram at a time.

**What the 0.33 to 0.39 gain above rests on.**  It was measured on the same 46 ISIS-2 passes that the design used (the ratio of
0.5, the 200 km, the smoothing and the 250 km cut were chosen on them), so it is an optimistic figure.  No other TOPIST-scaled
pass can score it: only these 46 of the 160 TOPIST passes have an OS2 ionogram on this machine, and none was held out.  The radar
set has no scaled O trace.  The radar measure of the share of the path on the other echo uses the same one-profile test that
`ox_pair` uses to choose, so it is not independent of the choice; read it as a check that the stage moves the path, not as an accuracy.

**Checks that can be made** (`scripts/ox_pass_runs.py`, run folder `ox_pass`; no `data/reference` touched; the radar run was made
once, after the method was fixed on the TOPIST pairs and the rule above, with nothing tuned on it):

* *The assumption holds where it can be seen.*  The 170 radar ionograms form 29 runs (sizes 1 to 13, mostly 14 to 22 s apart).  In
  the 19 runs that have an ionogram that decides for itself, no two deciding ionograms disagree (nearer echo is O, or farther is O).
* *Coverage.*  32 ionograms decide alone; the pooled test decides 6 of the 29 runs and settles 18 ionograms that could not decide
  alone.  The 23 ionograms that decided alone in runs the pooled test does not decide keep their own result.
* *Leave one out* is weak: the others of a run decide in only 3 cases (3 agree).
* *Against truth.*  Five pairs of TOPIST ionograms are 4 to 8 minutes apart.  The pooled test decides one pair, and forcing the
  second ionogram of it changes its found share from 0.00 to 0.00, so there is nothing to see.
* *The radar measure* (share of the tracked path on the other echo, over the 22 ionograms where the test says which is O): median
  0.23, mean 0.28, 12 over 20 %, against 0.25, 0.28 and 12 for `ox_pair` alone (21 identified) and 0.42, 0.37 and 13 with no pair stage.

Reading: the run assumption looks right, and pooling extends the decision to 18 more ionograms, but nothing on this machine can show
whether those decisions are correct, or that the found share improves.  Turning it on is not supported by evidence yet.  What would
settle it is a second TOPIST sample with images and several consecutive ionograms from one pass, which the machine does not have.

### Held-out test of `ox_pair` and the pass-level decision (23 December 2026, branch `claude/ox-pass-level`)

A second TOPIST sample, fetched on Andrew's yes (23 December), for passes that neither method was designed on.  Chosen from the
SPDF listing by position before any file was read (`scripts/fetch_topist_sample.py candidates2`): per station-year, 8 runs of 5
consecutive listing entries (22 s apart at Ottawa), with the run starts half a step from the first sample and no file in common with
it.  160 TOPIST files (1.4 MB) in `data/external/spdf_topist/files_b`, and 100 ionograms (20.7 MB, the runs with at least one usable
pass) in `os2_b`; the first sample's folders were not touched.  49 files pass the quality filter of the first sample (`min_quality=2`)
and have an ionogram; two more could not be read (a fixed-width field runs together in the file).  Scoring: `scripts/ox_heldout.py`,
census tracker settings, no setting chosen on this sample; results in `runs/ox_heldout`.

| held-out, 49 passes | found mean / median | on X mean / median |
|---|---|---|
| `ox_pair` off | 0.362 / 0.432 | 0.200 / 0.097 |
| `ox_pair` on | 0.343 / 0.429 | 0.179 / 0.053 |
| pooled over each run (`ox_pass`) | 0.346 / 0.429 | 0.176 / 0.049 |

![Per-pass share found with ox_pair off and on, design set and held-out sample](figures/ox_pair_heldout.png)

* **The gain does not hold.**  The found share falls by 0.019 on average (bootstrap 95 % interval -0.043 to +0.003): 2 passes
  better by more than 0.02, 8 worse, 39 unchanged.  On the design set the same switch gave +0.064.  The design gain came from a few
  passes where the tracker sat on the X trace for most of the pass (found 0.00 to 0.13, rising to 0.5 to 0.8); the new sample has
  almost none of those, and the passes the test does decide are ones the tracker already did well on (found 0.48 before, 0.42 after).
* **The O/X decision itself is right.**  When the one-profile test decides, it names the same nearer echo as TOPIST's own O trace in
  10 of 11 held-out ionograms and 12 of 13 on the design set.  So the loss is not a wrong choice of O: it is what rebuilding the path
  does to a path that was already right (the curve smoothing and the 250 km cut move samples off TOPIST's O by more than a cell).
* **Pooling over a run adds nothing measurable.**  It decides 3 more passes (17 against 14) and changes the found share by +0.003 over
  `ox_pair` alone, 0.000 to +0.008.  The runs here have 1 to 5 ionograms; 16 runs hold two or more scored passes.
* **Verdict.**  `ox_pair` and `ox_pass` stay off.  The design-set gain of 0.33 to 0.39 was optimistic and is not to be cited; the
  honest figure on passes outside the design is no gain (-0.02).  What survives is the diagnosis (the O path is on TOPIST's X trace
  for 20 to 25 % of samples, and the one-profile test can name the O echo on about a quarter of ionograms, correctly about 90 %) and
  the ambiguity flag.  A version that keeps the tracker's path and only swaps it for the X-side path when the test decides *and* the
  tracked path is on the other echo would not lose the passes that were already right; it has not been tried and would be a design
  change to test on this sample first, then on a third.

### The narrower form of `ox_pair` (`ox_pair_swap`, 23 December 2026, branch `claude/ox-pair-swap`, off by default)

Built after the held-out result above.  With `ox_pair_swap` the tracker's paths are kept except in the columns where the tracked O
sample is on the echo of the curve that the decision calls X (within 2 cells) and the O curve has an echo in that column; there the
O path moves to the O curve and the X path takes the echo that the O path left.  A pass the tracker had right is not rebuilt.

**Not held out.**  The idea came from looking at the 49 passes of the second sample, so scores on them are design scores for this
form; the 46 of the first sample are design scores too.  No pass has been scored that this form was not designed on, and no third sample
was fetched.  Same scorer as above (`scripts/ox_heldout.py --sample a|b`), census tracker settings, nothing tuned.

| found share, mean / median | 46 passes (sample a) | 49 passes (sample b) |
|---|---|---|
| `ox_pair` off | 0.330 / 0.362 | 0.362 / 0.432 |
| `ox_pair` (replace) | 0.394 / 0.464 | 0.343 / 0.429 |
| `ox_pair` + `ox_pair_swap` | 0.398 / 0.464 | 0.355 / 0.487 |
| swap, pooled over each run | 0.398 / 0.464 | 0.360 / 0.487 |
| swap only where the tracked X is on the O curve too | 0.332 / 0.362 | 0.357 / 0.432 |

* Against `ox_pair` off the paired difference of the swap is +0.068 (interval 0.019 to 0.124; 9 passes better, 3 worse) on sample a and
  -0.006 (-0.024 to +0.012; 3 better, 6 worse) on sample b.  It loses less than the replacement (-0.019 on b) and keeps the sample-a
  gain, but on sample b it is no gain.  Pooling over a run adds +0.004 at most.
* Why it still loses on b: the share of TOPIST's O that sits on X falls (0.121 to 0.068 on the 14 passes it changes) but the share found
  does not rise, because on the passes the tracker had right (pass 1976270T154415: found 0.92) the curves from continuity put the
  tracker's right path on the "X curve" over 85 columns.  The decision is per pass; the curves are not right in every column where the two
  traces cross or fade.  The stricter form, which swaps only where the tracked X is on the O curve as well, fires on few columns (the
  tracker's X path is rarely the exchanged O) and changes nothing (+0.001 and -0.005).
* **Sample size to show a gain** (paired differences, 80 % power, 5 % level; spread of the per-pass difference 0.06 to 0.18, about 0.13
  pooled): a gain of 0.05 needs about 55 independent passes, a gain of 0.03 about 140.  Passes of one run (22 s apart) are not
  independent, so count runs: take one scored pass per run.  About 60 usable runs is 80 runs of 3 consecutive files (240 TOPIST files,
  about 2 MB, and about 150 ionograms, 30 MB, about 400 requests 2 s apart, 14 minutes).
* Verdict: the form stays off.  It is the better of the two on the evidence, but no gain has been shown on a pass it was not designed on.

**Where the lost samples go** (23 December 2026; counts of TOPIST O samples that the tracker had found with `ox_pair` off and no longer
found with it on, over the passes that lost more than 0.02: 8 of the second sample, 4 of the first; cell = 15 km).  An earlier
reading of the figure said that replacement moves the O onto TOPIST's X trace; the counts do not support that.

| lost samples | no tracked point | stray, more than 3 cells from TOPIST O and not on X | on TOPIST's X | 1 to 3 cells off |
|---|---|---|---|---|
| replace, 260 samples in 12 passes | 108 (42 %) | 64 (25 %) | 78 (30 %) | 10 (4 %) |
| swap, 148 samples in 9 passes | 13 (9 %) | 62 (42 %) | 64 (43 %) | 9 (6 %) |

The gaps come from the rule of the replacement that blanks a column where the chosen curve has no echo and the tracker's sample was on
the other curve; the swap does not blank, which is why its gaps nearly vanish.  The strays are the O path put on a nearer coherent echo:
in pass 1976270T154415 (found 0.92 off, 0.61 replace, 0.73 swap) 34 samples between 1.5 and 4.6 MHz lie a median 72 km (up to 400 km)
nearer than TOPIST's O and not on its X.  So, with the decision right in 10 of 11 ionograms, the loss is mostly the rebuild
(gaps and a wrong near echo), and about a third of it is the O still on X where the traces cross.

**The repair of the rebuild, and the X path** (24 December 2026, branch `claude/ox-pair-repair`, **not held out**: both TOPIST samples were
looked at while the pairing was built; 95 scored passes, 46 + 49, 8123 O and 17153 X samples of TOPIST; `scripts/ox_xo_score.py`,
`scripts/ox_xo_figure.py`, figure `docs/figures/ox_xo_score.png`).  Two more switches, both off and both written to the record only with
`ox_pair`: `ox_pair_keep` (a column the chosen curve does not reach keeps the search's sample instead of being blanked) and
`ox_pair_tracked` (the curves are built from the tracked O and X samples only, no coherent echo the search did not pick).

*Scores.*  Every TOPIST sample of a trace is put in one class by the tracked path of that trace: on the trace (within one 15 km cell), on
TOPIST's other trace, within three cells, stray, or no tracked sample at that frequency.  The X samples are split at the highest
frequency of TOPIST's O trace (the X trace continues above the O peak, and 60 % of TOPIST's X samples are there).  Shares are pooled over
all samples; the mean over passes of the found share is given for the paired comparison (difference from `ox_pair` off, bootstrap
interval over passes, passes counted better or worse at 0.02).

| path, TOPIST samples | off | replace | replace, `ox_pair_keep` | swap | `keep` + `ox_pair_tracked` |
|---|---|---|---|---|---|
| **O** found (pooled) | 0.400 | 0.419 | 0.430 | 0.434 | 0.393 |
| O: on TOPIST's X / no tracked sample / stray | 0.23 / 0.21 / 0.11 | 0.16 / 0.27 / 0.11 | 0.17 / 0.24 / 0.11 | 0.17 / 0.23 / 0.12 | 0.24 / 0.21 / 0.12 |
| O, paired change in found (95 passes) | | +0.021 (-0.006, +0.053; 11 better, 12 worse) | +0.028 (+0.001, +0.058; 12, 11) | +0.030 (+0.003, +0.060; 12, 9) | -0.005 (-0.012, +0.001; 2, 6) |
| **X** found, up to the O peak (pooled) | 0.178 | 0.333 | 0.324 | 0.234 | 0.173 |
| X: on TOPIST's O / no tracked sample / stray | 0.05 / 0.50 / 0.26 | 0.08 / 0.36 / 0.20 | 0.07 / 0.37 / 0.21 | 0.06 / 0.43 / 0.26 | 0.06 / 0.50 / 0.25 |
| X, paired change in found | | +0.122 (+0.071, +0.177; 24 better, 0 worse) | +0.115 (+0.067, +0.169; 24, 0) | +0.044 (+0.021, +0.072; 19, 2) | -0.004 (-0.012, +0.001; 2, 4) |
| **X** found, above the O peak (pooled) | 0.244 | 0.330 | 0.260 | 0.258 | 0.225 |
| tracked X on TOPIST's X, of those with a TOPIST X sample there | 0.326 | 0.479 | 0.474 | 0.377 | 0.319 |

By sample (paired change in the found share): O with `keep` is +0.066 (0.017, 0.123) on the first sample and -0.009 (-0.028, +0.011) on
the second; X with `keep` is +0.160 on the first and +0.071 (0.027, 0.123; 11 better, 0 worse) on the second.

* **`ox_pair_keep` is the part of the repair that works.**  Not blanking a column recovers some of what the replacement loses on the O
  path (no tracked sample 0.267 to 0.244; the pooled found share 0.419 to 0.430) and costs nothing on X.  On the second sample the O path
  is still not better than off (-0.009, interval including 0), as the swap is (-0.006).
* **`ox_pair_tracked` does not work.**  With the curves built from the tracked samples alone the pairing has almost nothing to move:
  the tracked X path is rarely on the echo that the tracked O path left (O on X is 0.235 of TOPIST's O samples, the same as with
  the pairing off at 0.232), so the O path stays on X.  The gain of the replacement comes from the coherent echoes the search did not
  pick, and so do its strays; the two cannot be separated this way.  Kept as a switch for the record, off.
* **The X path gains far more than the O path.**  The tracker's X found only 0.178 of TOPIST's X samples up to the O peak (0.115 on
  the first sample, 0.228 on the second), and 0.50 had no tracked sample; with `ox_pair` on it finds 0.33 and the passes
  that get worse are none of 91 (24 better, 67 within 0.02).  This holds on both samples.  Of the tracked X samples at a frequency
  where TOPIST has an X sample, 0.326 lie on it (0.479 with `ox_pair` on, 0.474 with `keep`), 0.075 on TOPIST's O, 0.38 stray.
* **Where the rest of the X path goes** (pairing off, shares of TOPIST's X samples): up to the O peak 0.178 found, 0.049 on TOPIST's O,
  0.017 within three cells, 0.255 stray and 0.501 with no tracked X sample.  Above the O peak the figures are 0.244, 0.0, 0.057, 0.208 and
  0.491.  With `keep` they are 0.324 / 0.075 / 0.022 / 0.208 / 0.371 and 0.260 / 0 / 0.067 / 0.225 / 0.447.
* **The tracked paths are far longer than TOPIST's** (pairing off, 95 passes): 25143 tracked O samples against 8123 TOPIST O samples,
  and 70 % of them have no TOPIST O sample at their frequency: 13037 above the top of TOPIST's O trace (5646 of them on TOPIST's X trace,
  7391 elsewhere) and 4503 below its first sample.  Of the 15428 tracked X samples above the O peak, 59 % are at a frequency where
  TOPIST has no X sample (9100 above the top of TOPIST's X trace, 1538 below its first sample).  The pairing does not change this
  (`keep`: 6910 + 5496 above for O, 10504 above for X).  Cutting the paths at the penetration edge is a separate switch (`trace_end`).
* **Verdict.**  The O path: no gain that holds on the second sample; both repairs stay off.  The X path: `ox_pair` with `ox_pair_keep`
  roughly doubles the share of TOPIST's X samples found and the share of tracked X samples on TOPIST's X goes from about 0.33 to 0.47, on
  both samples and on no pass worse.  That is the setting to try for a retrieval that uses X: `ox_pair=True, ox_pair_keep=True` on the
  census tracker.  About two thirds of TOPIST's X samples are still missed (0.37 no tracked sample, 0.21 stray, 0.07 on TOPIST's O).

**Handing the samples above the end of O to X** (24 December 2026, branch `claude/ox-handoff`, **not held out**, 95 passes; stacked on
`claude/ox-pair-repair`; `scripts/ox_handoff_study.py`).  Above the highest O frequency of TOPIST's scaling the tracked O path runs on
(25143 tracked O samples against 8123 TOPIST O samples; 13037 of them above TOPIST's top, 5646 of those on TOPIST's X trace).  The idea:
end the O path where O ends and name what follows X.  Nothing may use TOPIST's top; only what is in flight.

* **The ceiling, with the end of O given** (oracle: TOPIST's top frequency, only to find what the idea can reach): ending the O path
  there and giving every tracked O sample above it to X lifts the share of TOPIST's X samples above the top that are found from 0.244 to
  **0.696** (0.683 on top of `ox_pair_keep`), with the strays at 0.157 and no tracked sample falling from 0.49 to 0.05.  So the echo is
  already tracked, under the wrong name; what is missing is the end of O.
* **Rule 1, the end of the chosen O curve** (`ox_pair_handoff`, removed again): end the O path at the last column of the O curve that
  `ox_pair` chose, and give the later samples that lie on the X curve to X.  Scored on the three forms (replace, `keep`, swap), it
  changes nothing to the digit.  The reason: the curves are joined from the tracked samples, so the O curve runs on for as long as the
  tracked O path does (a single echo goes to the nearer curve), and its last column is the path's last column.
* **Rule 2, a scan for the end by profile** (`scan` in `scripts/ox_handoff_study.py`): for each cut in the upper part of the tracked O
  path, invert the samples below to a profile and predict the X trace; the cut where most of the samples above match the prediction
  (within 60 km, at least 8 and at least twice the mismatches) is the end, and the matching samples go to X.  It finds a cut in 67
  passes (71 on top of `keep`), and the cut is within 0.5 MHz of TOPIST's top in 15 of 67, more than 0.5 MHz below it in 14 (true O
  samples then go to X) and more than 0.5 MHz above it in 38.

| scored as before | off | `keep` | scan from off | scan from `keep` | oracle from `keep` |
|---|---|---|---|---|---|
| O found | 0.400 | 0.430 | 0.345 | 0.366 | 0.430 |
| X found, up to TOPIST's top O | 0.178 | 0.324 | 0.163 | 0.303 | 0.324 |
| X found, above TOPIST's top O | 0.244 | 0.260 | 0.290 | 0.309 | 0.683 |
| true O samples found with pairing off and then lost | | 248 of 3247 | 442 (13.6 %) | 736 (22.7 %) | 248 |
| of those, X sits on them | | 247 | 223 | 472 | 247 |

* **Verdict: the in-flight hand-over does not work.**  The scan lifts X above the top by 0.03 to 0.05 and costs 0.03 to 0.06 of the O
  samples (13.6 to 22.7 % of the true O samples that were found), and lowers X below the top.  The reason is the one of the closed F4
  limit: where O ends is the unsolved part (the tracked O is above TOPIST's top in 70 to 83 % of passes, `trace_end` moves that by 3
  to 4 points).  The oracle shows what finding it would be worth: the X path above O would be found for 0.68 of TOPIST's samples
  instead of 0.26.  A rule for the end of O that is right to within 0.5 MHz in most passes would pay for itself; none of the two tried
  does, and the in-flight cut must not be given more than the ionogram holds.
* Nothing is added to the tracker; `ox_pair_handoff` was removed after rule 1 showed no effect.

## No trace where there is no echo: `no_echo_reject` (23 December 2026, off by default)

The radar census found a foF2 on 41 of 45 ionograms that show no echo (peak stop and the F4 switches on).  The search
returns a path through any image, so the tracker needs a test of whether there is an echo under it.

**Rule.**  Walking up the O path in frequency, count the samples in a row with an SNR of at least 20 dB at a range
beyond 200 km.  If no run reaches 5, report no trace: both traces are rejected, no foF2 is fitted, and
`info["no_echo"]` is set.  `tss.l3_signal.tracker.longest_echo_run` reads the run, on the path as the search made it,
before any other cut.

**How it was chosen.**  The radar passes were split alternately into a design and a test half.  On the design half,
several statistics of the tracked path and of the image were compared, and the one that dropped the most ionograms
without an echo while dropping none with one was taken.  The test-half numbers of the leading candidates were on screen
before the switch was written, so the test half is not blind in the strict sense.  The thresholds were not moved.

`tss study isr_no_echo` (pinned in `data/reference/isr_no_echo`, strict at 74a3168; `partial`, since the echo labels
were read by eye by one reader):

| Tracker | Half | With an echo, rejected | Without an echo, rejected |
|---|---|---|---|
| F4 switches and peak stop | design | 0 of 64 | 24 of 27 |
| F4 switches and peak stop | test | 0 of 42 | 10 of 18 |
| F4 switches and peak stop | all | 0 of 106 | 34 of 45 |
| default | design | 25 of 64 | 24 of 27 |
| default | test | 21 of 42 | 18 of 18 |
| default | all | 46 of 106 | 42 of 45 |

![Longest strong run with and without a visible echo](figures/no_echo_reject.png)

* **Cost.**  With the F4 switches nothing with an echo is lost.  The catch is weaker on the test half than on the design
  half: many test ionograms without an echo have a longest run of exactly 5.
* **On the default tracker the switch rejects the trace, not the ionogram.**  It drops 46 ionograms that do have an
  echo, but the default path was at least half on that echo in only 5 of them (median share 0.11).  It should be read
  there as "this trace does not follow an echo".
* **Check on passes with a known echo** (exploratory, not pinned).  TOPIST scaled an O trace on 129 of 146 cached
  ISIS-2 passes, 83 of them not used by any earlier tracker design.  With the F4 switches the rule rejects none of the 129.
  On the default tracker it rejects 2, one with 70 % of TOPIST's O samples found and one with none.
* It has not been tried on FMCW scenes, whose SNR scale is not that of the film-digitised ionograms.


## Cleaning the scattered paths: what a clean-up could give (24 December 2026, branch `claude/path-cleanup`, nothing added to the tracker)

Andrew asked for the scattered tracked paths to be cleaned up, since they were thought to hold back the whole-ionogram checker and the use of X.  The
first step was to ask how much a perfect clean-up could give.  Exploratory, not strict, not citable; every score is "not held out".  The branch is
`claude/ox-handoff` with master merged, plus `scripts/path_cleanup_score.py`, `path_cleanup_figure.py` and `path_cleanup_proto.py`.  **No tracker
switch was added, because none of the in-flight rules tried helps on the whole radar set.**

**What the paths look like.**  `scripts/path_cleanup_score.py` tracks the 170 radar-coincident ionograms (126 give a layered estimate; the
census settings, `ox_pair` and `ox_pair_keep` as the `pair` variant, `f4` without) and compares the paths with the radar and, on the 28 that have
a TOPIST O trace of at least 40 samples, with TOPIST's traces (within 45 km).  `docs/figures/path_cleanup_examples.png` shows four of them.

* Against the radar, few O samples are above foF2: 2.7 % pooled (1.5 % above 1.1 foF2).  The scatter is not a path running on past
  penetration in these ionograms.  The tracked O path ends at a median 0.72 of the radar foF2 (quartiles 0.46 and 0.97).
* The census reading by eye splits the 170 into 64 with no visible echo, 43 whose echo ends below 0.85 of foF2 and 63 that reach it.  The layered
  hmF2 error (pass-free, per ionogram median) is 289, 227 and 95 km for the three (`pair`; 275, 218, 117 km for `f4`), so about two thirds of
  the ionograms in the 126 cannot give a peak whatever the path looks like.  The pairing helps in the 63 (117 to 95 km, 18 to 20 within 60 km).
  Any test of the checker on all 126 is dominated by cases with nothing to follow; it should be scored on the 63, and the no-echo ionograms
  rejected (`no_echo_reject`).
* On the 28, the tracked O samples (5343) lie 17 % on TOPIST's O, 5 % on its X, 35 % below the frequency where TOPIST starts, 18 % above the
  top of TOPIST's O but on TOPIST's X, 14 % above it and on neither, and 11 % inside its span but off both.  TOPIST starts at a median 1.33 f_N, and the trace below that appears
  in the image (figure), so "below the start" is not scatter.  The one-mode strays (the O column on X above the end of O) and the
  isolated samples are real but are a minority.  Most of the apparent scatter is a path that has jumped (6.7 % of the samples are over 150 km from
  a 21-sample running median; their SNR median is 12 dB against 29 dB for the rest).

**The ceiling** (`scripts/path_cleanup_proto.py`, 28 ionograms on 7 passes; the paths are cleaned offline, the cusp refitted as the tracker does,
the layered chain rerun with the peak fit on 8 points as in the X thread).  `oracle_all` removes every sample that is not within 45 km of
TOPIST's O or X trace.  It uses TOPIST's answer, so it says how much a perfect clean-up could give and is not an in-flight rule.  Pass median
absolute hmF2 error against radar (km); "better/worse" counts the ionograms moved by more than 5 km (paired).  The foF2 prior is the refitted cusp
of the tracker, TOPIST's foF2 or the radar's.

| Inversion | foF2 prior | no clean-up | `oracle_all` | better / worse |
|---|---|---|---|---|
| O only | tracker cusp | 73.0 | 94.9 | 14 / 9 |
| O only | TOPIST | 58.7 | 61.3 | 16 / 9 |
| O only | radar | 90.6 | 68.9 | 10 / 10 |
| O and X | tracker cusp | 67.5 (21 fits) | 82.8 | 12 / 8 |
| O and X | TOPIST | 85.7 | 47.6 | 17 / 7 |
| O and X | radar | 89.8 | 60.0 | 13 / 7 |

A perfect clean-up helps the O-only inversion on no consistent footing and the O and X inversion only when the foF2 prior is good (86 to 48 km with
TOPIST's foF2, 90 to 60 km with the radar's).  With the tracker's own cusp foF2 it does not help.  The best that cleaning can do on this set is about 30 to 40 km.
The X thread's TOPIST traces give 31 km only with TOPIST's own foF2 and its own profile, and `docs/whole-fit.md` shows the checker is already `inconsistent`
on 22 of 29 ionograms with TOPIST's own traces, so a clean path is not what the checker lacks.

**In-flight rules tried** (offline on the saved `pair` paths, O+X inversion, 28 ionograms): a spike filter (running median of 21 samples, 150 km),
dropping samples under 10 dB, dropping runs shorter than 10 columns, and dropping X samples more than `x` km from the X range that the O path
predicts (`x_pred_km` of the tracker).  None changes the O column's result.  The last, at 30 to 50 km, helps the X column: 86 to 63 to 67 km with
TOPIST's foF2 (8 better, 3 worse), and is mixed with the tracker's cusp (8 better, 3 worse, but the pass median rises).  On all 126 radar
ionograms it is neutral (50 km: 28 better, 31 worse; 30 km: 31 and 33), so it is **not** built into the tracker.  The rules together raise the share of
kept samples that lie on a TOPIST trace from 0.66 to 0.73 (O) and 0.62 to 0.73 (X), against 1.00 for the oracle.

**What this says.**  Cleaning the paths is not what holds back the radar peak, the checker or the use of X.  What does: the ionograms with no
echo or an echo that ends early (two thirds of the 126), the foF2 prior, and the peak model and inversion (docs/whole-fit.md).  An in-flight clean-up
would have to reach the oracle's precision to give the 30 to 40 km, and the rules above go about a fifth of the way.
The test set for the checker should be the 63 ionograms whose echo reaches 0.85 foF2.

Reproduce: `python scripts/path_cleanup_score.py --out <dir> --variant f4 pair` (2.5 minutes on 6 workers), then
`python scripts/path_cleanup_proto.py <dir> --variant pair --rules none xpred:50 oracle_all --set topist --n-fit 8 [--use-x] --fo cusp|topist|radar`;
`python scripts/path_cleanup_figure.py <dir> --variant pair --files <os2 names> --out <png>` draws the overlays.
Inputs are the PC copies of the SCI-01 thread (`mcp_code_executor\storage`), not in git.
