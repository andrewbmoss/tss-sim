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
peak height.  That use has not been tested here.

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

1. Run the fit on tracker output for the 170 radar-coincident ionograms, with the foF2 prior from the tracker's cusp, and report the share that
   `agree`, `differ` and `fit_poor`.
2. Test the level-by-level comparison on scenes with a ledge, a depletion or an oblique echo, to see what the checker flags and what it passes.
3. Hold out radar cases before choosing between profile forms.  The ISIS-1 radar set has no scaled traces.
