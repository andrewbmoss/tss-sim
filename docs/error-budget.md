# The error budget of the retrieved profile (WP6 Phases 1a and 1b)

Status: Phase 1a 2026-12-01 (the random part); Phase 1b 2026-12-02 (the
range-sigma calibration, the starting value by quadrature, the bias budget, SCI-18
and the full-chain Monte Carlo: last section).  Code:
`src/tss/l4_retrieval/error_budget.py`, `range_sigma.py`, `bias_table.py`.  Plan:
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

## Not checked in Phase 1a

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

## Phase 1b (2026-12-02): calibration, starting value, biases, SCI-18, Monte Carlo

The numbers in this section are with the P4 tracker.  Its reference folders are
superseded (2026-12-05) and kept in place; the current numbers, with the tracker
corrections on by default, are in the last section.

Branches, stacked: `claude/wp6-p1b-harness`, `-calibration`, `-f0`, `-bias` (with
step 5, SCI-18), `-mc`, `-docs`.  Every number below is from a `--strict` run from a
clean tree; the reference folder and commit are given with each.

### The harness

`tss study wp6_campaign` (`data/reference/wp6_baseline`, e084036): the six Chapman
profiles x seeds 1 to 5, clutter on and off, and the WP4 P6 sample of 400 ISIS-1
records (seed 20261105), clutter on and off: 860 chain runs, 15.9 min on 17 workers.
It keeps the tracker's samples (range, truth range, SNR, quality, sigma) and the
levels (height, truth height at matched density, the sigma terms).  The
uncertainty switch on changes no score against the `wp4_m2_*` references.  A
`levels_hook` lets a study add columns per level.

### The range sigma (D2)

`tss study wp6_sigma_calibration` (`data/reference/wp6_sigma_calibration`, af8624a),
on the 22,455 traced samples of the harness.  The tracker's sigma is a formula; the
residual against the truth virtual range has a robust sigma 7.6 times it (median
tracker sigma 436 m) and a median of -3.8 km (the trace reads short).  Scale by
quality group: clean 5.2, blended 6.8, low confidence 10.5, spread 11.1, over span
17.6, cusp 25.7, track only 92.4; by SNR band inside a group (clean 10.7 below
15 dB to 2.0 above 35 dB).  Lag-1 correlation 0.47 (lag 2: 0.33), above the plan's
0.3, so `range_covariance_m2` carries the band `sigma_i sigma_j rho^|i-j|`.  The
table was installed as `config/uncertainty/range_sigma.yaml` (byte-equal to the run's
output, a test holds it so) and read by `resolve_calibration("default")`; since
2026-12-05 the installed table is `trk_sigma_calibration`'s, with rho 0 (last section).  It
depends on what it was fitted on: fitted on Chapman alone it puts 31 % of the
ISIS-1 residuals within one sigma, fitted on ISIS-1 60 % (a normal gives 68 %).

### The starting value

`tss study wp6_f0` (`data/reference/wp6_f0`, 3a445fb).

* Error of the onboard start over the 860 runs: within half a step in 80 %,
  median 4.5 kHz, 5th to 95th -60 to +140 kHz.  The lowest-trace fallback (136
  runs) is above the truth in 91 % and within half a step in 25 %.
* Two passes: 160 pairs of ISIS-1 records at 1 and 4.4 min, correlation 0.09 and
  0.11, var(e1-e2)/(var e1 + var e2) 0.91 and 0.90.  The errors are independent,
  so they add in route two's difference.
* The start is bounded, and over a half-step bound the inversion is nonlinear: the
  derivative overstates the term by 20 to 35 %.  `f0_method` `uniform_quadrature`
  or `normal_quadrature` (truncated at the first sounding) agree with a 200-draw
  Monte Carlo to 10 % on all twelve cases; the default in the studies is
  `normal_quadrature`.
* sigma_z by f0 accuracy and range sigma: section (d) of the summary.  With the
  calibrated range sigma (2.24 km: 435 m times the clean scale) the range term
  dominates (347 m median at 0.1 %).

### The bias budget

`bias_budget_m` (`l4_retrieval/error_budget.py`) gives seven signed terms, each a
height shift of every point: `leading_edge`, `dispersion_smear`, `mislabelling`,
`trace_quality`, `lamina_law` (unsigned), `starting_value`, `uncorrected_doppler`.
An eighth, `first_lamina`, was added on 2026-12-07 and is zero unless its switch is on
(section "WP6 first-lamina plan").  A ninth, `field_model` (unsigned), was added the same day by WP6 Phase 3 and is
also zero unless its switch is on (last section).
`BIAS_COMMON_MODE` lists the terms WP6 expects to cancel between two passes (`field_model` joined the first three in
Phase 3).  `UNSIGNED_BIAS_TERMS` lists the two magnitudes, `lamina_law` and `field_model`, which never enter a
predicted bias.  With
`bias=True`, `with_uncertainty` writes `flags["bias_budget_m"]`, the per-level terms
and `flags["alt_sigma_total_m"]` (random and bias terms in quadrature; a convenience
for SCI-18, not a variance).  The range terms carry the minus sign of
`z = h_s - depth` (fixed in 5f2e320, with a test against an actual inversion).
The inputs come from `tss study wp6_bias` (`data/reference/wp6_bias`, ea875c1),
installed until 2026-12-05 as `config/uncertainty/bias.yaml` (now `trk_bias`'s, last
section): leading-edge share of the range bias
0.46 (dispersion smear 0.54); the lamina law as a magnitude of 964 m (the median
over the six Chapman profiles of the exact-trace rms error; no depth slope the
data support).

The same study remeasured the steady +4.5 km of the TV's `tab:fieldinversion`.
It is not steady on the current chain: +2.4, +2.3, +1.0, +5.0, +2.7 km at latitudes
0 to 80, against 0.1 to 0.4 km for the exact trace with the tracker's start.  The
dispersion smear contributes -0.8 to +5.1 km by latitude.  The strict
`field_inversion` rerun is `data/reference/field_inversion_current` (3cde110).
Noise-free pairs (a layer moved up 0.4 to 8 km): the error of the difference of
heights is 1.7 km rms with the tracker's start and 62 m with the true start.

### SCI-18 and the coverage

**Decided at G1 (Andrew, 5 December 2026).**  SCI-18 is a statement of the tails.
The criterion: an uncertainty is delivered for every point, and the coverage is
stated with its tails.  There is no band and no pass or fail on the coverage; the
band 0.60 to 0.76 proposed for G1 is withdrawn.  (The date is UTC; it was the
evening of 4 December in Utah.)  Rev H is edited in place (amended 2026-12-04,
Andrew's choice of an edit over a new revision): the SCI-18 verification in the
requirement document's section 6.5 and the SRM, and SW-01, now state this.  No
threshold, goal or sense changes; `srm_catalog.yaml` is regenerated from the
workbook (`docs/requirements-traceability.md`).

L5 `sigma_coverage_metrics` reports `sigma_delivered_for_every_point`, which
`requirements.yaml` scores (sense `bool`: a profile with no total sigma at some
point fails), and the coverage, which it carries in the assessment's errors and
does not score: `height_coverage_1sigma` and `height_coverage_2sigma` (shares of
points whose height error at matched density is within one and two
`alt_sigma_total_m`), `height_beyond_3sigma`, and
`height_outside_1sigma_high_share` (of the points outside one sigma, the share
that lie too high), with the random-only and density forms beside them.

The P1b figures, superseded by the tracker fixes (below; `trk_both_coverage`):
`tss study wp6_coverage` (`data/reference/wp6_coverage`, 3cde110), total sigma,
quadrature start:

| Set / clutter | Points | Within 1 sigma | Within 2 sigma | Random only |
|---|---|---|---|---|
| Chapman / off | 530 | 0.73 | 0.98 | 0.20 |
| Chapman / on | 463 | 0.43 | 0.96 | 0.27 |
| ISIS-1 / off | 10,598 | 0.38 | 0.75 | 0.26 |
| ISIS-1 / on | 10,747 | 0.39 | 0.73 | 0.30 |

The Chapman figure checks the calibration (those runs were in the fit); ISIS-1 is
the independent test.  The errors are skewed high and the tails are heavy (within
2 sigma 0.73 to 0.75 against 0.95).

The statement with the defaults (`trk_both_coverage`, quad_half_step, total sigma;
the tails from its z-score histogram, `wp6_coverage.tails_from_histogram`):

| Set / clutter | Points | Within 1 sigma | Within 2 sigma | Beyond 3 sigma | Too high, of those outside 1 sigma |
|---|---|---|---|---|---|
| Chapman / off | 535 | 0.84 | 0.98 | 0.011 | 0.64 |
| Chapman / on | 464 | 0.63 | 0.93 | 0.011 | 0.86 |
| ISIS-1 / off | 10,777 | 0.59 | 0.80 | 0.122 | 0.86 |
| ISIS-1 / on | 10,855 | 0.44 | 0.72 | 0.161 | 0.73 |

A normal error would put 0.68 within one sigma, 0.95 within two and 0.003
beyond three.  On ISIS-1 the sigma is too small and the tails are heavy: 12 to 16 %
of points lie beyond three sigma, and most of the points outside one sigma lie too
high.  The pinned `trk_both_coverage` summary still has the band column of the
proposal; the study now reports the tails in its place.

### The full-chain Monte Carlo and route two

`tss study wp6_mc` (`data/reference/wp6_mc`, 8ee5f52): the six Chapman profiles,
clutter on and off, 100 noise seeds each (101 to 200), 1,200 runs, 17.8 min.

* (A) Spread over the seeds of the height at twelve plasma frequencies against
  the calibrated range term: ratio 0.81 to 1.27 in eight of twelve cells; 0.06 and
  0.07 where noise barely moves the heights; 7.5 and 12.8 where the start varies
  between seeds.  The tracker's own sigma is 6 to 27 times too small.  A noise
  Monte Carlo sees only the error that changes between seeds: the repeated part
  is 0.8 to 5.8 km rms.  The calibrated sigma describes error across profiles, and
  the coverage is its test.
* (B) The lag-1 band raises sigma_z by 45 to 47 %: the independent-error table of
  `wp6_f0` (d) was optimistic.  With the band, at the calibrated range sigma,
  sigma_z is 490 m (true f0), 545 m (0.5 %), 552 m (tracker's start), and
  sigma_w = sqrt(2) sigma_z / dt at 1, 2, 4.4, 8.7 min is 11.5, 5.8, 2.6, 1.3 m/s
  (true f0) and 13.0, 6.5, 2.95, 1.5 m/s (tracker's start), against 2.4, 1.2,
  0.54, 0.27 m/s for the trade study's 100 m.  The 100 m needs f0 to about 0.5 %
  and a range error well under the calibrated one (300 m and 0.5 % give 127 m).
  Route two's vertical drift from retrieved heights is limited by the retrieval;
  the starting-frequency error is bounded and reported for mission designers
  (decision of 3 December 2026: an in-situ plasma-frequency probe probably needs
  more than a 6U spacecraft).  A better onboard f_N is a tracker item.

### Not done in Phase 1b

* The frequency term check (perturbing the soundings by the INS-02 accuracy).
* The field term (WP6 P3), depletion crossings, the mid-latitude-night coverage gap.
* A bias table that follows the ISIS-1 tail.

## With the tracker fixes on (2026-12-03; on by default since 2026-12-05)

Phase 1b found the trace reading 3.8 km short and two wrong starts in the Monte
Carlo.  The tracker options `edge_policy: centroid` with `dispersion_correction`
(fix 1) and `f0_check` (fix 2) address both (`docs/tracker.md`, last section).
With both on, every Phase 1b study was rerun strict at f8bcf56 into
`data/reference/trk_both_*` (the Phase 1b references above are unchanged):

* Calibration (`trk_both_sigma_calibration`): median residual -3.8 km to -66 m,
  scale 7.6 to 2.5 (clean 5.2 to 1.2), lag-1 correlation 0.47 to 0.12, so no band.
  The tails do not shrink with the core: beyond 3 sigma 11.7 to 21.4 % (clean),
  within 2 sigma 0.81 to 0.74 pooled.
* Starting value (`trk_both_f0`): rms 6.0 to 1.65 steps, within half a step 0.80
  to 0.87.
* Bias budget (`trk_both_bias`): leading-edge share 0.46 to 0.00; whole-chain
  steady bias -0.7 to +3.3 km by latitude (+1.0 to +5.0 km before).  With the
  instrument's dispersion switched off the correction over-corrects by 0.7 to
  1.5 km, as it should.
* SCI-18 (`trk_both_coverage`, quad_half_step, within 1 sigma): Chapman off 0.84,
  on 0.63; ISIS-1 off 0.59, on 0.44 (0.73, 0.43, 0.38, 0.39 before).  Stated with
  its tails since G1 (above).
* Monte Carlo (`trk_both_mc`): the wrong-start cells go from 12.75 and 7.49 to
  1.33 and 2.63, and the total error falls in 10 of 12 cells, but the smaller
  calibrated sigma is now below the seed-to-seed spread by 1.3 to 2.9 in 10
  cells.  Route two: sigma_z 75 m (true f0), 140 m (0.5 %), 192 m (tracker's
  bound), sigma_w at 4.4 min 0.40, 0.75, 1.03 m/s; optimistic by the factor of
  about 2 just named.

### On by default (2026-12-05): the installed tables and the current references

Andrew turned the fixes on by default (8d00df5).  The defaults reproduce
`trk_both_campaign` (60 of 60 strict runs in `trk_default_check_campaign`), so the
`trk_*` folders are the current references and `data/reference/README.md` lists
them with the superseded ones.

* `config/uncertainty/range_sigma.yaml` is reinstalled (8a5dee0) from
  `trk_sigma_calibration` (8d00df5, a strict rerun on `data/reference/trk_both_campaign`;
  its body equals `trk_both_sigma_calibration`): global scale 2.55, clean 1.15,
  **rho 0**.  The lag-1 correlation, 0.12, is under the 0.3 that carries a band, so
  `range_covariance_m2` is diagonal and the range errors are independent from one
  sounding to the next; `error_budget` takes rho 0 as no band, and the band
  discussion above applies to the P4 tracker only.
* `config/uncertainty/bias.yaml` is reinstalled from `trk_bias` (8d00df5):
  leading-edge share 0 (clean Chapman median -19 m, 601 samples; +655 m with the
  instrument's dispersion off, the correction acting on an echo with no lag), lamina
  law 964 m.
* The starting value at the installed calibration (`trk_f0`, 8a5dee0, part (d)): with
  the range sigma of 502 m per sounding (435 m times 1.15) sigma_z is 83 m at 0.1 %,
  140 m at 0.5 %, 216 m at 1 % and 386 m at 2.5 % (2241 m and 347 to 495 m before);
  at 300 m it is 127 m at 0.5 %, unchanged.  Parts (a) to (c) equal `trk_both_f0`.
* `field_inversion` at the new defaults (`trk_field_inversion`, 8a5dee0): whole chain,
  ordinary echo, magnetoionic rms 1.4 to 4.0 km (mean -0.5, -0.3, -0.7, +3.3, +1.1 km
  at 0 to 80 degrees), field-free 2.8 to 25.3 km.
* Unchanged in kind: the calibrated sigma is under the seed-to-seed spread by 1.3 to
  2.9 in 10 of 12 Monte Carlo cells, so route two's sigma_z is optimistic by about 2;
  the ISIS-1 coverage is 0.44 within one sigma with clutter on (stated with its
  tails since G1); the cusp and track-only
  samples still read 3.8 and 19.7 km short.

## To the peak: NmF2 and hmF2 (WP6 Phase 2, 2026-12-06)

The retrieval stops where the trace stops: at the lowest O sample the tracker keeps, which is 0 to 120 km
above hmF2 depending on the ionosphere (59 km at mid-latitude night).  Phase 2 closes that gap with a model
and says how far to trust the model.  Andrew's decisions of 6 December 2026 (D3 = B) are the specification:
the completion lives in L4 (`tss.l4_retrieval.peak`), not in the tracker, so no L3 sample, no cusp or
trailing-point rule, no M2 number and no `trk_*` reference can move.

### What is delivered

`complete_to_peak(profile, ionogram, *, model="chapman", fo_source="cusp")` returns the profile and a
`PeakEstimate`.  `attach_peak` is the form the pipeline uses (`Pipeline(peak=...)`, off by default and absent
from the manifest when off): the measured profile is returned unchanged with the estimate in
`flags["peak"]` and the model points in `flags["peak_completion"]`.  The estimate carries NmF2, hmF2 and the
topside scale height Hp, each with a sigma, the source of foF2 (`cusp`, `ground`, `none`) and the flags below.
Where a completed profile is built, the added points are model-derived: `flags["model_derived"]` is a mask,
`alt_cov_m2` is `None` for them, and L5 strips them (`measured_part`) before any span score, so the
completed segment never enters SCI-05, SCI-07 or SCI-18.

### The model, and how it is fitted

* The layer is the alpha-Chapman form, `Ne = Nm exp(0.5 (1 - z - e^-z))`, `z = (h - hm) / (Hp / 2)`, with the
  topside scale height free.  The exact Chapman trace recovers NmF2 to 1e-3 relative and hmF2 to 0.1 km in the
  unit tests, from the profile and from the field-free trace inverted by the lamination code.
* The parabolic layer is fitted as well, to the lowest `spread_n_fit` (6) points, and the difference between
  the two is the model error.  It is added in quadrature to the hmF2 and NmF2 sigma.
* The fit is generalised least squares in height: the densities are exact (they are the sounding frequencies)
  and the heights carry the error.  The window covariance uses the per-point total sigma
  (`alt_sigma_total_m`, independent from point to point) with the f0 term common to all points.  The dense
  `alt_cov_m2` is not used: it is a random walk and gives a chi-square that is not the model's.  The sigma is
  inflated by the Birge ratio when chi-square per degree of freedom is above 1.
* foF2 enters as a Gaussian prior on ln NmF2, not as a hard value: the cusp fit's foF2 is good to a fraction
  of a sounding step when the trace reaches the layer and wrong when it does not (the first smoke had NmF2 18 %
  high and hmF2 100 km low in the equatorial evening profile, where a hard foF2 forced the layer through a trace
  that ran above it).  The posterior NmF2 is reported and the prior's NmF2 is kept as `nmf2_fo`.

### Where foF2 comes from

The tracker's cusp fit (`flags["tracker"]["cusp"]`) first; the ground-echo foF2 (`fo_from_ground_hz`) is the
cross-check and the fallback when the cusp is missing.  A disagreement of more than 5 % is flagged
(`fo_disagree`, `disagreement_fraction`).  The prior's sigma is a fraction of a frequency step plus a floor
(`fo_step_factor`, `fo_floor_frac`); a quality floor on the cusp fit's rms is `cusp_rms_max_m`.  **No floor is
set**: the 30-run data (below) do not support one.  The setting is in place and tested, default `None` (no floor).

### Large gaps

The gap is reported in metres and in scale heights (`gap_m`, `gap_scale_heights`); above one scale height
`large_gap` is set.  The estimate is never withheld: the sigma grows with the gap and with the model spread.

**`n_fit` is 8 from 22 December 2026** (12 before).  On data not used to choose it, the median absolute errors against the
scene truth went from 12 to 8 points: Chapman, clutter on, hmF2 6.5 to 4.7 km and NmF2 2.0 to 1.1 %; 365 held-out ISIS-1
runs, hmF2 58 to 54 km and NmF2 17 to 14 % (exploratory, not citable).  The results below, and every pinned peak result,
were made with 12 (`data/reference/README.md`).

### Results (strict runs, 6 December 2026)

`wp6_peak_chapman` (30 runs, 4b7f6d8) and `wp6_peak_isis1` (the same 30 and the 400-record ISIS-1 sample of
seed 20261105, clutter on, 430 runs in 13.5 min on 18 workers), both in `data/reference/`.

**Exit criterion, Chapman, clutter on: met.**  hmF2 median absolute error 4.8 km (target 20 km), NmF2 1.0 %
(target 15 %).  Without the mid-latitude night profile: 3.4 km and 0.8 %.

| Profile | hmF2 median abs (km) | NmF2 median abs (%) | median gap (km) | hmF2 within 1 (2) sigma |
|---|---|---|---|---|
| mid_day_max | 0.9 | 0.1 | 7.5 | 0.80 (0.80) |
| mid_day_min | 1.9 | 0.4 | 2.6 | 1.00 (1.00) |
| smoke | 1.3 | 0.3 | 24.5 | 1.00 (1.00) |
| high_night | 6.9 | 3.8 | 28.2 | 0.80 (0.80) |
| mid_night_min (reported apart) | 5.3 | 1.2 | 50.2 | 1.00 (1.00) |
| eq_evening_max | 97.4 | 17.1 | 0.0 | 0.20 (0.60) |
| all six | 4.8 | 1.0 | 6.7 | 0.80 (0.87) |

* **The errors are not driven by the gap.**  `docs/figures/wp6_peak_errors.png`: the 50 km gap at mid-latitude night
  gives 5.3 km, and the large errors have a gap of zero, which is a contaminated or wrongly started trace and not
  an extrapolation.  The equatorial-evening profile fails on all five seeds (hmF2 -97 km, NmF2 +17 %): the spread-F
  clutter beyond penetration puts the top of the O trace above foF2, and the model cannot tell.  Three single runs
  are far out as well (mid_day_max seed 3, -43 km; mid_night_min seed 3, -94 km; high_night seed 4, -169 km and
  NmF2 +110 %), again with the trace at fault; the ground foF2 does not rescue them.
* **foF2.**  The cusp rms bands of the 30 runs have 1, 5 and 24 runs (1 to 2, 2 to 4, 4 km and over), too few to set
  a floor: the cusp foF2 is good to 0.01 and 0.18 % in the two lower bands and 3.0 % (q90 12 %) above 4 km, the
  ground echo's 3.3 % (q90 17 %).  **No cusp quality floor is set** (`cusp_rms_max_m` stays `None`).  Using the
  ground foF2 in place of the cusp gives hmF2 3.0 km and NmF2 0.5 % medians against 4.8 km and 1.0 %, a choice for
  Andrew.
* **Sigma.**  The model-spread weight sets the coverage: hmF2 within 1 sigma is 0.33 at weight 0 (median sigma
  3 km), 0.57 at 0.1 (9 km), 0.67 at 0.25 (11 km) and 0.80 at 1 (39 km), so weight 1 is the only setting near a
  one-sigma coverage and is kept.  The parabolic layer alone is 146 km off, so the spread is a real model error.
  The sigma is large at night (110 to 190 km median) because the two models differ most there.
* **Fit window.**  `n_fit` 8 to 24 changes the Chapman medians by under 0.2 km; 6 gives 3.2 km and 2.3 %.

**ISIS-1 (400 records, clutter on).  Truth is IRI's peak, in a cap that the scene builds, and the numbers are
about that construction.**  In `MeasuredTopside` the profile below the lowest scaled point is a Chapman layer
joined to it, whose peak height is IRI's value but at most 30 km under the lowest scaled point and whose peak
density is 1.15 times the lowest scaled density or IRI's foF2, whichever is larger.  The cap is pinned in 363 of
the 400 runs.  The archive carries no scaled F2 parameter: the SPDF page calls the CRC profiles manually scaled,
but the README of `crc_ne_profile_ascii` says they are computed by Jackson's method and that the header's
ln(NmF2) and hmF2 are IRI values.  Against that truth: hmF2 median absolute error 57 km (q90 205 km), signed
-48 km; NmF2 18.6 % (signed +12.4 %); 392 of 400 estimated; hmF2 within 1 (2) sigma 0.41 (0.62), NmF2 0.21
(0.36).  By plasma frequency at the spacecraft: 0 to 1.5 MHz 45 km and 18.9 %; 1.5 to 2.5 MHz 58 km and 17.9 %;
2.5 to 4 MHz 54 km and 12.5 %; 4 MHz and over 166 km and 46 % (59 runs; the estimate is 150 km under the cap,
with the fit at a bound in 47 % and a chi-square per degree of freedom above 4 in 44 %).  Low-latitude day at
high solar activity is the worst stratum (106 runs, 129 km, 59 %).  The fit is at a bound in 20 % of the ISIS-1
runs and `poor_fit` marks them, so the failures are flagged.  The measured topside is not alpha-Chapman in shape
and the lowest retrieved points include the join to the cap, so an alpha-Chapman fit to them extrapolates to a
peak that is too low and too dense.  There is no exit target on ISIS-1.  What the ISIS-1 numbers do not say is
how well a real F2 peak is recovered: that needs a scaled peak, which the archive lacks (the options are TOPIST
or tracing the F2 cusp on the CDF ionograms, new work).  Sensitivity on ISIS-1: `n_fit` 6 gives 55 km and 15.7 %,
24 gives 86 km and 28.9 %; `spread_weight` 1 is the best coverage (0.41 within 1 sigma, 0.16 at weight 0);
the ground foF2 changes the medians by 1 km.

### Limits (stated, not hidden)

* **No covariance between hmF2 and the retrieved heights.**  hmF2 is estimated from the same points that the
  profile's heights come from, and a common height error moves both; the estimate's sigma and `alt_cov_m2` are
  separate and no cross term is delivered.  A user who combines hmF2 with the profile (an integral to the
  peak, say) double-counts the shared part.  Decided by Andrew (D3 = B, item 4).
* Chapman and parabolic are the only layers.  ISIS-1 and IRI have a flatter or a double topside; the spread
  between the two models is the allowance, and scoring on ISIS-1 and IRI profiles measures it.
* **The ISIS-1 truth for the peak is IRI's.**  The archive file carries one hmF2 and NmF2 per record and they
  are IRI's; there is no scaled peak.  Every ISIS-1 table says so; the span scores and the Chapman scores do
  not depend on it.  In `wp4_dispersion.MeasuredTopside` the peak is capped at the lowest point less 30 km
  where IRI's lies below; the study counts those records.
* SCI-01 is scored as a capability (an NmF2, an hmF2 and a scale height, each with a sigma, delivered);
  the errors are reported like SCI-18's.  SCI-05's 15 % and SCI-07's 20 km are the Phase 2 exit targets in
  the study (hmF2 median 20 km, NmF2 15 %, Chapman, clutter on) and **add no threshold**.  Rev H and the SRM
  were amended in place on 2026-12-07 for the SW-01 status line only (it now says NmF2 and hmF2 are implemented and
  scored as errors, with ISIS-1 against IRI's peak); no threshold, goal or sense changed.

### New L5 metrics

`coverage_gap_m` (lowest measured point above the true hmF2, zero if the trace reaches it),
`nmf2_error_fractional` and `hmf2_error_m` (signed, estimate less truth), with `nmf2_zscore`,
`hmf2_zscore`, `peak_gap_scale_heights`, `peak_scale_height_error_fractional` and
`peak_estimate_delivered`.  The first three are in `CARRY_IN_ERRORS`: carried and not scored.


## The scaled-F2 test on ISIS-2 (WP6, 2026-12-07)

Phase 2's ISIS-1 numbers (`wp6_peak_isis1`) are against IRI's peak because that archive has no scaled F2.  ISIS-2
does: TOPIST (B. W. Reinisch and colleagues, University of Massachusetts Lowell) scaled the ISIS-2 ionograms of the
GSFC digitisation (R. F. Benson), fitted a profile to the O trace and wrote a file per ionogram with its foF2 and
hmF2.  The study `wp6_scaled_f2` puts the Phase 2 estimator against those (strict run
`data/reference/wp6_scaled_f2`, tree at commit f46049f, 77 s).  Data: `docs/data-sources.md`.  **Read the numbers as
differences between two inversions of one trace, not as errors against truth.**  TOPIST is a cusp fit too: its hmF2
is the peak of a function it fitted to the scaled trace, and its foF2 is read from the cusp, or extrapolated where
the trace stops short of it.  Ours is also a fit through the lowest retrieved points.  When the two agree that is
not proof, and when they disagree one of them or both are wrong; the test cannot say which.

### The passes

160 TOPIST files, 40 for each of four station-years (Ottawa 1976 and 1979, Resolute Bay 1975, Quito 1978), taken
evenly down the name-sorted listing before any file was read.  The readout station in a file name is where the tape
was recorded, not where the satellite was; classes come from each file's own latitude and solar zenith angle
(latitude under 25 degrees low, under 60 mid, else high; zenith under 90 day, up to 100 twilight, else night).
Selection looks only at the TOPIST file and never at our code's result: conclusion code 0, quality 2 or 3, a scaled
foF2 and hmF2, and at least 10 O points.  **46 pass** (quality 2: 27; quality 3: 19); 104 fall to TOPIST's own error
or warning codes, 6 to too few O points, 4 to quality 0 or 1.  By class: low/day 10, low/night 8, low/twilight 1,
mid/day 16, mid/night 2, mid/twilight 3, high/day 4, high/twilight 2.  The list, with the SHA-256 of each file, is
`wp6_scaled_f2_selection.csv`.

### Stage A: TOPIST's own O trace through our inversion and peak step

TOPIST's scaled O trace is the trace; the field is the dipole TOPIST used (its gyro-frequency and dip); the start is
its plasma frequency at the satellite; the per-sample range sigma is `sqrt((15 km)^2/12 + spread^2)` (the ISIS-2
range cell and TOPIST's reported spread: an assumption of this study, not a calibration); the uncertainty switch is
on, with no bias terms.  Four variants of the same passes: `as_scaled` (TOPIST's foF2 in the place of the cusp's),
`free_fo` (no foF2), `consistent_trace` (the samples TOPIST's own function does not reproduce taken out) and
`roundtrip` (the trace TOPIST's own profile implies, so TOPIST's profile is the exact truth of the case).

`as_scaled`, ours less TOPIST's, median [Q1, Q3].  Reach is the top of the trace over TOPIST's foF2.  The profile
column is our height less TOPIST's at the same plasma frequency (positive: ours is higher, nearer the satellite),
median over passes of each pass's median.

| Group | Passes | hmF2 (km) | hmF2 sigma, median (km) | hmF2 within 1 (2) sigma | NmF2 (%) | profile (km) |
|---|---|---|---|---|---|---|
| all | 46 | -8.7 [-109.2, +64.7] | 331 | 0.76 (0.85) | -29.2 [-67.5, 0.0] | +24.1 |
| day | 30 | -20.0 | 164 | 0.67 (0.80) | -20.3 | +26.7 |
| night | 10 | +44.1 | 554 | 1.00 (1.00) | -61.5 | +16.8 |
| twilight | 6 | +2.4 | 852 | 0.83 (0.83) | -76.2 | +43.6 |
| low latitude | 19 | +15.4 | 412 | 0.95 (0.95) | -54.9 | +9.0 |
| mid latitude | 21 | -31.9 | 145 | 0.62 (0.81) | -4.7 | +40.9 |
| high latitude | 6 | -24.3 | 135 | 0.67 (0.67) | -1.9 | +59.0 |
| quality 3 | 19 | -21.7 | 376 | 0.84 (0.95) | -49.7 | +10.4 |
| quality 2 | 27 | +27.3 | 315 | 0.70 (0.78) | -22.9 | +53.6 |
| reach 0.9 or more | 6 | +66.2 [+57.7, +109.6] | 21 | **0.00 (0.00)** | 0.0 | +100.2 |
| reach 0.6 to 0.9 | 7 | -26.0 [-91.8, +23.0] | 98 | 0.71 (0.86) | 0.0 | +60.4 |
| reach under 0.6 | 33 | -21.7 [-126.7, +34.1] | 450 | 0.91 (1.00) | -60.4 [-75.4, -24.2] | +11.8 |

* **The sigma is wide where it is right and narrow where it is wrong.**  Over all 46 the median sigma is 331 km and
  three quarters of the hmF2 differences fall inside it, which says little.  Where the trace reaches the cusp (6
  passes) the sigma is 21 km, ours is 66 km higher than TOPIST's, and none is within 2 sigma.  That is the case the
  estimator was built for, and the one in which it fails.
* **The profile is higher than TOPIST's, and the cause is ours, not TOPIST's trace.**  The `roundtrip` variant
  has the offsets without any scaled trace: with TOPIST's own profile as the exact truth, the median profile offset
  is +29.9 km, and in the 6 passes whose trace reaches the cusp hmF2 is +73.0 km [+33.3, +92.9] with a sigma of 22
  km, none within 2 sigma, and the profile offset +92.6 km.  So the lamination model's linear first step, from the
  plasma frequency at the satellite to the first detected frequency, is what is wrong, and it is wrong more the
  farther the first O sample is above f_N at the satellite.  The median profile offset (`as_scaled`) is 11.6 km when
  the first sample is under 1.2 f_N (11 passes), 17.2 km from 1.2 to 1.6 (25 passes) and **85.6 km at 1.6 and over
  (10 passes)**, where hmF2 coverage is 0.40 within 1 sigma (0.60 within 2) and the profile points within 1 sigma are
  0.00.  The sigma carries the half-step uncertainty of the starting frequency and nothing for this.  A subdivided
  or exponential first step, or a first-step sigma that grows with the frequency jump, would be the remedy; neither
  is made here, because it changes the L4 model and is Andrew's decision.
* **`consistent_trace`** (the samples TOPIST's own function does not reproduce taken out; 45 of 46 passes are estimated, one
  being left with too little) leaves the picture unchanged: hmF2 median -2.4 km, profile +25.3 km, reach 0.9 or more +74.7 km with
  0.17 coverage.  The few samples TOPIST's function does not follow are not the cause.
* **NmF2.**  With TOPIST's foF2 as the prior, the NmF2 difference is 0 in the 13 passes whose trace reaches 0.6
  foF2 or more.  In the 33 whose trace stops under 0.6 foF2 it is -60.4 % [-75.4, -24.2] in spite of the prior: 31 of
  the 33 fits sit at a bound and 28 are flagged `poor_fit`, so the prior does not hold the peak where the profile
  stops far under it.  TOPIST's foF2 is an extrapolation in those passes as well, which makes this two
  extrapolations disagreeing.  The NmF2 agreement in the other 13 is the prior agreeing with itself.  Without the
  prior (`free_fo`) the NmF2 difference is -37.1 % [-73.5, +8.5], the median hmF2 sigma is 3400 km and the hmF2
  difference is -73.4 km [-135.5, +32.5]: the trace alone says nothing about the peak.
* By light and by station (a readout site, not a location) the differences are as the table: at night ours is
  higher (+44 km, 10 passes) and by day lower (-20 km, 30 passes), with the sigma at night (554 km) covering it;
  Ottawa -31.9 km, Quito +15.4 km, Resolute Bay +26.9 km.  Low latitude has the smallest profile offset (+9.0 km)
  and the widest sigma; mid and high latitude the largest offsets (+41 and +59 km) and the narrowest sigma.

### Stage B: the tracker on the ionogram (not workable as built)

An OS2 reader (`tss.data.isis_os2`, checked against the TOPIST file made from each ionogram) and an adapter
(`tss.l3_signal.isis_tracking`) let the WP4 tracker run on the ionogram image: each scan line is a column with its
own noise scale (the film transfer curve is unknown, so 5.57 dB is assumed for the lower-half spread), the cells hot
in every column removed, a detector report at 10 dB, the dispersion and rate-search corrections off (they model a
swept echo), the metre-scale settings set to the 15 km cell, and the **ground-echo branch off**, because on these
ionograms it takes a timing stripe at about 1665 km for the ground echo and caps the O trace near 1.45 MHz.  Run on
the first selected pass of each of the eight classes (a rule that does not look at results), it finds some of
TOPIST's O trace and not enough to invert:

| Pass | Class | TOPIST O samples | tracked O (X) | O within one cell | O or X within one cell | f_N tracker / TOPIST (MHz) | cusp foF2 tracker / TOPIST (MHz) |
|---|---|---|---|---|---|---|---|
| 1975262T073847 | low/night | 79 | 185 (26) | 0.11 | 0.16 | 0.50 / 1.38 | 10.1 / 5.2 |
| 1975262T174015 | high/twilight | 63 | 74 (151) | 0.00 | 0.05 | 0.50 / 1.16 | 2.3 / 3.5 |
| 1975263T182406 | high/day | 59 | 182 (34) | 0.27 | 0.27 | 0.51 / 1.34 | 8.8 / 4.2 |
| 1976081T205850 | mid/day | 159 | 456 (72) | 0.18 | 0.18 | 0.50 / 0.78 | 25.5 / 4.9 |
| 1976270T015342 | mid/night | 30 | 203 (31) | 0.37 | 0.37 | 0.51 / 1.07 | 7.7 / 3.8 |
| 1978032T141048 | low/day | 126 | 593 (10) | 0.23 | 0.23 | 0.52 / 1.13 | 25.6 / 10.2 |
| 1978215T230816 | low/twilight | 28 | 507 (30) | 0.00 | 0.00 | 0.50 / 1.10 | 20.5 / 7.5 |
| 1979018T232556 | mid/twilight | 25 | 626 (59) | 0.00 | 0.00 | 0.50 / 1.48 | 20.6 / 8.8 |

What blocked it, and what each item would need:

1. **The start.**  The tracker's f_N is the lowest column it was given (0.5 MHz) in every pass, whether found by the
   resonance rule or the trace floor: the resonance and near-range ringing at 0.5 to 1.5 MHz look like a trace that
   starts there.  A start rule that knows the resonance region (f_z, f_H, f_N, f_x, 2 f_H) rings and is not a trace
   is needed.
2. **The ground-echo branch.**  It needs a ground echo.  These ionograms carry none the tracker's rule can use and
   a timing stripe looks like one.  With it off, nothing stops the O trace at foF2 and it runs on into noise (cusp
   foF2 from 2.3 to 25.6 MHz against TOPIST's 3.5 to 10.2).  A stop-at-loss that works on this image, or a cusp
   model that can refuse, is needed.
3. **The O and X labelling assumes both modes are seen and that X is nearer.**  On a synthetic ionogram with one
   clean O trace and no X (`tests/unit/test_isis_tracking.py`) the tracker follows the trace, but labels its later
   part X (after about 2 MHz) because the self-consistency labelling gives the second trace to X.  On the real pass
   `1976081T205850` our forward model, fed TOPIST's O inversion, reproduces the X trace TOPIST scaled above about 2.4
   MHz, and there the X trace lies **farther** than O, against the tracker's ordering rule (X nearer).  An ordering
   rule that follows the forward model is needed.
4. **The amplitude scale.**  The 8-bit counts are scaled per column to the noise model the tracker assumes; that
   decides what 10 dB means, and the real transfer curve is not known.

No inversion or peak estimate is made from a tracked trace: with 0 to 37 % of TOPIST's O samples within a cell and a
cusp foF2 several times too high, it would not mean anything, and the Stage A numbers above already separate the
inversion from the tracking.  Beyond the four items, completing Stage B would need the OS2 ionograms of the other 38
passes (about 10 MB more; 8 of the 46 were fetched).

### Limits of this test

* TOPIST is a cusp fit too, and so is ours: agreement is not truth, and disagreement is not an error of ours.
* 46 passes from four station-years of 1975 to 1979 (one satellite); 33 of them have a trace that stops under 0.6 of
  TOPIST's foF2, where its scaled peak is itself an extrapolation.
* The per-sample range sigma is assumed, not calibrated, and the bias terms of the budget are not applied (there is
  no tracker to bias).  The coverage figures are conditional on both.
* The readout-station groups are tape sites and say nothing about where the satellite was.

### Technical Volume

No Technical Volume number changes.  New numbers a section could carry, from `data/reference/wp6_scaled_f2`: the
selection (46 of 160); the Stage A table; the first-step finding (profile offset by the ratio of the first O sample
to f_N, with the `roundtrip` check); and the Stage B outcome.

## WP6 first-lamina plan, step 1: how far the linear first lamina is exposed (2026-12-07)

`Plans/WP6_first_lamina_plan.md` (Dissertation repository) asks how much of the Phase 1, Phase 2 and ISIS-1 results is
exposed to the lamination's linear first step, from the plasma frequency at the spacecraft f0 to the first detected
echo f1, when f1 / f0 is large.  Step 1 is a measurement only: study `wp6_first_lamina`, strict run
`data/reference/wp6_first_lamina` (clean tree at e7c0ddb, 6 s).  No lamination, tracker, reference or number changed.

**What was used.**  (a) From the pinned `trk_both_campaign`: its level file gives f1 (the plasma frequency of the first
retrieved level under the spacecraft point, which is the lowest traced sample), its run file f0 (true and used), its sample file
the truth's own echoes, and its levels the height errors.  The 860 runs are 60 Chapman and 800 ISIS-1, and all 430 runs of
`wp6_peak_chapman` and `wp6_peak_isis1` are among them by run id (the `wp6_peak_inputs` files hold only the lowest 24
retrieved points, so they carry no f1).  (b) A synthetic sweep: exact profiles (the six Chapman classes at the campaign's
500 km and three exponential topsides), the L1 analytic tier with the magnetoionic group index (no noise, no instrument, no
tracker), the lowest echoes removed to set f1 / f0, the present magnetoionic lamination with the true f0 as the start, and the
completion to the peak given the true foF2 as a cusp with no error.  Positive is too high (nearer the spacecraft).

### (a) The exposure on the pinned runs

f1 / f0 with f0 the true plasma frequency at the spacecraft (f1 / f0 with the starting value used differs by 0.01 at the median):

| Group | Runs | Median [Q1, Q3] | At or above 1.2 | 1.6 | 2.0 |
|---|---|---|---|---|---|
| Chapman, clutter on (max 1.11) | 30 | 1.05 [1.03, 1.07] | 0 | 0 | 0 |
| Chapman, clutter off (max 1.05) | 30 | 1.01 [1.01, 1.05] | 0 | 0 | 0 |
| ISIS-1, clutter on | 400 | 1.06 [1.04, 1.10] | 23 (6 %) | 10 (3 %) | 5 (1 %) |
| ISIS-1, clutter off | 400 | 1.03 [1.01, 1.04] | 15 (4 %) | 10 (3 %) | 4 (1 %) |
| Phase 2 runs (clutter on) | 430 | 1.06 [1.04, 1.10] | 5 % | 2 % | 1 % |
| ISIS-1 with f_N at the spacecraft under 1.5 MHz (both clutters) | 230 | 1.04 | 13 % | 8 % | 3 % |
| 1.5 to 4 MHz | 452 | 1.05 | 2 % | 0.4 % | 0.4 % |
| 4 MHz or more | 118 | 1.02 | 0 | 0 | 0 |

* **Phase 1 and Phase 2 on the Chapman profiles are not exposed**: no run has f1 / f0 of 1.2 or more.  The synthetic sweep shows why that
  matters little at their own geometry: the largest ratio of the six classes is 1.11, and a class can reach 1.4 only if its foF2 is
  well above f0 (mid-latitude day).
* **The exposed ISIS-1 runs are failures, and they are not made by physics.**  Of the 23 clutter-on runs at 1.2 or more, 22 fail SCI-05 (above 0.15)
  against 32 of the 377 under 1.2 (92 % to 100 % across the three upper bands against 8 %), and 20 of the 21 with an SCI-07 value fail SCI-07 against 18 of 377; with clutter off all 15 fail SCI-05.  That is
  22 of the 54 SCI-05 failures with clutter on (41 %) and 15 of 64 with clutter off (23 %).  The whole chain's first-level height error is a median 128 km (1.2 to 1.6), 180 km
  (1.6 to 2.0) and 309 km (2.0 or more) in those runs, against 0.9 km under 1.2.  Yet **the truth's own first O echo is at a median 1.02 f0**
  (Q1 1.01, Q3 1.04) in the same runs, and 8 truth echoes (median; 12 with clutter off) lie under the first level the retrieval used.
  The ratio is large because the chain started late (the tracker's trace, the start check, the cusp trim), and not because the
  ionosphere hid its low end.  These errors are also larger than the synthetic bias of a smooth first interval at
  those ratios (below), so the lamination's linear law is a minor part of what happens to them.

### (b) The synthetic sweep

Height error of the retrieval (m, retrieved less true) against f1 / f0 for the present lamination, noise free, true f0.  First level is the level at f1, median is over
the retrieved levels, and hmF2 is the completion to the peak (Chapman classes).  Full table: `summary.md` of the reference.

| Case | f1 / f0 | Echoes | First level | Median over levels | hmF2 |
|---|---|---|---|---|---|
| mid_day_min | 1.03 | 33 | -1 | 359 | +1481 |
| mid_day_min | 1.44 | 26 | +4211 | +1956 | +2163 |
| mid_day_min | 2.08 | 18 | +13029 | +7950 | +4973 |
| mid_day_min | 3.04 | 6 | +17464 | +15483 | +22147 |
| mid_day_max | 1.02 / 1.41 (the most reached) | 29 / 12 | -12 / +1305 | +79 / +968 | +777 / +1335 |
| smoke | 1.04 / 1.85 | 22 / 6 | +57 / +4684 | +152 / +3969 | +1257 / +8031 |
| high_night | 1.02 / 1.43 | 14 / 7 | -15 / +4769 | +455 / +3597 | +3936 / +8840 |
| mid_night_min, eq_evening_max | 1.0 only (the rest have under 6 echoes) | 9, 6 | +38, -1 | +53, -313 | +3777, +1007 |
| exp_800km (H 150 km, 5 % steps) | 1.23 / 1.65 / 2.01 / 3.11 | 70 / 64 / 60 / 51 | +2.9 / +14.6 / +25.1 / +53.9 km | +1.3 / +3.4 / +6.2 / +18.8 km | not made |
| exp_1400km_wide (H 500 km, 0.6 % steps) | 1.21 / 1.61 / 2.01 / 3.01 | 188 / 140 / 103 / 35 | +7.7 / +41.4 / +78.4 / +162.1 km | +2.6 / +19.6 / +45.9 / +134.9 km | not made |

(The first level and median columns are in m for the Chapman classes, in km where stated.)

* **One signed.**  The first-level error is positive at every ratio of 1.2 or more in the seven cases that reach it: the first lamina is too thin and every level under it is too high,
  as the plan expected.  The error grows with the ratio and with the topside scale height H: at a ratio of 2.0 it is +25 km for H = 150 km (5 % steps) and +78 km for H = 500 km
  (0.6 % steps).
* **It does not persist in full.**  The second lamina absorbs part of it, so the median over the levels is a quarter to six tenths of the first-level error (the deepest level is
  smaller still, and on the Chapman classes at low ratio it has the opposite sign).  This is what makes a bias row for the whole profile a smaller number than the first level suggests.
* **At the peak** the shift is small on the Chapman classes at their own reach (hmF2 +1.3 km at 1.41 for mid_day_max, +2.2 km at 1.44 and +5.0 km at 2.08 for mid_day_min, +8.0 km
  at 1.85 for smoke), and larger on the thin traces (+22 km at 3.04 with 6 echoes).  **The ratio-1 rows are a result too**: with an exact trace, an exact
  start and an exact foF2, the completion's hmF2 is already +0.8 to +3.9 km high on the six classes (the Phase 2 median with noise is 4.8 km).  That floor is the layer
  model and the lamination's steps, not noise, and was not known before.

### (c) Against the TOPIST round trip

The exp_1400km_wide topside has the equivalent exponential scale height of the TOPIST profiles between f0 and the first scaled sample (median 520 to 690 km in the three bands of the 46 passes)
and a 0.6 % step (the median step of the TOPIST O traces).  Its median-over-levels bias, read at each pass's first sample over f_N, against the round-trip offset of `wp6_scaled_f2`
(TOPIST's profile as the exact truth):

| First sample over f_N | Passes | Round trip, median (km) | Synthetic exponential (km) |
|---|---|---|---|
| under 1.2 | 11 | 10.0 | 1.7 |
| 1.2 to 1.6 | 25 | 22.7 | 7.0 |
| 1.6 to 2.0 | 8 | 79.0 | 27.3 |
| 2.0 or more | 2 | 83.6 | 90.4 |

The linear first step on a smooth exponential interval accounts for about a third of the round-trip offset at 1.6 to 2.0 and all of it above 2.0, and for a sixth to a third below 1.6, where TOPIST's
own profile must differ from an exponential or something else adds to it.  The first lamina is therefore a real part of the TOPIST finding and not the whole.

### Reading

* **B (the bias row and the flag) is enough for the Phase 1, Phase 2 and ISIS-1 results.**  No Chapman run is exposed.  ISIS-1 has 6 % of runs at 1.2 or more, they fail
  SCI-05 at 92 to 100 %, and their errors (128 to 309 km) are well above what any first-lamina shape would explain.  A flag at f1 / f0 of 1.2 would mark 22 of 54 SCI-05 failures
  with clutter on, and a bias row would add the curve of (b), at most a few kilometres to tens of kilometres, to the budget of the flagged runs.  Nothing moves.
* **C (subdividing the first lamina) would not change the ISIS-1 runs that fail**, because the cause there is that the chain started 8 to 12 echoes late, which is a
  tracker item (`docs/tracker.md`, the start check and the low end of the trace).  C is worth doing only if data whose O trace physically starts high matter, as ISIS-2 and TOPIST do
  (10 of 46 passes at 1.6 or more), or if a flight would lose the low end to resonances or interference.
  Any shape in C is an assumption fitted from one equation, so the synthetic exponential is a bound on what C could do and not a calibration.
* **Limits.**  The synthetic profiles are smooth and exact: no ledge, no spread F, no noise, true f0.  Exponentials have no peak, so the peak column is Chapman only.  The pinned
  errors are the whole chain's and an association.  f1 on the pinned runs is the retrieval's first level, so a run with a late start and a run whose echoes are
  weak look alike; the truth's first echo separates them only in that the truth returns one at 1.02 f0 in the runs examined.

### Technical Volume

No Technical Volume number changes.  New numbers a section could carry: the share of runs at 1.2, 1.6 and 2.0 (table (a)), the failure rates by band, the synthetic bias against
f1 / f0, and the ratio-1 floor of the completion's hmF2 (+0.8 to +3.9 km).

## WP6 first-lamina plan, step 2: the bias term and the flag (Option B, 2026-12-07)

Andrew chose Option B on 7 December 2026: a term in the bias budget and a flag for a wide first lamina, with no
change to the estimate.  Code: `tss.l4_retrieval.first_lamina`, `error_budget.bias_budget_m` and `with_uncertainty`.
Table: `config/uncertainty/first_lamina.yaml`, written by `scripts/make_first_lamina_table.py` from the pinned
step-1 sweep (`data/reference/wp6_first_lamina`, e7c0ddb).  Measurement: study `wp6_first_lamina_budget`, strict run
`data/reference/wp6_first_lamina_budget` (5a956fa, a few seconds, no chain rerun).

### The term

The term is the height error of the step-1 sweep at the first retrieved level, retrieved less true, against f1 / f0.
The sweep used exact exponential topsides, the L1 analytic tier with the magnetoionic group index, no noise and the
true f0, on the grid of 0.6 % steps.  The value at a ratio of 1 is taken off, so that the lamina-law term (964 m,
measured near a ratio of 1) is not counted twice.  The term is zero at f1 / f0 of 1.1 or less.  It rises linearly
from zero there to the first tabulated ratio (about 1.2), is interpolated linearly between the tabulated ratios and
is extrapolated linearly above 3.0 (the flag says so).  It is positive: the levels under a wide first lamina are too
high.  The term is laid on every retrieved level below the spacecraft point, and the spacecraft point stays exact.

| f1 / f0 | 500 km shape, first level (the term) | 500 km, median over levels | 150 km, first level | 150 km, median over levels | Field-free closed form, 500 km |
|---|---|---|---|---|---|
| 1.1 or less | 0 | 0 | 0 | 0 | 1.5 km (at 1.1) |
| 1.2 | +7.3 km | +2.3 km | +2.1 km | +0.4 km | +5.2 km |
| 1.6 | +40.8 km | +19.1 km | +13.2 km | +3.2 km | +31.7 km |
| 2.0 | +77.9 km | +45.4 km | +24.8 km | +7.3 km | +64.3 km |
| 3.0 | +161 km | +134 km | +50.9 km | +20.5 km | +144 km |

**The shape.**  The instrument does not see the profile between f0 and f1, so the term needs an assumed shape.  The
first-level error divided by the scale height H is nearly one curve of the ratio.  It is 0.167, 0.161 and 0.157 at a
ratio of 2 for H = 150, 200 and 500 km, and 0.340, 0.331 and 0.324 at 3.  For a field-free exponential this is exact:
one linear lamina from f0 to f1 = r f0 is too thin by 2H [ln r - (r - 1) arccosh(r) / (r arccos(1/r))]
(`tests/unit/test_first_lamina.py` checks the closed form against `lamina_thicknesses_m`).  The magnetoionic values
are 1.1 to 1.4 times the field-free ones.  The error therefore scales with H, and the choice of shape is a choice of
scale height.  The term uses the 500 km curve, the upper of the two measured shapes, and the flag carries both.  It
is an upper value for a topside with H of 500 km or less.  It is not an upper value for the TOPIST profiles of ISIS-2,
whose equivalent H between f0 and the first sample is 520 to 690 km (step 1, table (c)).  A lower H was not chosen,
because a bias that is too small leaves the sigma too small where the flag matters most.

**The levels.**  The sweep records only the first-level error, the deepest level's and the median over the levels.
The default rule (`first_level`) puts the first-level error at every level.  In every exponential case at a ratio of
1.2 or more the first level carries the largest error of the three, so the rule bounds each level from above for
that shape.  The other rule (`profile_median`) puts the median over the levels at every level.  It is right on
average over the profile and low near its top.  The rule and the shape are table settings (`level_rule`, `shape`,
rewritten by the script with `--level-rule` and `--shape`).

**The limit.**  The term does not correct the profile.  It says how far the levels may be too high, so it enters the
total sigma and the signed predicted bias, and no retrieved height moves.  The shape is an assumption made from one
equation (plan section 5).  The term is a bound for a smooth exponential of that scale height, and not a calibration
for a real topside.

### The flag

`with_uncertainty` always writes `flags["first_lamina"]`, whether or not the term is in the budget:

* `f0_hz` (the starting value used), `f1_hz` (the lowest plasma frequency of the levels below the spacecraft point)
  and `ratio`;
* `wide`, true at f1 / f0 of 1.2 or more;
* `term_m` (the table's shape and rule), `term_first_level_m` and `term_profile_median_m` for both shapes, and
  `extrapolated`;
* `in_budget` (whether the switch put the term in `bias_budget_m` and `alt_sigma_total_m`) and `corrects_profile`
  (always false).

The flag is written by the uncertainty step, so a run without `uncertainty.enabled` carries none.  No tracker quality
bit was added, and L3 is untouched.

### The switch, and what it would change

`first_lamina` is the last of `BIAS_TERMS`.  It is filled only with `with_uncertainty(..., bias=True, first_lamina=True)`,
which is the campaign key `uncertainty.first_lamina: true`.  With the switch off the term is zero at every level.
Every sum over the terms is then the same number, bit for bit, as before, because the zero is added last.
`wp6_coverage` reads level files written before the term as zero.

The coverage of the pinned `trk_both_coverage` runs was recomputed from their stored levels, with the base treatment of
the starting value (`quad_half_step`, as in `tab:wp6cover`).  With the term off, the study gives the pinned numbers to
the last digit.  With the term on (500 km shape, first-level rule):

| Set, clutter | Within 1, off / on | Within 2, off / on | Beyond 3, off / on | Debiased, off / on | Predicted bias, off / on |
|---|---|---|---|---|---|
| Chapman, off | 0.836 / 0.836 | 0.983 / 0.983 | 1.1 % / 1.1 % | 0.826 / 0.826 | 51 m / 51 m |
| Chapman, on | 0.627 / 0.629 | 0.927 / 0.929 | 1.1 % / 1.1 % | 0.636 / 0.649 | 48 m / 101 m |
| ISIS-1, off | 0.589 / 0.591 | 0.800 / 0.803 | 12.2 % / 11.9 % | 0.597 / 0.596 | 1.55 km / 2.10 km |
| ISIS-1, on | 0.442 / 0.462 | 0.717 / 0.736 | 16.1 % / 14.4 % | 0.450 / 0.454 | 0.58 km / 1.75 km |

With the 150 km shape the ISIS-1 clutter-on share within one sigma is 0.445, and with the profile-median rule it is
0.447.  On the flagged ISIS-1 runs alone (f1 / f0 of 1.2 or more by the starting value used: 14 runs and 282 points
with clutter on, 3 runs and 38 points with clutter off), the share within one sigma goes from 0.06 to 0.31 and from 0
to 0.50.  Their mean error is 70 km and 158 km.  The predicted bias with the term is 39 km and 153 km, against 2.5 km and
1.5 km without it.  The term covers part of the error of these runs, and the rest is the late start of step 1.

* **Chapman.**  The term is zero on every clutter-off run (largest f1 / f0 1.076).  Five clutter-on runs lie between
  1.100 and 1.103, where the ramp gives at most 0.2 km.  That moves the debiased share from 0.64 to 0.65 and the
  predicted bias from 0.05 to 0.10 km.
* **ISIS-1.**  The share within one sigma with clutter on moves from 0.44 to 0.46, within two from 0.72 to 0.74, beyond
  three from 16 % to 14 %, and the predicted bias from 0.58 to 1.75 km (1.6 to 2.1 km with clutter off).  By scaling
  quality, index 4 moves from 0.53 to 0.54 and indices 7 to 9 from 0.43 to 0.48 to 0.43 to 0.49.  By the plasma frequency
  at the spacecraft, the bands below 4 MHz move from 0.46 to 0.54 to 0.47 to 0.54, and the band above 4 MHz stays at 0.68.
* **Route two** (`tab:wp6routetwo`) differences the random sigma `alt_sigma_m`, which the term never enters.  Its sigma_z
  does not change.  `tab:wp6calib` (the range residuals) and `tab:wp6mc` (the random part) do not contain the term.
* **Phase 2.**  The peak fit (`tss.l4_retrieval.peak`) weights the points by `alt_sigma_total_m`.  With the switch on the
  weights of the runs with a non-zero term would change.  This was not measured, because the switch is off.

**The default is off**, because switching the term on changes cells of `tab:wp6cover` that the Technical Volume cites,
and the coverage text beside it.  M2, Phase 1 and Phase 2 numbers do not move with the switch off.  The smoke campaign
on master (c30149b) and on this branch gives identical results and ionograms.  With the uncertainty switch on, the only
difference is the new zero term and the flag.  With `uncertainty.first_lamina` on as well, the only difference is
`in_budget`, because the smoke case's f1 / f0 is under 1.1.

### When to switch it on (off for now: Andrew, 7 December 2026)

Andrew decided on 7 December 2026 to leave the term off for now and to keep it documented.  The flag is written
either way.  The term may help in four cases:

* measured data like ISIS-1 with f_N at the spacecraft under about 1.5 MHz, where the first echo can sit high (13 % of
  those runs are at f1 / f0 of 1.2 or more, by the true f0);
* data like ISIS-2 whose ordinary trace physically starts high (10 of the 46 TOPIST passes start at 1.6 or more);
* a flight that loses the low end of the trace to the resonance bands;
* any use of the flag to discount profiles, which needs no switch.

Switching it on needs a decision from Andrew and then four steps.  Re-run `wp6_coverage` and the Phase 2 runs
(`wp6_peak_chapman`, `wp6_peak_isis1`) with `uncertainty.first_lamina: true`.  Measure the change in the peak-fit
weights.  Update `tab:wp6cover`, its text and `fig:wp6cover` in the Technical Volume.  Pin the new runs in new
folders.  The term rests on the 500 km curve, which is not an upper value for the ISIS-2 TOPIST profiles (H of 520 to
690 km), and it never corrects the profile.  Its limit is the next subsection: the flag marks only 14 of the 23
late-start ISIS-1 clutter-on runs, because the tracker's start follows the late trace.

### A correction to step 1: the flag sees the starting value used

Step 1 measured f1 / f0 with the true f0, and noted that the value with the starting value used differs by 0.01 at
the median.  In the tail it differs much more.  Of the 23 ISIS-1 clutter-on runs at 1.2 or more by the true f0, 14 are
at 1.2 or more by the starting value used, and with clutter off 3 of 15 are.  In the runs the flag misses, the
tracker's starting value is a median 1.6 times the true plasma frequency at the spacecraft, and f1 over it is 1.03 to
1.05.  The start was taken from the same late trace, so the first lamina looks narrow.  The flag cannot see a late
start whose starting value followed the trace, and only the follow-on tracker work can fix that (`docs/tracker.md`).
Conversely, 108 clutter-on runs are above 1.1 by the starting value used, against 97 by the true f0, and those runs
get a small term.

### Technical Volume

No Technical Volume number changes.  If the switch is ever turned on, the cells listed above move (`tab:wp6cover`, its
text and `fig:wp6cover`).  Candidate additions, not yet made: a sentence in the bias-budget paragraph of section 7.2 that
names the first-lamina term and its default, and a short table of the term against f1 / f0 (the first table above).

## WP6 Phase 3: the field-model error (2026-12-07)

`Plans/WP6_plan.md` (Dissertation repository), P3 and decision D5: option A, the published IGRF uncertainty applied as
a perturbation, with option B (dipole against IGRF) run once as the gross bound.  The magnetoionic lamination takes the
gyrofrequency and the angle between the field and the vertical from a reference field.  A real reference field is in
error, so the group index and the heights are too.  Review 5 listed this as outside the SCI-07 budget, and the
Technical Volume (section 7.2, second limit) said only that the field is in error by a few tenths of a percent.  The
work ran while Andrew was travelling (7 to 11 December 2026).  Every choice made on his behalf is listed below with
its reason, for review on Friday 11 December.

### What was built

* `tss.l1_propagation.lamination.perturbed_field(field, *, magnitude_frac, direction_deg, azimuth_deg)`: the field a
  retrieval uses when its model is wrong.  It scales the gyrofrequency by `1 + magnitude_frac` and tilts the field by
  `direction_deg` (azimuth 0 toward the vertical, 180 away, 90 across).  No perturbation returns the input model
  itself, so the retrieval is reproduced bit for bit.  Tests: `tests/unit/test_perturbed_field.py` (19).
* Study `wp6_field_error`, strict run `data/reference/wp6_field_error` (bb34f33, 6 s).  Tests:
  `tests/unit/test_wp6_field_error.py` (6).
* The budget term `field_model` and its flag (`tss.l4_retrieval.field_model_error`), the table
  `config/uncertainty/field_model.yaml` written by `scripts/make_field_model_table.py` from the pinned run, and the
  switch `uncertainty.field_model` (off by default).  Tests: `tests/unit/test_field_model_error.py` (8).
* Study `wp6_field_model_budget`, strict run `data/reference/wp6_field_model_budget` (fa52ff5, 9 s): the coverage
  with the term off and on.  Tests: `tests/unit/test_wp6_field_model_budget.py` (3, one slow).

### The magnitudes, and how they were verified

Beggan (2022), "Evidence-based uncertainty estimates for the International Geomagnetic Reference Field", *Earth,
Planets and Space* 74:17, doi 10.1186/s40623-022-01572-y.  Table 1 was read in the published PDF (open access).  It
gives the residuals of IGRF-13 against ground repeat-station data and observatory annual means for 1980 to 2021.

| Component | Standard deviation | 68.3 % interval | 95.4 % interval |
|---|---|---|---|
| Total intensity F | 178 nT | 103 nT | 432 nT |
| Inclination I | 0.29 deg | 0.12 deg | 0.52 deg |
| Declination D | 0.39 deg | 0.18 deg | 0.86 deg |

The paper finds the residuals Laplacian, not normal, and mostly from the crustal field that IGRF does not model.  At
the ground 178 nT is 0.3 to 0.7 % of a field of 25,000 to 65,000 nT, which agrees with the Technical Volume's "few
tenths of a percent".

### Choices made on Andrew's behalf, and why

1. **One sigma is the standard deviation (178 nT, 0.29 deg), not the 68.3 % interval (103 nT, 0.12 deg).**  The
   residuals are heavy-tailed, so the standard deviation is the larger and the conservative figure.  The 95.4 %
   figures (432 nT, 0.52 deg) are run as a second case.
2. **The magnitude error is a fraction of the field: 178 nT over the IGRF surface intensity at the site, applied at
   every height.**  The paper's figures are surface values.  The crustal field that dominates them falls off with
   height faster than the main field, so the fraction at 500 to 1000 km should be no larger than at the ground.  This
   is an assumption and likely overstates the error.  On the study's sweep the fraction is 0.32 to 0.56 %.
3. **The direction error is the inclination error, applied as a tilt in the plane of the field and the vertical.**
   For a vertical sounding the angle between the field and the vertical is 90 deg less the magnitude of the
   inclination, so an inclination error moves that angle by its own size.  The declination error tilts the field
   across that plane and moves the angle at second order only (0.0124 deg for 0.5 deg at an angle of 10 deg), so it
   is left out.
4. **The figures for IGRF-13 are taken to hold for IGRF-14**, which the simulator uses (ppigrf).  No figures for
   IGRF-14 were found, and no new data were downloaded.
5. **Each error is applied alone, at plus and at minus.**  The budget adds the magnitude part and the inclination part
   in quadrature, as independent errors.
6. **The grid.**  The six Chapman classes of `wp4_campaign` at latitudes 0 to 80 deg in steps of 10 deg on the prime
   meridian (54 truths), the spacecraft at 500 km, epoch 2026-01-01, the campaign's 5 % stepped sweep.  The exponential
   topside of `field_inversion` at angles of 5, 10, 30, 50, 70 and 90 deg gives the sensitivities.  The latitude sweep
   gives angles at the spacecraft from 6.6 to 87.3 deg, so the table by angle comes from the same runs.
7. **The term is measured against the unperturbed retrieval, at equal plasma frequency.**  Exact ranges (no noise, no
   instrument, no tracker) and the true starting value isolate the field error.  The lamina law and the other terms
   cancel in the difference.  L1 and L4 only, as asked.
8. **The truth's own IGRF field is the unperturbed field**, so a zero perturbation gives a zero term exactly.
9. **The density effect is the height shift times the logarithmic density gradient of the truth**: the density error
   at matched height.
10. **The budget term is a magnitude, not a signed bias.**  The sign of a real IGRF error at a site is not known, so
    the term widens the total sigma and never moves the predicted bias, like the lamina law.
11. **The budget term is the median over the levels, the largest over the six profiles, looked up by the angle at the
    spacecraft and laid on every level below it.**  This matches how the lamina law is laid on.  At the deepest level
    the shift is 1.5 to 2 times larger.  The flag carries that figure (`term_deepest_m`).  Below the smallest
    tabulated angle (6.6 deg) and above the largest (87.3 deg) the end values are held.  A per-profile computation from
    the retrieval's own field would be more exact and is possible later.
12. **The term is off by default** (see "The default" below).
13. **`field_model` joins `BIAS_COMMON_MODE`.**  The interface note (`Plans/WP5P6_WP6_interface.md`, I5) says the field
    model is common to two passes of one ground track.  While the switch is off the term is zero, so this changes no
    number.

### Results: the height shift by latitude (one sigma)

The perturbed retrieval less the unperturbed one, at equal plasma frequency, over the six Chapman profiles: the median
over the profiles and the largest, in metres.  For each truth the shift of an error is the larger of its plus and
minus runs.

| Latitude | Angle at 500 km | Magnitude error | Magnitude: median over levels | Magnitude: deepest level | Inclination: median over levels | Inclination: deepest level |
|---|---|---|---|---|---|---|
| 0 | 63.4 deg | 0.56 % | 9 / 10 | 14 / 18 | 45 / 87 | 81 / 133 |
| 10 | 87.3 deg | 0.54 % | 0 / 0 | 0 / 0 | 13 / 14 | 23 / 29 |
| 20 | 69.0 deg | 0.49 % | 4 / 5 | 7 / 8 | 44 / 81 | 78 / 126 |
| 30 | 49.7 deg | 0.44 % | 14 / 16 | 22 / 30 | 59 / 113 | 106 / 170 |
| 40 | 35.5 deg | 0.39 % | 22 / 27 | 34 / 50 | 60 / 118 | 112 / 177 |
| 50 | 25.3 deg | 0.37 % | 27 / 35 | 44 / 63 | 55 / 109 | 102 / 162 |
| 60 | 17.7 deg | 0.35 % | 29 / 40 | 51 / 72 | 45 / 91 | 85 / 136 |
| 70 | 11.8 deg | 0.33 % | 31 / 42 | 56 / 76 | 34 / 68 | 64 / 107 |
| 80 | 6.6 deg | 0.32 % | 32 / 43 | 59 / 79 | 21 / 42 | 41 / 71 |

* **Signs.**  On all 54 truths a stronger assumed field, or one tilted toward the vertical, puts the levels too high,
  and a weaker one or one tilted away puts them too low.  A stronger field or a smaller angle raises the ordinary
  wave's group index, which thins the laminae.
* **Size.**  At one sigma the shift is at most 43 m from the magnitude and 118 m from the inclination, as the median
  over the levels, and at most 79 m and 177 m at the deepest level.  At 95.4 % the figures are 105 m and 212 m (median
  over levels) and 192 m and 318 m (deepest).  The inclination dominates at middle latitudes and the magnitude near
  the dip pole.  Near the dip equator the magnitude does nothing, because the ordinary wave across the field does not
  see it.
* **Density.**  The density error at matched height is at most 0.02 % from the magnitude and 0.05 % from the inclination
  (median over the levels and the profiles, largest over latitude), and at most 0.06 % and 0.09 % at 95.4 %.
* **Against the rest of the budget.**  The lamina law alone is 964 m.  Added in quadrature, a 121 m term changes a
  total of 1 km by 7 m.

**The exponential sensitivities** (`field_inversion`'s topside, scale height 150 km, spacecraft 800 km, a uniform
0.9 MHz field), median over the levels: per 1 % of magnitude, +159 m at 5 deg, +109 m at 30 deg, +58 m at 50 deg,
+14 m at 70 deg and 0 at 90 deg; per 1 deg tilt toward the vertical, +105 m at 5 deg, +364 m at 30 deg, +396 m at
50 deg, +323 m at 70 deg and +14 m at 90 deg.  These agree in sign and in shape with the Chapman results.

### The dipole against IGRF (D5 B), once

The Chapman cases retrieved with the centred dipole against the IGRF truth.  This is the gross bound, the error of a
far worse field model than IGRF.

| Latitude | Median over levels (median / largest over the profiles) | Deepest level | Signed (median over the profiles) | Density error (median) |
|---|---|---|---|---|
| 0 | 2.6 / 4.7 km | 4.7 / 7.7 km | -2.6 km | 2.3 % |
| 10 | 2.5 / 4.0 km | 4.0 / 6.5 km | +2.5 km | 2.0 % |
| 20 | 3.3 / 6.2 km | 5.9 / 9.6 km | +3.3 km | 2.9 % |
| 30 | 2.5 / 4.8 km | 4.5 / 7.3 km | +2.5 km | 2.2 % |
| 40 | 1.7 / 3.1 km | 3.0 / 4.8 km | +1.7 km | 1.4 % |
| 50 | 1.2 / 2.2 km | 2.3 / 3.4 km | +1.2 km | 1.0 % |
| 60 | 1.1 / 1.8 km | 2.1 / 3.0 km | +1.1 km | 0.9 % |
| 70 | 1.1 / 1.6 km | 2.0 / 2.9 km | +1.1 km | 0.8 % |
| 80 | 0.9 / 1.2 km | 1.7 / 2.3 km | +0.9 km | 0.7 % |

The dipole misplaces the field by degrees, and the error is 20 to 30 times the IGRF error.  The retrieval must use
IGRF, as it does by default (`geomagnetic_field_model(prefer="auto")`).

### The budget term and the default

The table holds, against the angle at the spacecraft, the magnitude and inclination parts in quadrature (median over
the levels, largest over the profiles): 61 m at 6.6 deg, 121 m at 35.5 deg, 87 m at 63.4 deg and 14 m at 87.3 deg.
`with_uncertainty` always writes `flags["field_model"]` (the angle, the term, its two parts, the deepest-level figure
and the switch).  The term enters `bias_budget_m` and `alt_sigma_total_m` only with `field_model=True` (campaign key
`uncertainty.field_model`).

**Before and after** (`wp6_field_model_budget`, from the pinned `trk_both_coverage`, starting value `quad_half_step`):

| Set, clutter | Within 1, off / on | Within 2, off / on | Beyond 3, off / on | Too high of outside 1, off / on |
|---|---|---|---|---|
| Chapman, off | 0.836 / 0.836 | 0.983 / 0.983 | 1.1 % / 1.1 % | 0.636 / 0.636 |
| Chapman, on | 0.627 / 0.627 | 0.927 / 0.929 | 1.1 % / 1.1 % | 0.855 / 0.855 |
| ISIS-1, off | 0.589 / 0.589 | 0.800 / 0.800 | 12.2 % / 12.1 % | 0.859 / 0.859 |
| ISIS-1, on | 0.442 / 0.442 | 0.717 / 0.718 | 16.1 % / 16.1 % | 0.734 / 0.734 |

The largest change of any share is 0.0022.  The random and debiased shares, the mean error and the predicted bias do
not change.  The ISIS-1 shares by scaling quality and by the plasma frequency at the spacecraft change by at most
0.001.  At 95.4 % the largest change is 0.007 (Chapman clutter on, within one sigma, 0.627 to 0.634).  **No number of
`tab:wp6cover` or of its text changes at the precision cited.**

**The default is off.**  The term moves no cited number, so it could be switched on at no cost to the Technical
Volume.  It is left off because the instruction while Andrew is away was to change no defaults, and because it was
off by default in the request.  Switching it on is a decision for Andrew.  It would then need a re-run of
`wp6_coverage` and of the Phase 2 runs (whose peak fit weights the points by `alt_sigma_total_m`), pinned in new
folders.

**Route two** (`tab:wp6routetwo`) differences the random sigma `alt_sigma_m`, which the term never enters.  The field
error is also common to two passes of one ground track (I5), so it cancels in their difference.  Its sigma_z does not
change.

### Limits

* The magnitudes are ground values used at 500 km.  No figure for the error of IGRF at satellite height was found
  without new downloads.
* The magnitude and the inclination errors are each applied as one number for the whole path.  A real error varies
  along the path.  Over the few hundred kilometres of a topside profile the main field changes little, so this is
  small against the other assumptions.
* One longitude only.  The angle at the spacecraft stands for the site.  The magnitude fraction at a given angle at
  another longitude differs with the surface field.
* Exact ranges and the true start.  With the tracker the other terms are far larger, so the field term is hidden
  in them, as the before-and-after shows.

### Technical Volume

Section 7.2 (`tv_architecture.tex`), the second limit, "a few tenths of a percent", is replaced by the numbers above
and a short table (`tab:fieldmodelerr`), with Beggan (2022) cited.  No other Technical Volume number moves.

## The tables and references with `uh_start` on (2026-12-12)

`uh_start` is on by default (`docs/tracker.md`), and on Andrew's go the tables were reinstalled:
`config/uncertainty/range_sigma.yaml` from `data/reference/wp6_default_sigma_calibration` (22,653 samples, global scale
2.55, clean 1.15, lag-one correlation 0.13, so no band) and `bias.yaml` from `wp6_default_bias` (leading edge 0, lamina
law 964 m, as before).  Both are byte copies, and `tests/unit/test_range_sigma.py` and `test_bias_budget.py` check it.
The current coverage is `wp6_default_coverage`: within one total sigma 0.84 / 0.63 (Chapman, clutter off / on) and
0.59 / 0.45 (ISIS-1); beyond three sigma 1.1 % on the Chapman sets and 13 / 15 % on ISIS-1.  The field-model term moves
no share of that table by more than 0.0006.  The sections above describe the earlier references and are left as the
record of them.

## WP6 Phase 4: the lateral ray deviation (2026-12-22)

`Plans/WP6_plan.md` (Dissertation repository), P4.  In a magnetoplasma the ray of a vertical sounding is not along the
vertical: it deviates in the magnetic meridian.  The retrieval is one-dimensional, so the point it calls "beneath the
spacecraft" is not where the echo came from, and where the plasma has a horizontal gradient the height read at the
wrong place is in error.  Review 5 listed this as outside the SCI-07 budget, and the Technical Volume (section 7.2,
third limit) gave the offset as 10 to 50 km for the ordinary mode and 2 to 25 km for the extraordinary one from
Budden's text.  This phase computes it, checks it against a ray trace, and bounds the height error it can cause.  It is
report-only: nothing in the retrieval moves.

### What was built

* `tss.l1_propagation.magnetoionic.lateral_offset_m`, `lateral_offset_vector_m` and `lateral_offset_ne_m`: the offset
  of the reflection point from the point beneath the spacecraft, from Budden (1961) eq. 13.44 integrated through the
  profile, for the ordinary and the extraordinary mode.  `lateral_slope` is the integrand.  Tests:
  `tests/unit/test_lateral_offset.py` (101 with the next item), written first (91 of 91 failed on the empty module).
  A field of zero gives a zero offset exactly.
* `tss.l4_retrieval.lateral_offset`: `reflection_offset` (the offset at every level of a retrieved profile, north and
  east), `gradient_bias_m` (the height-error bound) and `reflection_offset_flag`.  Behind `uncertainty.lateral_offset`
  (kwarg `lateral_offset`, off by default) the retrieval writes `flags["reflection_offset_m"]` and the bias budget gets
  the unsigned term `lateral_gradient`.  Tests: `tests/unit/test_reflection_offset.py` (8), written first.
* `scripts/matlab/wp6_p4_lateral_raytrace.m`: the PHaRLAP three-dimensional magnetoionic ray trace of the same cases.
  The PHaRLAP tier of L1 (`raytrace.py`) was a stub when this was written (it is delivered at vertical incidence, WP2 P1, 25 Dec 2026, but has no horizontal gradients), so the check is a script run by hand under
  `docs/matlab-python-bridge.md`; its CSV files are copied into the pinned folder.
* Study `wp6_p4_lateral`, strict run `data/reference/wp6_p4_lateral` (975cdd4, 4 s).  Tests:
  `tests/unit/test_wp6_p4_lateral.py` (7, three read the pin).

### Where the equation comes from, and how it was checked

Budden (1961), *The Propagation of Radio Waves*, section 13.13, pages 246 to 248, read in the scanned PDF in
`..\Dissertation\References` (page images, not typed from memory).  The ray of a vertical sounding has, per unit
height, `dx/dz = -/+ l n Y^2 (1 - mu^2) / sqrt(4 Y_L^2 (1 - X)^2 + Y_T^4)` (eq. 13.44, minus for the ordinary mode),
with `x` toward magnetic north, `(l, n)` the direction cosines of the field and the integral over the path taken up
to the reflection level (eq. 13.43).  Three independent checks, each in the tests:

1. The slope is the normal to the Appleton-Hartree index surface, `dx/dz = -(1/mu) dmu/dpsi`, by finite differences, to
   2e-5 relative over a grid of modes, dips and `X`, `Y`.
2. At `X = 1` the ordinary ray runs perpendicular to the field, `dx/dz = -n/l`.
3. The slope is zero at the magnetic equator, at the pole and without a field, and is even under reversing the field
   line.

### Choices made, and why

1. **The sign is for a spacecraft.**  Budden writes for a ground sounder.  A topside sounder's ray is the same ray read
   from the other end, so the ordinary reflection point lies on the equatorward side of the point beneath the
   spacecraft and the extraordinary one on the poleward side.  PHaRLAP agrees (ordinary north offset negative at 15,
   45 and 70 deg N, extraordinary positive).  The plan's "ordinary toward the pole" is the ground-sounder sense; the
   Technical Volume text is changed to the spacecraft sense.
2. **The offset is a distance on the ground.**  The first cut was a flat-Earth sum.  Against PHaRLAP in a uniform
   ionosphere it came out 6 to 11 % too long.  The cause is geometric: a path at height `z` above a shell of radius
   `R + z` covers a ground arc smaller by `R / (R + z)`.  Each step of the integral is now weighted by that factor
   (`earth_radius_m`, default `tss.constants.R_EARTH_M`; `None` restores the flat sum).  This is a correction of the
   definition, found by comparing with the ray trace, not a change of tolerance, and the flat ratios are kept in the
   pinned table.  After it the two agree to 0.3 to 1.4 % (ordinary) and 1.3 to 3.9 % (extraordinary).
3. **The starting point is the spacecraft, at its own plasma frequency**; the profile from there down to the reflection
   level is integrated.  Reflection is taken at `f_N = f` for the ordinary mode and at the X cutoff for the other,
   with the frequency nudged inside by 1e-9.
4. **The tilt of the isodensity surfaces for the bound was 1 deg by default** (raised to 10 deg on 26 December 2026, see
   "WP6 close-out" below), with 0.5, 1, 2 and 3 deg tabulated (the
   plan's range; medium-scale travelling disturbances reach 3 to 5 deg by Reinisch et al. 2018).  The bound is
   `delta_h = |offset| tan(tilt)` with the ordinary offset, the larger of the two.
5. **The term is unsigned and off by default.**  A tilt of unknown sign cannot move the predicted bias, so it widens the
   total sigma only.  It is not in `BIAS_COMMON_MODE`: two passes of one ground track see different tilts.  Off by
   default for the reason of the field term (no default changes with a result pinned): `config/default.yaml` is
   untouched.
6. **Report-only.**  The retrieval does not move the points by the offset, and the flag says `applied: false`,
   `corrects_profile: false`.  Applying it to the product is **Andrew's decision at G3 of WP6**; it is open.
7. **The grid of the table is the field term's**: six Chapman classes of `wp4_campaign`, latitudes 0 to 80 deg in 10
   deg steps on the prime meridian, the spacecraft at 500 km, epoch 2026-01-01, 12 levels (45 truths).

### The offset by latitude

Kilometres, positive toward magnetic north; median over the sounding levels (median over profiles / largest over
profiles), and the deepest level (largest).

| Latitude | Dip at 500 km | O median | O deepest | X median | X deepest |
|---|---|---|---|---|---|
| 0 | -26.6 deg | 14.5 / 23.0 | 34.8 | 9.6 / 14.0 | 21.6 |
| 10 | -2.7 deg | 3.0 / 3.2 | 5.8 | 2.6 / 2.8 | 5.1 |
| 20 | 21.0 deg | 13.8 / 19.9 | 30.8 | 9.7 / 13.5 | 21.1 |
| 30 | 40.3 deg | 18.6 / 31.5 | 46.4 | 10.1 / 14.7 | 22.7 |
| 40 | 54.5 deg | 19.3 / 35.4 | 51.8 | 8.4 / 12.3 | 18.9 |
| 50 | 64.7 deg | 18.1 / 34.7 | 51.3 | 6.5 / 9.4 | 14.5 |
| 60 | 72.3 deg | 15.8 / 31.3 | 47.0 | 4.8 / 6.9 | 10.7 |
| 70 | 78.2 deg | 12.8 / 26.1 | 39.9 | 3.3 / 4.7 | 7.3 |
| 80 | 83.4 deg | 8.9 / 18.6 | 29.3 | 1.9 / 2.7 | 4.2 |

The largest ordinary offset is 52 km (40 deg N) and the largest extraordinary one 23 km (30 deg N), which agrees with
the Technical Volume's 10 to 50 km and 2 to 25 km.  The offset is small near the magnetic equator (the 10 deg row, dip
-2.7 deg) because `n` goes to zero where the field is horizontal; the very high latitudes fall again because `l` does.

### The check against PHaRLAP

`wp6_p4_lateral_raytrace.m`: the epoch 21 March 2026 12 UT, R12 = 105, longitude 0, IRI-2020 profile (`foF2` 12.29,
10.41 and 7.52 MHz at 15, 45 and 70 deg N) and IGRF-2020 field, the spacecraft at 500 km, four frequencies per mode
from just above the spacecraft's plasma frequency to 0.97 `foF2` (extraordinary: the cutoff of the same set).  Each ray
is `raytrace_3d` started downward with the wave-normal length set to the Appleton-Hartree index of the mode (the
toolkit assumes free space; started with unit length the ray is wrong), and the reflection point is the lowest point
of the path.  Two variants:

* **homogeneous**: the profile and field of the site over a flat grid of that profile, so only the Budden deviation
  acts.  This is what the analytic formula describes.
* **iri3d**: the full IRI-2020 three-dimensional grid, with its horizontal gradients.

Offsets in kilometres, analytic over PHaRLAP, at the four frequencies (lowest to highest):

| Case | Mode | Homogeneous | Ratio | iri3d |
|---|---|---|---|---|
| 15 deg N | O | 2.19/2.18, 4.62/4.58, 6.13/6.06, 7.54/7.43 | 1.003 to 1.014 | 2.19/2.25, 4.62/4.98, 6.13/7.01, 7.54/9.20 |
| 15 deg N | X | 2.00/1.97, 3.95/3.87, 5.22/5.07, 6.45/6.21 | 1.017 to 1.039 | 2.00/0.20, 3.95/0.31, 5.22/1.99, 6.45/5.61 |
| 45 deg N | O | 16.02/15.94, 17.83/17.68, 18.25/18.05, 20.70/20.42 | 1.005 to 1.014 | 16.02/14.82, 17.83/15.57, 18.25/14.97, 20.70/15.70 |
| 45 deg N | X | 5.10/5.03, 7.23/7.10, 8.00/7.82, 9.02/8.78 | 1.013 to 1.027 | 5.10/5.87, 7.23/8.92, 8.00/10.55, 9.02/13.03 |
| 70 deg N | O | 14.88/14.82, 15.69/15.57, 16.05/15.90, 18.65/18.44 | 1.004 to 1.011 | 14.88/13.48, 15.69/13.49, 16.05/13.07, 18.65/14.17 |
| 70 deg N | X | 2.49/2.45, 3.78/3.70, 4.34/4.24, 4.97/4.82 | 1.015 to 1.029 | 2.49/3.01, 3.78/4.96, 4.34/6.19, 4.97/7.92 |

**Exit criterion (analytic within 10 % of PHaRLAP at all three cases).**  Met for the uniform ionosphere: 6 of 6 case
and mode rows, 24 of 24 rays, the largest difference 0.3 km.  **Not met for the full IRI three-dimensional ionosphere:
0 of 6 rows**, the ratio between 0.63 and 1.32 and, at 15 deg N where the extraordinary offset is tiny, up to 12.9.
The analytic code and the tolerance were not changed to make it so.

The likely cause is not the Budden deviation but the horizontal density gradient of IRI itself, which refracts the ray
as a gradient does in the tilted-layer bound of the next section.  The difference between the two PHaRLAP variants (iri3d
minus homogeneous), which isolates it, is up to 1.8 km (ordinary) and 11.8 km (extraordinary) at 15 deg N, 4.9 and 4.3 km
at 45 deg N and 6.4 and 3.5 km at 70 deg N, as large as the offset itself.  The ray also fails to return to the
spacecraft's own position in the 3-D grid (return error 0.7 to 5 km at 15 deg N), as a non-reciprocal path in a gradient
does, against 1 km or less in the uniform case.  So the reflection point of a real sounding in a real ionosphere moves
by the gradient effect by as much as by the Budden effect; the formula describes the second and the bound below the
consequence of the first.  The IRI grid is itself a model, so the size of the shift is not a measurement of the real
ionosphere's gradients.

### The height error under a tilted layer

Metres, `|offset| tan(tilt)` with the ordinary offset (median over levels / deepest level, largest over profiles).

| Latitude | Offset (median, km) | 0.5 deg | 1 deg | 2 deg | 3 deg |
|---|---|---|---|---|---|
| 0 | 14.5 | 126 / 304 | 253 / 608 | 506 / 1216 | 759 / 1824 |
| 10 | 3.0 | 26 / 50 | 53 / 101 | 105 / 201 | 158 / 302 |
| 20 | 13.8 | 121 / 269 | 241 / 538 | 483 / 1076 | 725 / 1614 |
| 30 | 18.6 | 162 / 405 | 324 / 810 | 649 / 1620 | 974 / 2432 |
| 40 | 19.3 | 169 / 452 | 337 / 905 | 675 / 1811 | 1013 / 2717 |
| 50 | 18.1 | 158 / 448 | 315 / 895 | 631 / 1791 | 947 / 2688 |
| 60 | 15.8 | 138 / 410 | 275 / 820 | 551 / 1641 | 826 / 2462 |
| 70 | 12.8 | 112 / 349 | 224 / 697 | 447 / 1395 | 671 / 2093 |
| 80 | 8.9 | 78 / 256 | 156 / 511 | 312 / 1023 | 468 / 1535 |

At a tilt of 1 deg the term is 0.2 to 0.3 km (median over the levels) and 0.7 to 0.9 km at the deepest level at
mid-latitudes (30 to 70 deg), the same order as the sigma_z of 490 to 552 m of route two; at 3 deg it is up to 1.0 km median and 2.7 km
at the deepest level.  It is a bound for a layer that tilts at the full angle in the meridian over the whole offset, so it overstates
a typical day.  It does not include the ray bending of the gradient itself (the iri3d shift above), which this
first-order bound does not model.

### Limits

* A uniform ionosphere in the formula; the gradient effect is bounded, not computed.
* One longitude, one epoch, one `R12`; three PHaRLAP cases at four frequencies each.
* The offset is of the ray at the reflection level only; the extent of the echo (Fresnel zone, spread by roughness) is
  not part of it.
* No collisions or absorption in the index (as in the lamination).
* The tilt has no source for a given orbit; 0.5 to 3 deg is the plan's range.

### Technical Volume

Section 7.2 (`tv_architecture.tex`), the third limit, is replaced by the numbers above and two short tables
(`tab:lateraloffset`, `tab:lateralbound`).  No other Technical Volume number moves.

### Decisions for Andrew (G3 of WP6)

1. **Decided (Andrew, 25 December 2026): reported, not applied.**  "For now report only on the gradient shifting the
   reflection point.  We can come back to a fix if needed later, but understanding the offset should be sufficient for
   now at least."  This is what is implemented, so nothing changes in code or pins.
2. **Decided (Andrew, 26 December 2026):** the default tilt of the bound is raised from 1 to 10 deg, which covers the
   1.7 to 9.5 deg of IRI's gradients at the three latitudes checked, and `lateral_offset` stays off.  See "WP6 close-out".
3. **Decided with 1, and followed up on 25 December:** the iri3d disagreement is the refraction by IRI's horizontal
   gradient (study `wp2_p1_iri3d_lateral`, `data/reference/wp2_p1_iri3d_lateral`); no run with a measured gradient.

## WP6 Phase 6a: the two budget tables for WP7 (2026-12-22)

Plan: `..\Dissertation\Plans\WP6_plan.md` P6, `Remaining_phases_plan.md` section 4.  WP7 sweeps the configuration space and
needs, per configuration, the error budget in a form it can read.  This phase builds the tables; it does not change a term.

### What is delivered

* `tss.l4_retrieval.error_budget.budget_table(config) -> pandas.DataFrame` (code in `l4_retrieval/budget_tables.py`).
  `config` is a name (`wp7_a1_900km_20m`) or a mapping with `altitude_km`, `antenna_length_m` and `sweep`.  It reads the
  pinned table and refuses a configuration that was not run (`KeyError` naming the ones that were); it never interpolates,
  because the budget is not smooth in altitude (see the 1400 km finding).  `columns=...` of `budget_tables.columns_of` gives
  the "random" table or the "bias" table alone.
* The study `wp6_budget` (`data/reference/wp6_budget`, strict at e28852d, 540 chain runs, 11.8 min on 18 workers):
  `wp6_budget_table.csv` (one row per configuration, basis, cell and clutter state), `wp6_budget_random.csv`,
  `wp6_budget_bias.csv`, the run and level tables, `wp6_budget_sigma.png`, `wp6_budget.json`, `summary.md`.
* Eight new configurations `config/configurations/wp7_a1_{900,1400}km_{5,10,20,40}m.yaml` (sun-synchronous
  inclination, circular, one antenna).

### Design

Each configuration is run through the chain (the Chapman set of `wp6_campaign`: six profiles, five seeds, clutter on and
off) with the whole uncertainty step on and every optional bias term evaluated (`first_lamina`, `field_model`, and
`lateral_gradient` at the plan's 1 deg tilt).  The tables cut the levels three ways: by case, by the plasma frequency at the
spacecraft (the cut that decides whether the retrieval starts), and by the plasma frequency at the level (the bands of
`isis1_retrieval`, with the lowest one split at the 0.33 MHz band edge), each for clutter on, off and both.

* **Random table:** `sigma_h` from the range, from the starting value and in quadrature (median and p90 over the
  retrieved points), `sigma_Ne/Ne`.
* **Bias table:** one column per term, `<term>_median_m`, `<term>_p90_m` and `<term>_state`: `on`, `off_default` (the term
  is evaluated but is not in the default pipeline: the lateral gradient) or `not_evaluated` (the column is NaN, never a
  silent zero).  The signed terms add to `bias_predicted_m`; the unsigned ones (lamina law, field model, lateral gradient)
  go into the total by quadrature, with and without the lateral term.  `bias_measured_mean_m` is the mean error against truth
  of the same points, for comparison.
* **Where the budget is defined:** every row carries `share_sci05_threshold` and `share_sci07_threshold` (the share of runs at
  or better than the requirement), the median SCI-05 and SCI-07 and the median plasma frequency at the spacecraft.

### Control

The 500 km, 5 m configuration is run again with the same options and compared with the pinned
`wp5_rebaseline_coverage` levels: 1118 of 1118 points matched; the largest differences are 0.003 m in `alt_sigma_m`, 0.12 m in
`height_error_m` (relative 2.7e-3 on small values) and 1e4 in `ne_sigma` (1e-6 relative to the level's density).  The table's
500 km row therefore agrees with the numbers in `tab:wp6cover`.

### Result

| Configuration | Share of runs at or better than SCI-05 (clutter on) | Random sigma_h, median | sigma_Ne/Ne |
|---|---|---|---|
| 500 km, 5 m (control) | 1.00 | 1186 m | 0.010 |
| 900 km, 5 / 10 / 20 / 40 m | 0.67 / 0.67 / 0.67 / 0.67 | 3261 / 1540 / 1345 / 1139 m | 0.024 / 0.012 / 0.011 / 0.009 |
| 1400 km, 5 / 10 / 20 / 40 m | 0.24 / 0.20 / 0.33 / 0.30 | 10052 / 10502 / 3062 / 2952 m | 0.040 / 0.059 / 0.020 / 0.019 |

* **The antenna length matters through the range sigma at 900 km:** the range part falls from 2.9 km (5 m) to 0.33 km (40 m);
  the starting-value part stays at 0.56 to 0.60 km.  The share of runs that close SCI-05 does not move with the antenna.
* **The share is set by the plasma frequency at the spacecraft.**  At 900 km the two profiles that fail (`mid_day_min` and
  `high_night`; the smoke profile at 0.8 to 0.9 for the 5 and 10 m antennas) have f_N at the spacecraft of 0.15 and 0.25 MHz,
  below the sweep's lower end (0.33 MHz): the chain has no first echo to start the inversion from and the profile is offset.
  By the spacecraft band, with clutter on: below 0.33 MHz the share is 0.00 to 0.20 (0.00 at 900 km and 0.00, 0.04, 0.20,
  0.20 at 1400 km for 5 to 40 m); from 0.33 to 1.5 MHz it is 1.00 except 0.80 at 1400 km, 40 m (five runs).  Pooled over clutter
  on and off the same shares are 0.00 to 0.10 and 0.93 to 1.00 (0.70).  The levels in the lowest band show a zero sigma: the first
  level of a profile is placed at the spacecraft height with no random error by construction, and in the case inspected (900 km,
  20 m) the true height of its plasma frequency is 59 km lower, so a zero sigma there is not a statement of knowledge.
* **At 1400 km f_N at the spacecraft is 0.007 to 0.16 MHz in five of the six Chapman profiles** (1.0 MHz in the equatorial
  evening one), all below the band edge, so most of the grid there is outside the chain's reach (the median SCI-05 over
  runs is 11 to 36, SCI-07 168 to 343 km; the equatorial-evening profile is the one that closes it, at 0.017).  The reported total sigma (5 to 14 km) is then far below the true error: the table's budget is
  not defined there, and the `share_sci05_threshold` column is what says so.  This is a finding for WP7 and the mission
  design (a lower start frequency, a probe of f_N, or a better onboard f_N), not a tuning job for WP6.
* The predicted signed bias is within a few hundred metres where the chain closes (−92 to −263 m at 900 km, −145 m at the
  control) against a measured mean error of 7 to 18 km at 900 km: the starting error and the lack of echoes in the failing
  profiles dominate the measured mean, which the budget does not predict.
* `lateral_gradient` (1 deg tilt) is 0.3 km at the control and 0.4 to 0.45 km at 900 km (0.8 to 1.0 km at 1400 km);
  `lamina_law` 0.96 km and `field_model` 0.12 km are as in P3.  `first_lamina` is zero in the Chapman set (no run starts late).

### What the tables do not cover

* **A2** (37.3 MHz/s continuous): no chain result exists, the tracker and L3 are built for A1; `budget_table` refuses it.
* **Orbit classes O1 to O3**: they set local time and latitude, and the six Chapman profiles override both.
* **ISIS-1 rows**: the measured archive is a different instrument and altitude; use the pinned `wp5_rebaseline_coverage`
  levels, which were not re-run.
* Altitudes other than 900 and 1400 km, antennas other than 5, 10, 20 and 40 m, transmit power and sweep rate off the
  defaults.  The configurations are one antenna, sun-synchronous, circular.
* Median sigmas are over the retrieved points; points the chain did not retrieve have no sigma (1400 km, 5 m has 21 of 30 runs
  with points).

### Tests

`tests/unit/test_budget_tables.py` (20 tests): the table's columns and states, the band cuts, the lookup and its refusals,
and, against the pin, nine configurations, every lateral state `off_default`, the control matching the pinned coverage.  They
were written after the code in this piece and passed on first run (not test-first, unlike P4); the pin tests are skipped until
the folder exists.

### Technical Volume

Not changed in this phase: no cited number moves.  The tables are for the WP7 hand-over (due 12 March 2027); a TV table is a
decision for Andrew.

## Jackson's lamina laws as an option (2026-12-23)

Exploratory, nothing pinned changes, no number cited in the Technical Volume moves.  Andrew asked on 2026-12-23 whether
the gain of Jackson's layer law seen in a field-free check holds up, as an off-by-default option.

### What was added

`LaminationRetrieval(magnetoionic=True, lamina_law=...)` takes `"linear_f"` (the default and the law of every pinned
result), `"log"` (height linear in ln f_N in every lamina, an exponential density) or `"jackson"` (log in the first lamina,
parabolic in ln f_N after it, slope continuous across laminae; J. E. Jackson, NASA GSFC X-615-67-452, 1967).  The solver is
`lamina_thicknesses_magnetoionic_law_m` in `l1_propagation/lamination.py`, with the same phi substitution, quadrature and
field-at-mid-height iteration as the default law.  `with_uncertainty` refuses the new laws, since the Jacobian, the
first-lamina term and the lamina-law bias row are written for the default.  The linear interpolation between levels in
`height_at_plasma_frequency_m` is unchanged.  Tests: `tests/unit/test_lamina_laws.py` (round trip, an exponential topside
reproduced to under 1 m by both laws while the default is more than 50 km off on it, ordering on a Chapman topside,
refusals).

### Results

All cases are synthetic with the exact O group range, an inverse-cube field and the spacecraft at 900 km (Chapman, H = 80 km,
foF2 = 8 MHz) or 1400 km (exponential, H = 500 km).  Reproduce with `scripts/lamina_law_check.py exact` and `noise`.

* **First lamina, with the field.**  At f1 / f0 of 2.0 on the exponential topside the first level is +84 km (field 20 deg
  from vertical) and +71 km (60 deg) with the default law, and -7.6 km and -0.9 km with the new laws.  On the Chapman case at
  1.6 it is +14.3 km and +11.2 km against -0.6 km and -0.1 km.  This is the field-free result of the Jackson comparison, and
  it holds with the field in (the remaining error is the field's variation inside a lamina).
* **Whole profile, 5 % steps, Chapman cases at both field angles.**  Rms height error over the levels: default 0.6 to 7.9 km
  (maximum 1.1 to 14.3 km, at the first level where it is large), `jackson` 0.05 to 0.36 km (maximum 0.3 to 1.2 km), `log` 0.5 to
  1.4 km (maximum 2.3 to 6.5 km).  `log` fixes the first level but is no better than the default through the curved F-region at
  5 % steps, so only `jackson` is a candidate to replace the default.
* **Repo cases, exact traces, true start** (six Chapman profiles of `wp4_campaign`, rms over the levels): default
  0.58 to 4.4 km (median 0.96 km, the same as the 964 m `lamina_law` row), `jackson` 0.03 to 1.8 km (median 0.26 km).
* **Range noise and thinning** (0.6 % steps, noise 100 to 3000 m, start up to a step low, 30 draws): no blow-up of the parabolic
  law is seen up to 3 km of noise, with no lamina refused in any run.  Thinning the trace to 20 to 30 points
  (ratio 1.05) helps the new laws relative to the default (Chapman, H = 80 km, ratio 1.2: default 1.75 km, `jackson` 0.36 km at
  100 m of noise; 1.79 km and 0.70 km at 3000 m).  Noise of 3 km raises all laws, `jackson` by the same amount as the default.
* **Campaign grids** (steps 1.4 to 5 %, 100 draws): `jackson` is best or equal on most profiles.  Exceptions are the
  equatorial-evening profile with the trace thinned to 1.02 or more (1.5 to 3.3 km against 1.1 to 2.6 km) and the mid-night
  profile with 10 % thinning, where every law fails (10.5 km against 19.3 km).  Share of draws with a non-positive lamina is
  0 to 0.16, largest on the mid-night profile with 3 km of noise, for the default law as well.

### What it does not show

* The ISIS-1 and ISIS-2 scoring (SCI-05, SCI-07) and the tracker were not run: the data and MATLAB are on the PC and the run was
  made in the cloud.  Real failures at f1 / f0 of 1.2 or more come from late chain starts (the first echo is at 1.02 f0), which the
  lamina law does not touch, so a gain there is expected only where the first level is wrong because of the law.
* The start-value error dominates once the starting frequency is a step low (error 0.3 to 2.4 km for `jackson` on the
  Chapman cases against 0.7 to 4.4 km for the default); the law cannot repair that.
* No sensitivity to the field model was run beyond the fixed inverse-cube field.

### Decision

Keep the option off.  Turning it on would move `tab:wp6peak`, `tab:wp6scaledf2` and the lamina-law bias row (964 m), so it is a
decision for Andrew with the ISIS-1 scores from a run on the PC to a new folder (not over a pinned one).

### Decision (24 December 2026): the law is on

Andrew, 24 December 2026: "Turn Jackson's law on, I think up sides outweigh the negatives AND it will have our algorithm running the same
law as previous work for a more even comparison of our work."  `LaminationRetrieval(lamina_law=None)` is now `jackson` for the magnetoionic
form (`DEFAULT_LAMINA_LAW`); the field-free form and `use_x` stay `linear_f`, and `tiers.l4: {name: lamination_magnetoionic, lamina_law: linear_f}` gives the old inversion (on the command line `--set 'tiers.l4={"name":"lamination_magnetoionic","lamina_law":"linear_f"}'`; `tiers.l4.lamina_law=...` does not work because `tiers.l4` is a plain string).
The costs the earlier sections found stand and are the price of the choice: hmF2 on the ISIS-1 sample 3.5 km worse (45.5 to 49.0 km against
IRI's peak), 1.25 km worse against the ground peaks, and a share beyond 3 sigma of 14.4 % against 11.5 % on the check records; what it
gains is a first-lamina offset of under 1 km where the default had 14 to 84 km and a median profile difference to TOPIST of 24 to 10 km.
The budget reads the tables of the profile's own law, so the 964 m `lamina_law` row of `bias.yaml` is the control for `linear_f` and the
default law's row is 263 m (`bias_laws.yaml`).  The pinned results move when rerun (`scripts/pin_p6b.py`, `data/reference/README.md`).

### Held-out result and the propagated uncertainty (2026-12-23, later)

Held-out ISIS-1 test (800 records, none used by an earlier study, criteria fixed before the run, recorded profiles with
simulated echoes, not strict): SCI-05 span share 93.7 to 94.7 % (+1.00 point, 95 % interval +0.50 to +1.56), SCI-07 95.2
to 96.0 % (+0.75, +0.25 to +1.25), p90 error 12.8 to 10.9 km, 93 runs better and 22 worse by more than 5 km.  hmF2 is not
improved (45.5 to 49.0 km against IRI's peak).  The note and the protocol are in the project files (PR 105 for the code).

The propagated uncertainty now accepts `log` and `jackson` (off by default, like the laws):

* `lamination_jacobian(..., law=...)` takes the Jacobian by central differences through the law's own solve (`"auto"` and
  `"fd"` only; `"frozen"` and `"exact"` are written for the default law, and `with_uncertainty` falls back to `fd`,
  recorded in `flags["uncertainty"]["jacobian"]`, with the law in `flags["uncertainty"]["lamina_law"]`).
* The random sigma follows from the Jacobian of the law.  On the six Chapman cases the median random sigma at a tracker
  sigma of 300 m is lower with `jackson` (62 to 2529 m against 75 to 2823 m).  A 300-draw Monte Carlo of the jackson inversion
  agrees with the propagated sigma within 15 % (`tests/unit/test_lamina_laws.py`).
* The bias budget's `lamina_law` term uses the law's own magnitude from `config/uncertainty/bias_laws.yaml`
  (`scripts/make_lamina_law_bias_table.py`, the `wp6_bias` recipe: exact traces, true start, median over the six Chapman
  profiles of the rms error): linear_f 964 m (control, equal to `bias.yaml`), log 1118 m, jackson 263 m.  A law with no entry
  is refused.  The total sigma on the six cases is 283 to 2558 m with `jackson` against 966 to 2984 m with the default.
* The `first_lamina` term is read from the table of the profile's law (`first_lamina.yaml` for the default,
  `first_lamina_laws.yaml` for the others, see "Per-law tables" below); a law with no entry has no term (flag written with
  `term_m` 0 and `not_evaluated_for_law`).  `field_model` and `lateral_gradient` are not tied to the
  law and are unchanged.
* Not done: `height_covariance_m2` and `propagate_covariance` (the standalone helpers) take the default law only, and the
  SCI-18 coverage of the new sigma has not been measured (`wp6_coverage` with the law on).  Both are needed before the law
  is made the default.

### Per-law tables and the SCI-18 coverage of `jackson` (2026-12-23, exploratory, not citable)

Which budget inputs depend on the lamina law: the range-sigma calibration (`range_sigma.yaml`, tracker range against truth
range, no retrieval) and the range-bias groups do not, and are not recalibrated; the starting-value term and the Jacobian are
computed through the law's own solve; `lamina_law` has its per-law magnitude (`bias_laws.yaml`, 263 m for jackson); and two
tables were measured per law: `first_lamina_laws.yaml` (`wp6_first_lamina` with `wp6_first_lamina.lamina_law=jackson`,
`scripts/make_first_lamina_table.py --law jackson`) and `field_model_laws.yaml` (`wp6_field_error.lamina_law=jackson`,
`scripts/make_field_model_table.py --law jackson`).  Both options are off by default and the default law is unchanged bit for bit;
`first_lamina.yaml`, `field_model.yaml`, `bias.yaml`, `bias_laws.yaml` and `range_sigma.yaml` are untouched.

* First lamina: jackson's first-lamina bias is small and negative, -0.1 to -1.2 km (H = 150 km) and -0.2 to -9.3 km (H = 500 km)
  at f1 / f0 of 1.2 to 3, against +2 to +51 and +8 to +162 km for the default law (first level).  The default law's term, tens of
  km at a late start, therefore had no counterpart for jackson.
* Field model: jackson's shift is 0 to 13 m (up to 12 %) larger than the default's.
* Coverage (`wp6_coverage`, `quad_half_step`; calibration records: the half of the 400-record development sample the earlier run
  did not use and Chapman seeds 6 to 10; check records: 200 of the 800 held-out records and Chapman seeds 1 to 5, split in
  `scripts/lamina_law_calibration_split.py`).  Check records, all points, within 1 / 2 sigma and beyond 3 sigma: default
  54.0 / 79.5 / 11.5 %, jackson 57.8 / 76.5 / 14.4 % (calibration records 56.4 / 79.2 / 11.6 % and 56.5 / 74.5 / 15.7 %).  The two new
  tables change no point across 1, 2 or 3 sigma (sigma moved by more than 10 m at 12 of 12219 points).  The tails grow because
  the default's 964 m `lamina_law` floor and its first-lamina term at late starts had been covering errors that are not the
  law's (tracker, clutter, mislabelled traces); jackson removes the offset (median error +1015 to -17 m) and leaves those errors.
  A lamina-law magnitude of 1209 m, found on the calibration records, would restore the default's tails (10.7 % beyond 3 sigma on
  the check records); it is a padding, not the law's bias, and was not adopted.  Under G1 (5 Dec 2026) SCI-18 is scored on a sigma
  delivered at every point with its tails stated, so this is a finding, not a defect.


### The X trace in the layered inversion (2026-12-24, exploratory, not citable)

`LaminationRetrieval(use_x=True)` (off by default; `tss.l1_propagation.lamination_ox`) inverts the O and the X trace together.
Every sample of either mode is one reflection level, the O at `f` and the X at `sqrt(f (f - f_H))` with `f_H` at the reflection
height, and the sorted levels cut the profile into laminae (plasma frequency linear in height, the default law only) that are
solved by the same forward substitution.  The reason is the reach: on TOPIST's traces for the 28 radar-coincident ISIS-2
ionograms the O trace stops at a median 0.53 of foF2 and the X trace, converted to plasma frequency, at 0.94.  The default,
the O-only inversion, every pinned result and the propagated uncertainty (which refuses a profile made with `use_x`) are
unchanged.

* **The X row needs `f_H` linear across each lamina, not constant.**  `f_H` rises by about 0.4 Hz per metre downward at
  ISIS-2 altitudes, a fifth of the slope of `f_N^2` near the start of the trace, and the X reflection depends on it.  With `f_H`
  held at the mid height of the lamina, as the O rows do, an X-only inversion of a synthetic ISIS-2 profile was 5 to 14 km
  wrong.  With it linear in `f_N` between the top and the bottom of each lamina (and the level taken at the bottom) the error
  is that of the O inversion (0.8 and 0.9 km rms at a 2 % step; `tests/unit/test_lamination_ox.py`, the X-only regression).
* **Known truth** (`scripts/x_trace_check.py scenes`, 144 synthetic scenes: 18 alpha-Chapman profiles with a scale height that
  grows with height, foF2 4 to 10 MHz, hmF2 250 to 400 km, 8 draws of 0.5 km range noise, 3 % frequency step, exact group ranges
  integrated independently of the lamination, the true foF2 as the prior of the peak fit).  Medians:

  | traces | levels | highest level / foF2 | rms height error below 0.5 foF2 | hmF2 error, peak fit |
  |---|---|---|---|---|
  | O stops at 0.53 foF2 | 56 | 0.52 | 1.67 km | -84.0 km |
  | O reaches 0.94 | 76 | 0.93 | 1.67 km | -28.7 km |
  | O to 0.53 and X to 0.94 | 112 | 0.93 | 0.93 km | -34.5 km |
  | the same, 20 % of the columns swapped | 111 | 0.93 | 4.80 km | -34.0 km |
  | the same, the whole pass swapped | 94 | 1.01 | 25.6 km | -53.6 km |
  | O only, 20 % of the columns swapped | 56 | 0.52 | 7.76 km | -94.3 km |

  The X trace takes the reach from 0.52 to 0.93, so the peak fit's hmF2 error falls from -84 to -34 km, which equals the case
  where O reaches 0.94.  The remaining -29 to -34 km is the layer model (an alpha-Chapman fit to a topside whose scale height
  grows), not the inversion.  Swapped labels at 5 and 20 % of the columns cost 0.5 and 3.9 km rms and leave hmF2 alone; a whole
  pass with the two traces exchanged is wrong at every level (25.6 km rms, 5 non-positive laminae, 20 samples dropped).
* **TOPIST's own traces, correctly labelled** (`scripts/x_trace_radar.py topist`; 28 ionograms on 7 passes against the radar
  hmF2 and NmF2; the peak fit's foF2 prior is TOPIST's own foF2, which is 0.95 of the radar's at the median (0.73 to 1.19)).

  | | O only | O and X |
  |---|---|---|
  | highest level / TOPIST foF2 (median) | 0.53 | 0.93 |
  | hmF2 less radar, signed median | -110.2 km | -17.9 km |
  | hmF2 less radar, absolute median (pass-bootstrap 90 % interval) | 110.2 km (92.6 to 149.3) | 30.6 km (25.3 to 43.7) |
  | NmF2 less radar, signed median / absolute median | -18.2 % / 24.7 % (25 fits) | -10.1 % / 12.2 % (28 fits) |
  | rms against TOPIST's own profile at the same plasma frequency | 67.2 km | 11.0 km |

  O and X is closer to the radar than O alone on 21 of the 25 ionograms that both fitted; the change in the absolute error is
  -120 to -56 km (90 % interval over the 7 passes).  By pass (n, signed / absolute median): 1973353 (1) -88 / 88 against -6 / 6;
  1978173 (1) +87 / 87 against -50 / 50; 1978180 (2) -153 against -32; 1979171 (11) -106 / 106 against -4 / 44; 1981079 (4)
  -131 against -16 / 27; 1981267 (7) -65 / 93 against -26 / 30; 1981351 (2) -207 against +32 / 45.  **Limits.**  The 28 are on 7
  passes and one pass has 11 of them.  The radar hmF2 runs only 275 to 391 km (standard deviation 28 km), so a constant guess of
  355 km misses by a median 19 km: the O and X result is far better than O alone but **is not better than that guess**.  The
  radar is 56 to 495 km from the satellite.  TOPIST is an automatic scaler and not truth, and the foF2 prior comes from it, so
  the NmF2 is largely the prior's.  Without the foF2 prior the peak fit fails for both (O only -151 km, O and X -219 km and
  NmF2 +110 %), a limit of the peak fit, not of the inversion (earlier script, same selection).
* **Through our tracker** (`scripts/x_trace_radar.py tracker`: the `isr_echo_census` tracker settings, `ox_pair` off and on,
  the tracker's own cusp foF2): **no gain yet.**  Of the tracker's O column, a median 0.53 (0.52 with `ox_pair`) lies within 45
  km of TOPIST's O trace and 0.71 (0.58) within 45 km of TOPIST's X trace; of its X column 0.54 (0.66) lies on TOPIST's X trace
  and 0.09 (0.19) on TOPIST's O.  Fits that worked on both (19 with `ox_pair` off, 18 on): hmF2 absolute median 38.9 km for
  O only and 61.1 km for O and X (38.5 and 57.9 with `ox_pair`); O and X is closer to the radar on 7 of 19 (6 of 18).  The X
  path runs on past the peak (without the stop, `x_stop_frac=None`, 25 of 28 fits fail), so `use_x` drops an X sample whose level
  is above `x_stop_frac` (0.97) of the cusp foF2 and one whose lamina would be non-positive.  Stopping at the radar's foF2
  (oracle) is no better, and keeping only the X samples with tracker confidence 0.5 or 0.8 lowers the share on TOPIST's X
  trace (0.54 to 0.49 and 0.47; with `ox_pair` 0.66 to 0.58 and 0.50), moves the absolute hmF2 median by at most 11 km and leaves
  O and X closer than O only on 5 to 7 of 18 or 19 passes.  So the loss here is the quality of the tracker's X column, not the
  stop.
* **Not done.**  The peak fit is the default `complete_to_peak`; no use of the X trace in the peak fit itself.  No pinned
  result, TV table or default changed (`use_x` off), so nothing is to be rerun.  Whether to turn the option on, and what would
  make the X column good enough (a stricter test of which echo is X, or the whole-ionogram fit as a checker), is open.

## The foF2 ceiling for the peak fit (2026-12-24)

Exploratory, not citable.  `scripts/fof2_ceiling.py` gives the peak fit (`complete_to_peak`, `n_fit` 8) the radar's foF2 in place of the tracker's own
and scores the peak against the radar.  The 126 ISIS ionograms near an incoherent scatter radar (25 passes) are tracked once with the F4 switches and the
peak stop, `ox_pair` off, and inverted O only and with `use_x`; only the foF2 given to the peak fit changes.  The radar foF2 is not available in flight, so
this is a ceiling.  Scores are the median over each pass and then over passes, with the 5th to 95th percentile of the pass-resampled median in brackets.
`reaches` is the class of the pinned census (visible echo to 0.85 of the radar foF2), which also uses the radar's answer.

**How the foF2 enters the fit.**  In `cusp` and `radar` it is a prior on ln NmF2 entered as one more residual (sigma twice the sum in quadrature of half a
grid step and 0.5 per cent of foF2), so the tracked heights can overrule it, and NmF2 is bounded above by 4 times the highest level of the fitted window, that is
foF2 at most 2 times that level.  The bound was hard-coded and is now the setting `nm_max_factor` (default 4, so no result changes).  The `fixed` rows hold NmF2
at the radar value (prior sigma 1e-6 of foF2) with the bound lifted (`nm_max_factor` 1000), and `fixed_cut` also removes every retrieved level above the radar NmF2
before the fit.  `fixed_b` is `fixed` with the bound kept.

| group | inversion | foF2 given to the fit | hmF2 absolute (km) | NmF2 absolute (%) |
|---|---|---|---|---|
| all (126) | O | tracker's | 163.9 [120.7, 197.1] | 47.7 [32.5, 64.9] |
| all | O | radar, prior | 170.1 [68.2, 217.7] | 15.5 [6.8, 41.7] |
| all | O | radar, fixed, levels cut | 170.1 [61.2, 227.2] | 0.0 |
| reaches (59) | O | tracker's | 111.7 [74.4, 129.1] | 31.9 [16.6, 42.4] |
| reaches | O | radar, prior | 66.7 [53.3, 109.6] | 5.6 [1.0, 8.0] |
| reaches | O | radar, fixed | 66.3 [48.5, 102.1] | 0.0 |
| reaches | O | radar, fixed, levels cut | 59.1 [47.9, 102.4] | 0.0 |
| reaches | O+X (47 to 56) | tracker's | 102.8 [72.3, 166.8] | 24.5 [11.1, 39.4] |
| reaches | O+X | radar, fixed, levels cut | 78.7 [45.8, 116.3] | 0.0 |
| rest (67) | O | tracker's | 197.1 [175.8, 261.7] | 57.4 [51.8, 71.5] |
| rest | O | radar, prior | 216.9 [175.8, 243.8] | 41.7 [20.1, 55.0] |
| rest | O | radar, fixed, levels cut | 237.1 [216.9, 266.0] | 0.0 |
| rest | O+X (58 to 61) | radar, fixed, levels cut | 227.2 [188.1, 252.3] | 0.0 |

A constant hmF2 guess (the median radar hmF2 of the other passes) misses by 45 km [33, 60] on all 126 (45 km on `reaches`, 45 km on the rest).  The tracker's foF2
is within 15 % of the radar's on 33 % of 114 ionograms (54 % of 56 on `reaches`, 14 % of 58 on the rest).

* **The soft prior was not the reason.**  With the prior the NmF2 on the rest stayed 42 % off because the bound on NmF2 and the tracked heights overruled
  it.  Holding NmF2 at the radar value gives 0 % by construction, and the hmF2 does not follow: on `reaches` it moves from 112 km (tracker's foF2) to 59 km
  (O, fixed, levels cut), and on the rest it gets worse (197 to 237 km).
* **On `reaches` the gain is real, but it does not beat the constant guess.**  Fixing foF2 at the radar value cuts the median hmF2 error on the 59 from 112 km to 59 km (O,
  levels cut; 103 to 79 km for O+X), yet the constant guess is still 45 km.  Paired on the same ionograms, the change in absolute hmF2 error from the tracker's foF2
  to the fixed radar foF2 with levels cut is -7.1 km [-39.1, +4.1] for O (closer on 33 of 59) and -6.1 km [-42.2, +14.9] for O+X.  Against the constant guess the
  fit is worse by 27.4 km [-7.6, +60.3] for O (closer on 20 of 59) and by 18.5 km [+0.3, +53.1] for O+X (18 of 56).  Over all 126 the fit is closer than the
  constant on 26 of 126 (O) and 20 of 117 (O+X).
* **Moving the radar foF2 by 10 % costs most of the NmF2 gain** (5.6 % to 17.5 and 21.0 % for O on `reaches`), so a useful foF2 must be good to a few per cent.
* **27 of the 126 ionograms have a retrieved level above the radar foF2** inside the lowest 8 levels (26 of them in `reaches`).  Cutting them helps hmF2 on
  `reaches` only from 66 to 59 km (O).

**What limits hmF2: measured, against the radar.**  O only, `fixed_cut`, by the highest retrieved level as a fraction of the radar foF2 (this uses the radar's
foF2 and is not available in flight):

| highest level / radar foF2 | ionograms (passes) | hmF2 absolute (km) | constant guess (km) | fit gap above 1 scale height | fit at a bound |
|---|---|---|---|---|---|
| under 0.50 | 34 (13) | 252.3 [227.2, 290.0] | 44.0 | 97 % | 85 % |
| 0.50 to 0.70 | 29 (14) | 191.1 [141.6, 224.3] | 44.6 | 86 % | 55 % |
| 0.70 to 0.85 | 16 (12) | 61.0 [43.7, 157.1] | 28.8 | 19 % | 25 % |
| 0.85 to 0.97 | 15 (9) | 144.7 [62.9, 219.8] | 30.3 | 0 % | 33 % |
| 0.97 and over | 32 (12) | 40.8 [32.7, 48.3] | 37.0 | 3 % | 6 % |

Where the retrieved profile ends under 0.7 of foF2 (63 ionograms), the peak fit has to extrapolate more than a scale height and misses by 190 to 250 km even with
the true NmF2.  Only when the profile reaches the foF2 does the fit reach about 41 km, which is the same as the constant guess (37 km).  The 0.85 to 0.97 row (145 km, 15
ionograms) does not follow the trend and is not explained.  So the statement that the tracked echo limits hmF2 is supported by this table, with the caveat that the
bins are small and the radar sets the bin edges.

So the foF2 estimate limits NmF2 (where the echo reaches) but is not the main limit on hmF2, and a perfect foF2 does not make the peak fit better than a constant
hmF2.  Nothing was added to the tracker or the retrieval and no pinned result changed.

## WP6 close-out (2026-12-26)

Andrew, 26 December 2026, answering the open choices of WP6 gate G3: the bound of the lateral offset keeps its report-only status and its switch stays off
(`uncertainty.lateral_offset`), and the default tilt of the bound goes from 1 to 10 deg.  10 deg covers the 1.7 to 9.5 deg of IRI's horizontal gradients at the three
latitudes of `wp2_p1_iri3d_lateral`.  The decision on the offset itself (reported, not applied) is that of 25 December.

### What changed

* `tss.l4_retrieval.lateral_offset.DEFAULT_TILT_DEG` is 10 (it was 1); `TILTS_DEG` adds 5 and 10.  `wp6_budget` (key `tilt_deg`) and `trade_space` read the constant.
  An explicit `lateral_tilt_deg` still wins.  Nothing in the default pipeline moves, because the term is off.
* `tss.l4_retrieval.budget_tables.default_folder()` returns the newest of `wp6_p6d_budget`, `wp6_p6c_budget`, `wp6_p6b_budget` and `wp6_budget`.  Until now it
  returned the first pin (22 December: linear lamina law, 12-level peak fit), so `budget_table()` gave WP7 numbers from before the rerun.  The `wp6_budget` figure
  reads `wp6_p6d_budget`.
  (30 December 2026: `wp6_startdefaults_budget`, the rerun on the tracker defaults of 29 December with the tilt at 10 degrees, is now first in `PINNED_FOLDERS`,
  so `default_folder()` and the `wp6_budget` figure read it; `wp6_p6d_budget` stays as the pin the tilt sweep (`wp6_tilt_sweep`, `DEFAULT_PIN`) was made from.)
* Pins (strict, clean trees, on the PC, a pin is never replaced): `data/reference/wp6_p4_lateral_tilt10` (commit bcd8c5a, the two new columns 5 and 10 deg of the gradient
  table; offsets and PHaRLAP rows equal the 22 December pin) and `data/reference/wp6_p6d_budget` (commit 7b2cdce, 540 chain runs, 0 failed, 13.9 min on 18 workers, control
  against `wp6_p6c_coverage` 1108 of 1108 points, difference 0).

### The numbers that move

`wp6_p6d_budget` against `wp6_p6c_budget`: the `lateral_gradient` median and p90 are exactly tan 10 deg over tan 1 deg, 10.10 times, in every row.  Every other bias
column, the random table, the SCI-05 and SCI-07 columns and the total without the lateral term are identical.  Median over the retrieved points, six Chapman profiles, clutter on:

| Configuration | lateral gradient p6c to p6d (m) | total sigma without lateral (m) | total sigma with lateral p6c to p6d (m) |
|---|---|---|---|
| 500 km, 5 m (control) | 293 to 2,964 | 1,172 | 1,204 to 3,272 |
| 900 km, 5 / 10 / 20 / 40 m | 455 / 450 / 439 / 430 to 4,596 / 4,542 / 4,435 / 4,340 | 3,649 / 1,592 / 1,345 / 1,138 | 7,028 / 5,124 / 4,918 / 4,765 with the term |
| 1400 km, 5 / 10 / 20 / 40 m | 754 / 1,016 / 977 / 983 to 7,614 / 10,261 / 9,866 / 9,930 | 10,870 / 10,591 / 3,511 / 3,415 | 16,891 / 15,651 / 11,130 / 11,202 with the term |

The lateral p90 goes from 0.4 to 1.9 km to 4.2 to 19 km.  **At 10 deg the lateral term is the largest unsigned term and sets the total sigma**: the total with it is 1.5 to 4.2 times
the total without it.  The term is an upper bound for a layer tilted by the full angle in the meridian over the whole offset, so the total overstates a typical day.  It matters
wherever a total sigma is read: the WP7 grid when it takes the budget of a configuration.  `wp6_coverage` (SCI-18) is run with the term off and does not change.  WP7 should read
`sigma_h_total_no_lateral_m` for the default pipeline and `sigma_h_total_m` for the bound.

`tab:lateralbound` gains two columns: at 10 deg the median over the levels is 2.3 to 3.4 km at 20 to 70 deg N and the largest deepest-level value is 9.1 km (40 deg N).

### Correction to the budget tables of the Technical Volume

The `wp6_p6c` repin cut the starting value off and changed the random part of the budget tables (starting-value sigma at 900 km 0.53 to 0.57 km to 0.42 to 0.46 km, the 1400 km, 20 and 40 m
total 4.9 km to 3.4 km), but the comparison note of 26 December said the budget was unchanged and the tables of `sec:wp6budget` kept the p6b numbers.  They are now drawn from
`wp6_p6d_budget` (random, bias, spacecraft-band and level tables, text and figure).  The SCI-05 and SCI-07 shares do not move.

### Result recorded for SCI-01, SCI-05, SCI-07 and SCI-18

From the final pins (`wp6_p6b_m2_*` for the M2 gate, which the start cut-off does not touch; `wp6_p6c_*` for the rest):

* **SCI-07** and **SCI-05**, ISIS-1, 7,790 records, clutter on, span: 95.3 % and 93.1 % at threshold or better, SCI-07 median 4.2 km, SCI-05 median 0.027 (clutter off 94.6 % and 91.8 %).  The M2 gate passes.
  Six Chapman profiles, clutter on: SCI-07 median 0.9 km, SCI-05 0.008.
* **SCI-01**, Chapman, clutter on, 30 runs: hmF2 median error 2.9 km, NmF2 0.8 % (targets 20 km and 15 %, met; the equatorial evening 150 km).  ISIS-1, 400 records: hmF2 46.6 km, NmF2 14.0 %,
  against IRI's peak.  Not verified on ISIS data, carried as an open risk (G3 and G4, 24 December).
* **SCI-18**: a sigma for every retrieved point, the coverage stated and not scored.  Within 1 sigma, within 2 sigma, beyond 3 sigma: Chapman off 0.76, 0.96, 0.009; Chapman on 0.54, 0.86, 0.036;
  ISIS-1 off 0.63, 0.80, 0.126; ISIS-1 on 0.44, 0.66, 0.201.

`requirements.yaml` (notes of SCI-01, SCI-07, SCI-18), the SW-01 status line and the SCI-01 verification of Rev H and the SRM (amended in place, `Plans/amend_revh_2026-12-26.py` in the
Dissertation repository) and `srm_catalog.yaml` (regenerated by `scripts/import_srm.py`) carry the same statements.  WP6 is marked complete in `docs/work-packages.md`.

### Not rerun

`wp5_route_one_follow`, the full tracker choice and `wp5_depletion_isis` keep their earlier pins.

## The tilt sweep (2026-12-26, branch `claude/wp6-tilt-sweep`; Andrew: "we should characterize the impact of a range of tilts between 0-10 deg")

One tilt, on or off, does not say how the instrument performs across the conditions that are expected.  `wp6_tilt_sweep` (`data/reference/wp6_tilt_sweep`) gives the budget at every tilt from 0 to 10 deg.

**Method.**  The tilt enters only the unsigned `lateral_gradient` term, which is `|offset| tan(tilt)` level by level.  The pinned levels of `wp6_p6d_budget` keep every level's random sigma,
every bias term and the height error, so the offset of each level is its pinned term divided by `tan(10 deg)`, and the total sigma and the coverage at any tilt follow in closed form
(`tss.l4_retrieval.tilt_sweep`).  No chain run is made.  The study checks the sweep against the pinned table: at 10 deg the median total equals `sigma_h_total_m` and at 0 deg
`sigma_h_total_no_lateral_m` of every configuration to 1e-11 m.

**Expected tilts** (`EXPECTED_TILTS`, marked on the figure): travelling disturbances 0.5 to 3 deg (WP6 plan, after Reinisch et al. 2018), an extreme disturbance 3 to 5 deg, IRI gradients at 45 and 70 deg N
1.7 to 3.5 deg and at 15 deg N 5.4 to 9.5 deg (`wp2_p1_iri3d_lateral`, one date, a monthly median).  None is a measurement of the tilt of a given pass.

**Result** (median total height sigma over the six Chapman profiles, clutter on, in m, at 0, 1, 3, 5 and 10 deg):

| Configuration | 0 | 1 | 3 | 5 | 10 | 10 % above 0 deg at (deg) |
|---|---|---|---|---|---|---|
| 500 km, 5 m | 1172 | 1204 | 1483 | 1944 | 3272 | 1.8 |
| 900 km, 5 m | 3649 | 3668 | 3947 | 4699 | 7028 | 3.3 |
| 900 km, 10 m | 1592 | 1693 | 2281 | 2960 | 5124 | 1.3 |
| 900 km, 20 m | 1345 | 1439 | 1965 | 2760 | 4918 | 1.2 |
| 900 km, 40 m | 1138 | 1248 | 1824 | 2641 | 4765 | 1.0 |
| 1400 km, 5 m | 10870 | 10937 | 11544 | 12918 | 16891 | 3.7 |
| 1400 km, 10 m | 10591 | 10658 | 11148 | 12157 | 15651 | 4.1 |
| 1400 km, 20 m | 3511 | 3762 | 5319 | 6587 | 11130 | 1.1 |
| 1400 km, 40 m | 3415 | 3762 | 5233 | 6489 | 11202 | 1.0 |

The lateral term adds 10 % to the total sigma at 1.0 to 4.1 deg, so within the range of the travelling disturbances it matters at 900 km with the longer antennas and at 1400 km with 20 and 40 m, and
over the IRI gradients at 15 deg N (5.4 to 9.5 deg) it sets the total.  The 1400 km configurations with 5 and 10 m are set by the random and starting-value terms (their total changes by 1.05 to 1.55 times at 10 deg).
Because the sigma grows, the share of height errors within 1 sigma rises with the tilt (900 km, 20 m: 0.16 at 0 deg, 0.20 at 3 deg, 0.32 at 10 deg) and the share beyond 3 sigma falls (0.68 to 0.30).  This is not
an improvement of the instrument: it is a wider sigma covering the same errors.  The SCI-05 and SCI-07 verdicts do not depend on the tilt.

**For WP7.**  `tilt_table(config)` (or `wp6_tilt_sweep.csv`) is one row per tilt for one configuration, with the lateral term, the total sigma, its ratio to the total at 0 deg and the coverage.  A WP7 number that
uses the total sigma (feasibility against SCI-18, the share meeting a sigma target) is shown across the tilt range with it.  `trade_space` itself still logs the coverage at the default tilt (10 deg).

