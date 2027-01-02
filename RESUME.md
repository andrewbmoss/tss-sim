# tss-sim: where things stand

Updated 2027-01-02 (the trace-end fix `cusp_end`, last section); 2027-01-01 (why the retrieval misses hmF2 by 100 to 300 km, and the fixed flag rules on a fresh draw; the last two sections); 2026-12-31 (WP12 P4: the census of noise bands on ISIS ionograms; the section after "WP12 P3 to P5"); 2026-12-31 (WP12 P3 to P5: AKR availability, the ISIS-1 check, the working sky bracket; the section after "WP12 P2"); 2026-12-31 (WP6 numbers in Rev H, the SRM and the requirement files; the last section); 2026-12-26 (WP7 P3 preparation: peak step, sky level, scene allocation; the section after "WP7 phase P2"); 2026-12-26 (WP7 P2, the pilot grid, the section after "WP7 phase P1"); 2026-12-26 (WP6 close-out: complete, the lateral bound's default tilt is 10 deg, the section "WP6 close-out"); 2026-12-26 (WP8 P1, the verification audit; the last section); 2026-12-25 (the lateral offset is report-only, Andrew's decision; the section "WP6 Phase 4"); 2026-12-25 (WP2 P1, the PHaRLAP tier and the V2 check, last section); 2026-12-24 (WP5 gates G3 and G4 closed, SCI-01 recorded as an open risk; the section "WP5 close-out"); 2026-12-24 (WP7 phase P1, the section before "Next, in order"); 2026-12-22 (WP6 Phase 6a, the budget tables, and the F4 diagnosis, last two sections); 2026-12-22 (WP6 Phase 4, the lateral ray deviation); 2026-12-21 (WP5 close-out, last section: complete, gates G3 and G4 closed 21 December 2026); 2026-12-11 (WP6 follow-on tracker, the low end of the trace, last section); 2026-12-07 (WP6 Phase 3, the field-model error; SW-01 amended); 2026-12-06 (WP6 Phase 2); 2026-12-05 (tracker fixes on by default, last section); 2026-12-03 (tracker fixes 1 and 2); 2026-12-02 (WP6 Phase 1b; WP5 P4 group B before it); earlier: 2026-12-01 (WP6 Phase 1a); earlier: 2026-11-27, during WP5 Phase 3 (curved-Earth facets, the sheet wrap,
the drift tier, the onboard prior, the windowed detector with its rate per
sequence, the Cramer-Rao harness, the joint estimators, the power-cut
experiment, the diffuse halo and Poole's comparator done; the study next; the
work on the fading outliers stopped for now).
WP0, WP3, WP4, WP5 and WP6 are complete (WP6 on 26 December 2026, see the section "WP6 close-out"; WP5: gates G3 and G4 closed on 24 December 2026, SCI-01 not verified on ISIS data and carried as an open risk; see the section "WP5 close-out"); WP7 is complete and gate M4 was closed by Andrew on 31 December 2026 (see the section "Gate M4 closed"); WP9 is optional and depends
on funding.  The history of what was built and why is in the git log,
the phase log below and the project notes; this file says what the code does
today, what it does not, and what comes next.

## Baseline

* Tag `proposal-baseline` marks `f103fc8`, the code the proposal and the
  Technical Volume cite: 474 tests, `tss run smoke` 0 goal, 8 threshold,
  2 fail (INS-04, INS-08), 10 not evaluated.  The INS-04 failure there was a
  simulation artefact; see the review fixes below.
* Run everything in the `tss` conda environment (`conda activate tss`).  Plain
  `python` in PowerShell is a stand-alone 3.13 without the dependencies.
* `pytest` runs the unit and contract suites; `ruff check src tests scripts` is
  clean; `tss verify` lists what verification has and has not run.
* The remote is `origin` = https://github.com/andrewbmoss/tss-sim.git.

## What each layer is today

| Layer | Implemented tiers | Stubs | What it does not yet model |
|---|---|---|---|
| L0 | chapman, analytic, iri (IRI-2020, `model: pharlap` by default or `pyiri`), iri2020 (PyIRI 0.1.7); matlab_iri (PHaRLAP IRI-2020); iri_wrapper (iri2016, not built) | perturbations (WP10) | NeQuick 2, IRTAM as a tier, depletions, storm days |
| L1 | analytic: vertical incidence, magnetoionic group index for O and X, absorption, Doppler; clutter (WP4: ground echo, plasma resonances, spread F; on by default) | raytrace (WP2 P1, PHaRLAP at vertical incidence, O and X, through the file bridge) | off-vertical echoes and fans, horizontal gradients, ray-traced clutter; the analytic tier has no Z branch and a field-free absorption |
| L2 | baseline, built from `config/instrument/baseline_6u.yaml`: de-chirped baseband from the A1 stepped sweep at the INS-06 digitiser rate, in-dwell dispersion, sky noise, receiver gain, clipping, quantisation; transmit-to-receive leakage, transmit impairments (`transmit_impairments`), the receive chain (front end, per-step high-pass) and the passive canceller (WP3; defaults AM -140 dBc/Hz and an ideal 26 dB canceller); HF broadcast carriers (WP4 clutter) | - | real vector channels (WP11), measured hardware behaviour (WP9) |
| L3 | baseline (WP4): per-step transform with the chirp-rate search (64 cells, a rate per detection); the stated-P_fa detector (1e-4 per cell); the trace tracker (track-before-detect, O and X labelled by self-consistency, ground-echo and streak masks, cusp model, per-sample sigma, confidence and quality; legacy threshold-and-connect kept); SNR measurement at given cells; Poole's stationary-phase range estimator | - | O/X by measurement (WP11; labelling is model-based), the drift mode over a sequence of sweeps (WP5), measured traces with steep starts and ledges |
| L4 | lamination (field-free), lamination_magnetoionic (Budden 12.13, the default); starting value from the tracker's onboard f_N (`start_policy: onboard`, WP4) | - | inversion across depletion crossings (detection is in, WP6 P5), reference-field error (the propagated uncertainty with the calibrated range sigma and the bias budget is in, WP6 P1, behind a switch off by default) |
| L5 | standard: scores the Rev G set, reports what it does not score; feasibility (WP7 P1: subset, share verdicts, cell labels, surfaces) | - | NmF2/hmF2 errors, Kp classes (SCI-18 scored on a sigma for every point, the coverage stated with its tails: G1, 2026-12-05) |

The C3 work (route one, route two, the field-aligned sheet, the tilt map, the
arrival-angle options) runs as studies at parameter level, outside the L0-L5
pipeline.  The pipeline itself runs one sweep at one epoch.

## Step 1 (2026-10-17): requirements and contract tests

* `scripts/import_srm.py` transcribes the SRM workbook into
  `config/requirements/srm_catalog.yaml`: all 70 Rev G requirements
  (SCI 28, INS 28, MIS 10, SW 4).  Generated; never edit it by hand.
* `requirements.yaml` scores 22 of them and lists the other 48 under
  `not_scored` with a category and a reason.  `tss requirements` fails if any
  catalogue ID is in neither place.  SCI-15 (proposal Table 3.1, missing until
  then) and INS-03 were added.  The L5 report ends with every not-scored
  requirement and why.
* To take in a new SRM revision: rerun `import_srm.py`, review the diff of the
  catalogue, amend the scored entries.  A unit test fails if the catalogue and
  the workbook in `..\Dissertation` disagree.
* `tests/contract/test_tier_contracts.py` holds every implemented tier to the
  four rules of `tss/interfaces.py`, and fails if a tier is registered that it
  does not cover.

## Step 1 addendum (2026-10-17): the review fixes

Decisions by Andrew: the matching-network loss belongs in the antenna
efficiency, and the antenna efficiency follows the sounding frequency; INS-10
is scored at every truth echo; fix before closing WP0.

1. **Velocity frame.**  `PlatformState.velocity_ned_mps` (was
   `velocity_ecef_mps`) is local north-east-down; `tss.platform.orbits`
   converts with `ned_from_ecef`.  Before, the Earth-fixed components were read
   as NED and a circular orbit had a 7.5 km/s vertical closing speed in L1.
2. **Sample rate.**  L2 runs at `receiver.sample_rate_hz`, or by default the
   INS-06 rate `4 K_f R / c` at the peak sweep rate with `R` the INS-04
   threshold (78.4 kHz for A1).  Before, it was 2.5 times the deepest
   simulated echo's beat, so INS-04 always scored 1.25 times that echo and an
   echo-free record was sampled at 2.5 Hz.  Echoes beyond the unambiguous
   range fold, as in the instrument, and are counted.
3. **Instrument file.**  Campaigns build L2 with `build_instrument` from the
   instrument file plus each configuration's overrides (antenna length,
   vector receive).  `transmit.efficiency_db` is 0 dB, and the antenna
   efficiency, matching-coil loss included, is the ShortDipole physical
   model's at every sounding frequency: -46 dB at 0.33 MHz rising to -0.5 dB
   at 20 MHz for the 5 m antenna, where the file stated a flat -20 dB.  A
   configuration's antenna length changes it (`leo_500km_small_antenna`
   flies 1 m).  The pipeline now passes the platform to L5, so SCI-09 is
   scored.
4. **INS-10.**  Scored as the worst SNR per range cell that L3 measures at
   every echo the truth returned, both modes, detected or not
   (`snr_db_min_at_truth_echoes`).  The old minimum over detected cells could
   not fail and is kept as a diagnostic.

Smoke after the fixes: 0 goal, 11 threshold, 1 fail (INS-08), 10 not
evaluated.  INS-04 meets threshold at 1050 km; SCI-09 is 32.8 km; INS-10
meets threshold at 19.2 dB, the X echo at 6.64 MHz just below penetration
(O minimum 19.7 dB), over 44 truth echoes of which 25 were detected.  With
the flat -20 dB efficiency the same run failed INS-10 at 9.4 dB.
`field_inversion` through the whole chain gives 4.5 to 5.0 km for the
magnetoionic inversion and 1.3 to 17.9 km field-free, within 0.1 km of the
numbers it gave before, because the old L2 defaults already used the physical
antenna model.  Technical Volume Table 7.1 (`tab:fieldinversion`) was updated
to these numbers on 2026-10-17.

## IRI-2020 through PyIRI (2026-10-17)

PyIRI 0.1.7 is installed in the `tss` environment (and listed in
`environment.yml` and the `iri` extra) and the `l0: iri2020` tier is bound to
its spherical-harmonic library with IRI-2020's default options: URSI foF2,
SHU-2015 hmF2, ABT-2009 bottomside, NeQuick-2 topside.  It needs a stated daily
F10.7 (`f107`); the `baseline` campaign states 120.  Against PHaRLAP's Fortran
IRI-2020 at matched solar level (`docs/pyiri-validation.md`) NmF2 agrees to
about 3 per cent and hmF2 to about 2 km, but the topside density at 500 to
900 km is only 0.44 to 0.51 of IRI-2020's, so the plasma frequency at the
spacecraft is about 35 per cent lower at 900 km.  Traced on 2026-10-18 (`docs/topside-model-campaign.md`): PyIRI 0.1.7 applies the NeQuick G thickness step (H0 = k B2bot / v) on top of the NeQuick 2 shape factor, which IRI-2020 does not, so its H0 is 0.63-0.66 of IRI-2020's; ISIS-1 sides with IRI-2020. Do not use `iri2020` for band-edge or topside-shape work until corrected.  The
`iri2016` wrapper is installed but not built (it needs ninja on first call), so
`matlab_iri` is the only Fortran IRI route that works today.

Re-run against ISIS-1 with each epoch's own indices (R12 = -1, so IRI reads R12, IG12, daily and
81-day F10.7 and ap from its index files, foF2 storm model on; PyIRI at the daily F10.7):
`scripts/topside_campaign.py isis-epoch`, `docs/topside-model-campaign.md`.  At solar maximum nothing
changes (IRI-2020 within 0.07 dB, PyIRI within 0.31 dB, fitted H0 still 0.93 of the IRI law).  At
solar minimum the user-R12 route's derived IG12 (9 for R12 15) is well below the file's (17), which
put the binned densities 16% low: worth checking in the band-edge study.

## IRI implementation as a configuration option (2026-10-18)

Campaigns name `l0: {name: iri, f107: ...}`.  The `model` key picks the code:
`pharlap` (the default; Fortran IRI-2020 in the PHaRLAP mex via MATLAB, i.e.
`matlab_iri`) or `pyiri` (`iri2020`).  The solar index is stated once, `f107`
or `r12`, and converted with IRI's own relation (63.75 + 0.728 R12 +
0.00089 R12^2), so `f107: 120` runs PHaRLAP at R12 = 71.1 and IRI reports
F10.7 = 120 back.  Other keys go to the chosen implementation, and an option
it does not take is an error.  `label`, `provenance` and `describe()` record
the model.  `baseline` now runs `model: pharlap`, so it needs MATLAB and
PHaRLAP; `smoke` and the contract suite still need neither.  The `iri2020`
and `matlab_iri` tier names are unchanged.  Tests: `tests/unit/test_l0_iri.py`
(the PHaRLAP run is `-m pharlap`).

The switch changes the baseline result.  `tss run baseline` (strict, clean tree)
on PHaRLAP against the same campaign with `--set tiers.l0.model=pyiri`:

| Configuration | INS-10 worst SNR at truth echoes, PHaRLAP | PyIRI | Fails, PHaRLAP | PyIRI |
|---|---|---|---|---|
| leo_500km_single | 12.3 dB | 25.9 dB | INS-08 | INS-08 |
| leo_800km_single | 7.0 dB | 18.7 dB | INS-08, INS-10 | INS-08 |
| leo_500km_small_antenna | 4.1 dB | 9.5 dB | INS-08, INS-10 | INS-08, INS-10 |

So at 800 km INS-10 fails once the topside is IRI-2020's.  The PyIRI column
reproduces the pre-change baseline exactly.  Traced in WP3 Phase 0
(2026-10-20, `docs/reference-echo.md` §6): the minimum is the X echo in the
last step below fxF2 on both codes, and the topside does not move it.  The
median SNRs agree to 0.1 dB.  PHaRLAP's foF2 is 0.35 % lower, which puts that
step 10 kHz below fxF2 instead of 48 kHz, at 873 km of group range.  Moving
foF2 by one step moves the minimum through 5.6-13.2 dB on PHaRLAP.

## WP0 closure, Phase 0 and Phase 1 (2026-10-19)

Plan: project note `claude/wp0-closure-plan.md`.  Branch `wp0-closure`.

* Phase 0: the Rev G band-edge run (MinFreqStudy, 2026-09-07) is frozen in
  `data/reference/band_edge` with source hashes.  PHaRLAP's index files allow
  epoch-driven runs from 1958-01-01 to 2024-12-09 (`apf107.dat` ends there).
* Phase 1: `tss study min_frequency` is now the MinFreqStudy harness, ported
  (`src/tss/studies/min_frequency.py`, plans in `config/studies`, doc
  `docs/band-edge.md`).  The placeholder it replaces ran 400-800 km on a coarse
  grid and silently skipped IRI.  It writes the harness's summary columns plus
  SCI-02 columns, the ensemble (minimum across topsides), completeness curves
  and per-sample scalars.
* The `iri` tier and `MatlabIRIBackend` gained an epoch mode (`epoch_indices:
  true`, R12 = -1), with the epochs checked against the index files before
  MATLAB starts, and the extras now carry IG12, 81-day F10.7, daily Ap and the
  foF2 storm ratio.
* Fixed on the way: `iri_options` never reached MATLAB intact (the JSON string
  lost its quotes on the `-batch` command line); they now go as a JSON file.
  Nothing before today passed non-empty options, so no earlier result is
  affected.
* Tests: `tests/unit/test_band_edge.py` (the harness's 18 checks, the ensemble
  direction, orbit sampling against the harness's own draws, the plan loader,
  an end-to-end stand-in run, and two `-m pharlap` cases that match the
  reference to 1e-4).  Suite 632 passed, 1 skipped; `-m pharlap` 4 passed.
* Reference regression: the full 60-case rerun reproduces the Rev G summary to
  2.4e-7 relative in every percentile; governing value O1 / 900 km / solar min /
  NeQuick 0.3342 MHz (95 %), 0.2700 MHz (99 %).  Details in docs/band-edge.md.
* Phase 2 (2026-10-20): plan `band_edge_solarmin_epoch`, epoch-driven solar
  minima 1986, 1996, 2008-09, 2019-20 (foF2 storm on) and 2008-09 storm off;
  `scripts/band_edge_compare.py`.  Governing O1 / 900 km / NeQuick: 0.355,
  0.330, 0.282, 0.279 MHz at 95 % (Rev G 0.334); 0.212 MHz at 99 % in 2019-20
  (Rev G 0.270).  The Rev G level is a 1996-like minimum; the deep minima lower
  the edge 11-16 % (95 %) and 16-22 % (99 %) everywhere.  Storm model effect
  0.0-0.3 %.  Within INS-01a's -20 % tolerance, which Rev G reserved for the
  models' 19 % tail overstatement against ISIS-1.  G1 decided (Andrew,
  2026-10-20): keep the Rev G 0.33 MHz; record the deep-minimum value in
  INS-01a's notes at close-out.  Results
  kept in `data/reference/band_edge/phase2_solarmin_epoch`.
* Phase 3 (2026-10-20): SCI-02 threshold from the kept hmF2 samples
  (`tss.studies.sci02_margin`, `scripts/sci02_threshold.py`, outputs in
  `data/reference/sci02_threshold`), plus two storm plans (`sci02_storm_epoch`,
  `sci02_storm_m3000`).  Met over 600-900 km at every solar level; hmF2
  0.1/99.9 percentiles inside 200-500 km everywhere.  At 500 km, solar max,
  0.03-0.07 % of samples have the peak above the spacecraft (MIS-01 "at all
  times" not met); IRI's hmF2 has no storm uplift, so storm time is not
  verified.  G3 decision (Andrew): MIS-01 restated as a fraction of samples,
  99.9 % (`MIS01_ABOVE_PEAK_FRACTION`); worst cell 99.93 %, met everywhere.
* Phase 4 (2026-10-20): plan `band_edge_goal_1400`, 120 cases to 2000 km, with
  the O+/H+ transition extra and completeness at a 0.33 MHz start
  (`goal_metrics`); `scripts/goal_knockons.py`; outputs in
  `data/reference/band_edge_goal_1400`.  Governing 95 % edge 0.246 MHz at
  1000 km to 0.164 MHz at 1400 km (O1, deep minimum); a 0.33 MHz start covers
  85.6 % to 65.3 % (mean completeness 0.97 to 0.89).  O+/H+ median 820 km (O1)
  and 680 km (O2) at solar min, 1135-1290 km at solar max.  At 1400 km:
  INS-04 1800 km, INS-06 134 kHz (A1), INS-13 580 MB/day, +4.7 dB spreading,
  INS-10 -5 dB (provisional).  G2 (Andrew): requirements stay as they are
  unless the follow-on studies show something significant; the exceedances go
  into the TV and dissertation.
* Phase 5 (2026-10-20): `scripts/isis_high_altitude.py`, 5,233 ISIS-1 CRC
  profiles at 900-1400 km against epoch IRI-2020 (three topsides); outputs in
  `data/reference/isis_high_altitude`.  NeQuick median +0.3 to +0.7 dB, H0 on
  the IRI law; but the modelled 5th percentile is 23-46 % high at solar max
  (realised coverage of the INS-01a-style edge 86-90 %), mostly poleward of
  70 deg (ratio up to 2.1; confounded with CRC quality 6-7).  Bound on Phase 4:
  coverage at 0.33 MHz, 1400 km, deep min, 65 -> 45 % (O1), 75 -> 61 % (O2).
  G2 confirmed (Andrew): the results show the datasets are inadequate rather
  than that the requirements must change; requirements stay, MIS-01 stays at
  99.9 % of samples; the discussion goes into the TV and dissertation.
* Phase 7.1-7.3 and 7.7 (2026-10-20): `tss study data_volume`
  (`src/tss/studies/data_volume.py`, `docs/data-volume.md`): products per
  observing mode, threshold and goal product sets, reference duty cycles for O1
  and O2, A1 and A2, 900 and 1400 km.  A1 / O1 / 900 km: 109 MB/day threshold,
  435 goal; Rev G's 16.7 kB, 215 / 339 MB/day and trace figures reproduced;
  INS-19 vector factor x2.0 (traces), x2.3 (threshold set).  Drafts of INS-13,
  a new INS-28 and a proposed MIS-11 (G5) are in the doc.  Contacts, link
  budgets and processing budgets are out of scope (Andrew).
* `tss_iri_profiles.m` now writes the extras with nine significant figures.
* **WP0 closed (2026-10-20, Phase 8).**  Andrew accepted MIS-11 as drafted
  (G5).  `Dissertation/TSS_Science_Requirements_RevG.docx` and
  `TSS_SRM_RevG.xlsx` carry the 2026-10-20 amendment: MIS-01 as 99.9 % of
  samples, INS-13 and INS-19 restated, INS-28 and MIS-11 added, INS-01a and
  SCI-02 annotated, new sections 5.12 and 5.13, Open Items 17 and 18, SRM
  Derivations section 24 (live formulas, 108.6 / 434.6 MB/day as tss-sim).
  Catalogue regenerated (72 requirements); requirements.yaml lists INS-28
  (bench) and MIS-11 (mission).  Technical Volume updated (band-edge chapter,
  INS-13 section, Table 7.1, verification matrix).  Originals backed up in
  `%TEMP%/tss_wp0/revG_backup_2026-10-20`.
* G4 (Andrew, 2026-10-19): ground stations USU/Logan, KSAT SvalSat
  (78.230 N, 15.408 E) and INPE Cuiaba (15.553 S, 56.073 W).  Reference radios:
  UHF AAC Clyde Space PULSAR-UTRX (9.6 kbps GFSK, 27-33 dBm, 3-5.1 W Tx);
  S-band Innoflight SCR-104 (up to 4.5 Mbps, BPSK/QPSK/OQPSK, up to 2 W RF);
  X-band Innoflight SCR-106 (7.9-8.5 GHz Tx, up to 105 Mbps per SatCatalog,
  132 Mbps per SatNow, 20 mW-2.5 W RF, 5-30 W DC, 250 g).  Public datasheet
  values only; the Innoflight datasheets are on request.  Capacity is to be
  set from a link budget per station, not from the maximum rate.

## Open findings of the 2026-10-17 review

* L3 searches every bin out to each column's unambiguous range, about
  9300 km in the slowest steps, with a fixed 10 dB threshold, so noise alone
  can raise a detection.  WP4's robust extractor (CFAR and a search limit at
  the design range) is the fix.
* L2-owned numbers (INS-11, INS-14, INS-23, INS-24, INS-26) have no route into
  L5 yet.
* The oscillator is built but never applied to the samples, and
  `EchoSet.doppler_hz` is ignored by L2: the samples carry no phase noise and
  no Doppler.
* `config/campaigns/c3_doppler.yaml` still asks for coherent intervals of 1 and
  2 s and up/down sweep pairing, both withdrawn; `motion_separated` describes
  the single-pair model the route studies replaced.  (Both retired 2026-11-24,
  WP5 decision D9, ff9ecf1.)
* No configuration sits at the 900 km governing case of INS-01a and MIS-01.

## WP3 Phase 0 (2026-10-20): the reference echo

Plan: project note `claude/wp3-plan.md`.  Doc: `docs/reference-echo.md`.

* `tss.l2_instrument.reference_echo.reference_levels(instrument, sweep)` gives
  the following per step:
  * the noise in one range cell;
  * the weakest echo INS-10 admits (noise + 10 dB; INS-24's reference);
  * the free-space echo from 1050 km;
  * the leakage carrier at INS-23's isolation, and the echo band
    (100-1050 km beats).

  It uses the same terms the L2 baseline puts into the samples.  A synthetic
  echo through L2 and L3 measures the predicted SNR to within 1 dB
  (`tests/unit/test_reference_echo.py`, study `reference_echo`, outputs in
  `data/reference/wp3_reference_echo`).
* The SRM's "leakage over echo = 122 dB - isolation" is the inherited
  `SounderConfig` budget: 300 km, legacy -6.8 dBi antenna.  On the instrument
  at 1050 km it is 97.2 dB at 5 MHz at 40 dB isolation.  Against the weakest
  admitted echo it is 107.5-128.8 dB over the band (111.0 dB at 5 MHz).
  Carried into Rev G's rules:
  * INS-11's high-pass rejection is 47 dB at 5 MHz, not 32 dB (93 dB at the
    band edge).  Referred to the digitiser-band noise, it is 40 dB (57 dB).
  * INS-22's spur requirement against the weakest echo, at 10 m, is -82.6 dBc
    at the worst step, against Rev G's -70 dBc.

  The requirement documents were corrected on 2026-10-27 (below).
* The `link_budget` study's default `SounderConfig` is the inherited design,
  and the SRM's INS-10 status (38.5/33.1 dB) comes from it.  The study now
  also reports the instrument: 27.8 dB median at 1050 km in free space, below
  10 dB under 1.26 MHz on the 5 m antenna.
* `baseline_6u.yaml`'s -20 dB was already resolved and tested on 2026-10-17.
  The L2 baseline carries the Balanis reactance.
* The INS-10 minimum on PHaRLAP is the penetration cusp (above).
* `scripts/ins10_trace.py` (`echoes`, `cusp`) reproduces the trace.  The
  PHaRLAP outputs are in `data/reference/wp3_reference_echo/ins10_trace`.

## Jackson's lamina laws as an option (2026-12-23)

`LaminationRetrieval(magnetoionic=True, lamina_law="log" | "jackson")` solves the lamination with Jackson's (1967) height-in-ln-f_N
laws instead of the plasma frequency linear in height.  Off by default (`"linear_f"`), nothing pinned moves, `with_uncertainty`
refuses the new laws.  Exact traces with an inverse-cube field, 0.1 to 3 km of range noise, a start up to a step low and
thinning to 20 to 30 points: `jackson` removes the first-lamina bias (+14 to +84 km to under 1 km at f1 / f0 of 1.6 to 2.0)
and holds the rms at 0.05 to 0.36 km at 5 % steps (default 0.6 to 7.9 km); `log` fixes only the first level.  Not run: the
tracker, ISIS-1 and ISIS-2 scoring (data on the PC).  Details and limits in `docs/error-budget.md` (last section);
`scripts/lamina_law_check.py exact | noise`.  Decision waiting on Andrew: whether to run ISIS-1 with `jackson` to a new folder
and, if the scores hold, make it the default (which moves `tab:wp6peak`, `tab:wp6scaledf2` and the 964 m `lamina_law` row).

### Jackson's lamina law on real data (2026-12-23, exploratory, not citable)

ISIS-1 (400-record sample, clutter on and off, 800 runs, same seeds) and ISIS-2 against TOPIST (46 passes), default law against
`jackson`, uncertainty off.  ISIS-1: SCI-05 span at threshold or better 91.1 to 93.4 %, SCI-07 93.0 to 94.4 %, median height error
unchanged (4.0 and 4.1 km), p90 13.9 to 11.6 km; better on the late starts (21 of 34 runs with f1 / f0 of 1.15 or more, 4 worse);
hmF2 and NmF2 unchanged.  TOPIST profile difference median 24 to 10 km.  Switches: `--set tiers.l4.lamina_law=jackson`
(ISIS-1), `wp6_scaled_f2.lamina_law`, `isis1_retrieval.peak` (off by default).  Tables: `results\lamina_law_comparison.md`
(not tracked); `scripts/lamina_law_compare.py`.  Default unchanged; the decision on making `jackson` the default stays open
(a held-out sample first).

Later the same day: held-out ISIS-1 test passed (800 records, criteria fixed in advance, SCI-05 +1.00 point, SCI-07 +0.75 point, hmF2 not
improved; PR 105 holds the study switches and scripts), and the propagated uncertainty now accepts `log` and `jackson` (Jacobian by
finite differences through the law's solve, `config/uncertainty/bias_laws.yaml` for the law's bias magnitude, first-lamina term not
evaluated for them; `docs/error-budget.md`, last section).  Still open for making `jackson` the default: the SCI-18 coverage with the law
on, a decision on hmF2, and the pinned results it would move.

### Jackson's lamina law: per-law budget tables and coverage (2026-12-23, exploratory, not citable)

Branch `claude/lamina-law-calibration`: `wp6_first_lamina.lamina_law` and `wp6_field_error.lamina_law` (off by default), per-law tables
`config/uncertainty/first_lamina_laws.yaml` and `field_model_laws.yaml` for jackson, read by the budget for the profile's law.  The
range-sigma calibration does not depend on the law.  Pinned tables untouched.  SCI-18 coverage on 200 held-out records and Chapman
seeds 1 to 5: jackson 57.8 / 76.5 / 14.4 % (within 1 sigma, within 2, beyond 3), default 54.0 / 79.5 / 11.5 %; the new tables move nothing
across a sigma boundary.  Tails grow because the default's 964 m law term and late-start first-lamina term were covering non-law errors;
a finding under G1.  Details: `docs/error-budget.md` (last section), `scripts/lamina_law_calibration_report.py`.

### Jackson's lamina law: peak-step retune and Andrew's decision (2026-12-24, exploratory, not citable)

Peak step retuned for both laws on half the ground-peak passes (36 settings, protocol fixed first) and judged on the other half
(branch `claude/lamina-law-peak-retune`, no PR, nothing in `src` changed).  Both laws chose the same setting (chapman, `n_fit` 6,
`fo_step_factor` 0.5).  Jackson less default, both tuned: all of J +0.39 km [+0.00, +1.00] in hmF2 and +0.49 point in NmF2 (marks met),
anchored J +0.94 km [-0.02, +2.16] (misses the +2 km mark by 0.16 km, 18 passes) and jackson's own retune fails the no-overfit mark there
(+1.63 km as a difference of medians).  So the law does not pass the pre-set rule with a retuned peak step, though the gap on all runs is
now small (before the retune, +0.99 km and 1.15 point).  On exact Chapman profiles `n_fit` 6 helps the default and hurts jackson.
Note: `jackson1967/peak_retune_result_2026-12-24.md` in the project files.

**Decision (Andrew, 24 December 2026):** "Leave Jackson's law off for now, but revisit before we do another full re-run, I will
probably choose to turn it on then."  `lamina_law` stays `linear_f` by default.  **Open decision, to raise with Andrew before the next
full rerun of the pinned results (`data/reference/README.md`):** whether `jackson` becomes the default, so that the rerun is made once
with it.  It would move `tab:wp6peak`, `tab:wp6scaledf2` and the 964 m `lamina_law` row, and the per-law tables of
`config/uncertainty/bias_laws.yaml`, `first_lamina_laws.yaml` and `field_model_laws.yaml` would be installed with it.  Open with it:
the `n_fit` 6 retune (a separate choice for both laws), and more anchored records (the ISR-coincident passes) to settle the peak-height cost.

### Jackson's lamina law is on, and the pins are rerun (2026-12-24, Andrew's decision)

**Decision (Andrew, 24 December 2026, 1:25 PM MT, supersedes "leave it off for now" above):** "Turn Jackson's law on, I think up sides outweigh the
negatives AND it will have our algorithm running the same law as previous work for a more even comparison of our work."  With it, "begin reruns
to pin results at 10:00 PM tonight."  `LaminationRetrieval(lamina_law=None)` is `jackson` for the magnetoionic form, `linear_f` for the
field-free form and `use_x`; `tiers.l4: {name: lamination_magnetoionic, lamina_law: linear_f}` gives the old law.  The peak fit keeps its 8 levels (`n_fit`), `trace_end` stays on
for the `current` preset, and the `n_fit` 6 retune is not made.  The tables of the law (`bias_laws.yaml` 263 m, `first_lamina_laws.yaml`,
`field_model_laws.yaml`) were read by the budget already; the rerun remakes them from strict runs first.

`scripts/pin_p6b.py` runs and pins the chain to `data/reference/wp6_p6b_<step>` (`--list`, `--rehearse`, `--only`), on the model of
`scripts/pin_rebaseline.py`.  It leaves out what forms no ionogram with the chain (the C3 drift studies, the sheet, the tilt-orbit map, the
`lam_*` slices; `wp5_route_one_follow` and the full tracker choice are not in it) and adds `wp6_budget`.  Control studies keep `linear_f`
explicitly (`wp6_bias`'s lamina-law magnitude, the `wp6_first_lamina` and `wp6_field_error` sweeps run without `lamina_law`); `wp6_scaled_f2` and
`production_objects` follow the retrieval's default.  Which TV numbers move is listed with the old-against-new comparison after the run.

**Found on the way (24 December, not fixed):** the study `wp6_uncertainty` now follows the chain's law (`lamina_law` option, default Jackson), and
on its exponential case with a half-step starting value the propagated starting-value sigma (normal quadrature) is 0.02 to 1.2 (median 0.5)
above the Monte Carlo through Jackson's law at the levels, where the linear law agrees to 6 %.  The log law near the first sounding has a
heavy tail that the Gauss-Legendre nodes do not follow.  `test_wp6_uncertainty_study.py` runs the linear-law arithmetic tests with
`lamina_law: linear_f` and has one test that the production path equals the direct sum for Jackson; the gap itself is a finding to read
with the SCI-18 coverage of the rerun (`wp6_coverage`, `wp6_f0`, `wp6_mc`), not a change made tonight.

**The rerun finished (25 December 2026, 2:38 PM MT, 16.6 h, 27 of 27 steps, none failed; last pin d9d9635).**  The 26 folders are
`data/reference/wp6_p6b_*`; the old-law folders `wp5_rebaseline_*` are unchanged.  Old against new, from the `summary.md` files (the full list
with the Technical Volume labels is `/mnt/project-files/p6b/P6b_rerun_old_against_new_2026-12-25.md`): ISIS-1 clutter on, SCI-05 at threshold
or better 91.6 to 93.1 % and SCI-07 94.0 to 95.3 % (span), the M2 gate passes; Chapman hmF2 median 6.5 to 3.2 km, NmF2 2.0 to 1.0 %; ISIS-1
development sample hmF2 57.1 to 46.6 km (target 20 km, not met); mean error 4,534 to 1,765 m, predicted bias 1,066 to 32 m; lamina-law
magnitude 964 to 263 m.  **SCI-18 coverage is worse in the tails:** ISIS-1 clutter on, `quad_half_step`, beyond 3 sigma 0.121 to 0.193 and
within 2 sigma 0.76 to 0.68 (all sets 0.110 to 0.150 and 0.80 to 0.75).  Route two, walls, walls exit, INS-09 and depletion detection move by
a few percent at most.  `test_range_sigma.py` and `test_bias_budget.py` now compare the installed tables to the `wp6_p6b_` pins.  The
Technical Volume still holds the old numbers; the labels to update are in the note above.  Not rerun by decision: `wp5_route_one_follow` and
the full tracker choice.

## WP7 phase P1 (2026-12-24): the grid, the feasibility code and the smoke grid

Plan: Dissertation `Plans/WP7_design_note.md` (approved by Andrew 24 December 2026, all five decisions as recommended) and `Remaining_phases_plan.md` section 5.  Nothing pinned and no cited number changes.

* `config/campaigns/trade_space.yaml` now holds the grid: altitude 500, 700, 900, 1400 km; antenna 5, 10, 20, 40 m; orbit class O1 (80 deg) and O2 (30 deg), O3 reported as the pair; solar minimum and maximum; A1 only in the chain (A2 has closed-form values for INS-02, INS-03, INS-07, INS-14 and SCI-09 and is otherwise `not_evaluated`).  That is 64 crossed cells and 14 slice cells about the governing cell (900 km, O1, solar minimum; power, step dwell, sky level at 5 and 20 m).  The old sweep over antenna length, power and sweep rate is gone.
* `tss.l5_assessment.feasibility` (was a stub): the subset of 27 scored requirements in the groups of the note (`GROUPS`, `SUBSET`, `subset_hash`), `scope_of` (SCI-23 out in O1, INS-08 and INS-18 out), `share_verdict` and `two_step_verdict` (95 and 99 per cent of INS-01a, Wilson intervals, `marginal` flag), `grid_cells`, `grid_slices`, `count_runs` (8,760 runs, which corrects the 9,160 of the first version of the note), `cell_label`, and `feasible_mask`, `binding_requirement` and `feasibility_surface`.  `required_ids` has no default: a feasible region is defined against a stated subset.
* `tss study trade_space` (status partial): runs the smoke grid, the Chapman set through the cells named under `trade_space.smoke`, keeps every run's L5 verdicts (`keep_assessment` in `wp6_campaign`, off by default), builds one record per requirement per cell with its source and scope, labels the cell, and compares the runs with the pinned `wp6_budget` rows.  A requirement whose source is not in yet (the carries, the coverage of the orbit class) is `not_evaluated`, so a smoke cell never reads as closed.  A failed chain run gives exit status 1.  Written: `trade_space_cells.csv`, `trade_space_records.csv`, `trade_space_runs.csv`, `trade_space.json`.
* `scripts/make_wp7_configurations.py` writes the 32 files `config/configurations/wp7_a1_<alt>km_<len>m_<class>.yaml` (`--check` for drift).  The eight older `wp7_a1_{900,1400}km_{5,10,20,40}m` files (sun-synchronous) stay, because `wp6_budget` reads them.
* Smoke grid, 2 cells of 4 runs (`leo_500km_single`, `wp7_a1_900km_20m`; 1.8 min on 2 workers): at the pinned commit e28852d the same runs reproduce the pinned `wp6_budget` rows exactly.  On master 7 of the 8 are exact and one moved: the control run mid_day_max seed 1, SCI-07 929.8 to 879.8 m and SCI-05 0.00524 to 0.00532.  Bisected to aa39f5e (22 December, the trace-end cut on by default), which is after the pin.  So the pinned budget tables are already stale on the control before the Jackson rerun.
* Andrew, 24 December 2026 (after the first push of P1): INS-10, SCI-01 and SCI-18 have their own goal and threshold, so their statistics are logged and not passed or failed on a share.  `feasibility.LOGGED_REQUIREMENTS`, `logged_statistics` and `is_scored`: each record carries the scenes at threshold and at goal with Wilson intervals, the spread of the achieved value and `scored: False`, and `cell_label` leaves them out and lists them under `logged`.  Only SCI-05 and SCI-07 keep the 95 and 99 per cent bars (`trade_space.SHARE_REQUIREMENTS`, which replaces the wider set of the first P1 commit).  A cell then has 21 scored requirements in O1 and 22 in O2 (27, less group E, SCI-23 in O1 and the three logged).
* Not done, by design: the IRI scene sets and the coverage of the orbit class (P2), the WP5 and WP3 carries (P2), the slices (P2), the full sweep (P3, asked for first with its time), the 900 km check of the C3 numbers (about 1 hour, asked for first).  Tests: `test_feasibility.py` (21), `test_trade_space.py` (16 fast, 1 slow).

## WP7 phase P2 (2026-12-26): the pilot grid on IRI scenes

Plan: Dissertation `Plans/WP7_design_note.md`; result note and decisions: `Plans/WP7_P2_pilot_result.md` (figure `Plans/figures/wp7_pilot.png`).  Branch `claude/project-thread-0tld86`.  Andrew approved the pilot only (about 15 minutes); the full sweep and the 900 km C3 check were not started.  Nothing cited moves; no Technical Volume change.

* **Code.**  `studies/trade_scenes.py`: `draw_scene_set` (the band-edge sampler, 20,000 samples, one batched IRI-2020 call on the chain's altitude grid, `per_band` scenes in each of the five plasma-frequency bands with the band probability as weight, the coverage of the draw above 0.33 MHz), the `SceneSet` file and `replay_tier` (an unregistered L0 tier that replays a stored profile through `Backend.state_at`, so workers never call MATLAB).  `wp6_campaign` gains the job kind `scene` (`scene_file`, `scene_indices`; noise seed is the scene index plus one) and `cpu_s` per run.  `feasibility.weighted_counts` and fractional-size `share_verdict`.  `trade_space` gains `mode: pilot` (`trade_space.pilot` block): weighted two-step verdicts for SCI-05 and SCI-07 over the scenes that start, logged INS-10, SCI-01, SCI-18, the budget statistics through `budget_tables.cell_row`, `trade_space_levels.csv.gz` (random sigma, every bias term including `bias_lateral_gradient_m` at 10 deg, height error, plasma frequency) and the 0 to 10 deg tilt axis (`tilt_axis`, the arithmetic of `tilt_sweep.sweep_cell`, PR 128; agrees with it to 7e-12 m on all 18 sets of the nine pinned configurations).  The P1 smoke now compares with `wp6_p6d_budget`: master reproduces its 8 runs exactly.
* **Pin.**  `data/reference/wp7_p2_pilot` (strict at 19eb7c7, 280 chain runs, 0 failed, 12.3 min on 16 workers).  Command: `tss study trade_space --out results/wp7_p2_pilot --strict --set 'trade_space.mode="pilot"' --set 'trade_space.pilot.workers=16'`.  The 100 MB of raw IRI profiles (`iri_work`) are not kept; the selected profiles are in `scene_sets/`.
* **Result.**  O1, solar minimum.  500 km: 5 m SCI-05 and SCI-07 1.000 at threshold, 20 m 0.979, coverage 1.000, sigma without the lateral term 1.5 and 1.4 km.  900 km: 5 m 0.81 and 0.76, 20 m 0.945 and 0.945 (goal 0.35 for SCI-07), coverage 0.953, sigma 3.5 and 2.3 km without the lateral term and 6.0 and 5.0 km with it at 10 deg.  All four cells are `marginal`: the effective sample size is 63 at 500 km and 24 at 900 km because 20 scenes per band put most of the weight on one band, and the 900 km, 20 m cell cannot be settled.  500 km has 80 scenes and 900 km 60, because the bands of 0 to 0.33 MHz (500 km) and of 2.5 MHz and above (900 km) are empty.
* **Cost.**  25.2 CPU-s per IRI run (1.07 times a Chapman run).  Full sweep, 8,760 runs: 61 CPU-h, 4.4 h on 16 workers or 3.9 h on 18, plus 29 min of scene draws: inside the 5 hour cap with little room.  900 km C3 check (scaled, not measured): about 75 min on 16 workers.
* **Open for Andrew** (note, section 8): proportional scene allocation with a floor of 5 per band; the peak step on so that SCI-01 is logged (L5 SCI-01 is Boolean and the chain does not run `wp6_peak` unless `peak.enabled`); a sky level for L2 (`BaselineInstrument` takes a model name only, `sky_temperature_override_k` is link-budget only; Franklin gives 4.37e7 K at 0.33 MHz); the 900 km check and the full sweep.
* **WP5 hand-off values after P6b and P6c.**  SCI-23 pins moved by 1 m/s or less (entry edge 127, 64, 56 m/s; mean of both edges 75, 38, 33).  SCI-15 route two scatter at 1, 2, 4.4 and 8.7 min moved from 13.3, 6.3, 3.6, 1.3 to 13.4, 6.6, 3.8, 1.4 m/s (`wp6_p6c_route_two`).
* Tests: `test_trade_scenes.py` (15), `test_trade_space.py` (27, 2 slow), `test_feasibility.py`.

## WP7 P3 preparation (2026-12-26): the peak step, a sky level and the scene allocation

Branch `claude/wp7-p3-prep-1798327781`, stacked on the P2 pilot (merged as PR 133).  Everything is an option and off by default; `wp7_p2_pilot` reproduces.  Docs: `docs/sky-edge-level.md`.  Nothing cited moves.  The full sweep and the 900 km C3 check were not started.

* **Peak step.**  `trade_space.pilot.peak: {enabled: true}` runs `l4_retrieval.peak` in each chain run, so SCI-01 (`peak_estimate_delivered`) is evaluated and logged; cells get `sci01_delivered_share` and the median NmF2 and hmF2 errors.  The stored scenes need nothing more.  Cost over 128 runs, same scenes, same 16 workers: 27.06 against 26.86 CPU-s (+0.7 %).
* **Sky level.**  `BaselineInstrument(sky_edge_k=K)` (the `l2` entry of `tiers`: `{name: baseline, sky_edge_k: 1.0e7}`): the Franklin curve above 0.6 MHz, a log-log line from there to K at 0.33 MHz and below.  Default unchanged; `describe()` carries the key only when set.  `trade_space.pilot.sky_k: [null, 1.0e7, 4.0e7]` crosses the cells with levels (`_sky1e07k`).  At the band edge the instrument's own sky-dominance margin for the 5 m dipole is -3.68 dB at 1e7 K and +2.34 dB at 4e7 K (`tab:bandedgebracket`, `sky_noise_bracket` pin: -3.7 and +2.3; Franklin's own 4.37e7 K gives +2.72); the 20 m dipole has +13.4 and +19.4 dB.  The system temperature at 0.33 MHz changes 2.8 dB (5 m) and 5.9 dB (20 m) across the bracket.  Only the part of a sweep below 0.6 MHz sees it.  In the 12-cell smoke (10 scenes each, not weighted) the INS-10 SNR changed in the two scenes of the set with fN under 0.33 MHz and in none above 0.6 MHz; the median INS-10 margin did not move; the median sigma moved by 1 to 9 % without a trend in the level, which is the spread between noise draws.  The slice answers its question through the share of scenes that start near the band edge, so it needs the low-fN band well sampled; the proportional allocation gives band 1 (0.33 to 1.5 MHz) 31 to 86 scenes.  CPU per run is unchanged.
* **Allocation.**  `allocation: proportional` (`total: 100`, `floor: 5`), Andrew's choice of 26 December 2026 (`trade_scenes.allocate_counts`, `effective_size`): 100 scenes per set shared by band probability, at least 5 in a band that has scenes.  On the pilot's draws (a real IRI redraw, same 20,000 samples): O1 500 km 0/31/42/18/9 scenes, effective size 100.0 (was 63.2 of 80); 900 km 5/86/9/0/0, 95 start, effective size 95.0 (was 24.1 of 60, 40 start).  The run count of the sweep, 100 scenes per set, does not change.  Re-run the four pilot cells with it (400 runs, about 12 minutes) when the pinned comparison is wanted; not run.
* **Smoke.**  `trade_space.pilot.scene_dir` and `max_scenes` run the stored scenes of a pinned pilot without MATLAB (cost and option checks only).
* **Cost and the sweep.**  Peak on, 128 runs at full concurrency: 25.3 CPU-s at 500 km and 28.8 at 900 km; the pilot measured 25.17 over all four cells.  The PC was about 7 % slower today.  Sweep, 7,800 IRI and 960 Chapman runs: 61.3 CPU-h on the pilot's per-run cost, 65.4 on today's; at 87 % worker efficiency 4.4 h (4.7 h today) on 16 workers, 3.9 h (4.2 h) on 18; plus 16 scene draws of 1.9 min (30 min).  Total 4.9 h (5.2 h today) on 16 workers, 4.4 h (4.7 h) on 18: it fits the 5 h cap on 18 workers either way and on 16 only on the pilot's cost.  Not built yet: the power and dwell slices (the dwell slice is roughly neutral, 0.0134 s against 0.0402 s about the governing 0.0268 s), the 1400 km set, the O2 and solar-maximum sets.  The 900 km C3 check does not use the peak step: about 75 min (80 min on today's cost), scaled, not measured.

## WP7 P3, the sweep made ready (2026-12-26)

Branch `claude/wp7-p3-sweep-ready-1798329594`, stacked on `claude/wp7-p3-prep-1798327781` (the prep PR is not in master yet).  Andrew's go-ahead for the sweep and the 900 km C3 check came on 27 December 2026 (00:27 UTC); the runs are started with `scripts/wp7_p3_run.py`.  Docs: `docs/sky-edge-level.md` ("The full sweep").

* **Full mode.**  `trade_space.mode="full"` with the `full` block of `config/campaigns/trade_space.yaml`: 64 crossed cells and 14 slice cells (`trade_space.sweep_plan`) on 16 IRI scene sets (altitude 500, 700, 900, 1400 km x O1, O2 x solar minimum, maximum), proportional allocation (100 scenes, floor 5), the peak step on, the Chapman set at the 16 altitude and antenna cells (6 profiles x 5 seeds x clutter on and off), 8,760 chain runs.  `power_w`, `dwell_s` and `sky_k` of a slice reach the chain through `instrument_overrides.transmit.power_w`, `sweep.step_dwell_s` and the `l2` entry (`trade_space.cell_config`; the dwell moves the active sweep from 4.26 s to 2.13 s and 6.39 s).  Finished cells are kept in `cells_done`, so a stopped sweep resumes.  The pilot's per-cell code moved into `_scene_cell`; `wp7_p2_pilot` is unchanged.
* **Labels and scope.**  1400 km cells carry "goal altitude, expected exceedance" (`feasibility.cell_label(..., altitude_km=)`); SCI-23 is scored in O2 cells only; `trade_space_o3.csv` pairs each O1 cell with its O2 cell (O3 is the pair).
* **Smoke on real IRI** (10 scenes, 18 workers, 0 failed): 1400 km, O2, solar maximum, power, dwell and sky cells ran; 1400 km labelled; SCI-23 in at O2, out at O1.  Cost per run 23 to 27 CPU-s, the same at 13.4, 26.8 and 40.2 ms dwell.  Timing at 18 workers: 100 scenes in 154 s (500 km) and 163 s (900 km).
* **900 km C3 check.**  `wp5_route_two_walls` takes `configuration` and `profiles` (defaults unchanged, so the pins reproduce); `wp5_route_two` takes `checkpoint` (a pickle of finished passes).  Walls: the 40 equatorial evening cases at `wp7_a1_900km_5m`; route two: seeds 1 to 10 of the pin's 30.
* **Launcher.**  `python scripts/wp7_p3_run.py` runs the sweep, then walls, then route two, strict, with the PC kept awake (`SetThreadExecutionState`, ends with the process).  Re-running the same command resumes; `RUN_STATE.md` in each `results/` folder says how.

### WP7 P3 results (2026-12-26 to 27)

Pins `wp7_p3_sweep`, `wp7_p3_c3_walls_900km`, `wp7_p3_c3_route_two_900km` (strict at 337bbd7, clean tree).  `python scripts/wp7_p3_run.py`, started 18:25 MST on 26 December: sweep 4.57 h (8,760 runs, 0 failed), walls 21 min, route two 38 min.  Nothing cited in the Technical Volume moves; the pinned 500 km WP5 numbers are untouched.

* **Cells.**  32 of the 64 crossed cells close at threshold where evaluated (11 of 21 or 22 requirements; the rest are carried or not evaluated), 15 of the 32 O3 pairs.  By altitude and antenna (5, 10, 20, 40 m, of 4 cells each): 500 km 4, 4, 4, 2; 700 km 4, 4, 4, 0; 900 km 1, 4, 1, 0; 1400 km 0, 0, 0, 0.  The 1400 km cells carry "goal altitude, expected exceedance".  The 10 m antenna is the only one that closes at 900 km in all four combinations; the 40 m antenna fails in most cells (SCI-05 and SCI-07 shares of 0.46 to 0.97), so the shares are not monotone in antenna length.  Cause not diagnosed.
* **Slices (900 km, O1, solar minimum).**  Power at 5 m: SCI-05 share 0.43, 0.65, 0.76 at 0.1, 0.25, 0.5 W against 0.83 at 1 W; at 20 m the 0.25 W cell and above close.  Dwell at 5 m: 0.75, 0.83, 0.89 at 13.4, 26.8, 40.2 ms; at 20 m the order reverses (SCI-07 at goal 0.89, 0.39, 0.28), so a longer dwell helps the 5 m antenna and hurts the 20 m one (cause not diagnosed; the sweep lasts 2.1, 4.3, 6.4 s).  Sky 1e7 against 4e7 K: no change in any share (SCI-07 at goal 0.410 against 0.389 at 20 m).
* **Cell sigma is not the pilot's.**  The proportional allocation puts 86 % of the 900 km scenes in the 0.33 to 1.5 MHz band, where the sigma is largest, so the pooled median sigma of a cell is higher than the pilot's (900 km, 20 m, 10 degrees: 8.1 km against 4.95 km).  The bands in `trade_space_bands.csv` agree with the pilot's.
* **Chapman cells.**  They carry no coverage step, so SCI-05 and SCI-07 are not in their label ("closes at threshold where evaluated (9 of 21)"); the shares beside it (0.65 at 900 km, 0.25 at 1400 km) are the reading.
* **900 km C3 check, `wp7_a1_900km_5m`.**  Walls, entry edge, `change` rule, drift error at 4.4, 8.7, 10 min: 373, 189, 164 m/s (500 km: 127, 64, 56 m/s); the blind rule gives 276, 140, 122.  The screen flags 36 to 58 % of the sweeps after the edge (500 km: 66 to 92 %) and 17 to 28 % before it (500 km: 1 to 12 %).  Route two scatter (shift case, tracker start) at 1, 2, 4.4, 8.7 min: 148, 64, 29.5, 12.7 m/s (500 km: 13.3, 6.6, 3.7, 1.35).  At 900 km with the 5 m antenna neither C3 result carries over from 500 km.  The 5 m antenna has a range sigma of 3.8 km at 900 km (335 m at 500 km), which is the likely cause; the check at 20 m was not run.

### WP7 P3 follow-up (2026-12-27): the two anomalies, the Chapman labels, no new runs

From the stored `wp7_p3_sweep` only (`data/reference/wp7_p3_sweep_CAVEATS.md` carries the corrections; the pin is unchanged).

* **40 m worse than 20 m: a false low start.**  Clutter-on runs only.  The 40 m antenna is 8 to 11 dB more sensitive at 0.65 to 2 MHz, so the plasma-resonance and spread-F clutter rises above the detector floor, the start check takes a clutter sample as the lowest O echo, and the retrieval starts at 0.65 to 1.06 MHz where the true plasma frequency is 1.4 to 2.5 MHz.  Of the scenes with fN of 1 MHz or more, 15.7 % at 40 m start more than 20 % below fN (7 % at 500 km, 13 % at 700, 20 % at 900, 41 % at 1400 km), against 0.1 % at 5, 10 and 20 m.  Scene 23 at 500 km: SCI-05 0.005 at 20 m, 0.495 at 40 m; with clutter off 0.004; with the plasma-resonance or the interference generator off 0.017 or 0.028 (the clutter draws share one stream, so switching one off redraws the others).  Scenes 25, 36 and 38: restored by switching off the plasma-resonance generator, and (25, 36) by switching off spread-F, not by interference.  A processing weakness at high sensitivity, not an antenna property.
* **Dwell, 5 m: SNR.**  At 900 km, O1, solar minimum, 5 m: INS-10 median -0.5, 2.8, 5.4 dB and range sigma 7.0, 4.0, 3.0 km at 13.4, 26.8, 40.2 ms; trace-quality bias 1.97, 0.70, 0.28 km; SCI-05 share rises.
* **Dwell, 20 m: an O/X mislabel.**  Resolved on scene 47 (and checked on five more): at 40.2 ms the trace follows the X echo past a gap in the O trace (from 1.39 MHz it sits at 881 km where the O echo is 670 km), the retrieval inverts it as O and the lowest levels come out 37 to 76 km low; with the true O trace the same inversion gives 4.1 km RMS.  18 of 100 scenes exceed 20 km at 40.2 ms against 6 at 13.4 ms.  SNR is not the issue (6 to 17 dB).
* **Chapman labels.**  `cell_label` now ends "; not scored for SCI-05/SCI-07: no coverage step" where those two have no coverage step; test in `tests/unit/test_feasibility.py`.

### WP7: the start rule for the false low start at 40 m (2026-12-27, branch `claude/wp7-start-rule-1798356187`, off by default)

`TrackerSettings.start_support` (and `start_support_columns`, 12): `check_start` keeps a resonance or trace-floor start that lies at
or above the lowest O sample when the trace floor is more than 12 columns above that sample, and the O samples under the start leave
the trace (`Q_BELOW_START`).  Held-out test on simulated scenes of `wp7_p3_sweep`: of 57 stored false starts at 40 m, 100 % start low
off and 18 % on; SCI-05 passes 0 % to 79 %, SCI-07 0 % to 70 %; 138 other scenes (40 m, 5, 10, 20 m) unchanged.  No default, pin or
cited number moves; the 40 m cells are not rerun (about 45 min on 18 workers, Andrew's decision).  `docs/tracker.md`, last section.

### WP7: start_support is the default (2026-12-27, branch `claude/wp7-start-default-1798380175`)

Andrew said yes to turning on the fix for false trace starts and rerunning the 40 m cells.  `TrackerSettings.start_support` is now `True`;
`start_support=False`, the presets `legacy`, `start_fix`, `pre_freeze` and `isis_tracking.ISIS_SETTINGS` (real ISIS ionograms, never tested
with the rule) keep the old check.  Fast suite: 2,747 pass, 1 fails (the catalogue-against-workbook test, as before).  The rule fired in
none of 240 Chapman and 400 simulated ISIS-1 runs of the default tracker, so no pinned Chapman or ISIS-1 result moves; the 40 m cells of
`wp7_p3_sweep` are the ones that do (rerun into `wp7_p3_sweep_40m_startrule`, the old pin stays).  The driver `scripts/wp7_p3_run.py` has the
new stages `s40`, `walls10`, `route10`, `walls20`, `route20`.  `docs/tracker.md`, the section on `start_support`.

### WP7: the O/X gap rule (2026-12-27, branch `claude/wp7-ox-gap-1798381470`, off by default)

`TrackerSettings.ox_gap` (and `ox_gap_hop_m` 50 km, `ox_gap_gate_frac` 0.06, `ox_gap_min_cols` 3): a run of the O path that begins with a gap or
a rise of more than 50 km and lies on the X echo that the O samples before it imply is taken off the O path (`tss.l3_signal.tracker.drop_gap_x`).
Designed on the 100 scenes of the 20 m, 900 km, O1, solar-minimum cell at 40.2 ms (scene 47 first: SCI-07 39.4 to 12.9 km), tested on 400
runs of other cells (20 m O2, 700 km, 10 m, solar maximum, 5 m, 500 km, 40 m) each off and on: scenes over 20 km 40 to 36, 24 runs changed,
none worse, 20 better.  The design cell: scenes over 20 km 18 to 14, SCI-07 within 20 km 82 to 86 %.  It does not reach the later columns of a long
run on X (no prediction there) and 6 of the 18 bad scenes have no X samples.  No default, pin or cited number moves.  `docs/tracker.md`, the last section.

### WP7: the start rules are defaults and the 40 m and 5 m rows are rerun (2026-12-29, branch `claude/wp7-start-defaults-1798550457`)

Andrew's decision: `ring_zero`, `start_agree` and `ox_gap` on, `start_support_floor` False are the `TrackerSettings` defaults (with `start_support`, on since
27 Dec).  The presets `legacy`, `start_fix`, `pre_freeze` and `isis_tracking.ISIS_SETTINGS` keep the old check.  Fast suite on the final defaults: 2,801 pass, 2 skipped, 1 fails
(the catalogue-against-workbook test, as on master), 37.6 min.  Probe at 500 km, clutter on, old against new defaults (exploratory, not citable): Chapman 240 runs, none changed;
simulated ISIS-1, 14 of 200 changed (`ox_gap` 10, `ring_zero` 4), mostly better, 4 worse.  Strict reruns on 5b1cbe0:
`wp7_p3_sweep_40m_startdefaults` (against `startfinder`: 54 of 1,600 runs changed, 8 worse, one new wrong start at 900 km; SCI-07 within 20 km 350 to 358 of 400 at 900 km; closing
crossed cells 40 of 64 before and after) and `wp7_p3_c3_route_two_900km_5m_defaults` (tracker coverage 0.973 to 0.985 against 0.939 to 0.947 with the rule on and the floor True
and 0.991 to 0.998 with the rule off; `high_night` at 2 min 0.86 against 0.70 and 0.98).  The 40 m Technical Volume rows (`tab:wp7closing`, `tab:wp7startrule`) and the 5 m route-two
row take these numbers; the Dissertation repo is not edited here, the mismatch is for Andrew.  `docs/tracker.md`, "Three start rules".

The other C3 checks at 900 km are rerun on the defaults (strict, e506d76, 29 to 30 December): walls at 5, 10 and 20 m are identical, value for value, to the pins
`wp7_p3_c3_walls_900km`, `_10m` and `_20m` (144 pair cells, 16 pass rows, 52 sweep cells, none changed), so the walls rows of the Technical Volume stand.  Route two at 20 m is better or
equal everywhere (sigma_w at 1, 2, 4.4, 8.7 min 72.7, 39.9, 17.5, 8.9 to 70.6, 36.3, 16.6, 8.5 m/s; coverage 1.000; `high_night` at 2 min median abs 27.3 to 11.1).  Route two at 10 m
is mixed: sigma_w 59.6, 28.7, 14.8, 6.4 to 58.6, 29.7, 13.6, 6.5 m/s, coverage at 8.7 min 0.993 to 0.986, and at 2 min the p95 of `high_night` rises 103 to 138 m/s and of
`mid_night_min` 37 to 50 m/s.  Pins: `wp7_p3_c3_walls_900km_{5m,10m,20m}_defaults`, `wp7_p3_c3_route_two_900km_{10m,20m}_defaults`.  The 10 m and 20 m route-two rows of the
Technical Volume take these numbers; the mismatch is for Andrew.

The whole sweep is rerun on the defaults (`wp7_p3_sweep_defaults`, strict at 40c5028, 8,760 runs, 4.22 h, the scenes and seeds of `wp7_p3_sweep`): crossed cells closing at
threshold 32 to 42 of 64 (20 m 9 to 11, 40 m 2 to 10, 5 m and 10 m unchanged, none at 1400 km); SCI-05 and SCI-07 verdicts 40 up, 2 down (500 km 5 m O2 min, goal to threshold, one run);
wrong starts 399 to 154 over the 7,800 runs outside the Chapman cells.  The 5 m antenna is worse: 92 of the 132 worse runs, wrong starts 41 to 73, mostly starts above the true value in the
900 km low-power cells (SCI-05 0.43 to 0.35 at 0.1 W); not investigated.  The regenerated uncertainty tables do not move SCI-05 or SCI-07 (the 40 m cells equal `wp7_p3_sweep_40m_startdefaults`).
`tab:wp7closing`, `tab:wp7startrule` and the closing figure (`wp7_p3_closing`) take these numbers; the Dissertation repo is not edited here.

### WP6: code and figures read the `wp6_startdefaults_*` pins (2026-12-30, branch `claude/wp6-startdefaults-figures-*`)

The tests that compare the installed `range_sigma.yaml` and `bias.yaml` with a pin failed on master (installed = `wp6_startdefaults_*`, tests named `wp6_p6c_*`); they now name the startdefaults pins.  Repointed to the
`wp6_startdefaults_*` twins: the figure functions (`wp5_route_two`, `wp5_route_two_walls`, `wp6_peak_errors`, `wp6_budget`, the 500 km row of `wp7_p3_c3_900km`), `budget_tables.PINNED_FOLDERS` (first: `default_folder()`, `budget_table()`
and so the WP7 `trade_space` sigma columns read `wp6_startdefaults_budget`), `tilt_sweep.sweep_folder()` and the figure `wp6_tilt_sweep` (new pin `wp6_startdefaults_tilt_sweep`, closed form on the new budget levels).  One pinned
number in a test moved: the 900 km 5 m random sigma_h of the budget figure, 3575 to 3531 m.  Not moved (not rerun): `wp6_p6b_ins09`, `wp6_p6b_depletion_*`, `m2_*`, `field_inversion`, `first_lamina*`, `law_*`; `wp6_p6d_budget` stays the pin of the
tilt sweep of 26 December.  Redrawn into `figures_out/`: the five registered figures and the nine uncertainty figures of the Technical Volume (`wp6_sigma`, `linear`, `calib`, `f0err`, `f0fix`, `cover`, `route`, `steady`, `resid`) by
`scripts/redraw_wp6_uncertainty_figs.py`, plus `wp6_tilt_sweep`.  Bootstrap intervals of the walls verdict on the new pins (`scripts/walls_bootstrap.py`; 5,000 resamples, seed 20261217; the method gives the TV's 45 to 81, 30 to 45 and 26 to 39 on
the p6c pins): entry scatter at 8.7 min 61.9 m/s (43.3 to 79.1), mean of both edges 35.0 (28.3 to 41.4) at 8.7 min and 30.4 (24.6 to 36.0) at 10 min.  The `wp6_p6c_*` pins are untouched and still the ones the Technical Volume cites until Andrew moves it.

### WP7: the 5 m start loss of the defaults, `ring_partner`, and what `ox_gap` costs at 5 m (2026-12-30, branch `claude/wp7-5m-start-1798639736`)

The defaults of 29 December cost the 5 m antenna (92 of 132 worse runs, wrong starts 41 to 73).  Ablation of the 92 worse runs and 92 matched unchanged ones, each switch back alone: **`ring_zero`
is the cause** (wrong starts 35 on the defaults, 8 with all rules off, 12 with `ring_zero` off; `start_agree`, `ox_gap` and `start_support_floor` move none or 1).  At 5 m and low power the f_N resonance first clears the
6 dB cut at 22 to 30 km, outside the 22 km window, while the upper-hybrid ring still rings from zero; the start then reads f_UH (1.16 to 1.27 times) or the trace floor (1.5 times or more).  New option
**`TrackerSettings.ring_partner`**, on by default (`True`, moot where `ring_zero` is off): a weak f_N column that satisfies the pair test with a ringing upper hybrid is its partner.  Held-out (not used to find it): 40 m 335
runs 0 worse, 1 better; 20 m 212 unchanged; 10 m 74, 1 worse; 450 unchanged controls untouched.  A 32 km window recovers more at 5 m but moves 10, 20 and 40 m the wrong way, so it is not kept.

Strict reruns (clean 383a3a7): **`wp7_p3_sweep_defaults2`** (8,760 runs, 3.95 h) and **`wp7_p3_c3_route_two_900km_5m_defaults2`** (0.61 h), new folders; nothing repinned.  Against `wp7_p3_sweep_defaults`: no cell changes its closing label (42 of 64),
60 runs change (39 better, 7 worse), 5 m wrong starts 73 to 59 (stored sweep 41), 5 m SCI-05 within 0.15 1780 to 1792 and SCI-07 within 20 km 1718 to 1733, 10 m one run worse, 20 m and 40 m unchanged (40 m wrong starts stay 35);
verdicts 2 up (500 km 5 m O2 min back to goal).  Against the stored sweep: 40 verdict moves up, none down.  9 cells differ (`cells_vs_sweep_defaults.csv`); the `tab:wp7closing` rows of the 5 m 900 km power and dwell slices and
1400 km 5 m rows take the new shares.  The 500 km probe (240 Chapman, 200 simulated ISIS-1) moves no run, so the `wp6_startdefaults_*` pins stay.

**The 5 m route-two coverage loss is `ox_gap`, not the start.**  `high_night` at 2 min is 0.86 (true start 0.868) against 0.976 (0.984) with the rule off; only `ox_gap` off restores it.  The 5 m O trace of that profile has an
80 km ledge (573 km at 1.53 MHz, 647 to 653 km at 1.61 to 1.78 MHz) that the X range implied by the samples below reaches, so 3 to 7 real O samples leave the O path; 3 of 20 passes keep 13 to 20 of 25 columns.  `ox_gap_bridge`
(off by default, new option, kept): 0.936 / 0.928, but it undoes the 20 m long-dwell gain (design cell 86 to 82 within 20 km), so it is not a default.  The decision to keep `ox_gap` on is the coordinator's (Andrew may change it);
the Technical Volume states the 5 m `high_night` cost as a limit.  Not rerun: the 5 m walls pin (`wp7_p3_c3_walls_900km_5m_defaults`, `eq_evening_max`), the 10 and 20 m route two (the sweep moves 1 run at 10 m and none at 20 m).
Figures `wp7_p3_closing`, `wp7_p3_40m_startrule`, `wp7_p3_c3_900km` now read the `defaults2` pins.  `docs/tracker.md` has the `ring_partner` and `ox_gap_bridge` paragraphs.

### WP7: the 17 borderline crossed cells at 400 scenes (2026-12-30, branch `claude/wp7-p3-refine-borderline-1798680707`)

At 100 scenes a share near 0.97 has a 95 per cent Wilson interval about 0.07 wide: 12 of the 42 closing crossed cells close on the point share only and 5 open cells sit within 0.03 of the threshold.  New option
`draw_scene_set(..., extend_total)` / `trade_space.full.extend_total` and `full.extends_dir`: the set drawn at N scenes holds the stored smaller set first, in order, and adds per-band extras from the unused orbit-draw
members (second stream, seed + 2), refusing if a band would shrink; each set is checked against the stored one (position, epoch, profile).  Strict rerun (clean 78833a3, stage `refine_borderline`): **`wp7_p3_refine_borderline`**,
17 cells x 400 scenes, 6,800 runs, 0 failed, 3.31 h.  Result: closing crossed cells **41 of 64** (was 42), with a Wilson lower bound of at least 0.95 on both SCI-05 and SCI-07 **39 of 64** (was 30).  Of the 12 unsure
closers 8 are now sure, 2 stay point-share only (700 km 40 m O2 min, 900 km 20 m O2 min) and 2 stop closing (700 km 5 m O1 min, 900 km 10 m O1 min, SCI-07 0.958 to 0.937 and 0.942); of the 5 near-misses 900 km 5 m O1 max
closes.  The label changes are statistical (the 100-scene shares were within 0.01 of 0.95).  The stored scenes keep their profiles but get new noise draws (noise seed = scene index + 1 and the indices shift); the reduced case on
the stored set reproduced `wp7_p3_sweep_defaults2` run for run.  No Technical Volume number is changed; `wp7_p3_surfaces` and `wp7_p3_slices` still read `defaults2` (revise them to take the 17 rows of the new pin if
Andrew adopts it).  `wp7_p3_sweep_defaults2` is unchanged.

### WP7 close-out figures (2026-12-31, branch `claude/wp7-p3-close-figs-*`)

Three registered figures drawn from `data/reference/wp7_p3_sweep_defaults2` only (`trade_space_cells.csv`, `trade_space_records.csv`), 6.8 in wide, pdf and png in `figures_out/`: `wp7_p3_surfaces` (four panels, O1 and O2 at solar minimum and
maximum, altitude across and antenna down, the 64 crossed cells; colour and printed value are the lower of the SCI-05 and SCI-07 shares at threshold, 0.6 to 1.0; a heavy outline for a label that starts with `closes`: 42 of 64; a dot where the Wilson 95 %
lower bound of both shares is at or above 0.95: 30 of the 42; 1400 km marked "goal" and drawn), `wp7_p3_slices` (900 km, O1, solar minimum, 5 and 20 m: SCI-07 share against power and against dwell with Wilson bars, 0.95 dashed; 5 m at 0.1 and 0.25 W 0.337 and
0.535) and `wp7_p3_ins10` (median INS-10 level and share at or above 10 dB against altitude, O1 at solar minimum, "logged, not scored"; 900 km 10 m 8.3 dB).  `tests/unit/test_wp7_p3_close_figures.py` checks these numbers against the pin.  No run, no pin written.

### WP7: the figures take the 400-scene cells (2026-12-31, branch `claude/wp7-final-cells-1798693490`)

Loaders `wp7_final_cells`, `wp7_final_records` and `wp7_final_o3` (`figures.py`) give the final WP7 state: `wp7_p3_sweep_defaults2` with the 17 borderline crossed cells replaced by their rows of `wp7_p3_refine_borderline`
(cells matched on `cell`, records dropped and taken from the refine pin, the O3 pairs remade from the final cells, which reproduces the stored pairs on defaults2: 19 of 32 close, was 20).  Slice and Chapman cells are the defaults2 rows.
Figures that now read it: `wp7_p3_surfaces`, `wp7_p3_ins10`, `wp7_p3_slices` (the 900 km 20 m crossed point), `wp7_p3_closing`, `glance_wp7_map` and `glance_scorecard` (41 of 64).  `wp7_p3_40m_startrule` and the sweep-to-sweep part of
`glance_defaults_timeline` stay on the stored sweeps; the timeline has a last row, 31 Dec, 42 to 41 of 64 (the final WP7 state, not a new default).  Counts asserted in `tests/unit/test_wp7_p3_close_figures.py`: closing 41 of 64, firm
(Wilson lower bound at least 0.95 on both SCI-05 and SCI-07) 39; by antenna 9/11/11/10 and 9/11/10/9; by altitude 16/15/10/0 and 16/14/9/0; INS-10 shares and medians of the O1 solar-minimum cells.  **The Technical Volume text
still says 42 of 64** (`tv_glance.tex`, `tv_wp7.tex` about lines 53, 126, 518) and needs the 41 and 39.  The glance scorecard foot no longer says Rev H and the SRM quote older WP6 numbers (they were updated by PRs 154 and 155).

### WP7: sky-noise sensitivity, `sky_offset_db` (2026-12-31, branch `claude/wp7-sky-offset-*`)

New L2 option `sky_offset_db` (default `None`: bit-identical, absent from the record) multiplies the sky temperature at every frequency by `10**(offset/10)`; `trade_space.full.sky_offset_db` sets it for the cells of a sweep.
Stages `sky_offset` (32 crossed cells at 700 and 900 km, 100 scenes on the stored scene sets, 2.4 dB, folder `wp7_p3_sky_plus2p4db`, paired with `wp7_p3_sweep_defaults2`) and `sky_offset_400` (the 17 borderline cells at 400 scenes,
`wp7_p3_sky_plus2p4db_400`).  Tests: `tests/unit/test_sky_offset.py`.  A reduced check (12 scenes of 700 km 5 m O1 minimum) changes 37 of 52 numeric run columns against defaults2, so the option reaches the chain.  Run done (16:37 to 18:12 UTC, 3,200 runs, 0 failed), pinned as `data/reference/wp7_p3_sky_plus2p4db` with `cells_vs_defaults2.csv`: closing 26 to 28 of 32, firm 14 to 16, four cells change the closing label (700 km 5 m O1 min lost; 900 km 20 m O1 min, 40 m O1 min, 40 m O2 min gained), the largest share moves are SCI-07 +0.137 and -0.042, INS-10 share 0.60 to 0.51 (median margin -1.7 dB).  SCI-05 and SCI-07 do not degrade systematically; the label moves are cells at the 0.95 bar and are within the noise of the draw.  The 17 borderline cells at 400 scenes with the offset are pinned as `data/reference/wp7_p3_sky_plus2p4db_400` (6,800 runs, 3.35 h): closing 11 to 12 of 17 against `wp7_p3_refine_borderline` (one label, 900 km 20 m O1 min), firm 9 to 9; the 700 and 900 km final state of 32 cells reads 25 to 26 closing and 23 firm in both; the 100-scene flip of 700 km 5 m O1 min does not survive at 400 scenes.  The 900 km 40 m solar-minimum SCI-07 gains are reproducible but come with a higher lowest retrieved altitude, more scenes without a peak estimate (155 to 255 of 6,800 over the 17 cells) and a larger coverage gap, so they are not a benefit of noise.  INS-10 share 0.55 to 0.45.  Andrew approved the run on 31 Dec 2026.

### WP7: the 1400 km power survey and the density limit (2026-12-31, branch `claude/wp7-power-1400-*`)

Andrew (31 Dec 2026): run the quick power survey, keep 1400 km, say that it does not close, where and why, and that it stays a viable altitude with a lower bound on the density it can sense and track.
New campaign key `trade_space.full.power_w` (with `full.only`: those crossed cells again at each power, as slice cells, on the scene set of the crossed cell) and stage `power_1400` of `scripts/wp7_p3_run.py`; INS-14 stays at 1 W.  Pin
`data/reference/wp7_p3_power_1400km`: 5, 10 and 20 m, O1 solar minimum, at 2, 5 and 10 W, 100 scenes, 900 runs, 0 failed, 0.41 h, strict at 8e31412, paired with the 1 W rows of `wp7_p3_sweep_defaults2`.  No cell closes; power cuts the runs with
no trace (5 m 88 to 77, 61, 45 of 100; 10 m 29 to 19, 15, 12; 20 m 15 to 5, 1, 0) and lifts the 10 m median INS-10 from 2.2 to 3.6, 5.2, 6.2 dB, but the SCI-07 share among traced scenes does not rise (5 m 0.75, 0.86, 0.63, 0.59).
`tss.figures.wp7_fn_limit` and `tss figure wp7_1400km_fn_limit`: the lowest plasma frequency f_N at the spacecraft that still passes SCI-07 at a weighted rate of 0.90 (four 1400 km cases, 1 W): 5 m 0.80, 10 m 0.44, 20 m 0.36, 40 m 0.41 MHz (N_e 7.9e9,
2.4e9, 1.6e9, 2.1e9 m^-3); O1 solar minimum alone (71 in-band scenes, coarse) 0.94, 0.49, 0.43, 0.39 MHz; with power the 5 m limit falls to 0.59, 0.55, 0.53 MHz.  Failure is at the low f_N, not across the band (10, 20, 40 m: 92, 77, 58 per cent at or below 0.4 MHz,
2 to 6 per cent from 0.6 to 0.9 MHz); the 5 m antenna has no trace in 38 per cent of the in-band scenes.  29 per cent (O1) and 19 per cent (O2) of the orbit samples at solar minimum lie below the 0.33 MHz band edge at 1400 km (0.4 to 0.6 per cent at solar
maximum).  By interpolation of the median f_N against altitude (an inference), the median reaches the 5 m limit at about 960 km in solar minimum; the other antennas' limits lie above 1400 km.  The pin README and `fn_limit.md` hold the tables.

### Illustrative 3-D figures and movies (2026-12-31, branch `claude/project-thread-e9h6at`)

Andrew asked for 3-D figures and movies that explain the instrument and the route one and route two missions to non-specialists, and a few that show what the profiles are for in HF communications, over-the-horizon radar and RF geolocation.  Eight stills (`ill_sounding`, `ill_route_one`, `ill_route_two`, `ill_route_two_walls`, `ill_orbits`, `ill_app_hf`, `ill_app_oth`, `ill_app_geoloc`) and four movies (`ill_movie_sounding`, `_route_one`, `_route_two`, `_orbits`), registered as `tss figure ill_*`.  New: `src/tss/figures/scene3d.py` (a painter's-algorithm renderer on matplotlib axes, no new dependency) and `src/tss/figures/illustrate/`; `docs/illustrative-figures.md` says what each shows, what is schematic and where its numbers come from.  Tests: `tests/unit/test_illustrative_figures.py`.
No model, option or pinned result changed.  The printed numbers read the pins (route one worst RMS 16.9 m/s; route two 11.7, 5.0, 2.8, 1.1 m/s; walls 122, 62, 54 and 69, 35, 30 m/s, all at 500 km) or are checked closed forms.  The three application figures show the size of the ionospheric error and the routes by which a topside profile could reach the application; they are labelled "expected benefit, not demonstrated", because nothing in the project or in the literature search shows an improvement.  Movies are encoded through MATLAB `VideoWriter` (no ffmpeg on the PC).
* **Not done.**  The figures are not yet in the Technical Volume (a chapter or a gallery after `tv_glance.tex` is Andrew's call); the application figures should be read against the full texts of the cited papers before a number from them is quoted.

## Next, in order

1. WP3, L2: the leakage model (Phase 1) and the de-chirped residual against
   INS-24, measured against `reference_echo`; phase noise and Doppler into the
   samples; a route for L2-owned numbers into L5.
2. WP4, L3: robust trace extraction, O/X labelling (INS-08), the Barry and
   Poole reference former.
3. Gate M2: SCI-05 and SCI-07 scored against truth with both modes present,
   over seeds.
4. Beside 1-3: the MATLAB bridge (`tss_yaml_lite.m`, `tss_call_python.m`), the
   PHaRLAP L1 tier, NeQuick 2 and IRTAM L0 tiers, the depletion generator,
   WP12's noise reference.
5. WP5: the drift-mode sequence path and its L3 tier (route one at signal
   level; `motion_separated` was retired 2026-11-24), then WP6,
   WP7, the V2-V4 campaign, and the goal-level packages.

## Rev G amended 2026-10-27: the leakage-to-echo ratio and INS-22

Rev G section 5.9 and SRM Derivations section 16 took leakage over echo as
122 dB less the isolation.  That is the inherited budget's 300 km echo on the
legacy -6.8 dBi antenna.  On the instrument the free-space echo from 1050 km is
137.2 dB below the transmitter at 5 MHz and 160.5 dB below it at 1.26 MHz, the
lowest step at which it still meets INS-10.

* INS-22 is now -82 dBc threshold and -92 dBc goal, for A1 and A2, over each
  step's echo band.  It binds at 1.26 MHz, where the rule asks -81.1 dBc at
  40 dB isolation and a 10 m path.  At 5 MHz the rule asks -65.5 dBc.
* The A2 values of INS-22 (-86.5 dBc) and INS-23 (56.5 dB) are withdrawn.  A2's
  fast steps are where the ratio is smallest, and its binding step is A1's.
* INS-11's high-pass rejection is 47 dB at 5 MHz (was 32 dB).
* `config/requirements/srm_catalog.yaml` is regenerated from the workbook.
  The Technical Volume (sections 5.6, the WP9 bench numbers and the BOM) and
  its leakage figure are updated.  The Proposal is not.

## WP3 Phase 1 (2026-10-27): the leakage model

Doc: `docs/leakage.md`.  Decisions G1 (parametric isolation brackets, one
moment-method anchor) and G2 (coupling paths 1, 3, 10, 30 m; baseline 3 ns).

* `tss.l2_instrument.leakage.leakage_signal` makes the de-chirped leakage in the
  baseline's units and phase convention, with the exact step transitions, a
  frequency-dependent isolation profile (flat, ripple, resonances, a table,
  retuning transients), delay jitter, and a transmit phase error with the
  INS-21 common-reference switch.
* `tests/unit/test_leakage.py` (40 tests): the spur suppression
  4 sin^2(pi f_m tau), the sideband (pi Df tau)^2, the ripple's AM sidebands,
  2 pi f sigma_tau, and leakage over the Phase 0 echo all hold to 0.011 dB
  against the 0.5 dB exit criterion.
* `data/reference/wp3_isolation_mom`: two 5 m dipoles, coil Q 150, free space.
  Below a few MHz the isolation is set by coupling coefficient times Q, not by
  efficiency, and is flat: 29.0 dB crossed with a 3-8 cm feed offset
  (k = 4.7e-4), 0.3 dB parallel.  On this model INS-23's 40 dB needs
  k < 1.3e-4.  No bus in the model.
* Not yet: the leakage is not added to the baseline's samples, and there is no
  receiver compression or leakage high-pass (Phase 3); no residual or score
  (Phase 4).

## WP3, 2026-10-27 continued: the bus anchor and Phase 2

* `scripts/matlab/wp3_isolation_mom_bus.m`: two 5 m dipoles on a closed
  conducting 6U box, full MoM.  Isolation is the coupled-resonator law
  `-20 log10(kQ/2)` (`leakage.coupled_resonator_isolation_db`).  Crossed with a
  3/8 cm feed offset: 36.6 dB (k = 2.0e-4); parallel 0.4 dB.  Angle error alone
  on a symmetric crossed pair: 0.1 deg gives 36-40 dB, 1 deg 14-21 dB.  INS-23's
  40 dB needs k < 1.3e-4.  `mom_anchor_model()` defaults to the bus mount.
* `tss.l2_instrument.impairments` (Phase 2): `TransmitImpairments` (oscillator
  noise from the Allan deviation, a phase-noise floor, AM noise, PM and AM
  spurs, sweep nonlinearity, Doppler; INS-21 as `single_reference`) and one
  `ImpairmentRealization` per record shared by the echoes and the leakage.
  The L2 baseline applies them to the echoes; `leakage_signal` takes them.
  `tests/unit/test_impairments.py` (19): every prediction within 0.2 dB; the
  INS-21 credit lost is 50.43 dB against 50.47 dB predicted.
* Configuration: `transmit_impairments` in `baseline_6u.yaml`, all off, so no
  earlier result moves.

## WP3 Phase 3 (2026-10-28): leakage in the samples, front end, high-pass

* `leakage.enabled` in `baseline_6u.yaml` (false by default until Phase 4)
  adds the leakage at the receiver input on the MoM bus isolation, sharing the
  record's impairment realization.  `front_end` (Rapp, +1 dBm P1dB) and
  `leakage_highpass` (Butterworth 4, corner 0.5 of each step's 100 km beat)
  follow it.
* `tss.l2_instrument.receive_chain`: `FrontEnd`, `LeakageHighpass`,
  `small_signal_gain_db`, `compression_image_dbc`.  Bandpass equivalence
  checked against a passband tanh to 0.1 dB.
* Study `leakage_receive_chain` (`data/reference/wp3_receive_chain`): INS-11 on
  the noise rule met at every step (least margin 38.6 dB cold, 92 dB primed).
  Cold start loses step 1 for 25 ms and clips the converter by 50 dB there.
  The front end is 7.6 dB under P1dB below 3 MHz (WP9-2 asks 10), with an echo
  image at -41 dBc.

## WP3 Phases 4 to 7 and close-out (2026-10-28 to 2026-10-29)

* Phase 4 (f75e811): `leakage.dechirped_residual` and `score_ins23_ins24`;
  `l2_metrics` on every record; L5 maps INS-11, -14, -23, -24, -26.  Leakage on
  by default (MoM bus isolation, primed).  Finding: the transmitter's AM noise,
  carried on the leakage and not removed by range correlation, sets the INS-24
  pedestal; at -133 dBc/Hz INS-24 failed by 26.7 dB at 0.338 MHz.
* Phase 5 (a37ad40, db35b7f): `leakage.RFCanceller` (amplitude, phase and delay
  errors; retune track / step / sweep; added noise) and study `leakage_budget`.
  Allocation: passive canceller >= 26 dB with a continuously moved weight
  (INS-31) and AM <= -140 dBc/Hz (INS-30); INS-29 (leakage-borne noise <=
  k T_sys) added.  Default: AM -140, ideal 26 dB canceller.
* INS-23 relaxed to 35 dB (0931733); INS-10 restated with each mode's cutoff
  step reported separately (G5c, e881594).
* Phase 6 (8df56b7, 79c059f): study `wp9_bench`, the predictions and pass
  limits of the WP9 conducted bench (paths E0/E1/E2 = 39/61/69 dB emulating
  INS-23 + INS-31 by attenuation).  WP9 Bench Test Specification Rev A in the
  Dissertation folder.  WP9's conducted bench is required from 2026-10-29.
* Phase 7 (4667679, 5fed541): `leakage_budget` scores INS-10 without the
  cutoff-step echoes, and its reference run is regenerated (ideal instrument
  24.9 dB; no echo below 10 dB at any power in the grid).  The Technical
  Volume's leakage section is rewritten around the result, with two new
  figures from `wp3_isolation_mom` and `wp3_leakage_budget`.  Rev G and SRM
  status fields point to the bench tests; `srm_catalog.yaml` re-imported.
* **WP3 closed (2026-10-29).**  C4 is answered in simulation; its two hardware
  allocations (INS-30, INS-31) are measured by WP9.

## WP4 Phases 0 and 1 (2026-10-30)

* Phase 0 (af28d58, 7ba8814): study `wp4_campaign`, six Chapman ionospheres
  (mid-latitude noon at solar max and min, mid-latitude night, equatorial
  evening, high-latitude night, the smoke ionosphere) x five seeds, scored on
  SCI-05, SCI-07, INS-05, INS-10 and the O-trace completeness (with the X,
  false, missed and spurious counts and the range bias).  Baseline reference
  run `data/reference/wp4_baseline`: SCI-05 0.176 and SCI-07 18.8 km median,
  O completeness 0.14 (the chain follows X above f_x on half the O columns and
  reads 5 to 15 km short).
* Phase 1 (9fdeb53): the clutter generator, `tss.l1_propagation.clutter`
  (`docs/clutter.md`): ground echo above penetration, plasma resonances at the
  spacecraft (f_N, f_UH, n f_H), spread F, broadcast carriers above foF2
  (rendered by `tss.l2_instrument.interference`); the compression image listed.
  Flagged EchoSet rows plus `EchoSet.interference`; truth scoring ignores them.
  On by default (`clutter` block in `config/default.yaml`), pinned off in the
  smoke campaign, optional climatology.  The second hop is left out.  Clutter
  off reproduces the baseline in all 30 runs.  Clutter on
  (`data/reference/wp4_p1_clutter`): O completeness 0.00, INS-10 median 5.9 dB.
  The ground echo takes the extractor (P4); the resonances and a carrier in an
  X column lower INS-10 (gate G1: score INS-10 against noise or against
  noise plus clutter).
* Phase 2 (e841a41, d2f6d3e, dfe8d2c): the detector, `tss.l3_signal.detect`
  (`docs/detector.md`), now the default L3 cell test (`detector: cfar`; the
  smoke campaign is pinned to `fixed`).  G1: P_fa 1e-4 per cell against a
  noise reference from the echo-free negative-beat half (ordered-statistic
  median, Rohling's threshold); sidelobe blanking under a stronger peak's
  window envelope plus 6 dB; the ordered-statistic veto optional and off (it
  masked range-extended echoes); search to 1050 km, no near-range exclusion.
  Measured P_fa 0.8e-4 to 1.25e-4; Pd within 0.2 dB of Marcum Q; about 12
  false alarms per ionogram reach the extractor.  INS-10 against the noise
  floor, signal to noise plus clutter beside it: with clutter on the INS-10
  median is 18.1 dB (P1 measure: 5.9).  Neutral on the trace with clutter off;
  the ground echo still takes the extractor (P4).
* Phase 3 (0feb6ac, 196e895, fe20462, 5bd021a, 2d6854b): in-dwell dispersion
  and the step transition (`docs/dispersion.md`, study `wp4_dispersion`,
  `data/reference/wp4_p3_dispersion`).  Treatments in the baseline L3 tier:
  `dispersion: none | blocks | rate_search`, `transition: accept | gate |
  matched`, and the narrow step law (`narrow_lo_hz`, `narrow_hi_hz`,
  `narrow_cap_hz`).  Echo level over 18 scenes (6 Chapman, 12 ISIS-1) x O, X x
  3 seeds, and through the chain, clutter off.  G2: the rate search, span
  widened to 64 cells, now the default (`rate_search_max_cells: 64`; smoke
  pinned to `dispersion: none`); loss 0.10 dB median and 1.24 dB p90 for echoes
  crossing up to 64 cells (94 %), the rest to P4's cusp model.  G3: accept the
  skirt (gating fails INS-05; the matched filter equals accept in the chain).
  The detector keeps 1e-4 per cell: gamma threshold over the median for
  sub-blocks; an effective look count for the rate search (about 13 at 64).
  G6: draft INS-32, a performance condition on the processing, for Rev G at
  P6.  Clutter off (`wp4_p3_clutter_off`): SCI-05 0.145, SCI-07 17.4 km,
  INS-10 median 20.2 dB, 3 fails.  P2's mid-latitude-night INS-10 fail was
  dispersion, not sky noise.  Rate capture (one rate per column, set by the
  strongest return) causes the 3 remaining fails and, with clutter on, lets
  the resonances and ground echo take the rate: rate per detection is a P4
  item.  Clutter on (`wp4_p3_clutter`): the ground echo still takes the
  extractor.  L3 run time about 6 times D0's.
* Phase 4 (0c8ec62, 1cbbcc3, fb9a671, 62076e6, and the docs commit): the trace
  tracker, `tss.l3_signal.tracker` (`docs/tracker.md`), the default extractor
  of the baseline L3 tier (`extractor: legacy` kept; smoke pinned to it).  The
  rate search assigns a rate per detection (`rate_assign`, 15 effective looks).
  Onboard priors (IGRF f_H; f_N from the resonances or the trace start),
  streak and ground-echo masks (foF2 from the ground echo), track-before-detect
  (Viterbi, evidence min(z,1000) - 6, background flattening, 12 dB shadow
  test), O and X ordered and labelled by self-consistency (X predicted from the
  inverted O trace, `predict_x_range_m`), leading edges refined, per-sample
  sigma, confidence and quality bits, a cusp model.  G4: reject + flag.
  `wp4_campaign` reports the labelling error and `coverage_gap_m`.  Reference
  runs `wp4_p4_clutter` (SCI-05 0.063, SCI-07 7.9 km, all goal or threshold,
  labelling error 5.7 %) and `wp4_p4_clutter_off` (0.031, 5.1 km, 0.4 %).
* Phase 5 (58f9013, cd82baa, 40b8171, and the docs commit): acceptance
  (`docs/acceptance.md`).  `tss.l3_signal.poole_range`, Poole's three-cell
  estimator (phase velocity at the window centroid; R' reads 2.5 V* T long, a
  term Poole drops).  Study `fmcw_acceptance` (`data/reference/wp4_p5_acceptance`):
  items A1-A17 from Poole (1985), Poole and Evans (1985) and Barry (1971) at
  their parameters, scored on G5: 12 reproduced, 2 differences explained (A5a,
  A6), A8 reported, 5 not simulated, none open.  Study `isis1_retrieval`
  (`data/reference/wp4_p5_isis1`): 7,790 ISIS-1 records (quality 4-9) x clutter
  on/off through the P4 chain, resumable from a JSON-lines checkpoint (662 CPU
  h).  SCI-05 0.078 / 0.092 median, 28 % fail, concentrated at low f_N (49 %
  under 1.5 MHz, 2 % over 4 MHz); error over the measured span 6.4 % median;
  labelling error 0.16 median.  Open for P6.  `wp4_dispersion.isis_scenes` kept
  the worse-scaled records (index >= 6; 0 is best): default now 4-6, reruns
  `wp4_p5_dispersion_q4to6` and `_q6to10`; G2 and G3 stand.
* Phase 6 (b6dfbcc, 6e4fc9b, 847f4c5, and the docs commit): the M2 campaign
  (`docs/m2.md`).  `isis1_retrieval` scores SCI-05/07 over the measured span
  beside the full profile, with the M2 rule (median at threshold, 80 % of runs
  at threshold).  Baseline (P4 chain, `wp4_m2_base_*`): ISIS-1 fails, 73.1 /
  65.3 % clutter on.  Tracker: `fn_prior: trace_floor` (f_N bounded by the
  lowest persistent trace start; far O starts allowed; the f_N resonance
  taken at or below the floor), `far_start_cost`, options `stop_at_loss` and
  `cusp_up_cap_m` (off).  L4: `start_policy: onboard` (the tracker's f_N).
  Final (`wp4_m2_isis1`, `wp4_m2_chapman_*`): ISIS-1 84.6 / 89.3 % on,
  81.8 / 87.6 % off; Chapman all goal.  M2 met.  `scripts/isis_model_check.py`
  (`wp4_m2_models`): IRI-2020 against ISIS-1 and the coverage of the data.
  The `l4_retrieval.base` starting-value docstring had the bias sign wrong.

## WP5 Phase 0 (2026-11-24): stubs retired, the contract, the harness

* Decisions and plan: project notes `wp5-plan-draft`,
  `wp5-decisions-and-p0-start-2026-11-24`.  C3 by three routes; route one is
  the best solution with one receive channel; M3 is route one alone at signal
  level.
* D9 (ff9ecf1): `motion_compensation`, `aperture_synthesis`, `leakage_cancel`,
  the `motion_separated` tier, `c3_doppler.yaml` and the `doppler_separation`
  study retired; `novel/sweep_pairing` kept as the Phase 5 INS-09 stub.
* `docs/drift-mode.md`: the single-node output contract (every echo, compact
  facets with the several-frequency lever, field-aligned sheets, the extended
  layer, the ionogram-mode INS-09 correction), SCI-15 scored against the
  plasma's own rate (`requirements.yaml` notes), the D8 and C4 screens.
* Study `wp5_campaign` (fe5dd5d), the WP5 harness: 115 scenes by echo class
  (c3_verify's grids A 56, B 32, C 12, D 7; eight field-aligned sheets, two in
  the plasma) through the parameter-level code, and the route-one budget with
  the `route_one` study's seeds.  Each scene has its own seed (campaign seed and
  a checksum of its id) in `manifest.seeds`.  Expected values are pinned in
  `EXPECTED` from the TV; mismatches are listed, not tolerated.  Rows use the
  contract's names; products with no parameter-level logic are listed in
  `not_evaluated`.  Sheets are at 5 MHz and 500 km only (the forward model
  fixes them); plasma facets are placed by `mu_f`, with `P'` recorded.
* Reference run `data/reference/wp5_baseline` (438f124; from fe5dd5d, clean,
  `--strict`): reproduced.  A 56/56; B 0/32 flagged, error 0.9994-1.001 of the
  predicted tilt bias; C 12/12 declined; D compact to 2 km, extended from 4 km;
  sheets to TV Table `c3sheet`; budget within 0.4 % of TV Table `c3r1budget`.
  About 7 minutes; the plasma extended plates (about 20 s each) and the two
  plasma sheets (about 70 s each) dominate.
* Next: Phase 1, the decorrelation-time source or bound and the L2 fading
  model (gate G1), then Phase 2, the drift-mode sequence path.

## WP5 Phase 1 (2026-11-24 evening): decorrelation time and fading

* `docs/decorrelation.md`; project note `wp5-p1-decorrelation`.  No orbit
  measurement exists; ground-based values (ITU-R F.1487, Digisonde practice,
  Ganguly 2001) bound the intrinsic term only.
* G1 (Andrew): ground literature at low confidence and high variance; diffuse
  decorrelation tied to the facet (`tau_d / W = 0.79 D / L`); intrinsic times
  0.1, 0.5, 1.0 s; the route-one 0.1 s case moved to the extended reflector.
* `l2_instrument/fading.py`: Rician two-time-scale gain (specular part a phase wander by default, so K holds for any intrinsic time; `specular="rayleigh"` for the route-one gain), exp or gauss ACF exact at any time,
  per-echo log-normal intrinsic time, halo-derived diffuse time and coherence
  bandwidth, per-echo spawned streams.  Standalone until Phase 2.
* `route_one`: `FADING_CASES` is none and 0.5 s (seed codes kept, numbers
  unchanged); `EXTENDED_FADING_CASES` holds 0.1 s.
* `wp5_campaign`: group `E_budget`, the two budget points a facet can reach in
  the reference profile (5 and 10 MHz at 500 km); the other four are listed
  as unreachable.  `wp5_baseline` re-run (236bb86, from 6a5f9f2, `--strict`):
  117 scenes reproduced, the 115 Phase 0 rows and the budget unchanged,
  E_budget 2/2 at 0.016 m/s.
* Next: Phase 2, the drift-mode sequence path, which wires `fading` in.

## WP5 Phase 2 (2026-11-25): the drift-mode sequence path

* `docs/drift-sequence.md`; project note `wp5-p2-sequence-path`.  Decisions
  (Andrew, 2026-11-25): `EchoSet.phase_delay_s`; the orbit and the L0 profile
  now; the specular fading gain, oscillator continuity and the layer echo in
  this phase; a 150 kHz chirp at 45 Hz (`sweep_law.drift_mode`).
* `Pipeline.run_sequence`: L0 once, L1 per sweep at the sweep's centre, L2
  `receive_sequence` (Doppler inside each sweep, the first group delay
  blanked, one impairment draw over the sequence, specular fading per facet).
  L2 carrier phase follows the phase path (D8 condition 1).
* L1 tier `facet` (`l1_propagation/facet.py`): the plate model per sweep on a
  straight track or on the orbit by Earth flattening, in an exponential or a
  tabulated L0 topside; the layer echo on request.
  `plate_echo.echo_track` is the general entry; `echo_free_space` and
  `echo_stratified` are unedited and reproduced exactly.
* Exit met: noise-free L2 phase against `echo_stratified` to 1.3e-9 rad over
  the window (0.01 rad asked) and the Doppler to 1e-3; smoke and
  `wp4_campaign` unchanged.  The orbit + L0 chain agrees with the tier itself
  to 6.6e-9 rad (a self-consistency check; no independent spherical reference).
* For Phase 3: on the orbit the range curvature near overflight is
  `v^2 r_f / r_p / D`, 4.3 % under the flat value at 300 km below a
  600 km orbit (about 1.1 m/s on 25 m/s), so route one needs
  `v_eff^2 = v^2 r_f / r_p`; the blanked first
  `tau_g` costs 15 to 30 % of each record.  Not done: `sheet_echo`, the
  diffuse halo, any study driving `run_sequence`.
* Next: Phase 3, the drift tier and the Cramer-Rao harness.

## WP5 Phase 3 (2026-11-25, part 1): curved Earth, the sheet wrap, the drift tier

* `docs/drift-tier.md`; project notes `wp5-p3-decisions-2026-11-25`,
  `wp5-p3-part1`.  Decisions (a) to (h) of 2026-11-25 09:01.
* `l1_propagation/sphere.py`: each ray flattened in its own plane through
  the Earth's centre; held to Bouguer's law in radius to 1e-9 m.
* Facet tier: 3-D plates (default on the orbit; `plate_model`), sheets
  (`kind: sheet`; straight track = `sheet_echo.echo_track`, orbit = the 3-D
  engine with IGRF dip and declination).  Sheet exit met: 2.0e-5 rad, Doppler
  3.4e-7 (at 4208661); `field_aligned_verify` unchanged.
* L2: an echo set's geometry arrives half a delay later
  (`geometry_delay_fraction` 0.5 in a sequence); Phase 2's convention biased
  route one by `v^2 / (mu_sat c)`, 0.2 m/s.
* L3 tier `drift` (`l3/drift`): route one at signal level, first delay gated
  out, `f_eff` conversion, platform Doppler removed, explicit N(h) prior.
  Noise-free: 25 -> 24.997 (straight), 50 -> 49.996 (orbit, 3-D plate),
  -60 -> -60.35 (facet 2 km along track: mostly the envelope fit's
  absolute tolerances, fixed in part 2: -59.90 / -59.83 at HEAD), extended
  declined.
  **Noise-free only**: with noise the detector (spectrum summed over the
  whole sequence, 13 dB) finds nothing at 10 dB per sweep; open for the study.
* Correction to Phase 2: noise-free, to first order, `v_eff` does not move the
  drift (0.0004 m/s; 0.06 to 0.28 m/s with an asymmetric envelope); the
  curvature moves the slope ratio by `(v_eff/v)^2` (0.956).
* Next: the diffuse halo (scatterer field), the Cramer-Rao harness, the study
  `wp5_route_one` with the SNR grid, Poole's comparator.

## WP5 Phase 3 (2026-11-25 night, part 2): prior, detector, bound

* Committed c300fdd..60365b8; on origin/master (confirmed 2026-11-27).  `docs/drift-tier.md`
  sections 6 to 9; project note `wp5-p3-part2`.  Decisions (i) to (l), Option A.
* Fix: the drift tier scales the field to a unit peak before route one's
  envelope fit (scipy's absolute tolerances stopped it early on
  physical-scale powers, about -66 dB: `t_pk` spread 66 ms at 20 dB instead
  of about 10).
* Noise (beat given, 200 seeds, straight track): 20 dB 200/200 formed, drift
  sd 1.31 m/s; 10 dB 92/200 formed, sd 6.67 m/s.  The 10 dB declines are
  route one's free-slope test, on an ideal field too (87/200); no earlier
  study ran it with noise, so the budget's 10 dB point overstates
  availability by about two (measured at one point: 5 MHz, 530 km, 2 km
  facet, +/-2.5 W).  The estimator is pinned and unchanged.  The same fix
  explains most of part 1's -60.35 (now -59.90 / -59.83); `c3_verify`'s
  fields are near unit scale and unaffected.
* Onboard prior (Option A): `onboard_prior_from_ionogram` (the tracker's
  f_N, an assumed scale height; NO_PRIOR when invalid) and
  `Pipeline.run_prior_ionogram` (the scene's own L0; additive).  Chapman orbit
  scene: f_N 1.8203 against 1.8224 MHz, drift 49.992 against 49.982 (truth
  prior); the assumed scale height moves the depth (20 km), not the drift.
  Over 20 seeds: NO_PRIOR 0/20; f_N -0.11 % (clutter off) and +2.38 %
  (clutter on, a resonance) in every seed, a systematic error, not noise.
  Fixed `effective_speed_ratio`'s bracket (108 km returned for 170).
* Detector: windowed (21 sweeps), threshold for 1e-4 per cell from the
  negative-beat half; finds the facet at 10 dB in every trial, but at 1e-4
  per cell nearly every sequence also declares a false echo (1 in 13 forms a
  false drift); 1e-7 per cell removes them at no cost at 10 dB.  Default
  kept at 1e-4 as decided; the choice is Andrew's.  Range gate from the
  trace (`range_gate_from_ionogram`, larger of the O and X columns).
* Bound: `novel/drift_crb.py` (deterministic and Rayleigh-fading Fisher
  matrices; anchors 0.42 m/s and singular, Stein's FDOA bound per Moss 2014).
  Straight scene: 0.735 m/s at 20 dB, 2.33 at 10 dB; the estimator's RMS
  error is 1.6 and 2.8 times the bound (plan exit: within 20 % of it).
* Next: the halo, the study `wp5_route_one`, Poole's comparator; Andrew to
  decide the per-cell P_fa and whether route one's slope test changes.

## WP5 Phase 3, part 3 (2026-11-26): the false-alarm rate per sequence

* Branch `claude/wp5-p3-detector-rate`.  Decisions (m), (q) and (u)
  (Dissertation `Plans\WP5_plan.md`, P3, "Plan for part 3").
* Detector: `pfa_per_sequence` 1e-2 by default, divided over the (window,
  range bin) cells of each sequence (7.5e-8 per cell on the 209-sweep scene);
  `pfa` per cell still overrides it; the report carries both.
* 200 noise-only sequences: 2 with any cell over (L = 21), no false drift
  (15 at 1e-4 per cell).  10 dB per sweep: the facet found in 200/200, 2
  false echoes, 80 drifts on the facet and 1 on a false echo; the facet's
  drifts are identical to those at 1e-4 per cell on the same seeds.  7 dB:
  47, 50, 50 of 50 found at L = 11, 21, 41.  `docs/drift-tier.md` section 10.
* Fast suite 1067 passed (about 12 minutes on this machine), ruff clean,
  smoke unchanged before and after.
* No number cited in the TV or dissertation changes; the TV sentence on why
  the rate differs from WP4's is due at P3's TV update (section 8.20).
* Next: the joint estimator (`estimator="joint"` and `"joint_fading"`,
  timebox 8 January 2027), then the power-cut experiment, the halo, Poole's
  comparator and the study `wp5_route_one`.

## WP5 Phase 3, part 3 step 2 (2026-11-26): the joint estimators

* Branch `claude/wp5-p3-joint-estimator`, from step 1.  Decisions (o), (r),
  (s), (t) and the fading-aware fit (Andrew, 2026-11-27).
  `docs/drift-tier.md` section 11.
* New `l3_signal/novel/route_one_joint.py`: a deterministic fit (`joint`) and
  a Rayleigh-fading maximum-likelihood fit with `tau_c` fitted
  (`joint_fading`), both behind the pinned free-slope test.  Tier option
  `estimator`, **default still `pinned`**; `drift_pinned_mps` kept;
  `drift_sigma_mps` and `tau_c_s` formed.
* Two things needed beyond the prototype: the fading fit's noise is floored at
  3e-3 of the peak, the `sinc^2` model's own error (told the noise is 1e-6,
  45 of 56 noise-free facets miss by over 1 m/s); and the search starts from
  six cells at each width (from the six best cells overall it missed the
  lowest likelihood in 13 to 46 % of echoes).
* Noise-free within 0.43 m/s (straight and orbit); 56/56 and the tilt bias to
  1 % on the `c3_verify` fields.
* RMS over the bound, 200 seeds, without fading (20, 15, 10 dB): pinned 1.60,
  1.79, 2.46; joint 0.96, 0.97, 0.91; fading 1.12, 1.06, 0.98.  Under fading
  (20 and 10 dB at 0.5 s; 20 and 10 dB at 2 s): pinned 5.2, 3.8, 8.8, 4.3;
  joint 6.5, 6.5, 9.5, 4.2; fading 1.08, 1.78, 1.37, 2.90, with 0.8, 5.6, 4.0,
  8.2 % outliers and 1.03 to 1.25 without them.  Signal level without fading:
  joint 1.10 and 1.11 at 20 and 10 dB.
* `joint`'s sigma is 0.05 to 0.11 of its spread under fading: not to be quoted
  there.  About 1.5 s per echo for `joint_fading`, 10 ms for `joint`.
* Fast suite 1092 passed (about 14 minutes), the two full fading grids in the
  slow suite passed, ruff clean, smoke unchanged.
* The pinned estimator is unchanged, so `wp5_baseline` stands; no number cited
  in the TV or dissertation changes.
* Default (Andrew, 2026-11-27, amending decision (t)): leave `pinned` for
  now; switch to `joint_fading`, not `joint`, when appropriate.
* For Andrew, open: whether the explained fading shortfall is accepted; and
  `tau_c_s` here is the fitted exponential time, not `docs/drift-mode.md`'s
  lag-one definition.
* Next: the power-cut experiment (n), the halo, Poole's comparator, the study
  `wp5_route_one`.

## WP5 Phase 3, part 3 step 2b (2026-11-26): the fading outliers

* Branch `claude/wp5-p3-fading-outliers`, from master c152931 (steps 1 and 2
  merged).  Andrew, 2026-11-27: keep working on the fading shortfall inside the
  8 January timebox (2B); the 3e-3 noise floor accepted; the fitted time
  renamed `tau_c_fit_s` (flag `TAU_FIT_LOWER_BOUND`), `tau_c_s` kept for the
  `docs/drift-mode.md` definition, not formed yet.
* Ambiguity check: the fading fit reports `nll_margin` and `drift_alt_mps`;
  tier option `ambiguity_margin`, **off by default**, declines the echo.
  `docs/drift-tier.md` section 12.
* Pooled over 523, 305, 719, 305 echoes (20 and 10 dB at 0.5 s; 20 and 10 dB at
  2 s), margin off: outliers 1.1, 5.6, 3.3, 6.6 %, RMS 1.16, 1.58, 1.36, 2.11
  of the bound.  Margin 2: kept 100, 91, 99, 94 %; outliers 1.1, 2.9, 3.4,
  5.6 %; RMS 1.16, 1.33, 1.35, 1.61.  No cost without fading up to margin 8.
  **No margin brings all four within 20 %.**
* A fade hiding the envelope does go with the misses at tau_c 2 s (AUC 0.78 to
  0.83, from the true gain), weakly at 0.5 s; measures formed from the data do
  not find it.  The stated sigma ranks outliers well at 20 dB (AUC 0.86, 0.87).
  Averaging the likelihood's maxima gains little.
* Decided (Andrew, 2026-11-27): the check stays off (so availability stays
  equal across the estimators, decision (s)); the outlier work stops for now;
  M3 reports the outlier fraction beside the RMS; the combined margin and sigma
  flag is left untested.
* Fast suite 1102 passed, the two slow fading grids passed, ruff clean, smoke
  unchanged.
* The default estimator stays `pinned`; no number cited in the TV or
  dissertation changes.
* Next: the power-cut experiment (n), the halo, Poole's comparator, the study
  `wp5_route_one`.

## WP5 Phase 3, part 3 steps 3 and 4 (2026-11-27): power cut, halo, Poole

* Branch `claude/wp5-p3-halo-comparator`, from master ef29d24 (PR #4 merged).
  Decisions (n) and (e); the halo as option A and Poole as option A (velocity
  only), Andrew, 2026-11-27.
* Power cut (`docs/drift-tier.md` section 13, `scripts/wp5_power_cut.py`):
  `estimate_route_one(main_lobe=...)`, default 0.1 unchanged.  0.25 forms more
  drifts only at 10 dB without fading (40 to 53 %), fewer everywhere else; 0.5
  far fewer; both pass a 4 km plate as compact.  Nothing adopted.
* Halo (section 14): plate `halo: {k, ratio, n_points, seed}`, scatterers as
  `halo:<id>` rows; K the facet over the halo's mean power at overflight.
  48 draws per case through the chain: at K 10 the noise-free drift error goes
  from 0.1 to 15-17 m/s (pinned, joint), at K 3 to 33-63; `joint_fading` is the
  worst with the facet present, except at 4 lengths.
* **Finding for Andrew: with no facet (K = 0), which should be declined, route
  one forms a drift on half the draws, wrong by about 100 m/s.**  A random
  patch sweeps at the ephemeris slope, so the free-slope test cannot reject it
  (shown without L1 or L2; pinned by a test).  This contradicts the expectation
  in `docs/decorrelation.md`; the TV's text on a random halo as an extended
  reflector should be read with it (TV not edited).
* Poole (section 15, `poole_range.velocity_series`, `scripts/wp5_poole.py`):
  pair by pair the same observable as the tier's phase steps (0.3 m/s apart
  without noise); its lobe mean is 1.3-1.7 m/s at 20 dB against 0.7-0.9 for
  `joint`.  The range half cannot be formed from a one-frequency sequence.
* Fast suite 1139 passed (about 15 minutes), ruff clean, smoke unchanged.
* No number cited in the TV or dissertation changes; `wp5_baseline` untouched
  (route one's default is unchanged).
* For Andrew: how route one should treat a diffuse or rough reflector (before
  or in the study), and which halo cases the study carries.
* Next: the study `wp5_route_one` (its run time to be put to Andrew first).

## WP5 Phase 3, rough patches: a short look (2026-11-27)

* Andrew chose option (b): a bounded, report-only look before the study.
  `scripts/wp5_rough_test.py`, `docs/drift-tier.md` section 16.  Nothing in
  route one or the tier changed.
* Thresholds set to reject 5 % of unfaded reflectors.  The joint fit's residual
  catches the patches but also 50 to 100 % of faded reflectors.  At 20 dB a
  contrast below 56 catches all patches (K = 0) and loses 5 to 22 % of faded
  reflectors; at 10 dB the power far from the peak catches 85 % and loses 16 %.
* Thresholds depend on SNR, and both rely on the halo staying on through the
  pass (option A).
* The study's halo cases: none, K = 10 and 3 at 2 lengths, and K = 0 (put to
  Andrew 2026-11-27, no objection).
* Decided (Andrew, 2026-11-27): record only.  `wp5_route_one` records contrast
  and far-from-peak power for every echo and reports availability and error
  against halo strength; the rejection rule is chosen afterwards.
* The study is not started: its run time goes to Andrew first.

## WP5 Phase 3, the study `wp5_route_one` (2026-11-27)

* Branch `claude/wp5-p3-study`, from master 53859b9 (PR #5 merged).  Andrew:
  "full study now", the approved layout with 100 seeds, no instrument speed-up.
* `src/tss/studies/wp5_route_one.py`: five blocks (`docs/drift-tier.md`
  section 17), checkpointed per job and resumable; one row per echo and
  estimator.  The tier records `far_power_over_noise`.
* The reference run goes to `data/reference/wp5_route_one`, committed
  separately.
* Halo lengths (plan decision (dd), "two halo lengths"): 2 and 4 facet lengths
  at K = 10 and 3, the patch alone at 2; 600 halo jobs.  Andrew chose 4 as the
  second length ("go 4").  Estimated run about 12 h on 14 processes.

## WP5 Phase 3, the `wp5_route_one` reference run (2026-11-27)

* `data/reference/wp5_route_one` (commit 545c00e), run `--strict` at e7c98f5:
  5517 jobs, none failed, 79950 rows, 100 seeds, 12 h 44 min on 14 processes.
  `manifest.json` shows a clean tree; it does not record the `--strict` flag.
* Noise free: untilted within 1 m/s on 56/56 (`pinned` max 0.70,
  `joint_fading` 0.41), `joint` 54/56 (max 1.05); extended plates 12/12
  declined; all 8 sheet scenes declined as extended; the 0.5 km plate reads
  +4.7 to +10.4 m/s (parameter level 0.007), cause not examined.
* RMS error over the Cramer-Rao bound, pooled over nine scenes, formed echoes
  (`pinned` / `joint` / `joint_fading`), no fading: 10 dB 2.78 / 1.07 / 1.19;
  15 dB 1.89 / 0.98 / 1.16; 20 dB 1.63 / 0.99 / 2.07; link 1.69 / 1.15 / 1.54.
  Rayleigh 0.1 s: `joint_fading` 1.08-1.12 from 10 dB; 0.5 s: 1.32-1.69;
  1.0 s: 1.68-2.20; the other two 1.8-9.2 under fading from 10 dB.
* Share of facet echoes forming a drift (same for all three), at
  5 / 10 / 15 / 20 dB / link: no fading 5 / 36 / 95 / 100 / 100 %; 0.1 s
  6 / 22 / 29 / 29 / 28 %; 0.5 s 7 / 35 / 61 / 70 / 70 %; 1.0 s
  8 / 36 / 67 / 76 / 80 %.  From 15 dB the rest are declined by the slope test;
  lower, some are also not detected.
* Link-budget drift-mode SNR per sweep: 23.8 to 35.8 dB.
* Budget points at 10 dB against TV `c3r1budget` (only 5 and 10 MHz at 500 km
  simulated): without fading the simulated RMS is 0.15 to 0.48 of the TV total.
  The TV oscillator term (8.8 and 9.1 m/s) does not appear: the chain de-chirps
  with the transmitter's own oscillator, so the range-correlation credit (open
  item 12, undecided) is in effect taken.  Median RMS ratio, threshold over goal
  oscillator, at the link SNR: 1.04 to 1.08.
* Halo, 20 dB, median error `joint`: K 10 8.8 (2 lengths) and 5.4 m/s (4);
  K 3 20.9 and 13.0; K 0 patch 123, and it forms a drift on 51 %.  Power in the
  window's ends over the noise rises with halo strength (medians clean 2.3,
  K 10 9, K 3 25, K 0 68); no rejection rule chosen.
* Orbit, prior's scale height 100-300 km: `pinned` and `joint` RMS move by at
  most 0.02 m/s at 20 dB and 0.17 m/s at 10 dB (the formed sets differ there);
  `joint_fading` at 100 km is up to 0.46 m/s worse.
* Pooled figures, medians, availability and the halo and orbit tables:
  `scripts/wp5_route_one_tables.py`, output in the reference's `analysis/`
  folder (`tables.md`; the M3 scoring table, `joint_fading` against `pinned` and
  `joint`, is `m3.csv`); per-scene figures are in the reference `summary.md`.
  Without the errors beyond three bounds `joint_fading` is 1.05-1.22 of the bound
  under fading and 1.10-1.31 without it, from 10 dB.
  The run's `--strict` launch is recorded in `docs/drift-tier.md` section 17.
* The Technical Volume is not edited.

## WP5 Phase 3, the oscillator cancellation check (2026-11-28)

* `scripts/wp5_oscillator_check.py` (393c044), output pinned in
  `data/reference/wp5_oscillator_check`; `docs/drift-tier.md` section 18.
* Theory (`4 sin^2(pi f tau) S_phi` through the tier's sensitivity) and
  simulation agree: sweep phase steps 0.995-1.007, drift RMS 0.91-1.06
  (`pinned`, `joint`).  At the INS-26 threshold the error is 0.01-0.10 m/s
  (500 km, 3-10 MHz) against 8.7-9.1 m/s from `c sigma_y / 2 mu`; with an
  independent reference the simulator gives 7.6-12.6 m/s.
* Not modelled: phase added in one path only, and a sample clock on its own
  oscillator (estimated 0.07 m/s at 5 MHz).  Proposed: require the sample clock
  from the same reference, budget the unshared phase, measure it on the bench.
* The Technical Volume is not edited; the credit goes in at the M3 TV update.

## WP5 Phase 3, the three open problems (2026-11-28)

* Branch `claude/wp5-p3-open-problems` from master c9f1720 (PR #6 merged).
  `docs/drift-tier.md` section 19; `scripts/wp5_open_problems.py`.
* The 0.5 km plate's bias and the tilt test's misses had one cause: the drift
  tier's gate held one beat while the echo's beat walked with range and Doppler.
  `DriftProcessing(gate="follow")` is now the default (Andrew, 2026-11-28,
  "change the default if tests pass", as relayed): an accepted echo is formed
  again at each sweep's predicted beat; the compact-facet decision stays the
  first pass's.  A first version re-decided and halved the orbit scenes' drifts at
  10 dB (83e31da, corrected in 3d093bd).  The curvature factor diverged near a
  prior's reflection level on one orbit echo; bounded at 5 in a964580 and the
  orbit block rerun.
* Noise free: untilted 56/56 within 0.06 m/s, tilt within 1 % on 32/32 for all
  three estimators, so the proposed "1 % or 1 m/s" restatement is not needed; the
  test is unchanged.
* Reruns (`data/reference/wp5_gate_follow`, `--strict`; orbit at a964580, the
  rest at 3d093bd): same decisions on all 38325 rows; `joint_fading` without fading 1.16 / 1.07 / 2.00 /
  1.41 of the bound at 10 / 15 / 20 dB / link (was 1.19 / 1.16 / 2.07 / 1.54); at
  0.5 s about unchanged.  Not rerun: 0.1 and 1 s fading, oscillator, halo.
* `wp5_baseline` (parameter level) unchanged; no Technical Volume table or figure
  draws on the drift tier yet.  The M3 package should use the following gate.
* Sheets: all 8 declined by the slope test, and truly extended along track.
  Nothing changed.  Waiting on Andrew: A, record as a limit for M3 and leave the
  method to P4 (recommended); B, a field-aligned branch now.

## WP5 Phase 3, the whole study with the following gate (2026-11-29)

* PR #7 merged.  Branch `claude/wp5-p3-remaining-blocks`.
  `data/reference/wp5_route_one_follow` (`--strict`, 16d2572): 5517 jobs, none
  failed, 12 h 32 min.  **Cite this set** for the drift tier as it now is;
  `wp5_route_one` is the fixed gate, `wp5_gate_follow` the partial reruns it
  repeats exactly.  `docs/drift-tier.md` section 20.
* `joint_fading` within 1.2 of the bound on RMS: no fading at 10 and 15 dB, and
  0.1 s at all levels; not at 0.5 or 1 s, nor without fading at 20 dB (2.00) and
  the link SNR (1.41).
* Halo: slightly worse with the following gate at K = 10.  `joint` runs away more
  often at the link and 5 dB.  Oscillator check unchanged
  (`data/reference/wp5_oscillator_check_follow`).
* Open for Andrew: the M3 reading of these numbers; sheets A or B (section 19).
* The Technical Volume is not edited.

## WP5 M3 package, step one: the budget's oscillator credit (2026-11-29)

* Branch `claude/wp5-m3-budget-credit` from master 2d46df3.
* `route_one` keeps `oscillator_mps` and `total_mps` (TV `c3r1budget`, no
  cancellation) and adds `oscillator_shared_mps` and `total_shared_mps`
  (decision (gg)): the largest simulated shared-reference residual at each
  frequency, read from `wp5_oscillator_check_follow/drift.csv` (0.031, 0.057 and
  0.101 m/s at 3, 5 and 10 MHz) and listed in the manifest's inputs.  It assumes
  one reference for the sample clock and both chains (Rev H item, decision (hh)).
* Reference run `data/reference/route_one_credit` (`--strict`, bd1c929): the TV
  totals reproduce; shared totals 5.1-7.0 m/s without fading, 11.5-32.1 m/s at
  0.5 s.
* Figures `c3_m3` and `c3_halo` (`tss figure <name>`, PDF and PNG), from
  `wp5_route_one_follow/analysis`, and `c3_budget` (totals and terms, old and
  shared), from `route_one_credit`; not yet copied to the Dissertation.
* The Technical Volume is not edited.

## WP5 M3 package: the oscillator credit propagated (2026-11-29)

* Branch `claude/wp5-m3-credit-propagate` from master 55c30b0 (PR #9 merged).
  Everything that took route one's total now takes `total_shared_mps`; it
  assumes one reference for the sample clock and both chains (decision (hh)).
* `route_one_tilt_map` (TV `c3tiltallow`): residual interpolated between 3, 5 and
  10 MHz, scaled by f/10 above.  `aoa_options` (TV `c3aoa`, `c3baseline`,
  `c3aoaopts`): the rest of the budget is 6.97 m/s, baseline angles derived, and
  the graded table is now written by the study (`aoa_graded.csv`); the printed
  one was computed by hand and comes back to 2 m/s at the former 12 m/s.
* New study `route_one_multifreq` (TV `c3multifreq`), 7.0 and 32.1 m/s; with 12
  and 30 it gives the former table.
* Route two's tilt pass mark 0.29 to 0.32 deg (TV `c3network`).  Its rate error
  amplitude, 5 m/s at 1000 km, is unchanged.
* Campaign pins, the `wp5_route_one` summary and
  `scripts/wp5_route_one_tables.py` compare against the shared totals.  The
  committed analyses are made again with `--budget` set to `wp5_baseline`;
  `wp5_route_one_follow` is untouched and stays the cited M3 set.
* Not changed: the line-of-sight-rate accuracy in `docs/drift-mode.md` (screen
  part A, oscillator with no cancellation).  The Technical Volume and its
  figures are not edited.
* Reference runs, `--strict` at 414cec8, in `data/reference/`:
  `route_one_tilt_map_credit`, `aoa_options_credit`, `route_one_multifreq`,
  `route_two_network_credit` and `wp5_campaign_credit` (reproduced).
  `wp5_route_one` was not rerun (hours; only its summary table changed).
  Fast suite 1215 passed; the slow tests of `route_one` and `wp5_route_one`
  pass.
* Figure `c3_multifreq` (drift error against density enhancement), from
  `route_one_multifreq`.
* `c3_budget` and `c3_m3` redrawn for the page (6.0 in, lettering 8 pt or more),
  the budget's legend naming the independent and the shared reference; the goal
  label of `c3_multifreq` moved off the curves.

## Requirements Rev H (2026-11-29)

* Branch `claude/rev-h-requirements` from master f913ed8, with the Dissertation
  branch of the same name (`TSS_Science_Requirements_RevH.docx`,
  `TSS_SRM_RevH.xlsx`).  Decision (hh), approved by Andrew item by item.
* INS-33, sample clock coherence, and INS-34, one-path phase (1 m/s threshold,
  0.1 m/s goal on the drift-mode velocity; tolerances from
  `wp5_oscillator_check_follow/tolerance.csv`), are added under `not_scored`,
  category analysis.  L2 shares one reference and adds no phase to one path,
  so neither can be scored in simulation yet.
* INS-26 keeps 5.8e-8 and 3.2e-9.  Its notes state the shared-reference
  cancellation, and Open Item 12 is closed for the drift mode.  The Doppler
  mode was not simulated.  No threshold, goal or sense changes, so no result
  is rescored.
* `srm_catalog.yaml` regenerated from Rev H (78 requirements; added INS-33 and
  INS-34; text changed INS-26).  `requirements.yaml` is revision H.  The
  catalogue test, `import_srm.py`, `tss.requirements` and CLAUDE.md name Rev H.
* `docs/requirements-traceability.md`: the schema example's revision, the
  stale INS-15, INS-23 and INS-26 values and the Rev E wording corrected.
* Rev G moves to the Dissertation's `Archive\` once Rev H is merged, and then
  only Rev H is on disk for the catalogue test.

## WP5 P4 group A (2026-11-30 to 2026-12-01)

* Branch `claude/project-thread-wguu9h`.  Plan: Dissertation `Plans\WP5_P4_plan.md`.
  Andrew's schedule: group A by Christmas, G2 review 28 December to 2 January,
  group B and the rest in January, WP5 wrapped by the end of January.
* A1, study `wp5_tilt_map`, reference `data/reference/wp5_tilt_map` (`--strict`,
  609d94d, 7,700 jobs, 0 failed, 7.5 h on 18 processes of Andrew's PC).  Results
  in `docs/drift-tier.md` section 21.  TV `tab:c3tiltallow` and `fig:c3tiltallow`
  now come from it (`TechnicalVolume\figures\data\wp5_tilt_map_allowance.csv`).
  The 0.2 rows of the TV table were simulated at 0.25.  The open A1 items were
  closed on 1 and 2 December: the two planned tests (`tests/unit/test_wp5_tilt_map.py`);
  the independent-reference arm (section 21: derived from `wp5_oscillator_check`, it
  moves the goal allowance by under 0.03 degrees and costs availability, not a new run);
  the orbit spot checks (study `wp5_tilt_orbit`, section 23, `data/reference/wp5_tilt_orbit`,
  2221802: the orbit reads 0.89 to 0.93 of the straight-track bias law at 1 degree); the 10 MHz
  tilt of 3 degrees (explained, `scripts/wp5_nyquist_check.py`,
  `data/reference/wp5_nyquist_check`: the map's Nyquist tilt is a bound, the tier reads up to a
  facet Doppler of 21 Hz; `joint_fading` hops a 45 Hz branch in 18 of 50 draws at 20 MHz,
  `mu_f` 0.8, 1 degree, cause not examined); the 36 % outliers of `joint_fading` without fading
  at 3 MHz, `mu_f` 0.8 (section 21: a tight bound, an unneeded decorrelation fit, two gross errors
  in 100).
* A2, study `wp5_cross_track`, reference `data/reference/wp5_cross_track`
  (f34edbd, 1,530 jobs, 0 failed).  Section 22.  TV `sec:c3cross`.
* A3, study `wp5_wideband` and `doppler_scale_phase` in `l1_propagation/doppler.py`,
  reference `data/reference/wp5_wideband` (56b4187).  `docs/drift-mode.md`
  section 10.  TV `tab:c3methods` (GRFT "evaluated, not required") and risk 4.
* A4, `docs/field-alignment.md`: no source for the rotation about B of kilometre
  facets; 10 to 50 degrees for equatorial bubbles; the choice of scenarios for B3
  is Andrew's at G2.  Candidate entries in the Dissertation
  `bib_candidates\field_alignment_2026-11-30.bib`, not yet in `PropBib.bib`.
* Run lessons: set one BLAS thread per worker (the study does); the cloud
  container restarts when idle and kills background jobs, so long runs belong on
  Andrew's PC.
* WP6 D9 (2026-12-01): the `wp4_m2_isis1`, `wp4_m2_chapman_on` and `wp4_m2_chapman_off`
  references were regenerated from clean master cc6b521 (`--strict`, 17 workers;
  ISIS-1 4.17 h, 7,790 records, 0 failed), branch `claude/wp6-d9-m2-references`.
  Every row equals the 2026-11-11 regression at 02888b3, so they now reproduce
  from master; the gate still passes.  What moved against 847f4c5 is in
  `docs/m2.md` and the commit body; the Technical Volume numbers it names
  (`tab:m2` and the text after it, the labelling error of the architecture
  chapter) are not yet updated.
* Next: G2 package, then group B (B1 fading levels, B2 sequences, B3 sheets).

## WP6 Phase 1a: propagated uncertainty, first cut (2026-12-01)

* Plan: Dissertation `Plans\WP6_P1_plan.md` (P1a) and `Plans\WP5P6_WP6_interface.md`
  (items I1 to I8).  Branches: `claude/wp6-p1a-interface` (step 1, one commit,
  the interface alone, so that WP5 group B can start from it) and `claude/wp6-p1a`
  (the rest, on top of it).
* Step 1: `DensityProfile.alt_cov_m2` (n x n, m^2, random part only, `None` when
  `no_trace`), with a form checker in `tests/contract/test_tier_contracts.py`.
* `l1_propagation.lamination.lamination_jacobian`: dt/dR', dt/df0 and
  dt/d(gyrofrequency scale); exact field-free, central differences or the frozen-field
  matrix for the magnetoionic form.
* `l4_retrieval/error_budget.py` (docstring corrected; the frequency term of
  the stub is dropped, the soundings being exact): `range_covariance_m2`,
  `propagate_covariance`, `height_covariance_m2`, `covariance_terms` (I7),
  `starting_value_sigma_hz`, `density_sigma_m3`, `height_at_plasma_frequency_m`
  and the covariance form (I6), `with_uncertainty` (fills `alt_cov_m2`,
  `alt_sigma_m`, `ne_sigma`, the geometry tags of I8).  `bias_budget_m` stays a
  stub (Phase 1b).  Switch: `uncertainty.enabled` in the campaign, off by
  default and absent from the manifest when off; the smoke campaign and the
  34-run ISIS-1 smoke are identical to before, with the switch on or off.
* Study `wp6_uncertainty` (L4 level, 19 s), reference
  `data/reference/wp6_sigma_first_look` (`--strict`, 5b5b98c).  `docs/error-budget.md`
  has the tables.  Findings: the range term is 30 to 60 m (0.10 to 0.20 of the
  range sigma) and the linear propagation matches the Monte Carlo; the starting
  value dominates on four of six Chapman profiles, because an error `delta f0/f0`
  moves a level by about the e-fold height of the plasma frequency times it
  (1.5 km per 0.5 % on the 300 km-e-fold exponential topside).  Route two's 100 m
  holds if `f0` is good to about 0.5 % (median 114 m over the Chapman levels, 69 %
  within a factor of two of 100 m); the tracker's trace-floor rule only bounds it
  to half a step, which gives 189 m (uniform) to 323 m (one sigma), and
  high_night 1.7 to 2.9 km.  Linear against Monte Carlo: within 10 % for the
  range term and for a 0.5 % start (except the top six levels of eq_evening_max,
  11 % low); not for a half-step sigma, where the bounded start is nonlinear
  and the Gaussian is truncated.
* Next (Phase 1b): the range-sigma calibration (D2), the bias table, the
  full-chain Monte Carlo, SCI-18 scored; the starting-value error first, with
  the independence of `f0` between two passes; `wp6_campaign` as P0-lite.

## WP5 P4 group B (2026-12-01 to 2026-12-02)

* Branches `claude/wp5-p4-b1`, `-b2`, `-b3`, one pull request per step, stacked (B2 on B1, B3 on B2: B2 and B3
  reuse B1's shared receive step in `wp5_route_one`).  Base: PR 17 (`claude/wp6-p1a-interface`, master cc6b521
  plus `DensityProfile.alt_cov_m2`).  G2 closed 1 December: D1 A, D2 A, D3 C, D4 A, D5 A.  Runs are slow on
  Andrew's PC: about three times the CPU-time estimates per job with 20 processes (as A1), and a halo draw costs 110 s
  of L2 per fading time and level.
* B1, study `wp5_halo_fading`, reference `data/reference/wp5_halo_fading` (`--strict` at cf0c6a7, 400 jobs, 0 failed,
  7 h 47 min on 14 processes).  Results in `docs/drift-tier.md` section 24.  New, all off by default: `l1/facet` halo
  option `follow`; `DriftProcessing(rough_patch=RoughPatchRule(...))` and the flag `ROUGH_PATCH_SUSPECT`, with
  the thresholds `drift.ROUGH_PATCH_RULE` (0.0383 of the peak away from it, 0.0276 at the window ends, set on the true
  reflector's first 50 seeds).  The flag catches 86 % of the constant-halo drifts more than 50 m/s wrong at a 2 %
  false-flag rate on held-out seeds; a halo that follows the pass is not caught and does little harm; the patch alone
  with the facet's power is the blind spot.  A test reruns one `wp5_route_one_follow` job and reproduces its rows to
  1e-6.  Figure `c3_roughpatch`.  The TV's halo paragraph of `sec:c3m3` is updated on the Dissertation branch
  `claude/wp5-p4-group-b`.
* B2, study `wp5_multifreq`, reference `data/reference/wp5_multifreq` (`--strict` at 1a25a42, 212 jobs, 0 failed;
  the first layout, seven fading modes and 60 seeds, took about 40 minutes per noise job and was cut to fading none,
  0.5 s independent and 0.5 s shared over 30 seeds).  Results in `docs/drift-mode.md` section 10a.  Three
  drift-mode bands at 15 Hz in one facet's reflection band, a joint fit of the drift and the tilt term
  (`l3_signal/novel/multifreq_lever.py`).  Noise free the 1 m/s and 0.01 degree exit is met for the 4 MHz facets and
  missed for weak facets at 2.5 MHz (the plate model cannot take the TV's 1.02 f_Nf, so the lowest band is 1.034).
  With noise the lever's factors hold (1.9 to 4.0 measured against 1.8 to 3.5 predicted, no fading, link SNR), and
  availability is the limit under fading.  Derived table `analysis/lever_factors.csv`
  (`scripts/wp5_multifreq_tables.py`), figure `c3_multifreq_signal`.  TV `tab:c3multifreq` is updated on the
  Dissertation branch.
* B3, study `wp5_sheet`, reference `data/reference/wp5_sheet` (`--strict` at 60dad66, 367 jobs, 0 failed; one crash in
  the first sitting, an empty Doppler history in the estimator, fixed and restarted).  Results in `docs/drift-tier.md`
  section 25.  New, off by default: `DriftProcessing(sheet_branch=SheetBranch(...))` (`l3_signal/novel/sheet_branch.py`),
  which accepts an echo declined as extended when its slope ratio is `sin^2(psi) + cos^2(psi) h/(h+R_c)` and reads it
  with the field-aligned estimator.  Noise free it reproduces the closed forms (rotation given 2 m/s to 10 degrees of
  heading; rotation assumed zero the closed form); no false accepts (0 of 1512: 12 plates, halo draws); it needs about 20
  dB per sweep and the sheet's link SNR is about 0 dB; a dip error of the field model costs 125 m/s per degree, a
  heading error 10.6 m/s per degree.  `phi_max` on the meridian 15.8 degrees (dip 10, goal), the heading window is a
  degree or two for `phi` of 10 degrees, and 11 % to 27 % of a reference orbit is inside it for `phi` of 5 degrees.
  The plasma sheets are not accepted (their slope is 0.05 and 0.10, the closed form is free space).  Derived tables
  `analysis/` (`scripts/wp5_sheet_tables.py`), figure `c3_sheet_branch`.  TV `tab:c3sheet` and a new subsection of 8.10
  are on the Dissertation branch.

## WP6 Phase 1b: calibration, biases, SCI-18, Monte Carlo (2026-12-02)

* Plan: Dissertation `Plans\WP6_P1_plan.md` (P1b), approved by Andrew 2026-12-02 ("Begin P1b").
  Branches, stacked, one pull request each: `claude/wp6-p1b-harness`, `-calibration`, `-f0`, `-bias` (steps 4
  and 5), `-mc`, `-docs`.  The TV is on the Dissertation branch `claude/wp6-p1b-tv`.  Full results:
  `docs/error-budget.md` (Phase 1b section).  The uncertainty switch stays off by default; M2 does not move.
* Step 1, harness `wp6_campaign`, `data/reference/wp6_baseline` (e084036, 860 runs, 15.9 min on 17 workers).
* Step 2, `wp6_sigma_calibration`, `data/reference/wp6_sigma_calibration` (af8624a): the tracker's sigma is 7.6
  times too small (robust), the trace reads 3.8 km short (median), scales by quality group and SNR band, lag-1
  correlation 0.47 (a band in the range covariance).  Installed as `config/uncertainty/range_sigma.yaml`.
* Step 3, `wp6_f0`, `data/reference/wp6_f0` (3a445fb): the onboard start is within half a step in 80 % of runs;
  the errors of two passes are independent (r 0.09 and 0.11); quadrature over the bounded start replaces the
  derivative (`f0_method`).  The calibrated range term now dominates sigma_z.
* Step 4, `wp6_bias`, `data/reference/wp6_bias` (ea875c1): the bias budget (`bias_budget_m`, seven terms,
  `alt_sigma_total_m`), `config/uncertainty/bias.yaml` (leading-edge share 0.46, lamina law 964 m).  The TV's
  steady +4.5 km (`tab:fieldinversion`, 105c016, 17 Oct, before the tracker) is not steady now: +1.0 to +5.0 km by
  latitude.  Strict rerun `data/reference/field_inversion_current` (3cde110).  Noise-free pairs: the difference of
  heights is 1.7 km rms with the tracker's start, 62 m with the true start.
* Step 5, SCI-18 scored (`sigma_coverage_metrics`, `requirements.yaml` band 0.60 to 0.76, the criterion proposed
  for G1), `wp6_coverage`, `data/reference/wp6_coverage` (3cde110): 0.73 on Chapman clutter off (in band), 0.43
  clutter on, 0.38 and 0.39 on ISIS-1 (below).  Heavy tails: within 2 sigma 0.73 to 0.75 on ISIS-1.
* Step 6, `wp6_mc`, `data/reference/wp6_mc` (8ee5f52, 1,200 runs, 17.8 min): the noise spread is 0.81 to 1.27 of
  the calibrated range term in eight of twelve cells, but most of the error repeats in every seed; the lag-1 band
  raises sigma_z by 45 to 47 %, so the independent-error table was optimistic.  Route two at the calibrated range
  sigma with the band: sigma_z 490 m (true f0) to 552 m (tracker's start), sigma_w 2.6 to 2.95 m/s at 4.4 min,
  against 0.54 m/s for the trade study's 100 m.
* Fixes on the way: the bias budget's range terms had the wrong sign (5f2e320); a seed literal in a docstring
  (78c0d8a); the SCI-18 metric had entered the L2 evidence list and failed `test_leakage_scoring` (2ddcbc1,
  75e8174).
* For Andrew: G1 (the SCI-18 criterion: a 1 sigma band fails on ISIS-1; a 2 sigma requirement or a statement of
  the tail are the alternatives); the SRM and Rev H verification columns for SCI-18 once G1 decides (not edited);
  route two's 100 m (decided 3 December 2026: the starting-frequency error is bounded and
  reported for mission designers, since an in-situ f_N probe probably needs more than 6U; a better onboard f_N is a
  tracker item, recommendations pending).
* Next: G1; WP6 P2 (depletion crossings) and P3 (the field term).

## Tracker fixes 1 and 2: range bias and start frequency (2026-12-02 to 2026-12-03)

* Approved by Andrew 3 December 2026 ("implement 1 and 2 and see where that gets us").  Branch
  `claude/tracker-edge-and-start` (7a2cb37 the tracker, f8bcf56 the studies take other tables).  Full write-up:
  `docs/tracker.md`, last section; error budget: `docs/error-budget.md`, last section.  Both are options in
  `TrackerSettings` and **off by default**: every pinned result stands, and the defaults reproduce `wp6_baseline`.
* Fix 1 (`edge_policy: centroid`, `dispersion_correction: true`): the sample is read at the echo's centroid, not
  its leading edge (0.94 cell short on a point echo), and corrected for the echo lag (the echo heard at a dwell's
  centre left 2R/c earlier, at a lower frequency) and, for edge policies, the smear, from the trace slope, the
  sweep rate, the dwell and the rate the search chose.  Range residual -3.81 km to -0.07 km (clean -3.62 to
  -0.09 km), robust sigma 3.76 to 1.30 km.
* Fix 2 (`f0_check: true`, 12 steps, 0.65-step offset): a start at or above the lowest O sample becomes that
  sample less 0.65 step (its median offset); a resonance or trace-start f_N more than 12 steps under it is
  replaced by the trace floor.  The two gross wrong starts (-64, -157 steps) are caught; late starts cannot be.
  Start rms 6.0 to 1.65 steps, within half a step 0.80 to 0.87.  One regression: chapman:high_night:4:off, whose
  lowest O sample was already right, goes to -0.76 steps (SCI-07 0.98 to 5.0 km).
* Strict runs at f8bcf56, references `data/reference/trk_*` (13 folders): harness per fix and both, calibration,
  f0, bias, SCI-18 coverage and Monte Carlo with both, and M2 with both.
* M2 with both (ISIS-1 span, at threshold or better): SCI-05 81.8 to 84.2 %, SCI-07 87.3 to 90.7 % clutter off;
  84.6 to 85.6 % and 89.3 to 90.2 % on; medians 0.049 to 0.032 and 7.1 to 4.4 km (off).  Chapman: all 60 runs
  at goal, SCI-07 medians 2.26 to 1.77 km (off) and 2.65 to 1.37 km (on).  The f_N < 1.5 MHz failures stay.
* WP6 with both: scale 7.6 to 2.5, lag-1 0.47 to 0.12 (no band), outliers beyond 3 sigma up (tails unchanged);
  SCI-18 Chapman 0.84 / 0.63, ISIS-1 0.59 / 0.44; Monte Carlo wrong-start cells 12.75 and 7.49 to 1.33 and
  2.63, but the calibrated sigma now under the seed spread by 1.3 to 2.9; route two sigma_z 75 m (true f0) to
  192 m (tracker's bound), sigma_w at 4.4 min 0.40 to 1.03 m/s, optimistic by about 2.
* Decided 2026-12-05: on by default (next section).  Was for Andrew: whether to turn the fixes on by default (it moves the M2 and WP6 numbers and the TV); if so, the
  calibration and bias tables in `config/uncertainty/` are reinstalled from `trk_both_*`.  TV numbers that would
  change: `tab:fieldinversion` and the WP6 Phase 1b numbers (3.8 km short, 7.6 scale, lag-1 0.47, leading-edge
  share 0.46, SCI-18 0.73 / 0.43 / 0.38 / 0.39, route two 490 to 552 m and 2.6 to 2.95 m/s) and the M2 tables.
  Each fix alone was run on the 860-run development sample, not the full M2.
* Next: Andrew's decision on the default; the calibrated sigma against the seed spread; the f_N < 1.5 MHz
  failures (steep starts and ledges, follow-on item).

## Tracker fixes on by default (2026-12-05)

* Andrew, 5 December 2026: "Yes, turn the fixes on by default and make the updates."  Branch
  `claude/tracker-fixes-default-on`; the TV on the Dissertation branch `claude/tv-tracker-fixes`.
* `TrackerSettings()` is now `edge_policy="centroid"`, `dispersion_correction=True`, `f0_check=True` (8d00df5).
  `preset="legacy"` gives back the P4 reading and refuses a conflicting field; a slow test reproduces one pinned
  chain run each way (`wp6_baseline` with the legacy preset, `trk_both_campaign` with the defaults).  The studies
  default to the new references (`wp6_sigma_calibration`, `wp6_f0`, `wp6_bias` read `trk_both_campaign`;
  `wp6_campaign` compares against `trk_m2`, option `m2_reference`).
* Checks, no long rerun needed: a smoke of 10 runs identical to the both-fixes smoke; a strict reduced harness
  (`trk_default_check_campaign`, 8a5dee0, 60 runs) equal to `trk_both_campaign` row for row.
* Tables reinstalled (8a5dee0) from strict reruns on `data/reference/trk_both_campaign`: `range_sigma.yaml` from
  `trk_sigma_calibration` (scale 2.55, clean 1.15, rho 0: the lag-1 correlation 0.12 is under 0.3, so the range
  covariance is diagonal; `error_budget` handles rho 0), `bias.yaml` from `trk_bias` (leading-edge share 0,
  lamina 964 m).
* New strict references at 8a5dee0: `trk_field_inversion` (TV `tab:fieldinversion`: magnetoionic whole chain
  1.4 to 4.0 km rms, field-free 2.8 to 25.3 km) and `trk_f0` (the starting value at the installed calibration:
  sigma_z 83 m at 0.1 % and 140 m at 0.5 % with the range sigma of 502 m, against 347 and 370 m at 2,241 m).
* `data/reference/README.md` names the current references (`trk_*`) and the superseded ones, kept in place:
  `wp4_m2_*`, `wp6_baseline`, `wp6_sigma_calibration`, `wp6_f0`, `wp6_bias`, `wp6_coverage`, `wp6_mc`,
  `field_inversion_current`.
* The regression stays and is stated: chapman:high_night:4:off, SCI-07 0.98 to 5.0 km (still at goal).  Not
  fixed: steep starts and ledges (the f_N < 1.5 MHz failures), the cusp and track-only samples (3.8 and 19.7 km
  short), late starts.
* TV numbers moved (Dissertation `claude/tv-tracker-fixes`): `tab:m2` and its text, the labelling error,
  `tab:fieldinversion`, the Phase 1b material of `tv_uncertainty.tex` (new subsection `sec:trackerfixes`;
  `tab:wp6calib`, `tab:wp6cover`, `tab:wp6mc`, `tab:wp6routetwo`), the route-two cells of `tv_c3.tex`.
* Open: the 12-step threshold's "good starts within 9.6 steps" is from an analysis of the strict `wp6_baseline`
  data for pull request 29, not a registered study; the calibrated sigma is low by about 2 against the Monte
  Carlo; G1.
* Next: G1; WP6 P2 and P3; the steep starts and ledges (follow-on).

## The start-check threshold study and the SCI-18 decision (2026-12-05)

* Andrew, 5 December 2026 (UTC; his evening of 4 December): "Lets keep it as a statement of the tails", then
  "Yes, do both.  and plan and execute the wp6_fo_threshold study now."  Branch `claude/wp6-f0-threshold`; the TV
  on the Dissertation branch `claude/tv-sci18-tails`.
* G1 decided: SCI-18 is a statement of the tails.  The criterion is that an uncertainty is delivered for every
  point and the coverage is stated with its tails; no band, no pass or fail on the coverage, the 0.60 to 0.76
  band withdrawn.  `requirements.yaml` scores SCI-18 as `bool` on `sigma_delivered_for_every_point`; L5 carries
  `height_coverage_1sigma`, `height_coverage_2sigma`, `height_beyond_3sigma` and
  `height_outside_1sigma_high_share` in the errors, unscored.  `wp6_coverage` reports the tails in place of the
  band column (`tails_from_histogram` reads them from a pinned z-score histogram; no rerun).  With the defaults
  (`trk_both_coverage`): within 1 / 2 sigma, beyond 3, too high of those outside 1: Chapman off 0.84 / 0.98,
  1.1 %, 0.64; Chapman on 0.63 / 0.93, 1.1 %, 0.86; ISIS-1 off 0.59 / 0.80, 12.2 %, 0.86; ISIS-1 on 0.44 /
  0.72, 16.1 %, 0.73.  No threshold change and no SRM import change; the Rev H document and the SRM are not
  edited, and the SCI-18 verification wording for them is drafted in the Dissertation repo
  (`Plans/SCI18_verification_wording.md`).
* New study `wp6_f0_threshold` (b7c3e8a), strict reference `trk_f0_threshold` (run at 1005bbf, identical to the first run at b7c3e8a), from the pinned
  outputs (`wp6_baseline`; `trk_fix1_campaign` and `trk_both_campaign` as checks), no chain run.  (a) Of 393
  checked starts 382 good, 2 gross, 9 late; largest good gap 9.62 steps, gross gaps 17.83 and 19.95, the
  numbers the TV quotes; the window is 9.62 to 17.83, so "any value from 8 to 15" was wrong below 9.62 (one good
  ISIS-1 start refused) and the docs now say 9.7 to 17.8.  (b) Split sample: fitted on ISIS-1 (13.7) nothing is
  lost on Chapman; Chapman has no gross start, so fitted on it alone (2.5) it refuses 6 of 337 good ISIS-1
  starts; at 12 nothing is lost either way.  The threshold rests on two ISIS-1 gross cases.  (c) SCI-05 and
  SCI-07 medians do not move from 9.62 to 15 steps (bounded below that).  (d) The 0.65 offset is the median over
  136 fallback runs (0.647, quartiles 0.35 to 0.91), 135 of them ISIS-1; 0.5 would give 70 % within half a step
  against 68 %.  (e) The regression: the lowest O sample is 0.09 step under the truth at 138 km, the offset takes
  it to -0.74 step (the TV's -0.76 uses the step at f0); no near-range rule helps it.  Verdict: 12 stands.
* Open: a gross start on Chapman to test the threshold away from ISIS-1; the offset from Chapman fallbacks; the
  calibrated sigma low by about 2 against the Monte Carlo; the ISIS-1 tails.
* Next: WP6 P2 and P3; the steep starts and ledges (follow-on).

## Rev H edited in place for SCI-18 and SW-01 (2026-12-04)

* Andrew, 5 December 2026 04:28 UTC (4 December in Utah): "make an edit of Rev H for that small of a change.
  your scoring of SCI-18 is fine."  Branch `claude/sci18-revh-edit` here and in the Dissertation repo.
* `TSS_Science_Requirements_RevH.docx` and `TSS_SRM_RevH.xlsx` edited in place, keeping the Rev name, through
  their XML (python-docx and openpyxl are not in the environment, and nothing was installed).  Changed: the
  SCI-18 verification (section 6.5; `Measurement Reqs!F22`), SW-01 (section 6.4; `Software (tss-sim)!C5`: the
  coverage with its tails, reported and not scored, and a dated status line), one row of the revision history,
  and the SRM's revision notes (`SRM!A2`, `Read Me!B5`).  Every other paragraph, cell and zip entry compared
  identical; both files open in Word and Excel.
* `srm_catalog.yaml` regenerated with `scripts/import_srm.py` (text changed: SCI-18, SW-01).  The SCI-18 entry of
  `requirements.yaml` cites the amended verification; `docs/error-budget.md`, `docs/verification.md` and
  `docs/requirements-traceability.md` (new "Amendments made in place") say the same.  No threshold, goal or
  sense changes, so no result is rescored.

## WP6 Phase 2: coverage to the peak, NmF2 and hmF2 (2026-12-06, done; decisions open)

* Andrew, 6 December 2026 (decisions D3 = B, relayed by the project session).  Branch `claude/wp6-p2-peak`.  The
  completion is in L4 (`src/tss/l4_retrieval/peak.py`); the tracker, the M2 numbers and every `trk_*` reference are
  untouched.  Full write-up: `docs/error-budget.md`, last section.
* Built: `complete_to_peak(profile, ionogram, *, model="chapman", fo_source="cusp")` and `attach_peak`;
  `PeakEstimate` (NmF2, hmF2, topside scale height Hp, each with a sigma).  Alpha-Chapman with a free scale height,
  the parabolic layer fitted as well and the difference added to the sigma, foF2 from the tracker's cusp fit as a
  Gaussian prior (ground echo as cross-check and fallback; disagreement over 5 % flagged), the gap reported in km
  and scale heights and never withheld.  `Pipeline(peak=...)`, off by default and absent from the manifest when
  off.  L5: `coverage_gap_m`, `nmf2_error_fractional`, `hmf2_error_m` (carried in the errors, not scored), SCI-01
  scored as a bool capability (`peak_estimate_delivered`) and listed under WP6, SCI-07 gains WP6.  The completed
  segment is masked (`flags["model_derived"]`) and removed by `measured_part` before any span score.  Study
  `wp6_peak` (`wp6_campaign` collects the peak columns when `peak` is set; default behaviour unchanged).
* Tests: `test_peak.py` (exact alpha-Chapman profile and the exact field-free Chapman trace through the
  lamination code recover NmF2 to 1e-3 and hmF2 to 0.1 km), `test_l5_peak_metrics.py`, `test_wp6_peak.py`,
  `test_peak_pipeline.py`.
* Strict runs, approved by Andrew 6 December 2026 ("Yes to all"): `data/reference/wp6_peak_chapman` (30 runs,
  4b7f6d8) and `data/reference/wp6_peak_isis1` (430 runs: the same 30 and the 400-record ISIS-1 sample, 13.5 min on 18
  workers).  **Exit criterion met** on the six Chapman profiles, clutter on: hmF2 median 4.8 km (target 20), NmF2 1.0 %
  (target 15); without mid_night_min 3.4 km and 0.8 %; mid_night_min (gap 50 km) 5.3 km and 1.2 %.  The equatorial
  evening profile fails on all five seeds (hmF2 -97 km, NmF2 +17 %: spread-F clutter puts the top of the O trace above
  foF2); three single runs are far out too.  The errors do not grow with the gap; the large ones have a gap of zero
  (trace at fault).  Figure `wp6_peak_errors` (`tss figure wp6_peak_errors`).
* foF2: the 30 runs do not support a cusp rms floor (1, 5 and 24 runs by band), so none is set (`cusp_rms_max_m`
  None).  The ground foF2 would give 3.0 km and 0.5 % medians against 4.8 km and 1.0 % with the cusp; left to Andrew.
  Model-spread weight 1 kept (hmF2 within 1 sigma 0.80; 0.33 at weight 0); the sigma is 110 to 190 km at night.
* ISIS-1 (400 records): hmF2 57 km median (q90 205), NmF2 18.6 %, hmF2 within 1 sigma 0.41, against the scene's Chapman
  cap, whose peak is IRI's but pinned 30 km under the lowest scaled point in 363 of 400 runs; the archive carries no
  scaled F2 parameter (README of `crc_ne_profile_ascii`: ln(NmF2) and hmF2 are IRI values; the SPDF page's "manually
  scaled" does not hold for the peak).  Worst: f_N at the spacecraft of 4 MHz and over (166 km, 46 %; fit at a
  bound in 47 %, flagged by `poor_fit`) and low-latitude day at high solar activity (129 km).  No exit target on
  ISIS-1; the figures measure agreement with a construction.  A real test needs a scaled peak (TOPIST, or the F2
  cusp traced on the CDF ionograms): new work.
* For Andrew: (1) SW-01's status line in Rev H listed NmF2 and hmF2 as not implemented; **done 2026-12-07**
  (section "Rev H edited in place for the SW-01 status" below).  (2) No threshold added; SCI-05's 15 % and SCI-07's 20 km are Phase 2
  exit targets only.  (3) Cusp-first or ground-first foF2, and the spread weight, are his to decide.  (4) The
  Technical Volume (section 5.2.2 note, section 7.2 "To the peak") is on the Dissertation branch
  `claude/tv-wp6-peak`.
* TV numbers moved: none; this adds new numbers (new table in section 7.2).
* Next: Andrew's decisions above; the equatorial-evening failure (spread-F clutter above foF2); WP6 P3 (the field term).

## Rev H edited in place for the SW-01 status (2026-12-07)

* Andrew, 7 December 2026: "Fix SW-01."  (Decision 3 of WP6 Phase 2, merged as tss-sim PR 33 and Dissertation PR 25.)
  Branch `claude/sw01-revh-edit` here and in the Dissertation repo.
* `TSS_Science_Requirements_RevH.docx` and `TSS_SRM_RevH.xlsx` edited in place through their XML, keeping the Rev name
  (nothing installed).  Changed: the SW-01 status (section 6.4; `Software (tss-sim)!C5`) gains a dated status line:
  NmF2 and hmF2 implemented (WP6 Phase 2), errors and the coverage gap reported and not scored, the completed segment
  model-derived and excluded from the span scores, ISIS-1 against IRI's peak because the archive has no scaled F2; one
  revision-history row under H; one sentence in the SRM's revision notes (`SRM!A2`, `Read Me!B5`).  Every other
  paragraph, cell and zip entry compared identical; both files open in Word and Excel.  No threshold, goal or sense
  changes; SCI-01's entry untouched.
* `srm_catalog.yaml` regenerated with `scripts/import_srm.py` (text changed: SW-01 only; the diff is the SHA-256 and
  that text).  The SW-01 reason in `requirements.yaml`, `docs/requirements-traceability.md` ("Amendments made in
  place"), `docs/error-budget.md` and `docs/verification.md` say the same.  No result is rescored.
* Open: the other decisions of Phase 2 (cusp-first or ground-first foF2, the spread weight, a scaled-F2 test on ISIS-1).

## WP6: the scaled-F2 test on ISIS-2 (2026-12-07, done; Stage B stopped; decisions open)

* Andrew, 7 December 2026 (card "TOPIST files and ionograms", relayed by the project session).  Branch
  `claude/wp6-scaled-f2` from master e6016ff.  About 60 passes of ISIS-2: TOPIST scaled profiles (UMass Lowell, B.
  Reinisch) and the matching OS2 ionograms (GSFC digitisation, R. Benson).  Write-up: `docs/error-budget.md`, last
  section; data: `docs/data-sources.md` ("ISIS-2 TOPIST").
* Built: `tss.data.spdf_topist` (parser, fetch, source `spdf_topist`), `tss.data.isis_os2` (reader of the `.os2bin`
  layout, checked against TOPIST), `tss.l3_signal.isis_tracking` (the WP4 tracker on an ionogram image; the tracker
  itself unchanged), study `wp6_scaled_f2` (four variants of Stage A, Stage B on one pass per class),
  `scripts/fetch_topist_sample.py`.  Tests: `test_spdf_topist.py`, `test_isis_os2.py`, `test_isis_tracking.py`,
  `test_wp6_scaled_f2.py`.  Strict run at f46049f: `data/reference/wp6_scaled_f2` (77 s).
* Downloads: 7.67 MB in 213 files (160 TOPIST files 1.33 MB, 8 ionograms 1.79 MB, listings 4.5 MB of which an ISIS-1
  listing of 3.0 MB was a miss, fetched before its size was known), one 404.  Under the 16 MB the card allowed.
* Selection: 160 TOPIST files from four station-years evenly down the name-sorted listing, then TOPIST's own
  conclusion code 0, quality 2 or 3, scaled foF2 and hmF2, 10 or more O points: 46 passes.  Nothing of ours is read.
* Stage A (TOPIST's O trace through our inversion and peak step, `as_scaled`): hmF2 median -8.7 km, NmF2 -29 %.  Where
  the trace reaches the cusp (6 passes) hmF2 is +66 km with a 21 km sigma and none within 2 sigma.  The round trip
  (TOPIST's profile as the exact truth) reproduces it, so the cause is the lamination's linear first step from f_N at
  the satellite to the first detected sample, which the sigma does not cover; the profile offset grows from 12 to 86 km
  as the first sample goes from under 1.2 to over 1.6 times f_N.  Where the trace stops under 0.6 foF2 (33 passes)
  NmF2 is -60 % in spite of the prior (31 fits at a bound, 28 `poor_fit`).
* Stage B (tracker on the ionograms): not workable as built.  Eight passes, one per class: 0 to 37 % of TOPIST's O
  samples found within a cell; f_N always the first column; cusp foF2 2 to 26 MHz.  Needs: a start rule that knows
  the resonance ringing, a stop-at-loss without a ground echo, O and X labelling that follows the forward model (X
  lies farther than O on the real pass above about 2.4 MHz), a known amplitude scale.  The other 38 ionograms (about
  10 MB) were not fetched.
* For Andrew: (1) whether to fix the first lamination step (a subdivided or exponential first step, or a first-step
  sigma growing with the jump), an L4 change that would move the Phase 2 numbers.  (2) Whether Stage B is worth
  another attempt with the four items.  (3) Whether the TV gets a short "scaled F2" subsection (new numbers only:
  the selection, the Stage A table, the first-step finding).
* TV numbers moved: none; this adds new numbers (the Stage A table in `docs/error-budget.md`).
* Surprises: the ISIS-1 archive has TOPIST folders as well; the readout station is not the satellite's location;
  TOPIST's hmF2 is the endpoint of a fitted function; the TOPIST readme's profile formula has a misprint; some OS2
  names have the station in lower case; the tracker's "X nearer than O" ordering is violated on a real pass.
* Next: Andrew's decisions above; WP6 P3 (the field term).

## WP6 first-lamina plan, step 1: measured, no code change (2026-12-07, done; decisions open)

* Andrew, 7 December 2026 ("Start the First-lamina step 1", relayed by the project session).  Branch
  `claude/wp6-first-lamina-measure`.  Plan: `..\Dissertation\Plans\WP6_first_lamina_plan.md`.  Write-up:
  `docs/error-budget.md`, last section.  No lamination, tracker, reference or number changed.
* Built: study `wp6_first_lamina` (`tests/unit/test_wp6_first_lamina.py`, 17 tests); strict run at e7c0ddb:
  `data/reference/wp6_first_lamina` (6 s, no chain run: the pinned `trk_both_campaign` levels, samples and runs carry f1 and
  f0, and a synthetic sweep uses L1 and L4 only).
* Findings: (a) no Chapman run is exposed (largest f1 / f0 1.11); ISIS-1 has 6 % of runs at 1.2 or more, 3 % at 1.6, 1 % at 2.0 with
  clutter on (13 %, 8 %, 3 % where f_N at the spacecraft is under 1.5 MHz).  Those runs fail SCI-05 at 92 to 100 %, and they are 22
  of the 54 SCI-05 failures with clutter on.  The truth's own first echo is at 1.02 f0 in them, so the chain started 8 to 12
  echoes late: a tracker matter, not physics.  (b) The linear first step makes the first level too high by +2.9 / +14.6 / +25 / +54 km
  at f1 / f0 of 1.2 / 1.65 / 2 / 3.1 (H = 150 km) and +7.7 / +41 / +78 / +162 km (H = 500 km); the median over levels is a quarter to
  six tenths of that; the completion's hmF2 is +0.8 to +3.9 km high even at ratio 1 with everything exact.  (c) The TOPIST round
  trip is matched in size above a ratio of 1.6 and under-predicted below it (1.7 / 7.0 / 27 / 90 km against 10 / 23 / 79 / 84 km).
* My reading: B (bias row and flag) is enough for Phase 1, Phase 2 and ISIS-1; C would not rescue the failing ISIS-1 runs, and is
  worth it only if ISIS-2-like data (the O trace physically starting high) or a flight that loses the low end are in scope.
* For Andrew: B or C after step 1 (plan section 6); whether the low-end tracker loss (8 to 12 echoes dropped in the 23 exposed
  runs) joins the follow-on tracker task.
* TV numbers moved: none; new numbers listed in the section.
* Next: step 2 (Option B: the bias row and the flag) on his word.

## Follow-on tracker task: real ISIS-2 ionograms noted (2026-12-07)

* Andrew, 7 December 2026: "Hold off" on retrying Stage B of the scaled-F2 test (the WP4 tracker on the OS2 ionograms);
  make note of it for the follow-on tracker task.  Branch `claude/wp6-followon-stageb-note`.
* Recorded in the follow-on table of `docs/work-packages.md` and the open items of `docs/tracker.md`: the four blockers
  (a start rule that knows resonance ringing; a stop-at-loss without a ground echo; O and X ordering that follows the
  forward model, X being farther than O above about 2.4 MHz; a known amplitude scale), the 38 further ionograms it would
  need (about 10 MB, ask first), the OS2 reader and adapter that exist, and the effect (a real-data check of the tracker and
  of the cusp samples).  The ISIS-1 TOPIST folders exist and were not used.
* No code or number changed.

## WP6 first-lamina plan, step 2: Option B, the bias term and the flag (2026-12-07, done; decision open)

* Andrew, 7 December 2026 ("Schedule B", then "execute it now", relayed by the project session).  Branch
  `claude/wp6-first-lamina-b`.  Plan: `..\Dissertation\Plans\WP6_first_lamina_plan.md` (step 2 marked done on
  `claude/wp6-first-lamina-step2`).  Write-up: `docs/error-budget.md`, last section.
* Built: `tss.l4_retrieval.first_lamina` (the table, the term, the flag); `config/uncertainty/first_lamina.yaml`, written by
  `scripts/make_first_lamina_table.py` from the pinned step-1 sweep (e7c0ddb); `first_lamina` appended to `BIAS_TERMS`,
  filled only with `uncertainty.first_lamina: true` (off by default); `flags["first_lamina"]` always written by
  `with_uncertainty`; study `wp6_first_lamina_budget`, strict at 5a956fa in `data/reference/wp6_first_lamina_budget` (seconds,
  no chain rerun).  Tests: `test_first_lamina.py` (15), `test_wp6_first_lamina_budget.py` (3, one marked slow).
* The term: the step-1 first-level error of an exponential topside less its ratio-1 value, the 500 km curve (the upper of
  the two measured shapes): +7.3 / +41 / +78 / +161 km at f1 / f0 of 1.2 / 1.6 / 2.0 / 3.0, zero at 1.1 or less, a ramp
  between, extrapolated above 3.0.  The first-level error over the scale height is nearly one curve (a field-free closed form
  makes it exact), so the shape is a scale height; 500 km is not an upper value for the TOPIST profiles (520 to 690 km).
* With the switch off nothing moves, bit for bit (tests; the smoke campaign against master; the coverage recomputed from
  `trk_both_coverage` equals the pinned run).  On, it would move `tab:wp6cover`: ISIS-1 clutter on 0.44 to 0.46 within
  1 sigma, 0.72 to 0.74 within 2, beyond 3 16 % to 14 %, predicted bias 0.58 to 1.75 km (1.6 to 2.1 km clutter off); Chapman
  clutter on debiased 0.64 to 0.65 and predicted bias 0.05 to 0.10 km (five runs between 1.100 and 1.103).  Route two, the
  calibration and the Monte Carlo use no bias term and do not move.  Hence off by default.
* Found: the flag can only use the starting value used, and in the tail that differs from the true f0.  It marks 14 of the
  23 ISIS-1 clutter-on runs at 1.2 or more by the true f0 (3 of 15 clutter off).  In the runs it misses, the tracker's start
  is about 1.6 times the true f_N, so the start followed the late trace.  Step 1's "differs by 0.01" holds at the median only.
* For Andrew: whether to switch the term on (and re-run `wp6_coverage` and the Phase 2 weights with it); whether the
  late-start loss joins the follow-on tracker task.  TV numbers moved: none; candidate TV additions listed in the section.

## First-lamina decisions recorded (2026-12-07)

* Andrew, 7 December 2026, on the three step-2 questions: leave the term off for now but keep it documented and say where it
  might help; add the late-start tracker loss to the follow-on tracker task; add a TV sentence on the term.  Branch
  `claude/wp6-first-lamina-docs` (tss-sim), `claude/tv-first-lamina-term` (Dissertation).
* Term off, documented: `docs/error-budget.md` (step-2 section, "When to switch it on"), the module docstring of
  `tss.l4_retrieval.first_lamina`, the comments at the switch (`pipeline.py`, `with_uncertainty`), the header of
  `config/uncertainty/first_lamina.yaml` (rewritten by the script, values unchanged), `data/reference/README.md`,
  `docs/verification.md`.  Where it might help: measured data with f_N at the spacecraft under about 1.5 MHz, ISIS-2-like
  traces that start high, a flight that loses the low end to the resonance bands, and the flag for discounting profiles.
  Switching it on needs Andrew's word, then a re-run of `wp6_coverage` and the Phase 2 runs and a TV update.
* No code behaviour or number changed.
* Late-start loss added to the follow-on tracker task (separate commit): a row of the follow-on table in
  `docs/work-packages.md` and an open item in `docs/tracker.md`.  The 23 ISIS-1 clutter-on runs at f1 / f0 of 1.2 or more
  start 8 to 12 low echoes late and fail SCI-05 at 92 to 100 %; the bias term cannot reach them and the flag marks 14 of 23.
  My reading: a neighbour of the steep-starts-and-ledges row with probably the same cause (the dropped columns rise a median
  15 km per step against 10 km for the first kept ones); the new row adds the start check, which a path model alone would not fix.

## WP6 Phase 3: the field-model error (2026-12-07, done; decisions open for Friday)

* **Status: complete.**  Nothing is left unfinished.  Andrew is travelling (7 to 11 December 2026); the project session
  relayed the job at 14:58 UTC with "make reasonable choices and record each one".  No PR is reviewed or merged before
  Friday 11 December.  Branches: `claude/wp6-p3-field` (tss-sim), `claude/tv-wp6-p3-field` (Dissertation).  Plan:
  `..\Dissertation\Plans\WP6_plan.md`, P3 and D5 (option A; option B run once).  Write-up and every choice with its reason:
  `docs/error-budget.md`, section "WP6 Phase 3: the field-model error".
* Built: `l1_propagation.lamination.perturbed_field` (magnitude and tilt; no perturbation returns the same model, so the
  retrieval is exact); study `wp6_field_error`, strict at bb34f33 in `data/reference/wp6_field_error` (6 s); the unsigned
  term `field_model` (`tss.l4_retrieval.field_model_error`, table `config/uncertainty/field_model.yaml` from
  `scripts/make_field_model_table.py`), appended last to `BIAS_TERMS`, in `UNSIGNED_BIAS_TERMS` and `BIAS_COMMON_MODE`,
  filled only with `uncertainty.field_model: true` (off by default); `flags["field_model"]` always written; study
  `wp6_field_model_budget`, strict at fa52ff5 in `data/reference/wp6_field_model_budget` (9 s).  Tests:
  `test_perturbed_field.py` (19), `test_wp6_field_error.py` (6), `test_field_model_error.py` (8),
  `test_wp6_field_model_budget.py` (3, one slow); `test_bias_budget.py` updated for the common-mode list.
* Magnitudes: Beggan (2022), Earth Planets Space 74:17, doi 10.1186/s40623-022-01572-y, Table 1, read in the published PDF:
  IGRF-13 against ground data 1980 to 2021, F 178 nT standard deviation (95.4 %: 432 nT), I 0.29 deg (0.52 deg).  At the
  ground 178 nT is 0.3 to 0.7 % of the field, which agrees with the TV's "few tenths of a percent".
* Result (one sigma; median over the levels, largest over six Chapman profiles, latitudes 0 to 80): at most 43 m from the
  magnitude and 118 m from the inclination (79 m and 177 m at the deepest level); at most 0.05 % in density.  A stronger
  field or one tilted toward the vertical puts the levels too high, on all 54 truths.  The dipole against IGRF (D5 B) gives
  0.9 to 3.3 km (median over profiles; up to 9.6 km at the deepest level), 20 to 30 times the IGRF error.
* Term on: no share of `tab:wp6cover` moves by more than 0.0022 (Chapman clutter on, within 2, 0.927 to 0.929), so no cited
  number moves; the predicted bias never moves (the term is unsigned).  Route two does not move (random sigma only, and the
  field error is common mode, I5).
* Choices made for Andrew (reasons in the write-up): the standard deviation as one sigma (heavy tails, so conservative);
  the magnitude as a fraction of the surface field, applied at every height (likely overstates at 500 km); the inclination
  as a tilt in the field-vertical plane, declination left out (second order); IGRF-13 figures taken for IGRF-14; each
  error alone at plus and minus, the two in quadrature in the term; the grid (six classes, 0 to 80 deg in 10 deg steps,
  prime meridian, 500 km); the term unsigned, median over the levels, largest over profiles, by the angle at the
  spacecraft; `field_model` added to `BIAS_COMMON_MODE`; **the term left off by default** (no default changes while Andrew
  is away, although it moves no cited number).
* For Andrew: whether to switch the term on (it moves no cited number; it would need re-runs of `wp6_coverage` and the
  Phase 2 runs pinned in new folders); whether a per-profile term from the retrieval's own field should replace the table.
* TV: section 7.2's second limit replaced with the numbers and `tab:fieldmodelerr`, Beggan (2022) added to `PropBib.bib`.
  TV numbers moved: none (the paragraph's "few tenths of a percent" is now measured, and no cited table changes).
* Next: WP6 P4 (planned without Andrew's input on Wednesday 9 December, per his instruction); Andrew's decisions above.

## WP6 follow-on tracker: late starts and ledges (2026-12-11, done; decisions open)

* **Status: plan steps 1 to 3 done.**  Branch `claude/wp6-followon-tracker`, stacked on `claude/wp6-p3-field`.  Plan:
  `..\Dissertation\Plans\WP6_followon_tracker_plan.md`.  Write-up, tables and figure: `docs/tracker.md`, last section.
* Step 1 (`wp6_late_start`, pinned): no single cause.  On the 23 late runs with clutter on, 253 echoes lost: weak 93,
  ledge fall 48, streak column 48, start too high 38, X path 18, other 8.  The f_N used is within 5 % in 15 of the 23,
  so the start check is not the main cause, contrary to the plan.
* Step 2: preset `low_start` in `tss.l3_signal.tracker`, **off by default** (`merge_ledges`, `extend_low`,
  `settings_record`).  Off, the output is bit for bit as at ae1daef.  Tests `test_tracker_low_start.py`,
  `test_wp6_late_start.py`, `test_wp6_low_start.py`.
* Step 3 (`wp6_low_start`, pinned, 152 runs): SCI-05 span fails on the late runs 22 to 17 (clutter on) and 19 to 18
  (off); controls 5 to 3 and 7 to 6; no run pass to fail; Chapman as before.  The gain is modest and likely optimistic
  (design and parameters chosen on these runs).
* Choices made for Andrew: controls matched by f_N band and nearest f_N, f1/f_N under 1.1; options A and B both built
  (step 1 put 48 echoes behind falls); the falls only add to the O trace (the first form gained more but spoiled the
  Chapman coverage); 160 km, cost 50, 3 points, 7.8 dB; the preset left off.
* For Andrew: (1) whether `low_start` goes on by default; that needs the full ISIS-1 run (about 4.2 h, to be approved)
  and would move `tab:m2`, `tab:wp6calib`, `tab:wp6cover`, `tab:wp6mc`, the route-two cells and the `wp6_peak_*` and
  first-lamina references.  (2) What next: the resonance start (17 echoes and the 8 runs with a high f_N), or stop.
  Stage B on ISIS-2 stays held.
* TV numbers moved: none.

## WP6 follow-on: the start frequency that comes out too high (2026-12-11, done; decisions open)

* **Status: diagnosed, two switches built and measured, both off by default.**  Branch `claude/wp6-start-fix`, from
  master after the merges of PRs 40 and 41.  Write-up, tables and figures: `docs/tracker.md`, last section.
* **Cause** (simulator, not tracker): `clutter.py` wrote each plasma resonance as rows 3 km apart in the same phase, which
  add coherently only on a 49.97 kHz comb in the stepped-sweep receiver; below about 1.2 MHz the f_N line vanishes when its
  step holds no multiple while f_UH shows, and the tracker takes f_UH for f_N (runs 606, 863, 4837, 5035, 5705).  Two
  runs have f_N below the sweep (not fixable); others hide f_N in the 2 f_H column.  The earlier "start check misses it"
  reading holds, but is the lesser part.
* **`start_fix`** (`TrackerSettings(preset="start_fix")`, `uh_start`): the lowest non-gyro line is read as the upper
  hybrid, f_N = sqrt(c^2 - f_H^2), method `resonance_uh`, unless the pattern leaves it open (line within two steps of a
  harmonic; its partner within two steps of a line or a gyro column; a reading above the trace floor).  No IRI or model
  prior, by Andrew's decision: an instrument on orbit would be unlikely to have a model loaded locally.  Usable with
  `low_start` (`preset="low_start", uh_start=True`).
* **`row_jitter`** (`clutter.plasma_resonances.row_jitter`, 0 to 1 row spacings; 1.0 measured): the simulator switch,
  off by default and not in `DEFAULTS`; a card decision of Andrew's on 11 December.
* **Off = old output**: 28 runs bit for bit against 0eea368; clutter-off rows of all variants equal the pinned ones.
* **Measured** (`wp6_start_fix`, `wp6_start_unseen`, strict at d4f2393; ISIS-1 clutter on).  On 200 unseen records with f_N
  under 1.2 MHz `start_fix` takes the starts above 1.2 times from 21 to 4 and SCI-05 passes from 118 to 133 (15 gained,
  none lost), SCI-07 from 146 to 160.  On the 350 held-out runs of the 860-run sample (which hold no high start, so can
  show only harm) 325 to 324.  Chapman unchanged.  `row_jitter` alone moves scores in both directions (12 better, 13
  worse on the unseen records); `both` is no better than `start_fix`.  `row_jitter` downstream (full strict re-runs of
  sigma calibration, bias, coverage, mc and both peaks): every clutter-on cell within about 1 point of the pinned one
  apart from the Chapman peak cell (hmF2 4.8 to 5.9 km, NmF2 1.0 to 1.7 %, one profile's draw; still inside 20 km and
  15 %).  `tab:m2`, `tab:wp6calib`, `tab:wp6cover`, `tab:wp6mc`, route two: see the table in `docs/tracker.md`.
* **Pinned** (new folders, nothing replaced): `wp6_start_fix`, `wp6_start_fix_campaign`, `wp6_start_fix_jitter_campaign`,
  `wp6_start_unseen`, `wp6_resonance_jitter_{campaign,sigma,bias,coverage,mc,peak_isis1,peak_chapman}`.  The campaign
  with `row_jitter` and the downstream runs were made at 667c44a (the switch and the tracker preset in their first form;
  the preset is not on in those runs); the others at d4f2393.
* **Not fixed**: f_N below the sweep (6 to 8 times high), clutter-off weak-trace starts (12 of 400), partly restored lines.
* **Choices made for Andrew**: a separate preset; development set = late and control runs plus every off start above
  1.1 times; held-out = the rest of the 860; a second 200-record unseen draw (seed 20261212) after the first (20261211)
  was used to refine the rule (harmonic exclusion, gyro-column partner); `row_jitter` 1.0; SCI-05 0.15, SCI-07 20 km.
  The exploratory counts in the diagnosis (7 of 400 high, and so on) come from scratch scripts and are not citable.
* **For Andrew**: (1) whether `start_fix` goes on by default (it would move the ISIS-1 rows of `tab:m2`, `tab:wp6calib`,
  `tab:wp6cover`, `tab:wp6mc` and the ISIS-1 peak and first-lamina references, and needs the full ISIS-1 sample, about
  4.2 h, to be approved); (2) whether `row_jitter` is adopted as the clutter model (it changes every clutter-on
  realisation); (3) whether to look at `clutter._append`, which does not extend `EchoSet.phase_delay_s` (unverified: the
  phase-path correction may be dropped with facet echoes plus clutter).
* TV numbers moved: none.

## WP6 follow-on: `uh_start` on by default, and the phase path (2026-12-12, run done; Andrew's go needed to pin)

* Andrew, 12 December 2026, "Yes, go with your recommendations and start now": verify the clutter phase path first,
  turn `start_fix` on by default with the full ISIS-1 run, keep `row_jitter` off and record it in the TV as a limitation.
* **Phase path** (`claude/wp6-clutter-phase-path`, dd8874c, merged as PR 43): `clutter._append` did not extend
  `EchoSet.phase_delay_s`, so a facet echo set plus clutter lost its phase path.  Fixed, test first.  Latent: it moves no
  number (the campaigns' analytic L1 sets no phase path; the WP5 facet scenes pass no clutter or get no clutter rows).
* **Default** (`claude/wp6-start-fix-default`, ce82eb8): `TrackerSettings.uh_start=True`; `uh_start=False` or
  `preset="legacy"` give the earlier start.  `low_start` and `row_jitter` stay off.  Fast suite and ruff clean.  The
  one-line default change was made before its test was rewritten, not after.
* **Runs** (strict at ce82eb8, `results/default_on/`, **not pinned**): campaign, sigma calibration, bias, coverage, mc,
  both peaks, Chapman M2 and the full ISIS-1 (4.1 h), all exit 0; one exploratory control of coverage with the switch
  off.  Movement in `docs/tracker.md`, "What the new default moves": ISIS-1 clutter on improves (`tab:m2` 85.6 / 90.2 %
  to 86.6 / 92.0 %), Chapman is unchanged, clutter off all but unchanged; `tab:wp6cover`'s clutter-off shifts come from
  code changed since it was pinned, not from the switch.
* **TV**: the `row_jitter` limitation paragraph is on Dissertation `claude/tv-row-jitter-limitation` (e401dc7); the PDF
  was not built.  No TV number is edited.
* **Choices made for Andrew**: `preset="start_fix"` kept as an alias; no tables reinstalled and nothing pinned until he
  has seen the movement; the control run of coverage (exploratory, not to be cited).
* **For Andrew**: say go to (1) pin the `results/default_on` runs in new `data/reference` folders, (2) reinstall
  `range_sigma.yaml` and `bias.yaml` from them, and (3) update `tab:m2`, `tab:wp6calib`, `tab:wp6cover`,
  `tab:wp6mc`, `tab:wp6routetwo` and the text listed in `docs/tracker.md`.
* TV numbers moved: none yet (listed for decision).

## WP6 follow-on: the `uh_start` references pinned and the TV updated (2026-12-12)

* Andrew, 12 December 2026: "Go on the previous 'Decision for you'.  update the TV."  He merges after this.
* **Pinned** (new folders `data/reference/wp6_default_*`, strict; list in `data/reference/README.md`): campaign, full
  ISIS-1, Chapman M2, sigma calibration, bias, coverage, Monte Carlo, f0, both peaks, first lamina and the two budget
  studies.  Nothing replaced.
* **Installed**: `range_sigma.yaml` and `bias.yaml` from the new runs.
* **TV** (Dissertation `claude/tv-start-fix-update`, 160fc9f, stacked on the `row_jitter` paragraph branch): tables,
  text and figures moved, PDF rebuilt (304 pages, no undefined references).
* **Stacking**: tss-sim `claude/wp6-start-fix-repin` on `claude/wp6-start-fix-default` (PR 44).
* **Choices made for Andrew**: analyses of the earlier runs (`wp6_start_fix`, `low_start`, `late_start`,
  `f0_threshold`) stay on `trk_both_*`, and `low_start` / `late_start` now set `uh_start` off so they still reproduce
  them; the budget studies moved to the new coverage; `wp6_scaled_f2` was re-run and not pinned (one tracked pass moves,
  no cited number).  The TV figure `wp6_resid` stays the before-and-after of the two 5 December corrections.
* **Moved beyond the first report**: the `wp6_f0` numbers (start within half a step 87 to 88 %, over two steps 29 to 22
  runs, pass-to-pass correlation at 1 minute 0.06 to -0.18), the Chapman peak medians (4.8 to 4.7 km) and the
  field-term sentence (0.0022 to 0.0006).
* TV numbers moved: `tab:m2`, `tab:wp6calib`, `tab:wp6cover`, `tab:wp6mc`, `tab:wp6routetwo`, `tab:wp6peak` and text.

## WP6 Phase 5: depletion crossings, the minimum (closed 13 December 2026, exit not met)

* **Closed by Andrew** ("Close it, reader optional").  Result of record: **84.5 % detection at 2.1 % false alarms**
  (`data/reference/wp6_depletion_reader`, strict at 19caf09), against an exit of 90 % and 5 %.  The second reading
  stays optional and off by default.  Wall scoring (WP5 P6c) states this limit.

* `l4_retrieval/depletion.py` detects a crossing (late trace start, flat stretch, non-positive lamina) and withholds
  the levels under it.  Campaign block `depletion`, **off by default**; whether to switch it on is Andrew's.
* Study `wp6_depletion` (`docs/depletion.md`, pinned `data/reference/wp6_depletion`, strict at 4e457e5).  Unseen set:
  **70 % detection at 7.5 % false alarms**, against an exit of 90 % and 5 %: **not met**.  Day 91 % and 12.5 %, night
  41 % and 2.5 %.  A missed crossing is 43 km out, a level layer 1.4 km.
* Second tuning round (development set only): ended without a fresh unseen run.  The detector reaches 94 % with no
  false alarms on true echo ranges and 60 % on the tracker's: the trace reader is the limit (`docs/depletion.md`).
* Andrew chose to improve the reader, for the detector only.  `l3_signal/second_reading.py` (a small fitted network and
  a continuity path, `config/depletion/reader.json`), `depletion: {reader: second}`, off by default.  Development
  seeds only: **86 % (101) and 90 % (102) at 2.2 % false alarms**, night 67 %; about 6 points rest on wrong readings;
  trained and judged on the same family of synthetic cases (`docs/depletion.md`).
* **Fresh unseen run (seed 303, once; `data/reference/wp6_depletion_reader`, strict at 19caf09): 84.5 % detection at
  2.1 % false alarms** (trace on the same cases 71.1 % and 7.1 %).  Day 95.8 %, evening 97.5 %, night 60.8 %.  **The
  exit (90 % / 5 %) is not met.**  Figure `tss figure wp6_depletion_reader`.
* Technical Volume text: `sec:depletion` (Dissertation branch `claude/tv-wp6-depletion`).
* The WP6 row of `docs/work-packages.md` is left to the WP6 work and still lists depletion crossings as outstanding.

## WP5 Phase 5: the ionogram-mode part of INS-09 (2026-12-12, done; TV on its own branch)

* Andrew approved the WP5 finishing plan (`Plans/WP5_finish_plan.md`, "Approve, score walls too") and said "Begin
  execution now".  Step 0 on master a05ac4d: fast suite 1744 passed, ruff clean, the slow M3 slice test passes.
* **L3** `ionogram_doppler: off | estimate | correct` (off by default) states the ephemeris-predicted Doppler bias
  and what a 5 degree tilt can hide; the WP6 budget takes that residual in place of `uncorrected_doppler`, same switch.
* **Pairing** `novel/sweep_pairing.py` is no longer a stub; `run_sequence` takes one sweep per record.
* **Fixed on the way**: a down sweep gave an empty ionogram in L3 (column order, rate-search sign, echo-lag sign).
* **Exit** (`docs/ins09.md`, `data/reference/wp5_ins09`): within one cell 99.5 % of 2868 samples, 96.8 % at 5 degrees,
  89.3 % for `mid_day_max` at 5 degrees; one cell is reached at 8.3 MHz at 5 degrees (`mu_sat` 1), so not at 20 MHz.
* **Surprise**: with clutter on, two level soundings with other noise agree within one cell in only 51 % of columns,
  so a one-cell bias cannot be checked column by column.
* **Old numbers**: with the switch off, the 30 Chapman M2 runs equal `wp6_default_m2_chapman_on` except run time, and
  100 `wp6_coverage` runs (60 Chapman, 40 ISIS-1) equal `wp6_default_coverage`.  The full coverage and ISIS-1 runs
  were not repeated.
* TV numbers: `tab:c3req` (INS-09), `tab:c3bias`, `tab:c3methods` (up and down visits are 0 to 2 sweeps apart).
* **TV** edited and built (306 pages) on Dissertation `claude/tv-wp5-ins09`, with a new subsection `sec:c3ins09`.
* **P6.0 and P6.1** are on their own branch, `claude/project-thread-cgjbsr-p6` (`docs/route-two.md`, `l0/translated`).
* Not started, waiting on Andrew: P6a (about 1 h on 18 workers, estimate) and WP6 P5.

## WP5 Phase 6a: route two at signal level

* Study `wp5_route_two` (`docs/route-two.md`, section "As built"): two passes of one ground track through the full chain,
  the second moved by `l0/translated`; six Chapman profiles, 8 truth cases, 4 intervals, true and tracker's start.
* One-seed trial: 276 passes, 3.3 min on 18 workers.
* Full run pinned (`data/reference/wp5_route_two`, strict at 7cfd9bc): 4,278 passes, none failed, 77 min.
* Against the exit: scatter matches sqrt(2) sigma_z / dt (0.81 to 1.18 with the true start); differential bias and
  tail reported; tilt per pass **not** within 20 % of 0.08 degrees (5 of 20 combinations).
* The chain's scatter at 2 min is 8.8 m/s against 2.3 m/s in TV `tab:wp6routetwo`, and it does not depend on the
  starting value.  **The TV (`sec:wp6routetwo` and the route-two passage of `tv_c3.tex`) is not yet updated.**
* The night profile's bias at 2 and 4.4 min is the tracker's rise limit (`up_frac` 0.35) leaving the 2.625 MHz echo
  out of reach past the empty 2.5 MHz column (`docs/route-two.md`).  L3 is not changed; the pinned figures include it.

## WP5 Phase 6b: route two on a compact facet (12 December 2026)

* Study `wp5_route_two_facets` (`docs/route-two.md`, sections "As built (P6b)" and "Results (P6b)"), figure of the same
  name.  Full run pinned (`data/reference/wp5_route_two_facets`, strict at f569232): 2,424 passes, none failed,
  112 min on 18 workers (45 to 65 min had been estimated).  The one-seed rows reappear bit for bit in it.
* Run at the link budget, 30 to 34 dB per sweep.  The parameter level is at 10 dB, so the quiet-case figures are not
  directly comparable.  **A 10 dB run would close that; not asked for yet.**
* `P'` of the facet echo: 8 to 51 m robust against 100 m assumed.
* Joint fading, 0.5 and 1.0 s: horizontal drift 0.34 to 0.65 m/s at 4.4 min and 0.76 to 1.2 at 2 min (robust).  Pinned:
  4.4 to 9.4 and 9.5 to 19.
* Availability is the limit: 40 to 72% of pairs at 0.5 and 1.0 s, 14% or fewer at 0.1 s.
* False matches grow with the facets in the window; lifetime has no source, so the identification limit is stated.
* The TV is not edited.

## WP5 Phase 6b at one SNR, and at 10 dB (13 December 2026)

* Andrew: do A (the parameter level at the link SNR) and, if still useful, B (the signal-level grid at 10 dB).  Both
  done on `claude/project-thread-cgjbsr-p6c`; `docs/route-two.md`, "The two levels at the same noise level" and "At
  10 dB per sweep", figure `wp5_route_two_levels`.
* A: study `wp5_route_two_parameter`, pinned (strict at 9932c7d).  Without fading the two levels agree at the same SNR.
  With fading the parameter level hardly depends on SNR, the pinned estimator agrees with it and joint fading beats it.
* B: `wp5_route_two_facets` with `snr_db: 10` (default still the link budget, one-seed rows bit for bit), pinned in
  `data/reference/wp5_route_two_facets_10db` (strict at 9932c7d): 2,424 passes, none failed, 95 min.
* At 10 dB a facet gives a usable pair in only 1 to 11 of 50 cases per cell; no cell stands alone.  Pooled over
  frequency, joint fading is 2 to 5 times better than the parameter level under fading (14 to 17 times at the link
  budget).  `P'` scatter 58 to 114 m against 100 m assumed.
* The TV is not edited.  Its route-two passage still waits on Andrew.
* Overnight check script and log: `results/watchdog/` (not tracked).

## WP5 Phase 6c: depletion walls, built and tried on one seed (13 December 2026)

* Andrew: plan P6c.  Answers: include a small evolution case; the SCI-23 verdict rests on the default detector setting,
  the second reading beside it.  Branch `claude/project-thread-cgjbsr-walls`.
* Study `wp5_route_two_walls` (`docs/route-two.md`, "Depletion walls (P6c): design"), figure
  `wp5_route_two_walls_geometry`.  Sweep spacing confirmed at 32 km.  Screen and reader stay off by default; no pinned
  result touched.
* Changed from the plan: 9 sweeps with the window placed at random round the edge (a centred window flatters a screen
  that flags everything), a `blind` baseline, and `two` and `change` edge rules beside `first`.
* One-seed trial (exploratory): 162 ionograms, 3.4 min.  Far too small for a verdict.
* Andrew approved the full run with the `change` rule for the verdict and 120 equatorial evening cases as the headline,
  chosen before the run.
* Full run pinned (`data/reference/wp5_route_two_walls`, strict at 2cf64c5): 7,704 ionograms, 161 min on 18 workers.
  `docs/route-two.md`, "Depletion walls (P6c): results", figure `wp5_route_two_walls`.
* **SCI-23 (equatorial evening, default screen, rigid depletion):** 1 sigma 93 m/s at 4.4 min, 47 at 8.7, 41 at 10,
  over the 88 % of pairs with both edges.  Threshold 50 met at 10 min, marginal at 8.7 (95 % interval 39 to 55), not
  at 4.4; goal 25 not met.  The six-profile pool and a 10 % change of width do not meet it.
* **Next:** Andrew's reading; then the TV route-two text (not edited).  PR 58 (study) is merged; results are on
  `claude/project-thread-cgjbsr-walls-results`.

## The tracker's rise limit: two switches, scored (13 December 2026)

* Andrew chose to add both forms of the fix as switches that are off and to score them.  `rise_relaxed` (`up_frac`
  0.45) and `rise_per_gap` (the limit counted for each sounding stepped), `l3_signal/tracker.py`.
* With both off nothing moves: the 860-run campaign and the 260 sample runs equal their pinned values.
* Both clear the P6a fault at 2.625 MHz.  On the M2 samples `rise_relaxed` changes fewer traces and has no gross
  case, but loses 52 km of coverage in two Chapman runs.  Table in `docs/tracker.md`, "The rise limit"
  (exploratory).  `scripts/score_rise_limit.py`.
* **Decision waiting on Andrew:** adopt one, keep both off, or ask for more scoring.  What adopting would move is in
  `Dissertation\Plans\WP5_tracker_rise_limit_impact.md`.

## WP5 re-baseline: choosing the tracker (13 to 14 December 2026)

* Simulator preset `rebaseline`, the 45 Hz branch-hop fix, the guarded per-gap limit and the scoring script are merged
  (PRs 61 to 63).  16 candidates were fixed with the rule before any run.
* Runs on all 7,790 ISIS-1 records, clutter on and off, clean tree at 835435b, no resumes, pinned in
  `data/reference/wp5_tracker_choice_*`.
* **The rule picks `relaxed060_low`:** 13,985 of 15,580 runs pass SCI-05 and SCI-07, against 13,134 unchanged.  No
  model-profile verdict is lost.  0.60 is the largest `up_frac_relaxed` tried.
* **Added after the screening, outside the rule:** `low_start` alone passes 13,914.  The relaxed limit adds 71 runs,
  68 of them with clutter off.
* **Next:** Andrew's decision at the freeze.  No default has changed.

## WP5 re-baseline: the second round of the tracker choice (15 December 2026)

* Andrew chose to test larger rise limits before the freeze.  Declared before it ran (plan section 8.1): relaxed 0.70,
  relaxed 0.80 and no rise limit, each with `low_start`.  Script flag `--second`, branch
  `claude/project-thread-cgjbsr-round2`, pins `data/reference/wp5_tracker_choice_r2_*`.
* **The rule picks `relaxed080_low`:** 13,993 of 15,580 runs, against 13,990 at 0.70 and 13,985 at 0.60.  It is at the
  edge of the range, the gain has flattened, and the range was not extended.  No rise limit did not pass the screening's
  top two (356 of 400, 370 km lost).
* **Next:** Andrew's decision at the freeze.  No default has changed.

## WP5 re-baseline: the tracker is frozen (15 December 2026)

* **Andrew froze `relaxed060_low`** (`low_start` on, `up_frac_relaxed` 0.60) instead of the rule's pick at 0.80: within
  chance of it, and 440 km less coverage lost (plan section 8.3, `docs/tracker.md`, last section).
* `TrackerSettings()` is the frozen tracker.  `preset: pre_freeze` gives the one of 12 to 15 December, and the
  before-and-after studies, the scoring scripts and the pinned-run tests name it.  Branch
  `claude/project-thread-cgjbsr-tracker-freeze`, which carries both rounds' pins.
* Only the tracker's defaults changed.  Nothing is pinned again yet, and the installed sigma and bias tables are from
  the earlier trace.
* **Next, each on Andrew's yes:** the Doppler check on the campaign, then retraining the second depletion reader on the
  frozen trace with a new unseen set.

## WP5 re-baseline: the Doppler check (15 December 2026)

* Run on Andrew's yes: `wp6_campaign` twice on the frozen tracker and the re-baseline simulator, `ionogram_doppler` off
  and `correct`, 15 min each, strict at 73e75b5.  **All 860 runs are identical**, 767 pass SCI-05 and SCI-07 either way.
* Expected: the echo Doppler is exactly zero on these campaigns.  Nothing is to be claimed for the correction from it.
* **Next:** the second depletion reader, refitted on the frozen trace and scored once on unseen seed 404, from 9 PM on
  15 December (branch `claude/wp5-reader-retrain`).

## WP5 re-baseline: the depletion reader on the frozen tracker (15 December 2026)

* Refitted on seeds 103 and 104 with the re-baseline simulator; flat threshold 0.020 by a rule committed beforehand
  (0716e22); reader committed (a2d6eeb) before the unseen set was run once.
* **Unseen seed 404: 87.3 % detection at 2.9 % false alarms**, against 77.6 % at 12.1 % on the tracker's trace, same
  cases.  Day 98.3 %, evening 95.0 %, night 67.1 %, mid-latitude night 56.4 %.  The exit (90 % at 5 %) is not met.
  Pinned in `data/reference/wp6_depletion_reader_frozen`, `docs/depletion.md`.
* The screen is still off.  **Open:** its false alarm rate on ISIS-1, which the plan makes the condition for turning it
  on, has not been measured.

## WP5 re-baseline: the depletion screen on ISIS-1 (16 December 2026)

* Run on Andrew's yes: all 7,790 records, clutter on and off, frozen tracker, 4 h 46 min, no errors or resumes.  Pinned in
  `data/reference/wp5_depletion_isis`, `docs/depletion.md`.
* **False alarms 77.4 % (76.6 to 78.2) with the second reader, 66.8 % on the tracker's trace**, against the plan's 5 %.
  With the screen on, runs passing SCI-05 and SCI-07 would fall from 13,985 to 10,098.  **The screen stays off.**
* An exploratory check points to the detector's premise, not the reading: it flags the true echo traces too.
* **Open for Andrew:** recommended to carry on with the re-baseline with the screen off and state this in the TV.

## WP5 re-baseline: the screen stays off, the pins come next (16 December 2026)

* **Andrew, 16 December 2026:** leave the depletion screen off, report the 77.4 % ISIS-1 false alarms in the TV as a
  measured limit, and continue with the re-baseline pins.  A new detector stays a later choice (plan section 9).
* **Next:** freeze the remaining defaults and pin the chain in the plan's order.  The long block waits for Andrew's yes.

## WP5 re-baseline: the remaining defaults are frozen (16 December 2026)

* **Plan decisions 1 and 2 (approved 13 December), applied with the screen off.**  `config/default.yaml` now has the
  echo Doppler in the samples and `row_jitter` 1 (`simulator_preset: legacy` gives the old simulator), the uncertainty
  step with the installed calibration and bias, the first-lamina and field-model terms, and the F2 peak.  L3's
  `ionogram_doppler` defaults to `correct`.  `DriftProcessing` defaults to `joint_fading` with the rough-patch rule.
  The depletion screen stays off.
* **Not made a default:** `sheet_branch`.  It needs the field's dip and heading at the site, which no default can supply,
  so it stays a named option of `DriftProcessing`.
* **The first-lamina term** was kept off by Andrew on 7 December 2026 and is on again under his instruction of 13
  December.  It, with the field-model term, moves `tab:wp6cover` and the peak weights.  `coverage_terms_off` is pinned
  beside the coverage so that the two budget studies still show what each term does.
* The 13 tests that assumed the old defaults now name them (`ionogram_doppler: off`, `estimator: pinned`,
  `rough_patch=None`, `simulator_preset: legacy`).
* **Runner:** `scripts/pin_rebaseline.py` runs the chain of plan step 7 and the studies of step 8 with `--strict`, pins
  each in `data/reference/wp5_rebaseline_<step>`, installs `range_sigma.yaml` and `bias.yaml`, commits and pushes after
  each step.  `--rehearse` runs every step reduced and pins nothing; all 24 steps ran.

## WP5 re-baseline: the 24 pins are done, and the long studies can resume (18 December 2026)

* **Pinned:** all 24 steps, `data/reference/wp5_rebaseline_*`, run unattended from 16 December 22:00 MT.  The exit-edge
  study (P6d) was stopped at 14:26 on 17 December by an update of the Claude app, after 11,250 of 14,917 ionograms, and was
  rerun whole (305 min).  No other step failed or retried.
* **Checkpoint:** `wp5_route_two_walls` and `wp5_route_two_walls_exit` take `checkpoint: <path>.jsonl` in their blocks.
  Each finished ionogram is appended as it arrives; a rerun skips those in the file and returns the rows of an
  uninterrupted run (tested).  A checkpoint written under other settings is refused.  `scripts/pin_rebaseline.py` does
  not set it yet.
* **Next:** repoint the tests, figures and study defaults at the `wp5_rebaseline_*` folders, then the Technical Volume.

## WP5 re-baseline: the registered figures read the new pins (18 December 2026)

* `tss figure` for `wp6_peak_errors`, `wp5_route_two`, `wp5_route_two_walls`, `wp5_ins09` and `wp6_depletion_reader` now
  reads `data/reference/wp5_rebaseline_{peak_chapman,route_two,walls,ins09,depletion_reader}`.  The route-two figure's
  parameter-level line is 195 m (the re-baselined median of the tracker's bound, `tab:wp6routetwo`), was 192 m.  The
  tests that pinned old numbers carry the new ones.
* The eight other figures of the Technical Volume that moved (`wp6_calib`, `wp6_f0fix`, `wp6_f0err`, `wp6_linear`,
  `wp6_sigma`, `wp6_cover`, `wp6_route`, `wp6_steady`) are drawn by `figures/src/wp6_uncertainty_figs.py` in the
  Dissertation repo from copies of the pinned CSVs; the copies are now those of the `wp5_rebaseline_*` folders.
* **Exploratory, not pinned (17 December):** a trial of 20 equatorial cases found the one-row jitter, not the echo
  Doppler or the tracker retune, behind the larger entry-edge error of P6c on the tracker's trace (25.0 km against 20.5 km
  with the jitter off; the earlier pin 21.3 km).
* Still on old inputs: `docs/figures/wp6_depletion_reader.png` (seed 303) and the static docs tables.

## WP5 status: pending G3 and G4 only (18 December 2026)

*Superseded by the section "WP5 close-out" at the end of this file; kept as the record of what the gates were asked.*

* **Built and run:** Phases 0 to 6 (the drift tier, route one at signal level for M3, the tilt map, the cross-track null,
  the field-aligned case, the several-frequency lever, the wideband check, ionogram-mode INS-09, and route two:
  P6a the extended layer, P6b the compact facet, P6c the entry edge of a depletion, P6d both edges).  Phase 6 is run
  through the full chain.  No run is pending.
* **Re-baselined:** the tracker was frozen on 15 December and the newer processing improvements are on by default (the depletion screen and reader stay off).  All
  24 studies of the plan were rerun `--strict` and pinned in `data/reference/wp5_rebaseline_*` (tss-sim PRs 68 and 69).
  The registered figures read them (PR 70).  Numbers cited in the Technical Volume are in Dissertation PR 53, its
  figures on `claude/tv-wp5-rebaseline-figures` after it.
* **Headline results (equatorial evening, rigid depletion, change-point rule):** the entry edge alone gives a one-sigma
  drift error of 127, 64 and 56 m/s at 4.4, 8.7 and 10 min; the mean of both edges, the verdict estimator, 74, 38 and
  33 m/s; the 25 m/s goal is not reached at any interval.  The extended layer through the chain scatters by 13.3, 6.3,
  3.6 and 1.3 m/s at 1, 2, 4.4 and 8.7 min.  SCI-23 is not scored: the verdict is Andrew's.
* **Exploratory, not pinned:** a trial of 20 equatorial cases (17 December) found that one row of range jitter carries the
  larger entry-edge error of P6c (25.0 km against 20.5 km with it off).  Nothing in the Technical Volume cites it.
* **Not rerun in the re-baseline:** route one at signal level (M3), the tilt map, the cross-track null, the sheet branch,
  the facet route two (P6b and its 10 dB case) and route one's budget.  Their pins are the earlier ones.  The sheet branch
  and the tilt-map orbit have since been rerun (`wp5_rebaseline_sheet`, `wp5_rebaseline_tilt_orbit`).  The sheet rows match
  the earlier pin on keys, `accepted` and `accepted_wide` (14,482 rows); only the drift of declined echoes differs (up to
  166 m/s in 1,580 rows), so the Technical Volume, which cites `wp5_sheet` for accepted sheets, still holds.
* **Waiting on Andrew:** G3 (what C3 claims for route one, the headline criterion of the tilt table, what is said of rough
  patches and sheets); G4 (whether MIS-10's 1 to 2 minute lag is adopted, and the lower bound of its 4.4 to 10 minute
  window, which the simulated edge error puts nearer 6.6 minutes for 50 m/s); the SCI-23 estimator and verdict; and
  whether Rev H and the SRM are edited in place or reissued.  The pack for these is Dissertation
  `Plans/G3_G4_decision_pack.md` (branch `claude/plans-g3-g4-pack`); the Rev H comparison is
  `Plans/requirements_rebaseline_comparison.md` (PR 54); the WP7 hand-off is `Plans/WP7_handoff_drift_accuracy.md`
  (PR 55).
* **Open loose ends:** the source of the rotation about B, a measured amplitude for the sheet echo (about 0 dB per sweep
  at the link budget against about 20 dB the branch needs), the home of the null scan (WP11 recommended), and the rough
  patch with the facet's own power, which the flag does not catch.

## Code review fixes (19 December 2026)

A review of the code at 5045df8 (reports in the project files, `code-review/`) led to five changes, none of which moves a
cited number:

* `--strict` now refuses when the git state is unknown (git missing, installed copy, `git status` failing), not only when
  the tree is dirty; `dirty_files` no longer loses its first character.
* INS-02 is scored against its own goal law, `min(0.025 f, 150 kHz)`, which crosses over at 6 MHz, through a second metric
  `frequency_step_fraction_goal_max`.  The threshold law is unchanged, so the A1 verdicts are unchanged.
* A run never writes into a populated folder of `data/reference/` (exit status 7), and `pin_rebaseline.py` will not replace
  a folder that holds committed files.
* `tests/unit/test_requirement_constants.py` ties every threshold copied into code to `requirements.yaml`, and watches the
  MIS-10 window.  `route_two.MIS10_DT_S` is still the 4.4 minute edge from before the 18 December amendment, which keeps
  the pinned route_two geometry; moving it is Andrew's decision at G4.
* The two "installed table" tests now compare with `wp5_rebaseline_bias` and `wp5_rebaseline_sigma_calibration`, the pins
  the tables were installed from.

Without `ppigrf`, `test_clutter`, `test_wp6_field_error`, `test_wp6_field_model_budget` and `test_sweep_pairing` fail in a
fresh environment (they pass with it), and the `matlab_iri` contract case failed there as well.

## Code review fixes, second batch (19 December 2026)

* **A-H01:** the fading of a drift-mode sequence draws from a stream keyed on the generator's seed sequence, not from
  `Generator.spawn`, so switching fading on no longer shifts the oscillator, leakage and canceller streams.  A run with fading
  off is bit-identical to before (checked by hash against master).  A run with fading on draws different fading values for
  the same seed, so a pinned fading-on result is the same in distribution but not sample for sample if rerun; the pins are
  not touched.  A fading-on against fading-off comparison at one seed is now paired.
* **A-H02:** the three Newton ray solvers (`plate_echo`, `sheet_echo`, `sphere`) clip the paraxial start to the turning
  limit, which removes the NaN rays at long offsets, and raise `ValueError` when a ray does not land within 1 per cent of
  its offset plus 10 m, which is an offset beyond the reach of the limit.  The facet tier already treats that error as
  beyond reflection.  Which pinned studies reach those offsets was not checked; none of the test files that read pins fails.

## Code review fixes, third batch (19 December 2026)

* `docs/route-two.md` now carries the re-baselined P6c and P6d results (`wp5_rebaseline_walls`, `wp5_rebaseline_walls_exit`) and
  marks the 13 December verdict as superseded.  On the re-baselined pin the entry edge alone does not meet SCI-23's
  threshold at any interval; the mean of both edges does at 8.7 and 10 min.
* The walls studies say in a comment that the interval only divides one sample of shift errors, so the rows for the
  three intervals are one measurement.  The 6.6 minute lower bound of MIS-10 stands (6.53 min, rounded up).  The scatter is
  over the 86 % of pairs that found both edges.  Proposed Rev H and SRM wording is waiting for Andrew's approval.


## Code review fixes, fourth batch: infrastructure and tests (19 December 2026)

None of these moves a pinned number.

* **M-03:** `tests/conftest.py` skips `network`, `matlab` and `pharlap` tests itself, so `pytest -q -m "not slow"` is safe
  on a machine without MATLAB.  The `matlab_iri` describe case skips when MATLAB is absent.
* **M-04:** `numpy>=2.0` (`np.trapezoid` needs it).
* **M-05:** a `--set` key that is not in the defaults (or the merged campaign) is reported on the output stream and written to
  the manifest notes, with the first absent part of the path.  It is a warning, not an error, because study blocks exist only
  when set.
* **M-07, M-12:** `tests/contract/test_metadata.py` (fields, `Status` vocabulary, requirement IDs in `srm_catalog.yaml`) and
  `tests/contract/test_import_cost.py` (no `matplotlib`, `pandas`, `requests`, `h5py` and the like at module scope).  The nine
  support modules gained a metadata block, and `INS-01` is now `INS-01a, INS-01b` in the 26 places that cited it.
  `CONTRIBUTING.md` and `docs/verification.md` describe the real test layout.
* **M-08:** no user name in the source.  The author's ISIS-1 file locations are gone from `spdf_isis.py` (`TSS_ISIS_NE` and the
  cache remain), the PHaRLAP and `nisc-verify` defaults are `Chartier Verification/...` next to the repository's parent
  folder, and `haselgrove_links.nisc_provenance()` returns the folder, commit and dirty flag of the `nisc` code.
* **M-09, C-M05:** a study that returns a non-zero exit code now gets `manifest.error` (`StudyReportedFailure`) and does not
  move `latest.json`.  `wp5_route_two` and `wp6_campaign` return 1 when a pass or run raised.  `isis1_retrieval` and
  `wp6_scaled_f2` count failed passes as part of the result and are left as they were.
* **C-M04:** the walls checkpoint key holds the commit and the dirty files, and no longer holds the checkpoint path.
* **C-M06:** study defaults read the `wp5_rebaseline_*` pins (`wp6_sigma_calibration`, `wp6_bias`, `wp6_f0`,
  `wp6_first_lamina`, both budgets, `wp6_campaign.m2_reference`).  `wp6_f0_threshold` (`wp6_baseline`, `trk_*`) and
  `wp5_route_two_parameter` (`wp5_route_two_facets`) still read their original pins, because the re-baseline has no step that
  reproduces them.  Those two are for Andrew to decide.

## Code review fixes, fifth batch: code (19 December 2026)

Pinned numbers: none moves.  The only change that can alter a number is the matched-density rule below, and only for a truth
topside that is not monotonic in density.

* **M-02:** `describe()` now carries `rough_patch` and `sheet_branch` (drift), `fading` and `thermal_noise` (L2 baseline) and
  `rate_search_effective_looks` (ionogram).  A fading-on instrument and a fading-off one no longer describe alike.
* **M-06:** docstrings corrected: the drift estimator default (`joint_fading` since 16 December), `rough_patch` default on,
  the `K_f` sign convention in `doppler.py`, and `profile_scoring_basis` (two refused cases).  `truth_altitude_at_density_m`
  now keeps the points whose density exceeds every one above them (the earlier test compared with the neighbour only and
  could keep a dip, which the new test shows), which agrees with its comment.
* **M-11:** requirement counts and revision (Rev H, 78) in `requirements.yaml`, README, `work-packages.md`; the tier tables
  of `docs/architecture.md` follow the registry.
* **M-13:** with a feed loss the antenna and feed noise are referred to the LNA, where the signal and the receiver noise are:
  `L T_ant + (1 - L) T_phys + T_rx`.  `feed_loss_db` is 0 in every configuration, so no cited budget changes.
* **A-M01:** the phase-path row correction is not applied to a row on a dispersion trace (it counted `2 pi f (tau_p - tau_g)`
  twice).  No study has such a row; there is no dedicated test, because the case needs a two-frequency `layer_echo` sequence.
* **A-M02:** `TabulatedProfile.hmf2`, so the link budget runs on a tabulated profile.
* **A-M03:** oscillator docstrings: crossover `1/(6 tau)`, peak `1/(2 tau)`, enhancement band to `5/(6 tau)`.  The TV wording on
  the range correlation of the phase noise should be checked against the same numbers (42 Hz at 4 ms, not 125 Hz).
* **B-M01:** `settings_from(preset=...)` equals `TrackerSettings(preset=...)`.
* **B-M02:** `screen_depletion` cuts `flags["uncertainty"]["sigma_terms_m"]` with the levels.  `measured_part` still does not cut
  that nested dictionary, and `peak._window_covariance` still skips the common f0 term silently on a shape mismatch (B-L07,
  left as it is, because making it raise might stop a path that is in use today).
* **B-M03:** the field-model error flag is merged into the inversion's `flags["field_model"]`, so the model, the gyrofrequency and
  the field angle survive when uncertainty is on.
* **B-M04:** `TranslatedTruth` scales `plasma_scale_height_km` by `thickness_factor`.
* **B-M05:** not a code change.  `docs/drift-tier.md` section 26 states the under-coverage and says not to cite the per-echo
  sigma until its coverage has been measured at 10 and 20 dB.  *Measured on 22 December 2026, see the last section.*

## Code review fixes, sixth batch: Lows (20 December 2026)

Pinned numbers: none moves.  The Lows that could move a number, or that need a decision, are listed in the pull request and
left alone.

* **A-L04, A-L05, A-L06, A-L12:** docstrings brought into line with the code (fading is wired in; leakage is modelled when
  enabled; `range_bias_m` is already signed for the sweep direction; `los_rate_mps = -dP/dt`).
* **L-07:** `wp5_null_scan` states that the oscillator is applied only when set; `_coherent` raises when the series is shorter
  than the window.
* **L-02:** `spdf_isis._read_records` counts records with an unreadable or too-short point count and logs them.
* **L-03:** `cache.download` reports a connection that fails mid-body as a `FetchError` and checks `Content-Length` against the
  bytes written (skipped when the response is content-encoded).
* **L-09 (part):** `matlab/startup_tss.m` adds only folders that exist.
* **L-10:** dead helpers removed (`_quantile_over_mean`, `_band`, a duplicated `np.interp` in `scoring.py`).
* **L-11:** a `bool` requirement with a NaN achieved value scores `not_evaluated`, not `goal`.
* **L-14:** the figure command no longer says every `FileNotFoundError` is a missing study output.
* **A-L02:** `RFCanceller.weight_errors` warns when `error_draw="random"` is called without a generator.
* **A-L13:** the phase 0 baseline test skips without `ppigrf`.
* **C-L02, C-L04:** `pin_rebaseline.py` leaves resume state (`cache`, `parts`, `progress.json`) out of a new pin and no longer
  hides `RuntimeWarning`.  Existing pins are untouched.
* **C-L03:** the WP5 status names the sheet and tilt-orbit pins as rerun.
* **C-L09:** `wp5_ins09` raises when `tilts_deg` lacks 0.

## Code review fixes, seventh batch: the Lows that could move a number (20 December 2026)

Andrew's instruction of 20 December: implement the A and B recommendations of the held list
(`/mnt/project-files/code-review/lows_held_for_decision_2026-12-20.md`), leave the C wording items.  Each change below says
what it moves.  No file under `data/reference/` was touched.

**Changes that can move a number**

* **A-L03:** `Oscillator.sigma_y` extrapolates outside its table with the slope of the declared noise type (white FM
  `tau^-1/2`, flicker flat, random walk `tau^+1/2`).  The baseline table is flicker FM, so no shipped value changes.
* **A-L09:** the facet halo catches `BeyondReflection` (a `ValueError` subclass raised where a plate, sheet, point or ray reaches
  the reflection level) instead of any `ValueError`; the 3-D straight halo uses the overflight time of the 2-D form,
  `x / (v_s - drift_x)`; a second halo facet draws from its own stream.  The first halo facet keeps the draw of `seed`, so
  every pinned study (one halo facet) is unchanged.  The overflight time changes only for a 3-D straight plate with a
  nonzero `drift_x_mps` and a halo, which no study has.
* **A-L11 (not applied):** iterating thickness and mid-height field to 1e-12 (three passes) in `lamina_thicknesses_magnetoionic_m`
  makes the round trip exact (0.12 m, 1.7e-5 of a lamina, on a 40-lamina case with a dipole-like gradient) but moves the pinned
  scored runs by 1e-6 to 1e-5 relative (`test_tracker_freeze`, `test_wp6_campaign` and the Phase 0 baseline of `test_clutter`
  failed on it), so it needs the references re-pinned.  Held for Andrew.
* **L-04:** `K806` and the `80.6163` literals in `drift`, `facet` and `wp5_route_one` now read `PLASMA_CONST**2` (80.61639):
  1.1e-6 relative on `f_N^2 / N_e` for the three literals, 1.4e-8 for `K806`.  The identical copies of the speed of light
  (11 modules) and of the mean Earth radius (`bistatic_mirror`, `route_two_network`, `haselgrove_links`) import `tss.constants`.
  Not changed, because each moves a pinned study and needs a rerun first: `80.6` in `wp4_campaign` and `wp4_dispersion` (2e-4 in
  density, the Phase 0 baseline), `6371.2e3` in `sheet_echo`, the own orbit of `wp5_sheet` (6371e3 and its period 0.15 %
  shorter than `platform.orbits`), and geocentric against geodetic latitude (0.19 deg).
* **B-L01:** the Birge degrees of freedom are the points (one more with the foF2 prior) less three parameters.  With the prior
  nothing changes; without it dof falls by one, which raises the sigma inflation by `sqrt((n-2)/(n-3))` (4 % at n = 12) where
  the reduced chi-squared exceeds 1.
* **B-L07:** `measured_part` cuts `flags["uncertainty"]["sigma_terms_m"]` with the points, and `_window_covariance` raises on a
  `f0` array of the wrong length.  Nothing in the pipeline feeds a cut profile back into the peak estimate, so no sigma moves.
* **C-L10:** walls `std` is the sample (`ddof=1`) deviation (0.5 % at n = 103) and the route-two tilt draw keys on the case's place
  in the full list, so a subset run draws what the full run draws.  Equal for the full run.  The `std` column of
  `wp5_rebaseline_walls` and `wp5_rebaseline_walls_exit` is 0.5 % low against this code until they are rerun (about 5 h each).

**Changes that move nothing**

* **L-05:** `tss.studies.jobs` (`write_json`, `save_pickle_once`, `resume_key`) replaces eight copies; `provenance.resume_key`
  is the commit on a clean tree and adds a hash of the uncommitted diff on a dirty one, so a non-strict run resumed after an
  edit no longer reuses parts from the older code.
* **L-06:** the runner records the seeds named in a study's block and metrics, 20 studies record their own, and
  `test_study_seeds.py` fails for a study that draws at random and records none.
* **L-12:** all 96 commits named in `data/reference/*/manifest.json` resolve in the full history (the 44 of the review were a
  shallow clone).
* **L-13:** `tss figure list` and `tss figure <name>` say whether a figure reads re-baselined or earlier pins.
* **A-L01:** `RFCanceller.from_config` defaults `retune` to `track`, as the class does.
* **A-L07:** the quantiser limit is the largest code of its grid (`full_scale - step`), not `full_scale - step/2`.  This changes a
  sample only where the converter saturates.
* **B-L02:** `bias_budget_m` states that `mu_sat` is taken as 1.
* **C-L08:** `wp5_route_one` summaries add `mean_error_mps` beside `bias_mps`.

**Found by the full run on Andrew's PC (20 December 2026)**

* A-L11 above moved five pinned scored runs; reverted (see its entry).
* `test_wp6_field_model_budget` had failed since the study defaults were repointed to the `wp5_rebaseline_*` pins (batch four): the
  study now reads `wp5_rebaseline_coverage_terms_off`, so the test's expected shares are that pin's (0.9132, 0.6503, 0.6036,
  0.4547, equal to `wp5_rebaseline_field_model_budget`).  The test is updated; no pin changes.
* `test_wp5_halo_fading.py::test_a_slice_of_the_m3_set_is_unchanged` fails since A-H01 (second batch): it compares a fading-on job
  sample for sample with `wp5_route_one_follow`, and the fading is now drawn from a keyed stream, so the samples differ (the
  pin matches in distribution).  Held for Andrew: re-pin `wp5_route_one_follow` with the new stream, or retire the test.
* `test_requirements_catalog.py::test_the_catalogue_matches_the_workbook_on_this_machine` fails on the PC because the
  `TSS_SRM_RevH.xlsx` there is not the committed one (its hash differs from the one the catalogue was generated from).

## Constants bundled with a sheet rerun (20 December 2026)

Andrew's instruction of 20 December: bundle the held constant duplicates with the sheet rerun and run it at 22:00.

* **`sheet_echo.EARTH_RADIUS_M`** is `tss.constants.R_EARTH_M` (6371.0 km, was 6371.2 km, 3e-5 lower).  It sets the dipole curvature
  radius of the sheet and so the sheet geometry of `wp5_sheet` (and `field_aligned_verify`, which has no pin).
* **`wp5_sheet` meridian share** takes the period from `tss.platform.orbits` (`RE`, `MU`; the period is 0.15 % longer than the
  study's own 6371 km orbit gave).
* **Kept on purpose:** `80.6` in `wp4_campaign` and `wp4_dispersion` (the ionosonde convention, 2e-4 below `PLASMA_CONST**2`; the
  Phase 0 baseline of `test_clutter` was made with it, so changing it re-defines Phase 0), and the spherical latitude of the
  platform and the sheet orbit share (`platform/orbits.py` states the 0.19 degree difference from geodetic).
* **Rerun:** step `sheet_constants` of `scripts/pin_rebaseline.py` (`--only sheet_constants`, strict, about 2 h at 9 processes; the
  first sheet pin took 1 h 50 min) pins to `data/reference/wp5_rebaseline_sheet_constants`.  `wp5_rebaseline_sheet` is not replaced.
  Which TV sheet numbers move is below.
* **Result** (strict, 22:18, 114.7 min, 367 jobs, none failed; commit `c1536a9`).  Against `wp5_rebaseline_sheet`: the same 14,482 rows
  on every key.  The noise-free `grid` and `plasma` blocks and the `false_accept` block did not change (`false_accept.csv` and
  `window.csv` are identical, every echo configuration still has 0 accepts), so the radius and period changes did not move any
  noise-free number.  Only the `robust` block (12,672 rows, with fading and noise) differs: `accepted` in 1,243 rows (true
  1,638 to 1,749), `accepted_wide` in 2,143 (2,901 to 3,166), `drift_mps` median change 4.8 m/s (90th percentile 53 m/s, largest
  594 m/s), `range_m` median change 261 m (largest 5.2 km); `truth_mps` moves by 1e-8 m/s.
* **Why the noisy rows differ.**  The old pin was made on 17 December.  The fading stream was keyed on 19 December (A-H01), so a
  fading-on run draws different fading values for the same seed, and every robust cell with a few accepts of 16 moves by one or
  two counts (for example `igrf` link at tau 0.5, 0 of 16 to 1 of 16).  The unchanged noise-free blocks are the evidence that
  the constants are not the cause.  Settled on 21 December: the old constants on the new fading stream (`a596cd7`, strict, 115 min,
  not pinned) differ from `wp5_rebaseline_sheet_constants` in 17 of 12,672 noisy rows on `accepted` and 20 on `accepted_wide`,
  and from `wp5_rebaseline_sheet` in 1,232 and 2,123, with identical `grid`, `false_accept` and `plasma` acceptances in all three.
  The keyed fading stream moved the noisy block; the constants moved 39 acceptance-edge rows.
* **Headline numbers, old and new:** noise-free accepted 93 of 147 both; phi given, largest error 13.22 m/s both; false accepts all
  0 both; share of the reference orbit inside the window, phi 5 deg goal 11.4 % and 11.6 %, threshold 26.9 % both, phi 10 deg
  goal 1.1 % both, threshold 7.6 % and 7.7 %; median heading off the meridian 15.5 and 15.4 deg.
* **For the Technical Volume:** the tables built from the 16-seed robust cells (accepts, bias, rms, max) move by the counts above
  and should be refreshed from `wp5_rebaseline_sheet_constants` if it is adopted; the noise-free, false-accept, window and
  angle-accuracy tables do not move beyond the 0.1 to 0.2 point of the orbit shares.
* **TV refresh (21 December):** `data/reference/wp5_rebaseline_sheet_constants/analysis/` holds the derived tables (made with
  `scripts/wp5_sheet_tables.py`), the figure `c3_sheet_branch` reads this pin (its label in `tss figure list` is now `rebaselined`),
  and `test_wp5_sheet_tables_script.py` checks both sheet pins.  The Technical Volume subsection "sheet signal" of `tv_c3.tex`
  (`tab:c3sheetavail`, `fig:c3sheetbranch`, the orbit shares, the fading and compact-read counts, the field-model sensitivities)
  was refreshed in the Dissertation repository on branch `claude/tv-sheet-refresh`.

## A-L11 and the references of five slow tests (21 December 2026)

Andrew, 21 December: "Implement A-L11 fix first, then repin both it and the Halo slice test."

* **A-L11 (done).**  `lamina_thicknesses_magnetoionic_m` iterates the pair (thickness, field at the lamina's mid height) to a relative
  tolerance of 1e-12 (about three passes, at most 20) instead of correcting once.  New test
  `test_magnetoionic_round_trip_is_exact_when_the_field_changes_with_height` fails on the old code and passes on the new.
* **Full suite on Andrew's PC** (aa617a6, 48 min 46 s serial): 2211 passed, 7 failed.  Five are pinned scores that A-L11 moves by 1e-6 to
  1e-5 relative (the Phase 0 baseline of `test_clutter`, `test_tracker_freeze[mid_day_max-1-on]`, three cases of `test_wp6_campaign`),
  one is the halo slice test (A-H01, since 19 December), one is the catalogue test against Andrew's old workbook copy (needs a pull of the
  Dissertation master).
* **Re-made, new folders, nothing replaced** (steps `lam_*` of `scripts/pin_rebaseline.py`, `scripts/pin_tracker_choice_slice.py`,
  strict, on the simulator after A-L11 and A-H01, 14.5 to 14.6 min for each campaign): `wp5_rebaseline_lam_phase0_baseline` (30 runs),
  `wp5_rebaseline_lam_legacy_campaign`, `_lam_both_campaign`, `_lam_start_fix_campaign` (860 runs each), `wp5_rebaseline_lam_route_one_halo_slice`
  (one Monte Carlo job of `wp5_route_one`), `wp5_rebaseline_tracker_choice_slice_relaxed060_low` (60 Chapman rows and 2 ISIS-1 rows).  The
  five tests read these.  The older folders (`wp4_baseline`, `wp6_baseline`, `trk_both_campaign`, `wp6_start_fix_campaign`,
  `wp5_tracker_choice_full_relaxed060_low`, `wp5_route_one_follow`) stay as the cited records.
* **Measured shifts, new against old.**  Phase 0 baseline: `sci05` at most 1.0e-6 absolute, `sci07_m` at most 1.1 cm (1e-7 relative).  Tracker
  Chapman rows: `sci05` at most 1.5e-5 relative, `sci07_m` at most 2.7e-5 relative (3.9 cm), no verdict changed.  The three campaigns:
  the clutter-off rows move by about 1e-6 relative (median 1.5e-6 to 2.5e-6), the effect of A-L11.  The clutter-on rows (106 to 109 of 860
  in each) move by much more, up to 34 times in `sci05`, because the old campaigns were made on the earlier simulator
  (`row_jitter` 0, no echo Doppler; `config.py` preset `legacy` against `rebaseline`) and the new ones on the current defaults.  So the new
  campaign folders are references for the one clutter-off run the test compares (`chapman:high_night:4:off`), not replacements for the
  old campaigns as records, and a table that cites a clutter-on row of the old folders does not move.
* **Halo slice job.**  Same job, new stream: peak contrast 9.18 against 50.97 (10 dB) and 293 against 1078 (link), the estimators now form
  at the link level (drift 76.6, 86.1 and 38.3 m/s) where the old set gave NaN; `snr_db` agrees to 3e-4 relative.  A single job shows
  agreement in distribution only.  The full M3 set (12 h 32 min) and the full tracker choice were not re-run.
* **ISIS-1 file for runs on a clean branch:** since M-08 `local_ne_path` does not search `Dissertation\ISISValidation`; set `TSS_ISIS_NE`
  to `C:\Users\Andrew\PhD\Dissertation\ISISValidation\isis1_ne.asc` (its SHA-256 equals the one in the old tracker-choice manifest).

## WP5 close-out: gates G3 and G4 closed (24 December 2026)

**WP5 is complete.  Gates G3 and G4 are closed, with SCI-01 not verified on ISIS data and carried as an open risk.**

* **Andrew, 24 December 2026, 20:25 UTC:** "Close G3 and G4, I would like better confirmation that our algorithms are accurate,
  but it appears we've gone as far a practical with available data."  This replaces the condition of 21 December.
* **Andrew, 21 December 2026, 23:55 UTC (superseded as to the condition):** "G3 and G4 can be closed with all
  recommendations accepted, pending the effort running now to test SCI-01 against empirical data."  The recommendations were
  accepted that day; the condition, the SCI-01 test against radar, has since been run in another thread.
* **SCI-01 is not verified on ISIS data.**  Against incoherent-scatter radar the peak height error stayed well above the
  20 km target.  It is a limit of the archived ISIS records and not a statement about the instrument of this work.  Carried as
  an open risk.  Evidence: Technical Volume subsection "Radar Test on ISIS Ionograms and the Limit of the Archive"
  (`sec:wp6isrlimit`, Dissertation PR 85).
* **The item-level cards of 18 December 2026** (G3 items 1A, 2B, 3A, 4B; G4 items on the SCI-23 verdict, the MIS-10 bound,
  the lag and Rev H in place) were answered that day.  Andrew said afterwards that they were not final; the closures of
  21 and 24 December settle them.  The dates below are the dates of the cards.
* **G3 item 4 changed.**  Andrew tapped 4B (null scan stays in WP5) on 18 December.  The recommendation was 4A (WP11).  He
  accepted the recommendations on 21 December and, asked which home stands, chose **4A: WP11** (card, 21 December 23:57 UTC).
  The study and its pin move to WP11 as its starting result.
* Decision notes: Dissertation `Plans/project-notes/WP5/` (G3 items 1 to 4, G4 items 1 to 4); the questions asked are in
  `Plans/G3_G4_decision_pack.md` and `Plans/G3_decision_sheet.md` (a record, left as written).

### Decisions (closed 24 December 2026)

* **G4: SCI-23 verdict "met on the main profile, conditional".**  Route two on depletion walls, with the mean of both edges
  and the tracker's trace as the verdict estimator, meets the SCI-23 threshold (50 m/s) on the equatorial evening at the
  6.6 to 10 min of MIS-10 (74, 38 and 33 m/s at 4.4, 8.7 and 10 min), does not meet it on the pool of six ionospheres (117,
  59 and 51 m/s; 10.3 min would be needed), and does not meet the goal (25 m/s: about 13 min needed on the equatorial
  evening, beyond the SCI-24 bound).  The condition: smooth Chapman layers and a rigid depletion only, not demonstrated on
  measured profiles (the depletion screen flags 77.4 % of ISIS-1 runs, so it stays off).  The second reading of the trace
  gives 83, 42 and 37 m/s on the pool, which would meet the threshold at 8.7 and 10 min; it is reported beside the
  verdict and does not replace it.  Source: `Plans/G3_G4_decision_pack.md` section 2, Dissertation PR 59.
* **G4: MIS-10 window 6.6 to 10 min** (lower bound was 4.4 min; equatorial evening, both edges).  The 1 to 2 min drift-mode lag
  stays a **candidate, not adopted**.
* **G4: Rev H and the SRM amended in place** (section 4.5, 5.5, 6.2 and 6.5 of Rev H, the SRM cells for SCI-23 and MIS-10, a
  revision-history row; Dissertation branch `claude/revh-sci23-amend`, tss-sim branch `claude/srm-revh-sci23-amend`, PR
  72); the catalogue regenerated by `scripts/import_srm.py`.  No requirement ID, threshold, goal or sense changed.  Rule 4 of `CLAUDE.md` holds: the YAML is never edited by hand.
* **G3 item 1, option 1A: route one is claimed as a capability with limits**: a compact facet at signal level, where an
  echo forms and the tilt is inside `tab:c3tiltallow`; not for extended layers, sheets, or a rough patch with the facet's
  own power.  Before the claim a reduced re-run checked the pins on the re-baselined chain (PR 73): the M3 scene
  `A_plasma_5MHz_mu0.5_x0_v25` at 10 dB and the link SNR, without fading and at 0.5 s, 1,209 of 1,209 echoes identical to
  the pin; the tilt-map scenes `T_plasma_5MHz_mu0.5_t0_v25` and `_t1_v25` (0 and 1 degree), 906 of 906 identical.  Pins `data/reference/wp5_g3_check_m3` (strict at 9b74e30) and `wp5_g3_check_tiltmap` (34934cf).  The wording is
  "checked on the re-baselined chain at one scene and one point, reproduced the earlier pins"; the other cells were not
  re-run.
* **G3 item 2, option 2B: the tilt headline is the measured RMS with outliers, in quadrature with the bias**; the linear sum
  and the outlier-free value sit beside it (`tab:c3tiltalt`).  Source `data/reference/wp5_tilt_map` (609d94d).
* **G3 item 3, option 3A: rough patches and sheets are stated as limits.**  A read-only search found no measured sheet
  reflection amplitude at HF; candidates are in the Dissertation `bib_candidates/sheet_amplitude_2026-12-18.bib`.
* **G3 item 4, option 4A: the null scan moves to WP11** (card of 18 December: 4B; recommendation and closure of 21
  December: 4A).  Before the move, a pinned study on the re-baselined chain was run: `wp5_null_scan`
  (`docs/null-scan.md`, `data/reference/wp5_null_scan`, strict at bde1ef1; fading only, no oscillator, 1,600 jobs in
  116 s).  The Kalman estimator reads the along-track tilt to 3.9 to 29.6 m/s RMS (12.7 to 31.5 m/s with 0.1 degree RMS of
  attitude error) over 32 cells, inside the SCI-15 goal of 50 m/s, and reproduces the 24 November screening (23 to 26 m/s at
  20 dB, 8 to 9 at 30 dB).  The power and coherent estimators do not meet the goal everywhere.  The limits are unchanged:
  constant tilt over the dwell, the estimator told the true decorrelation time and SNR, no polarisation, oscillator or
  thermal noise, one scene and one dither rate.  The study and its pin are **transferred from WP5 to WP11** as its
  starting result.
* **Defaults frozen before the pins (13 to 16 December):** the tracker is `relaxed060_low` (relaxed limit 0.60 with
  `low_start`); the depletion screen and reader stay off (77.4 % ISIS-1 false alarms); `sheet_branch` stays a named option.

### What later work packages inherit

0. **SCI-01: not verified on ISIS data; an open risk.**  The radar test (24 December) left the peak height error well above
   the 20 km target.  Evidence and its limits: Technical Volume subsection "Radar Test on ISIS Ionograms and the Limit of the
   Archive" (`sec:wp6isrlimit`).  WP6 owns any further test; nothing is scoped here.
1. **A depletion detector for measured profiles.**  Not built.  The screen fails on ISIS-1 (77.4 % false alarms against the
   plan's 5 %), and an exploratory check says the premise, not the reading, is at fault.  SCI-23 stays "not demonstrated
   on measured profiles" until one exists (plan section 9).
2. **The null scan, now WP11's** (study `wp5_null_scan` and its pin transferred from WP5), **and its oscillator block**: not run.  The chain's receiver time with the INS-26 oscillator grows as the
   square of the sweep count (exponent 1.93; 2.2 s for 91 sweeps, 48 s for 451 on an idle machine, about 12 min
   extrapolated for a 40 s dwell, up to 55 min with 14 jobs running).  The cause is in `l2_instrument/impairments.py`
   (`tx_phase`, `_delayed`) and `leakage.py`, not traced.  Also untested: a wrong decorrelation time or a residual Doppler
   given to the estimator, the plasma's longitudinal field and O/X polarisation, the boom, and **a constant tilt over the
   40 s dwell** (the chain's extended plate is not a plane mirror: its delay walks by 159 us while the spacecraft covers
   304 km).
3. **A measured sheet amplitude.**  The sheet echo is about 0 dB per sweep at the link budget against about 20 dB the branch
   needs; the search found no measurement; the Alouette and ISIS duct-echo papers need a direct search.
4. **The rotation about B** of kilometre facets: no source (`docs/field-alignment.md`); a field-model dip error costs
   125 m/s per degree.
5. **The 45 Hz branch hop, stated honestly: the fix was checked on the stored tilt-map echoes, and a fresh signal-level
   run at 20 MHz has not confirmed it.**  With evenly spaced sweeps a drift and its image c f_rep / (2 f mu_sat) away give
   the same samples, so `joint_fading` returned either.  It was fixed on 13 December (PRs 61 to 63; commit e6d3790): it now
   reports the image inside +/- c f_rep / (4 f mu_sat).  The commit message records that on the tilt map at 20 MHz, 30 of 80
   rows at 1 degree had been on the image and now read the bias law, and that no echo at 3 to 10 MHz can change.  The
   `wp5_tilt_map` pin is the earlier run, from before the fix (18 of 50 draws hopped at 20 MHz, `mu_f` 0.8, 1 degree).  The
   G3 re-check used 5 MHz, where the fix changes nothing, so it does not test it.  A tilt-map rerun at 20 MHz would.
6. **Cells not re-run in the re-baseline**: route one at signal level (M3) except the one scene, the tilt map except the
   one point, the cross-track null, the sheet branch, the facet route two (P6b and its 10 dB case) and route one's budget.
   Their pins are the earlier ones; the drift tier was not changed by the re-baseline, and the two re-checks agree.
7. **SW-01, a field-free tidy**: carried on the close-out list by the coordinator.  I found no written description of it in
   this repository or the Plans, so it is recorded by name only.  It needs a one-line definition from Andrew.
8. **The one-row jitter finding** (exploratory, 17 December, 20 equatorial cases, not pinned): one row of range jitter
   carries the larger entry-edge error of P6c (25.0 km with it, 20.5 km with it off).  Nothing in the Technical Volume
   cites it.  A pinned study would be needed before it could be.
9. **Accepted, to be applied** (the G4 wording draft of 19 December 2026): Rev H, the SRM and the decision pack section 3
   were amended by Dissertation PR 69 (b22a91f); the coordinator schedules anything further.
10. **A rough patch with the facet's own power** is not caught by `ROUGH_PATCH_SUSPECT`; the 1 to 2 min drift-mode lag is a
   candidate for WP7.

## WP6 Phase 4: the lateral ray deviation (22 December 2026, done; apply-or-report decided 25 December, tilt default open)

* **Status: complete.**  Started on Andrew's "Start WP6 immediately" (22 December).  Branches: `claude/wp6-p4-lateral`
  (tss-sim), `claude/tv-wp6-p4-lateral` (Dissertation).  Plan: `..\Dissertation\Plans\WP6_plan.md`, P4.  Write-up, every
  choice and its reason, and the tables: `docs/error-budget.md`, last section.
* **The tracker follow-on F1 to F3 was not redone**: it is in the WP5 re-baseline (the tracker default is
  `relaxed060_low`, which includes `low_start`; see the sections of 14 to 16 December above).
* Built: `l1_propagation.magnetoionic.lateral_offset_m` (and `_vector_m`, `_ne_m`, `lateral_slope`), from Budden (1961)
  eqs. 13.43 and 13.44 (pages 246 to 248, read in `References\Budden1961.pdf`), as a distance on the ground (each step
  weighted by R/(R+z)); `l4_retrieval.lateral_offset` (`reflection_offset`, `gradient_bias_m`, flag), the unsigned bias
  term `lateral_gradient` and `flags["reflection_offset_m"]` behind `uncertainty.lateral_offset`, off by default;
  `scripts/matlab/wp6_p4_lateral_raytrace.m`; study `wp6_p4_lateral`, strict at 975cdd4 in `data/reference/wp6_p4_lateral`
  (4 s).  Tests: `test_lateral_offset.py` (written first, 91 failed on the empty module), `test_reflection_offset.py`,
  `test_wp6_p4_lateral.py`.
* Result: for a spacecraft the ordinary reflection point is equatorward of the point beneath it (3 to 19 km median over
  the levels and profiles, 35 km for the largest profile, 52 km at its deepest level, 40 deg N) and the extraordinary one
  poleward (2 to 10 km, up to 23 km).  Budden's text is the ground-sounder sense; the sign reverses for a spacecraft.
* PHaRLAP (15, 45, 70 deg N, IRI-2020 and IGRF-2020, 21 March 2026 12 UT, spacecraft 500 km, four frequencies a mode):
  uniform ionosphere, analytic over PHaRLAP 1.003 to 1.014 (O) and 1.013 to 1.039 (X), **6 of 6 rows within 10 %**;
  the first flat-Earth cut was 7 to 11 % high, and the cause (ground arc, R/(R+z)) was put in the definition, not a
  tolerance.  Full IRI 3-D grid: **0 of 6 within 10 %**; the grid's horizontal gradients shift the point by up to 1.8 km
  (O) and 11.8 km (X) at 15 deg N and 3.5 to 6.4 km at 45 and 70 deg N.  Not tuned; the exit criterion as written
  (IRI 3-D) is not met, the formula alone is.
* Gradient bound `|offset| tan(tilt)`, ordinary offset: at 1 deg 0.22 to 0.34 km median over the levels (0.7 to 0.9 km
  at the deepest level) at 30 to 70 deg; at 3 deg up to 1.0 km median and 2.7 km deepest (40 deg N).
* No TV number moved; section 7.2's third limit is replaced by these values (`tab:lateraloffset`, `tab:lateralbound`).
* **Decided (Andrew, 25 December 2026, 5:22 PM Denver): the offset is reported and not applied.**  His words: "For now report only on the gradient shifting the reflection point.  We can come back to a fix if needed later, but understanding the offset should be sufficient for now at least."  So (1) apply or report is closed as report-only, which is what is implemented, and (3) the IRI-3-D disagreement is accepted as understood (the 25 December follow-up, last section) with no measured-gradient run.  Nothing changes in code or pins, and a fix is not ruled out later.
* **Decided (Andrew, 26 December 2026):** (2) the default tilt of the bound is 10 deg (it was 1) and `lateral_offset` stays off; see the last section.  The 1 deg values above are those of the 22 December pin.
* Not checked: the fast suite was run on the branch (see the pull request); the PHaRLAP tier of L1 is still a stub, so
  the spot check is a script run by hand, one epoch, one longitude.
* Next: WP6 P6a and P6b (done, see the last section).

## WP6 Phase 6a: the budget tables for WP7 (22 December 2026, done)

* **Status: complete.**  Branch `claude/wp6-p6a-budget` (stacked on `claude/wp6-p4-lateral`, which is merged).  Write-up and
  every choice: `docs/error-budget.md`, last section.  Andrew's go for the 12-minute strict run came on the decision card
  (22 December, 01:24 UTC).
* Built: `l4_retrieval/budget_tables.py` and `error_budget.budget_table(config)`; eight configurations
  `config/configurations/wp7_a1_{900,1400}km_{5,10,20,40}m.yaml`; study `wp6_budget`, strict at e28852d in
  `data/reference/wp6_budget` (540 runs, 11.8 min).  A first strict run at bb371ea showed the lowest f_N band mixing cases
  inside and below the sweep; it was split at 0.33 MHz and the study run again (the first folder was removed before the
  second was committed, never pinned).
* Result: the control reproduces `wp5_rebaseline_coverage` (1118 of 1118 points); share of runs at SCI-05 (clutter on) 1.00 at
  500 km, 0.67 at 900 km (all four antennas), 0.20 to 0.33 at 1400 km; the cut that decides it is f_N at the spacecraft against
  the 0.33 MHz band edge.  The antenna length lowers the range sigma at 900 km from 2.9 to 0.33 km.
* Not covered: A2, orbit classes O1 to O3, ISIS-1 rows (use `wp5_rebaseline_coverage`), other altitudes and antennas.
* Tests: `test_budget_tables.py`, 20 passed, written after the code.  No cited number moves; no Technical Volume change.
* For Andrew: whether a TV table of the 900 and 1400 km budget is wanted; the 1400 km finding (start below the band edge) is
  for WP7 and the mission design.

## F4 diagnosis: the tracker on 46 ISIS-2 ionograms (22 December 2026, exploratory)

* Branch `claude/wp6-f4-stage-b`; note in `docs/tracker.md`, last section; script `scripts/wp6_f4_diagnose.py`; output in
  `results/wp6_f4_stage_b/` (git-ignored, not citable).  Tracker unchanged.
* 38 further ISIS-2 ionograms fetched with Andrew's yes of 15 December (8.5 MB; 46 on disk); the sidecars are committed.
* **Corrected 22 December (later): the 11.8 % was wrong.**  `trace_agreement` looked at the scan line above each TOPIST sample
  only, so half of the samples counted as off the grid.  Fixed (`wp6_scaled_f2.nearest_line`, test first).  Found within one
  cell: mean 24.1 %, median 21.5 %, 16 of 46 passes none, largest 70.0 %.  The pinned `wp5_rebaseline_scaled_f2` tracker csv
  has the old lookup and is not regenerated.  The first note's 707 of 707 count for the O and X order was circular and is withdrawn.
* For Andrew: an exit criterion for F4 is proposed in the note (50 % found at the median pass among others) and the O and X
  order as the first blocker, after a path-level look at where the track leaves TOPIST's.

## F4 blocker 3: the O and X order switch (22 December 2026, done; exit not met)

* Branch `claude/wp6-f4-blocker3` (from master, after the F4 diagnosis).  Write-up: `docs/tracker.md`, last section.
* Built: `TrackerSettings.xo_order` (`"o_beyond"` default = the frozen tracker, `"predicted"`; recorded only while on);
  `tests/unit/test_tracker_xo_order.py` (written first, 4 failing); `wp6_scaled_f2.nearest_line` and its test;
  exploratory `scripts/wp6_f4_path.py` and new variants in `scripts/wp6_f4_diagnose.py`.  With the switch off the chain is bit
  for bit as before (`wp6_campaign`, three profiles, two seeds, clutter on and off, compared on master and the branch).
* Reason: the X trace the tracker's own forward model implies from TOPIST's O profile is the farther one at 54 % of the samples
  (81 % above 2.4 MHz); the tracker forces O beyond X.
* Result on the 46 passes, against the exit lines: median found 15.3 % (needed 50 %; 21.5 % as built), lower quartile 0 %
  (25 %), tracked O above TOPIST's top 86.6 % (at most 20 %), f_N within 10 % in 2.2 % of passes (60 %), cusp foF2 within 15 %
  in 7.5 % (60 %).  None met.  29 % of TOPIST's samples lie below the tracker's first O sample: the late start is the largest
  loss.  Nothing was tuned on the 46 passes.
* For Andrew: the exit criterion was set on a wrong baseline (11.5 %, now 21.5 %); next in code, the start (blocker 1), then the
  stop (2), each behind its own switch.
* Not checked: the fast suite (run the tracker tests only: 83 passed); the switch is not used by the FMCW chain.

## F4 blocker 1: the late start and `streak_bridge` (22 December 2026, done; exit not met)

* Branch `claude/wp6-f4-start` (from `claude/wp6-f4-blocker3`).  Write-up: `docs/tracker.md`, last section.
* Cause: 41 % of the columns between TOPIST's first O sample and the tracker's first are ringing columns, which the search
  leaves out; a path may skip only `max_gap` (3), so a longer run ends it.  Start costs, the start range and the rise limit change nothing.
* Built: `TrackerSettings.streak_bridge` (off by default; ringing columns cost no gap, are not counted against `max_gap`, count as soundings
  for the rise limit); `tests/unit/test_tracker_streak_bridge.py` (5 failing first); `scripts/wp6_f4_start_cause.py`; new
  variants in `scripts/wp6_f4_diagnose.py`.  Bit for bit with it off (`wp6_campaign`, 3 profiles, 2 seeds, clutter on and off).
* Result on the 46 passes (exploratory, optimistic): median found 29.2 % with `xo_order` and `streak_bridge` (26.6 % with the bridge alone; 21.5 %
  as built; needed 50 %), lower quartile 1.9 % (25 %), tracked O above TOPIST's top 70.6 % (at most 20 %), f_N within 10 % 2.2 % (60 %),
  foF2 within 15 % 7.3 % (60 %).  None met.  The f_N line is the onboard prior, untouched; the stop lines are blocker 2.
* Next: the f_N prior (first column in 27 of 46 passes), the ten passes still with none; the stop is the SCI-01 thread's `trace_end`.

* F4 blocker 1, the rest (22 December 2026): the f_N prior stays at 0.52 MHz in 40 of 46 passes (ratio 0.45 to TOPIST's f_N, within 10 % in 2 %).
  A narrow-echo filter and a fixed-range-line filter on the trace floor did not move it; the switch written for it (`floor_narrow_m`) was
  identical to `xo_bridge` on every pass and was removed.  The ten passes with none all start the tracked O at the first column, lie
  on the nearer ridge and have short TOPIST traces; see `docs/tracker.md`.

* F4, the f_N prior (22 December 2026, Andrew: "Keep going, new f_N prior"): `fn_prior="moving_trace"` (off by default; a chain of `start_steps`
  rising steps through narrow cells replaces the trace floor where one is found; tests first, bit for bit with the default).  46 passes with
  `xo_order` and `streak_bridge`: median found 36.2 % (29.2 % without), lower quartile 1.9 %, f_N within 10 % in 8.7 % (2.2 %), above-top 75.0 %,
  foF2 7.3 %.  The median is not monotone in the chain length (4, 8, 12: 36.2, 25.9, 37.1 %).  An f_N within 10 % cannot be read from the
  trace start (TOPIST's first O is 1.33 f_N) and the resonance lines are too dense to read (7 of 45 with an oracle start), so the f_N line is out
  of reach of a start rule.  See `docs/tracker.md`.

## F4 closed (23 December 2026): a documented limit, no exit line met

Andrew chose "Redefine f_N line, then close" (23 December).  Branch `claude/wp6-f4-close` (from master, with `claude/trace-end-default`, PR 96, merged in because master has no `trace_end`).

* The f_N line is now the tracker's lowest O frequency against TOPIST's **first O sample**, within 10 % in at least 60 % of passes (TOPIST's first O is a median 1.33 f_N, so an f_N line cannot be met from a trace start).  The other four lines stand.
* New study `wp6_f4_stage_b` (`tests/unit/test_wp6_f4_stage_b.py`, figure `wp6_f4_stage_b`), pinned strict at 6d66f1e in `data/reference/wp6_f4_stage_b` (368 runs, 1.3 min).  Eight rows, 46 passes; the scoring lookup fix is in.
* **Result: 0 of 5 lines met in all eight rows.**  Best median found share 36.2 % (50 %), lower quartile 1.9 % (25 %), tracked O above TOPIST's top 70.6 % (20 %), start within 10 % 32.6 % (60 %; the streak bridge starts at the first column in 44 of 46 passes, 4.3 %), cusp foF2 within 15 % 10.3 % (60 %).  `trace_end` trims the overshoot by 3 to 4 points and the foF2 ratio from 2.3 to 2.1 and changes nothing else.
* All switches stay off by default; the adapter keeps `trace_end` off; no pinned result changed.  Optimistic numbers: designed on the same 46 passes.
* Open, not part of this close: an ISR coincidence search (SCI-01 thread) may give a truth independent of TOPIST.
* Technical Volume: `tab:f4blockers` and the exit-line sentences to the pinned numbers, in the Dissertation repo on `claude/tv-wp6-f4-close`.

## The peak fit uses 8 points (2026-12-22)

`tss.l4_retrieval.peak` `n_fit` is 8, not 12 (Andrew, 22 December 2026).  The pinned peak results were **not** rerun: they
and the Technical Volume numbers from them (`tab:wp6peak`, `fig:wp6peak`, `tab:wp6scaledf2`) still describe 12.  The list
is in `data/reference/README.md`.  Rerun them once the other retrieval changes are settled.

## The O trace is cut before the cusp fit (2026-12-22)

`TrackerSettings.trace_end` is on by default, with `trace_end_max_cut` 0.15 (Andrew, 22 December 2026).  It lowers the
peak errors on ISIS-1 passes not used to choose it and leaves the SCI-05 and SCI-07 scores as they were (exploratory;
`docs/tracker.md`, last section).  The ISIS-2 adapter keeps it off, because on a synthetic ionogram with a known trace it
removes correct O trace.  The pinned results, the installed calibration tables and the TV numbers were **not**
rerun: they describe the tracker without the cut.  The list is in `data/reference/README.md`, with the `n_fit` one.

## B-M05: the coverage of the fading fit's sigma, measured from the M3 pin (22 December 2026)

* **Not a run.**  `scripts/wp5_sigma_coverage.py` reads `data/reference/wp5_route_one_follow` (nothing under `data/reference`
  is written) and counts how many errors of the formed `joint_fading` echoes, with fading, fall within the echo's own stated
  sigma.  Untilted facets, Monte Carlo block.  Table and limits: `docs/drift-tier.md` section 26, last subsection.
* **Result:** within 1 sigma 0.60 +/- 0.02 at 10 dB (679 echoes) and 0.65 +/- 0.01 at 20 dB (1,249), against 0.68 for a
  calibrated sigma; within 2 sigma 0.88 to 0.92 against 0.95.  The RMS error is about twice the median stated sigma.
* **For citing `sigma_median_mps`:** cite the RMS error against truth.  If the median sigma is quoted, say what it is and give
  the coverage beside it.
* **Limits:** pooled over the M3 scenes, compact untilted facets, not the operating point of the code review's check; the pin
  predates A-H01 (keyed fading stream), which does not change the coverage in kind.
* **Open:** a targeted run at the section 26 operating point is available if Andrew wants it (hours; his yes first).  No
  default, pin or cited number changed.

## The O/X tracker work (2026-12-23, branch `claude/project-thread-5rlomw`; Andrew's three steps)

* **Switches, all off by default** (`tss.l3_signal.tracker`): `ox_pair` (pair the O and X traces by one profile and the field,
  `tss.l3_signal.ox_pair`), `ox_switch_cost` / `ox_switch_cells` (a cost on a hop of more than 3 cells with no gap behind it).  With
  `ox_pair` on, `info["ox_ambiguous"]` flags an ionogram whose O and X cannot be told apart.
* **Study `ox_jump_sort`** (`partial`, not pinned; runs in `C:\Users\Andrew\PhD\runs\ox_step1` and `ox_step2`): sorts the jumps of the
  tracked O path into ox, multiple, two_echoes, other_echo, clutter.  The radar echo ends were read by eye by Claude, not Andrew.
* **Result on the 46 ISIS-2 passes** (design set): `ox_pair` raises the found share from 0.33 to 0.39 (median 0.36 to 0.46) and
  lowers the share on TOPIST's X trace from 0.25 to 0.16; the switching cost does not help.  Details: `docs/tracker.md`, last section.
* **No default, pin or cited number changed.**  Nothing in `data/reference` was touched.
* **Open:** whether to turn `ox_pair` on in the census tracker, and a better test than one profile for passes where the two traces
  do not fit it.

## Pass-level O/X decision (2026-12-23, branch `claude/ox-pass-level`, off by default)

* `tss.l3_signal.ox_pass.track_runs` pools the one-profile tests over a run of consecutive ISIS ionograms and forces the run's answer
  (`ox_pair_force`) on members that disagree or did not decide.  Not a tracker switch; nothing changes by default.
* **No evidence of gain yet.**  The 0.33 to 0.39 of `ox_pair` was measured on the 46 passes used for the design; no held-out TOPIST pass
  with an image is on this machine.  On the 170 radar ionograms (29 runs) deciding ionograms never disagree within a run, and pooling
  settles 18 more ionograms, but the radar share-on-other-echo measure does not move (median 0.25 to 0.23) and it is not independent of the choice.
* **Held-out result (23 Dec, second TOPIST sample, 49 new passes, 160 files and 100 ionograms fetched on Andrew's yes):** `ox_pair` does not gain on passes it was not designed on: found 0.362 to 0.343 (interval -0.043 to +0.003), 2 passes better, 8 worse.  Pooling over a run adds +0.003.  The one-profile decision itself names TOPIST's O correctly in 10 of 11 (held-out) and 12 of 13 (design) ionograms; the loss comes from rebuilding a path that was already right.  The design-set gain of 0.33 to 0.39 is not to be cited.  `scripts/ox_heldout.py`, `docs/tracker.md`, `docs/figures/ox_pair_heldout.png`; data in `spdf_topist/files_b` and `os2_b` (git-ignored).  Both stay off.
* **Narrower form, `ox_pair_swap` (branch `claude/ox-pair-swap`, off):** keeps the tracker's paths except where the tracked O is on the other echo.  Not held out (the idea came from the 49 passes).  Found share, off to swap: 0.330 to 0.398 on the 46 first-sample passes, 0.362 to 0.355 on the 49 second-sample passes (difference -0.006, interval -0.024 to +0.012); no gain shown on a pass it was not designed on.  About 55 independent passes (about 80 runs of 3 consecutive files, 240 TOPIST files, 150 ionograms, 30 MB) would show a gain of 0.05; none was fetched.  Off.
* **Repair of the rebuild and the X path (24 Dec, branch `claude/ox-pair-repair`, stacked on `claude/ox-pair-swap`; off; not held out):** two switches, `ox_pair_keep` (blank nothing) and `ox_pair_tracked` (curves from the tracked samples only).  `keep` recovers part of the O loss but gives no O gain on the second sample (-0.009); `tracked` removes the gain with the damage (-0.005).  The X path gains on both samples: with `ox_pair=True, ox_pair_keep=True` the share of TOPIST's X samples found goes 0.178 to 0.324 up to the O peak (24 passes better, none worse) and the tracked X samples on TOPIST's X 0.33 to 0.47; 0.37 of TOPIST's X samples still have no tracked X.  The tracked paths hold 3 times as many O samples as TOPIST's O trace, 70 % beyond its two ends.  `scripts/ox_xo_score.py`, `scripts/ox_xo_figure.py`, `docs/tracker.md`, `docs/figures/ox_xo_score.png`.
* **Hand-over of X above the end of O (24 Dec, branch `claude/ox-handoff`; not held out; nothing added to the tracker):** if the end of O were known, giving the tracked O samples above it to X would lift the X found above TOPIST's O top from 0.26 to 0.68 (the echo is tracked, under the wrong name).  Two in-flight rules for the end: the last column of the chosen O curve (no effect, the curve runs as long as the tracked path) and a scan by profile (cut within 0.5 MHz of TOPIST's top in 15 of 67 passes; X above the top 0.260 to 0.309 but O found 0.430 to 0.366 and 22.7 % of the true O samples found before are lost).  Does not work; `scripts/ox_handoff_study.py`, `docs/tracker.md`.
* **Open:** whether a third sample is worth fetching for the swap form (Andrew's call); whether `ox_pair` stays as an optional switch (recommendation: keep it, off).

## No trace where there is no echo (2026-12-23, branch `claude/no-echo-reject`)

* **Switch `no_echo_reject`, off by default** (`tss.l3_signal.tracker`): no trace and no foF2 where the O path has no run
  of 5 samples at 20 dB beyond 200 km.  Study `isr_no_echo` (`partial`, pinned, strict at 74a3168).
* **Result:** with the F4 switches and peak stop it rejects 0 of 106 radar-set ionograms with an echo and 34 of 45 without
  (10 of 18 on the test half).  On the default tracker it also rejects 46 with an echo, where the path mostly missed it.
  Details: `docs/tracker.md`, last section.  No default or cited number changed.


## The whole-ionogram fit, a checker (2026-12-24, branch `claude/project-thread-plz5nw`; Andrew's decision)

* **Decision (Andrew, 24 December 2026):** the layered tracker and layer-by-layer retrieval stay the default, because the instrument is aimed
  at fine structure and at oblique echoes in a constellation.  The whole-ionogram fit is a second checker that helps show where the layered
  result may be wrong.  It does not replace or silently correct it.
* **Built (off by default, not in the pipeline):** `tss.l4_retrieval.whole_fit` (`fit_whole_ionogram`, `compare_with_layered`), tests
  `tests/unit/test_whole_fit.py` (11), scripts `scripts/wif_topist_radar.py` and `scripts/wif_scenes.py`, `docs/whole-fit.md`.
* **Where the layered retrieval loses accuracy on TOPIST's traces (exploratory, not citable):** the X trace is unused.  The scaled O trace
  reaches a median 0.53 of foF2 and the X trace 0.94.  The peak step on TOPIST's exact profile cut at the X reach gives hmF2 31 km (24 km
  low) against radar, cut at the O reach 65 km low.  TOPIST's own hmF2 (54 km) is no better than a constant guess from the other passes
  (54 km).
* **Whole fit:** 31 km (pass median, O and X, foF2 prior) against 106 km for the layered retrieval of the same traces; 36 against 49 km
  on 60 scenes with a known peak.  As a detector of a wrong layered peak it is weak (49 % sensitivity at 28 % false alarm for a 70 km tolerance).
* **Structure scenes (24 Dec, exploratory, `scripts/wif_structure.py`, 16 scenes each):** with a ledge or a depletion the layered levels are within 1 km and the
  checker never says `differ` (0 of 64), but its own peak is worse (62 to 73 km on three of four cases).  A cross-mode test (the X trace the layered profile predicts against the observed X trace)
  is clean on real structure and fails on an oblique echo (100 %) and an O/X swap (62 %).  A tilt is seen by neither.
* **Tracker output on the radar cases (24 Dec, exploratory, `scripts/wif_radar_tracker.py`, F4 tracker, 126 ionograms, 25 passes):** `fit_poor` on all 126 (median chi2 per dof 1,200),
  with the tracker's cusp foF2 as the prior and without.  Peak hmF2 138 km (layered) and 162 km (checker); levels 0.57 and 0.47 in ln n_e.  The tracker paths are not one smooth profile, so the checker cannot check them yet.
* **Cross-mode test (24 Dec, exploratory, `tss.l4_retrieval.cross_mode`, off by default, `docs/whole-fit.md`):** the X trace that the O-only layered profile predicts against the observed X trace.  Says `cannot_check` when the profile used X (`use_x`), when fewer than 12 X samples reflect inside the measured levels, or when the X trace is scattered.  Scenes (16 each): consistent on 59 of 64 real-structure runs and all 16 tilt runs, inconsistent on all 16 oblique and 10 of 16 O/X-swap runs.  TOPIST's scaled traces: 22 of 29 inconsistent at 15 km, 16 at 100 km, 6 cannot check, because the scaled O and X traces are inconsistent with one profile by tens to hundreds of km (TOPIST's own profile reproduces its X trace to 9 to 60 km).  A limit set on simulated traces is too tight for real ones.  Tracker output (126 radar-coincident ionograms, F4 tracker): 62 `cannot_check` (scattered X path), 0 consistent, 64 inconsistent at 15 km (median X difference 57 km, 55 % over 50 km, 29 % over 100 km); it does not predict the layered peak error against radar (correlation -0.15).
* **Why TOPIST's scaled O and X disagree (24 Dec, exploratory, `scripts/ox_disagree.py`, `ox_profiles.py`, 29 ISIS-2 ionograms):** our X group index matches d(f mu)/df of Appleton-Hartree to 1e-6; against TOPIST's own profile X is explained (+4 km, |res| 24 km) and O is not (-22 km, field-dependent: -47 km at f_H/f 0.4 to 0.7); a field-free lamination of the scaled O trace lies on TOPIST's profile, ours with the field 66 km above it; the X trace supports TOPIST's profile (36 km) over any O-only profile (67 to 81 km, X longer by 73 km); no tilt (obs/pred 0.98, 1.00); offsets untested.  The X forward model is not the cause.  See `docs/whole-fit.md`.  **Update, PHaRLAP and IGRF checks (24 Dec):** a PHaRLAP `raytrace_3d` case at 1,400 km (45 deg N, Chapman foF2 3.5 MHz, hmF2 300 km, `scripts/matlab/wif_pharlap_ox.m`, `scripts/wif_pharlap_check.py`) matches our O and X group ranges within 1.6 km for O (0.14 %) and 0.6 km for X (0.04 %), f_H/f 0.3 to 0.75 (O to beyond 1), and 4.6 km at most for a 200 km scale height; our field-aware O lamination returns the PHaRLAP layer to a median 2.0 km (field-free: 53 km low) and the X trace predicted from it agrees to 0.7 km.  IGRF in place of TOPIST's field changes nothing (f_H 0.6 %, angle 0.1 deg).  So the fault is not in our X model, our O inversion or the field model; the scaled O and X do not fit one profile better than about 35 km, and TOPIST's treatment of the field for O is not documented in the pages read (Jackson's method uses the real field and inverts X).  No first-sample sign of a Z mislabel (O never starts below f_N), but no Z model was run.
* **Open:** clean the traces (above penetration, one-mode strays, O/X pairing) and rerun the radar cases; set the `fit_poor` threshold with the model error in the sigma; hold out radar cases before choosing between forms.  Once the layered
  retrieval uses X (thread "Add X trace to layered retrieval") the two share inputs and agreement is weaker evidence.
* **No default, pin or cited number changed.**

## The X trace in the layered retrieval (2026-12-24, branch `claude/project-thread-d4f6pq`; Andrew: "Yes, add X")

* **Switch `use_x` on `LaminationRetrieval`, off by default** (with `x_stop_frac` 0.97 of the tracker's cusp foF2): O and X samples
  inverted together, each sample a reflection level (O at `f`, X at `sqrt(f (f - f_H))`), `tss.l1_propagation.lamination_ox`.  The
  propagated uncertainty refuses such a profile.  Tests: `tests/unit/test_lamination_ox.py` (17).  The whole-ionogram checker
  (`whole_fit.py`, another thread) keeps its own forward model.
* **Found by the known-truth test:** the X row needs the gyrofrequency linear across each lamina; held constant it left 5 to 14 km.
* **Results** (exploratory, `docs/error-budget.md` last section; `scripts/x_trace_check.py`, `scripts/x_trace_radar.py`): synthetic
  scenes, the X trace takes the highest level from 0.52 to 0.93 of foF2 and the peak fit's hmF2 error from -84 to -34 km; on TOPIST's
  correctly labelled traces (28 ionograms, 7 passes) hmF2 less radar goes from -110 km (absolute 110, interval 93 to 149) to -18 km
  (absolute 31, interval 25 to 44), which is not better than a constant guess (19 km) because the radar hmF2 varies little; through
  our tracker's O and X columns there is **no gain** (O only 39, O and X 61 km absolute median, 19 passes), because only 54 to 66 %
  of the X column lies on TOPIST's X trace.
* **No default, pin or cited number changed.**  Open: whether to turn it on (not before the X column is better), what would make
  the X column good enough.

## Cleaning the scattered paths: ceiling test, no switch built (2026-12-24, branch `claude/path-cleanup`; Andrew: "Yes. clean up the scattered paths")

* **Question:** how much could a clean-up of the tracked paths give for the radar peak, the whole-ionogram checker and the use of X?  `docs/tracker.md`,
  last section; scripts `path_cleanup_score.py`, `path_cleanup_figure.py`, `path_cleanup_proto.py`; figure `docs/figures/path_cleanup_examples.png`.
* **On the 170 radar-coincident ionograms** (pinned census classes) 63 reach 0.85 foF2, 35 end lower, 38 show no echo, 15 have a short sweep and 19 no frequencies;
  the layered hmF2 error is 94.5 km on the 58 reaching ones with an estimate (pair), 218, 289 and 268 km on the others, so 68 of the 126 cannot give a peak.
  Only 2.7 % of tracked O samples are above the radar foF2.  Score the checker on the 63 and reject the no-echo ones (`no_echo_reject`).
* **Ceiling (28 ionograms with TOPIST traces, 7 passes, not held out):** removing every sample not on TOPIST's traces gives no consistent gain for O only,
  and for O and X only with a good foF2 prior (86 to 48 km with TOPIST's, 90 to 60 km with the radar's); with the tracker's own cusp foF2 it gives none.
  Blind rules (spike filter, weak samples, fragments, X off the X predicted from O) recover little; the best, X more than 30 to 50 km from the prediction, helps the 28 and is neutral on all 126.
* **Nothing added to the tracker; no default, pin or cited number changed.**  Open: the checker needs the 63-ionogram test set; the foF2 prior and the peak model are the limits, not the paths.

## WP12 P1: the 0.33 MHz sky bracket through the link budget (2026-12-24, branch `claude/project-thread-f3a858`; Andrew: "Start 2 and 3 now")

* **Study `sky_noise_bracket`** (`src/tss/studies/sky_noise_bracket.py`, tests `tests/unit/test_sky_noise_bracket.py`, pin `data/reference/sky_noise_bracket`, strict at 4b8b236): the sky bracket 1e7 to 4e7 K at 0.33 MHz (`Remaining_phases_plan.md` section 2, P1) through the short-dipole model and `link_budget` for 5, 10, 20 and 40 m.  Needed one addition to the budget, `SounderConfig.sky_temperature_override_k` (off by default, no number moves).
* **Result (sky-dominance margin, dB, at 1e7 K / Cane polar 2.57e7 K / 4e7 K):** 5 m -3.7 / +0.4 / +2.3; 10 m +4.8 / +8.9 / +10.8; 20 m +13.4 / +17.5 / +19.4; 40 m +22.0 / +26.1 / +28.0.  Only the 5 m dipole depends on the answer: it loses 5.2 dB of receive SNR at 1e7 K and 2.0 dB at 4e7 K, and it can tolerate a sky only 0.4 dB below Cane before a 3 dB penalty (10 m: 8.9 dB, 20 m: 17.4 dB, 40 m: 26.0 dB).  If the sky is 1e7 K from 0.33 to 0.6 MHz the 5 m dipole clears from 0.44 MHz upward.
* **Absolute SNR** (1 W, one dipole on each end, a night topside reflecting at 780 km seen from 900 km) is 18.7 / 15.9 dB for 5 m and 49.5 / 43.5 dB for 40 m at 1e7 / 4e7 K; it belongs to that geometry only.  A lower sky raises the SNR for every length, by less for the 5 m (2.8 dB across the bracket against 6.0 dB for the 40 m).
* **The Franklin and MacLean power law continued down gives 4.37e7 K at 0.33 MHz**, 0.4 dB above the top of the bracket.  The memo `WP12_sky_noise_recommendation.md` section 4 predates the 5 October antenna correction and quotes 3.5 dB for the 5 m on Cane; the code and the TV give +0.4 to +0.5 dB.
* **No default, pin or cited number changed.**  The TV text and table are in the Dissertation repository (`tv_instrument.tex`).  Open: T2 to T4 (Wind/WAVES reduction, AKR statistics, the ISIS-1 background) and the margin column in proposal section 3.7.4.

## WP2 P1: the PHaRLAP tier and the V2 check (2026-12-25, branch `claude/project-thread-y567t1`; Andrew: "Yes, start this work now")

* **Tier** `l1/raytrace` (`src/tss/l1_propagation/raytrace.py`, `matlab/tss/tss_raytrace_vertical.m`, tests `tests/unit/test_l1_raytrace.py`, 16): PHaRLAP 4.7.4 `raytrace_3d` at vertical incidence through the same state, field and collision frequency as `analytic`, O and X, through the file bridge (CSV, tag over the inputs, `docs/matlab-python-bridge.md`).  A missing ray file raises; there is no fallback to `analytic`.  Fans (`fan_half_angle_deg` above 0) raise `NotImplementedError`.  `analytic.two_way_gain_db` is now public and shared.
* **Study `wp2_raytrace_v2`** (`src/tss/studies/wp2_raytrace_v2.py`, tests `tests/unit/test_wp2_raytrace_v2.py`, figure `tss figure wp2_raytrace_v2`), pinned `data/reference/wp2_raytrace_v2_rule` (strict at eed2107, 36 cases: six Chapman classes at 0, 45, 70 deg and 500 km, 45 deg at 900 and 1400 km, plus six no-field controls; 48 frequencies each; the folder holds the requests, profiles, ray files and sidecars).  The check `analytic_vs_raytrace_group_delay` reads the pin and **passes** under Andrew's single rule (24 Dec 2026, "Single rule"): a row with an echo in both tiers agrees if its virtual range is within one range cell or its equivalent frequency shift is within one A1 step, min(0.05 f, 150 kHz) from INS-02, and the tiers agree on whether there is an echo.  All 2150 rows agree (984 O and 987 X with the field, 179 O control), also at the goal step min(0.025 f, 150 kHz), so the rule is lenient: it was set from INS-02 before it was applied, not from the data.  The request tags hash the profile's floating-point text, so a rerun reuses the pinned ray files only on the machine that made them (the PC); another machine writes new requests and needs MATLAB.  The study names its generator seed (`L1_ECHO_SEED`, not drawn from) after the pin was made, so the pin's manifest at e922ce9 lists no seeds and no number depends on it.  The first pin, scored by the cell alone (strict at eed2107), was removed, its history is at 5b69fcc.  The analytic absorption stays field-free for now (Andrew, 24 Dec 2026), so the difference is reported and not scored.
* **Result, with the field (O / X):** rows with an echo in both 984 / 987 of 1440.  Alone, the cell gives 87.1 % / 95.1 % of all rows, and 91.4 % / 96.0 % of those away from the cutoff (1.0 km from 3 MHz up, 3 MHz / f below; the first look used a flat 1 km and the cell was refined after the first run, the share within a flat 1 km is in `summary.md`), median difference 0.41 / 0.24 km.  Rows beyond a cell are at most 38 / 11 kHz from agreeing in frequency (the range difference diverges at the cutoff, so a range limit alone is the wrong test there).  0 rows disagree on whether there is an echo.  No field (control, O): median 0.13 km, 96 % within a cell away from the cutoff, absorption ratio 1.00.
* **Findings the analytic tier does not have:** (1) PHaRLAP traces a Z branch (index below 1 but above the O cutoff) where the analytic tier says evanescent, 85 O rows and 60 X rows (X rows are whistler-branch, index above 1, and are not traced, flag `whistler_branch`).  (2) The analytic absorption has no magnetic field.  With the field PHaRLAP's is larger by a median 1.7 (O) and 3.6 (X), up to 100 dB near the cutoff; with no field the ratio is 1.00.  The amplitude is lower with the field by a median 0.27 dB (O) and 0.52 dB (X) away from the cutoff, a 95th percentile of 3.4 and 3.7 dB, and up to 37 and 17 dB near it.  (3) The ray's lateral offset reaches 76 km (O) and 25 km (X) in a uniform ionosphere.
* **PHaRLAP's own numerics** (45 deg, 500 km): the toolkit's suggested tolerance (1e-8, steps 0.01 to 5 km) is 0.04 to 0.35 km short on average against 1e-10 (median 0.09 km, 95th percentile 0.5 km), 1e-12 against 1e-10 is median 0.004 km, and a 2.5 km grid against 5 km is median 0.15 to 0.21 km, up to 12 km near the cutoff.  The tier defaults to 1e-10 with steps 0.001 to 1 km.  At that setting the toolkit stops 21 of 2789 rays after its 20000-point limit (20 in the mid-day minimum case at 1400 km, 1 in the evening equatorial maximum case at 70 deg and 500 km), so the request carries a fallback ladder (1e-9, then 1e-8) and `tol_step` records which gave each row.
* **Not isolated:** with the field the PHaRLAP range is a systematic 0.05 to 0.14 % shorter than analytic in the bulk (0.5 to 1 km at 900 and 1400 km), and about 0 with no field.  The tolerance accounts for part of it.  The rest could be the profile interpolation (linear in the analytic tier, smooth in PHaRLAP's grid) or the field treatment; it is below one range cell and is not chased.
* **3-D follow-up, closed (25 Dec 2026; Andrew's yes covers it; on 25 Dec he decided the offset is report-only, see the WP6 Phase 4 section):** the analytic offset agrees with PHaRLAP within 10 % in 24 of 24 rays (6 of 6 rows) through the uniform ionosphere and in 3 of 24 rays (0 of 6 rows) through the IRI 3-D grid (`wp6_p4_lateral`).  Study `wp2_p1_iri3d_lateral` (`src/tss/studies/wp2_p1_iri3d_lateral.py`, `scripts/matlab/wp2_p1_iri3d_followup.m`, tests `tests/unit/test_wp2_p1_iri3d_lateral.py`, figure `tss figure wp2_p1_iri3d_lateral`), pinned `data/reference/wp2_p1_iri3d_lateral` (strict at c4d8af1; the 24 rays traced again under ten variants, 11 s of PHaRLAP).  (1) It is not the toolkit: tolerance 1e-8 to 1e-10 moves the reflection point at most 14 m (O) and 36 m (X), half the node spacing at most 11 m and 37 m, and no ray ends in a label other than the expected penetration.  (2) It is IRI's gradient at the origin: replacing the grid by the uniform profile times exp(G.x), with G the log-gradient up the origin column, reproduces the shift to 1.2 % (median 0.2 %), half the gradient gives 0.49 to 0.53 of it and double gives 1.8 to 2.3 times it.  (3) An independent first-order field-free estimate (no ray tracer) is 1.10 to 1.17 times PHaRLAP's field-free shift in the north and 1.10 to 1.18 times in the east, 12 of 12 cases, with its cutoff within 0.08 km; it is high by a consistent 10 to 17 %, cause not isolated, and it has no field so it does not model the X wave.  (4) Size: the gradient shifts the reflection point by 0.1 to 11.8 km, 3 to 34 % of the O offset and 17 to 183 % of the X offset; IRI's gradient is 1.8 to 7.9 % per 100 km, an isodensity tilt of 1.7 to 9.5 deg (1.7 to 3.5 deg at 45 and 70 N, 5.4 to 9.5 deg at 15 N, against the 0.5 to 3 deg of `lateralbound`).  Limits: IRI is a monthly median, three latitudes and one date and four levels are a spot check, and a vertical sounding does not measure the horizontal gradient.  Whether the offset is applied was Andrew's WP6 G3 question and is decided: report-only, nothing wired into the product.  No default, pin or earlier number changed.
* **Technical Volume:** the V2 text is in `..\Dissertation\TechnicalVolume\tv_vv.tex`, the 3-D follow-up in `tv_architecture.tex` (Table `tab:iri3dshift`, Figure `fig:iri3dlateral`) and `tv_uncertainty.tex` (Dissertation PR with this one).  No number cited earlier moved.

## Truncating the starting frequency at (1 - 1e-3) of the first sounding (2026-12-26, branch `claude/project-thread-r1ox6r`; Andrew: "Let's implement the truncating fix and run the calibration after the current repin long runs are complete.")

**Cause (25 December, diagnosis note `/mnt/project-files/p6b/SCI18_sigma_gap_diagnosis_2026-12-25.md`):** with Jackson's law the heights of the levels below the first lamina go as `(f1 - f0)**-0.5` when the start `f0` approaches the first sounding `f1`, so the variance of a start that reaches `f1` has no finite limit and the quadrature and the Monte Carlo sample it to different depths.  Not a bias in either method.

**Change:** `error_budget.F0_TRUNCATION_EPS = 1e-3`.  The starting-value quadrature (`_f0_quadrature`) and the Monte Carlo of `wp6_uncertainty._mc` cut the start off at `(1 - 1e-3) f1` (was `1 - 1e-9` and `f1 - 1 Hz`).  Exponential case, 30 degrees, half-step normal, median over levels: Jackson 352 m by quadrature (converged from 24 to 192 nodes), 346 m by Monte Carlo; before, 519 m (64 nodes) against 331 m (200 draws).  The linear law moves from 523 to 512 m.  Between 1e-2 and 1e-4 the sigma is within 20 % of its value at 1e-3 and the two methods agree to 1 to 2 % (1e-5: 523 against 697 m, the Monte Carlo no longer samples the tail), so the value is a choice that must be quoted with the result.  `test_error_budget.py` and `test_wp6_uncertainty_study.py` follow the cut-off; the Jackson test now asserts agreement (median within 8 %, every level within 20 %) instead of the gap.

**State:** code and tests on this branch.  Every pinned study whose sigma contains the starting-value term is stale until it is rerun: `sigma_calibration`, `bias`, `coverage`, `coverage_terms_off`, `mc`, `f0`, `peak_chapman`, `peak_isis1`, `scaled_f2`, `budget`, `field_model_budget` and `first_lamina_budget`, and the tests that compare to those pins (`test_range_sigma`, `test_bias_budget`, the slow pin tests).  The rerun is not done; Andrew is asked first, with the list and run times.

**Figures and tests (2026-12-26):** `wp5_route_two` draws its parameter-level line at 126 m (`_TV_ROUTE_TWO_SIGMA_Z_M`, the tracker's start as a uniform bound from `wp6_p6c_mc`; it was 195 m, the older uniform-bound value) and reads `wp6_p6c_route_two`; `wp5_route_two_walls` reads `wp6_p6c_walls`; `wp6_peak_errors` reads `wp6_p6c_peak_chapman`; `wp6_depletion_reader` and `wp5_ins09` read the `wp6_p6b_*` pins; `pin_set` counts `wp6_p6b_*` and `wp6_p6c_*` as re-baselined.  The route-two and walls pin tests assert the p6c values (6.64 m/s scatter at 2 min, 127, 64 and 56 m/s on the equatorial evening).

## WP12 P2: the quiet sky floor from Wind/WAVES RAD1 (2026-12-26, branch `claude/wp12-p2-wind-waves`; Andrew: "L2 and L3 DF, 230 MB")

* **Data source `wind_waves_rad1`** (`src/tss/data/wind_waves.py`, `cdflib` added to `environment.yml`): CDAWeb daily L2 survey and L3 DF files of RAD1 (20 to 1040 kHz).  125 nominal days (every second month 1995 to 2000, every month 2008 and 2009, February, June and October otherwise); the archive has 122 of them (three missing, two stood in for, `sample.json`).  244 files, 146 MB, 3 s apart, a generic User-Agent; the sidecars are committed, the files are not.  `docs/data-sources.md` has the section.
* **Study `wp12_wind_sky_floor`** (`src/tss/studies/wp12_wind_sky_floor.py`, tests `test_wp12_wind_sky_floor.py` and `test_wind_waves.py`, pin `data/reference/wp12_wind_sky_floor`, strict at 7bb400b, 56 s): the 5th percentile of the L2 SP channel on quiet days (median within 1.5 times the floor), through the Hillan et al. (2010) chain (`V_REC^2` 1.5e-16 V^2/Hz read from their Fig. 2, `G_R1` 1.43 +/- 0.18, `Gamma_x` 0.86, `R` 4.5, quasi-thermal noise Eq. 10), to a brightness temperature for the product `kappa L_eff^2` between 4654 m^2 (Hillan's 8 pi/9 kernel, `L_eff` 40.8 m) and 10 472 m^2 (4 pi/3, 50 m).
* **Result (era A, before the X antenna's first break on 4 August 2000, absolute, no Cane or Novaco and Brown input; median of the days, K, at the lowest and highest `kappa L_eff^2`):** 0.28 MHz 1.54e7 to 3.46e7 (6 days); **0.33 MHz 1.43e7 to 3.21e7 (9 days)**; 0.43 MHz 1.45e7 to 3.26e7 (11); 0.62 MHz 1.80e7 to 4.04e7 (20); 1.04 MHz 1.69e7 to 3.80e7 (25).  Cane (polar) is 2.57e7 K at 0.33 MHz, Novaco and Brown 1.20e7, Franklin and MacLean continued 4.33e7; at 1.04 MHz 1.60e7, 1.65e7 and 0.98e7.  Budget at 0.33 MHz (factors on T): `G_R1` 0.79 to 1.31, spin phase 0.94 to 1.07 (L3 quiet tau 0.066), day to day 0.94 to 1.06, `R` 1.00 to 1.03, quasi-thermal noise and receiver noise 0.99 to 1.01, kernel bound 1.0 to 2.25; with the 1-sigma terms in quadrature (-23 %, +33 %) the sky is **1.1e7 to 4.3e7 K**.  The floor moves between 1.35e7 and 1.60e7 K over 12 choices of percentile (1, 5, 10) and quiet-day cut (1.25 to 3).
* **Independent check:** the `kappa L_eff^2` that makes the floor equal the mean of Cane and Novaco and Brown at 0.62 to 1.04 MHz is 10 583 m^2, 1.01 of the physical maximum; after the breaks it is 3 734 m^2, `L_eff` 29.9 m for the unpolarised kernel (Hillan et al. find 27 to 30 m).  So the chain cannot give a sky below the models at about 1 MHz.
* **The 1998 excess explained:** the 2.6 to 3.9e7 K at 1.04 MHz on 15 June 1998 was the incoherent X plus Z sum with the 8 pi/9 kernel and `L_eff` 50 to 40.8 m, not extra sky power (1st, 5th and 10th percentiles equal).  The SP channel (X plus Z with a 90 degree shift) does not depend on the X to Z correlation; the S to SP ratio is 1.00 at 0.6 MHz and above and 1.12 at 0.33 MHz.
* **Why not spin modulation on L2:** Wind's spin period is 2.8629 s (L3 record spacing) and the 91.6 s survey sampling is 32 spins, so each L2 frequency is sampled at one fixed spin phase.  The coherent test on 15 June 2009 found only the 2/f_spin alias.  The L3 DF modulation rate, tau = (Pmax - Pmin)/(Pmax + Pmin), is clear (0.13 to 0.18 at 0.6 to 1.04 MHz, 0.04 to 0.07 below 0.3 MHz) and is carried as the spin-phase term.  The L3 flux is anchored to Novaco and Brown and is not used as a level.
* **After the breaks the floor below 0.5 MHz is not the sky:** P_after = 0.32 (P_A - V_REC^2) + 9.2e-16 V^2/Hz, flat in frequency (6 times the receiver noise) to 4 % rms over 0.33 to 1.04 MHz, and the S to SP ratio at 0.33 MHz rises from 1.12 to 1.23, so the extra power is correlated between X and Z.  Scaled to the models at 1 MHz the eras B and C read 2.4e7 K at 0.33 MHz: an upper limit with non-sky power, not a second measurement.  Below 0.25 MHz every era is an upper limit (quasi-thermal noise).
* **5 m margin at 0.33 MHz through `sky_noise_bracket`'s functions (dB, at 1.10e7 / 1.43e7 / 4.26e7 K):** 5 m -3.3 / -2.1 / +2.6; 10 m +5.2 / +6.4 / +11.1.  On the Wind floor the 5 m dipole does not clear sky dominance at the band edge (P1: -3.7 dB at 1e7 K).
* **Recommendation for P5, not applied:** narrow the P1 bracket from 1e7 to 4e7 K to about 1.1e7 to 3.3e7 K, most likely 1.4e7 to 1.5e7 K.  The noise model (L2), `sky_noise_bracket` and every pin are unchanged.  The TV text (`tv_instrument.tex`, `tab:bandedgebracket`, PR 88 of the Dissertation) still carries P1's 1e7 to 4e7 K; a Wind subsection is in the Dissertation PR for this branch and does not change the bracket.
* **Break dates, sourced (26 December, after PR review):** 4 August 2000 is Hillan et al. (2010, Sect. 4.1 and 5.1: the X antenna lost length to a micrometeoroid impact, Kellogg personal communication 2007, `L_eff` about 20 m shorter).  The draft L3 DF note of Bonnin, Hoang and Cecconi (12 April 2022, Sect. 2 and Appendix C) shows both drops in the daily 5th percentile, 4 August 2000 and 25 September 2002 (the first at the midnight between 3 and 4 August).  Malaspina et al. (2014, GRL 41, 266, doi 10.1002/2013GL058786) give 3 August 2000 and 24 September 2002.  The study uses Bonnin's dates, and the one-day differences between the sources are not tested.  Independent check: the `L_eff` ratios from the anchored scales (0.66 after the first break, 0.90 after the second) agree with the X electrical lengths of Malaspina et al. (41, 27 and 25 m, ratios 0.66 and 0.93).  Hillan dates only the first break.
* **`G_R1` +/- 0.18:** Hillan et al. give it in the abstract only and state no confidence level, so the budget takes it as 1 sigma, which is an assumption.  They discuss `R` of 6.5 (preflight, Hoang) and 4.5 (in-flight), and the Bonnin note calls 4.5 the ground test value, so the sources disagree on which is which.  The budget spans 4.5 to 6.5, worth at most 2.5 % on T.
* **Unchecked:** the 1-sigma combination of the calibration terms is ours (Hillan quote `G_R1` +/- 0.18 and give no error for `Gamma_x`, which is not in the budget); the 4 pi/3 kernel is the reading of Bonnin et al. for an unpolarised sky, Hillan use 8 pi/9, both are carried as the bound; the Hillan Fig. 2 receiver noise is read from the figure (+/- 15 %).  Days before 1998 are few (the early L2 archive is sparse), so era A at 0.28 to 0.43 MHz rests on 6 to 11 days.

## WP12 P3 to P5: AKR availability, the ISIS-1 check, the working sky bracket (2026-12-31, branch `claude/wp12-p3-p5-1798692393`; Andrew: "Start WP12 and WP8 so they are being done over night.")

**The working noise bracket was the coordinator session's choice; Andrew adopted it on 31 December 2026** (see "WP12 decisions of 31 December" below).  1.1e7 to 3.3e7 K at 0.33 MHz, most likely 1.45e7 K, from the Wind/WAVES result; the P1 bracket (1e7 to 4e7 K) sits beside it in every table.  The L2 default is unchanged and no WP6 or WP7 pin was touched.  The labels in the pin `wp12_p5_band_edge_working` still carry the earlier wording, because a pin is not rewritten; `wp12_p5_band_edge_adopted` has the same numbers with the adopted label.

* **P3, AKR availability** (study `wp12_akr_availability`, module `tss.l2_instrument.natural_interference`, pin `data/reference/wp12_p3_akr_availability`, strict at 208ffc1, 2 s).  No data fetched: DEMETER's archive needs a login and the e-POP hosts did not resolve; nothing was registered.  The statistics are from Parrot, Nemec and Santolik (2022, JGR Space Physics 127, e2022JA030495, doi 10.1029/2022JA030495), read in full: 2 526 events in 115 522 auroral-zone crossings (2.19 %), 150 to 600 kHz peak (47 % of events peak at 0.33 to 0.6 MHz, 8 % at 0.6 to 1.04 MHz, 45 % below 0.33 MHz), PSD 0.03 to 25 uV^2 m^-2 Hz^-1, 1 to 4 min per event.  Events are 46 to 75 dB above the working central floor (one axis against one axis; an order of magnitude through the isotropic conversion).  **Every number is a lower bound for a polar sounder**: DEMETER recorded only to 65 degrees geomagnetic latitude (66.3 degrees invariant at 660 km), exactly where the histogram peaks, and events were found by eye.  O1 (80 degrees), 900 km, 0.33 to 0.6 MHz, 10 dB: 4 crossings per orbit, 0.04 to 0.16 % of the orbit's soundings (0.05 to 0.19 % over 0.33 to 1.04 MHz, 0.07 to 0.27 % if events that peak down to 0.2 MHz are counted, the figure in the pin's summary; 0.04 to 0.14 % at 1400 km in 0.33 to 0.6 MHz); the echo is lost in every event for the 5, 10 and 20 m dipoles; O2 (30 degrees) none.  Night crossings 3.5 %, day 0.9 %.  RRI (minimum field about 1 uV/m, unchecked against the instrument paper) is blind to the quiet floor (0.062 uV/m in 5 kHz, 24 dB below) and sees every event, so it can give event statistics and not the floor.  `natural_interference.orbit_availability` and `event_exceedance_fraction` are the exceedance model for the link budget or L5 (an availability, not a level).
* **P4, ISIS-1 and Alouette-2 below 0.6 MHz** (`docs/wp12-p4-isis-feasibility.md`, no download, no reduction).  **Recommendation: no-go on an absolute T_sky; a small noise-band census on ISIS ionograms near 900 to 1400 km (proposed on ISIS-1; run on ISIS-2 mostly on 31 December 2026) is open as Andrew's call.**  Franklin and MacLean's 0.6 MHz is the limit of their measurements (Alouette II galactic noise beats the receiver only from 0.9 MHz, p. 917) and they themselves extrapolate 2e7 to 3e7 K to 0.1 to 0.6 MHz (p. 900), below the L2 power-law continuation (4.37e7 K).  The AGC holds the video noise to about 3 dB over 50 dB of input (p. 917), the SPDF OS2 files hold 8-bit film-density counts with no AGC channel, and the 46 cached ISIS-2 ionograms have a flat far-range background across 0.1 to 8 MHz.  Hartz (1969, Proc. IEEE 57, 1042, doi 10.1109/PROC.1969.7150) was not read (paywall; Andrew could save it to `References`).
* **P5, the noise model** (`docs/wp12-p5-noise-model.md`): `tss.l2_instrument.sky_reference` names the levels with their provenance and caveats; `BaselineInstrument(sky_reference="wp12_working_central")` resolves to `sky_edge_k`; study `wp12_band_edge_working` (tests `test_sky_reference.py`, `test_wp12_band_edge_working.py`, pin `data/reference/wp12_p5_band_edge_working`, strict at 1c5ec91).  Sky-dominance margin at 0.33 MHz (1.0e7 / 1.1e7 / 1.45e7 / 3.3e7 / 4.0e7 K): 5 m -3.7 / -3.3 / -2.1 / +1.5 / +2.3 dB; 10 m +4.8 / +5.2 / +6.4 / +10.0 / +10.8; 20 m +13.4 / +13.8 / +15.0 / +18.5 / +19.4; 40 m +22.0 / +22.4 / +23.6 / +27.1 / +28.0.  The 5 m dipole clears sky dominance at 0.42 MHz (flat sky, as P1) or 0.40 MHz (the chain's curve) at 1.1e7 K, 0.39 and 0.38 MHz at 1.45e7 K.  **C1 at the band edge: closed as stated for 10, 20 and 40 m; closed as conditional on the bracket for 5 m** (receive penalty against a sky-limited receiver 4.9, 4.2 and 2.3 dB at 1.1e7, 1.45e7 and 3.3e7 K).  The direction that matters: a sky below 1.1e7 K takes 3 dB off the 5 m margin per halving.
* **What a default change would move** (`docs/wp12-p5-noise-model.md`): lowering the default to 1.45e7 K cuts the antenna temperature by 3.3 dB (5 m) and 4.7 dB (20 m) at 0.33 MHz, 1.3 and 1.5 dB at 0.5 MHz, nothing at 0.6 MHz and above.  Any sampled chain pin could move (260 pins name the baseline tier, about 160 of them WP5 and WP6, 26 WP7); the WP7 sky slice (1e7 against 4e7 K) moved no threshold share and up to 0.03 in the goal shares, with a few percent in sigma.  Not rerun.  **Recommendation: keep the default until the WP7 sweep is final.**
* **SCI-20** status line updated in `verification_status.yaml`, the SRM (`TSS_SRM_RevH.xlsx`, by `Plans/amend_srm_status_2026-12-31.py`, one line added), `srm_catalog.yaml` (regenerated by `import_srm.py`, text changed: SCI-20 only) and `requirements.yaml`; status stays `partial`.  The Rev H document (docx) is **not** changed: its section 5.8 wording ("no absolute SNR should be quoted at the band edge") and its SCI-20 method row wait for Andrew's P5 decision.  **SCI-28 stays TBD**; a proposal is in `docs/wp12-sci28-proposal.md` (AKR removes under 0.2 % of polar soundings in 0.33 to 1.04 MHz, so it is not the driver; the candidate 95 % threshold and 90 % in the auroral zone is a judgement, not a result).
* **Decisions for Andrew:** (1) adopt the working bracket, and the L2 default (P5); (2) the ISIS-1 noise-band census (P4); (3) the SCI-28 form and value; (4) whether to rewrite the Rev H section 5.8 and the SCI-20 method row; (5) a DEMETER or e-POP account for event counts (not made).
* Technical Volume: see Dissertation branch `claude/wp12-p3-p5-1798692393` (new subsections beside `sec:windfloor`).

## WP12 decisions of 31 December (2026-12-31, branch `claude/wp12-decisions-1798728346`)

Andrew answered the five WP12 decisions on 31 December 2026: "1. Adopt the new range and leave the default model alone / 2. Accept the proposed form and value / 3. Agree / 4. Yes, give me the citation for Hartz1969 if I need to retrieve it / 5. Yes, give me a link to where I need to create an account".

* **1. The range is adopted.**  1.1e7 to 3.3e7 K at 0.33 MHz (most likely 1.45e7 K) is the band-edge sky range.  **The L2 default model is unchanged**, so no WP5, WP6 or WP7 pin moved.  The labels in `tss.l2_instrument.sky_reference` (kind `"adopted"`; level names keep `wp12_working_*`), the docs, the tests, README, `docs/work-packages.md`, `docs/architecture.md` and the Technical Volume now say that Andrew adopted it.  New pin `data/reference/wp12_p5_band_edge_adopted` (strict, clean tree): its CSV is identical to `wp12_p5_band_edge_working`, which keeps its old label and is not overwritten.  The older 1e7 and 4e7 K slice is still what `sky_noise_bracket` (`tab:bandedgebracket`, `fig:bracketmargin`, `fig:glancebandedge`) and the WP7 sky-slice cells (`wp7_p3_sweep*`, `tab:wp7slices`) use; the list is in `docs/wp12-p5-noise-model.md` and TV `sec:workingbracket`.
* **2. SCI-28 is set** to 95 % at threshold and 99 % at goal in every cell of region (auroral zone at or above 55 degrees invariant latitude, mid-latitude, equatorial) and band segment (0.33 to 0.6, 0.6 to 1.04, above 1.04 MHz), except 90 % at threshold in the auroral zone below 1.04 MHz.  `requirements.yaml` category `pending` (no run scores it), `verification_status.yaml` status `open`: supply side is AKR alone (`wp12_p3_akr_availability`, a lower bound), demand side Open Item 14 has no number, and the value stands until the oblique-link demand is known.  Scoring needs the per-frequency validity of each WP7 run, a region label from invariant latitude and the interference as a chain input (`docs/wp12-sci28-proposal.md`, TV `sec:sci28`).  No scoring code was built.
* **3. Rev H amended in place** (`Plans/amend_revh_wp12_decisions_2026-12-31.py` in the Dissertation): the SCI-28 row, section 5.8, Open Items 1 and 14, section 5.11, the SCI-20 method row (Wind/WAVES, DEMETER statistics, a census in place of the AGC reduction), the verification matrix, the INS-10 availability clause and a revision-history row.  The SRM workbook carries the same text; `srm_catalog.yaml` was regenerated by `scripts/import_srm.py` (text changed: INS-10, MIS-06, SCI-20, SCI-28 only).
* **4. Census.**  Hartz (1969) was retrieved by Andrew later that day (`Dissertation\References\Hartz1969.pdf`) and is read in the entry "Hartz (1969) read" below.  The census is in the next entry.
* **5.** No account was made.  e-POP check (`docs/wp12-epop-rri-check.md`): the e-POP directory is public, only 14 of 8,188 RRI sessions are tuned or swept inside 0.15 to 0.6 MHz, so RRI cannot give an AKR occurrence; its 1 uV/m is the lower end of a stated range and not a noise floor in a stated bandwidth.

## WP12 P4: the census of noise bands on ISIS ionograms near 1,400 km (2026-12-31, branch `claude/wp12-census-1798729616`, based on the decisions branch)

Andrew's answer 4 of 31 December 2026 ("Yes, give me the citation for Hartz1969 if I need to retrieve it") was taken as approval of a small census of intense noise bands and about 20 MB of public files.  Hartz (1969) was not yet in `References` when the census was run and is not used in its numbers; it is read in the next entry.  Detail: `docs/wp12-isis1-census.md`.

* **Code.**  `tss.data.spdf_isis1_os2` (listings, fetchers, source `spdf_isis1_os2`, serial and 3 s apart, generic agent), `scripts/fetch_isis1_census_sample.py` (selection by position from the listing and the ISIS-1 profile file), study `wp12_isis_noise_bands` (rule for bands, gyro-ladder tag, fixed intervals, Wilson intervals by ionogram and by pass, stratified by year group, region and band segment), 12 + 7 unit tests on synthetic ionograms and a listing fixture.  Pin `data/reference/wp12_p4_isis_census` (strict, clean tree).
* **Data.**  ISIS-1's 900 to 1,400 km ionograms are mostly in 1969 (4,805 of 5,660 matched profiles); the Ottawa 1969 listing is 5.4 MB and failed three times before it was served.  Within the 20 MB only 26 ISIS-1 ionograms were fetched (18 usable: 7 have no frequency vector); the 146 ISIS-2 ionograms already held for WP6 (1,362 to 1,432 km) carry the census.  The altitude is inside the sounder's 1,400 km class and says nothing about the 900 km class.
* **Result.**  164 ionograms in 68 passes, 320 bands, 52 % on the gyro-harmonic ladder (sounder-stimulated).  Off the ladder and the fixed 0.90 to 0.98 MHz interval, ISIS-2 1975 to 1978, 0.33 to 0.6 MHz: auroral 21 % of ionograms (10 to 40 %, 28 ionograms, 12 passes), mid-latitude 40 % (23 to 59 %, 25, 8), equatorial 5 % (2 to 14 %, 59, 17).  The 1979 ionograms show far fewer bands (cause not traced) and ISIS-1 1969 fewer still.
* **What it means.**  Occurrence of enhanced receiver output over the full range scale, an upper bound on natural bands, not a level and not the loss of ionograms.  It says AKR alone (0.04 to 0.16 %) is not the whole supply side of SCI-28, and it does not score SCI-28.
* **Next, if Andrew wants it** (not done): a plasma-frequency mask per ionogram, hand checks, the improved ISIS-1 files, and about 100 to 150 MB.
* Docs moved with the code: `docs/data-sources.md`, `docs/work-packages.md`, `README.md`, `docs/architecture.md`.  Dissertation: branch `claude/wp12-census-1798729616` (TV subsection `sec:isiscensus`).

## Hartz (1969) read and the census status text (2026-12-31, branch `claude/wp12-census-status-1798732733`)

Andrew saved `Dissertation\References\Hartz1969.pdf` on 31 December 2026 (11 pages, read in full).  Detail, with the table and every conversion: `docs/wp12-p4-isis-feasibility.md` (section "Hartz (1969) read"); Technical Volume `sec:hartz`.

* **Confirms.**  No galactic value below 0.56 MHz (abstract: 0.8 to 12 MHz; curve begins near 0.56 MHz), so the no-go on an absolute level below 0.6 MHz stands.  Fig. 4 read by eye (about +-8 %): 2.4e7 K at 0.62 MHz and 1.7e7 K at 1.04 MHz, against the Wind central floor of 1.80e7 K and 1.69e7 K (+1.3 dB and +0.0 dB).
* **Does not contradict.**  The adopted 1.1e7 to 3.3e7 K at 0.33 MHz: extrapolating his curve (my extrapolation) gives 3.1e7 to 3.4e7 K, the upper edge.
* **Finds.**  The L2 default (Franklin and MacLean law as coded) is 2.4 dB below both Hartz and the Wind central floor at 1.04 MHz (9.75e6 K against 1.7e7 K); the V3 replication has not run.  A natural polar noise band below the gyrofrequency (strongest near 55 and 75 degrees invariant, one absolute estimate of about 1e-17 W m^-2 Hz^-1 at 0.2 MHz, which is of the order of 1.3e11 K by my conversion) is a further unquantified loss for SCI-28 and not in the AKR numbers.  The census tag "on the gyro ladder" is not "sounder stimulated": he sees the second harmonic without the sounder.
* **Status text.**  SCI-20 and SCI-28 (verification_status.yaml, the SRM cells, srm_catalog.yaml, tv_vv_status.tex) now cite the census and Hartz with their limits; statuses stay partial and open.  The SCI-20 method row says ISIS-1 and ISIS-2 (mostly ISIS-2).

## WP6 close-out (2026-12-26, branch `claude/project-thread-jtt91k`; Andrew: "Go ahead with your recommended path ... Raise the tilt to 10 degrees.")

WP6 is complete.  Detail, tables and the decision text are in `docs/error-budget.md`, last section.

* **Tilt.**  `DEFAULT_TILT_DEG` is 10 (was 1), `TILTS_DEG` adds 5 and 10; `wp6_budget` and `trade_space` read the constant.  The offset stays report-only and `lateral_offset` stays off (25 and 26 December).
  Pins: `data/reference/wp6_p4_lateral_tilt10` (bcd8c5a) and `data/reference/wp6_p6d_budget` (7b2cdce; 540 runs, 0 failed, 13.9 min; control 1108 of 1108).  The lateral column of the budget is exactly 10.10 times
  that of `wp6_p6c_budget`; nothing else moved against p6c.  **At 10 deg the lateral term is the largest unsigned term**: the total sigma is 3.3 km (control), 4.8 to 7.0 km (900 km) and 11.1 to 16.9 km
  (1400 km) with it, 1.2, 1.1 to 3.6 and 3.4 to 10.9 km without it (the default pipeline).  WP7 chooses `sigma_h_total_m` or `sigma_h_total_no_lateral_m`.
* **WP7 input.**  `budget_table()` read the 22 December pin (linear law).  `default_folder()` now returns the newest pin, `wp6_p6d_budget`; the `wp6_budget` figure reads it.
* **Correction.**  The p6c comparison note said the budget tables were unchanged by the start cut-off.  They changed (random sigma, starting-value term, totals); the Technical Volume's `sec:wp6budget` kept p6b numbers.  It is now drawn from p6d.
* **Requirements.**  SCI-05 and SCI-07 pass the M2 gate (ISIS-1, 7,790 records, clutter on: 93.1 % and 95.3 % at threshold or better; Chapman SCI-07 median 0.9 km).  SCI-01: Chapman hmF2 2.9 km, NmF2 0.8 %, ISIS-1 hmF2 46.6 km,
  not verified on ISIS data, open risk.  SCI-18: delivered, coverage stated (ISIS-1 on 0.44, 0.66, 0.201).  Recorded in `requirements.yaml` notes, the SW-01 status line and the SCI-01 verification of Rev H and the SRM
  (amended in place; `Dissertation/Plans/amend_revh_2026-12-26.py`), `srm_catalog.yaml` regenerated.  No threshold, goal or sense changed.
* **Technical Volume.**  New subsection `sec:wp6close` (`tab:wp6close`), the WP6 row, `tab:lateralbound` (5 and 10 deg), the lateral paragraph and the budget tables of `sec:wp6budget`.
* **Not rerun** (earlier pins stand): `wp5_route_one_follow`, the full tracker choice, `wp5_depletion_isis`.
* Next: WP7 pilot grid (one orbit class, about 15 minutes on the PC), then the full sweep after Andrew's yes.

## WP8 P1, the verification audit (2026-12-26, branch `claude/project-thread-pefcfr`)

Phase P1 of `Plans/Remaining_phases_plan.md` section 6: run `tss verify --level all`, list what each level ran and
skipped, and map every Rev H requirement to a verification status.  Done; nothing of the simulation changed.

* **Run** (Andrew's PC, origin/master at 03ba56b, about 1.5 s): 24 checks, 11 pass, 0 fail, 2 skipped, 11 not run.
  Per level and the reason for each skip: `docs/verification.md`, section "Audit of 26 December 2026".
* **Map:** `config/requirements/verification_status.yaml` (hand-written, one entry per catalogue ID, a test holds it
  to the catalogue), `scripts/make_verification_table.py` writes `docs/verification-status.md` and the Technical
  Volume table `tv_vv_status.tex`.  Of 78: 17 verified, 28 partial, 3 through a parent, 10 open, 14 declared, 6
  outside the boundary.  The status says whether the Rev H method has been carried out, not whether the
  requirement is met.  SCI-01, SCI-05, SCI-07 and SCI-18 are held at the state of 26 December and are the WP6
  close-out's to change.
* **Findings, not fixed here (WP8 P2 to P4):** the V3 Barry and Poole checks look for JSON files that were never
  made, although WP4 P5 reproduced them; the V1 C3 check says the drift tier does not exist; the V4 check names the
  wrong fetch source and says `isis_validation` is unwritten; the Chartier text is stale; the V2 transcription
  verifier is not built, although the Technical Volume said it was; `data_volume`, `antenna_scale` and `link_budget`
  have no pinned run.
* **Fixed here:** bare `pytest` stopped at collection (seven files import `tests.unit...`); `pythonpath` in
  `pyproject.toml` now includes the repository root.  The fast suite was not run on 03ba56b, only collected
  (2636 tests, 42 slow, 4 needing MATLAB, PHaRLAP or the network).
* **Decided 26 Dec 2026 (Andrew):** off-vertical echoes (SCI-25, INS-16) are inside the dissertation boundary and are to be
  modelled and characterized (thread "Model and characterize oblique echoes"); both stay open.  Storm-day performance
  (SCI-13, SW-04) is characterized and does not drive pass or fail.
* **Independent review of INS-21 and INS-33 (26 Dec 2026, documents only, no schematic exists in either repository):**
  INS-21 is met at block level by the primary design (one AD9959 die and one REFCLK for the chirp and the de-chirp
  reference), resting on an uncited datasheet property; the AD9910 fallback cannot be decided.  INS-33 is not met by the
  documented design: the Required Phase 1a digitiser (MOTU M4) has no external clock input, and INS-33 is in neither
  the BOM Rev 1 nor the WP9 bench specification Rev A (both amended in place the same day, see below).  Report: `/mnt/project-files/wp8/ins21_ins33_independent_review_2026-12-26.md`.
  Both stay `open` until Andrew's schematic review.
* **INS-33 digitiser (Andrew, 26 Dec 2026: "Yes, include the digitizer"):** BOM Rev 1 and bench specification Rev A amended in place (Dissertation PR 104):
  A19 is a digitiser with an external clock input, model not chosen (the M4 quote is a flagged placeholder), HR-20 and WP9-10 added, test T0.6
  with a 0.1 ppm criterion, agreed by Andrew on 26 Dec 2026 (about 0.07 m/s by the unsimulated INS-33 estimate of 0.7 m/s per ppm).  INS-33 stays `open` for the schematic review (an initial, not production-ready set is to be drawn)
  and the bench run.
* **Clock tree (26 Dec 2026, Dissertation PR for the BOM and bench specification):** the AD9959 multiplier is x16 (SYSCLK 160 MHz, SYNC_CLK 40 MHz, 1,072,000 cycles per 26.8 ms dwell) because the on-chip VCO does not cover 200 MHz.  No tss-sim code, study or pin uses the DDS clock rate: the only AD9959 constants are the 65 dB channel isolation and the 0 dBm channel level in `wp9_bench`, so no pinned result moves.  The A2 digitiser is under the INS-33 condition too, and B04 is not established as clocked.  The ADS127L11 gives at most 400 kSPS with its wideband filter, so 625 kS/s for A2 is not reached from the 10 MHz reference alone.
* **For Andrew:** the schematic reviews of INS-21 and INS-33, and whether the status goes into the SRM Rev H
  verification column in place (a Rev H amendment) or stays in the TV table.
* **Follow-up (same day, branch `claude/wp8-wire-checks`):** the V3 checks for Barry, Poole, and Poole and Evans and the V4
  ISIS-1 check read their pins; the stale C3, Chartier and fetch-source texts are corrected.  `tss verify --level all`
  on the PC: 25 checks, 14 pass, 1 partial (Poole, A5a and A6), 1 skipped, 9 not run.  Details at the end of
  `docs/verification.md`.

### WP8 P2, V1 and V2 checks wired, and the SRM status line (2026-12-26, branch `claude/wp8-p2-pins`)

Andrew, 26 December 2026: "Storm day performance should be characterized, but does not drive pass/fail of
requirements.  I will review schematics as well as an independent sub-agent.  V3 and V4 checks should be wired to
existing pins where appropriate, and new pins run where not."

* **Wired to existing pins:** `l2_l3_snr_consistency` and `linkbudget_vs_sample_receiver` (`wp3_reference_echo`,
  worst loss 0.99 dB against 1.5 dB; one measurement counted at two levels), `leakage_cancellation_meets_ins24`
  (`wp3_residual`, 12.3 dB at A1 and 13.4 dB at A2 behind the canceller against 10 dB; the detail states the
  negative margin without one), `c3_estimator_recovers_truth_velocity` (`wp5_route_one`, 58 of 58 noise-free untilted
  and budget scenes within 1 m/s; the 1 m/s is the study's own, confirmed as the limit by Andrew on 26 December 2026).  `tss verify --level all`:
  25 checks, 18 pass, 1 partial, 1 skipped, 5 not run on the PC (verified there).  Franklin and MacLean was added
  afterwards (see below): 18 pass, 2 partial, 1 skipped, 4 not run (NeQuick 2, Zawdie, Chartier, and the permanent V4
  limitation).
* **Status file:** SCI-13 and SW-04 stay `open` with the decision recorded (characterize by Kp class, no pass or
  fail); INS-21 and INS-33 name the reviewers (Andrew and an independent sub-agent, not done); SCI-01, SCI-05, SCI-07
  and SCI-18 now carry the WP6 close-out values.
* **SRM Rev H:** every requirement's Verification cell ends with a dated status line generated from
  `verification_status.yaml` (`Dissertation/Plans/amend_srm_status_2026-12-26.py`, XML-level, SCI-01 left with the WP6
  wording).  `srm_catalog.yaml` regenerated with `scripts/import_srm.py`.  This PR needs tss-sim PR 124 merged
  first (both regenerate the catalogue; rerun the importer after merging), and the Dissertation PR merged for
  `test_the_catalogue_matches_the_workbook`.
* **New pins (strict, each under 2 s):** `wp0_data_volume`, `wp3_antenna_scale`, `wp3_link_budget` (branch
  `claude/project-thread-4pyod0`, own PR).  They agree with every figure the code and docs cited; the status entries
  of INS-10, INS-13, INS-19, INS-20 and MIS-11 now name them.
* **Franklin and MacLean 1969:** study `franklin_maclean_check`, pin `wp8_franklin_maclean_check` (strict).  The paper
  states two end points (the model passes through them by construction), a design figure at 2 MHz (3.4 dB above the model)
  and a guess for 0.1 to 0.6 MHz (the model is 8.4 dB above it at 0.1 MHz).  The check is `partial`.  The Zawdie check was
  registered against the wrong paper content (it has no ionograms); it is renamed `zawdie_2017_hf_absorption`.
* **Chartier 2022 (vertical case only):** study `chartier_fig2_vertical`, pin `wp8_chartier_fig2_vertical` (strict, MATLAB and
  PHaRLAP 4.7.4), reference export `data/reference/chartier2022/fig02_vertical_nisc.json` from the author's `nisc-verify`.
  The PHaRLAP tier agrees with that independent tracer at every echo (39 of 39, 40 of 40); the paper's by-eye readings
  differ at 4 MHz and at the nose (the traces reach 1800 km at 9.8 and 10.2 MHz against about 9 MHz), and the cause is not
  isolated: both tracers use the Chapman stand-in and the paper's scripts use IRI at R12 = 100.  The check is
  `partial`: 25 checks, 18 pass, 3 partial, 1 skipped, 3 not run.
* **Zawdie 2017:** study `zawdie_absorption` (MATLAB `matlab/tss/tss_zawdie_profiles.m` makes IRI-2020 and NRLMSISE-00 profiles
  for 12 hours of 14 March 2010 at 28 N, 0 E), pin `wp8_zawdie_absorption` (strict at 68c5565).  The optional
  `electron_neutral_collision_frequency` (Eqs. 23 to 28, off by default) is the paper's collision term.  Fig. 1 totals are
  round trip.  The check **fails**: 2 of 18 items reproduced (day 10 LT: 19.2 dB against 44.7 dB, reflection 140 km against
  178 km; 04 LT never reaches 5 MHz).  The paper's density is lower than IRI-2020 above 110 km, and on the paper's own digitised
  day profile the model still gives 26.3 dB (band 15.2 to 43.9 dB) against 44.7 dB.  Cause not isolated (IRI-2016 against
  2020, unstated indices and night hour, the field left out).  Run: 25 checks, 18 pass, 1 fail, 3 partial, 1 skipped,
  2 not run.  A NeQuick 2 L0 tier is WP2.

## WP6 tilt sweep (2026-12-26, branch `claude/wp6-tilt-sweep`, PR 128; Andrew: "we should characterize the impact of a range of tilts between 0-10 deg")

- `tss.l4_retrieval.tilt_sweep` and the study `wp6_tilt_sweep`: the total height sigma and its coverage at 0 to 10 deg from the pinned `wp6_p6d_budget` levels, in closed form (the tilt only scales the lateral term), no chain run;
  checked against the pinned table at 10 deg and 0 deg (agreement to 1e-11 m).  Figure `wp6_tilt_sweep`.  Section "The tilt sweep" of `docs/error-budget.md`.
- Result: the lateral term adds 10 % to the total sigma at 1.0 to 4.1 deg depending on the configuration; at the IRI gradients at 15 deg N (5.4 to 9.5 deg) it sets the total.
- WP7 reads `tilt_table(config)`.  Pin `data/reference/wp6_tilt_sweep` (strict run on the PC), TV section and PRs: see the thread.

## Oblique echoes, A1: off-vertical truth rows (2026-12-26, branch `claude/project-thread-2xhfxo`)

Andrew decided on 26 December 2026 that oblique echoes are inside the dissertation and are to be modelled and
characterized (SCI-25, INS-16, Open Item 10; links between spacecraft, MIS-06 and SCI-28, Open Item 14, are case B).
The plan is `oblique_echo_plan_2026-12-26.md` in the project files; Andrew concurred the same day with the three scope
choices (analysis only for the vector-receive goal, a parametric wall, case A before case B).

* **Built (A1):** `tss.l1_propagation.offvertical` (was a stub).  `TiltedLayer` (the vertical profile tilted about the
  column below the spacecraft: group path is cos(tilt) times the vertical one, absorption likewise, the echo arrives
  from the tilt angle and replaces the vertical trace) and `BubbleWall` (a tanh density step of ratio `N_out / N_in`,
  scale length and normal distance, seen from inside the depletion, adds a trace between the local plasma frequency and
  sqrt(ratio) times it).  `off_vertical_echoes` makes the rows, `merge_off_vertical` adds them to a tier's echo set.
  Rows are flagged `clutter:offvertical:<kind>` (L2 and the truth scorer already treat that prefix as off the trace)
  and carry `aoa_deg`.  Tests `tests/unit/test_l1_offvertical.py` (13): zero tilt reproduces the analytic tier to
  1e-5, the cos(tilt) law, a linear-ramp closed form for the integral, the band edges of the wall, the Doppler's line
  of sight.  Figure `offvertical_truth`.
* **Limits, stated:** infinite smooth plane, so the amplitude is a specular upper bound (a study sets
  `roughness_loss_db`); ordinary mode without the field (exact across the field at the magnetic equator, approximate
  elsewhere), so compare against a `group_index="field_free"` vertical tier; X mode not generated; the wall's vertical
  gradient along the ray is neglected.  Nothing here says how strong a real wall echo is.
* **Not done:** A2 PHaRLAP fans (needs Andrew's yes before the long run), A3 retrieval bias, A4 the INS-16 flag against
  truth, A5 arrival-angle analysis, case B.  `verification_status.yaml` rows SCI-25 and INS-16 stay open; the WP8
  thread (branch `claude/wp8-zawdie`) records the boundary answer there, so this branch does not touch the file.

## Oblique echoes, A3 to A5 (2026-12-27, merged in PR 135, rates and A2 pins in PR 139)

Full numbers and limits are in `docs/oblique-echoes.md`.  The numbers to cite are the strict pins `oblique_a3_rates` (756 chain runs,
36.9 min, seeds 31 to 37 for walls, 31 to 48 for clean cases, flag frozen at revision 2) and `oblique_a5`; the 126-run pins
`oblique_a3` and `oblique_a3_dev` are kept and not cited (18 cases per cell, and they disagree).  The manifests record the
preceding pin commit, because a finished pin is an uncommitted folder and `--strict` refuses a dirty tree.

* **A3:** the wall echo is visible in all 630 wall cases and contaminates the profile in 124 (20 %, 17 to 23 %), none at 400 km,
  raising the height error by a median of 12.4 km (4.6 to 14.3 km) in those.  A tilt of 10 deg changes it by 0.3 km.
* **Rescore with only PHaRLAP-confirmed echoes (the headline; `oblique_a2_all`, `oblique_a3_confirmed`, `oblique_a3_confirmed_by_distance`, strict 27 Dec, 20.5 min on 10 workers):**
  same seeds, design and flag, but an A1 wall row is kept only where the PHaRLAP fan returned at the nearest traced frequency (27 % of wall rows dropped).  Near walls (20 and
  50 km): contaminated 36 of 252, 14 % (11 to 19 %); median height-error change 47 km (17.5 to 57.7); flag detection 23 of 36, 64 % (48 to 78 %).  All distances: contaminated
  42 of 630, 7 % (5 to 9 %), 48.2 km, detection 24 of 42, 57 %.  27 of 36 near contaminated profiles are high-night.  The unconfirmed numbers below are the comparison.
* **By wall distance (`oblique_a3_by_distance`, derived from the pinned cases, `scripts/oblique_a3_by_distance.py`):** the headline is the near walls, where A1
  agrees best with PHaRLAP.  At 20 and 50 km: contaminated 46 of 252, 18 % (14 to 23 %); median height-error change 54 km (49 to 60 km); flagged 18 of 46, 39 % (26 to 54 %).
  The pooled 20 %, 12.4 km and 49 % are not an upper bound (the median is lower and the detection higher), and 33 of the 46 near contaminated profiles are high-night.
* **Case B, B2 (27 Dec, `oblique_b2`, `tss.l1_propagation.oblique_links`):** the stratified closure test reproduces the nisc-verify oblique link exactly (21 frequencies, 7.8 to 11.8 MHz, Chapman) and PHaRLAP's with IRI-2020 profiles (28, 5.0 to 10.4 MHz); four-link totals 127 and 126 against the paper's 129.  Oblique reach is 100 to 500 km at 500 km altitude, 0.9 to 3.3 Mm at 900 km and 2.8 to 5.2 Mm at 1400 km, so a 12 or 36 spacecraft Walker constellation has no links at 500 km and gives every spacecraft a partner only at 1400 km with 36.  The 128-spacecraft pattern (8 planes, `oblique_b2_128`, coordinator's call) gives every spacecraft a partner at 1400 km in all five classes, 34 to 100 % at 900 km and almost none at 500 km.  Andrew decided on 27 December 2026 to record these link results under MIS-06 (geometry only, no interference); SCI-28 stays TBD until WP12 gives the interference rates, and the 90 % candidate is withdrawn (`docs/oblique-echoes.md`).
* **Case B, B1 (27 Dec, `data/reference/chartier2022_b1`, not a study):** the authors' Fig. 2 script through PHaRLAP 4.7.4 and IRI-2020 closes 98 of 273 on the paper's three links and 126 of 364 with the reverse oblique link (paper: 129; nisc-verify's Chapman tracer: 100).  Vertical links close from 2.0 MHz, the oblique link from 5.0 MHz, foF2 is 9.08 and 8.82 MHz.  See `docs/oblique-echoes.md`.
* **A4 (`tss.l3_signal.offvertical_flag`):** revision 2 flags 10 of 108 clean cases (9 %, 5 to 16 %), 61 of 124 contaminated walls
  (49 %, 41 to 58 %) and 50 of 506 other walls (10 %).  The detection ranges from 26 % (50 km) to 67 % (20 km) with wall distance and
  differs a lot between profiles.  Misses are smooth follows of the wall echo.
* **A5 (`oblique_a5`):** the V6 option needs 7 to 31 dB per sweep for echoes at 90 to 15 deg; V3E, V3H and WW are held by their
  calibration rms at small angles.
* **A2 (`oblique_a2`, `oblique_a2_uniform`, strict 27 Dec, 41 s and 46 s):** PHaRLAP agrees with A1 at the V2 rule in 68 % of 643 rows with an echo in
  both (median signed range difference -0.3 %), and in 94 % with no vertical gradient (control, +0.3 %).  Agreement falls with wall distance (92 % at 20 km, 28 % at
  200 km).  A1 has an echo that PHaRLAP lacks in 221 rows (5 in the control), so the vertical gradient removes distant wall echoes and A1 is a loose upper bound
  there.  **The first A2 pins (branches `claude/oblique-pins3`, `-pins4`) carry a bug and are not to be merged or cited:** `tss_offvertical_fan.m` converted longitude at
  the ground radius, putting the wall 7.9 % too far.  The uniform control found it; run that control first in any later ray-trace comparison.

## WP7 start rules for the 40 m antenna (2026-12-27, branch `claude/wp7-start-finder-1798401000`)

Three options, all off (or as before) by default; `docs/tracker.md`, "Three start rules for the 40 m antenna".

* `ring_zero` (22 km window): the resonance start and the upper-hybrid reading take only columns that ring from the first range cells.  `start_agree`: keep a
  resonance start that agrees with the trace floor (`kept_floor_agreed`).  `start_support_floor=False`: `start_support` covers resonance starts only.
* Held-out 40 m, both rules: wrong starts 22 to 3 of 96 at 1400 km, 4 to 1 of 97 at 900 km; SCI-07 within 20 km 58 to 78 and 82 to 85; SCI-05 73 to 91 and 91 to 93.  One scene
  worse of 248 (7.5 to 10.7 km).  At 5, 10 and 20 m no scene is worse; 2 are better.  The first window (16 km, half the cells) moved 29 starts at 5 to 20 m; it is replaced.
* The audit that blamed gyro harmonics was wrong (it matched lines within 5 %): the false starts are the first O-trace columns above the cut-off, and 7 are the clutter string above 1 f_H.
* Clutter-off 400 runs (exploratory): the 40 m deficit at 900 km does not survive without clutter (SCI-07 0.93 against 0.93); at 1400 km 0.77 against 0.73.
* `start_support` keeps a trace-floor start in route two at 900 km, 5 m, and drops the real weak trace: high_night coverage 0.98 to 0.70.  `start_support_floor=False` removes it.
  Defaults not changed; the 5 m 900 km route-two pin is rule-off, the 10 m and 20 m pins rule-on (not like for like).
* Nothing pinned.  A rerun of the 40 m cells with the options on (about 45 min) and a decision on the defaults are Andrew's.

### WP7 P3 reruns (2026-12-27): 40 m with the start rule, and the 900 km C3 check at 10 and 20 m
Branch `claude/wp7-reruns-pin-*`, stacked on `claude/wp7-start-default-1798380175` (the start_support default).  Strict at c557f89, clean tree, run by `python scripts/wp7_p3_run.py --stages s40,walls10,route10,walls20,route20` (08:32 to 11:10 MST); comparison of the C3 runs: `scripts/wp7_p3_compare_c3.py`.  Five new pins; no existing pin is touched.

* **40 m rerun, `wp7_p3_sweep_40m_startrule`** (16 cells, 100 scenes, same scene sets and seeds as `wp7_p3_sweep`, 1,600 runs, 0 failed).  The share of scenes starting more than 20 % below f_N falls from 1 to 30 % to 0 to 5 % in every cell.  SCI-05 share at threshold rises in all 16 cells, SCI-07 in 15 of 16 (the 1400 km O1 min cell gains 0.015, from 0.746 to 0.761).  157 runs changed (all with a new start): SCI-05 span better in 149 and worse in 8, SCI-07 error better in 156 and worse in 1 (1400 km, O2, min, scene 2: 139 to 192 km).  Closing cells (the label `closes at threshold where evaluated`): 32 to 35 of 64; the 40 m antenna now closes in all four 500 km cases (2 before) and in 700 km O2 max (none before); nothing changes at 900 and 1400 km.  Comparison: `scripts/wp7_p3_compare_40m.py`.
* **900 km C3 check at 10 and 20 m** (`wp7_p3_c3_walls_900km_10m`, `..._20m`, `wp7_p3_c3_route_two_900km_10m`, `..._20m`; 0 failed).  Walls, entry edge, `change` rule, drift scatter at 4.4, 8.7, 10 min: 5 m 373, 189, 164 m/s; 10 m 403, 204, 177; 20 m 401, 203, 177 (500 km 127, 64, 56; blind rule 276, 140, 122 at every antenna).  Before the edge the screen flags 29 to 54 % of sweeps at 10 m and 41 to 57 % at 20 m (5 m 17 to 28 %, 500 km 1 to 12 %): a larger antenna does not make the wall check carry over, and the false-alarm rate is higher.  Route two (robust sigma_w, shift case, tracker start, at 1, 2, 4.4, 8.7 min): 5 m 118.6, 40.0, 19.0, 6.9 m/s; 10 m 48.1, 23.2, 11.4, 5.4; 20 m 64.5, 26.2, 15.7, 7.5 (500 km 11.7, 5.0, 2.8, 1.1).  The 10 m antenna is the best of the three but is still about four times worse than 500 km at 1 to 4.4 min, and about five times at 8.7 min, so SCI-23 at 900 km stays open for all antennas.
* **Not repinned.**  Pins that the start default could move (`wp6_p6c_walls`, `wp6_p6c_route_two`, `wp7_p3_c3_*_900km` at 5 m) were not rerun; the Chapman and simulated ISIS-1 probes saw the rule fire in none of 640 runs.  Andrew decides about rerunning them.

### WP7 P3 diagnostics (2026-12-27): why the 900 km scatter is larger than at 500 km
Branch `claude/wp7-diag-1798396347` (stacked on `claude/wp7-reruns-pin-1798393137`).  Strict at ca84005, clean tree, run by `python scripts/wp7_p3_run.py --stages walls10_truth,walls5_rule,route5_rule --workers 14` (11:44 to 13:00 MST; Andrew: "Yes, run both").  Three pins, no earlier pin touched.

* **`wp7_p3_diag_walls_900km_10m_truth`** (972 ionograms, 6.6 min): the 10 m walls run at 900 km with **no thermal noise and no clutter**, and the depletion screen reading the **true** O trace (`reading="truth"`), against the tracker's trace in the same noise-free sweeps.  Drift scatter at 8.7 min, rigid, `change` rule: 140 m/s from the tracker's trace, 101 m/s from the true trace, 164 to 204 m/s noisy (10 m pin) and 64 m/s at 500 km.  Entry-edge error std 47.9 km (tracker), 45.4 km (truth), against 28.7 km at 500 km.  With the true trace the screen flags 36 % of the sweeps before the edge (500 km: 6 %), all with the `late_start` signature, whose 3.5e5 Hz limit was set at 500 km.  **So noise accounts for about a third of the 900 km walls scatter, and most of the rest is the screen's signatures (tuned at 500 km), not trace quality.**
* **`wp7_p3_c3_walls_900km_5m_rule`** (972 ionograms, 27.7 min): the 5 m 900 km walls check with `start_support` on.  Every value equals `wp7_p3_c3_walls_900km` (rule off): the start rule does not move the walls result.
* **`wp7_p3_c3_route_two_900km_5m_rule`** (1,518 passes, 40.2 min): route two at 5 m, 900 km, `start_support` on.  The noise-free rows equal the rule-off pin (so the 6 to 12 times larger noise-free height-shift error is not the start rule), but **the clutter-on tracker rows move on two of the six profiles**: `mid_day_min` coverage 1.00 to 0.96 and 95th percentile 189 to 895 m/s, `high_night` coverage 0.98 to 0.70 and 95th percentile 409 to 1,293 m/s (median 75 to 33 m/s).  Over the six profiles the shift rows at 1.0, 2.0, 4.4, 8.7 min go from coverage 1.00 / 1.00 / 1.00 / 0.99 to 0.94 / 0.94 / 0.95 / 0.94, robust sigma 118.6 / 40.0 / 19.0 / 6.9 to 101.3 / 33.1 / 20.8 / 6.3 m/s, 95th percentile 943 / 241 / 89 / 51 to 1,620 / 583 / 371 / 158 m/s.  `wp7_p3_c3_route_two_900km` (rule off) is therefore not the rule-on number, and the earlier statement that the rule fired in none of 640 probe runs does not cover this chain.  Andrew decides about repinning.
* **Truth-trace route two (exploratory, not pinned, not strict):** 2 profiles, shift case, noise-free, truth start, tracker's trace against the true trace (`truth_trace` option, stages `route{5,10,20,500}_truth`, not run in full): median |height-shift error| 739 to 21 m at 900 km 10 m, 710 to 21 m at 20 m, 1,148 to 21 m at 5 m, 227 to 89 m at 500 km 5 m.  The 900 km noise-free error is the tracker's trace and sample selection (the tracker reads about 30 % of the sweeps that have a true O echo), not the geometry or the retrieval.  The full stages take about 7 to 8 min each on 18 workers and wait for Andrew's yes.

### WP7 P3 figures (2026-12-27)
Branch `claude/wp7-figures-*`, stacked on `claude/wp7-reruns-pin-1798393137`.  Three registered figures drawn from the pins, no new run: `wp7_p3_closing` (cases closing at threshold by altitude and antenna, and the SCI-07 share, with the 40 m cells from `wp7_p3_sweep_40m_startrule`), `wp7_p3_40m_startrule` (SCI-05 and SCI-07 shares of the 16 crossed 40 m cells, before and with the start rule) and `wp7_p3_c3_900km` (route-two and walls drift scatter at 900 km for 5, 10 and 20 m against the 500 km pins).  They feed the new Technical Volume chapter on the WP7 results.  `tests/unit/test_wp7_p3_figures.py` (12 tests).

**Pin: `wp7_p3_sweep_40m_startfinder` (2026-12-28, strict at d158423).**  The 16 crossed 40 m cells with `ring_zero` and `start_agree` on (stage `s40_start`, `trade_space.full.tracker`),
1,600 runs, 0 failed, 0.75 h.  Against `wp7_p3_sweep_40m_startrule`: wrong starts 4 to 0, 16 to 4, 27 to 3 and 95 to 27 of 400 at 500, 700, 900 and 1400 km; SCI-07 within 20 km 394 to 399, 377 to 390, 327 to 350, 246 to 309;
137 runs changed, 6 worse (one pass turned fail: 900 km O2 min index 19, 19.2 to 23.2 km); closing crossed cells 35 to 40 of 64.  1400 km O1 min is barely helped.  Defaults are not changed, the TV not edited
(`tab:wp7closing`, `tab:wp7startrule` would change if Andrew adopts the options).  Details: `data/reference/wp7_p3_sweep_40m_startfinder/README.md`.

### WP7 P3 truth-trace route two (2026-12-28): pinned diagnostics
Strict at 4ba332e, clean tree, `python scripts/wp7_p3_run.py --stages route5_truth,route10_truth,route20_truth` (22:55 to 23:13 Denver, about 6 min each).  The folders `wp7_p3_diag_route_two_900km_{5,10,20}m_truth`
are pinned (one seed, 150 pairs; note in `data/reference/wp7_p3_diag_route_two_900km_truth.md`).  With the true O and X ranges inverted, the noise-free height-shift median error at 900 km is 42, 51, 45 and 53 m at 1, 2, 4.4 and 8.7 min at
every antenna length, against 1.0 to 3.0 km with the tracker's trace (500 km, 5 m: 254, 204, 68 and 132 m), so the 900 km error is the trace the tracker reads.  The drift error improves clearly only at 5 m (median 44 to 23 m/s at 1 min),
little at 10 m, not at 20 m.  `sigma_w` does not apply to one seed (it is the spread down the seeds, three or more needed).  This replaces the "exploratory, not pinned" bullet above.  The tracker rows inside these runs are not like for like with the pins.

## At-a-glance figure set (2026-12-31): the processing train, the defaults and the performance
Branch `claude/figure-set-1798680417`, from master (ae2679c).  Sixteen registered figures drawn from the pins and the live code, no study run; the data and the notes are in `src/tss/figures/glance_{train,perf,limits}.py`, the tests in `tests/unit/test_glance_figures.py`, the PDF and PNG in `figures_out/glance_*`.
The Technical Volume chapter that uses them is `tv_glance.tex` in the Dissertation repository (branch `claude/figure-set-tv-1798680417`).

| Figure | What it shows | Reads |
|---|---|---|
| `glance_chain` (A1) | L0 to L5 and the drift branch, with the live tier names | `config/default.yaml`, the tier classes |
| `glance_case_chain` (A2) | one Chapman case through every layer | `data/reference/glance_case` |
| `glance_tracker`, `glance_retrieval` (A3, A4) | the tracker and the retrieval step by step, same case | `glance_case` |
| `glance_instrument` (A5) | step law, sweep time, dipole efficiency | `default.yaml`, `wp3_antenna_scale` |
| `glance_switchboard` (B1) | every default on or off, read from the code, with the reason for each off | `TrackerSettings`, `peak.DEFAULTS`, the tier classes |
| `glance_defaults_timeline`, `glance_defaults_effect` (B2, B3) | the defaults by date with the measured effect, cumulative on the same 400 ISIS-1 records | the WP4 to WP6 M2 pins, `wp7_p3_sweep*` |
| `glance_scorecard` (C1) | verification status of the 78 requirements and the headline marks | `verification_status.yaml`, the WP6 and WP7 pins |
| `glance_m2_gate`, `glance_height_budget`, `glance_wp7_map` (C2, C4, C5) | gate shares by segment, height-error terms and tilt sweep, WP7 closing map and the 900 km C3 check | `wp6_startdefaults_*`, `wp6_p6b_m2_isis1`, `wp7_p3_sweep_defaults2`, `wp7_p3_c3_*` |
| `glance_sci01_isis`, `glance_c3_drift`, `glance_oblique`, `glance_band_edge` (C3, C6, C7, C8) | the open SCI-01 limit, drift routes one and two and the walls, oblique echoes, band edge and sky bracket | the pins named in each figure's footer |

* **Pin carried from PR 151.**  `data/reference/wp6_startdefaults_tilt_sweep` (strict at c50be54) is copied unchanged from open PR 151 (head 23f34a2) so the height-budget figure can read it; if PR 151 merges first, the copy is identical.
* **`data/reference/glance_case`** is an illustration, not a cited result: one Chapman `mid_day_min` case, seed 1, clutter on, the live defaults, made by `scripts/glance_case.py` in 15 to 25 s from a working tree (its `case.json` records the commit and whether the tree was dirty).
* **Dropped.**  The A5 link budget at 500, 900 and 1400 km: no pin holds an altitude-by-altitude link budget for the current instrument (`wp3_link_budget` is the inherited point design); the sky bracket (C8) and the WP7 map (C5) carry that content.
* **Limits the figures state.**  SCI-01 is not verified on ISIS data (the ISIS-1 "truth" peak is a Chapman cap, 363 of 400 runs); SCI-15 and SCI-23 open at 900 km; ox_gap costs 5 m route-two coverage (0.86 against 0.98 at 2 min, one profile); Rev H, the SRM and `srm_catalog.yaml` were moved to the final WP6 numbers on 2026-12-31 (section below); `verification_status.yaml` is older than the pins (the scorecard draws its counts as stored).
* **A2 scales (2026-12-31, Andrew's review).**  `glance_case_chain` now uses one frequency axis (log, 0.33 to 20 MHz, the same ticks) in all five plots, one altitude axis (90 to 700 km) in (a) and (e) and one range axis (0 to 800 km) in (b), (c) and (d), with the axes shared in code.  Every marker has a legend entry (true peak, streak column, O and X samples, the trace-end cut, start f_N, cusp foF2, peak fit), and O and X have the same colours in (b) and (d).  No data or number changes.

## WP6 numbers in Rev H, the SRM and the requirement files (2026-12-31, Andrew: "Update the WP6 numbers")
Branch `claude/wp6-numbers-reqs-*`, from master (1db8fb8); the Dissertation side is `claude/wp6-numbers-revh-*` (`Plans/amend_revh_2026-12-31.py`, `Plans/amend_srm_status_2026-12-31.py`).  No study run.

* **What moved.**  The numbers quoted in Rev H and the SRM (SW-01 status line, SCI-01, SCI-23 and the section 5.5 table, MIS-10 explanation, status lines of SCI-05, SCI-07, SCI-15, SCI-18 and SCI-23) now come from `wp6_startdefaults_*`: entry edge 122, 62, 54 m/s (was 127, 64, 56), mean of both edges 69, 35, 30 (was 74, 38, 33), pooled 114, 58, 50 (was 117, 59, 51), ISIS-1 hmF2 46.1 km and NmF2 13.9 % (was 46.6, 14.0), beyond 3 sigma 0.124 and 0.202 (was 0.126, 0.201).  The M2 gate (93.1 % and 95.3 %) stays on `wp6_p6b_m2_isis1`, which keeps the earlier start rules.
* **Not changed.**  No requirement, threshold, goal or sense.  The MIS-10 lower bound stays at 6.6 minutes, although the final pins give 6.09 minutes at 50 m/s on the equatorial evening (the share within 50 m/s at 6.6 minutes is 65 %, was 64 %): Andrew kept it (31 December 2026: "keep the MIS-10 but note the new analyzed limit"), and the analysed limit is noted in Rev H, the SRM and `verification_status.yaml`.
* **Generated files.**  `srm_catalog.yaml` regenerated from the amended workbook; `docs/verification-status.md` and `tv_vv_status.tex` from `verification_status.yaml`, whose SCI-01, SCI-05, SCI-07, SCI-15, SCI-18 and SCI-23 entries carry `updated: 2026-12-31`.  `make_verification_table.py` now turns `(TV sec:label)` into a section reference, so the 900 km sentences that PR 119 had typed into `tv_vv_status.tex` by hand are in `verification_status.yaml` and survive a regeneration.

## WP8 close-out: status refresh, schematic review and PC runs (2026-12-31, Andrew: "Start WP12 and WP8 so they are being done over night")
Branch `claude/wp8-closeout-*`, from master (daa789f).  No study run.

* **Schematics.**  Andrew accepted the concept sheets (30 December 2026, 9:44 PM Denver): "The schematics are acceptable and can be closed, building the prototype is outside the dissertation scope and they are simply a rough cut for demonstration of how it could be accomplished."  INS-21 moves from open to verified (concept level).  INS-33 moves to partial: T0.6 is a bench test and outside the boundary, the digitiser model is not chosen (O8), and the A2 digitiser B04 is not established as clocked (O9).  It is not described as shown by measurement.
* **Other entries refreshed.**  SCI-23 from verified to partial (the 500 km result does not reproduce at 900 km, where its threshold applies for O2 and O3).  SCI-25 and INS-16 from open to partial: the off-vertical flag was scored against PHaRLAP-confirmed wall echoes (`oblique_a2_all`, `oblique_a3_confirmed`).  Counts: 17 verified, 32 partial, 3 through, 6 open, 14 declared, 6 outside.
* **V4.**  New check `isis1_peak_comparison` reads `wp6_startdefaults_peak_isis1` (hmF2 46.1 km against 20 km, NmF2 13.9 % against 15 %: partial).  `isis1_profile_comparison` prefers `wp6_startdefaults_m2_isis1` when it exists and otherwise reads the p6b M2 pin and says that it predates the start rules of 29 December 2026.  That M2 run on the final defaults is not pinned yet.
* **PC runs (31 December 2026, branch `claude/wp8-pc-runs-*`, merged into this one).**  Transcription verifier: 257 of 257 quantities agree after two MATLAB fixes (antenna efficiency extrapolation, feed-loss noise referred to the receiver input as in review item M-13), pin `wp8_transcription`, nothing declared.  The inherited link budget holds the antenna efficiency at its 1 MHz value below 1 MHz; checked afterwards (`docs/antenna-efficiency-check.md`): no pinned result depends on it.  SW-03: pin `wp8_sw03_mislabel`, X read as O gives +31.9 % density and +47.7 km height on noise-free scenes, SW-03 partial.  Zawdie isolation (exploratory, not pinned): no single input explains the 178 km or the 44.7 dB, hmF2 AMTB moves the reflection to 177 km, the X-mode field term raises the total by 1.5 to 1.7, IRI-2016 not available on the PC.  Zawdie with the field (Andrew, 31 December 2026): study `zawdie_absorption_field`, pin `wp8_zawdie_absorption_field` (IGRF, strict): day total 29.0 dB against 19.2 field-free and the paper's 44.7, 3 of 18 items reproduced, 39.1 dB on the paper's own profile; the field-free pin is still the V3 verdict.  M2 on the final defaults: pins `wp6_startdefaults_m2_chapman_on`, `_chapman_off`, `_isis1` (237 min), within 0.2 points of the run of 25 December, gate passes.  V4 reads the new pin.  `tss verify --level all`: 27 checks, 20 pass, 1 fail (Zawdie), 4 partial, 2 not run.
* **Not done.**  The NeQuick 2 tier (V2 `iri2020_vs_nequick2`): no reference implementation could be fetched, so it needs Andrew to approve a download or supply NeQuick 2 files (`TSS_NEQUICK_PATH`).  Whether to add the field-included absorption to the Zawdie study (revisits the 24 December decision).  Technical Volume M2 tables still quote the run of 25 December.

## Gate M4 closed (2026-12-31)

Andrew, 31 December 2026, 3:44 PM Denver: "Close M4 gate."  It answered a post that gave the closure wording (500 km closes for all four antennas, 700 km for 10, 20 and 40 m, no antenna closes in all four cases at 900 km, nothing at 1400 km, which stays a usable altitude that loses its low-density returns), recommended the design point (10 m antenna up to 700 km, 900 and 1400 km usable with stated limits) and asked to pass the gate and freeze features.  He did not name the wording or the design point separately, so both are recorded as the recommendations his message answered and taken as accepted.

* **Freeze.**  Tracker defaults `ring_zero`, `start_agree`, `ox_gap`, `ring_partner` on; `start_support_floor` and `ox_gap_bridge` off.  Pins: `wp6_startdefaults_*`, `wp7_p3_sweep_defaults2`, `wp7_p3_refine_borderline`, `wp7_p3_sky_plus2p4db*`, `wp7_p3_power_1400km`, `wp7_p3_c3_*_defaults`.  No pinned result changes with this entry and no code changes.
* **Stated limit.**  The drift checks (SCI-23 walls and route two) were run at 500 and 900 km, not at 700 km.
* **Record.**  Dissertation `Plans/WP7_P4_closure_and_M4_review.md` section 5, the Technical Volume (`tv_wp7.tex`, `tv_architecture.tex`), `Plans/README.md` and `CLAUDE.md`.
* **Next.**  Paper 1, the sensitivity model.

## Topside-to-bottomside link for skywave HF (2026-12-31, Andrew: "Can our models show any correlation between the topside and bottomside where OTH and geolocation is more direct?")
Branch `claude/project-thread-g9fse4`, from master (300b251).  Exploratory until the strict pins are cited; `docs/topside-bottomside-link.md` has the whole account.

* **Built.**  `l1_propagation/oblique_ground.py` (one-hop ground-to-ground tracer; against PHaRLAP `raytrace_3d` within 0.13 % in ground range), `matlab/tss/tss_oblique_ground.m` and `tss_link_profiles.m`, studies `topside_bottomside_link` (1536 simulated truths) and `topside_bottomside_link_isr` (30 radar windows, 22 paired ISIS-2 cases), figures `link_peak_share`, `link_update_dose`, `link_isr_check`, tests `tests/unit/test_topside_bottomside_link.py`.  No default, pin or feature changed.
* **Result.**  A perfect (foF2, hmF2) update removes 96 to 97 % of the reference's MUF and skip squared error and 60 to 73 % of the registration and pointing error at 1000 to 3000 km; the topside model option and the F1 layer change nothing below the peak.  An update helps only if its error is below the reference's own (2000 km: 12.0 % MUF and 234 km registration for IRI; 10 % foF2 with 15 km hmF2 gives 11.4 % and 215 km; hmF2 40 km is worse than IRI).
* **On measured radar profiles** the radar peak lowers the MUF error (8.8 to 5.0 % on the 22 paired cases) but not the registration error (the measured bottomside thickness varies about twice as much as IRI's); the TOPIST and layered peaks make MUF worse (20.5 and 30.8 %), consistent with SCI-01 not verified on ISIS data.  Bottomside and topside half thickness are not significantly correlated in the radar profiles (Pearson 0.20, n = 28).
* **Not done.**  The TEC and assimilation route; satellite coverage; a hand check of the radar-truth construction (30 windows, 24 at Millstone).

## Link study follow-ups: the simulated sounder's errors and the TEC route (2027-01-01, coordinator relay of Andrew's "Anything we can do to show that link")
Same branch.  `docs/topside-bottomside-link.md` has the tables; pins `topside_bottomside_link_sim` and `topside_bottomside_link_tec` (strict at 73d4ad5), figures `link_sim_vs_isis` and `link_tec_route`.

* **Simulated sounder (10 m, 500 and 700 km).**  Paired peak errors from `wp7_p3_sweep_defaults2`: foF2 rms 6.8 and 17.1 %, hmF2 rms 26 and 61 km, correlation -0.89 and -0.95, heavy tails.  Against the IRI reference at 2000 km the update helps most truths (71 and 62 % better in MUF) but the RMS MUF error is worse (18.8 and 20.1 % against 12.0 %); skip improves 47 % and registration 29 % of the squared error at 500 km; at 700 km skip is 25 % and registration 7 % worse than the reference (242 km against 234 km).  Used only where the reported hmF2 sigma is at most 20 km (33 to 41 % of scenes), MUF stays at the reference's level and registration improves about 19 %.  Separate from the ISIS-2 result, where the TOPIST and layered peaks are worse than IRI.
* **TEC route.**  On 768 truths with one of three IRI topside options, the model's slab thickness gives foF2 error 13.2 % (exact TEC) and 14.1 % (10 % TEC error); a measured topside shape gives 2.2 to 3.7 % (exact) and 5.3 to 6.0 % (10 %) at shape errors of 0 to 10 %, and beats the model up to about 45 % shape error.  MUF 6.1 to 7.5 % against 12.3 % for IRI and 16.7 % for the model slab.  The shape is the truth's scaled by an error, not a retrieval.
* **Private names** of `topside_bottomside_link` became public (`score_task`, `read_rows`, `scenario_name`) so the studies share them; the pinned run is unchanged in behaviour.

## Why the retrieval misses hmF2 by 100 to 300 km (2027-01-01, Andrew: "Yes" to finding out what causes the large peak-height misses)
Branch `claude/project-thread-29bq6s`, from master (095f334).  Exploratory; no default, configuration or pin changed (the freeze since M4 holds).  `docs/hmf2-misses.md` has the tables; scripts `scripts/hmf2_miss_*.py`, results in `data/exploratory/hmf2_misses/` (the level table `levels10.pkl` is rebuilt by `hmf2_miss_tables.py`), figures `hmf2_misses_where`, `_anatomy`, `_causes`, `_flags`, `_fix`.

* **Where.**  Pin `wp7_p3_sweep_defaults2`, 10 m: 5.6 and 13.6 % of scenes miss by over 50 km at 500 and 700 km (1.5 and 7.4 % over 100 km), 91 to 100 % of them underestimates.  They sit at foF2 over 10 MHz (17 and 39 %) and under 3 MHz (11 and 38 %); solar-maximum day at 700 km is the worst cell (27 %).  The same scenes miss at 5, 20 and 40 m.
* **Cause.**  The tracked O trace runs past the cusp onto strong clutter echoes (ground return; median 19 dB), so the cusp fit takes foF2 too high or fails and the peak sits too low (often at the 100 km bound): 57 of the 74 misses over 50 km and 34 of 35 over 100 km.  Valid levels are accurate (1 to 3 km).  Cutting the trace at the true foF2 (oracle) fixes 56 of 74 in a one-change rerun; an oracle foF2 alone, no prior, ground foF2 first and 12 fit points do not.  Starting value and O/X confusion are excluded.  A smaller second class (trace stops at 0.6 to 0.7 foF2, solar-minimum night) gives over-estimates of 30 to 73 km.
* **Flags.**  On held-out scenes at a 20 % cost in good scenes: combined 96 % of misses over 50 km, cusp-fit rms 80 %, gap in scale heights 73 %, low estimated hmF2 66 % (97 % of those over 100 km), reported hmF2 sigma 41 %; fit at the bound catches 35 % and 74 % for 0.1 %.  The existing foF2-disagree flag catches 4 %.
* **Trials (exploratory, per call only).**  `trace_end_max_cut` 0.5 cuts the 700 km RMS from 61.3 to 48.2 km; cusp trim 20 to 57.7 km but harms 10 of 100 good scenes; `trace_end` off does nothing; a range gate at the spacecraft altitude helps 31 of 74 and harms 13 of 100.  No setting approaches the oracle; a trace-end rule that uses the trace shape is a design task.
* **Decision for Andrew.**  Recommended: reopen the freeze for a reporting-only "peak unreliable" flag (no estimate changes); do not reopen it for a tracker change before a design study after the white paper.  Caveat: simulation only, quantities chosen after seeing all scenes.

### Fixed flag rules on a fresh scene draw, and the link re-scored with flagged profiles left out (2027-01-01, coordinator relay)
Same branch.  `docs/hmf2-misses.md` section 5; rules in `data/exploratory/hmf2_misses/flag_rules_frozen.json` (commit f42524e, before the draw); the fresh draw is `results/hmf2_fresh_draw` (local, strict at f42524e: eight 10 m cells at 500 and 700 km, `sample_seed` 2027, 200 scenes a cell, 1600 runs, 0 failed; not a pin).

* **Flags on new scenes.**  Combined rule: 97.0 % of the 137 misses over 50 km caught (all over 100 km) for 8.8 % of good scenes at the 10 % budget; 98.5 % for 18.6 % at 20 %.  Cusp-fit rms alone 64 and 73 %, fit at its bound 39 % for 0.6 %.  The pinned-scene figures (where fitted) were 96 and 99 %: no overfit.
* **What the flag keeps.**  hmF2 RMS 24 and 66 km fall to 11 and 16 km (combined, 10 %: 92 and 75 % of profiles kept); foF2 RMS 6.0 and 17.4 % fall to 2.0 and 3.0 %; the medians barely move (3.8 and 7.9 km fall to 3.4 and 4.2 km).
* **Link re-scored (2000 km, fresh pool).**  IRI alone: MUF 12.0 %, skip 307 km.  Every simulated peak: 14.3 and 20.4 % (worse) and 190 and 324 km.  Combined flag 10 %: MUF 6.5 and 9.3 %, skip 144 and 241 km, registration (elevation) 165 and 197 km against 234: the flagged peak is useful, the unflagged one is not.  Script `hmf2_miss_link_gate.py` reuses the study's truths, draws and scorer; nothing in `src/` changed.

### The reporting-only peak flag is in the code (2027-01-01, Andrew reopened the freeze for it)
Same branch; `docs/hmf2-misses.md` section 6.  `tss.l4_retrieval.peak_flag` scores 21 reported quantities with the fixed coefficients of the generated `peak_flag_rule.py` (combined rule, 10 % budget) and `attach_peak` stores `flags["peak_flag"]` (`unreliable`, `score`, threshold, budget, reason); the `wp6_peak` row has `peak_unreliable` and `peak_flag_score`.  Reporting only: a one-cell chain rerun of the fresh draw gives identical errors on 200 of 200 scenes and the same flag on all 197 with an estimate; nothing in `src/` reads the label.  Pinned: `data/reference/wp7_p3_flag_fresh` (the fresh draw, strict at f42524e).  Tests `tests/unit/test_peak_flag.py` (fixture `tests/fixtures/peak_flag_rows.csv`).  Open: thresholds per altitude (the pooled one costs 14 % of good profiles at 700 km), the flag on ISIS data, whether the link study should gate on the record.

### The trace-end fix `cusp_end` is built and tested, off by default (2027-01-02, branch `claude/tracker-trace-end-1799100000`, not a default)
Andrew said yes (1 January) to trying it before the white paper is finalized.  `docs/hmf2-misses.md` section 7.  New tracker switch `cusp_end` (`tracker.cusp_end`, `_cusp_fit_window`; settings `cusp_end_window` 8, `_rms_m` 6000, `_fc_margin` 0.05, `_rise_m` 10000; not in the settings record while off): the O trace is cut after the highest sample whose last-eight-sample window fits the cusp curve and rises, before `cusp_fit`.  Designed on the even-numbered pinned scenes, checked on the odd ones, then run through the whole chain on the pinned sweep (789 scenes) and on the fresh draw (1,579, not used in the design).  Fresh draw: hmF2 RMS 23.9 to 17.4 km at 500 km and 66.4 to 27.8 km at 700 km; misses over 50 km 137 to 62, over 100 km 70 to 9; foF2 RMS at 700 km 17.4 to 6.4 %.  Cost: of 1,442 good scenes, 21 are worse by over 10 km (largest 79 km) and 5 become misses (pinned: 7 of 715, none).  The peak flag, frozen on the old tracker and not refitted, still catches 93.4 % of the remaining misses for 9.8 % of the good ones (13.0 % of profiles flagged, 16.5 % before).  Exploratory: no default, pin or configuration changed; the design-point reruns by the alignment thread are made without it unless Andrew decides.  Tests `tests/unit/test_tracker_cusp_end.py`; scripts `hmf2_trace_capture.py`, `hmf2_trace_chain.py`, `hmf2_trace_chain_report.py`, `hmf2_trace_chain_figure.py`; results `data/exploratory/hmf2_misses/chain_*.csv`, `chain_report.md`; figure `hmf2_misses_cusp_end`.  Decision for Andrew: make it the default for the peak step (recommended; changes the white paper's peak-height numbers and the studies that run the peak step), keep it as an option, or drop it.  Open: ISIS ionograms, other altitudes and resolutions, a cap on the cut, a flag refit on the new tracker.
