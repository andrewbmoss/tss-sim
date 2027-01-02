# Reference results

Each folder is a `--strict` run, checked in and pinned (CONTRIBUTING.md, rule 3):
never regenerate or overwrite one; a rerun goes to a new folder.  The folder's
`manifest.json` records the commit and the configuration.

## The tracker changed after these were pinned (22 December 2026)

The O trace is now cut before the cusp fit (`trace_end`, `trace_end_max_cut` 0.15; `docs/tracker.md`).  Every folder here
was made without the cut.  As with the peak fit below, the rerun waits while other algorithm changes are worked through,
so until then these pins, the installed `config/uncertainty/range_sigma.yaml` and `bias.yaml`, and the Technical Volume
numbers taken from them describe the tracker of 15 December.  `tiers.l3.tracker.trace_end: false` gives that tracker.
The ISIS-2 adapter keeps the cut off, so its numbers (`scaled_f2` tracker rows, the F4 numbers) do not change.

**Jackson's lamina law is the default from 25 December 2026** (Andrew, 24 December: "Turn Jackson's law on, I think up sides outweigh the
negatives AND it will have our algorithm running the same law as previous work for a more even comparison of our work").  Every folder
named in the tables below was made with the plasma-frequency-linear law (`lamina_law: linear_f`); `--set 'tiers.l4={"name":"lamination_magnetoionic","lamina_law":"linear_f"}'` gives
it back.  The rerun is `scripts/pin_p6b.py`, which pins to `wp6_p6b_<step>` beside them and moves the three changes at once (the 8-level peak
fit, `trace_end`, Jackson's law).  Nothing under `wp5_rebaseline_*` is replaced.  The per-law tables of `config/uncertainty/`
(`bias_laws.yaml`, `first_lamina_laws.yaml`, `field_model_laws.yaml`) are remade by its first steps (`law_*`) from strict runs.

## The start-defaults rerun, `wp6_startdefaults_*` (29 December 2026)

`scripts/pin_p6b.py` with `TSS_PIN_TAG=startdefaults` reran the 15 steps of the `wp6_p6c_*` set (the list above) with the tracker defaults of 29 December 2026 (`start_support`,
`ring_zero`, `start_agree`, `ox_gap` on; `start_support_floor` False), strict on `claude/wp7-start-defaults-1798550457`, 09:09 to 22:42 Denver, none failed (`walls_exit` was restarted once
from scratch after the app restarted, then ran 309 min with a checkpoint).  **The `wp6_p6c_*` folders remain the references the Technical Volume cites**; these are new folders and
nothing is replaced.  `m2_isis1`, the depletion, `ins09`, field-inversion and law pins are not rerun (the real-ISIS settings keep the old rules).  Old against new, with the caveat that
`budget` also carries the tilt change of master: `wp6_startdefaults_vs_p6c.md` in this folder.

**Tilt sweep (30 December 2026).**  `wp6_startdefaults_tilt_sweep` is `wp6_tilt_sweep` (closed form, no chain run) on the levels of `wp6_startdefaults_budget`: strict at c50be54, the check against the pinned
table holds to 4e-12 m, nine configurations in its README.md.  The figure `wp6_tilt_sweep` and `tilt_sweep.sweep_folder()` read it; `wp6_tilt_sweep` is untouched.  The figures and defaults that read the other `wp6_startdefaults_*`
folders are repointed in the same change (`figures.py`, `budget_tables.PINNED_FOLDERS`); the Dissertation figures that read copies of pin files are redrawn by `scripts/redraw_wp6_uncertainty_figs.py`.

## The starting-value cut-off rerun, `wp6_p6c_*` (25 and 26 December 2026)

The starting frequency is cut off at (1 - 1e-3) of the first sounding in the quadrature and in the Monte Carlo (`error_budget.F0_TRUNCATION_EPS`, tss-sim PR 120),
because with Jackson's law the heights below the first lamina diverge as (f1 - f0)^-0.5 near the first sounding.  `scripts/pin_p6b.py` with
`TSS_PIN_TAG=p6c` pinned the 15 steps that carry the term: `campaign`, `sigma_calibration`, `bias`, `coverage`, `coverage_terms_off`, `mc`, `f0`, `peak_chapman`,
`peak_isis1`, `field_model_budget`, `scaled_f2`, `budget` (25 December 2026, 2 h 10 min) and `route_two`, `walls`, `walls_exit` (9 h 9 min, finished 26 December 2026,
5:06 AM MT), none failed.  **These are the current references for those steps**; the `wp6_p6b_*` folders of the same names remain as the run with Jackson's
law before the cut-off, and the M2, ISIS-1 retrieval, `ins09`, depletion and field-inversion pins of `wp6_p6b_*` are still current (they do not use the sigma).
`sigma_calibration`, `bias`, `scaled_f2`, `walls` and `walls_exit` agree with p6b in every number but wall time, `budget` in every number but wall time,
`route_two` in the linearised ratio of the formula only.  Old against new: `/mnt/project-files/p6c/P6c_against_P6b_2026-12-26.md`.

## The WP6 P6b rerun, `wp6_p6b_*` (from 24 December 2026, 22:00 MT)

**Finished 25 December 2026, 2:38 PM MT: all 27 steps pinned, none failed.**  The numbers in the Technical Volume taken from the `wp5_rebaseline_*`
folders listed below describe the old law and the 12-level fit until the Technical Volume is updated from these.  Old against new:
`/mnt/project-files/p6b/P6b_rerun_old_against_new_2026-12-25.md`.

`scripts/pin_p6b.py --list` gives the steps, their dependencies and the estimated time of each.  The folders are the same studies as the
`wp5_rebaseline_*` ones of the same step name, plus `law_first_lamina` and `law_field_model` (the synthetic sweeps with `lamina_law=jackson`
that `first_lamina_laws.yaml` and `field_model_laws.yaml` are made from) and `budget` (`wp6_budget`).  A step whose folder is absent was not
reached or failed; `results/p6b/status.log` on the machine that ran it has the log.

To rerun (`scripts/pin_rebaseline.py` builds most of them):

| Pins (`wp5_rebaseline_*` unless named) | TV sections |
|---|---|
| `m2_chapman_on`, `_off`, `m2_isis1` | `sec:m2`, `sec:fieldinversion`, `sec:trackerchoice` |
| `campaign`, `sigma_calibration`, `bias`, `coverage`, `coverage_terms_off`, `mc`, `f0` | `sec:trackerchoice`, `sec:wp6budget`, `sec:wp6routetwo` |
| `first_lamina`, `first_lamina_budget`, `field_model_budget`, `field_inversion` | `sec:trackerchoice`, `sec:fieldinversion` |
| `peak_chapman`, `peak_isis1` | `sec:wp6peak`, `sec:wp6scaledf2` |
| `ins09`, `depletion_trace`, `depletion_reader` | `sec:c3ins09`, `sec:depletionresult` |
| `route_two`, `walls`, `walls_exit` (through the calibration tables) | `sec:c3second`, `sec:c3twochain`, `sec:wp6routetwo`, `sec:p6walls` |
| `tracker_choice_*` (the record of how the tracker was chosen; no rerun needed) | `sec:trackerchoice` |
| `wp6_budget` | `sec:wp6budget` |

## The peak fit changed after these were pinned (22 December 2026)

The completion to the peak now fits the lowest 8 retrieved points (`n_fit`); every folder here was made with 12.  Andrew
asked for the new default and for the rerun to wait while other algorithm changes are worked through.  Until then the
pins below, and the Technical Volume numbers taken from them, describe 12 points.  A rerun with the current code does not
reproduce them; `--set wp6_peak.peak.n_fit=12` does for `wp6_peak`, and the other two studies need the pin's commit.

| Pin | TV |
|---|---|
| `wp5_rebaseline_peak_chapman` | `tab:wp6peak`, `fig:wp6peak`, the text of `sec:wp6peak` |
| `wp5_rebaseline_peak_isis1` | the ISIS-1 paragraph of `sec:wp6peak` |
| `wp5_rebaseline_scaled_f2` (hmF2 and NmF2 columns) | `tab:wp6scaledf2`, the text of `sec:wp6scaledf2` |
| `wp5_rebaseline_first_lamina` (the peak error columns; reads the two peak pins) | none quoted; rerun with them |

`config/uncertainty/first_lamina.yaml` is built from level heights and is not affected.

## WP5 re-baseline, choosing the tracker (13 to 14 December 2026)

| Folder | Study | What it is |
|---|---|---|
| `wp5_tracker_choice_baseline` | `scripts/score_tracker_candidates.py full` | unchanged tracker on the new simulator, all ISIS-1 records, clean tree at 835435b |
| `wp5_tracker_choice_screen` | `... screen` | 16 candidates on 200 records; the rule picked four (`note.md`) |
| `wp5_tracker_choice_full_relaxed060_low` | `... full` | first survivor on all ISIS-1 records |
| `wp5_tracker_choice_full_relaxed040_low` | `... full` | second survivor on all ISIS-1 records |
| `wp5_tracker_choice_full_relaxed050_low` | `... full` | third survivor on all ISIS-1 records |
| `wp5_tracker_choice_full_relaxed045_low` | `... full` | fourth survivor; `note.md` holds the block's table, the rule picks relaxed060_low |
| `wp5_tracker_choice_full_unchanged_low` | `... full` | `low_start` alone, added after the screening, not part of the rule |

## WP5 re-baseline, the second round of the tracker choice (15 December 2026)

| Folder | Study | What it is |
|---|---|---|
| `wp5_tracker_choice_r2_screen` | `scripts/score_tracker_candidates.py screen --second` | relaxed 0.70, relaxed 0.80 and no rise limit, each with `low_start`, on 200 records; two go on (`note.md`) |
| `wp5_tracker_choice_r2_full_relaxed080_low` | `... full --second` | first survivor on all ISIS-1 records; `note.md` holds the round's table, the rule picks it |
| `wp5_tracker_choice_r2_full_relaxed070_low` | `... full --second` | second survivor on all ISIS-1 records |

Andrew froze `relaxed060_low` (first round, 0.60) on 15 December 2026, not the rule's pick (`docs/tracker.md`, last section).

## WP5 re-baseline: the Doppler check (15 December 2026)

`wp6_campaign`, 860 runs, frozen tracker, `simulator_preset: rebaseline`, strict at 73e75b5.  Samples and levels were
compared and are identical between the two runs; they are not stored.

| Folder | Study | What it is |
|---|---|---|
| `wp5_doppler_check_off` | `wp6_campaign` (`ionogram_doppler: off`) | 767 of 860 runs pass SCI-05 and SCI-07 |
| `wp5_doppler_check_correct` | `wp6_campaign` (`ionogram_doppler: correct`) | the same in every column but the timings (`docs/ins09.md`) |

## WP6 Phase 5, depletion detection (12 December 2026)

| Folder | Study | What it is |
|---|---|---|
| `wp6_depletion` | `wp6_depletion` | development (seed 101) and unseen (seed 202) sets, strict at 4e457e5 (`docs/depletion.md`); the exit is not met |
| `wp6_depletion_reader` | `wp6_depletion` (`reader: second`, test seed 303) | the second reading and the tracker's trace on the same unseen cases, strict at 19caf09; 84.5 % at 2.1 %, the exit is not met |

`wp6_depletion_reader_frozen` (15 December 2026): the reader refitted on the frozen tracker and the re-baseline
simulator, unseen seed 404, strict at a2d6eeb; 87.3 % at 2.9 %, the exit is not met (`docs/depletion.md`).

`wp5_depletion_isis` (16 December 2026): the depletion screen on all 7,790 ISIS-1 records, clutter on and off
(`scripts/score_depletion_isis.py`, clean tree at abc8324); 77.4 % false alarms, the screen stays off
(`docs/depletion.md`).

## WP5 Phase 6b, route two on a compact facet (12 December 2026)

| Folder | Study | What it is |
|---|---|---|
| `wp5_route_two_facets` | `wp5_route_two_facets` | 2,424 passes, 3, 5 and 10 MHz, 50 seeds, at the link budget, strict at f569232 (`docs/route-two.md`) |
| `wp5_route_two_parameter` | `wp5_route_two_parameter` | the parameter level at 10 dB and at the SNR of the run above, strict at 9932c7d (`docs/route-two.md`) |
| `wp5_route_two_facets_10db` | `wp5_route_two_facets` (`snr_db: 10`) | the same grid and seeds at 10 dB per sweep, strict at 9932c7d (`docs/route-two.md`) |

## WP5 Phase 6c, the edge of a depletion (13 December 2026)

| Folder | Study | What it is |
|---|---|---|
| `wp5_route_two_walls` | `wp5_route_two_walls` | 7,704 ionograms: 120 equatorial evening cases and 40 of each other profile, strict at 2cf64c5 (`docs/route-two.md`) |

## F4, the tracker on ISIS-2 against TOPIST (23 December 2026)

| Folder | Study | What it is |
|---|---|---|
| `wp6_f4_stage_b` | `wp6_f4_stage_b` | 46 ISIS-2 passes under eight settings of the F4 switches (as built, each switch alone, the three start and order switches, `trace_end`, everything on), scored on the five exit lines; strict at 6d66f1e (`docs/tracker.md`, "F4 closed").  No setting meets a line; F4 is a documented limit.  The ISIS-2 adapter keeps `trace_end` off, as before, so the `as built` row is the tracker of the other ISIS-2 pins |
| `isr_echo_census` | `isr_echo_census` | 170 radar-coincident ISIS ionograms: what each holds (echo to 0.85 of the radar foF2 on 63) and how far the tracker, F4 switches and peak stop on, follows the echo (tracked end within 15 % of the visible end on 76 of 106).  The echo ends are hand-read, so the study is `partial`; strict at 41a96b3 |
| `isr_no_echo` | `isr_no_echo` | the `no_echo_reject` switch on the same ionograms: with the F4 switches and peak stop it rejects 0 of 106 with an echo and 34 of 45 without (10 of 18 on the passes not used to choose it); on the default tracker 46 of 106 with an echo and 42 of 45 without.  The echo labels are hand-read, so the study is `partial`; strict at 74a3168 |

## WP5 Phase 6a, route two at signal level (12 December 2026)

| Folder | Study | What it is |
|---|---|---|
| `wp5_route_two` | `wp5_route_two` | the exit run, 4,278 passes, six Chapman profiles, 30 seeds, strict at 7cfd9bc (`docs/route-two.md`) |

## WP5 Phase 5, the ionogram-mode part of INS-09 (12 December 2026)

| Folder | Study | What it is |
|---|---|---|
| `wp5_ins09` | `wp5_ins09` | the exit run, six Chapman profiles, five seeds, tilts of 0 to 5 degrees (`docs/ins09.md`) |

## `uh_start` on by default (12 December 2026)

The reading of a lone resonance as the upper hybrid (`docs/tracker.md`, "The start frequency that comes out too high")
is on by default from commit ce82eb8.  `uh_start=False` gives back `trk_both_campaign`.

**Current references** (made with it on; strict, on branches `claude/wp6-start-fix-default` and
`claude/wp6-start-fix-repin`):

| Folder | Study | What it is |
|---|---|---|
| `wp6_default_campaign` | `wp6_campaign` | the WP6 harness, 860 runs |
| `wp6_default_m2_isis1` | `isis1_retrieval` | all 7,790 ISIS-1 records, clutter on and off (TV `tab:m2`) |
| `wp6_default_m2_chapman_on`, `_off` | `wp4_campaign` | 30 runs each; equal to `trk_m2_chapman_*` run for run |
| `wp6_default_sigma_calibration` | `wp6_sigma_calibration` | installed as `config/uncertainty/range_sigma.yaml` |
| `wp6_default_bias` | `wp6_bias` | installed as `config/uncertainty/bias.yaml` |
| `wp6_default_coverage` | `wp6_coverage` | SCI-18, TV `tab:wp6cover` |
| `wp6_default_mc` | `wp6_mc` | TV `tab:wp6mc` and route two |
| `wp6_default_f0` | `wp6_f0` | the starting value |
| `wp6_default_peak_chapman`, `_peak_isis1` | `wp6_peak` | NmF2 and hmF2, TV `tab:wp6peak` |
| `wp6_default_first_lamina`, `_first_lamina_budget`, `_field_model_budget` | | the two budget terms on the new runs |

The `trk_*`, `wp6_peak_*`, `wp6_first_lamina*` and `wp6_field_model_budget` folders below are the references made
before it, kept as they were.

## The tracker corrections (5 December 2026)

The tracker fixes of `docs/tracker.md` (centroid reading with the echo-lag
correction, and the start check) are on by default from commit 8d00df5.
`TrackerSettings(preset="legacy")` gives back the P4 reading, and
`tests/unit/test_wp6_campaign.py` reproduces a pinned run of each kind.

**References made with the corrections on** (current until 12 December 2026):

| Folder | Study | What it is |
|---|---|---|
| `trk_m2_chapman_off`, `trk_m2_chapman_on`, `trk_m2_isis1` | `wp4_campaign` | the M2 campaign (`docs/m2.md`) |
| `trk_both_campaign` | `wp6_campaign` | the WP6 harness, 860 runs |
| `trk_default_check_campaign` | `wp6_campaign` | 60 runs with the new defaults, equal to `trk_both_campaign` |
| `trk_sigma_calibration` | `wp6_sigma_calibration` | installed as `config/uncertainty/range_sigma.yaml` |
| `trk_bias` | `wp6_bias` | installed as `config/uncertainty/bias.yaml` |
| `trk_f0` | `wp6_f0` | the starting value, at the installed calibration |
| `trk_f0_threshold` | `wp6_f0_threshold` | the start check's 12-step threshold and 0.65-step offset, from `wp6_baseline` (no chain run) |
| `trk_both_coverage` | `wp6_coverage` | SCI-18 |
| `trk_both_mc` | `wp6_mc` | the full-chain Monte Carlo and route two |
| `trk_field_inversion` | `field_inversion` | TV `tab:fieldinversion` |
| `wp6_peak_chapman` | `wp6_peak` | WP6 Phase 2: NmF2 and hmF2 on the 30 Chapman runs, clutter on |
| `wp6_peak_isis1` | `wp6_peak` | the same 30 and the 400-record ISIS-1 sample; truth peak is the scene's IRI-peak cap |
| `wp6_scaled_f2` | `wp6_scaled_f2` | WP6: the peak estimator against 46 ISIS-2 TOPIST scaled profiles (TOPIST is a cusp fit too), four variants; Stage B tracker rows; strict at f46049f |
| `wp6_first_lamina` | `wp6_first_lamina` | WP6 first-lamina plan step 1: f1 / f0 on the pinned runs and the synthetic bias of the linear first lamina; measure only; strict at e7c0ddb |
| `wp6_first_lamina_budget` | `wp6_first_lamina_budget` | WP6 first-lamina plan step 2: the coverage of `trk_both_coverage` with the first-lamina term off (equals the pinned run) and on in three forms, from the stored levels; strict at 5a956fa.  The term is off by default and kept off (Andrew, 2026-12-07): on, it would move `tab:wp6cover`; see `docs/error-budget.md`, section "WP6 first-lamina plan" |
| `wp6_field_error` | `wp6_field_error` | WP6 Phase 3: the height shift of a retrieval given a perturbed field (Beggan 2022 IGRF-13 errors, one sigma and 95.4 %), six Chapman profiles at latitudes 0 to 80, the exponential sensitivities, and the dipole against IGRF once; L1 and L4 only, exact ranges, true start; strict at bb34f33.  The source of `config/uncertainty/field_model.yaml` |
| `wp6_field_model_budget` | `wp6_field_model_budget` | WP6 Phase 3: the coverage of `trk_both_coverage` with the field-model term off (equals the pinned run), on at one sigma and on at 95.4 %, from the stored levels; strict at fa52ff5.  The term is off by default; on, no share moves by more than 0.0022; see `docs/error-budget.md`, last section |
| `wp6_p4_lateral` | `wp6_p4_lateral` | WP6 Phase 4: the lateral ray deviation of a vertical sounding (Budden 13.43 and 13.44, ground distance) for six Chapman classes at latitudes 0 to 80, the height-error bound for 0.5 to 3 degree tilts, and the check against the PHaRLAP 3-D magnetoionic ray trace at 15, 45 and 70 deg N (IRI-2020, IGRF-13, spacecraft at 500 km; the MATLAB files are copied in).  Uniform ionosphere: 6 of 6 within 10 %; full IRI 3-D: 0 of 6, the gradient refraction; strict at 975cdd4.  The offset is report-only and off by default; see `docs/error-budget.md`, last section |
| `wp7_p2_pilot` | `trade_space` (`mode: pilot`) | WP7 P2: the pilot grid, O1, solar minimum, 500 and 900 km, 5 and 20 m, the A1 sweep on IRI-2020 scenes (20,000 orbit samples per altitude, 20 scenes per plasma-frequency band, 280 chain runs, 0 failed, 12.3 min on 16 workers).  Cell table, requirement records, budget by band, the levels of every run (`trade_space_levels.csv.gz`, the tilt axis 0 to 10 degrees is computed from it) and the stored scenes; strict at 19eb7c7.  The raw IRI profiles are not kept.  Result note: Dissertation `Plans/WP7_P2_pilot_result.md` |
| `wp7_p3_sweep` | `trade_space` (`mode: full`) | WP7 P3: the full sweep.  64 crossed cells (altitude 500, 700, 900, 1400 km x antenna 5, 10, 20, 40 m x O1, O2 x solar minimum, maximum) and 14 slice cells (power, dwell, sky about 900 km, O1, minimum, at 5 and 20 m) on 16 IRI scene sets (proportional allocation, 100 scenes, floor 5, peak step on), the Chapman set at 16 altitude and antenna cells, 8,760 chain runs, 0 failed, 4.57 h on 18 workers; strict at 337bbd7.  Cell table, requirement records, bands, tilt axis, O3 pairs, Chapman cells, levels and scene sets.  Raw IRI profiles and `cells_done` are not kept.  Command: `python scripts/wp7_p3_run.py` (stage `sweep`) |
| `wp7_p3_c3_walls_900km` | `wp5_route_two_walls` | WP7 P3: the C3 check of the depletion walls at 900 km (`wp7_a1_900km_5m`, equatorial evening, 40 cases, 972 ionograms, 21 min on 18 workers); strict at 337bbd7.  Compare `wp6_p6c_walls` (500 km, 120 cases) |
| `wp7_p3_c3_route_two_900km` | `wp5_route_two` | WP7 P3: the C3 check of route two at 900 km (`wp7_a1_900km_5m`, six Chapman profiles, seeds 1 to 10, 1,518 passes, 38 min on 18 workers); strict at 337bbd7.  Compare `wp6_p6c_route_two` (500 km, 30 seeds) |
| `wp7_p3_sweep_40m_startrule` | `trade_space` (`mode: full`, `full.only` the 16 crossed 40 m cells) | WP7 P3 rerun with `start_support` on (the new default): the 16 crossed 40 m cells, 100 scenes each, the scene sets and seeds of `wp7_p3_sweep` (read from `wp7_p3_sweep/scene_sets`), 1,600 runs, 0 failed, 0.75 h on 18 workers; strict at c557f89.  Replaces the 40 m rows of `wp7_p3_sweep` for reading only (that pin is unchanged): closing cells 32 to 35 of 64.  The slice and Chapman cells are not in it |
| `wp7_p3_sweep_40m_startfinder` | `trade_space` (`mode: full`, `full.only` the 16 crossed 40 m cells, `full.tracker` `ring_zero` and `start_agree`) | WP7 P3 rerun of the 40 m cells with the start rules `ring_zero` and `start_agree` on (`start_support` on, `start_support_floor` True, `ox_gap` off): 1,600 runs, 0 failed, 0.75 h on 18 workers; strict at d158423 (28 Dec 2026).  Against `wp7_p3_sweep_40m_startrule`: wrong starts 95 to 27 of 400 at 1400 km and 27 to 3 at 900 km, 137 runs changed, 6 worse; closing crossed cells 35 to 40 of 64.  Replaces nothing (the options are off by default); see its README.md |
| `wp7_p3_sweep_40m_startdefaults` | `trade_space` (`mode: full`, `full.only` the 16 crossed 40 m cells, no `full.tracker`) | WP7 P3 rerun of the 40 m cells with the tracker defaults of 29 Dec 2026 (`start_support`, `ring_zero`, `start_agree`, `ox_gap` on, `start_support_floor` False): 1,600 runs, 0 failed, 0.74 h on 18 workers; strict at 5b1cbe0 (29 Dec 2026).  Against `wp7_p3_sweep_40m_startfinder`: 54 runs changed, 8 worse (one new wrong start at 900 km, `o1_max` scene 13), wrong starts 3 to 4 at 900 km and 27 to 27 at 1400 km, SCI-07 within 20 km 350 to 358 of 400 at 900 km, closing crossed cells 40 of 64 before and after.  Replaces nothing; see its README.md |
| `wp7_p3_sweep_defaults` | `trade_space` (`mode: full`, `full.scene_dir` the scene sets of `wp7_p3_sweep`) | WP7 P3: the whole sweep again on the tracker defaults of 29 Dec 2026 (`start_support`, `ring_zero`, `start_agree`, `ox_gap` on, floor off): 64 crossed, 14 slice and 16 Chapman cells, 8,760 runs, 0 failed, 4.22 h on 18 workers; strict at 40c5028.  Same scenes and seeds as `wp7_p3_sweep`, which is unchanged.  Crossed cells closing at threshold 32 to 42 of 64 (20 m 9 to 11, 40 m 2 to 10, 5 and 10 m unchanged); SCI-05/07 verdicts 40 up and 2 down (one 5 m cell); wrong starts 399 to 154, but the 5 m antenna is worse (92 of 132 worse runs, wrong starts 41 to 73, low-power cells at 900 km).  Command: `python scripts/wp7_p3_run.py --stages sweep_defaults`; see its README.md |
| `wp7_p3_sweep_defaults2` | `trade_space` (`mode: full`, `full.scene_dir` the scene sets of `wp7_p3_sweep`) | WP7 P3: the whole sweep again on the defaults of 29 Dec 2026 plus `ring_partner` (a weak f_N column that pairs with a ringing upper hybrid is read as the start): 64 crossed, 14 slice and 16 Chapman cells, 8,760 chain runs, 3.95 h; strict at 383a3a7.  No cell changes its closing label (42 of 64 close, as on `wp7_p3_sweep_defaults`); 60 runs change (39 better, 7 worse), 5 m wrong starts 73 to 59 (stored sweep 41), SCI-05 within 0.15 1780 to 1792 and SCI-07 within 20 km 1718 to 1733 at 5 m, 10 and 20 m unchanged, 40 m wrong starts stay at 35; 2 verdict moves up (500 km 5 m O2 min back to goal).  Ablation of the 92 worse 5 m runs and the `ox_gap` finding in its README.md; `cells_vs_sweep_defaults.csv` lists the 9 cells that differ.  Replaces nothing |
| `wp7_p3_flag_fresh` | `trade_space` (`mode: full`, `full.only` the eight 10 m crossed cells at 500 and 700 km, `full.sample_seed` 2027, `full.total` 200) | A fresh scene draw for the peak-reliability flag: 1,600 chain runs, 0 failed, 1.11 h on 10 workers; strict at f42524e, the commit that holds the frozen flag rules (`data/exploratory/hmf2_misses/flag_rules_frozen.json`), which were fitted on `wp7_p3_sweep_defaults2` and not changed afterwards.  The scenes, orbit samples and noise are new; the simulated ionosphere and clutter are the same.  On 1,579 in-band scenes the combined flag at the 10 % budget catches 97.0 % of the 137 hmF2 misses over 50 km for 8.8 % of the good profiles (20 %: 98.5 % for 18.6 %); hmF2 RMS of the kept profiles 11 and 16 km at 500 and 700 km against 24 and 66 km unflagged.  `docs/hmf2-misses.md` section 5; `flag_scores.md`.  The runs predate the flag in the chain (no `peak_unreliable` column): `tests/unit/test_peak_flag.py`.  Replaces nothing |
| `wp7_p3_refine_borderline` | `trade_space` (`mode: full`, `full.only` the 17 borderline crossed cells of `wp7_p3_sweep_defaults2`, `full.total` 400, `full.extend_total` 100, `full.extends_dir` the scene sets of `wp7_p3_sweep`) | WP7 P3: the 17 crossed cells at 700 and 900 km whose 100-scene result was borderline (12 closing with a Wilson lower bound below 0.95, 5 near-misses) run again at 400 scenes each (the stored 100 first, 300 more per cell), same tracker defaults: 6,800 chain runs, 0 failed, 3.31 h on 18 workers; strict at 78833a3 (30 Dec 2026).  Crossed cells closing 42 to 41 of 64, with a lower bound of 0.95 or more on SCI-05 and SCI-07 30 to 39 (8 of the 12 unsure closers now sure, 2 still point-share only, 2 stop closing, 1 near-miss closes).  Stored scenes keep their profiles but get new noise draws.  Replaces nothing; `cells_vs_sweep_defaults2.csv` and README.md |
| `wp7_p3_power_1400km` | `trade_space` (`mode: full`, `full.only` `wp7_a1_1400km_{5,10,20}m_o1_min`, `full.power_w` 2, 5 and 10 W, `full.scene_dir` the scene sets of `wp7_p3_sweep`) | WP7 survey (INS-14 stays at 1 W): the 1400 km O1 solar-minimum cells at 2, 5 and 10 W, paired with the 1 W rows of `wp7_p3_sweep_defaults2`; 900 runs, strict at 8e31412.  No cell closes at any power; power cuts the runs with no trace (5 m 88 to 45 of 100) but not the SCI-07 errors.  `fn_limit.csv` and `fn_limit.md`: the lowest plasma frequency that passes SCI-07 (1 W, four cases: 5 m 0.80, 10 m 0.44, 20 m 0.36, 40 m 0.41 MHz) and the share of orbit samples below the 0.33 MHz band edge (29 per cent O1, 19 per cent O2 at solar minimum) |
| `wp7_p3_sky_plus2p4db_400` | `trade_space` (`mode: full`, `full.only` the 17 borderline crossed cells, `full.total` 400, `full.extend_total` 100, `full.extends_dir` the scene sets of `wp7_p3_sweep`, `full.sky_offset_db` 2.4) | WP7 P3 sensitivity: the 17 borderline cells at 400 scenes with 2.4 dB more sky, paired with `wp7_p3_refine_borderline`; 6,800 runs, strict at 00217bc.  Closing 11 to 12 of 17 (one label, 900 km 20 m O1 min), firm 9 to 9; with the 15 other cells of the 32 the 700 and 900 km final state is 25 to 26 closing, 23 firm; INS-10 share 0.55 to 0.45; the 900 km 40 m gains come with less low-altitude coverage |
| `wp7_p3_sky_plus2p4db` | `trade_space` (`mode: full`, `full.only` the 32 crossed cells at 700 and 900 km, `full.scene_dir` the scene sets of `wp7_p3_sweep`, `full.sky_offset_db` 2.4) | WP7 P3 sensitivity: the 32 cells with 2.4 dB more sky (Hartz 1969), paired with `wp7_p3_sweep_defaults2` (same scenes and seeds); 3,200 runs, strict at 7c647b4.  Closing 26 to 28 of 32, firm 14 to 16, four labels move (one lost, three gained, all near the 0.95 bar), INS-10 share 0.60 to 0.51 |
| `wp7_p3_c3_route_two_900km_5m_defaults` | `wp5_route_two` | WP7 P3: route two at 900 km, 5 m, with the new defaults (1,518 passes, 0.60 h); strict at 5b1cbe0.  Tracker coverage at 1, 2, 4.4, 8.7 min 0.985, 0.977, 0.973, 0.980 (rule on, floor True: 0.944, 0.943, 0.947, 0.939; rule off: 0.996, 0.996, 0.998, 0.991); `high_night` coverage at 2 min 0.86 (0.70 and 0.98).  Replaces nothing; see its README.md |
| `wp7_p3_c3_route_two_900km_5m_defaults2` | `wp5_route_two` | WP7 P3: route two at 900 km, 5 m, on the defaults plus `ring_partner` (1,518 passes, 0.61 h); strict at 383a3a7.  Equal to `_5m_defaults` on every tracker row except 8.7 min sigma_w (14.05 to 12.73); `high_night` coverage at 2 min stays 0.86 (rule off 0.976, true start 0.868 against 0.984).  The loss is `ox_gap` (it drops a real 80 km O ledge), not the start: `ox_gap` off gives 0.976.  Replaces nothing; see its README.md |
| `wp7_p3_c3_walls_900km_10m` | `wp5_route_two_walls` | WP7 P3: the C3 check of the depletion walls at 900 km with the 10 m antenna (`wp7_a1_900km_10m`, 972 ionograms, 22 min on 18 workers); strict at c557f89, `start_support` on.  Compare `wp7_p3_c3_walls_900km` (5 m) and `wp6_p6c_walls` (500 km) |
| `wp7_p3_c3_walls_900km_5m_defaults` | `wp5_route_two_walls` | WP7 P3: walls at 900 km, 5 m, new defaults (972 ionograms, 0.41 h); strict at e506d76.  Identical value for value to `wp7_p3_c3_walls_900km` (and to the `_5m_rule` pin).  See its README.md |
| `wp7_p3_c3_walls_900km_10m_defaults` | `wp5_route_two_walls` | WP7 P3: walls at 900 km, 10 m, new defaults (0.42 h); strict at e506d76.  Identical value for value to `wp7_p3_c3_walls_900km_10m`.  See its README.md |
| `wp7_p3_c3_walls_900km_20m_defaults` | `wp5_route_two_walls` | WP7 P3: walls at 900 km, 20 m, new defaults (0.44 h); strict at e506d76.  Identical value for value to `wp7_p3_c3_walls_900km_20m`.  See its README.md |
| `wp7_p3_c3_route_two_900km_10m_defaults` | `wp5_route_two` | WP7 P3: route two at 900 km, 10 m, new defaults (0.61 h); strict at e506d76.  sigma_w at 1, 2, 4.4, 8.7 min 58.6, 29.7, 13.6, 6.5 m/s (pin 59.6, 28.7, 14.8, 6.4); coverage 0.993, 0.993, 0.992, 0.986 (pin 0.993 to 0.992); `high_night` p95 at 2 min 103 to 138 m/s.  See its README.md |
| `wp7_p3_c3_route_two_900km_20m_defaults` | `wp5_route_two` | WP7 P3: route two at 900 km, 20 m, new defaults (0.66 h); strict at e506d76.  sigma_w 70.6, 36.3, 16.6, 8.5 m/s (pin 72.7, 39.9, 17.5, 8.9), coverage 1.000, nothing worse.  See its README.md |
| `wp7_p3_c3_route_two_900km_10m` | `wp5_route_two` | WP7 P3: route two at 900 km with the 10 m antenna (1,518 passes, 33 min on 18 workers); strict at c557f89, `start_support` on.  Compare `wp7_p3_c3_route_two_900km` and `wp6_p6c_route_two` |
| `wp7_p3_c3_walls_900km_20m` | `wp5_route_two_walls` | WP7 P3: the walls check at 900 km with the 20 m antenna (`wp7_a1_900km_20m`, 972 ionograms, 22 min); strict at c557f89, `start_support` on |
| `wp7_p3_c3_route_two_900km_20m` | `wp5_route_two` | WP7 P3: route two at 900 km with the 20 m antenna (1,518 passes, 35 min); strict at c557f89, `start_support` on |
| `wp7_p3_diag_walls_900km_10m_truth` | `wp5_route_two_walls` | WP7 P3 diagnostic: the 10 m walls check at 900 km with no noise or clutter and the depletion screen reading the true O trace (`reading: truth`, `noise: false`; 972 ionograms, 6.6 min); strict at ca84005.  Compare `wp7_p3_c3_walls_900km_10m` and `wp6_p6c_walls` |
| `wp7_p3_c3_walls_900km_5m_rule` | `wp5_route_two_walls` | WP7 P3 diagnostic: the 5 m walls check at 900 km with `start_support` on (972 ionograms, 28 min); strict at ca84005.  Every value equals `wp7_p3_c3_walls_900km` |
| `wp7_p3_c3_route_two_900km_5m_rule` | `wp5_route_two` | WP7 P3 diagnostic: route two at 900 km, 5 m, `start_support` on (1,518 passes, 40 min); strict at ca84005.  Noise-free rows equal `wp7_p3_c3_route_two_900km`; the clutter-on tracker rows move on two profiles |
| `wp7_p3_diag_route_two_900km_5m_truth` | `wp5_route_two` (`truth_trace`) | WP7 P3 diagnostic: route two at 900 km, 5 m, the noise-free passes inverting the TRUE O and X ranges (one seed, 150 pairs, 276 passes, about 6 min); strict at 4ba332e.  Height-shift median error 42, 51, 45 and 53 m at 1, 2, 4.4 and 8.7 min, the same at every antenna length, against 1.0 to 3.0 km with the tracker's trace.  One-seed: the tracker rows are not like for like with the pins, and sigma_w does not apply (see `wp7_p3_diag_route_two_900km_truth.md`) |
| `wp7_p3_diag_route_two_900km_10m_truth` | `wp5_route_two` (`truth_trace`) | WP7 P3 diagnostic: route two at 900 km, 10 m, the noise-free passes inverting the TRUE O and X ranges (one seed, 150 pairs, 276 passes, about 6 min); strict at 4ba332e.  Height-shift median error 42, 51, 45 and 53 m at 1, 2, 4.4 and 8.7 min, the same at every antenna length, against 1.0 to 3.0 km with the tracker's trace.  One-seed: the tracker rows are not like for like with the pins, and sigma_w does not apply (see `wp7_p3_diag_route_two_900km_truth.md`) |
| `wp7_p3_diag_route_two_900km_20m_truth` | `wp5_route_two` (`truth_trace`) | WP7 P3 diagnostic: route two at 900 km, 20 m, the noise-free passes inverting the TRUE O and X ranges (one seed, 150 pairs, 276 passes, about 6 min); strict at 4ba332e.  Height-shift median error 42, 51, 45 and 53 m at 1, 2, 4.4 and 8.7 min, the same at every antenna length, against 1.0 to 3.0 km with the tracker's trace.  One-seed: the tracker rows are not like for like with the pins, and sigma_w does not apply (see `wp7_p3_diag_route_two_900km_truth.md`) |
| `wp7_p3_sweep_CAVEATS.md` | (note, not a result) | Corrections to how `wp7_p3_sweep` reads: the Chapman-cell labels do not score SCI-05 or SCI-07 and are not to be cited; why the 40 m antenna does worse than 20 m (a false low start) and why dwell moves SCI-07 the other way at 20 m.  The pin itself is unchanged |
| `wp6_budget` | `wp6_budget` | WP6 Phase 6a: the two budget tables (random; bias) for WP7, by case and by f_N band, for the 500 km / 5 m control and the A1 sweep at 900 and 1400 km with antennas of 5, 10, 20 and 40 m (540 chain runs, the Chapman set of `wp6_campaign`; every optional bias term evaluated, the lateral term at 1 degree).  The control reproduces the pinned `wp5_rebaseline_coverage` levels (largest differences 0.003 m in sigma, 0.12 m in height error).  Where the plasma frequency at the spacecraft is under the 0.33 MHz band edge the chain does not close SCI-05 (share of runs 0 to 0.2 with clutter on, 0 to 0.1 pooled over clutter).  Not covered: the A2 sweep, orbit classes, ISIS-1; strict at e28852d.  Read with `tss.l4_retrieval.error_budget.budget_table`; `docs/error-budget.md`, last section |
| `wp6_start_fix` | `wp6_start_fix` | WP6 follow-on: ISIS-1 clutter-on results with `start_fix`, `row_jitter` and both, against `trk_both_campaign`, split into development and held-out runs (from the four campaign folders; no chain run); strict at d4f2393 |
| `wp6_start_fix_campaign` | `wp6_campaign` | `start_fix` on, the rest as `trk_both_campaign` (860 runs); strict at d4f2393 |
| `wp6_start_fix_jitter_campaign` | `wp6_campaign` | `start_fix` and `row_jitter` 1.0 on (860 runs); strict at d4f2393 |
| `wp6_start_unseen` | `wp6_start_unseen` | 200 ISIS-1 records outside the development sample with f_N under 1.2 MHz (seed 20261212, the first draw 20261211 left out), clutter on, four variants; strict at d4f2393 |
| `wp6_resonance_jitter_campaign` | `wp6_campaign` | `row_jitter` 1.0 on, tracker as `trk_both_campaign` (860 runs); strict at 667c44a |
| `wp6_resonance_jitter_sigma`, `_bias`, `_coverage`, `_mc`, `_peak_isis1`, `_peak_chapman` | `wp6_sigma_calibration`, `wp6_bias`, `wp6_coverage`, `wp6_mc`, `wp6_peak` | The downstream studies of `trk_both_*` and `wp6_peak_*` re-run on the `row_jitter` campaign; strict at 667c44a.  The tables are not installed; nothing cited moves |

`trk_both_sigma_calibration`, `trk_both_bias` and `trk_both_f0` are the same
studies run at f8bcf56 before the tables were installed; the `trk_fix1_*` and
`trk_fix2_*` folders are each fix alone.  They are kept as the record of
pull request 29.

**Superseded** (made with the P4 tracker, kept in place, reproduced by
`preset="legacy"`): `wp4_m2_chapman_off`, `wp4_m2_chapman_on`, `wp4_m2_isis1`,
`wp6_baseline`, `wp6_sigma_calibration`, `wp6_f0`, `wp6_bias`, `wp6_coverage`,
`wp6_mc`, `field_inversion_current`.  Do not cite them as current; the Technical
Volume gives their values only as the "before" of the corrections.

## Oblique echoes, A3 to A5 (27 December 2026)

Strict pins of the oblique-echo studies (`docs/oblique-echoes.md`), from a clean tree on the PC.  **The numbers to cite are `oblique_a3_rates`**
(756 chain runs, 36.9 min, seeds 31 to 37 for the walls and 31 to 48 for the clean cases, flag revision 2 frozen, Wilson and bootstrap intervals) and
`oblique_a5` (closed form on `aoa_options_credit`).  `oblique_a3` (seeds 21 to 23) and `oblique_a3_dev` (seeds 11 to 13) are the first 126-run pins,
kept as a record: 18 cases per cell is too few for a rate and the two disagree.  The manifest of a pin records the preceding pin commit, because a
finished pin is an uncommitted folder.  The summaries of `oblique_a3` and `oblique_a3_dev` say "the flag's rules were fixed before the run", which holds for
revision 1 of the flag only; the pinned flag is revision 2 and the later summaries say so.

**The headline of case A is `oblique_a3_confirmed`** (with `oblique_a3_confirmed_by_distance` and its input `oblique_a2_all`): the same 756-run design and frozen flag, but A1 wall rows are kept only where PHaRLAP confirms an echo.  `oblique_a3_rates` is the comparison.  `oblique_a3_by_distance` is derived from the cases of `oblique_a3_rates` by `scripts/oblique_a3_by_distance.py` (no run repeated): the rates by wall distance and for the near walls, 20 and 50 km, together.  Cite it for the headline.

`chartier2022_b1` is a run of the authors' vendored Fig. 2 script (PHaRLAP 4.7.4, IRI-2020), not a tss-sim study and not `--strict`: 98 of 273 closed on the paper's three links, 126 of 364 with the reverse oblique link, against the paper's 129.  Its README and `run_fig02_b1.diff` list the edits to the script.

A2 pins, strict at 7728690: `oblique_a2` (936 structure-frequency rows, PHaRLAP against A1 with a vertical gradient, 40.9 s) and `oblique_a2_uniform` (the same walls with no vertical
gradient, the control, 45.7 s, `--set oblique_a2.uniform_profile=true`).  Cite both.  Pins made earlier on branches `claude/oblique-pins3` and `claude/oblique-pins4` have
a longitude-scale error (wall 7.9 % too far) and are not to be merged.

## Oblique links, case B2 (27 December 2026)

`oblique_b2` (strict, 43 s, no randomness): the closure test of oblique inter-satellite links in a spherically stratified ionosphere, checked against the
nisc-verify tracer and the PHaRLAP-IRI result of Chartier Fig. 2, the reach by altitude and profile class, and Walker constellations of 12 and 36.  `oblique_b2_128` is the same study for 128 spacecraft on 8 planes at 500, 900 and 1400 km.
`oblique_b2_iri_profiles` holds the three IRI-2020 profiles it reads (R12 = 100, 21 September 2019 0 UT; the MATLAB script that made them is not in the repository).

## The topside-to-bottomside link, `topside_bottomside_link` and `topside_bottomside_link_isr` (31 December 2026)

Strict at d92f07b, clean tree, branch `claude/project-thread-g9fse4`.  `topside_bottomside_link`: 1536 simulated truths (six sites, four seasons, four local times, two solar levels, eight draws, seed 20261231), IRI-2020 through PHaRLAP, a perfect and a lossy (foF2, hmF2) update scored on MUF, skip distance, registration and pointing at 1000, 2000 and 3000 km (about 25 minutes on 6 workers).  `topside_bottomside_link_isr`: 30 radar windows of the ISIS-1 and ISIS-2 coincidences as truth, with the radar, TOPIST and layered peaks.  Both reproduce the exploratory run of the same day to every digit checked.  Read by the figures `link_peak_share`, `link_update_dose` and `link_isr_check`; the account is `docs/topside-bottomside-link.md`.  No number cited in the Technical Volume comes from them yet.

`topside_bottomside_link_sim` and `topside_bottomside_link_tec` (1 January 2027): strict at 73d4ad5, clean tree, same branch.  `_sim` scores the pinned truths of `topside_bottomside_link` against updates with the paired (foF2, hmF2) peak errors of the simulated sounder, 10 m antenna at 500 and 700 km, read from `wp7_p3_sweep_defaults2/trade_space_runs.csv`, with and without a gate on the reported hmF2 sigma (3 draws for each of 1536 truths; about 9 minutes).  `_tec` infers NmF2 from a TEC with the model's slab thickness and with a measured topside shape on 768 truths (about 12 minutes).  Both reproduce their exploratory runs exactly.  Figures `link_sim_vs_isis` and `link_tec_route`.  No number cited in the Technical Volume comes from them yet.
