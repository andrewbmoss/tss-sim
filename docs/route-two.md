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
| I4 | `flags["bias_budget_m"]` | As written, with three more terms than the note: `trace_quality`, `first_lamina`, `field_model` (the last two behind switches).  By level in `bias_budget_levels_m`.  No lateral-deviation term yet (WP6 P4) |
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
