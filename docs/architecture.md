# Architecture

This is the authoritative interface document for `tss-sim`.  It describes what
each layer is responsible for, what object goes in, what object comes out, which
tier implementations exist or are planned, the fidelity tiers available at each
layer, and the seams that are known to be imperfect.

The code that this document describes is `src/tss/interfaces.py`.  Where the two
disagree, the code is right and this document is stale; say so in the commit
that fixes it.

## Why layers

The simulator generates a known ionosphere, puts it through the instrument, and
then tries to recover it.  Because the truth at L0 is exact, every discrepancy
at L5 can be attributed to the layer that introduced it.  That attribution is
the point.  A monolithic end-to-end model would produce the same final numbers
and would not tell you whether an error came from the absorption model, the
receiver noise figure, the trace extractor or the inversion.

The cost is interface discipline.  Six layers with stable contracts is more code
than three layers without them, and the contracts constrain what a tier is
allowed to do.  That cost is accepted because the dissertation has to defend
error budgets per layer, not just a final profile error.

## Contract rules

These apply to every tier implementation at every layer.  They are stated in the
module docstring of `src/tss/interfaces.py` and are enforced by the shared
contract tests in `tests/contract/test_tier_contracts.py`.

**1.  Inputs are never mutated.**  A tier returns new objects.  The data objects
are frozen dataclasses, which stops accidental field assignment but does not
stop in-place modification of the numpy arrays they hold.  The contract test
checks array contents before and after a call.  If a tier needs to modify an
input array, it copies first.

**2.  Units are SI unless the attribute name carries a suffix.**  `_km`, `_mhz`,
`_db`, `_dbm`, `_deg`, `_mps` and the rest are listed in `src/tss/units.py`.
Fields without a suffix are SI: `ne` is m^-3, `nu` is s^-1, `freq_hz` is hertz,
`group_delay_s` is seconds, `b_field_t` is tesla.

**3.  Physical impossibility is a result, not an error.**  A tier that cannot
answer for a given input returns a result with the relevant entries masked and a
reason recorded in `flags`, rather than raising.  The band edges are the
motivating case.  Below the local plasma frequency at the spacecraft the wave is
evanescent and there is no measurement to report; that is a fact about the
ionosphere, not a bug, and a campaign that sweeps frequency across the band must
be able to run straight through it.  `EchoSet.flags` carries `"evanescent"` and
`"penetrating"` per row for exactly this.  Exceptions are reserved for
programming errors and for configurations that cannot be built.

**4.  Randomness comes from an injected generator.**  A tier draws only from the
`numpy.random.Generator` passed to it.  No tier calls `numpy.random` at module
level, seeds anything itself, or reads the clock.  The pipeline creates one
generator from the campaign seed and splits it per configuration, so two
configurations in the same campaign do not share a noise realisation and a
single configuration reruns identically from its recorded seed.

**5.  Every tier describes itself.**  `describe()` returns a JSON-serialisable
mapping that goes verbatim into the run manifest.  Any setting that can change a
result belongs in it.

## Data objects

All are frozen dataclasses in `src/tss/interfaces.py`.

| Object | Produced by | Carries |
| --- | --- | --- |
| `IonosphereState` | L0 | `alt_m`, `ne`, `nu`, `te`, `b_field_t`, location, epoch, `source`, `extra` |
| `PlatformState` | campaign / orbit | `alt_m`, `lat_deg`, `lon_deg`, `velocity_ned_mps` (local north-east-down), `attitude_quat`, `epoch` |
| `EchoSet` | L1 | parallel arrays of `freq_hz`, `mode`, `group_delay_s`, `amplitude_db`, `absorption_db`, optional `doppler_hz`, `aoa_deg`, `reflection_alt_m`, `flags` |
| `SweepSchedule` | campaign / L2 | `f_start_hz`, `f_stop_hz`, `k_f_hz_per_s`, `sweep_period_s`, `direction`, `nonlinearity_ppm` |
| `ReceivedSignal` | L2 | `samples` as `(n_channels, n_samples)` complex, `fs_hz`, the `sweep` actually transmitted, `noise_floor_dbm_hz`, `flags` |
| `Ionogram` | L3 | `freq_hz`, `virtual_range_m` and `snr_db` as `(n_freq, n_modes)`, optional `doppler_mps`, `aoa_deg`, `residual_range_bias_m` |
| `DensityProfile` | L4 | `alt_m`, `ne`, optional `ne_sigma`, `alt_sigma_m`, `alt_cov_m2` (n x n height covariance, random part only; WP6) |
| `Assessment` | L5 | `configuration`, `requirements` keyed by requirement ID, `errors`, `flags` |

Two details are worth calling out because they are easy to get wrong.

`PlatformState` is a first-class input to L1 and to the L3 novel algorithms, not
a detail buried inside an orbit propagator.  C3 rests on the platform's motion
being large and precisely known, so the motion has to be visible at the
interface where the algorithms that exploit it live.

`ReceivedSignal` carries the sweep that was actually transmitted, not the sweep
that was requested.  L3 de-chirps against what was sent.  This matters because
INS-21's single-reference architecture means the same object is the de-chirp
reference, which is what makes the range-correlation credit claimed in Chapter 5
of the Technical Volume legitimate rather than assumed.

## L0  Ionosphere state

**Responsibility.**  Produce the truth ionosphere at a location and epoch on a
given altitude grid.  Nothing in L0 knows that a radar exists.

**In.**  `lat_deg`, `lon_deg`, `epoch`, `alt_m`.
**Out.**  `IonosphereState`.

A backend that cannot supply electron-neutral collision frequency directly
should derive one from an atmosphere model rather than leave `nu` as `None`,
because L1 absorption needs it.  `b_field_t` is optional in the dataclass but is
needed by the magnetoionic splitting in L1 and by the X-mode cutoff used in the
band-edge study, so in practice any tier used for a scored run supplies it.

`extra` carries scalar diagnostics such as `nmf2`, `hmf2_km` and
`solar_zenith_deg`.  Studies may read them.  No tier may depend on a key being
present.

| Tier | Module | Fidelity | Status |
| --- | --- | --- | --- |
| `chapman` | `src/tss/l0_ionosphere/chapman.py` | Closed-form alpha-Chapman with a parametrised topside scale height.  Fast, smooth, used for V1 limiting cases and the fast tier of the trade study. | Delivered |
| `iri` | `src/tss/l0_ionosphere/backends.py` | IRI-2020 with the implementation a configuration option: `model: pharlap` (the default, through `matlab_iri`) or `model: pyiri` (through `iri2020`).  The reference truth for most campaigns. | Delivered |
| `iri2020` | `src/tss/l0_ionosphere/backends.py` | IRI-2020 through PyIRI 0.1.7.  Its topside H0 follows the NeQuick G law, not IRI-2020's; see `docs/topside-model-campaign.md`. | Delivered |
| `tabulated` | (none) | Planned as a tier.  Stored profiles are read today by the data layer (`src/tss/data/`) and the studies that need them, and `linkbudget.TabulatedProfile` wraps one for the link budget. | Not a registered tier |
| `matlab_iri` | `src/tss/l0_ionosphere/backends.py` | Reads the `.mat` output of the MATLAB IRI batch generator.  Used for the 1.2 million profile band-edge set, which is generated MATLAB-side. | Delivered |
| `translated` | `src/tss/l0_ionosphere/translated.py` | Wraps another L0 tier and moves its plasma: offset, ramp, vertical drift, stretch about the peak, horizontal drift.  The moving truth of route two (`docs/route-two.md`). | Delivered |
| `nequick2` | `src/tss/l0_ionosphere/nequick.py` (not yet written) | NeQuick 2, giving a second independent topside formulation.  Needed for V2 cross-fidelity at L0. | Planned, WP1 |
| `perturbed` | `src/tss/l0_ionosphere/perturbations.py` | Wraps another L0 tier and superposes travelling disturbances, gradients and depletions. | Module present; not a registered tier.  WP1 |
| `bubble` | `src/tss/l0_ionosphere/bubbles.py` (not yet written) | Equatorial plasma depletion structures. | Planned, WP10, goal level |

**Fidelity ladder at L0.**  `chapman` for analytic tractability, `iri` or
`nequick2` for realism, `perturbed` on top of either for structure, `tabulated`
for real measured profiles.  The ladder is used by V2: an answer that changes
materially between `iri` and `nequick2` is an answer that depends on the
topside model rather than on the instrument, and has to be reported that way.

## L1  Propagation

**Responsibility.**  Turn a truth state plus a platform state into the echoes
that return to the platform.  Group delay, amplitude, absorption, magnetoionic
splitting and Doppler.

**In.**  `IonosphereState`, `PlatformState`, `freq_hz`, `rng`.
**Out.**  `EchoSet`.

Rows are one per (frequency, mode, ray).  The arrays are parallel and
one-dimensional so that an analytic tier and a ray-traced tier can return the
same object with different row counts.  A ray-traced tier that finds three rays
at one frequency returns three rows; the analytic tier returns one.

| Tier | Module | Fidelity | Status |
| --- | --- | --- | --- |
| `analytic` | `src/tss/l1_propagation/analytic.py` | Vertical incidence, Appleton-Hartree phase refractive index integrated to the reflection height.  No off-vertical geometry. | Delivered |
| `absorption` | `src/tss/l1_propagation/absorption.py` | Non-deviative and deviative absorption from `ne` and `nu`.  Composed into the analytic tier. | Delivered and tested, WP2 |
| `magnetoionic` | `src/tss/l1_propagation/magnetoionic.py` | O and X mode separation and the X-mode cutoff shift; the lateral offset of the reflection point (`lateral_offset_m`, Budden 13.44, WP6 P4). | Delivered |
| `raytrace` | `src/tss/l1_propagation/raytrace.py`, `matlab/tss/tss_raytrace_vertical.m` | PHaRLAP `raytrace_3d` at vertical incidence through the same state, field and collision frequency as `analytic`: O and X group range, reflection height, magnetoionic absorption and the lateral offset of each ray.  MATLAB-side, read back through the file bridge (CSV, tagged by the inputs); a missing ray file raises and never falls back to `analytic`.  Off-vertical fans (`fan_half_angle_deg` above 0) and horizontal gradients are not built.  Checked against `analytic` by the pinned study `wp2_raytrace_v2`; the lateral offset on the 3-D IRI grid is examined by `wp2_p1_iri3d_lateral`. | Vertical incidence delivered, WP2 P1; fans outstanding |
| `oblique_ground` | `src/tss/l1_propagation/oblique_ground.py` | Ground-to-ground one-hop skywave tracer for a tabulated profile on a spherical Earth: MUF of a range, skip distance, the low ray of a given ground range or group path.  Ordinary mode, field-free, stratified; echoes turning below 150 km are not counted.  Checked against PHaRLAP `raytrace_3d` (`matlab/tss/tss_oblique_ground.m`).  Not a registered tier; used by `topside_bottomside_link` and `topside_bottomside_link_isr`.  Figures `link_peak_share`, `link_update_dose`, `link_isr_check`; `docs/topside-bottomside-link.md`. | Delivered, exploratory (31 Dec 2026) |
| `offvertical` | `src/tss/l1_propagation/offvertical.py` | Truth rows for echoes that do not come from straight below: a tilted layer (the vertical profile, group path times cos tilt, replaces the vertical trace) and a planar bubble wall seen from inside the depletion (adds a trace).  Not a registered tier: `off_vertical_echoes` makes the rows, `merge_off_vertical` adds them to a tier's echo set.  Ordinary mode, no field, infinite smooth plane, so the amplitude is a specular upper bound.  Fills `aoa_deg`.  Figure `offvertical_truth`. | Delivered, A1 of the oblique-echo plan; PHaRLAP fan check outstanding |
| `doppler` | `src/tss/l1_propagation/doppler.py` | Platform-motion Doppler per ray, which is the input C3 has to work from. | Implemented (28386d6), WP2 and WP5 |
| `facet` | `src/tss/l1_propagation/facet.py` | Compact facets by the plate model (`plate_echo.echo_track`), one call per sweep of a drift-mode sequence: group and phase delay, Doppler, rows flagged `facet:<id>`; straight track or the orbit by Earth flattening, exponential or tabulated L0 topside; optional O-mode layer echo (`layer:O`).  A plate may carry a diffuse halo of point scatterers (`halo`, rows flagged `halo:<id>`; `docs/drift-tier.md` section 14).  Phase 3: field-aligned sheets (`kind: sheet`), and on the orbit 3-D plates and sheets by `sphere.py` (each ray flattened in its own plane).  See `docs/drift-sequence.md`, `docs/drift-tier.md`. | Implemented, WP5 Phases 2 and 3 |

**Fidelity ladder at L1.**  `analytic` is fast enough to sweep large campaigns
and is exactly the thing V2 checks against `raytrace` (`data/reference/wp2_raytrace_v2_rule`;
the analytic group range is within one range cell or one A1 frequency step of PHaRLAP
in every row, but its absorption has no magnetic field).  The analytic tier cannot
produce off-vertical echoes or ground and oblique returns at all.  The truth rows
of `tss.l1_propagation.offvertical` (a tilted layer and a planar bubble wall,
26 December 2026) are added to its echo set by the caller; a result that depends on
clutter geometry beyond those two structures is still out of its reach.

## L2  Instrument

**Responsibility.**  Everything between the echoes arriving at the spacecraft
and complex baseband samples leaving the receiver.  Sweep generation, antenna
response, front end, noise, oscillator phase noise, transmit-to-receive leakage.

**In.**  `EchoSet`, `SweepSchedule`, `rng`.
**Out.**  `ReceivedSignal`.

**Fidelity switches of the WP5 re-baseline.**  Two are off by default until it is
frozen: `clutter.plasma_resonances.row_jitter` (L1, `docs/tracker.md`) and the
echo Doppler in the samples, `instrument_overrides.transmit_impairments.doppler`.
`simulator_preset: rebaseline` turns both on and `legacy` names both off, as
every result pinned before the re-baseline had them.  `instrument_overrides`
overrides any block of the instrument file for one run.

This is where the instrument's real impairments live, and it is the layer that
decides whether the concept closes.  The electrically small antennas give poor
radiation efficiency at the bottom of the band, the sub-watt transmitter leaves
little margin, and continuous-wave operation means the transmitter is running
while the receiver is listening.

| Tier | Module | Fidelity | Status |
| --- | --- | --- | --- |
| `linkbudget` | `src/tss/l2_instrument/linkbudget.py` | Power budget from transmitter through antennas, path, absorption and external noise to SNR per range cell.  Migrated with its 21 unit tests. | Delivered, WP3 |
| `baseline` | `src/tss/l2_instrument/baseline.py` (with `receiver.py`, `receive_chain.py`, `impairments.py`, `oscillator.py`, `fading.py`) | Sweep synthesis, mixing, filtering, quantisation, thermal and external noise, phase noise against INS-26, leakage, and the drift-mode sequence path. | Delivered, WP3 and WP5 |
| `waveform` | `src/tss/l2_instrument/waveform.py` | Sweep law generation including the INS-02 frequency step law and sweep nonlinearity. | Delivered, WP3 |
| `antenna` | `src/tss/l2_instrument/antenna.py` | Electrically small antenna efficiency, pattern and impedance against frequency. | Delivered as part of the link budget, WP3 |
| `leakage` | `src/tss/l2_instrument/leakage.py` | Transmit-to-receive coupling as a frequency-dependent isolation profile, scoring INS-23, plus the de-chirped residual that scores INS-24. | Delivered, WP3 (complete, 2026-10-29) |
| `vector` | `src/tss/l2_instrument/vector_array.py` (not yet written; `src/tss/l3_signal/vector.py` is a stub) | Three-channel vector receive for INS-18. | Planned, WP11, goal level |

**Fidelity ladder at L2.**  The link budget answers "is there enough signal" in
closed form without generating samples.  The baseline receiver generates samples
and therefore can show what the processing actually has to cope with.  Both are
kept, because the closed-form answer is what makes the sample-level answer
checkable: if the measured SNR out of L3 does not match the link budget
prediction for the same configuration, one of the two is wrong, and that
comparison is a V1 test.

## L3  Signal processing

**Responsibility.**  De-chirp against the transmitted sweep, transform, map bin
index to apparent range, detect traces and form the ionogram.

**In.**  `ReceivedSignal`, optionally `PlatformState`.
**Out.**  `Ionogram`.

`virtual_range_m` is `(n_freq, n_modes)` with NaN where no trace was detected.
`snr_db` is parallel to it.  `doppler_mps` is populated only when the
implementation actually resolved Doppler, which is the whole point of C3, or
when the baseline tier's `ionogram_doppler` predicts it from the ephemeris
(`flags["doppler_processing"]` marks that case, `docs/ins09.md`).  A tier that
leaves `residual_range_bias_m` as `None` states no bias, and L5 records INS-09
as `not_evaluated` rather than as a failure.

| Tier | Module | Fidelity | Status |
| --- | --- | --- | --- |
| `baseline` | `src/tss/l3_signal/dechirp.py`, `transform.py`, `ionogram.py`, `detect.py` | De-chirp, windowed transform, bin-to-range mapping, CFAR-style trace extraction. | Delivered, WP4 (M2 met 2026-11-06) |
| `tracker` | `src/tss/l3_signal/tracker.py` | The trace tracker used by `baseline` (`extractor: tracker`): labelled O and X traces by track-before-detect and self-consistency (`docs/tracker.md`).  Frozen on 15 December 2026 with `low_start` on (ledge falls and a downward extension of the O trace; studies `wp6_late_start` and `wp6_low_start`) and the rise limit at 0.60; `preset: pre_freeze` gives the tracker of before.  `uh_start` (on by default since 12 December 2026; `uh_start=False` or `preset="legacy"` turn it off): the lowest resonance line read as the upper hybrid; clutter switch `row_jitter` (off); studies `wp6_start_fix` and `wp6_start_unseen`.  `second_reading.py` (WP6 P5, a fitted second reading) is used only by the depletion screen with `reader: second`, and changes nothing here.  Four F4 switches, all off by default and used only by the ISIS-2 scoring (`xo_order="predicted"`, `streak_bridge`, `fn_prior="moving_trace"`, and the stop rule `trace_end`, which the adapter keeps off): study `wp6_f4_stage_b`; none meets an exit line, F4 closed as a limit on 23 December 2026 (`docs/tracker.md`).  O/X work (23 December 2026, off by default): `ox_jumps.py` (sorts the jumps of the O path; study `ox_jump_sort`), `ox_pair.py` (the `ox_pair` switch: the O and X traces paired by one profile and the field) the `ox_switch_cost` switch and, on `claude/ox-pass-level`, `ox_pass.py` (one O/X answer for a run of ionograms; a function, `ox_pair_force`) (`docs/tracker.md`, last sections). | Delivered (WP4); frozen 15 December 2026 |
| `drift` | `src/tss/l3_signal/drift.py` | Drift mode over a sequence of sweeps (`Pipeline.run_sequence`): the ephemeris platform Doppler removed, the facet echo range-gated per sweep, Doppler from phase steps, route one's power peak against Doppler zero crossing, with the extended-reflector refusal; the first delay of each record gated out, velocities converted at the gate's transmitted frequency, an explicit N(h) prior (onboard: the tracker's f_N from an ionogram of the same scene, `Pipeline.run_prior_ionogram`, `onboard_prior_from_ionogram`); a windowed detector at a stated false-alarm rate per sequence (1e-2, divided over the sequence's cells) and an optional range gate from the trace.  The Cramer-Rao bound is `novel/drift_crb.py`.  Joint estimators (`novel/route_one_joint.py`, option `estimator`: `pinned`, the default, `joint`, `joint_fading`) form `drift_sigma_mps`, and the fading one `tau_c_fit_s`, on the echoes route one accepts; its optional ambiguity check (`ambiguity_margin`, off) declines an echo with a second likelihood maximum close to the best.  One receive channel.  Up and down sweep pairing is not the contribution; it is the ionogram-mode INS-09 check (`novel/sweep_pairing.py`, WP5 Phase 5).  See `docs/drift-tier.md`. | Implemented in part (no halo; sigma with the joint estimators only), WP5 Phase 3, C3 |
| `aoa` | `src/tss/l3_signal/aoa.py` (not yet written) | Arrival angle and polarization mode separation from the vector channels. | Not started, WP11, C5, goal level |

**Bin index to apparent range.**  This mapping is where the FMCW-specific
errors enter and it deserves its own note.  The de-chirped beat frequency maps
to apparent range through the sweep rate, so a sweep rate error, a sweep
nonlinearity and a Doppler shift all appear as range errors that are
indistinguishable in a single sweep.  `Ionogram.residual_range_bias_m` exists to
carry the part of that error the processing knows it has not removed, so L4 and
L5 can propagate it rather than silently absorbing it into the profile.

## L4  Retrieval

**Responsibility.**  Invert virtual height to true height by lamination, giving
electron density against true altitude with an uncertainty.

**In.**  `Ionogram`, `PlatformState`.
**Out.**  `DensityProfile`.

Topside inversion runs downward from the spacecraft.  The starting density is
the local plasma density at the spacecraft, which in a real mission comes from
an in-situ probe or from the lowest usable sounding frequency, and in the
simulator can be taken from truth to isolate the inversion error from the
starting-value error.  Which of those was done is recorded in
`DensityProfile.flags`, because the two give materially different error budgets
and a result that does not say which is not usable.

| Tier | Module | Fidelity | Status |
| --- | --- | --- | --- |
| `lamination` | `src/tss/l4_retrieval/lamination.py` | Laminar inversion, plasma frequency linear in height per lamina; field-free and magnetoionic (Budden 12.13), the latter scored.  `use_x` (24 December 2026, off by default): the X trace inverted with the O trace by `tss.l1_propagation.lamination_ox` (`docs/error-budget.md`, last section). | Delivered (WP4, M2) |
| `error_budget` | `src/tss/l4_retrieval/error_budget.py` | Propagates the range and starting-value errors into `alt_cov_m2`, `alt_sigma_m` and `ne_sigma` (first order, dense; the sounding frequencies are exact), behind `uncertainty.enabled` (off by default); with the calibrated range sigma (`range_sigma.py`, lag-1 band), the starting value by quadrature, and the bias budget and `flags['alt_sigma_total_m']` (`bias_table.py`); the first-lamina term and `flags['first_lamina']` (`first_lamina.py`, table `config/uncertainty/first_lamina.yaml`; the term only with `uncertainty.first_lamina`, off by default); the field-model term and `flags['field_model']` (`field_model_error.py`, table `config/uncertainty/field_model.yaml` from `wp6_field_error`; unsigned; the term only with `uncertainty.field_model`, off by default); the lateral-deviation term `lateral_gradient` and `flags['reflection_offset_m']` (`lateral_offset.py`, from `l1_propagation.magnetoionic.lateral_offset_m`; unsigned, report-only, default tilt 10 deg since 26 December 2026; only with `uncertainty.lateral_offset`, off by default); `budget_table(config)` (`budget_tables.py`: the pinned random and bias tables per WP7 configuration, the newest of `data/reference/wp6_p6d_budget` and its predecessors); `docs/error-budget.md`. | Delivered (WP6 complete 2026-12-26; first-lamina Option B 2026-12-07) |
| `peak` | `src/tss/l4_retrieval/peak.py` | Completes the profile to the F2 peak: alpha-Chapman layer with a free topside scale height fitted to the lowest retrieved points, foF2 from the tracker's cusp fit (ground echo as cross-check) as a prior, the parabolic layer's spread added to the sigma; returns a `PeakEstimate` (NmF2, hmF2, Hp, each with a sigma) in `flags['peak']` and, on request, model-derived points masked in `flags['model_derived']` (excluded from the span scores).  Behind `Pipeline(peak=...)`, off by default; `docs/error-budget.md`.  With the peak on, `attach_peak` also stores `flags['peak_flag']` (`peak_flag.py`, coefficients in the generated `peak_flag_rule.py`): a reporting-only label, `unreliable`, from a fixed 21-quantity score of what the retrieval already reports; it changes no estimate (1 Jan 2027, `docs/hmf2-misses.md`). | Delivered (WP6 Phase 2); flag added 2027-01-01 |
| `whole_fit` | `src/tss/l4_retrieval/whole_fit.py` | The whole-ionogram fit (24 December 2026, exploratory, off by default, not in the pipeline): one smooth profile (Chebyshev form of the TOPIST profile, with a Chapman layer for the model spread) fitted to the O and X traces together through the magnetoionic forward model of both modes, with a foF2 prior or none; `compare_with_layered` says where it and the layered retrieval disagree and whether it can explain the traces.  A checker, not a replacement: the layered retrieval stays the default.  `docs/whole-fit.md`; scripts `wif_topist_radar.py`, `wif_scenes.py`. | Partial (WP6, exploratory) |
| `cross_mode` | `src/tss/l4_retrieval/cross_mode.py` | The cross-mode test (24 December 2026, exploratory, off by default, not in the pipeline): the X trace that the O-only layered profile predicts, through the magnetoionic forward model of `whole_fit`, against the observed X trace; `cross_mode_check` returns `consistent`, `inconsistent` (with the bands) or `cannot_check` (the profile used the X trace, too few X samples inside the measured levels, or a scattered X trace).  The first test of the checker; needs no smooth fit.  `docs/whole-fit.md`; scripts `wif_structure.py`, `cross_mode_topist.py`, `wif_radar_tracker.py`. | Partial (WP6, exploratory) |

L4 is gated by L3.  Until WP4 delivers an ionogram, there is nothing to invert
and an L4 tier would be tested only against synthetic ionograms, which tests the
inversion arithmetic and nothing about the instrument.

## L5  Assessment

**Responsibility.**  Score the retrieval against the L0 truth it started from,
and score the run against the requirement set, per configuration.

**In.**  `DensityProfile`, `IonosphereState`, `Ionogram`, `configuration`.
**Out.**  `Assessment`.

`Assessment.requirements` maps a requirement ID to a record carrying the
achieved value, the threshold and goal it was scored against, the verdict and
the margin.  The requirement set comes from
`config/requirements/requirements.yaml` and from nowhere else; see
`docs/requirements-traceability.md`.

`configuration` is mandatory.  Section 1.3 of the proposal reports results per
configuration, and a result without its configuration is not a result.  The
campaign validator refuses a campaign that names no configurations for the same
reason.

| Tier | Module | Fidelity | Status |
| --- | --- | --- | --- |
| `standard` | `src/tss/l5_assessment/scoring.py`, `requirements_check.py`, `standard.py` | Truth-versus-retrieval error metrics and requirement scoring. | Delivered, WP0 and WP6 |
| `feasibility` | `src/tss/l5_assessment/feasibility.py` | Labels each cell of the WP7 grid on the 27 scored requirements: the subset and its hash, the share verdicts of SCI-05 and SCI-07 against the INS-01a bars with Wilson intervals, the logged statistics of INS-10, SCI-01 and SCI-18, the cell label, the surface of one panel. | Partial (P1, 2026-12-24); the study is `tss.studies.trade_space` |

Requirements absent from the achieved mapping are reported as `not_evaluated`
rather than dropped, so an assessment always shows the full set and it is
obvious what a campaign did not reach.  That choice makes assessments more
verbose and it is worth the verbosity, because a silently shortened requirement
table reads as a clean sweep.

## Import direction

A module imports only modules at its own rank or below.  From the bottom:

1. support: `constants`, `units`, `interfaces`, `registry`, `config`,
   `provenance`, `requirements`, `sweep_law`, `windows`, `data`, `platform`;
2. L0 to L5, in order;
3. `pipeline`;
4. `studies`, `verify`, `figures` (`figures` includes the illustrative 3-D renderer `scene3d` and `figures/illustrate/`, see `docs/illustrative-figures.md`);
5. `cli`.

`tests/contract/test_layering.py` enforces it, for imports at module level and
inside functions alike, and holds the studies to each other's public names.
Until 2026-11-08 five imports ran upward (code review F4).  Physics that two
layers share lives in the lower of them, or below both: the collision frequency
in `tss.constants`, the window tapers in `tss.windows`, and the stratified
group-path model (field model, lamination kernels, thickness solver) in
`tss.l1_propagation.lamination`, which L3's tracker and L4's retrieval tiers
both use.  The old import paths still work through re-exports.

## Known seams

A seam is a place where the implementation does not match the architecture this
document describes.  They are listed rather than hidden, because an
undocumented seam is how a reviewer loses confidence in everything else.

### The migrated link budget is not split along layer lines

`src/tss/l2_instrument/linkbudget.py` is kept whole.  It arrived from the
author's earlier work as a single Python module with a MATLAB peer and 37
passing unit tests, and it contains, mixed together:

* transmitter power, antenna efficiency, receive chain noise figure and external
  noise, which properly belong to **L2**;
* the free-space and spreading terms and the absorption call, which properly
  belong to **L1**;
* the plasma frequency and reflection condition it uses to decide whether there
  is an echo at all, which properly belongs to **L0**.

L1 now owns its own absorption integral and collision frequency
(`tss.l1_propagation.absorption`, `tss.constants`), and the tiers use those.  The
import that once ran from L1 into the link budget is gone, and the layering test
would fail on it.  What remains of the seam is duplication: the link budget
keeps its own copies of the collision frequency and the absorption integral
beside L1's (code review F12).  The rest of this section is the original
rationale, kept for the record.

**Why it is left this way.**  Splitting the module means moving code that is
covered by 21 passing tests, and the tests are written against the module's
current call signatures.  Doing that before WP4 lands would trade real, existing
coverage for tidiness at exactly the moment the codebase most needs a trustworthy
L2, because WP3 leakage work is the critical path and it builds on this module.
The risk of the split is not that it is hard, it is that a subtle transcription
error in the move would not be caught, since the tests would be moving at the
same time.

**What it costs.**  The import direction is wrong: L1 depends on L2, which
violates the rule that a layer may reference `interfaces` but never a sibling
layer.  A reader following the layer structure will not find the absorption
implementation where the structure says it should be.  And the link budget
cannot currently be run with an L0 tier other than the one it assumes
internally.

**When it is fixed.**  The physical split is scheduled for the start of WP4.
The order is: freeze the link budget tests, extract the L1 terms with the tests
duplicated on both sides until they agree, extract the L0 terms, then delete the
re-exports and the duplicated tests.  Until then the re-export lines carry a
`# seam` comment and this section is the explanation.

### The analytic L1 tier cannot produce off-vertical echoes

The analytic tier is vertical-incidence only.  Ground returns, oblique
propagation and the horizontal gradients that produce spread-F style traces are
outside it.  Off-vertical truth rows for a tilted layer and a planar bubble wall
come from `tss.l1_propagation.offvertical` (A1 of the oblique-echo plan,
26 December 2026), flagged `clutter:offvertical:<kind>` and merged by the caller
with `merge_off_vertical`; they are ordinary-mode, field-free and specular.  Any result about clutter, about arrival angle, or about the effect
of horizontal structure is therefore not addressable until the PHaRLAP tier
lands in WP2.  Results produced with the analytic tier state that limitation.

### Doppler is generated at L1 but exploited at L3

`EchoSet.doppler_hz` is filled by L1 from the platform velocity and the
reflection geometry.  The algorithms that separate Doppler from range live at
L3 and need `PlatformState`, which is why `form_ionogram` takes it as an
optional argument.  The seam is that L3 therefore has to reconstruct geometry
that L1 already knew.  This is deliberate: giving L3 the L1 geometry directly
would let the decoupling algorithm cheat, and the whole of C3 is the claim that
the algorithm can recover it from the received signal alone.  The cost is some
duplicated geometry code.

### Sub-megahertz noise is extrapolated

The external noise reference used by the link budget is measured down to about
0.6 MHz.  Below that it is extrapolated.  The band edge of 0.33 MHz therefore
rests on an extrapolation, and C1 is stated as resolved only where a measured
reference exists.  WP12 exists to replace the extrapolation with a measurement.
Until it does, any L5 verdict on INS-01 coverage below 0.6 MHz carries a flag
saying the noise reference was extrapolated.  The bracket on the sky at the band edge, 1e7 to 4e7 K, and what it does to each antenna length are in the `sky_noise_bracket` study (WP12 P1).  The quiet floor from Wind/WAVES RAD1 at 0.28 to 1.04 MHz (WP12 P2, 1.4e7 K at 0.33 MHz on the lowest-kernel edge, 1.1e7 to 4.3e7 K with the budget) is the `wp12_wind_sky_floor` study; it does not change the noise model.  L2 takes the bracket as an option, `BaselineInstrument(sky_edge_k=...)` (`docs/sky-edge-level.md`), and the named WP12 levels as `BaselineInstrument(sky_reference=...)` (`tss.l2_instrument.sky_reference`, `docs/wp12-p5-noise-model.md`); the default is unchanged.  The working levels are the range Andrew adopted on 31 December 2026; the L2 default is unchanged.  The intermittent AKR-like emission is not a level: `tss.l2_instrument.natural_interference` gives an availability (a probability and a share of soundings) for the link budget or L5, from published statistics (WP12 P3).  The census of noise bands on ISIS ionograms near 1,400 km (`wp12_isis_noise_bands`, WP12 P4, `docs/wp12-isis1-census.md`) is a study with its own data source (`tss.data.spdf_isis1_os2`); it gives an upper bound on the occurrence of natural bands, not a level, and no tier reads it yet.
