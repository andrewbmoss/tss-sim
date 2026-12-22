# Route two at signal level: design note (WP5 P6.0)

Written 12 December 2026, before any P6 run; the section "As built" was added with the P6a code.  It follows
`Plans/WP5_finish_plan.md` section 4 and reads the I1 to I8 contract of `Plans/WP5P6_WP6_interface.md`
(Dissertation) against the code on master at a05ac4d.

## What is simulated

Two passes of one ground track go through the full chain (L0 to L4, analytic L1, A1 sweep, clutter on) with
independent noise, a time `dt` apart.  The truth of the second pass is the first one's moved by
`l0/translated` (`l0_ionosphere/translated.py`).  Heights are differenced at matched plasma frequencies.

| Item | Proposed values |
|---|---|
| Profiles | the six of `wp4_campaign` |
| Interval `dt` | 1, 2, 4.4 and 8.7 min |
| Starting value | the true one, and the tracker's |
| Seeds | 30 |
| Truth cases for the second pass | (a) a rigid shift `w dt`, `w` = 25 m/s; (b) a ramp of 1 and 3 degrees with a pairing offset along track of 0, 16 and 32 km; (c) a layer 10 % thicker |

**What a tilt is here.**  The analytic L1 tier sounds at vertical incidence with one ionosphere state per sweep.
Two passes over the same point of a ramp that does not move see the same height.  A tilt therefore enters in two
ways only: through the truth height at the sub-satellite point, and through the offset between the two passes, which
a ramp turns into a height difference `dx tan(tilt)`.  There is no off-vertical echo, and the 32 km the spacecraft
covers during one 4.26 s sweep is not averaged.  The tilt itself comes from the route-one rate with the
parameter-level estimator (`l3_signal/novel/second_look_estimator.py`), not from these ionograms.

## Paired quantities

* `z(f_N)` of each pass from `height_at_plasma_frequency_m`, at 25 plasma frequencies both profiles cover.
* `w = (z2 - z1) / dt` at each, with `sigma_w = sqrt(sigma_z1^2 + sigma_z2^2) / dt` from `alt_sigma_m`.
* The tilt at each pass from equation (1) of the estimator.

## Error terms

| Term | How it enters | Where it is measured |
|---|---|---|
| Range noise | independent between passes | `alt_cov_m2`, range part |
| Starting plasma frequency | per pass, taken as independent (measured correlation 0.06 to -0.18, `wp6_f0`) | `alt_cov_m2`, f0 part; the tail is reported |
| Common-mode bias | assumed to cancel (I5) | a noise-free pair: retrieved difference less `w dt` |
| Pairing offset | `dx tan(tilt) / dt` | case (b) |
| Non-rigid motion | the difference depends on `f_N` | case (c) |
| Ephemeris radial error | `dr / dt` | by formula, not simulated |
| Residual Doppler bias (P5) | in the WP6 bias budget when `ionogram_doppler` is on; per pass | not in `sigma_z` |

## Exit

* `sigma_w` equals `sqrt(2) sigma_z / dt` within 20 % with the Monte Carlo `sigma_z`, or the difference is explained.
* The differential bias of the noise-free pair is reported for the I5 terms.
* The tail is reported beside the median.
* The tilt from each pass is within 20 % of the parameter-level 0.08 degrees per pass, or the difference is explained.
* The pairing offset is reported as an error term.

## As built (P6a, study `wp5_route_two`)

The one-seed trial showed three faults in the first version, fixed before the full run.

* **Matched frequencies.**  25 plasma frequencies from a tenth to nine tenths of the way between the one at the
  spacecraft and foF2.  A fixed factor of the value at the spacecraft left no span in the equatorial evening, where
  the spacecraft is 80 km above a peak of 180 km scale height.
* **Change of virtual range.**  Under a spacecraft inside the plasma a rise `d` shortens `P'` by `d / mu_sat`, with
  `mu_sat` from 0.6 to 1 at the sounding frequencies that echo.  Each column is multiplied by `mu_sat` (field-free,
  true plasma frequency) before the estimator.  Without this the tilt was biased by 0.1 to 0.4 degrees.
* **Noise-free pair.**  Inverted from the true starting value only.  The tracker takes its detection floor from the
  noise, so without noise its starting value is not defined; the median over the seeds stands in for it.

Also as built:

* Every case drifts at 25 m/s; the ramp and the thick layer are added to that.
* The ramp's echoes close at `v_h sin(tilt)` in both passes, with the L2 Doppler impairment on, so that its range
  bias is in the ionograms and its cancellation is tested rather than assumed.
* The ramp with 16 km offset and the shift and thick cases run at all four intervals; the ramps with 0 and 32 km
  run at 2 min only.  That is 23 passes per profile and seed, 4,140 for 30 seeds, and 138 noise-free.

## The contract, read in the code

All of it is filled only with the uncertainty switch on (`with_uncertainty`), and a `no_trace` profile is returned
without it.

| # | Code | Reading |
|---|---|---|
| I1 | `DensityProfile.alt_cov_m2` | As written: dense, range and starting value.  The field term of the covariance is zero by default; the field-model error is carried as a bias |
| I2, I2b | `alt_sigma_m`, `flags["alt_sigma_total_m"]` | As written.  The total needs `bias=True` |
| I3 | `ne_sigma` | As written; at the spacecraft point it is `2 Ne sigma_f0 / f0` |
| I4 | `flags["bias_budget_m"]` | As written, with three more terms than the note: `trace_quality`, `first_lamina`, `field_model` (the last two behind switches).  By level in `bias_budget_levels_m`.  The lateral-deviation term `lateral_gradient` (WP6 P4, `docs/error-budget.md`) is behind `uncertainty.lateral_offset`, off by default |
| I5 | `flags["bias_common_mode"]` | `leading_edge`, `dispersion_smear`, `lamina_law`, `field_model`, as written |
| I6 | `height_at_plasma_frequency_m(profile, f_hz)` | As written.  The covariance form is `height_covariance_at_plasma_frequencies_m` |
| I7 | `covariance_terms(profile, ionogram, platform=...)` | As written: `range`, `f0`, `field`, summing to I1 |
| I8 | `flags["geometry"]` | `epoch`, `lat_deg`, `lon_deg`, `spacecraft_alt_m`, `height_reference`.  **`epoch` is the platform state's, not the sweep centre's**: with one state per sweep the two passes are paired on the same rule, so it cancels, but it is 2 s from the centre |

No item of the contract needs a code change for P6a.

## The trade study's decisions

| # | Settled as |
|---|---|
| R1 | Same ground track at 1 to 2 min as the baseline, with MIS-10's 4.4 to 10 min as the second case (approved with the finishing plan) |
| R2 | S2 (extended layers) then S3 (compact facets) (approved with the finishing plan) |
| R3 | The two candidate MIS-10 changes wait for G4 |
| R4 | Crossing tracks inside the plasma stay out unless route one is reopened at G3 |

## Run size

The one-seed trial (276 passes, 18 workers, 12 December) took 3.3 min, 12.4 s per pass.  The full set, 4,278
passes, took 77 min (19.4 s per pass; the trial underestimated it).

## Results (P6a)

`data/reference/wp5_route_two`, strict at 7cfd9bc, 12 December 2026: six Chapman profiles, 30 seeds, 4,278 passes,
none failed.  Figure: `tss figure wp5_route_two`.

The rigid shift, 25 m/s, with the true starting value unless said (m/s where not marked):

| Interval (min) | scatter (std) | robust | std over formula | median error, true / tracker start | 95 % of errors | noise-free differential, median (m) | tilt std (deg) |
|---|---|---|---|---|---|---|---|
| 1.0 | 14.8 | 11.1 | 0.96 | -1.6 / -10.9 | 65 | 169 | 0.12 |
| 2.0 | 8.8 | 6.1 | 0.98 | 0.1 / -8.1 | 44 | 131 | 0.09 |
| 4.4 | 4.5 | 2.8 | 1.18 | 0.7 / 3.0 | 23 | 97 | 0.13 |
| 8.7 | 1.5 | 1.1 | 0.83 | -0.2 / -0.9 | 7.0 | 134 | 0.08 |

### Against the exit

* **The formula: met.**  The standard deviation of the drift is 0.81 to 1.18 times `sqrt(2) sigma_z / dt` with the
  Monte Carlo `sigma_z` for every case with the true start.  With the tracker's start one case is outside the 20 %
  (1.37: ramp of 3 degrees, 16 km, 4.4 min).  The robust measure spreads wider, to 1.42.
* **The delivered sigma does not predict it.**  From `alt_sigma_m` of the two passes the scatter is 1.7 to 2.6 times
  the delivered value with the true start (too small), and 0.5 to 0.7 times with the tracker's (too large).
* **Differential bias** of the noise-free pair: median magnitude 57 to 229 m over the cases; a few levels are far
  out (the largest 26 km, thick layer at 4.4 min), which pulls the mean of that case to 1.4 km.
* **Tail.**  For the shift the 99th percentile is 114, 60, 43 and 16 m/s at the four intervals.  The thick layer is
  worse at short intervals (234 m/s at 1 min, 372 at 2 min).
* **Tilt per pass: not met.**  Against 0.08 degrees per pass, only 5 of the 20 case and interval combinations are
  within 20 %.  Shifts and ramps give 0.08 to 0.15 degrees.  The thick layer gives 0.2 to 1.4 degrees at 1 to
  4.4 min; probably its change of `P'` varies with frequency and the estimator reads that as tilt, which has not
  been tested.  The rate noise is assumed (parameter level).
* **Pairing offset.**  `dx tan(tilt) / dt` appears in the drift as computed: 14.0 m/s expected for 3 degrees and
  32 km at 2 min, 15.2 found (true start).

### What differs from the parameter level

* At 2 min the Technical Volume's table (`tab:wp6routetwo`, `sigma_z` 192 m) gives 2.3 m/s.  The chain gives
  8.8 m/s (robust 6.1), a `sigma_z` of about 760 m.  At the other intervals the chain is 2.8 to 4.4 times the table,
  where the section itself allows that its figures are about 2 times low.
* The table's section holds that the starting frequency is the larger term.  In the chain the scatter is the same
  with the true and the tracker's start; the start moves the median (-8 m/s at 2 min), not the scatter.

### The night profile's bias: the tracker reads one sounding short

The mid-latitude night profile has a median error of 28 m/s at 2 min with the true start (20 with the tracker's)
and 15 m/s at 4.4 min; at 1 and 8.7 min it is 3 m/s or less.  The noise-free pair shows nothing of the kind.
Found afterwards from the pinned passes and one re-simulated pass (exploratory, nothing cited from it):

* **One sounding.**  In the second pass the 2.625 MHz echo is read 10 to 60 km short in 29 of 30 seeds at 2 min and 28
  of 30 at 4.4 min, against 1 at 1 min and none at 8.7 min or in the first pass.  Those passes retrieve heights about
  4 km higher than the others.
* **Cause: the tracker's rise limit.**  From one point of its path to the next, `viterbi_path`
  (`l3_signal/tracker.py`) lets the range rise by at most `max(up_max_m, up_frac * r)`, here about 78 km.  A column
  without an echo gives no further allowance, and the 2.5 MHz column has none (its strongest return is at 102 km).
  From 2.38 to 2.625 MHz the echo rises 82 km in the first pass and 86 km at 2 min.  The path therefore stops near
  208 km, and the reading is taken from noise beside it (6.5 dB), while the echo at 224 km is 31 dB above the floor.
  At 1 min the path is close enough for the reading window to reach the echo; at 8.7 min the 2.38 MHz sounding is
  not traced and nothing holds the path down.
* **Check.**  The same pass with `up_frac` 0.45 in place of 0.35, set in memory, reads 226.5 km and moves no other
  point by more than 1 km.  **No code is changed**, so the figures above include the fault.
* **Reach, not yet explained.**  Passes with a low sounding more than 15 km short of the noise-free reading are 365
  of 690 for this profile and 229 of 690 for the equatorial evening.  Whether the evening has the same cause has not
  been checked.

## As built (P6b, study `wp5_route_two_facets`)

Written 12 December 2026 with the code, before the full run.

| Item | Built |
|---|---|
| Facets | the M3 plasma facets at 3, 5 and 10 MHz (2 km, exponential topside, 600 km, straight track) |
| Motion | 100 m/s along track and 25 m/s up; the medium rises with the facet (`l0/translated`) |
| Intervals | 1, 2 and 4.4 min; the first pass of a frequency, fading and seed serves all three |
| Fading | none, and Rayleigh at `tau_c` 0.1, 0.5 and 1.0 s, independent between passes |
| Chain | L1 facet, full instrument with thermal noise, oscillator at the INS-26 threshold, drift tier (all three estimators) with the true plasma frequency at the spacecraft |
| Window | moved by up to half an envelope width from the true overflight, so the truth does not centre it |
| Matching | one echo of the second pass within `250 m/s * dt` along track and `100 m/s * dt / mu_sat` in range, each plus 1 km |
| False matches | calculated from the measured errors for 0 to 9 other facets in the window, with the partner there or gone, under three rules |

**The tracker is not in this chain.**  The drift tier has its own windowed detector and the study gives it the true
plasma frequency, so the rise limit that P6a found at 2.625 MHz does not reach these results.

**Identification limit.**  A match cannot be checked from one echo on each pass.  With another facet in the window,
range is the only discriminator, and along track nothing predicts where the partner is.  How long a kilometre facet
lives has no source, so the share of passes in which the partner has gone is not known, and the false-match rate is
given as a function of the number of facets in the window.

Not done: facets that share one drift matched as a pattern, a signal-level scene with several facets (the drift tier
resolves one echo per range peak), a tilted facet under noise (1 degree is checked noise-free), and the onboard
plasma frequency from an ionogram.

## Results (P6b)

`data/reference/wp5_route_two_facets`, strict at f569232, 12 December 2026: 3, 5 and 10 MHz, 50 seeds, 2,424
passes, none failed, 112 min on 18 workers.  Figure: `tss figure wp5_route_two_facets`.

![Route two on a compact facet](figures/wp5_route_two_facets.png)

**Read these with the noise level in mind.**  The passes were run at the model's link budget, **30 to 34 dB per
sweep**.  The parameter level of TV `sec:c3twohow` takes its per-pass errors from the route-one budget at **10 dB**.
Without fading the errors are set by the noise, so at 10 dB they would be expected to be about ten times those
below, near the parameter level.  The plan's grid named no noise level; the link budget was the choice made
in building the study.  The grid has since been run at 10 dB ("At 10 dB per sweep" below).

### Usable pairs, of 50

A pair needs a drift from the facet on both passes.  The counts are the same for the three estimators, because
the pinned test is the gate for all of them.  At 1, 2 and 4.4 min:

| Fading | 3 MHz | 5 MHz | 10 MHz |
|---|---|---|---|
| none | 50, 50, 50 | 50, 50, 50 | 50, 50, 50 |
| `tau_c` 0.1 s | 7, 5, 6 | 6, 5, 4 | 3, 1, 0 |
| `tau_c` 0.5 s | 22, 20, 24 | 27, 30, 27 | 22, 20, 28 |
| `tau_c` 1.0 s | 29, 30, 35 | 36, 35, 32 | 31, 30, 27 |

**The 0.1 s cells are too small to support a figure.**  No pair was matched wrongly in the one-facet scenes; a pair
is lost only because a pass formed no drift (all 912 declined pairs: the second pass formed none).

### Range precision of the facet echo

Against 100 m assumed, the robust scatter of `P'` on one pass is 8 to 10 m without fading, 20 to 32 m at 0.5 and
1.0 s and 45 to 51 m at 0.1 s.  The standard deviation reaches 67 m and the 95th percentile of the error 155 m, both
at 0.1 s.  The bias is within 14 m.

### Horizontal drift

Robust scatter of the correctly matched pairs, range over the three frequencies, m/s:

| Estimator, fading | 1 min | 2 min | 4.4 min |
|---|---|---|---|
| parameter level, quiet / 0.5 s (10 dB) | 5.9 / 31 | 3.0 / 15 | 1.3 / 7.0 |
| pinned, none | 0.23 to 0.59 | 0.12 to 0.23 | 0.05 to 0.14 |
| pinned, 0.5 and 1.0 s | 12 to 43 | 9.5 to 19 | 4.4 to 9.4 |
| joint fading, none | 0.19 to 0.52 | 0.12 to 0.38 | 0.05 to 0.17 |
| joint fading, 0.5 and 1.0 s | 1.4 to 2.6 | 0.76 to 1.2 | 0.34 to 0.65 |

With joint fading the 95th percentile of the error stays under 9.5, 5.1 and 1.8 m/s at the three intervals (0.5 and
1.0 s).  With pinned it reaches 67 m/s at 1 min.  The scatter follows `sqrt(2) sigma_x / dt` with the measured
scatter of the peak's position, to within a factor of two except in the 0.1 s cells.  Without noise the drift is
recovered to 0.013 m/s, also with a 1 degree tilt, and the vertical drift to 0.07 m/s.

### Vertical drift

From the change of `P'`, which the three estimators share; joint fading, robust, m/s:

| Fading | 1 min | 2 min | 4.4 min |
|---|---|---|---|
| parameter level (100 m) | 2.4 | 1.2 | 0.54 |
| none | 0.17 to 0.20 | 0.07 to 0.09 | 0.04 to 0.05 |
| 0.5 and 1.0 s | 0.32 to 0.81 | 0.27 to 0.34 | 0.08 to 0.14 |

The ephemeris radial error of the two passes, `dr / dt`, is not simulated and adds to this.

### False matches

A calculation from the measured errors, not a signal-level scene.  It does not depend on the interval, because the
window and the gate both grow with `dt`; for a given density of facets the number in the window grows as `dt`
squared.  Joint fading, mean over the frequencies, percent of all trials with 1, 2, 4 and 9 other facets:

| Rule, partner | Fading | false | correct |
|---|---|---|---|
| window only, still there | none | 0, 0, 0, 0 | 0, 0, 0, 0 (always declines) |
| drift gate, still there | none | 0, 0, 0, 0 | 96, 92, 86, 72 |
| drift gate, gone | none | 4, 7, 13, 23 | - |
| nearest, still there | none | 1, 2, 4, 8 | 99, 98, 96, 92 |
| drift gate, still there | 0.5 s | 4, 7, 11, 12 | 58, 51, 38, 20 |
| drift gate, gone | 0.5 s | 13, 22, 33, 37 | - |
| nearest, still there | 0.5 s | 35, 38, 41, 50 | 65, 62, 59, 50 |

"Still there" means the partner exists; under fading it forms a drift in only two passes of three.  With the partner
gone, "nearest" is false whenever another facet is in the window, and "window only" is false when there is exactly
one.  The drift gate needs a good route-one drift: with the pinned estimator under 0.5 s fading its gate is so wide
that it declines almost everything (1% correct with 9 other facets).

### Where this differs from the parameter level

* **Range precision** is 8 to 51 m (robust) against 100 m.  Without fading that is the higher SNR.
* **Horizontal drift with fading** is about ten times better with joint fading than the 7.0 and 15 m/s figures.  The
  pinned estimator, the drift tier's default, is close to them.  Both SNR and estimator differ from the parameter level.
* **Availability is not in the parameter level, and it is the larger limit.**  Under fading a pair exists in 40 to 72%
  of the trials at 0.5 and 1.0 s and in 14% or fewer at 0.1 s.

### Limits

These are capabilities with limits.

* One facet in the scene, rigid motion, a stratified exponential topside, a straight track, the same ground track.
* The true plasma frequency at the spacecraft, no ephemeris error, and the link budget's SNR.
* No source for the lifetime of a kilometre facet, so how often the partner has gone is not known.
* Choices made beyond the plan: a no-fading case, 100 m/s along track (25 m/s up), each window moved at random by up
  to half an envelope width, one first pass shared by the three intervals (so the intervals are not independent),
  and the link budget's SNR.

## The two levels at the same noise level (P6b)

The results above set a run at 30 to 34 dB per sweep beside a parameter level at 10 dB.  Study
`wp5_route_two_parameter` (`data/reference/wp5_route_two_parameter`, strict at 9932c7d) evaluates the parameter
level's own function, `route_one.overflight_time_sigma_s`, at the frequencies, apparent ranges (307, 530 and 594 km),
fading levels and measured SNR of the pinned run.  No signal is simulated in it.

Horizontal drift error at 2 min, m/s, range over 3, 5 and 10 MHz:

| Fading | parameter, 10 dB | parameter, run SNR | run, pinned | run, joint fading |
|---|---|---|---|---|
| none | 2.2 to 2.9 | 0.12 to 0.27 | 0.12 to 0.23 | 0.12 to 0.38 |
| `tau_c` 0.5 s | 9.5 to 17 | 9.4 to 16 | 9.6 to 13 | 0.76 to 1.2 |
| `tau_c` 1.0 s | 9.0 to 17 | 8.6 to 16 | 9.5 to 19 | 0.76 to 1.2 |

* **Without fading the two levels agree** at the same SNR.  The factor of ten between the pinned run and TV
  `sec:c3twohow` without fading is the SNR.
* **With fading the parameter level hardly depends on the SNR** between 10 and 34 dB, and the pinned estimator, which
  fits the same envelope, agrees with it.  Joint fading does about ten times better than either.
* The parameter level reproduces the TV's own case (5 MHz, 500 km, 2 min): 2.8 m/s without fading and 16 at 0.5 s,
  against 3.0 and 15.
* At 0.1 s the parameter level (7 to 11 m/s) is above the pinned run (3 to 6), on 1 to 5 pairs.
* The parameter level's vertical drift rests on an assumed 100 m of range noise, so the SNR does not enter it.

## At 10 dB per sweep (P6b)

`data/reference/wp5_route_two_facets_10db`, strict at 9932c7d, 13 December 2026: the same grid and seeds with
`snr_db: 10`, 2,424 passes, none failed, 95 min on 18 workers.  The thermal noise is off and white noise is added
against the unfaded peak; the measured SNR is 10.0 dB.  Figure: `tss figure wp5_route_two_levels`.

![Route two at 10 dB and at the link budget](figures/wp5_route_two_levels.png)

### Usable pairs, of 50

A pass forms a drift from the facet 32 to 37 % of the time without fading (TV: 36 %) and 24 to 41 % with it, so few
pairs have both.  At 1, 2 and 4.4 min:

| Fading | 3 MHz | 5 MHz | 10 MHz |
|---|---|---|---|
| none | 4, 5, 5 | 8, 10, 6 | 7, 6, 6 |
| `tau_c` 0.1 s | 2, 3, 5 | 3, 5, 4 | 2, 4, 1 |
| `tau_c` 0.5 s | 5, 9, 7 | 11, 4, 5 | 7, 3, 6 |
| `tau_c` 1.0 s | 5, 3, 2 | 8, 9, 6 | 5, 6, 4 |

**No single cell supports a figure.**  The drift errors below are pooled over the three frequencies (7 to 23 pairs).
The pooling was chosen after seeing the counts, and a scatter from some twenty pairs is itself uncertain by tens of
per cent.  No pair was matched wrongly in the one-facet scenes.

### Horizontal drift

Robust scatter, m/s, pooled; parameter level at 10 dB, median over the frequencies:

| Fading | | 1 min | 2 min | 4.4 min |
|---|---|---|---|---|
| none | parameter | 5.5 | 2.8 | 1.3 |
| | pinned | 3.9 | 3.7 | 1.4 |
| | joint fading | 3.7 | 3.1 | 0.78 |
| `tau_c` 0.5 s | parameter | 32 | 16 | 7.4 |
| | pinned | 29 | 14 | 6.4 |
| | joint fading | 14 | 4.5 | 1.9 |
| `tau_c` 1.0 s | parameter | 33 | 16 | 7.5 |
| | pinned | 22 | 11 | 4.1 |
| | joint fading | 7.2 | 3.8 | 3.8 |

* Without fading both estimators are at the parameter level, within its own scatter.
* At 0.5 and 1.0 s joint fading is **2 to 5 times** better than the parameter level, against 14 to 17 times at the
  link budget.  Its 95th percentile there reaches 24, 19 and 4.9 m/s at the three intervals.
* The pairs are of the facets that formed a drift on both passes.  The parameter level counts every facet, so the two
  are not the same population.

### Range precision and vertical drift

The robust scatter of `P'` on one pass is 73 to 77 m without fading, 58 to 82 m at 0.5 and 1.0 s and 68 to 114 m at
0.1 s, against 100 m assumed.  The standard deviation reaches 132 m and the 95th percentile of the error 285 m.  The
vertical drift from the pairs is 0.09 to 2.0 m/s without fading and up to 3.3 m/s with it (1 min), against 2.4, 1.2
and 0.54 at the three intervals.

### False matches

At 10 dB the partner is usually missing, because the second pass forms no drift.  A rule that always takes the
nearest candidate is then wrong in 67 to 81 % of the trials with 1 to 9 other facets (4.4 min, joint fading).  With
the drift gate it is 9 to 26 % when the facet is still there and 13 to 40 % when it has gone, and it declines most of
the rest.

## Depletion walls (P6c): design

Added 13 December 2026, with study `wp5_route_two_walls`, before its full run.  It follows
`Plans/WP5_P6c_walls_plan.md` (Dissertation).  SCI-23 is the zonal drift of a depletion, 50 m/s (goal 25 m/s).
Route two gets it from where the depletion's edge is on two passes.  P6c scores how well one pass places that edge
from its own ionograms, with the depletion screen of WP6 P5.

![The depletion along the track and the sweeps of two passes](figures/wp5_route_two_walls_geometry.png)

### Sweep spacing

The A1 sweep is 159 steps of 26.8 ms, 4.26 s, and ionograms run back to back.  At 7.5 km/s (SCI-09, SCI-17) the
spacecraft moves **32.0 km per sweep**, the figure the plan inferred.  The footprint speed of 7.0 km/s would give
29.8 km, so 32 km is the coarser choice.  Drift and Doppler dwells between ionograms would widen the spacing and are
not modelled.

A perfect flag on every sweep would still leave the edge uncertain by 32 / sqrt(12) = 9.2 km on one pass, and by
13 km on the difference of two.  That is 49 m/s over 4.4 min and 25 m/s over 8.7 min.  These are floors.

### Truth

| Item | Value |
|---|---|
| Profiles | the six of `wp4_campaign`, hmF2 and scale height varied as in WP6 P5 |
| Height shape and depth | a Gaussian in height between the spacecraft and the peak, 1 to 3 decades |
| Along the track | a flat floor 300 km wide between two walls, 10 to 90 % over 10 to 50 km |
| **Entry edge** | where the depletion has half its depth |
| Track | crosses the wall at right angles (orbit class O2, inclination 30 degrees or less, MIS-02) |
| Motion within a sweep | each frequency is sounded where the spacecraft is when it is sent (8 places per sweep) |

A high-inclination track runs nearly along a field-aligned wall, which is not what SCI-23 asks.  The profiles at 40
and 70 degrees latitude are kept as a spread of ionospheres.  Equatorial bubbles do not occur there.

### Passes and window

A pass is **9 ionograms** back to back.  The edge falls at a random place against the sweep grid and up to two
sweeps either side of the window's middle.

This differs from the plan, which had about seven sweeps centred on the true edge.  With a centred window, a screen
that flags every sweep puts the edge at the window's start on both passes.  The difference then looks as good as a
real detection.  The window now moves at random, and the rule `blind` shows what no detection scores.

### The edge from the flags

| Rule | Edge |
|---|---|
| `first` (the plan's) | half a spacing before the first flagged sweep |
| `two` | the same, at the first of two flagged in a row |
| `change` | the split of the window that the fewest flags disagree with |
| `blind` | the middle of the window, whatever the flags say |

### Score

* The share of sweeps flagged against the sweep's place.
* The edge error of one pass: bias, scatter, robust scatter and 95th percentile, by profile.
* The drift error of a pair, `(e2 - e1) / dt` at 4.4, 8.7 and 10 min: scatter, 68th and 95th percentiles, and the
  share of **all** pairs within 50 and 25 m/s.  A pair with a missed edge counts against it.
* The verdict rests on the screen on the tracker's trace, the default, with the `change` rule, on the equatorial
  evening.  Andrew chose both after the trial and before the full run.  The equatorial evening has 120 cases.  The
  other profiles have 40, and the pool of the six takes 40 of each.  The second reading is reported beside it as
  the improved case.  Its network was trained on simulated cases of the same kind, and its result on other
  ionospheres or recorded data is not shown.

For a rigid depletion the drift speed cancels.  Four cases per profile run the second pass again with the depletion
moved 150 km (250 m/s for 10 min) as a check.

**Evolution.**  In 60 % of the cases (30 % more passes) the second pass is also run with the width changed by 10 or
20 % about the same centre.  The entry edge then moves 15 or 30 km, which over 8.7 min is 29 or 57 m/s.  One edge
cannot separate a change of width from a drift.

### One-seed trial (exploratory, not to be cited)

162 ionograms, 3.4 min on 18 workers, 19.7 CPU-s each.  One pair per profile, so the figures only show that the
study runs and roughly where it lies.

* Share of sweeps flagged on the trace: 0.75 to 0.89 from the edge to three sweeps past it, 0.25 to 0.33 in the two
  sweeps before it, and about 0.06 further out.
* Edge error of one pass, trace: scatter 23 to 24 km for `two` and `change` with a bias of -31 to -38 km, and 51 km
  for `first`, which one false flag moves.  The bias cancels between passes.
* Drift scatter at 8.7 min, trace, `change`: 32 m/s on the 5 of 6 pairs with both edges found, against 120 m/s for
  `blind`.
* By profile (`first`), the equatorial evening and the mid-latitude noon at solar maximum place the edge to
  about 6 km scatter.  High-latitude night found no edge on the trace.
* The moved depletion gives the same flag in 83 % (trace) and 91 % (second reading) of ionograms, not all.  The
  field model changes with longitude, so the echoes differ slightly (typically 60 m and 0.003 dB).  Sweeps near a
  threshold change their flag.

The full run is 7,704 ionograms, expected at about 2.4 h on 18 workers.

### Limits

* The window holds the edge.  Finding the depletion along the track is not scored.
* Only the entry edge.  Rigid, except for the width change above.
* Vertical incidence only: no oblique echo from a wall, so this is not a test of inversion across one.
* Ionograms back to back, sweep positions known exactly, the wall crossed at right angles.

## Depletion walls (P6c): results

`data/reference/wp5_route_two_walls`, strict at 2cf64c5, 13 December 2026: 7,704 ionograms, 161 min on 18 workers.
Study code, detector and truth are as tried on one seed.  Figure `tss figure wp5_route_two_walls`.

![Flagged sweeps, drift scatter and share of pairs within 50 m/s](figures/wp5_route_two_walls.png)

### The verdict

**Superseded for citation.**  This section is the 13 December run, before the tracker was frozen and the studies were
re-baselined.  The re-baselined pin is `data/reference/wp5_rebaseline_walls`, and its entry-edge numbers are in the table
under "Re-baselined results" below.  On them the entry edge alone does not meet SCI-23's threshold at any interval.
The verdict estimator is now the mean of both edges (P6d, below).

Default screen (tracker's trace), `change` rule, equatorial evening, 120 pairs of passes, rigid depletion.

| Interval | 1 sigma (m/s) | 95 % interval on it | 68th | 95th | All pairs within 50 | within 25 |
|---|---|---|---|---|---|---|
| 4.4 min | 93 | 77 to 109 | 83 | 202 | 37 % | 19 % |
| 8.7 min | **47** | 39 to 55 | 42 | 102 | 68 % | 36 % |
| 10 min | **41** | 34 to 48 | 36 | 89 | 74 % | 43 % |

The scatter and percentiles are over the 106 pairs (88 %) that found both edges.  The last two columns count all 120.

* **SCI-23's threshold of 50 m/s is met at 10 min.**  At 8.7 min it is met on the point value, and the interval spans
  50, so the run does not separate it from the threshold.  It is not met at 4.4 min.
* **The goal of 25 m/s is not met at any interval.**
* The threshold is met as a 1 sigma over the pairs that found both edges.  At 8.7 min one pair in three of all pairs
  is outside 50 m/s, through a missed edge or a tail.
* The errors do not depend on the drift speed.  At 8.7 min, 47 m/s is 63, 31 and 19 % of 75, 150 and 250 m/s.
* The intervals on 1 sigma are a bootstrap over the pairs; the one on the share at 8.7 min is 60 to 76 % (Wilson).
  Both were computed from the pinned rows after the run.

**The improved case (second reading).**  It finds both edges in 119 of 120 pairs and puts 48, 83 and 87 % of all pairs
within 50 m/s.  Its 68th percentiles are 74, 37 and 32 m/s.  Its 1 sigma is no better, 105, 53 and 46 m/s, because
of a tail.  Its network was trained on simulated cases of the same kind, and its result on other ionospheres or
recorded data is not shown.

### Edge error of one pass

Equatorial evening, 240 passes; km.

| Setting | Rule | Edge found | Bias | Scatter | Robust | 95th |
|---|---|---|---|---|---|---|
| trace | `change` | 91 % | -5 | 24 | 18 | 43 |
| trace | `two` | 90 % | -6 | 24 | 18 | 45 |
| trace | `first` | 94 % | -19 | 41 | 20 | 125 |
| trace | `blind` | 100 % | -3 | 46 | 50 | 77 |
| second | `change` | 100 % | -19 | 24 | 16 | 49 |
| second | `two` | 100 % | -18 | 26 | 16 | 49 |
| second | `first` | 100 % | -27 | 37 | 17 | 124 |

The ideal for this sweep spacing is 9.2 km.  The bias is the same on both passes and cancels.

The screen flags 63 % of the sweeps at the edge on the trace and 82 to 92 % further in; before the edge it flags 2 to
9 %.  The second reading flags 86 % at the edge, 95 to 100 % further in and 2 to 20 % before.

### By rule and interval (equatorial evening, trace; 1 sigma, m/s)

| Rule | 4.4 min | 8.7 min | 10 min | Both edges found |
|---|---|---|---|---|
| `change` (the verdict) | 93 | 47 | 41 | 88 % |
| `two` | 111 | 56 | 49 | 87 % |
| `first` | 204 | 103 | 90 | 92 % |
| `blind` | 259 | 131 | 114 | 100 % |

The rule matters.  With `two` the threshold is met at 10 min only, and with `first`, the plan's rule, at none.  The
`change` rule was chosen after the one-seed trial and before this run.

### The other profiles

| Group | 1 sigma at 4.4 / 8.7 / 10 min, trace | Both edges found | Same, second reading | Both edges found |
|---|---|---|---|---|
| Six profiles pooled (240 pairs) | 149 / 75 / 65 | 79 % | 85 / 43 / 37 | 89 % |

On the trace the pool does **not** meet the threshold at any interval.  Edge scatter of one pass by profile (`change`,
trace; km, edge found): equatorial evening 24 (91 %), mid-latitude noon at solar maximum 21 (100 %) and at minimum 41
(89 %), noon Chapman default 52 (94 %), mid-latitude night 42 (69 %), high-latitude night 44 (39 %).  By rule, setting
and profile: `summary.md` in the pinned folder.

### A width that changes between the passes

Equatorial evening, trace, `change`; 36 pairs at each size; 1 sigma, m/s.

| Change of width | 4.4 min | 8.7 min | 10 min | All pairs within 50 at 8.7 min |
|---|---|---|---|---|
| none (120 pairs) | 93 | 47 | 41 | 68 % |
| 10 % | 127 | 64 | 56 | 50 % |
| 20 % | 177 | 89 | 78 | 31 % |

**The rigid result does not survive a changing width.**  With 10 % the threshold is not met at any interval.  Only the
entry edge is used, so a change of width reads as drift.  Both edges would separate the two; that is not scored here.

### The moved depletion

In 24 cases the second pass was run again with the depletion moved 150 km.  The edge scatter of one pass is the same,
29 against 31 km on the trace and 26 against 25 km on the second reading.  Single passes differ: 90 % (trace) and 95 %
(second) of ionograms keep their flag.  The field model changes with longitude, so the echoes are not identical, and
flags near a threshold change.

### What the result carries

The limits listed under the design hold.  The window holds the edge, so the search for the depletion is not scored.
The wall is crossed at right angles, ionograms run back to back, and there is no oblique echo.  The truth is one
family of simulated depletions in six Chapman ionospheres.  The screen itself missed its own exit (WP6 P5) and stays
off by default.

## Depletion walls (P6d): both edges, design

Added 13 December 2026, before any run of study `wp5_route_two_walls_exit`.  Andrew chose to add the exit edge, so that
a change of width can be told from a drift.  P6c showed that it cannot from one edge: a 10 % change takes 1 sigma at
8.7 min from 47 to 64 m/s.

![The two windows of each pass](figures/wp5_route_two_walls_exit_geometry.png)

### What is kept from P6c

The cases, the depletion, the noise, the two detector settings and the screen itself are P6c's.  **The detector is not
changed.**  The screen judges one ionogram at a time, so it has nothing that is particular to the entry side.

### Windows

Each pass has two windows of 9 ionograms on one sweep grid: P6c's at the entry edge, and one at the exit edge, placed
at random round it in the same way (up to two sweeps either side).  A sweep in both windows is one ionogram.  The entry
windows are P6c's ionograms, seed for seed, so the entry-only results should be P6c's again.  A test compares one
ionogram value for value.  The exit windows of an evolved or a moved pass are those of the second pass.

About 14,900 ionograms in place of 7,704.

### Estimators

Fixed before any run.

Per pass, `e_in` is P6c's `change` rule on the entry window's flags.  `e_out` is the same rule on the exit window's
flags read backwards, so it puts the edge half a spacing past the last sweep inside.  Per pair, `d_in` and `d_out` are
the shifts of the two edges from the first pass to the second.

| Estimator | Shift over the interval | Pairs |
|---|---|---|
| **`mean`, the verdict** | `(d_in + d_out) / 2` | all four edges found |
| `entry_same` | `d_in` | those `mean` used, to compare like with like |
| `entry`, `exit` | `d_in`, or `d_out` | every pair with that edge |
| `blind` | `mean` with each window's middle as its edge | all |

The change of width is `d_out - d_in`.  Its error is that less the true change.

A change of width about the same centre cancels in the mean.  A change that moves one edge only is a move of the centre
by half as much, and two edges cannot tell it from a drift.  That case is not separately simulated.

### Score

* The verdict: 1 sigma of the drift error from `mean`, default screen (tracker's trace), equatorial evening, at 4.4,
  8.7 and 10 min, against SCI-23's 50 m/s (goal 25), for the rigid depletion and for 10 and 20 % width change.
* Beside it: the 68th and 95th percentiles, the RMS with the bias, the share of **all** pairs within 50 and 25 m/s,
  the second reading, and the pool of the six profiles.
* The change of width: bias and scatter of its error, in km.
* Per edge: found share, bias and scatter, entry against exit.
* The correlation of `d_in` and `d_out`.  Averaging helps only as far as the two are independent.

**Expectation, not a result.**  If the two shifts were equally good and independent, `mean` would have 1/sqrt(2) of the
entry edge's scatter: about 29, 33 and 66 m/s at 10, 8.7 and 4.4 min against P6c's 41, 47 and 93.  Width error would
then be about twice the edge scatter of one pass, near 50 km, which is more than a 10 % change (30 km).  One pair would
then not show a 10 % change, even though the drift would be free of it.

### Limits

P6c's limits hold.  In addition, each window holds its edge, so finding the two edges in one long sequence, and telling
entry from exit, are not scored.  The width is 300 km in every rigid case.

## Re-baselined results (P6c entry edge and P6d both edges)

Pins `data/reference/wp5_rebaseline_walls` (P6c) and `data/reference/wp5_rebaseline_walls_exit` (P6d), strict, after the
tracker freeze of 15 December 2026.  Equatorial evening, rigid depletion, tracker's trace, `change` rule, 120 pairs of
passes, the same ionograms in both studies at the entry edge.  One sigma of the drift error, m/s.

| Estimator | 4.4 min | 8.7 min | 10 min | Pairs used | All pairs within 50 m/s at 4.4, 8.7, 10 min |
|---|---|---|---|---|---|
| Entry edge alone | 127 | 64 | 56 | 88 % | 39, 68, 72 % |
| Entry edge, on the pairs `mean` used | 106 | 54 | 47 | 86 % | 39, 68, 72 % |
| **Mean of both edges, the verdict** | **74** | **38** | **33** | 86 % | 52, 73, 76 % |

* The threshold of 50 m/s is met by the mean of both edges at 8.7 and 10 min, and not by the entry edge alone at any
  interval.  The goal of 25 m/s is not met at any interval.
* The scatter is over the pairs that found both edges (86 %).  The share of **all** pairs within 50 m/s is lower, and it
  is 73 % at 8.7 min.  Both numbers belong with a verdict.
* **The interval enters by division only.**  The shift error of a pair, in km, comes from the edge errors of its two
  passes and does not depend on the interval.  The drift error at an interval is that error divided by the interval
  (`u = d / (60 dt)` in the study), so the rows at 4.4, 8.7 and 10 min are one measurement scaled three ways.  Their
  agreement on the shift error is by construction and says nothing about whether the edge error is independent of the
  interval.  A rigid depletion is assumed throughout.  The width cases (10 and 20 %) are separate runs.
* The shift error of the mean of both edges is 19.6 km (equal to 13.85 km for each of two independent passes) at all
  three intervals.  The interval at which the 1 sigma reaches 50 m/s is that divided by 50 m/s, 6.53 min, and for 25 m/s,
  13.06 min.  The second reading gives 6.51 and 13.01 min.  Rounded up to one decimal, these are the 6.6 and 13.1 min
  of the decision pack.  Recomputed from the pinned rows, the 1 sigma is 50.2 m/s at 6.5 min and 49.5 m/s at 6.6 min, and
  64 % of all pairs are within 50 m/s at 6.6 min.
* Bootstrap 95 % interval on the 1 sigma at 8.7 min: 29.7 to 44.6 m/s.

