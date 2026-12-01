# The error budget of the retrieved profile (WP6 Phase 1a, first draft)

Status: first draft, 2026-12-01.  The random part is implemented
(`src/tss/l4_retrieval/error_budget.py`); the bias table, the calibration of the
range sigma and the SCI-18 score are Phase 1b.  Plan:
`..\Dissertation\Plans\WP6_P1_plan.md`.  Interface to route two (WP5 P6):
`..\Dissertation\Plans\WP5P6_WP6_interface.md`.  First look, with its numbers:
`data/reference/wp6_sigma_first_look` (study `wp6_uncertainty`, 5b5b98c).

## What it delivers

`with_uncertainty(profile, ionogram, platform, l4=tier)` fills three fields of a
`DensityProfile` from any lamination tier:

| Field | Meaning |
|---|---|
| `alt_cov_m2` | The covariance of the retrieved heights, `n x n`, m^2, in the order of `alt_m` (ascending).  Random part only, dense.  `None` when the tier does not deliver it and always `None` when `flags["no_trace"]` is set (interface I1) |
| `alt_sigma_m` | The square root of its diagonal, m (I2) |
| `ne_sigma` | `abs(dNe/dh)` times `alt_sigma_m`, m^-3: the density error at matched height; at the spacecraft point `2 Ne sigma_f0 / f0` (I3) |

and writes `flags["uncertainty"]` (the model and its settings) and
`flags["geometry"]` (epoch, position, spacecraft height, height reference: I8).
`covariance_terms` returns the terms of `alt_cov_m2` separately (range,
starting value, field; I7), and `height_at_plasma_frequency_m(profile, f_hz)` and
`height_covariance_at_plasma_frequencies_m` answer route two's question, the
height of a plasma frequency and its sigma, by interpolating linearly in plasma
frequency between the profile's points (the lamina law) with the same weights
applied to the covariance (I6).

It is **off by default**.  A campaign turns it on with
`--set uncertainty.enabled=true`; `Pipeline` then composes `with_uncertainty`
after L4.  With the switch off nothing in a manifest or a score changes, and with
it on no score changes (the smoke campaign and the 34-run ISIS-1 smoke are
identical, `tests/unit/test_wp6_uncertainty_switch.py`).

## What is propagated

The height of level `k` is `z_k = h_s - sum_{j<=k} t_j`, with the lamina
thicknesses `t` the solution of `G t = R'`.  To first order

    C_z = S ( J_R C_R J_R^T + sigma_f0^2 j_f0 j_f0^T ) S^T

with `S` the lower-triangular matrix of ones, `J_R = dt/dR'`, `j_f0 = dt/df_0`
(`l1_propagation.lamination.lamination_jacobian`: closed form for the field-free
inversion, central differences through the magnetoionic solve, or the
frozen-field matrix inverse), and

* **`C_R`**, diagonal: the tracker's per-sample sigma
  (`Ionogram.flags["range_sigma_m"]`, `sqrt((cell / (2 sqrt(SNR)))^2 + cell^2/12)`)
  times a scale that is 1 until the calibration (D2, Phase 1b).  An ionogram
  from a tier that records no sigma takes the range cell over root twelve.
* **`sigma_f0`**, the error of the starting plasma frequency.  The tracker puts
  `f_0` half a step below the first trace frequency, so the true value is
  somewhere in the step below that frequency: bounded by plus or minus half a
  step.  `rule="half_step"` takes that bound as one sigma (conservative, the
  default), `rule="uniform"` takes it as a uniform distribution (a step over
  root twelve, 58 % as large), `f0_sigma_frac` or `f0_sigma_hz` set it outright.
  A start given in situ or from the truth has none.  The tracker reports no
  resonance width, so the resonance case uses the same rule.

Left out on purpose:

* **The sounding frequencies.**  They are synthesised and known to far better
  than any other term, and `Ne = (f/8.98)^2` at each reflection is exact given
  the frequency.  The INS-02 step is a sampling resolution, not an error.  The
  stub listed a frequency term in the matrix; it is dropped.  Phase 1b checks the
  claim by perturbing the frequencies by the INS-02 accuracy.
* **The field.**  The Jacobian has the gyrofrequency scale and `covariance_terms`
  returns the term, but its sigma is zero until WP6 Phase 3 gives a field
  uncertainty.
* **The biases** (leading edge, dispersion smear, lamina law, a `lowest_trace`
  start, uncorrected Doppler, mislabelling).  They are not variances; adding a
  bias to a variance in quadrature understates it when small and swamps the
  random part when large.  `bias_budget_m` is Phase 1b, and so are
  `alt_sigma_total_m` (I2b) and the common-mode list (I5).

The covariance is dense because the inversion is forward substitution: an early
error displaces everything below it.  Route two differences one level between
two passes and needs that correlation.

## The first look

`tss study wp6_uncertainty`: noise-free traces from the forward model, L4 level
only (no instrument, no signal chain, no tracker), the six `wp4_campaign`
Chapman profiles at the A1 sounding frequencies and the `field_inversion`
exponential topside at 5 to 90 degrees; 200 draws of independent range errors of
0.3 km (the tracker's formula at 20 dB with a 1 km cell) and of the starting
value; the inversion at the tracker's start.  19 s on 8 cores.  The reference manifest records 5b5b98c; the next study commit only names the L1 seed, and a strict rerun gives byte-identical outputs.  Not a TV value:
not calibrated, independent range errors, an L4-level chain.

**Sigma of the height of a level, median over the levels of each case, in metres**
(range sigma 300 m; the range term alone is 30 to 60 m on every case, 0.10 to
0.20 of the range sigma):

| Case | Levels | Start 0.5 % | Start uniform in the step | Start half a step | Share of variance from the start (0.5 %) |
|---|---|---|---|---|---|
| mid_day_max | 30 | 166 | 216 | 371 | 0.95 |
| mid_day_min | 34 | 61 | 94 | 144 | 0.21 |
| mid_night_min | 10 | 49 | 59 | 77 | 0.06 |
| eq_evening_max | 6 | 165 | 130 | 222 | 0.97 |
| high_night | 13 | 603 | 1,696 | 2,938 | 1.00 |
| smoke | 23 | 109 | 272 | 465 | 0.76 |
| Chapman, median of cases | | 137 | 173 | 297 | |
| exponential topside, 5 to 90 degrees, median of cases | 53 | 150 | 321 | 551 | 0.59 to 0.97 |

The levels nearest the spacecraft carry the most (the first level of
mid_day_max is 587 m, of the exponential topsides 1.0 to 1.5 km at 0.5 %).

**What it says.**

1. The range term is small.  Independent range errors cost a sigma of one tenth
   to one fifth of the range sigma at the reflection level, in agreement with
   the 0.15 of the interface note.
2. The starting value dominates on four of the six Chapman profiles.  An error
   `delta f_0 / f_0` moves a reflection level by about the e-folding height of
   the plasma frequency times that fraction: for the exponential topside, whose
   e-fold is 2H = 300 km, 0.5 % is 1.5 km at the first level; the median over a
   Chapman profile's levels is 12 m to 0.6 km at 0.5 %.  The tracker's own bound
   of half a step, 2.5 % at a 5 % step, is five times that.  The two
   profiles where the range term wins (mid_day_min, mid_night_min) are those
   where the plasma frequency falls steeply with height at the spacecraft.
3. **Route two's 100 m.**  With a starting value good to 0.5 %, 69 % of the
   Chapman levels are within a factor of two of 100 m (50 to 200 m), the median
   is 114 m, and five of six cases have a median in that band (high_night, at
   603 m, does not).  With the tracker's stated bound as a uniform distribution
   53 % are, median 189 m; with it as one sigma 30 %, median 323 m.  The 100 m of
   the trade study therefore stands if the starting plasma frequency is known to
   about 0.5 %, which the tracker's trace-floor rule does not deliver; an in-situ
   probe or a better onboard `f_N` would.  This is the first thing P1b must
   settle, with the independence of the `f_0` error between two passes, which
   decides whether the term cancels or adds in route two's difference.

**Linear against Monte Carlo** (`sigma_MC / sigma_lin`, share of levels within
10 %, 200 draws):

| Term | Result |
|---|---|
| Range errors | 91 to 100 % of levels within 10 % on every case, worst ratio 0.87 to 1.14.  This is the sampling error of a standard deviation of 200 draws (about 5 % per level); the linear propagation is right |
| Start, 0.5 % | 100 % within 10 % on five of six Chapman cases and on all exponential ones; eq_evening_max has its top six levels (11.1 to 11.9 MHz, within a few steps of the peak) 11 % low, worst ratio 0.89 |
| Start, half a step as a normal sigma | The Monte Carlo is 0.73 to 0.82 of the linear sigma on every case.  The cause is the truncation: a sigma of half a step puts 12 to 19 % of a normal above the first sounding, where no echo could come from, and those draws are rejected.  The linear sigma is an upper bound here, by about a quarter |

The exit criterion of P1a, linear within 10 % of the Monte Carlo on every
Chapman case, is met for the range term and for a starting-value sigma that is
small against the first lamina (0.5 %), except for those top levels of
eq_evening_max; it is not met, and cannot be, for a starting-value error as wide
as the first lamina, where the inversion is nonlinear (the group path per metre
of the first lamina goes as the inverse root of its width) and the distribution
is bounded.  For that case P1b should propagate the start by quadrature over
the bounded interval, not by a derivative.

## Not checked

* No tracker in the loop: the range sigma is constant per sounding and
  independent; the tracker's own `range_sigma_m` is not calibrated (D2), and
  residuals may be correlated along the trace.
* The noise-free trace is inverted at a start half a step below the first
  sounding, so the profile carries the start's bias (a lamina-width effect) that
  this table does not show; it is a bias, in Phase 1b's table.
* The Jacobian by finite differences costs `2 n` solves (a few seconds for 100
  levels); the frozen-field form is cheaper and agrees to a few parts in a
  thousand on a constant-field case, but is not used by default.
* Whether the frequency term is negligible, and whether the Gaussian first-order
  covariance is the right object near the cusp, are P1b checks.
* The geometry tags (I8) use the platform state's epoch; the sweep centre is
  the same epoch in the pipeline today.
