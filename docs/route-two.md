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

The one-seed trial (276 passes, 18 workers, 12 December) took 3.3 min, 12.4 s per pass.  The full set is 4,278
passes, about 50 min on 18 workers.  The run waits for Andrew's yes.
