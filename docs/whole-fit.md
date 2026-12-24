# The whole-ionogram fit, a checker on the layered retrieval

Status: exploratory, 24 December 2026.  Module `tss.l4_retrieval.whole_fit`, tests `tests/unit/test_whole_fit.py`, scripts
`scripts/wif_topist_radar.py` and `scripts/wif_scenes.py`.  Nothing here is strict, nothing is pinned, and no number in the Technical Volume
moves.  The module is not registered in the pipeline and is off by default.

## Why it exists

The layered retrieval stays the default.  It builds the profile level by level from the O trace, which keeps fine structure, and it is the
form that can use oblique echoes from a constellation.  Its peak step extrapolates from the lowest retrieved levels to the F2 peak.  On the
28 radar-coincident ISIS-2 ionograms (7 passes) the layered retrieval of TOPIST's own scaled O trace misses the radar hmF2 by 106 km and NmF2
by 47 %, while TOPIST's own values miss by 54 km and 13 %.  This document says where the layered result loses accuracy on those traces, and
describes a second method that fits one smooth profile to the O and X traces together, so that the two can be compared.

The fit is a check.  It does not replace or edit the layered profile.  It reports where the two disagree and whether one smooth, horizontally
layered profile can explain the traces at all.  Fine structure, depletions and oblique echoes are expected to disagree with a smooth layered
fit, so a disagreement is a place to look and not a tracker error.

## Where the layered retrieval loses accuracy on TOPIST's traces

All figures are medians within each pass and then across the 7 passes, against the radar peak (exploratory, not citable).

| Step | hmF2 error | Reading |
|---|---|---|
| Layered retrieval of the scaled O trace (`as_scaled`) | 106 km low | The pinned `wp6_scaled_f2` path |
| Layered peak step on TOPIST's own profile, known exactly up to the end of the O trace | 65 km low | The peak model and the gap, with no inversion error |
| The same, known exactly up to the end of the X trace | 31 km (24 km low) | What the same peak step could do with the X reach |
| TOPIST's own hmF2 | 54 km (38 km low) | |
| Guessing the median hmF2 of the other passes | 54 km | Leave one pass out |

1. **The X trace is not used.**  The O trace TOPIST scaled stops at a median 0.53 of foF2.  The X trace of the same ionograms, converted to
   plasma frequency (`f_N = sqrt(f (f - f_H))`), reaches a median 0.94.  The layered retrieval extrapolates over the gap, and the gap sets the
   error.
2. **The peak model is not the main loss.**  The peak step applied to TOPIST's exact profile cut at the O reach reproduces TOPIST's hmF2 to a
   median 28 km (signed -5 km).  About 40 km of the 106 km is added by the inversion of the O trace itself, where TOPIST's profile and the
   scaled O trace differ by a median 67 km in the lowest levels.  TOPIST's profile reproduces its own O trace only to a median 42 km and its own
   X trace to 26 km through the magnetoionic forward model, so the scaled traces carry inconsistencies of that size.
3. **TOPIST's hmF2 is not shown to be accurate.**  The radar hmF2 varies little across these passes (275 to 391 km, 4 of 7 passes at 355 to
   391 km).  A constant guess made from the other passes is as good as TOPIST's value (54 km each).  TOPIST's foF2 and NmF2 are good (13 %).
   Seven passes cannot separate methods on hmF2.

## The method

`fit_whole_ionogram` fits one profile to every O and X sample by weighted least squares with a soft L1 loss, from several starting peak heights.  The
forward model integrates the magnetoionic group index of each mode from its reflection height (O: `f_N = f`, X: `f_N^2 = f (f - f_H)`) to the
spacecraft, as `tss.l3_signal.tracker.predict_x_range_m` does.  It agrees with the O lamination to 0.03 km and with the tracker's X prediction
to a few kilometres away from the peak.

Two profile forms are fitted.  The estimate is the Chebyshev form of the TOPIST profile (`R = Rm + sqrt(g) sum A_i T_i*(g)`, 4 terms, started at
the spacecraft).  The alternative is an alpha-Chapman layer whose scale height grows linearly with height.  The two agree where the traces
reach and differ in the last few per cent of foF2 below the peak, so the spread of hmF2 between them is added to the sigma as the model error.
foF2 is a prior (2 %) taken from the tracker's cusp, or from the caller; `fo_prior=False` runs without the starting model.

Output: `WholeFit` (NmF2, hmF2, their sigmas, the profile, `chi2_per_dof`, the residual of each trace, the runner-up minimum and
`ambiguous`).  `compare_with_layered` gives a verdict: `agree`, `differ`, `fit_poor` (the smooth profile does not explain the traces, so the
disagreement is not a finding about the layered result) or `no_fit`.

## Results

### TOPIST traces against radar (28 ionograms, 7 passes)

| Whole-ionogram fit, scaled traces | hmF2, pass median | hmF2, case median | NmF2, pass median |
|---|---|---|---|
| O and X, foF2 prior | 31 km (31 km high) | 42 km | 19 % |
| O and X, foF2 prior, 6 Chebyshev terms | 19 km (19 km high) | 41 km | 14 % |
| O only, foF2 prior | 56 km | 77 km | 14 % |
| O and X, no foF2 prior | 28 km | 67 km | 30 % |
| O only, no foF2 prior | 197 km | 146 km | 65 % |

The 4-term form was fixed before the 6-term check.  Two forms (Chapman with a growing scale height, and Chebyshev) were tried on these 28
ionograms before this table, so the radar set is not held out.  The foF2 prior here is TOPIST's own foF2, which is better than the tracker's cusp
on these ionograms (the cusp is within 15 % of the radar foF2 on 1 of 171), so this is an optimistic input.  The X trace is what makes the case
level result stable (42 km against 77 km for O alone).  Without the prior, NmF2 is 30 % off, so the checker needs foF2 from somewhere.

### Scenes with a known peak (60 ISIS-1 scenes, traces from the forward model, 5 km noise)

| O trace to | Method | hmF2, median | hmF2, 90th percentile | signed | NmF2 |
|---|---|---|---|---|---|
| 0.50 foF2 | Layered, O only | 49 km | 123 km | -48 km | 2.3 % |
| 0.50 foF2 | Whole fit, O and X | 36 km | 76 km | +5 km | 6.1 % |
| 0.50 foF2 | Whole fit, O only | 51 km | 101 km | +26 km | 6.1 % |
| 0.95 foF2 | Layered, O only | 51 km | 104 km | -51 km | 6.4 % |
| 0.95 foF2 | Whole fit, O and X | 40 km | 99 km | -6 km | 6.1 % |

The scene peak is its Chapman cap, so the truth is exact but favours the Chapman form, and the traces come from the fit's own forward model,
so only the profile form and the fitting are tested.  The layered peak step has a low bias of about 50 km even when the O trace reaches 0.95
of foF2, which agrees in size and sign with the low bias measured against ground foF2 earlier.  The whole fit has little bias and a scatter of
36 to 40 km.  Its hmF2 sigma (median 54 to 62 km) covers the truth 67 to 75 % of the time at one sigma and 83 to 88 % at two.

### As a detector of a wrong layered peak

Flagging a layered peak when it differs from the whole fit by more than a tolerance (layered wrong by more than 60 km, 117 runs):

| Tolerance | Sensitivity | False alarm |
|---|---|---|
| 30 km | 74 % | 69 % |
| 50 km | 57 % | 47 % |
| 70 km | 49 % | 28 % |
| 100 km | 30 % | 14 % |

This is a weak detector.  Both methods have errors of 35 to 50 km on the peak height, so a difference between them is mostly the noise of two
imperfect estimates.  The peak height is set by the form where the traces stop, and no fit can remove that.  The checker is more useful for
the levels below the peak (`compare_with_layered` compares the height of each retrieved level) and for the residual of each trace than for the
peak height.  Its use on levels is tested below, on scenes with structure and on tracker output.

### Real structure, tilt and tracker faults (16 ISIS-1 scenes for each case, `scripts/wif_structure.py`)

The question is whether the checker wrongly flags a correct layered result when the structure is real, and what could tell real structure from a
tracker error.  Each scene has a ledge or a depletion, a tilt, an oblique echo or an O/X swap added between the peak and the spacecraft.  The
structure is centred at a plasma frequency of 0.5 foF2, with ln n_e changed by 0.2 (small) or 0.4 (large) in a Gaussian of 0.25 or 0.4 scale
heights, and is reduced where needed so that n_e still falls with height (median amplitude used 0.20, 0.20, 0.34 and 0.40).  Tilt scales every
range by 1/cos 15 degrees.  The oblique case replaces the O trace between 0.55 and 0.70 of foF2 by 1.15 times its range, and the swap replaces it by the
X range at the same frequency.  Traces come from the forward model of the fit, so the physics is not tested, only what the checker does with a given trace.
The foF2 prior is the scene's foF2 with a 3 per cent error (`whole`) or absent (`whole_free`, what flight has when the tracker finds no cusp).

| Case | Layered levels, km | Layered hmF2, km | Whole hmF2, km | Fit poor (chi2 over 8) | X check over 15 km | Verdict `differ` |
|---|---|---|---|---|---|---|
| smooth | 0.6 | 42 | 39 | 38 % | 0 % | 0 of 16 |
| ledge, small | 0.8 | 42 | 41 | 81 % | 0 % | 0 of 16 |
| depletion, small | 0.9 | 41 | 71 | 62 % | 0 % | 0 of 16 |
| ledge, large | 0.7 | 43 | 73 | 75 % | 0 % | 0 of 16 |
| depletion, large | 1.0 | 36 | 62 | 100 % | 19 % | 0 of 16 |
| tilt 15 degrees | 9.8 | 58 | 42 | 44 % | 0 % | 0 of 16 |
| oblique echo | 8.0 | 48 | 33 | 75 % | 100 % | 0 of 16 |
| O/X swap | 1.9 | 43 | 39 | 38 % | 62 % | 0 of 16 |

Numbers are medians (levels and peak, absolute error against the scene) and shares of runs, for the run with the foF2 prior.  The run with no prior
differs by a few points (`results/wif_structure`, not in git).  The results are:

* **The layered result is right where the structure is real.**  Its level heights are within 1 km of the scene in every structure case, because
  the lamination follows the O trace.  The checker never returned `differ` on structure (0 of 64), so it did not wrongly flag a correct layered result.
* **That is not because it saw agreement.**  The smooth fit explains the traces badly (chi2 per dof over 8 on 62 to 100 per cent of the structure runs),
  and the verdict is then `fit_poor`.  However, 38 per cent of the smooth scenes are also `fit_poor`, so a poor fit alone does not say that there is structure.
  The Chebyshev form carries a model error of about 12 km, which is above the 5 km noise.
* **The checker's own peak is worse than the layered peak on structure.**  The whole-fit hmF2 error rises to 62 to 73 km on three of the four structure cases, against
  36 to 43 km for the layered peak.  A smooth profile fitted to a ledge is biased, as expected.
* **A cross-mode check separates real structure from a tracker fault.**  The X trace predicted by the layered profile (forward model, same field) is within
  the noise of the observed X trace when the structure is real (median difference 4.4 to 4.8 km, 90th percentile over 15 km on 0 to 19 per cent), and is not when
  the O trace is wrong (oblique echo 8.3 km median and 100 per cent over 15 km, O/X swap 5.5 km and 62 per cent).  Structure is in both modes, a stray echo is in one.
* **Tilt is not seen by either test.**  Both modes are biased together, the layered levels are off by 9.8 km, and the X check is clean (0 per cent).  A
  horizontally layered ionosphere is assumed by both methods, so a tilt needs another source, such as the spread of the echo or a second pass.
* The X check needs a reliable X trace.  The O/X swap case is also the case that most resembles the tracker's X column on real ISIS-2 ionograms (see the next section).

### Tracker output on radar-coincident ionograms (`scripts/wif_radar_tracker.py`, F4 tracker, 126 scored ionograms, 25 passes)

The tracker (ISIS adapter with the four F4 switches and the peak stop, as in the `isr_echo_census` study) gives the O and X paths of the 170 radar-coincident
ISIS-1 and ISIS-2 ionograms (126 have a radar peak and a layered estimate).  The foF2 prior is the tracker's own cusp, so no TOPIST value is used, and the run with no prior is
also reported.  The scores are pass medians as in the radar test.  The results are exploratory and not citable.

| | hmF2 error against radar, km | NmF2 error, per cent | Level error, ln n_e ratio (100 ionograms) |
|---|---|---|---|
| Layered retrieval (O path) | 138 (signed -34) | 49 | 0.57 |
| Checker, tracker cusp foF2 prior | 162 (signed -104) | 68 | 0.47 |
| Checker, no prior | 151 (signed -118) | 67 | 0.44 |

* **The checker reports `fit_poor` on all 126 ionograms**, with and without the prior.  The median chi2 per dof is 1,200 (10th to 90th percentile 190 to 5,100), against 1 for a fit that
  explains the traces.  Even where the visible echo reaches 0.85 of the radar foF2 (24 of 59 rerun with per-mode residuals), the median residual to the O path is 107 km and to the X path
  161 km, and only 26 and 15 per cent of the samples fall within three sigma.  This is not a matter of the stated sigma.  The tracker's paths are not one smooth profile, because
  they carry clutter, samples above penetration and an X column that lies on TOPIST's X trace for only 54 to 66 per cent of its samples (X thread, `docs/error-budget.md`).
* **So the checker cannot check the tracker output as it stands.**  It does not agree or disagree with the layered result, it says it cannot be believed.  A peak disagreement taken without that
  gate is no use as a detector: for a layered peak wrong by over 60 km (100 of 126, 23 of them at the 100 km fit bound), a 70 km tolerance flags 68 per cent of the wrong ones and 77 per cent of the others.
* **The levels** are the part of the profile above the peak that falls inside the radar profile (at least three levels on 100 ionograms, median 61).  The layered levels are off by a
  factor of 1.8 (0.57 in ln n_e) and the checker's by 1.6 (0.47).  Neither is good, and the difference is small, so the comparison of levels does not yet say which is wrong.
* What would help is a cleaner input, not a different fit: dropping samples above the penetration edge and keeping only the O and X samples that one profile can explain (the O/X pairing
  of the `ox_pair` branches).  That is a change to the tracker and the pairing, which is outside this checker.

## The cross-mode test (`tss.l4_retrieval.cross_mode`, off by default)

The first test of the checker needs no smooth fit.  The layered profile built from the O trace alone fixes the density between the spacecraft and
its lowest level, so the X trace at frequencies that reflect inside that part follows from it, through the same field and forward model.
`cross_mode_check(ionogram, profile, platform, field_model)` compares that prediction with the observed X trace and returns `consistent`,
`inconsistent` (with the frequency bands of the runs that do not match) or `cannot_check`.

* **O-only profile.**  The profile must be the one inverted from the O trace.  With `use_x` (the X inversion of PR 110) the X samples are inside
  the profile and predicting them is no test, so the check returns `cannot_check` when `flags["x_trace_used"]` is set.  It is the O-only chain that stays the independent witness.
* **When it cannot check.**  Fewer than 12 X samples reflect inside the measured part, the X trace is scattered (over 25 per cent of its samples more than 30 km from the median of their
  neighbours), or no X trace is given.  A poor X trace is reported as such, not as a fault in the O trace.
* **Where it compares.**  X samples whose plasma-frequency level lies between the first measured level and the lowest one.  Those above the first level are in the first
  lamina, which the lamination fills by its law and the O trace does not measure.  The profile is interpolated with plasma frequency linear in height, as the lamination does.
* **What it reports.**  `inconsistent` needs a run of 4 consecutive compared samples more than 15 km off, or a median difference over 15 km (`diff_km`).

Results (exploratory, not citable):

| Scenes, 16 each (`scripts/wif_structure.py`) | consistent | inconsistent | cannot check | median difference, km |
|---|---|---|---|---|
| smooth | 16 | 0 | 0 | 4.3 |
| ledge, small and large | 32 | 0 | 0 | 4.4 and 4.8 |
| depletion, small and large | 27 | 5 | 0 | 4.5 and 4.7 |
| tilt 15 degrees | 16 | 0 | 0 | 4.3 |
| oblique echo in the O trace | 0 | 16 | 0 | 8.5 |
| O/X swap in the O trace | 6 | 10 | 0 | 5.6 |

* On simulated traces the check passes real structure (59 of 64 runs; the five misses are depletions, one small and four large, probably where the steepened profile is sampled too coarsely by the
  levels to predict the X range to 15 km; not tested), and tilt (it cannot see it).  It finds every oblique echo and 10 of 16 O/X swaps.  The six swaps that are missed probably have an X range close to the O range at that frequency (not checked).
* **On TOPIST's scaled traces it does not separate anything.**  Of 29 ionograms with both scaled traces, 22 are `inconsistent` at 15 km, 19 at 50 km and 16 at 100 km, 6 are `cannot_check`.
  TOPIST's own profile reproduces its own X trace only to 9 to 60 km (median per ionogram) and its O trace to 6 to 103 km, and at the top of the X trace the difference reaches 340 km on
  the case looked at in detail (1978173T024302).  The scaled O and X traces are inconsistent with one profile by tens to hundreds of kilometres, so a limit set on simulated traces is
  far too tight for real ones.
* **On tracker output (126 radar-coincident ionograms with a layered estimate, F4 tracker, `scripts/wif_radar_tracker.py --skip-whole`) it cannot check half and condemns the rest.**  62 are `cannot_check`
  (the X path is scattered, over 25 per cent of its samples more than 30 km from their neighbours, or too few X samples reflect inside the measured levels), none is `consistent`, and the other 64 are `inconsistent`
  at 15 km.  The median X difference of those 64 is 57 km (10th to 90th percentile 23 to 319 km), so at 50 km 55 per cent and at 100 km 29 per cent are off.  The difference does not predict the error of the layered peak against the radar
  (correlation -0.15; the 20 ionograms with a difference under 35 km still have a median layered hmF2 error of 217 km), which is expected: the test looks at the levels, and the peak error comes from the completion and foF2.
* The limit has to come from traces known to be right, and there are none for ISIS-2.  Until then `inconsistent` on real data means "the O and X traces disagree by more than `diff_km`", not
  "the O trace is wrong".  The distribution of the median difference is reported for that reason.

### Why the scaled O and X traces disagree (24 December 2026, `scripts/ox_disagree.py`, `scripts/ox_profiles.py`, 29 ISIS-2 ionograms)

The coordinator asked which of four causes leaves the disagreement: an error in our X forward model, TOPIST scaling differences, a tilt or off-vertical path, or an
instrument range offset that differs between O and X.  Exploratory and not citable; the field is TOPIST's own (cubic law from its gyrofrequency, constant angle from its dip).

* **Our X group index is right.**  `group_index` agrees with the numerical derivative of the Appleton-Hartree index, d(f mu)/df at fixed plasma and gyrofrequency, to 1e-6 for both modes
  on 8,000 random cases (field angle 1 to 86 degrees, f_H 0.3 to 1.2 MHz).  The cut-offs used are the textbook ones (X = 1 for O, X = 1 - Y for X).  Not done: PHaRLAP, a published
  case, or an IGRF field in place of TOPIST's dipole.
* **Against TOPIST's own profile the X trace is explained and the O trace is not.**  Through our forward model, TOPIST's profile gives an X residual (observed minus predicted) of +4 km median,
  median |residual| 24 km, observed over predicted 1.00.  The O residual is -22 km median, |residual| 45 km, ratio 0.98, and depends on the field: median -13 km where f_H/f at the reflection is
  0.2 to 0.4, -47 km at 0.4 to 0.7 and -171 km above 0.7 (the O ratio 0.99, 0.96 and 0.86).  The X residual changes little with it (-4, +4 and +20 km).  A field-free lamination
  of the scaled O trace lies on TOPIST's profile (median 3.6 km at the middle measured level), and our magnetoionic one lies 66 km above it (median).  So TOPIST's profile behaves as if its
  O trace were inverted without the field, or with a weaker one, and that is a similarity, not a cause: PHaRLAP (below) shows our field-aware inversion is right, and a field-free inversion is 53 km low in a case of this kind, so either TOPIST's inversion leaves the field out of the O mode or its scaled O trace is short.  This is read from the
  residuals, not from TOPIST's code.
* **The X trace supports TOPIST's profile, not an O-only one.**  On the X samples that reflect inside the measured part of our profile (26 ionograms), the median X residual is 36 km for TOPIST's
  profile, 81 km for the magnetoionic lamination of the scaled O trace, 81 km for the field-free lamination, 68 km for a smooth O-only fit with the field and 67 km for one without.  TOPIST's is the best
  on 20 of 26.  An O-only profile of any of these forms predicts the X range 70 km too short (median signed residual +73 km for the magnetoionic lamination).  TOPIST's profile is not independent of
  the X trace if TOPIST fitted both, which has not been checked, so this says that one profile can explain both traces to about 35 km, and that the O trace alone does not give it.
* **Tilt is not seen.**  Observed over predicted is 0.98 (O) and 1.00 (X) as medians, not above 1 in both modes as a tilt would give.
* **Range offsets are not tested.**  The fitted offsets are not usable (a slope and an offset are not separable over these ranges).  X samples within 200 km of the satellite are 14 per cent
  longer than predicted (+118 km, 176 samples) and O samples 8 per cent shorter (-70 km, 143 samples), opposite in sign, which looks like something near the satellite in the first lamina and
  not a common offset.
* **Not a first-lamina effect alone.**  How far our lamination lies above TOPIST's profile grows with the size of the first lamina (the first O frequency over f_N at the satellite: 41 km below 1.25,
  93 km above 1.5, rank correlation 0.63), but where the first lamina is small (15 of 26 ionograms) the X trace is still 77 km longer than the O-only profile predicts.
* **Patterns by site.**  Per-ionogram median residuals correlate with foF2 (O +0.73, X -0.61) and weakly with latitude (X +0.35), not with quality (-0.08).  The foF2 pattern is the field effect
  above (low foF2 means large f_H/f), as a systematic difference and not as random scaling noise.

**PHaRLAP check (24 December 2026, `scripts/matlab/wif_pharlap_ox.m`, `scripts/wif_pharlap_check.py`, exploratory).**  The coordinator asked whether a fault in our own
O inversion with the field could explain this.  PHaRLAP `raytrace_3d` (Haselgrove equations, IGRF-2020) was run from 1,400 km (ISIS-2 apogee) at 45 deg N through a known
alpha-Chapman layer (foF2 3.5 MHz, hmF2 300 km), the same everywhere, O and X, 40 frequencies each, with the toolkit's downward ray and the wave normal set to the
Appleton-Hartree index at the spacecraft (as in `wp6_p4_lateral_raytrace.m`).  The group range is the round-trip value at the moment the ray climbs back through 1,400 km;
half of it is the virtual range of a sounder there.  One case of each kind, so this is a check and not a survey.

* **Forward model.**  Ours (`forward_range_profile_m`, the field of the profile file) matches PHaRLAP within 1.6 km (0.14 %) for O and within 0.6 km (0.04 %) for X with scale height 70 km at f_H/f from 0.3 to 0.75,
  and for O to beyond f_H/f = 1 (7 samples in 0.7 to 1.0, 3 above 1.0, differences under 1.2 km).  With a scale height of 200 km (f_N 1.14 MHz at the spacecraft, f_H 0.72 MHz) the largest
  differences are 4.6 km (O, f_H/f 0.3 to 0.4) and 2.7 km (X, below 0.3), 0.25 % or less.  X above f_H/f = 0.7 was not reached.  This tests the integration, the reflection point and the field geometry, not only the group index.
* **Inversion.**  The PHaRLAP O trace (no noise, the true f_N at the spacecraft, 41 frequencies from 1.02 f_N,sat to 0.95 foF2) through `MagnetoionicLaminationRetrieval` with the profile file's field
  returns the layer to a median 2.0 km (maximum 3.4 km) in height, high.  The same trace through the field-free `LaminationRetrieval` is 53 km low (median).  The X trace predicted
  from the field-aware O profile differs from the PHaRLAP X trace by 0.7 km (median), so the cross-mode check says `consistent`.  With a 70 km scale height (f_N 0.09 MHz at the
  spacecraft, so the first lamina spans f_1/f_N,sat = 14) the same inversion is 49 to 93 km off, which is the known first-lamina bias and is not the situation of ISIS-2 (f_1/f_N,sat 1.0 to 2.1).
* **So a fault in our O inversion with the field is not found.**  Two limits: one latitude, height and profile, with exact traces and the exact starting density; and the lateral
  deviation of the ray is in PHaRLAP's group range but is small for a layer that is the same everywhere.

**The O trace at low frequency (check 2).**  For the 29 ionograms the first scaled O frequency is 1.02 to 2.08 times f_N at the satellite (median 1.19), never below it, and the first X frequency is 1.01 to 1.2 times
the X cut-off f_X (median 1.06), so the traces start where O and X should.  The Z cut-off, f_Z = sqrt(f_N^2 + f_H^2/4) - f_H/2, is 0.65 to 0.9 of f_N at the satellite, below every scaled O sample.  The O samples between f_N and the
upper hybrid frequency sqrt(f_N^2 + f_H^2) (153 of 1,842, 8 %) have a median residual of -87 km against -21 km above it, and the residual falls with f/f_N (-86 km in 1.0 to 1.1, -49 km in 1.1 to 1.25, -0 to -27 km above 1.25).  A Z
echo has a longer group range than an O echo near the resonance, so a Z echo labelled O would give a positive residual, and the residual is negative.  That argues against the Z mislabel but does not exclude it: no Z forward
model was run.

**How TOPIST treats the field (check 3).**  [Huang et al.](https://iono-syowa.nict.go.jp/_pdf/data/125_130Huang.pdf) and the [SPDF description](https://spdf.gsfc.nasa.gov/isis/documents/papers/annali_geofisica.html) say that the inversion works with the O trace, the X trace or
both (possibly with Z), uses a Chebyshev polynomial in a reduced frequency variable (a modified Huang and Reinisch 1982 technique), is based on the Jackson (1969) inversion program, and finds f_N and f_H from resonances.  Neither page gives
the field model, the refractive index or how the field enters the O inversion; Huang and Reinisch (1982) was not read.  Jackson (1967, as read in this project's comparison note) takes the real field at every height and inverts the X trace.  So the statement
above that TOPIST's profile "behaves as if" its O trace were inverted without the field is a reading of residuals and is not a documented fact.  A TOPIST profile that was fitted mainly to the X trace, as in Jackson's method, would also explain
X well and O poorly.

**IGRF in place of TOPIST's field.**  With IGRF (ppigrf 2.1.0, at the satellite's latitude, longitude and the pass time) in place of TOPIST's cubic law and constant angle, f_H differs by 0.6 % (median; IGRF/TOPIST ratio 0.99 to 1.00
at the 10th and 90th percentiles) at the satellite and by up to 3 % at 200 km, the angle by 0.1 deg (-0.4 to +0.5), and the median residuals do not change: O -22.1 km (TOPIST's field -22.2 km), X +4.7 km (+3.8 km).  The field model is not the cause.

**Reading (exploratory).**  Our X forward model, the O inversion with the field, and the field model are cleared by the PHaRLAP and IGRF checks above.  What is left is
that the scaled O and X traces of these 29 ionograms do not fit one profile better than about 35 km, with the O trace short against what the X trace needs by a median 22 km, and by 49 to 86 km within 25 % of f_N at the satellite.
A scaling difference (what point of the echo is read, or an O trace that TOPIST scaled from a different echo) and an O/X difference in the instrument's range reading both fit this, and the checks here cannot separate them.  Tilt does not fit (the ratios are not above 1 in both modes).
The X inversion of PR 110 assumes one profile for both traces, so on scaled traces like these it will carry the same 35 km, and where the two disagree it will follow whichever the fit weights more.  What would settle it: Huang and Reinisch (1982) and the TOPIST code on how the field and the O trace enter, the instrument's range reading
for O and X from the ISIS documentation, and a Z forward model for the near-cutoff samples.

## What the checker does not tell, and the cautions

* `chi2_per_dof` does not predict the error on the TOPIST traces (correlation -0.2 with the absolute error), because the scaled traces are
  inconsistent with one profile by tens of kilometres.  The `fit_poor` verdict therefore needs a threshold set on traces from the tracker, not from TOPIST.
* The fit is horizontally layered and at vertical incidence, like the layered retrieval.  Oblique echoes and tilted layers bias it.
* The errors of the parameters are linked across all heights, and a second minimum is common (13 of 28 radar cases are marked `ambiguous`).
* **Shared inputs.**  Once the layered retrieval also uses the X trace (the thread "Add X trace to layered retrieval"), the two methods share
  the traces, the X forward model, the field and the starting frequency.  Agreement between them is then weaker evidence than it is now, and
  only a disagreement or an independent truth (radar, ground foF2) tests either.
* The O trace of the tracker, not TOPIST's, is the input in flight.  The tracker's X trace is less reliable than its O trace on ISIS-2 (the
  O/X work in `docs/tracker.md`), so these results are an upper bound for the whole chain.

## Next steps

1. Clean the traces the checker reads (samples above penetration, one-mode strays, O/X pairing) and rerun the 126 radar cases.  Until then the
   checker returns `fit_poor` on tracker output, and its peak must not be used as a second opinion.
2. Set the limit of the cross-mode test from traces known to be right.  There are none for ISIS-2, so the first step is to find out why the scaled O and X traces disagree
   by tens to hundreds of kilometres (a scaling difference, or physics that the X forward model leaves out).  Until then it reports a disagreement, not a fault.
3. Hold out radar cases before choosing between profile forms.  The ISIS-1 radar set has no scaled traces.
4. Set the `fit_poor` threshold.  On scenes 38 per cent of smooth cases exceed chi2 8, so the model error of the Chebyshev form (about 12 km) needs to be in the sigma
   before the threshold means structure.
