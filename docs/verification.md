# Verification and validation

Verification runs at four levels.  Each answers a different question, each has
reach that the others do not, and each has limits that have to be stated because
a verification claim without its limits is not a verification claim.

| Level | Question it answers | Where it lives |
| --- | --- | --- |
| V1 | Is the code internally consistent and does it behave correctly in cases where the answer is known in closed form? | `tests/`, driven by `pytest` and by `tss verify --level V1` |
| V2 | Do two independent implementations of the same physics agree? | `src/tss/verify/v2_crossfidelity.py`, `matlab/tss_verify_transcription.m` |
| V3 | Does the model reproduce published results? | `src/tss/verify/v3_literature.py`, `tests/verify/` |
| V4 | Does the model reproduce archived real measurements? | `src/tss/verify/v4_archive.py`, `src/tss/studies/isis_validation.py` |

**As built (2026-11-08).**  The checks of every level live in one module,
`src/tss/verify/levels.py`, registered by level.  The per-level modules named in
the table, `tests/verify/` and `matlab/tss_verify_transcription.m` are the
design and do not exist yet.  The V2 transcription check is skipped until WP8
adds its MATLAB-side verifier (code review F6).

`tss verify --level all --write` runs everything available on the machine and
writes a report under `results/verification/`, with a manifest.  Cases that
could not run, because MATLAB or PHaRLAP or a cached data set is absent, appear
in the report as skipped with the reason.  They are never silently omitted.

## V1  Internal consistency

**What it covers.**

*Unit tests.*  The ordinary kind, per module, colocated by layer under
`tests/`.  These check the arithmetic, the handling of edge inputs, the shapes
and dtypes of returned arrays, and the behaviour at the boundaries of the valid
domain.

*Contract tests.*  Every registered tier is run through the shared tests in
`tests/contract/test_tier_contracts.py`, which check the four contract rules from
`src/tss/interfaces.py`: inputs are not mutated, the declared object type comes
back, `describe()` round-trips through JSON, and two calls with the same seeded
generator give bitwise identical output.  A new tier gets these for free by
being registered.

*Closed-form limiting cases.*  Where the physics has an analytic answer, the
code is checked against it.  Vertical incidence in a parabolic layer gives a
known virtual height.  Absorption with collision frequency set to zero gives
zero absorption.  A Chapman layer at its peak gives a known plasma frequency.
Free space with the ionosphere removed gives the geometric range.  The
de-chirped beat frequency for a single stationary target gives the known
apparent range exactly, with no window and no noise.  These cases are where a
sign error or a factor of two is actually caught; a test that only checks that
the output has the right shape catches almost nothing.

*Convergence.*  Numerical results are checked to converge as the grid refines,
the sample rate rises or the integration step shrinks, and the operating value
is chosen with margin over the point where the answer stops moving.
Convergence tests carry `@pytest.mark.slow` and are excluded from the fast
suite.

*Conservation and consistency between layers.*  The SNR that L3 measures for a
given configuration must match what the L2 link budget predicts for the same
configuration, within the loss the processing is known to introduce.  A
mismatch means one of the two is wrong, and this comparison is one of the more
productive V1 tests because it couples a closed-form calculation to a
sample-level simulation.

**What it cannot reach.**  V1 checks that the code does what the author
intended.  It cannot check that the intention was right.  A model built on a
wrong physical assumption passes V1 completely, because every test was written
by the same person who made the assumption.  That is the whole reason V2 to V4
exist.

*The propagated uncertainty (WP6 P1b).*  The first-order height covariance is
checked against Monte Carlo at two levels.  At L4 level (`wp6_uncertainty`,
`wp6_f0`) the starting-value term by quadrature is within 10 % of a 200-draw Monte
Carlo on all twelve cases.  Through the whole chain (`wp6_mc`, 1,200 runs) the
spread over 100 noise seeds is 0.81 to 1.27 of the calibrated range term in eight
of twelve cells; the rest are explained (noise does not move the heights, or the
start changes between seeds).  The limit: a noise Monte Carlo sees only the error
that changes between seeds, and most of the tracker's error repeats in every seed,
so the calibrated sigma itself is tested by its coverage on ISIS-1 (V4).

**Where the tests live.**  `tests/unit/` (one file per module or study) and
`tests/contract/` (tier contracts, metadata, import cost, layering).  Run with `pytest -q`,
or `pytest -q -m "not slow"` for the fast suite.

## V2  Cross-fidelity

**What it covers.**

*Analytic against ray-traced.*  The analytic L1 tier and the PHaRLAP ray-traced
tier are run over the same L0 truth at vertical incidence, where the two should
agree, and the group delays and amplitudes are compared.  This is the study
`wp2_raytrace_v2` (pinned in `data/reference/wp2_raytrace_v2_rule`) and the check
`analytic_vs_raytrace_group_delay`, which reads the pin.  The rule is Andrew's of
24 December 2026: a row with an echo in both tiers agrees if its virtual range is
within one range cell or if the equivalent frequency shift is within one A1 step,
min(0.05 f, 150 kHz) from INS-02, and the tiers must agree on whether there is an
echo.  It passes on the pin (all 2150 rows agree).  The rule does not cover
absorption, oblique incidence or gradients, and both tiers use the Appleton-Hartree index.  Agreement establishes
that the analytic tier is usable for the large sweeps where the ray tracer is
too slow.  Disagreement tells you which approximation in the analytic tier is
doing the damage.

*Independent re-implementation of ported code.*  Where a function exists in both
Python and MATLAB, the transcription is checked against its reference to machine
precision over a shared input set.  The procedure and the tolerance standard are
in `docs/matlab-python-bridge.md`.  This is the level that most often finds real
bugs, because two implementations written at different times by the same author
make different mistakes.

*Model against model at L0.*  IRI-2020 against NeQuick 2 over the same epochs
and locations.  This is not a correctness test, since neither is truth.  It is a
sensitivity test: a result that changes materially between the two topside
formulations is a result that depends on the topside model rather than on the
instrument, and it has to be reported that way.  This case is blocked on the
NeQuick 2 tier, which is the outstanding half of WP1.

*Fidelity ladder at L2.*  The closed-form link budget against the sample-level
receiver model, which is the same comparison described under V1 seen from the
other side.

**What it cannot reach.**  Two implementations that share an assumption agree
with each other and are both wrong together.  The analytic and ray-traced tiers
both use the same refractive index formulation; if that formulation is wrong for
the topside, V2 will not notice.  Neither will a transcription check, which by
construction compares an implementation against a copy of itself.

**Where it lives.**  `src/tss/verify/v2_crossfidelity.py` and
`matlab/tss_verify_transcription.m`, driven by `tss verify --level V2`.  The
cheap cases also run under `pytest` in `tests/verify/`.  Cases needing MATLAB or
PHaRLAP are skipped, loudly, when those are absent.

## V3  Literature replication

**What it covers.**  The model is set up to reproduce a published result, and
the output is compared against what was published.  This is the level that tests
assumptions rather than arithmetic, because the published result was produced by
someone who did not share the author's assumptions.

The replication set:

* **Barry 1971**, as a reference for the HF chirp sounder technique and the
  de-chirp signal processing, and for the range resolution relationships that
  INS-05 rests on.
* **Poole 1985**, for chirp sounder ionogram formation and the treatment of the
  sweep in relation to the ionospheric trace.
* **Zawdie 2017**, for topside sounding and modelled topside ionograms, which is
  the closest published analogue to what L1 through L3 produce.
* **Franklin and MacLean 1969**, for the external noise reference the link
  budget uses.  This is the reference that runs out below about 0.6 MHz, which
  is the origin of the extrapolation that WP12 exists to remove.
* **Poole 1985, phase velocity**, as WP5's comparator for route one on the
  drift sequences (`scripts/wp5_poole.py`, `docs/drift-tier.md` section 15); the
  range half is not formed there.  The route-one bound harness
  (`l3_signal/novel/drift_crb.py`) is the V1 check on the drift estimators.
* **Chartier 2022**, for the PHaRLAP-based propagation comparison.  The PHaRLAP
  installation used here comes from the Chartier verification work on the
  author's machine, which means the ray-tracing configuration can be checked
  against a known-good setup rather than assembled from the manual.

Each replication is a study under `src/tss/studies/` with a stored
configuration, so it reruns on demand rather than being a one-time check.  Each
carries a note recording what agreed, what did not, and by how much.  A
replication that does not fully agree is still useful and is reported as a
partial agreement with the discrepancy quantified.  Removing a replication
because it disagrees would be the wrong response.

**What it cannot reach.**  Published results carry their own errors and their
own undocumented assumptions.  Digitising a figure from a 1971 paper introduces
a reading error of its own, and several of these replications compare against
digitised figures rather than against tabulated numbers, so agreement to a few
per cent is the practical ceiling.  V3 also cannot cover anything nobody has
published, which is most of what is novel here: there is no published
sub-watt CubeSat topside FMCW sounder to replicate.

## V4  Archived real data

**What it covers.**  Digitised Alouette and ISIS ionograms from the NASA SPDF
archive, described in `docs/data-sources.md`.  The delivered case pairs 5,118
hand-scaled ISIS-1 profiles against the model.

The comparison runs the L0 truth model for the time and place of each archived
sounding, propagates it through L1, forms the trace, inverts it at L4, and
compares the retrieved profile against the hand-scaled profile from the archive.
It exercises the ionospheric modelling, the propagation physics, the virtual
height to true height relationship and the inversion, against measurements made
by a real topside sounder in a real ionosphere.

This is the strongest evidence available for the ionospheric half of the chain,
and the ISIS-1 comparison is a substantial part of what makes C1 defensible
above 0.6 MHz.

**What it cannot reach, and this is the important limitation.**

Alouette and ISIS were pulse sounders.  They transmitted a short pulse and
switched the receiver on afterwards.  Consequently:

* **The archive contains no range-Doppler coupling.**  In a pulse system range
  and Doppler are separated by the measurement geometry itself, and a Doppler
  shift does not appear as a range error.  In an FMCW system they are coupled
  through the sweep rate, and separating them with one transmit and receive pair
  is exactly claim C3.  There is nothing in the archive that bears on it.
* **The archive contains no transmit-to-receive leakage.**  A pulse sounder with
  a switched receiver does not have the transmitter running while it listens.
  The continuous-wave leakage path, the isolation requirement INS-23 and the
  de-chirped residual floor INS-24 have no analogue in the archived data.  Claim
  C4 cannot be tested against it at all.
* Sweep nonlinearity, the coherent processing interval of INS-15 and the
  oscillator stability of INS-26 are likewise FMCW-specific and absent from the
  archive.

So V4 validates the ionospheric and retrieval half of the chain, L0, L1, L4 and
the parts of L5 that score profile accuracy.  It does not and cannot validate
the FMCW half.

**How the FMCW half is validated instead.**  By V1 through V3, and by the bench
prototype.  V1 covers the de-chirp arithmetic and the bin-to-range mapping
against closed-form cases.  V2 covers the waveform and receiver implementations
against each other across the language boundary.  V3 covers the chirp technique
against Barry 1971 and Poole 1985.  None of those puts a real transmitter next
to a real receiver, so the leakage and residual numbers that C4 turns on are
ultimately measured on the bench, which is WP9.  The honest statement is that
C4 is a hardware claim with a modelling component, not a modelling claim, and
the dissertation should present it that way.

**Where it lives.**  `src/tss/verify/v4_archive.py` and
`src/tss/studies/isis_validation.py`, with the archive parser in
`src/tss/data/spdf_isis.py`.  The test-suite portion runs against
`tests/fixtures/spdf_isis/` and never touches the network.  The full 5,118-profile
comparison needs the cached archive and carries `@pytest.mark.data`.

**The reported sigma against ISIS-1 (WP6).**  `wp6_coverage` measures the share
of retrieved points whose height error at matched density is within the reported
total sigma on 400 ISIS-1 records, clutter on and off.  With the tracker fixes on
(`trk_both_coverage`) it is 0.59 and 0.44 within one sigma, 0.80 and 0.72 within
two, and 12 and 16 % beyond three, against 0.84 and 0.98 on the Chapman set with
clutter off (which the calibration was fitted on).  Most of the points outside one
sigma lie too high.  This is the independent test of the calibrated sigma, and the
sigma is too small on ISIS-1 with heavy tails.  These figures are without the first-lamina term
(`uncertainty.first_lamina`, off by default and kept off, Andrew, 7 December 2026).  With it, the ISIS-1 clutter-on
share within one sigma would be 0.46 and within two 0.74 (`data/reference/wp6_first_lamina_budget`).  They are also
without the field-model term (WP6 Phase 3, `uncertainty.field_model`, off by default).  With it, no share moves by
more than 0.0022 (`data/reference/wp6_field_model_budget`).

**SCI-18 is a statement of the tails (G1, Andrew, 5 December 2026 UTC).**  The
criterion is that an uncertainty is delivered for every point and the coverage is
stated with its tails.  `requirements.yaml` scores only the first (sense `bool` on
`sigma_delivered_for_every_point`); the shares within one and two sigma, beyond
three, and the share too high outside one sigma are carried in the assessment's
errors with no pass or fail.  The band 0.60 to 0.76 proposed for G1 is withdrawn.
Rev H's SCI-18 verification and SW-01 say the same (amended in place 2026-12-04);
the threshold is unchanged.  The SW-01 status line was amended again on 2026-12-07: NmF2 and hmF2 are implemented
and their errors reported, not scored.  See `docs/error-budget.md`.

## Reading a verification report

The report written by `tss verify --write` has one section per level and, within
each, one row per case with the verdict, the quantity compared, the observed
discrepancy and the tolerance.  Four verdicts:

* **pass**, the case ran and agreed within tolerance.
* **fail**, the case ran and did not agree.  A fail is never suppressed and
  never resolved by widening a tolerance without a recorded justification.
* **skipped**, the case could not run and the reason is given, usually a missing
  MATLAB, PHaRLAP or data cache.  A report with many skips is a weak report and
  says so at the top.
* **partial**, used at V3 only, where a replication agrees in part.  The
  discrepancy is quantified and the note explains it.

The report carries the requirement set revision and the git commit, and it is
written with a manifest like any other result.  A verification report from a
dirty working tree records that it was, which is why publication runs use
`--strict`.

## Current coverage

Rewritten at the audit of 26 December 2026 and refreshed on 31 December 2026 (last section).  A cell says what has been done, and says so
separately when `tss verify` does not yet report it.

| Layer | V1 | V2 | V3 | V4 |
| --- | --- | --- | --- | --- |
| L0 ionosphere | Delivered (tier contracts, Chapman and IRI tiers) | Blocked on the NeQuick 2 tier, WP1 P1 | Not applicable | Delivered through the ISIS-1 comparison of the band edge (5,118 profiles) |
| L1 propagation | Delivered (absorption, magnetoionic index, lamination) | Analytic tier against PHaRLAP at vertical incidence delivered 25 December 2026, all 2150 rows agree (`wp2_raytrace_v2_rule`); absorption, oblique incidence and gradients not covered | Chartier 2022 vertical links: partial, 3 of 8 items (`wp8_chartier_fig2_vertical`); oblique links not simulated against the paper | Delivered through the ISIS-1 retrieval |
| L2 instrument | Delivered for the link budget, the leakage model and the receive chain | Delivered 31 December 2026: the MATLAB transcription agrees in 257 of 257 quantities (`wp8_transcription`), and the link budget agrees with the sample receiver to 0.99 dB (`wp3_reference_echo`) | Franklin and MacLean 1969: partial, 3 of 5 items (`wp8_franklin_maclean_check`); WP12 gives the sky bracket | Not reachable |
| L3 signal processing | Delivered for the transform, detector, tracker and drift tier | None | Barry 1971 and Poole and Evans 1985 pass and Poole 1985 is partial, 6 of 8 items (`wp4_p5_acceptance`) | Delivered through the ISIS-1 retrieval; tracker on ISIS-2 ionograms against TOPIST (`wp6_f4_stage_b`) |
| L4 retrieval | Delivered for the lamination and for the propagated uncertainty (WP6 P1b: linear against Monte Carlo, L4 level and whole chain) | None | Zawdie 2017 fails, 2 of 18 items, cause not isolated (`wp8_zawdie_absorption`) | Delivered through the ISIS-1 retrieval and the sigma coverage |
| L5 assessment | Partial (scoring and the not-evaluated rule) | Not applicable | Not applicable | Partial |

## Audit of 26 December 2026 (WP8 P1)

The audit ran `tss verify --level all --write` on Andrew's PC on origin/master at 03ba56b and mapped every Rev H
requirement to a verification status.  The map is `config/requirements/verification_status.yaml`; the table is
`docs/verification-status.md` and Technical Volume Table `tab:vvstatus`, both generated from it by
`scripts/make_verification_table.py`.

**What `tss verify` ran.**  24 checks, 11 pass, 0 fail, 2 skipped, 11 not run, in about 1.5 s.

| Level | Ran (all pass) | Skipped | Not run |
| --- | --- | --- | --- |
| V1 | 10: beat to range, cell bandwidth, 37.4 Hz at 1 km, transform bin, Doppler antisymmetry, range correlation limit, lamination round trip, lamination on an exponential topside, not-evaluated rule, requirement set validates | none | `l2_l3_snr_consistency`, `c3_estimator_recovers_truth_velocity`, `leakage_cancellation_meets_ins24` |
| V2 | 1: `analytic_vs_raytrace_group_delay`, 2150 of 2150 rows | `python_matlab_transcription` (verifier not built) | `iri2020_vs_nequick2`, `linkbudget_vs_sample_receiver` |
| V3 | 0 | none | all five: Barry, Poole, Zawdie, Franklin and MacLean, Chartier |
| V4 | 0 | `isis1_profile_comparison` (no cached archive) | `fmcw_half_not_reachable_from_archive` (by construction) |

The report header says it is weak, because 11 of 24 checks ran.  That is correct for the report and understates
the verification that exists, for the reasons below.  The same run on the checkout the PC had at the time
(613b9f2) gave 10 pass and 12 not run, the difference being the V2 ray-trace check.

**Where the report and the work disagree.**

1. V3 Barry, Poole and Poole and Evans were reproduced in WP4 P5 (`docs/acceptance.md`, 12 reproduced, 2
   explained, `data/reference/wp4_p5_acceptance`).  `tss verify` reports them as not run, because the checks look
   for digitised JSON files that were never made.  They should read the pin.
2. `c3_estimator_recovers_truth_velocity` says the drift-mode L3 tier does not exist.  It exists (`l3/drift`,
   `wp5_route_one`).
3. `leakage_cancellation_meets_ins24` is not wired to the WP3 results (the text says so).
4. `chartier_2022_propagation` says the ray-traced tier is a stub and that MATLAB and PHaRLAP are not available.
   Both statements are out of date.  The check is blocked by the missing comparison study.
5. `isis1_profile_comparison` is skipped for want of the archive, and its message names `tss fetch spdf_isis`.
   The registered source is `spdf_isis_ne`.  Its not-run text says `tss.studies.isis_validation` is not written,
   while `isis1_retrieval` has run the chain on 7,790 ISIS-1 profiles.
6. `docs/verification.md` (this file, before this audit) listed the MATLAB link budget transcription as
   delivered, and the Technical Volume said a harness verifies it to machine precision.  The verifier is
   designed and not built (`docs/matlab-python-bridge.md`).
7. Bare `pytest` stopped at collection, because seven test files import `tests.unit...` and the repository root
   was not on the path.  `python -m pytest` worked.  `pyproject.toml` now has the root on `pythonpath`.
8. The `not_scored` reasons of `INS-22` and `SW-02` in `requirements.yaml` predate the WP3 leakage model and
   `isis1_retrieval`.  Their status in the audit is from the work, not from those reasons.
9. The studies `data_volume`, `antenna_scale` and `link_budget` have no pinned reference run, and they are the
   evidence for INS-13, INS-19, INS-20 and MIS-11.  Rule 1 and rule 3 of `CLAUDE.md` ask for a strict pinned run
   for any number the dissertation cites.  Pinned on 26 December 2026 (see the follow-up at the end).

**Not changed by the audit.**  `levels.py` and the check texts are as they were.  Items 1 to 5 are WP8 P2 to P4
work (wiring the V3 and V1 checks to their pins, the V4 check to `isis1_retrieval`, and the stale texts).  The
fast suite was not run on 03ba56b.  `pytest --collect-only` finds 2636 tests, 42 slow and 4 that need MATLAB,
PHaRLAP or the network.  A full fast run on an earlier tree, interrupted by a branch switch, is not reported.

### Follow-up: V3 and V4 read the pins (26 December 2026)

Items 1, 4 and 5 above are fixed in the change after the audit (the C3 check, item 2, only has its text corrected,
since the plan has no pass rule for it yet).  Barry 1971, Poole 1985 and Poole and Evans 1985 read
`data/reference/wp4_p5_acceptance`: Barry and Poole and Evans pass, Poole is partial (A5a and A6, the two
differences that WP4 P5 explained).  The ISIS-1 check reads the pinned `isis1_retrieval` run
(`wp6_p6b_m2_isis1`) and passes the M2 rule; it covers the density profile over the measured span and not the
peak (SCI-01).  A check for Poole and Evans was added because the pin has its items.  The run on Andrew's PC:
25 checks, 14 pass, 0 fail, 1 partial, 1 skipped, 9 not run, 15 of 25 ran.  What is still not run: the V1 cross-layer
SNR, C3 and leakage checks, the V2 NeQuick 2 and link budget against receiver checks, the transcription verifier
(skipped), Zawdie, Franklin and MacLean, Chartier, and the permanent V4 limitation.

### Follow-up: V1 and V2 read the WP3 and WP5 pins (26 December 2026)

Andrew's instruction of 26 December 2026 was to wire checks to existing pins where that is appropriate and to run
new pins where it is not.  Four checks that were not run now read pins that are checked in:

| Check | Pin | Rule | Result |
| --- | --- | --- | --- |
| V1 `l2_l3_snr_consistency` | `wp3_reference_echo/study` (`chain_check`) | worst loss of measured against predicted SNR under 1.5 dB, the tolerance of `tests/unit/test_reference_echo.py` | pass, worst 0.99 dB at six frequencies, 1050 km |
| V2 `linkbudget_vs_sample_receiver` | the same pin | the same rule | pass.  This is one measurement counted at two levels, not two results |
| V1 `leakage_cancellation_meets_ins24` | `wp3_residual` (primed, A1 and A2) | margin behind the 30 dB canceller at least 10 dB, no step failing | pass, 12.3 dB (A1) and 13.4 dB (A2).  Without a canceller the margin is negative and 105 of 159 A1 steps fail, which the detail states |
| V1 `c3_estimator_recovers_truth_velocity` | `wp5_route_one` | pinned estimator within 1 m/s of the truth drift on every formed noise-free untilted and budget scene | pass, 58 of 58.  The 1 m/s is the study's own and was confirmed as the limit by Andrew on 26 December 2026 |

These bound what the models predict.  The leakage margin depends on the canceller of INS-31 and on AM within INS-30,
and its floor on the instrument is a WP9 bench quantity.  The tilted drift scenes carry a known geometric bias and
are not scored by the C3 check.

Franklin and MacLean 1969 now has its study and pin (`franklin_maclean_check`, `data/reference/wp8_franklin_maclean_check`,
26 December 2026).  The paper has no noise against frequency table or curve: it states two measured end points (2e7 K at
0.6 MHz, 4e5 K at 12 MHz, +/- 2 dB, p. 900), which the model passes through by construction, one design figure (Table I,
p. 904, 45 dB over kTB at 2 MHz, which is 3.4 dB above the model) and a guess for 0.1 to 0.6 MHz (2e7 to 3e7 K, p. 900;
the model is 1.6 dB above it at 0.33 MHz and 8.4 dB above at 0.1 MHz).  The check is `partial`: 3 of 5 items, 1 of the 3
that are independent of the model's construction.

The Zawdie check was registered as a topside ionogram comparison.  Zawdie et al. (2017, Radio Science 52, 767-783)
calculate HF absorption from the ground and have no ionograms, so the check is renamed `zawdie_2017_hf_absorption`.
It now has its study and pin (`zawdie_absorption`, `data/reference/wp8_zawdie_absorption`, strict at 68c5565, 26 December
2026).  The target is Fig. 1: 5 MHz X mode from the ground at 28 N, 0 E on 14 March 2010.  Its totals are round trip
(44.7 dB by day, 2.3 dB at night, read from the plot to about 1 dB); its dB/km curves are one way.  The study runs the
field-free L1 absorption coefficient through IRI-2020 and NRLMSISE-00 (PHaRLAP) with the paper's electron-neutral
collision frequency (`electron_neutral_collision_frequency`, off by default), from 65 km to the O cutoff.  The field is
left out of the coefficient (Andrew, 24 December 2026) and enters only through the X-mode cutoff height, which is
reported beside it.  The day hour is 10 LT (the plot title of the paper's Fig. 2); the night hour is not stated and 04 LT
was fixed before the run, with a sweep of every second hour as a sensitivity that decides nothing.  The rule was stated
before the run: within the reading uncertainty is `reproduced`, within a factor 1.5 (dB, dB/km), 15 km or 20 percentage
points is `differs, cause not isolated`, and beyond that `not reproduced`.

The check **fails**: 2 of 18 items are reproduced, 1 differs with the cause not isolated, and 15 are not reproduced.  At
10 LT the model reflects at 140 km (paper 178 km) and gives 19.2 dB round trip (paper 44.7 dB) and an E peak of
0.34 dB/km (paper 1.0).  At 04 LT the layer peaks at 2.65 MHz and the wave does not reach its cutoff; in the sweep only
08 to 20 LT reflect.  The paper's density is lower than IRI-2020 above 110 km (2.4e11 m^-3 at 178 km against 6.2e11 m^-3
at 178 km), so part of the difference is the profile.  A diagnostic runs the model's absorption on the paper's own day
density and collision frequency (both read from Figs. 1 and 2, the second for 10 N): 26.3 dB round trip (band 15.2 to
43.9 dB from the reading uncertainty) and 0.57 dB/km, against 44.7 dB and 1.0 dB/km.  A factor of about 1.7 therefore
remains with the paper's own profile, at the edge of the reading uncertainty.  The cause is not isolated.  The candidates
are IRI-2016 against IRI-2020, the unstated solar and geomagnetic indices and D-region option, the unstated night hour,
and the field.  The MSIS exospheric temperature is the same (1027.318 K) at every hour in the export, which is not
understood.  Run: 25 checks, 18 pass, 1 fail, 3 partial, 1 skipped, 2 not run.

Chartier 2022 now has its study and pin (`chartier_fig2_vertical`, `data/reference/wp8_chartier_fig2_vertical`, vertical
case only, 26 December 2026).  The paper gives Fig. 2 as a picture, so its values are readings by eye (about 100 km and
0.3 MHz).  The independent reference is the author's own reproduction in `nisc-verify` (a 3-D Haselgrove tracer, no
PHaRLAP) over a three-layer Chapman ionosphere matched to the caption, exported to
`data/reference/chartier2022/fig02_vertical_nisc.json`.  The PHaRLAP tier agrees with it at every echo of both links
(39 of 39 and 40 of 40 rows, largest difference 1.3 km and 28.8 km, the latter at the 10.6 MHz nose where the range
changes by 1 km in 1.5 kHz).  Against the paper's figure the Chapman ionosphere's traces reach 1800 km at 9.8 and
10.2 MHz where the paper shows about 9 MHz.  The nisc tracer does the same, which shows that the tier and the tracer
agree and not why the paper differs.  The cause is not isolated (the paper's own scripts use IRI at R12 = 100, not this
profile; no run here has varied it), so five of the six readings are `differs, cause not isolated` and the check is
`partial`: 3 of 8 items reproduced.  The oblique links and the constellation
figures (129 rays, nine and 132 satellites) are not simulated.  The ray files were traced once, with MATLAB and PHaRLAP
4.7.4, at commit 3b357b2.  Run: 25 checks, 18 pass, 3 partial, 1 skipped, 3 not run.

What still has no reference values or no study: the V2 NeQuick 2 comparison (no `nequick2`
L0 tier).  The studies
`data_volume`, `antenna_scale` and `link_budget` were pinned strict on 26 December 2026 as `wp0_data_volume`,
`wp3_antenna_scale` and `wp3_link_budget` (each under 2 s on a clean tree at 2df28dc and its two successors;
tss-sim PR for branch `claude/project-thread-4pyod0`).  Every number that the code and docs already cited
matches the pins.

## Close-out of 31 December 2026 (WP8 P2 to P4)

`tss verify --level all` now runs 27 checks: 20 pass, 1 fails, 4 are partial and 2 were not run.  The two that were not run
are the V2 NeQuick 2 comparison and the V4 FMCW half, which cannot be reached from an archive.  Every check that compares
against a result reads a strict pin.  Where a number moved, the status file `config/requirements/verification_status.yaml`, the SRM status lines
and Technical Volume Table `tab:vvstatus` were regenerated from it together.

**V1.**  `mode_mislabel_injection_reported` (SW-03) reads `wp8_sw03_mislabel` (study `sw03_mislabel`, 12 noise-free
scenes).  An X trace read as O gives a median density error of +31.9 % (scene medians +17.3 to +39.3 %, largest +356 %)
and a median height error of +47.7 km, against +0.9 % and +1.7 km for a correct label.  Random swaps of 10, 25 and 50 %
of the points leave a median error of +0.2 to +0.4 %.  The scenes have no noise and no tracker, so the figures bound the
effect and are not a retrieval result.

**V2 transcription.**  The verifier (`tss.studies.transcription`, `matlab/tss/tss_verify_transcription.m`) evaluates 12 link
configurations at 12 frequencies, the sky models and a collision grid in both languages and compares them at a relative
tolerance of 1e-12 of each field's scale.  The first run agreed in 169 of 257 quantities.  There were two causes, both on
the MATLAB side and both now fixed: MATLAB extrapolated the antenna efficiency past the end of its table with `interp1`
where Python holds the end value, and MATLAB referred the feed-loss noise to the antenna terminals where Python (code
review item M-13) refers it to the receiver input.  The constants agree, and the MATLAB defaults differ from the Python
ones (`nmf2` 1e12 against 5e11), which is harmless because every case carries its whole configuration.  The pin
`wp8_transcription` agrees in 257 of 257 quantities, with a largest relative difference of 6.8e-15 and nothing declared.
One physical question was checked afterwards (`docs/antenna-efficiency-check.md`, 31 December 2026): the efficiency table of the
inherited link budget is held at its 1 MHz value (-11.8 dB) below 1 MHz.  No pinned result depends on it, because the
instrument model takes the efficiency from the short-dipole physical model and the default ionosphere of the inherited
budget does not reflect below 1 MHz.

**V2 NeQuick 2.**  Not run.  No `nequick2` L0 tier is registered, and no reference implementation was available.  The
IRI-2020 option used by the PHaRLAP tier already takes the NeQuick topside, so a comparison would partly compare NeQuick
with itself.  A reference implementation or its files would have to be supplied by Andrew.

**V3 Zawdie 2017.**  The check still fails on the pinned rule.  Isolation runs of 31 December 2026 on the PC (exploratory,
not pinned) changed one input at a time from the baseline (IRI-2020 through PHaRLAP, 10 LT, 140.1 km, 19.2 dB round trip).
IRI-2016 is not available through PHaRLAP 4.7.4 on the PC, so the paper's own IRI version could not be tried.  Three
bottomside options move the reflection height toward the paper's 178 km: the hmF2 model AMTB (O cutoff 177.0 km, X cutoff
167.6 km), the B0B1 model Bil-2000 (173.4 km) and the Lay-function profile (200.3 km, which overshoots), so no one input is
isolated.  None of them raises the total, which falls to 15.8 to 16.3 dB.  The solar and geomagnetic indices for 14 March 2010
(R12 12.2, F10.7 88.3, Ap 6) have a negligible effect through NRLMSISE-00 (19.1 to 19.2 dB).  The 04 LT night hour never
reaches 5 MHz in IRI-2020, and of the hours that do reflect only 20 LT is near the paper's night value (254.7 km and
1.5 dB against 262 km and 2.3 dB), which is a choice after the fact and is only reported.  The magnetic field is the one
change that moves the total toward the paper.  The pinned study leaves the field out (Andrew, 24 December 2026), and on 31 December
2026 he asked for the check with it.  `zawdie_absorption_field` (pin `data/reference/wp8_zawdie_absorption_field`, strict, IGRF
through ppigrf 2.1.0) reads the profiles of the field-free pin and computes the absorption of the X wave with the complete
collisional Appleton-Hartree index, the paper's collision frequency, the field along the vertical and a vertical wave normal,
to the collisionless X cutoff.  The field-free pin is unchanged and is still the verdict.  At 10 LT the field raises the day
total from 19.2 to 29.0 dB (a factor of 1.5), against the paper's 44.7 dB, which is a factor of 1.54 short and just outside the
rule's 1.5.  The X wave reflects at 130.5 km (paper 178 km), the E peak is 0.49 dB/km at 96.5 km (paper 1.0 at 95) and the D
share is 0.16 (paper 0.30).  Three of 18 items are reproduced (D peak value, E peak height, F share) against two field-free.
On the paper's own digitised profile the field gives 39.1 dB (band 21.8 to 67.2 dB, field-free 26.3 dB, band 15.2 to 43.9), and the
paper's 44.7 dB is inside the band.  So the field closes most of the gap on the paper's profile, and what remains on IRI-2020 is
the profile: its X cutoff is at 130 km and not 178 km, and its density is 0.17 to 0.36 in log10 below the paper's at 80 to 95 km.
The hour sweep with the field gives 14.6, 29.0, 38.8, 24.7, 14.4, 5.4 and 1.5 dB at 08, 10, 12, 14, 16, 18 and 20 LT.  Nothing
is explained, because no run isolates the profile difference.  A run on a machine without ppigrf would fall back to a centred
dipole and give 31.3 dB, so the study now requires IGRF.

**V4.**  `isis1_profile_comparison` reads the rerun of the M2 gate on the final defaults, `wp6_startdefaults_m2_isis1`
(7,790 records, 71.0 CPU hours, 237 min wall, 0 failed).  The gate passes with clutter on and off.  With clutter on, the
SCI-05 median is 0.030 and 93.2 % of the records are at threshold or better over the measured span (91.8 % with clutter
off), and the SCI-07 median is 5.0 km with 95.3 % at threshold or better (94.6 % with clutter off).  These agree with the
run of 25 December 2026 (`wp6_p6b_m2_isis1`) to within 0.2 points, and the Chapman pins are identical.  The recorded-ISIS
tracker settings keep the start rules of before 29 December 2026 by design.  The Technical Volume tables of the M2 gate still
quote the run of 25 December, and the 10 runs by which the SCI-05 failure count differs (624 against 614 with clutter on)
are stated in the verification chapter.  `isis1_peak_comparison` (`wp6_startdefaults_peak_isis1`) is partial: the hmF2
median error is 46.1 km against 20 km (not met) and the NmF2 error is 13.9 % against 15 % (met).

**Still open.**  SCI-13 and SW-04 (storm-day performance by Kp class, no pass or fail), SCI-28 (needs the interference rates
of WP12), INS-27 (recommended settings) and INS-34 (phase-drift budget not written).  The schematic review closed INS-21 as
verified at concept level and INS-33 as partial, in Andrew's words of 30 December 2026: building the prototype is outside the
dissertation, and the schematics are a rough cut that shows how it could be done.
