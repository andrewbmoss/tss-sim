# tss-sim

Modelling and simulation codebase for a low size, weight and power FMCW topside
ionospheric sounder intended for a CubeSat.  This repository supports the
doctoral dissertation of Andrew B. Moss at Utah State University.

The instrument under study transmits under 1 W across HF, 0.33 MHz to 20 MHz,
from electrically small antennas on a platform of 6U or less.  The lower band
edge of 0.33 MHz is a derived number and not a design choice; it comes out of
the minimum sounding frequency study described in `docs/work-packages.md`.  The
simulator exists to answer whether such an instrument can return usable topside
electron density profiles, and to quantify what it cannot do.

The Python package is `tss`.  MATLAB functions carry a `tss_` prefix.  The two
implementations are peers, bridged by files rather than by the MATLAB Engine
API; see `docs/matlab-python-bridge.md`.

## What the simulator is

It is a truth-in, profile-out chain of six layers.  An ionosphere is generated
at L0, echoes are propagated at L1, the instrument observes them at L2, signal
processing forms an ionogram at L3, retrieval inverts it back to a density
profile at L4, and L5 scores that profile against the L0 truth it started from
and against the machine-readable requirement set.

Because truth is known exactly at L0, every error at L5 can be attributed to a
layer.  That is the property the whole design is built around.  The drawback is
that the chain is only as trustworthy as its weakest tier, so each layer carries
more than one fidelity implementation and the verification plan in
`docs/verification.md` compares them against each other and against archived
real data.

## Architecture

```
                 campaign YAML  ──────────────┐
                 (config/campaigns/*.yaml)    │  names one tier per layer,
                                              │  a seed, and the configurations
                                              ▼
  ┌───────────────────────────────────────────────────────────────────────┐
  │                          tss.pipeline.Pipeline                        │
  │            sequencing only, no physics, one RNG per config            │
  └───────────────────────────────────────────────────────────────────────┘
        │
        │  L0  Ionosphere state            src/tss/l0_ionosphere/
        │      truth Ne, collision frequency, geomagnetic field
        │      IRI-2020, NeQuick 2, alpha-Chapman, tabulated
        ▼      ── IonosphereState ──────────────────────────────────┐
        │                                                           │
        │  L1  Propagation                 src/tss/l1_propagation/  │
        │      group delay, amplitude, absorption, O/X splitting,   │
        │      Doppler.  Analytic tier and PHaRLAP ray-traced tier. │
        ▼      ── EchoSet ───────────────────────────────┐          │
        │                                                │          │
        │  L2  Instrument                  src/tss/l2_instrument/   │
        │      sweep generation, electrically small antenna, front  │
        │      end, noise, phase noise, transmit-to-receive leakage │
        ▼      ── ReceivedSignal (+ SweepSchedule) ──┐    │          │
        │                                           │    │          │
        │  L3  Signal processing           src/tss/l3_signal/       │
        │      de-chirp, transform, bin index to apparent range,    │
        │      trace extraction, Doppler and range decoupling       │
        ▼      ── Ionogram ──────────────────┐      │    │          │
        │                                    │      │    │          │
        │  L4  Retrieval                   src/tss/l4_retrieval/    │
        │      virtual height to true height by lamination          │
        ▼      ── DensityProfile ──┐         │      │    │          │
        │                          │         │      │    │          │
        │  L5  Assessment                  src/tss/l5_assessment/   │
        │      truth comparison and requirement scoring             │
        ▼                          ▼         ▼      ▼    ▼          ▼
     Assessment              results/<study>/  manifest.json  figures/
                             per configuration, per requirement ID
```

Every tier registers itself under a layer and a name with `tss.registry`, and a
campaign selects tiers by those names.  Adding a fidelity tier does not mean
editing the pipeline.  The contracts the tiers must honour are in
`src/tss/interfaces.py` and are documented in `docs/architecture.md`.

## Quickstart

```bash
# 1.  Environment.  The pinned environment carries numpy, scipy, pyyaml,
#     pytest, matplotlib and the optional ionosphere model bindings.
conda env create -f environment.yml
conda activate tss

# 2.  Install the package in editable mode.
pip install -e .

# 3.  See which tier implementations are registered.
tss tiers

# 4.  Show the requirement set and check that every entry is traceable.
#     Exit status 2 means at least one entry cannot be used to score.
tss requirements
tss requirements --claim C3

# 5.  Resolve a campaign without running it.
tss config baseline_6u

# 6.  Run the test suite.  No test touches the network.
pytest -q
pytest -q tests/l2_instrument          # one layer
pytest -q -m "not slow"                # skip the long convergence cases
```

MATLAB users start from `matlab/startup_tss.m`, which puts the `tss_` functions
and the PHaRLAP installation on the path.  See `docs/matlab-python-bridge.md`.

Running a full campaign and writing results plus a manifest:

```bash
tss run baseline_6u --out results/baseline_6u --strict
tss verify --level V1
tss figure band_edge_cdf
```

`--strict` refuses to run from a dirty working tree.  Use it for anything
destined for the dissertation, and omit it for exploratory work, in which case
the manifest records honestly that the tree was dirty.

## Repository layout

| Path | Contents |
| --- | --- |
| `src/tss/interfaces.py` | Layer contracts and the objects that pass between tiers.  Read this first. |
| `src/tss/registry.py` | Tier registration and lookup by layer and name. |
| `src/tss/config.py` | Campaign loading, inheritance, merging and validation. |
| `src/tss/requirements.py` | Requirement set loading and scoring. |
| `src/tss/provenance.py` | Run manifests, config hashing, git state, input checksums. |
| `src/tss/pipeline.py` | The L0 to L5 orchestrator.  Sequencing only. |
| `src/tss/cli.py` | The `tss` command line driver. |
| `src/tss/units.py`, `constants.py` | SI conventions, conversions, physical constants. |
| `src/tss/l0_ionosphere/` | Ionosphere truth models and the perturbation library. |
| `src/tss/l1_propagation/` | Echo generation, absorption, magnetoionic splitting. |
| `src/tss/l2_instrument/` | Waveform, antenna, receive chain, link budget, leakage. |
| `src/tss/l3_signal/` | De-chirp, transform, ionogram formation, novel algorithms. |
| `src/tss/l4_retrieval/` | Virtual to true height inversion and the error budget. |
| `src/tss/l5_assessment/` | Truth comparison, requirement scoring, feasibility maps. |
| `src/tss/data/` | External data fetchers and the cache under `data/external/`. |
| `src/tss/studies/` | Named studies that produce dissertation tables and figures. |
| `src/tss/verify/` | The V1 to V4 verification drivers. |
| `matlab/` | `tss_*` functions, `startup_tss.m`, MATLAB-side tiers. |
| `config/default.yaml` | Settings every campaign inherits. |
| `config/campaigns/` | Campaign definitions, one file per run. |
| `config/requirements/requirements.yaml` | The single machine-readable requirement set. |
| `tests/` | Test suite, mirroring the layer packages. |
| `tests/fixtures/` | Checked-in small data, used in place of any network access. |
| `data/external/` | Downloaded external data.  Not checked in.  See `docs/data-sources.md`. |
| `results/` | Run outputs, one directory per study, each with a manifest. |
| `docs/` | Architecture, work packages, traceability, data, bridge, verification, ADRs. |
| `scripts/` | One-off maintenance utilities, for example `import_srm.py`. |

## Claims

The dissertation advances five claims.  The simulator exists to close them.

| Claim | Statement | Status |
| --- | --- | --- |
| C1 | Sub-watt FMCW from electrically small antennas yields usable topside ionograms across the band. | Resolved affirmative where a measured noise reference exists.  Open below 0.6 MHz, which is why WP12 was created. |
| C2 | Range, density precision and along-track resolution are simultaneously satisfiable. | Open and quantified. |
| C3 | Spacecraft motion separates Doppler from range using one transmit and receive pair. | Open.  Principal contribution.  Unstarted. |
| C4 | Leakage is suppressible with commercial software-defined radio hardware. | Open.  This is now the claim the concept turns on. |
| C5 | A vector receive configuration delivers arrival angle and polarization mode separation at this scale. | Open, goal level. |

C1 is stated as resolved only where a measured noise reference exists.  Below
about 0.6 MHz no such reference has been found in the literature, so the claim
is open there and the honest statement is that the band edge derived at
0.33 MHz rests on extrapolated noise.  WP12 exists to remove that extrapolation.

## Work package status

| WP | Title | Status |
| --- | --- | --- |
| WP0 | Close the science requirements | Complete (2026-10-20).  Requirement set at Rev G as amended 2026-10-20 (72 requirements); the set is now Rev H, 78 requirements (SCI 28, INS 35, MIS 11, SW 4), and `config/requirements/srm_catalog.yaml` states the revision. |
| WP1 | Ionosphere truth model and perturbation library | Partial.  IRI-2020 in use; NeQuick 2 and the depletion generator outstanding. |
| WP2 | Propagation and echo model | Partial.  Absorption delivered and tested; the PHaRLAP tier at vertical incidence delivered and checked against the analytic tier (P1); off-vertical truth echoes for a tilted layer and a planar bubble wall delivered (26 December 2026), the PHaRLAP fan check outstanding. |
| WP3 | Instrument model, link budget and leakage | Complete (2026-10-29).  Link budget; leakage model, transmitter impairments, receive chain, residual scoring and the leakage budget (`docs/leakage.md`; studies `leakage_receive_chain`, `leakage_residual`, `leakage_budget`, `wp9_bench`).  C4 closes in simulation with a passive canceller (INS-31) and AM <= -140 dBc/Hz (INS-30) at 35 dB isolation. |
| WP4 | Baseline signal processing chain | M2 met (2026-11-06).  P0: the `wp4_campaign` harness and its clutter-off baseline (`data/reference/wp4_baseline`).  P1: the clutter generator (`docs/clutter.md`), on by default: ground echo, plasma resonances, spread F, broadcast carriers.  With clutter on, the WP3-era extractor loses the O trace (completeness 0.14 to 0.00).  P2: the stated-P_fa detector (`docs/detector.md`), 1e-4 per cell against the echo-free negative-beat half, with sidelobe blanking; INS-10 is noise-limited again with clutter on (median 18.1 dB).  P3: the in-dwell dispersion and step-transition treatments compared (`docs/dispersion.md`, study `wp4_dispersion`); the chirp-rate search over a 64-cell span is the default (loss 0.10 dB median, 1.24 dB p90 for echoes crossing up to 64 cells), the step-transition skirt is accepted, and a Rev G condition (INS-32) is drafted; clutter off, INS-10 median 20.2 dB.  P4: the trace tracker (`docs/tracker.md`), now the default extractor: a rate per detection in the rate search, track-before-detect, O and X labelled by self-consistency under the IGRF field from onboard information only, the ground echo and resonances masked, a cusp model; gate G4 reject + flag.  With clutter on, SCI-05 0.063 and SCI-07 7.9 km median, every run at goal or threshold (P3: 2.34 and 26 fails); labelling error 5.7 %.  P5: acceptance (`docs/acceptance.md`, studies `fmcw_acceptance` and `isis1_retrieval`, `tss.l3_signal.poole_range`).  Poole (1985), Poole and Evans (1985) and Barry (1971) reproduced at their own parameters at waveform and L2/L3 level: 12 items reproduced, 2 differences explained (eq. 59 drops the V*T terms, 305.9 against 300 m/s; Poole's 4 deg is his eq. 82's 4.06 rounded), the echo criterion compared, 5 hardware items not simulated, none open.  All 7,790 usable ISIS-1 records (quality 4 to 9) through the P4 chain, clutter on and off: SCI-05 0.078 median clutter off (0.092 on), N_e error over the measured span 6.4 % median, but 28 % of runs fail SCI-05, rising from 2 % at f_N above 4 MHz to 49 % under 1.5 MHz (labelling error 0.16 median against 0.004 on the Chapman campaign); open for P6.  The `wp4_dispersion` ISIS-1 filter kept the worse-scaled records (index 6 and up; 0 is best); corrected, and G2 and G3 stand.  P6: the M2 campaign (`docs/m2.md`): the six Chapman profiles and all 7,790 usable ISIS-1 profiles, clutter on and off, scored against truth over the measured heights. The P4 chain failed on measured profiles (SCI-05 / SCI-07 at threshold or better 73.1 / 65.3 % with clutter on, against an 80 % rule): under a shallow topside gradient the O trace starts far out and the X start was taken for f_N, and L4 never used the tracker's f_N. Fixed: f_N bounded by the trace floor, the resonance taken at or below it, and L4 starting from the onboard estimate. **M2 met**: ISIS-1 84.6 / 89.3 % (clutter on), 81.8 / 87.6 % (off); Chapman all 30 runs at goal (SCI-05 0.016, SCI-07 3.0 km median). IRI-2020 against the same profiles: 12 % at the SCI-05 threshold, 70 km SCI-07 median; 93 % of the usable records are at solar maximum. Stop at loss and cusp tracking kept as options, off.  WP4 complete pending Andrew's acceptance of the Rev G and TV drafts.  Tracker corrections on by default since 2026-12-05 (`docs/tracker.md`; `preset="legacy"` restores P4): current M2 references `trk_m2_*`, ISIS-1 85.6 / 90.2 % (on), 84.2 / 90.7 % (off); one Chapman run worse (high_night seed 4 off, SCI-07 0.98 to 5.0 km, still goal).  Follow-on (2026-12-11, `docs/tracker.md`, last section): where the retrieval starts late the echoes are lost for several reasons (weak, ledge falls, streak columns, a start too high); the tracker preset `low_start`, **off by default**, takes the ledges and extends the trace downward (SCI-05 span fails on 23 late runs 22 to 17, clutter on; Chapman unchanged). |
| WP5 | Novel algorithms | Complete; gates G3 and G4 closed 24 December 2026, SCI-01 not verified on ISIS data (open risk).  Route one and route two (depletion walls included) run at signal level.  See `RESUME.md` and `docs/work-packages.md`. |
| WP6 | Retrieval and error budget | Complete (2026-12-26).  The tilt sweep (`wp6_tilt_sweep`, 2026-12-26): the total sigma and its coverage at 0 to 10 deg of tilt from the pinned levels, for WP7.  Magnetoionic lamination delivered; Phases 1a and 1b (2026-12-01, 2026-12-02): the propagated uncertainty, the range-sigma calibration, the bias budget, SCI-18 scored on the proposed G1 criterion, the full-chain Monte Carlo.  Redone with the tracker corrections on by default (2026-12-05): tables reinstalled from `trk_sigma_calibration` and `trk_bias` (scale 2.5, lag-1 0.12 so no band, leading-edge share 0); SCI-18 0.84 / 0.63 Chapman, 0.59 / 0.44 ISIS-1; route two sigma_z 75 m (true f0) to 192 m (tracker's start), optimistic by about 2.  G1 decided (2026-12-05): SCI-18 is scored on a sigma for every point and the coverage is stated with its tails, no band.  The start check's 12-step threshold measured by `wp6_f0_threshold` (`trk_f0_threshold`).  The field term and depletion crossings outstanding.  Phase 2 done (2026-12-06, `docs/error-budget.md`, last section): the profile is completed to the peak in L4 (`tss.l4_retrieval.peak`, alpha-Chapman with a free topside scale height, the parabolic layer's spread added to the sigma, foF2 from the tracker's cusp fit with the ground echo as cross-check), switch off by default; L5 reports `nmf2_error_fractional`, `hmf2_error_m`, `coverage_gap_m`; SCI-01 scored as a capability; study `wp6_peak`.  Strict runs `wp6_peak_chapman` and `wp6_peak_isis1` (2026-12-06): Chapman, clutter on, hmF2 median 4.8 km and NmF2 1.0 % (targets 20 km and 15 %, met; the equatorial-evening profile fails, errors not driven by the gap); ISIS-1 against the scene's IRI-peak cap 57 km and 18.6 % (the archive has no scaled F2 parameter). Scaled-F2 test on ISIS-2 (2026-12-07, `wp6_scaled_f2`, `data/reference/wp6_scaled_f2`, `docs/error-budget.md`, last section): the estimator against the TOPIST scaled profiles (a cusp fit too; agreement is not truth) on 46 of 160 passes, from TOPIST's own O trace: hmF2 median -8.7 km, NmF2 -29 %, but where the trace reaches the cusp (6 passes) hmF2 is +66 km with a 21 km sigma and none within 2 sigma, traced to the lamination's first step above the starting frequency (the round trip of TOPIST's profile shows it); NmF2 is -60 % where the trace stops under 0.6 foF2.  The WP4 tracker on the OS2 ionograms (Stage B) is not workable as built: start, ground-echo branch and O/X ordering fail on ISIS-2 pulse ionograms (see the section). First-lamina plan step 1 (2026-12-07, `wp6_first_lamina`, `data/reference/wp6_first_lamina`, `docs/error-budget.md`, last section; measure only, nothing changed): no Chapman run is exposed (f1 / f0 at most 1.11); 6 % of ISIS-1 runs start at 1.2 or more (3 % at 1.6, 1 % at 2.0), they fail SCI-05 at 92 to 100 % and the truth's first echo is at 1.02 f0 in them (the chain started late); the linear first step is +14.6 km (H = 150 km) to +41 km (H = 500 km) at the first level at 1.6, a quarter to six tenths of that over the profile.  Reading: the bias row and flag (Option B) are enough, Option C is for ISIS-2-like data. First-lamina plan step 2, Option B (2026-12-07, Andrew's choice; `tss.l4_retrieval.first_lamina`, `config/uncertainty/first_lamina.yaml` from the pinned step-1 sweep, `data/reference/wp6_first_lamina_budget`, `docs/error-budget.md`, last section): a signed first-lamina term in the bias budget (the 500 km curve at the first level: +7.3 / +41 / +78 km at f1 / f0 of 1.2 / 1.6 / 2.0, zero at 1.1 or less) behind `uncertainty.first_lamina`, off by default, and `flags["first_lamina"]` (ratio, wide at 1.2, the term); the estimate does not move.  On it would move `tab:wp6cover` (ISIS-1 clutter on 0.44 to 0.46 within 1 sigma, predicted bias 0.58 to 1.75 km), so it stays off.  The flag sees the starting value used and misses 9 of 23 late-start runs. WP6 Phase 3, the field-model error (2026-12-07, run while Andrew was away; every choice and its reason in `docs/error-budget.md`, last section): `l1_propagation.lamination.perturbed_field`, study `wp6_field_error` (`data/reference/wp6_field_error`, strict at bb34f33).  With the IGRF-13 ground errors of Beggan (2022, EPS 74:17, Table 1; F 178 nT, I 0.29 deg as one sigma) the height shift is at most 43 m (magnitude) and 118 m (inclination), median over the levels, largest over six Chapman profiles at latitudes 0 to 80; at most 0.05 % in density.  The dipole against IGRF (D5 B, once) gives 0.9 to 3.3 km.  An unsigned `field_model` term (14 to 121 m by the angle at the spacecraft, `config/uncertainty/field_model.yaml`) behind `uncertainty.field_model`, off by default, and `flags["field_model"]`; on, it moves no share of `tab:wp6cover` by more than 0.0022 (`data/reference/wp6_field_model_budget`, strict at fa52ff5), so no cited number.  F4 closed (2026-12-23): no setting of the four F4 switches meets an exit line on the 46 ISIS-2 passes (study `wp6_f4_stage_b`, `data/reference/wp6_f4_stage_b`); a documented limit, all switches off by default. The radar echo census (2026-12-23, `isr_echo_census`, `data/reference/isr_echo_census`, `docs/tracker.md`): of 170 radar-coincident ISIS ionograms the echo reaches 0.85 of the radar foF2 on 63.O/X tracker work (2026-12-23, `docs/tracker.md` last section, `ox_jump_sort`, switches `ox_pair` and `ox_switch_cost` off by default): on the 46 ISIS-2 passes `ox_pair` lifts the found share from 0.33 to 0.39 (median 0.36 to 0.46) and the share on TOPIST's X trace falls from 0.25 to 0.16; the switching cost does not help; no cited number changes; `partial`.  No-trace test (2026-12-23, `isr_no_echo`, switch `no_echo_reject` off by default, `docs/tracker.md`): with the F4 switches it rejects 0 of 106 radar ionograms with an echo and 34 of 45 without; `partial`. Whole-ionogram fit (2026-12-24, `tss.l4_retrieval.whole_fit`, `docs/whole-fit.md`, exploratory, off by default): one smooth profile fitted to the O and X traces together as a checker on the layered retrieval, which stays the default; on 28 radar-coincident ISIS-2 ionograms it gives hmF2 31 km (pass median) against 106 km for the layered retrieval of the same scaled traces, and 36 against 49 km on 60 known-peak scenes; a weak detector of a wrong layered peak; the cross-mode test (`tss.l4_retrieval.cross_mode`, 2026-12-24, off by default) compares the X trace with the one the O-only profile predicts: on simulated traces it passes real structure (59 of 64) and finds every oblique echo, on TOPIST's scaled traces it does not separate anything (22 of 29 inconsistent at 15 km, the scaled O and X disagree); a PHaRLAP case and IGRF show the O and X forward model and the field-aware O inversion are not the cause (`docs/whole-fit.md`); no cited number changes; `partial`. X trace in the layered inversion (2026-12-24, `use_x` off by default, `tss.l1_propagation.lamination_ox`, `docs/error-budget.md` last section): on TOPIST's correctly labelled traces it takes hmF2 from 110 to 31 km absolute against radar, through our tracker's columns it gains nothing yet; `partial`. |
| WP7 | Trade study and design closure | WP7 complete 2026-12-31: P4 done (41 of 64 crossed cells close, 39 firm, after the 400-scene refinement; the 1400 km section and the sky-level sensitivity are in the TV) and **gate M4 closed by Andrew on 2026-12-31** ("Close M4 gate."): features frozen, closure wording and the design point (10 m antenna up to 700 km) taken as accepted, drift checks run at 500 and 900 km and not at 700 km (Dissertation `Plans/WP7_P4_closure_and_M4_review.md`, section 5).  History: P0 (design note) and P1 (feasibility code, the grid, the smoke grid) done 2026-12-24.  P2 (the pilot grid on IRI scenes, pinned `wp7_p2_pilot`) done 2026-12-26; P3 preparation (peak step, sky level, scene allocation, `docs/sky-edge-level.md`) done 2026-12-26; P3 done 2026-12-26 (pinned `wp7_p3_sweep`: 64 crossed and 14 slice cells, 8,760 runs, 0 failed, 4.57 h; 32 of the 64 crossed cells close at threshold, none at 1400 km) with the 900 km C3 check (`wp7_p3_c3_walls_900km`, `wp7_p3_c3_route_two_900km`: the 500 km WP5 numbers do not carry over to 900 km with the 5 m antenna).  P4 (surfaces and verdicts) is next.  Feasibility maps per configuration. |
| WP8 | Verification and validation | Partial.  Link budget suite and archive comparison delivered.  P1 audit done 2026-12-26: status of all 78 requirements in `docs/verification-status.md`. |
| WP9 | Prototype bench | Specified; the conducted bench is required (2026-10-29).  WP9 Bench Test Specification Rev A; pass limits from `tss study wp9_bench`. |
| WP10 | Plasma bubble modelling | Not started, goal level. |
| WP11 | Vector receive and arrival angle | Not started, goal level.  Null-scan study and pin transferred from WP5. |
| WP12 | Sub-megahertz sky noise reference | Partial.  P1 done (24 December 2026): the 0.33 MHz sky bracket of 1e7 to 4e7 K through the link budget for each antenna length (`tss study sky_noise_bracket`).  P2 done (26 December 2026): Wind/WAVES RAD1 puts the quiet sky at 0.33 MHz at about 1.4e7 K (1.1e7 to 4.3e7 K with the budget; `tss study wp12_wind_sky_floor`).  P3 done (31 December 2026): AKR-like emission removes 0.04 to 0.16 % of polar soundings at 0.33 to 0.6 MHz at 900 km, a lower bound from Parrot et al. (2022) (`tss study wp12_akr_availability`).  P4 checked, no-go on an absolute level below 0.6 MHz, census done 31 December 2026: 164 ionograms near 1,400 km (ISIS-1 18, ISIS-2 146) give, for ISIS-2 of 1975 to 1978 in 0.33 to 0.6 MHz, an upper bound on natural noise bands of 21 % of auroral, 40 % of mid-latitude and 5 % of equatorial ionograms (occurrence of enhanced receiver output over the full range scale, not a level; `tss study wp12_isis_noise_bands`, `docs/wp12-isis1-census.md`; feasibility `docs/wp12-p4-isis-feasibility.md`).  P5: named levels in L2 (`sky_reference`), working bracket 1.1e7 to 3.3e7 K (adopted by Andrew on 31 December 2026 as the band-edge sky range; the L2 default model is unchanged); `tss study wp12_band_edge_working`: 5 m conditional on the bracket, 10, 20 and 40 m closed (`docs/wp12-p5-noise-model.md`). Not adopted as the default. |

`docs/work-packages.md` carries the full table with claims served, implementing
modules and the next action for each, plus the sequencing argument.

## Adding a new tier

A tier is a class that satisfies the protocol for its layer in
`src/tss/interfaces.py` and registers itself.  The steps are:

1. Create a module under the layer package, for example
   `src/tss/l1_propagation/raytrace.py`.
2. Write the docstring metadata block required by `CONTRIBUTING.md`, naming the
   layer, work package, claims, status and requirements the module touches.
3. Decorate the class:

   ```python
   from tss.registry import register

   @register("l1", "raytrace")
   class RayTracedPropagation:
       def __init__(self, *, max_hops: int = 1, step_km: float = 1.0) -> None:
           ...

       def describe(self) -> dict:
           return {"name": self.name, "max_hops": self.max_hops,
                   "step_km": self.step_km, "engine": "PHaRLAP 4.7.4"}

       def echoes(self, state, platform, freq_hz, rng):
           ...
   ```

4. Import the module from the layer package `__init__.py`, which is what makes
   registration happen when `tss` is imported.  Keep any heavy or optional
   dependency, PHaRLAP and the ionosphere model bindings included, inside the
   method that needs it rather than at module scope.
5. Add tests under `tests/<layer package>/` covering at least one closed-form
   limiting case.
6. Select it from a campaign:

   ```yaml
   tiers:
     l1: {name: raytrace, max_hops: 1, step_km: 0.5}
   ```

`tss tiers` will then list it, and `tss config <campaign>` will validate that
the campaign can be built before anything is run.

## Results, manifests and reproducibility

Every run writes its outputs under `results/<study or campaign>/` together with
a `manifest.json`.  The manifest records the git commit and whether the tree was
dirty, the fully resolved configuration and its SHA-256, the tier
implementations selected with their settings, the RNG seed, the package
versions and host, and every external input file with its checksum.

A result whose manifest says the tree was dirty is a result that cannot be
reproduced.  That is stated in the manifest rather than hidden, and
`--strict` refuses to produce one.

Figures are regenerated from stored results by `tss figure <name>`, using the
same driver that produces the corresponding table.  Nothing in `results/` is
checked in; the manifest plus the configuration is what is checked in, and the
result is rebuilt from those.

The WP7 close-out figures `wp7_p3_surfaces`, `wp7_p3_slices` and `wp7_p3_ins10` read the final WP7 state: the pin `data/reference/wp7_p3_sweep_defaults2` with its 17 borderline crossed cells replaced by their 400-scene rows of `data/reference/wp7_p3_refine_borderline` (`figures.wp7_final_cells()`; `tss figure <name> --out figures_out`).  `wp7_p3_closing`, `glance_wp7_map` and `glance_scorecard` take the same state (41 of 64 crossed cells close).

The illustrative 3-D set (`ill_sounding`, `ill_route_one`, `ill_route_two`, `ill_route_two_walls`, `ill_orbits`, `ill_app_hf`, `ill_app_oth`, `ill_app_geoloc` and the movies `ill_movie_*`) explains the instrument, the two routes and the applications to non-specialists; see `docs/illustrative-figures.md` (what is schematic, which numbers are pinned, and that the application figures show an expected benefit, not a demonstrated one).

## Licence

Code in this repository is released under the MIT licence; see `LICENSE`.

External data sets are not covered by that licence and carry their own terms.
The NASA SPDF Alouette and ISIS holdings, the wspr.live spot data and the
data.gov absorption measurements each have attribution requirements set out in
`docs/data-sources.md`.  IRI-2020, NeQuick 2 and PHaRLAP are obtained and
licensed separately by the user and are not redistributed here.

## Citation

If you use this code, cite the dissertation.  A machine-readable record is in
`CITATION.cff`.

```
Moss, A. B.  A low size, weight and power FMCW topside ionospheric sounder for
CubeSat constellations.  PhD dissertation, Utah State University.  In
preparation.  Software: tss-sim.
```
