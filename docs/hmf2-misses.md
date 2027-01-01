# Why the retrieval sometimes misses the F2 peak height by 100 to 300 km (1 January 2027)

Status: exploratory.  Nothing here changes a default, a configuration or a pinned result; the features are frozen since the M4 gate (31 December 2026).
Every trial setting was passed for one call only.  The numbers come from the pin `data/reference/wp7_p3_sweep_defaults2` (10 m antenna, in-band
scenes: 399 at 500 km, 390 at 700 km) and from reruns of 251 of its scenes whose base rows reproduce the pinned rows exactly.
Scripts: `scripts/hmf2_miss_*.py`; tables and raw results: `data/exploratory/hmf2_misses/`; figures: `docs/figures/hmf2_misses_*.png`.
Everything is simulation: IRI scenes, the model's own noise and clutter.  None of it has been checked on flight or ISIS data.

## Answer

1. **The big misses are one failure, not several.**  The tracked O trace runs on past the cusp onto strong echoes that are not the O echo (the
   ground return, at a range near the spacecraft altitude).  The cusp fit then either fits those samples (foF2 too high) or fails, and the peak step
   puts the peak too low, often at its 100 km bound.  This "trace beyond the cusp" class is 105 of the 789 scenes but **57 of the 74 misses over 50 km
   and 34 of the 35 over 100 km**.  Had it been exact, the RMS would be 11.7 km (500 km) and 19.3 km (700 km) in place of 26.4 and 61.3 km.
2. **Where the measured profile is valid, it is accurate** (median height error 1 to 3 km).  What is wrong is the peak completion that follows it.
   The valid trace ends within about 20 km of the true peak in these scenes.
3. **The instrument can tell when it has done this.**  Reported quantities, thresholded on one half of the scenes and scored on the other, catch
   80 to 97 % of the misses while throwing away 20 % of the good profiles (table below).  The reported hmF2 sigma and the existing foF2-disagreement
   flag are poor flags.
4. **A one-line fix does not exist.**  Three existing tracker settings, tried one at a time, remove part of the problem and each harms some good
   scenes (table below).  An oracle that cuts the trace at the true foF2 would remove 56 of the 74 misses, so a better way to end the trace is
   worth having, but it is a design task, not a setting.

## 1. Which scenes fail

Miss = |hmF2 error| over 50 km.  Misses are almost all underestimates (100 % at 500 km, 91 % at 700 km).

| altitude | RMS (km) | median abs error (km) | over 50 km | over 100 km | over 150 km |
|---|---|---|---|---|---|
| 500 km | 26.4 | 3.8 | 5.6 % | 1.5 % | 0.3 % |
| 700 km | 61.3 | 7.8 | 13.6 % | 7.4 % | 5.9 % |

They are concentrated at the two ends of the foF2 range, not spread evenly (figure `hmf2_misses_where`):

| true foF2 | misses over 50 km, 500 km | misses over 50 km, 700 km |
|---|---|---|
| under 3 MHz (night, solar minimum) | 11 % of 54 | 38 % of 45 |
| 3 to 10 MHz | under 2 % of 263 | under 4 % of 271 |
| over 10 MHz (solar-maximum day) | 17 % of 82 | 39 % of 74 |

* **Altitude:** 700 km is much worse than 500 km.  With the plasma frequency at the spacecraft 4 MHz or more (40 scenes at 700 km), 55 % miss (RMS 152 km).
* **Solar level and local time:** solar-maximum day at 700 km is the worst cell (27 % over 50 km, 22 % over 100 km, RMS 106 km), followed by solar-minimum
  night at 700 km (17 %; median error 25 km, so the whole cell is degraded).
* **Sweep margin:** where the sweep top is under 1.6 times foF2, 72 % of the 700 km scenes miss (18 scenes); there is little trace past the cusp to
  be misled by, but also no margin.  Latitude and orbit class matter little (low latitudes a little worse).
* **The same scenes miss at other antenna sizes** (about 60 % of the 10 m misses over 50 km are misses at 5, 20 and 40 m; RMS at 700 km is 64, 61,
  63 and 64 km).  The miss belongs to the scene and the tracker, not to the antenna.

## 2. What causes them

Classes from the stored levels (a retrieved level above the true foF2 cannot be a true echo):

| class | scenes | misses over 50 km | over 100 km | note |
|---|---|---|---|---|
| trace beyond the cusp ("ghost") | 105 | 57 | 34 | levels above the true foF2 in the retrieved profile |
| trace ends before the cusp ("short") | 26 | 7 | 0 | night and solar minimum, foF2 under-estimated, hmF2 over-estimated |
| trace ends at the cusp ("near") | 658 | 10 | 1 | ordinary errors |

One change at a time on 251 reruns (74 of them misses over 50 km; figure `hmf2_misses_causes`):

| change | misses brought under 50 km | under 20 km | note |
|---|---|---|---|
| none (replay of the pinned run) | 0 | 0 | base rows equal the pinned rows |
| trace cut at the true foF2 (oracle) | 56 | 47 | median error 93 km to 7 km |
| true foF2 given to the peak step (oracle) | 28 | 4 | does not fix it |
| both oracles | 63 | 49 | what remains is extrapolation |
| no foF2 prior | 15 | 2 | worse |
| ground-echo foF2 first | 17 | 0 | harms 42 of 100 good scenes |
| 12 points in the peak fit | 16 | 2 | harms 21 of 100 good scenes |

What this rules out:

* **Starting value:** the initial plasma frequency is within 0.96 to 1.07 of the true value at the spacecraft (standard deviation 0.016); no scene
  starts outside 0.8 to 1.1; its correlation with the hmF2 error is 0.11.
* **O/X confusion:** of the tracked O samples below the true foF2 in the trace-beyond-the-cusp misses, 88 % sit on the true O echo and 2 % on the X echo (the rest are
  on neither: noise or clutter).  Above the true foF2, 92 % of the tracked samples are on neither trace; their median SNR is 19 dB and 22 % are
  track-only.  So the path does not hop to the X trace; it follows a strong clutter echo.  Figure `hmf2_misses_anatomy` shows the cases.
* **A wrong foF2 alone:** the amplification is 5.3 km of hmF2 per 1 % of foF2 error (correlation -0.94), so the peak completion is very sensitive, but
  an exact foF2 does not bring the misses back; the trace beyond the cusp also corrupts the lowest points of the fit, which sit on the ghost.
* **Truth profiles with no reachable peak:** not the main cause.  Scenes with the sweep top under 1.6 foF2 are 13 misses at 700 km; the rest are scenes
  with ample margin.
* **The short class** (trace stops at 0.6 to 0.7 of foF2 in the solar-minimum night scenes) is a separate, smaller cause: its misses are
  over-estimates of 30 to 73 km.  Turning off `trace_end` does not change it, and a cusp trim of 20 brings 3 of 7 under 50 km.

## 3. Can the instrument flag a miss?

Each flag is a quantity the retrieval already reports.  Direction and threshold are chosen on a random half of the scenes (stratified by altitude) to
throw away 20 % of the good ones, and scored on the other half, over 200 splits (figure `hmf2_misses_flags`; `flag_scores.csv`).  Weighted by scene weight.

| flag | catches misses over 50 km | catches misses over 100 km | good scenes thrown away | RMS of the kept scenes (km, 500 and 700 km pooled; all scenes 46) |
|---|---|---|---|---|
| combined (ridge logistic, 22 quantities) | 96 % | 97 % | 20 % | 12 to 16 |
| rms of the cusp fit | 80 % | 87 % | 20 % | 20 to 21 |
| gap between the lowest valid level and the fitted peak, in scale heights | 73 % | 82 % | 20 % | 22 |
| estimated hmF2 (an implausibly low value) | 66 % | 97 % | 20 % | 19 |
| fit standard deviation of hmF2 | 57 % | 78 % | 20 % | 26 |
| reported hmF2 sigma | 41 % | 54 % | 20 % | 34 to 35 |
| peak fit at its bound | 35 % | 74 % | 0.1 % | 26 |
| existing foF2-disagreement flag | 4 % | 3 % | 13 % | 50 |

* A simple rule is enough: flag a scene when any of the cusp-fit rms, the gap, the estimated hmF2 or the bound flag is past its threshold
  (each set to throw away 7 % of the good scenes).  On the held-out half it catches 82 % of misses over 50 km, throws away 19 % of good scenes and
  leaves an RMS of 15 km (`flag_rule.csv`).  At 700 km alone it catches 89 % at a cost of 22 %.
* The reported hmF2 sigma is a weak flag because the error is not random scatter: the cusp fit reports a small formal error while being wrong.
* The fit at its bound catches a third of the misses over 50 km and three quarters of those over 100 km for almost no cost, and needs no threshold.
* Thresholds chosen at one altitude carry to the other with some loss (cusp-fit rms chosen at 700 km: 81 % caught, 10 % lost at 500 km; chosen at
  500 km it catches 87 % at 700 km but loses 37 %).
* Caveat: the quantities were chosen after seeing all the scenes, and the split tests the thresholds, not the choice of quantities.  Section 5
  answers this with rules fixed first and scored on a fresh scene draw.

## 4. Would a fix be worth reopening the freeze for?

Trials on the same 251 scenes (`hmf2_misses_fix`; `trial_table.md`).  Each is a setting that exists, passed for one call.  The RMS over all in-band
scenes is estimated from the misses as rerun and the matched controls (a population estimate, not a full sweep).

| trial | misses brought under 50 km (of 74) | good scenes made worse by over 10 km (of 100) | RMS 500 km | RMS 700 km |
|---|---|---|---|---|
| pinned | 0 | 0 | 26.4 | 61.3 |
| `trace_end_max_cut` 0.5 (allow a cut of up to half the trace) | 14 | 2 | 24.7 | 48.2 |
| `trace_end` off | 1 | 3 | 26.4 | 65.3 |
| cusp fit may drop 20 trailing samples (default 3) | 33 | 10 | 24.9 | 57.7 |
| observable range gate: cut the trace from the first sample beyond the spacecraft altitude | 31 | 13 | | |
| the same, 100 km below the spacecraft altitude | 44 | 50 | | |
| oracle cut at the true foF2, for comparison | 56 | 3 | | |

No setting gets near the oracle without damaging good scenes.  The ghost echoes are stronger than the O echo (19 dB median SNR), so an SNR or range
gate alone cannot separate them; what separates them is that they are off the O curve, which asks for a trace-end rule that uses the
shape of the trace (range against frequency) and the ground-echo range, not a change of one constant.

### Recommendation (Andrew's decision)

1. **Reopen the freeze for a reporting-only quality flag.**  Section 5 settles the two open points: on a fresh draw the fixed combined rule catches
   97 % of the misses over 50 km (every one over 100 km) for 9 % of the good profiles, and a peak used only where it is not flagged improves the
   2000 km MUF, skip and registration over IRI alone, where an unflagged peak makes the MUF worse.  The flag is a record field computed from
   quantities the retrieval already reports (its 21 inputs are in `flag_rules_frozen.json`); it changes no estimate and no pinned number.  The work is
   small (the field, the fixed coefficients, a test against the fresh draw), and the same fresh draw can be pinned as its reference.
2. **Do not reopen the freeze for a tracker change yet.**  The best available settings remove a third of the big misses at the price of a tenth of the
   good scenes.  If Andrew wants the RMS cut (oracle upper bound 11.7 and 19.3 km), the next step is a design study after the white paper: a
   trace-end rule that compares the tracked path with the fitted cusp curve and the ground-echo range, developed on one half of the scenes
   and scored on the other, with the M4 numbers rerun.
3. **Wording for the dissertation:** the median hmF2 error (3.8 and 7.8 km) and the tail (RMS 26 and 61 km; 7 % of scenes over 100 km at 700 km) should
   be reported together, with the fact that the tail is one identified failure that the instrument can flag most of the time.

The literature on occultation accuracy is being assessed in a separate thread and is not part of this note.

## 5. The fixed rules on a fresh scene draw, and what the flag does for the peak

**Rules fixed first.**  Three rules were fitted on all 789 pinned scenes and stored with every coefficient and threshold
(`flag_rules_frozen.json`, commit f42524e) before any fresh scene existed: **bound** (peak fit at its bound), **cusp rms** (over a threshold)
and **combined** (the ridge logistic score on 21 reported quantities), the last two at budgets of 10 and 20 % of the good scenes.  Nothing was
changed afterwards.

**Fresh draw.**  `tss study trade_space --strict` on the commit that holds the rules (clean tree), the eight 10 m cells at 500 and 700 km, a new
orbit sample (seed 2027, the pin used 17) and a new scene choice, 200 scenes per cell, new noise: 1600 runs, none failed, 1579 in band (796 at
500 km, 783 at 700 km), in `results/hmf2_fresh_draw` (local, not a pin).  It is independent in scenes, positions and noise; it uses the same
simulated ionosphere and clutter, so it does not test the physics model.  The unflagged errors on it are 24 and 66 km RMS (pin 26 and 61).

Misses over 50 km, both altitudes pooled, 137 misses (95 % bootstrap over scenes in brackets; the pinned scenes, where the rules were fitted, beside it):

| rule | caught, fresh | caught, pinned | good scenes thrown away, fresh | pinned | share kept, fresh |
|---|---|---|---|---|---|
| combined, 10 % budget | 97.0 % (94 to 99) | 95.9 % | 8.8 % (7.5 to 10.3) | 9.9 % | 83.5 % |
| combined, 20 % budget | 98.5 % (96 to 100) | 98.6 % | 18.6 % (16.7 to 20.7) | 19.9 % | 74.5 % |
| cusp-fit rms, 10 % | 63.8 % (54 to 71) | 67.2 % | 10.8 % | 10.0 % | 84.6 % |
| cusp-fit rms, 20 % | 73.4 % (66 to 80) | 79.6 % | 22.0 % | 20.0 % | 73.6 % |
| fit at its bound | 39.4 % (31 to 48) | 34.6 % | 0.6 % | 0.1 % | 96.1 % |

The combined flag catches every miss over 100 km on the fresh draw (70 of 70) at either budget; the bound rule catches 77 % of them and the cusp-fit
rms 81 to 86 %.  By altitude the combined flag at 10 % catches 100 % of 28 misses at 500 km while throwing away 4.3 % of good scenes, and 96 % of 109
misses at 700 km at a cost of 14 %.  The thresholds are pooled over both altitudes, so the cost is higher at 700 km.  The cusp-fit rms alone
loses 4 to 6 points on new scenes (it was the best single quantity in section 3), and the combined score does not: there is no sign of the overfit
that 21 quantities on 789 scenes could have given.

**What the flag keeps.**  hmF2 and foF2 errors of the profiles that are not flagged, fresh draw (RMS; median absolute error):

| | share kept | hmF2 RMS (km) | hmF2 median (km) | foF2 RMS (%) | foF2 median (%) |
|---|---|---|---|---|---|
| 500 km, all profiles | 100 % | 23.9 | 3.8 | 6.0 | 0.38 |
| 500 km, combined 10 % | 92 % | 11.1 | 3.4 | 2.0 | 0.33 |
| 500 km, combined 20 % | 86 % | 10.4 | 3.3 | 1.9 | 0.32 |
| 700 km, all profiles | 100 % | 66.4 | 7.9 | 17.4 | 0.71 |
| 700 km, combined 10 % | 75 % | 16.1 | 4.2 | 3.0 | 0.41 |
| 700 km, combined 20 % | 63 % | 13.5 | 3.8 | 2.5 | 0.37 |

(The reported hmF2 sigma at most 20 km keeps 39 and 33 % of profiles for RMS 15 and 25 km on the pin; the combined flag keeps 75 % at 700 km for 16 km.)
The median barely moves: the flag removes the tail.  `fresh_score.md` has every rule, altitude and threshold.

**Does the flag make the peak useful?**  The simulated sounder's (foF2, hmF2) errors, updated into the IRI reference of the topside link study
(`topside_bottomside_link_sim`, same truths, same random draws), with a flagged profile leaving the reference unchanged.  2000 km path, RMS error,
fresh pool (`link_gate_fresh.md`; figure `hmf2_misses_fresh`); the IRI reference alone has MUF 12.0 %, skip 307 km, registration (elevation) 234 km,
pointing 207 km:

| update | profiles used | MUF (%) | skip (km) | registration, elevation (km) | pointing (km) |
|---|---|---|---|---|---|
| 500 km, every peak | 100 % | 14.3 | 190 | 183 | 190 |
| 500 km, reported sigma at most 20 km | 39 % | 10.1 | 242 | 204 | 184 |
| 500 km, combined flag 10 % | 92 % | 6.5 | 144 | 165 | 161 |
| 500 km, combined flag 20 % | 85 % | 6.8 | 161 | 170 | 163 |
| 700 km, every peak | 100 % | 20.4 | 324 | 230 | 234 |
| 700 km, reported sigma at most 20 km | 33 % | 12.3 | 268 | 216 | 194 |
| 700 km, combined flag 10 % | 75 % | 9.3 | 241 | 197 | 185 |
| 700 km, combined flag 20 % | 63 % | 9.0 | 233 | 197 | 179 |
| oracle peak (exact foF2 and hmF2) | | 2.3 | 61 | 124 | 117 |

* **Without the flag the simulated peak makes the MUF worse than IRI alone** (14 and 20 % against 12 %), as the link study found.  **With the
  combined flag it makes the MUF better** (6.5 and 9.3 % at the 10 % budget: a reduction of 46 and 22 % in RMS against IRI), the skip better (144 and
  241 km against 307: 53 and 22 % lower), the elevation registration somewhat better (165 and 197 km against 234: 29 and 16 % lower) and the
  pointing better (161 and 185 km against 207).  At 1000 and 3000 km the picture is the same.
* The reported-sigma gate helps the MUF but keeps only a third to two fifths of the profiles, and its skip, registration and pointing are worse than with the combined flag.
* The cusp-fit rms flag alone is not enough at 700 km (MUF 14 to 15 %, still worse than IRI alone at 12 %): the flag has to catch the
  misses, and it does so only in the combined form.
* Even with the flag the update is far from the oracle (MUF 2.3 %): the hmF2 median error of 4 km and the foF2 error of 2 to 3 % RMS still leave most of the
  remaining error, and the bottomside shape the peak cannot fix stays.  Where the update is flagged the user has the reference ionosphere, as now.
* The share of truths made better and worse by the update (2000 km, 700 km): every peak 61 % better in MUF and 39 % worse; combined flag at
  10 %: 54 % better, 22 % worse (the rest unchanged, because they are flagged).

Caveats: this is the simulated sounder on IRI scenes with the simulated clutter; the skywave errors use the link study's truths, so the numbers
say what a correctly flagged peak is worth in that study, not on measured ionospheres.  The ISIS cases (section 4 of
`docs/topside-bottomside-link.md`) remain the check that the flag is needed most where the tracker is least known.

## 6. The flag in the code (1 January 2027)

Andrew reopened the feature freeze for this flag and for nothing else: the tracker, the retrieval, every default and every pinned result stay as they were.

* **What it is.**  `tss.l4_retrieval.peak_flag` reads 21 quantities the retrieval already reports (the reported hmF2 and fit sigma, the model spread, chi-square per degree of freedom, the
  coverage gap, fit at bound, foF2 agreement, cusp-fit rms and dropped points, the fitted peak and scale height, the starting frequency, the number of traced samples, and the top of
  the retrieved plasma frequencies against the sweep top), scores them with the fixed ridge-logistic coefficients of `peak_flag_rule.py` and sets `unreliable` when the score is over
  the threshold of the 10 % budget.  The rule file is generated from `flag_rules_frozen.json` (`scripts/hmf2_miss_export_rule.py`; it records the SHA-256 of the JSON) and is not edited by hand.
* **Where it shows.**  `attach_peak` adds `flags["peak_flag"]` = `{version, unreliable, score, threshold, budget, reason}` beside `flags["peak"]`; the `wp6_peak` run row gains
  `peak_unreliable` and `peak_flag_score`.  It is on only where the peak step is on (`Pipeline(peak=...)`, off by default), as before.  A profile with no peak estimate is labelled
  unreliable with `reason` "no peak estimate".  An error in the label is caught and recorded in `reason`; it cannot stop the estimate.
* **It changes nothing else.**  Nothing reads the record.  A one-cell chain rerun of the fresh draw (`wp7_a1_500km_10m_o1_min`, 200 scenes, same seeds, the flag in the chain) gives
  hmF2 error, NmF2 error, hmF2 sigma and cusp rms identical to the last digit on all 200 scenes, and the same flag on every one of the 197 scenes with an estimate (the score differs
  by at most 0.001, the rounding of the stored run row).
* **Tests.**  `tests/unit/test_peak_flag.py`: the rule file against the JSON, 159 rows of the fresh draw (near the threshold, random, and with missing inputs) reproduce the offline score
  and flag, the direction of the score, missing and extreme inputs, `attach_peak` changes nothing but the new record, no-estimate and failing-label cases, the run row.  On all 1,579
  in-band rows of the fresh draw the module gives the flag of the offline scoring (0 differences).
* **Reference.**  The fresh draw is pinned as `data/reference/wp7_p3_flag_fresh` (strict at f42524e, before the flag existed in the chain).  The rule was fitted on
  `wp7_p3_sweep_defaults2` only.
* **Limits.**  The thresholds are pooled over 500 and 700 km, so at 700 km the flag costs 14 % of the good profiles at the 10 % budget (4 % at 500 km).  The rule is fitted to the simulated
  ionosphere and clutter; it has not been tried on ISIS ionograms (open).  No number cited in the Technical Volume comes from this work.

## Reproduce

```
python scripts/hmf2_miss_tables.py          # descriptive tables, and the experiments table when experiments.csv exists
python scripts/hmf2_miss_flags.py --levels data/exploratory/hmf2_misses/levels10.pkl
python scripts/hmf2_miss_batch.py --workers 10      # 251 scenes, about 17 min
python scripts/hmf2_miss_follow.py                  # what the O path follows, about 7 min
python scripts/hmf2_miss_trials.py --trial max_cut  # also no_trace_end, trim20; about 10 min each
python scripts/hmf2_miss_trialtable.py
python scripts/hmf2_miss_figures.py --levels data/exploratory/hmf2_misses/levels10.pkl
python scripts/hmf2_miss_freeze.py --levels data/exploratory/hmf2_misses/levels10.pkl   # the rules of section 5 (done before the fresh draw)
tss study trade_space --out results/hmf2_fresh_draw --strict --set 'trade_space.mode="full"' --set trade_space.full.workers=10 \
    --set 'trade_space.full.only=[...the eight 10 m cells at 500 and 700 km...]' --set trade_space.full.sample_seed=2027 --set trade_space.full.total=200   # 46 min, 16 for the draw
python scripts/hmf2_miss_fresh_score.py             # fresh_score.md, fresh_scenes.csv
python scripts/hmf2_miss_link_gate.py --scenes data/exploratory/hmf2_misses/fresh_scenes.csv --tag fresh --generate   # needs MATLAB, about 10 min
python scripts/hmf2_miss_fresh_figure.py
python scripts/hmf2_miss_export_rule.py               # regenerates src/tss/l4_retrieval/peak_flag_rule.py from the frozen JSON
```

![where](figures/hmf2_misses_where.png)
![anatomy](figures/hmf2_misses_anatomy.png)
![causes](figures/hmf2_misses_causes.png)
![flags](figures/hmf2_misses_flags.png)
![fix](figures/hmf2_misses_fix.png)
![fresh](figures/hmf2_misses_fresh.png)
