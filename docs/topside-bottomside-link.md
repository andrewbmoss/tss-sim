# The topside-to-bottomside link for skywave HF (31 December 2026)

Question (Andrew): can the models show a correlation between what a topside sounder measures and the bottomside that over-the-horizon radar (OTHR) and HF
geolocation depend on?  This note says what was built, what was run and what it supports.  Everything here is exploratory until the strict pins in
`data/reference/topside_bottomside_link*` are cited.

## Physical link

A skywave path turns at or below the F2 peak.  A topside sounder sees the peak (foF2, hmF2) and the topside above it, never the bottomside the ray
crosses.  So the topside can help a skywave model only through the **peak**, through TEC and assimilation priors, and through the spatial coverage of the
satellite.  The study measures the first and tests whether the bottomside shape follows the topside shape.

## Tools

* `tss.l1_propagation.oblique_ground`: a stratified, field-free, ordinary-mode ground-to-ground one-hop tracer on a spherical Earth (Bouguer invariant,
  Gauss-Legendre quadrature).  MUF of a ground range, skip distance, and the low ray of a given ground range or group path.  Only turning points at or above
  150 km count (E-layer reflections are not F-region echoes).  Checked against PHaRLAP `raytrace_3d` (`matlab/tss/tss_oblique_ground.m`) on a Chapman layer
  with E and F1 layers: ground range within 0.13 % (mostly under 0.05 %), group path alike, every reflect or penetrate flag agrees.
* `matlab/tss/tss_link_profiles.m`: IRI-2020 profiles through PHaRLAP with per-profile overrides (foF2, hmF2, B0, B1, B0/B1 model, topside model, F1).
* Study `topside_bottomside_link`: simulated truths.  Study `topside_bottomside_link_isr`: incoherent-scatter radar profiles as truth.

## Design

Reference = IRI.  Truth = IRI with the peak shifted (sigma foF2 10 %, hmF2 20 km, log-normal and normal) **and** a different bottomside (B0 sigma 25 %, B1
sigma 15 %, F1 dropped with probability 0.3), so the update cannot reach the truth by construction.  Update = the reference with foF2 and hmF2 replaced by
the truth's plus an error (foF2 0, 3, 10, 20 %; hmF2 0, 15, 40 km); the 0, 0 case is the oracle (a perfect peak).  Operating frequency is 0.85 of the truth's
MUF for the range.  Observables: MUF (percent), skip distance, registration with the measured elevation, registration from delay, pointing (steering by the
model).  Six latitudes, four seasons, four local times, two solar levels, eight draws per base: 1536 truths, 21.5k IRI profiles.

## Results (simulated)

Share of the reference model's squared error removed by a perfect peak:

| range | MUF | skip | registration (elevation) | registration (delay) | pointing |
|---|---|---|---|---|---|
| 1000 km | 96 % | 97 % | 70 % | 60 % | 70 % |
| 2000 km | 96 % | 96 % | 72 % | 65 % | 68 % |
| 3000 km | 97 % | 96 % | 73 % | 67 % | 68 % |

The peak carries nearly all of the MUF and skip error and about two thirds to three quarters of the geolocation error.  The rest is bottomside shape.  A
linear fit of the reference's error on the parameter errors gives R squared 0.94 (MUF) and 0.59 to 0.67 (registration) for the peak alone, 0.01 and 0.18 to 0.22
for the bottomside alone.  One-at-a-time responses at 2000 km (median): foF2 +5 % moves MUF 5.0 %; hmF2 +20 km moves registration 162 km; B0 +25 % moves it
94 km.  **The topside model option and the F1 layer change nothing below the peak** (zero response), so topside shape matters only through the peak.

An update helps only if its error is smaller than the reference's own.  At 2000 km the reference's MUF RMS is 12.0 % and its registration RMS 234 km; the
oracle gives 2.3 % and 124 km.  An update with foF2 off by 10 % and hmF2 by 15 km gives 11.4 % and 215 km (barely better); with hmF2 off by 40 km it is worse
than the reference on both.  Figure `link_update_dose`.

## Results (measured radar profiles)

30 radar windows from the ISIS-1 and ISIS-2 coincidences (24 at Millstone, 2 Chatanika, 2 Jicamarca, 1 Arecibo, 1 Malvern: mostly one mid-latitude site), the radar profile as truth (binned medians through a log-quadratic
peak, IRI scaled below the lowest bin, exponential decay above).  IRI against the radar peak: foF2 RMS 21 % (bias -11 %), hmF2 RMS 65 km (bias -31 km), larger
than the simulated truth scatter.

* The radar's own peak removes 86 to 89 % of the reference's MUF squared error and 79 to 90 % of the skip error, but **does not reduce the registration
  error** (-86 % at 1000 km, -82 % at 2000 km with elevation).  The measured bottomside thickness varies about twice as much as IRI's (bottom half
  thickness standard deviation 42 against 20 km), so the part that a peak update cannot fix is larger on real profiles than the simulation suggests.
* ISIS-2 cases with all four profiles (22): MUF RMS at 2000 km is 8.8 % (IRI), 5.0 % (radar peak), 20.5 % (TOPIST peak), 30.8 % (layered retrieval peak).
  The retrieved peaks make the MUF **worse** than IRI.  This agrees with SCI-01 not being verified on ISIS data (hmF2 46.6 km, `docs/error-budget.md`).
* Correlation of bottomside and topside half thickness in the radar profiles: Pearson 0.20, Spearman 0.23 (n = 28, p = 0.24), not significant; IRI's own
  0.27 and 0.40 are a model property.  hmF2 against the bottomside half thickness: Pearson 0.63, Spearman 0.40 (p = 0.03).  So the data do not support
  predicting the bottomside shape from the topside shape; they weakly support its tie to the peak height.

## Results (the errors of the simulated sounder)

Study `topside_bottomside_link_sim`.  The updates of the simulated study are repeated with the peak errors of our own instrument in simulation: the paired
(foF2, hmF2) error of each in-band scene of the 10 m antenna at 500 km and at 700 km in `wp7_p3_sweep_defaults2` (the tracker defaults of the M4 freeze), drawn
three times for each of the 1536 truths.  foF2 error is `sqrt(1 + nmf2_error_fractional) - 1`, hmF2 error is `hmf2_error_m`; the pairs are kept together because
they are strongly anticorrelated (-0.89 at 500 km, -0.95 at 700 km).  Simulated, not ISIS data.

| | 500 km | 700 km |
|---|---|---|
| peak delivered | 100 % of scenes | 100 % of scenes |
| foF2 error, rms (median absolute) | 6.8 % (0.5 %) | 17.1 % (0.8 %) |
| hmF2 error, rms (median absolute) | 26.4 km (3.8 km) | 61.3 km (7.8 km) |
| with the reported hmF2 sigma at most 20 km (share of scenes) | 41 %: 4.1 % and 15.0 km | 33 %: 6.6 % and 24.9 km |

RMS error at 2000 km (reference: MUF 12.0 %, skip 307 km, registration 234 km, pointing 207 km):

| update | MUF % | skip km | registration km | pointing km |
|---|---|---|---|---|
| 500 km sounder | 18.8 | 223 | 197 | 208 |
| 500 km, sigma gate 20 km | 11.8 | 259 | 210 | 188 |
| 700 km sounder | 20.1 | 343 | 242 | 236 |
| 700 km, sigma gate 20 km | 12.0 | 262 | 212 | 197 |
| perfect peak | 2.3 | 61 | 124 | 117 |

The typical scene is helped (the update has a smaller MUF error than the reference for 71 % of truths at 500 km and 62 % at 700 km) but the heavy tail of
the peak errors (hmF2 errors of 100 to 300 km with foF2 errors of 25 to 80 %) makes the RMS MUF error worse than leaving the
model alone (18.8 and 20.1 % against 12.0 %).  Skip distance improves by 47 % (500 km) of the reference's squared error, registration by 29 %, at 2000 km.  At 700 km the ungated update is worse than the reference in skip (25 %) and registration (7 %: 242 km against 234 km).  Using the
update only where the instrument reports an hmF2 sigma of at most 20 km keeps MUF at the reference's level (11.8 and 12.0 %), improves skip and registration by
about 20 to 30 %, and discards 59 to 67 % of the scenes.  A 40 km gate does not remove the tail (MUF 17 %).  Figure `link_sim_vs_isis`.  This is the
simulated instrument on IRI scenes; the ISIS-2 retrievals (above) are worse, so the two cases are stated separately.

## Results (the TEC route)

Study `topside_bottomside_link_tec`.  A GNSS TEC fixes NmF2 only through the slab thickness, `tau = TEC / NmF2`.  The truths are those of the link study
(192 bases, four draws, 768 truths) with one of the three IRI topside options each, so their topside shape differs from the reference's (NeQuick) by the spread
among the options: the mean topside slab thickness is 238 km (truth) against 200 km (reference), the rms error of the reference's topside part 80 km and of
its bottomside part 13 km.  TEC is integrated from 80 to 2000 km; the plasmasphere above is not in IRI's profile and a relative TEC error stands in for it.

| scheme (10 % TEC error) | foF2 error rms | MUF at 2000 km | registration at 2000 km |
|---|---|---|---|
| IRI reference, no update | 10 % peak scatter by construction | 12.3 % | 248 km |
| TEC with the model's slab thickness | 14.1 % | 16.7 % | 221 km |
| TEC with a measured topside shape, exact | 5.3 % | 6.1 % | 132 km |
| TEC with a measured topside shape, 5 % error | 5.4 % | 6.9 % | 159 km |
| TEC with a measured topside shape, 10 % error | 6.0 % | 7.5 % | 165 km |

With an exact TEC the foF2 errors are 13.2 % (model slab) and 2.2, 2.5 and 3.7 % (measured shape at 0, 5 and 10 % error).  The measured shape beats the model slab
as long as its scale error stays below about 45 % (foF2 error against scale error: 6.6 % at 20 %, 12.1 % at 40 %, 14.5 % at 50 %, exact TEC).  Giving the
reference's hmF2 instead of the sounder's (which carries a 10 km error) raises the MUF error from 6.1 to 8.6 % (10 % TEC error) and leaves registration at the TEC-only level (221 km), so hmF2 from
the sounder is the larger part of the registration benefit.  Figure `link_tec_route`.

Limits: the measured shape is the truth's shape scaled by an error, not a retrieval, and a sounder at 500 to 900 km sees only the part of the topside below it
(the scale error of the part above is an extrapolation); the truth's topside options are the published model spread, and truths with another topside option
drive most of the 13 % model error (truths sharing the reference's option give 2.4 %); TEC error is one relative number.  Nickisch et al. (2016, Radio Science
51(3), 184 to 193) state that GNSS TEC is dominated by the topside and plasmasphere, that skywave paths stay in the lower bottomside, and that better topside
modelling might improve the assimilation, which is the route tested here.

## What the dissertation can claim

1. A topside-derived peak, if accurate, removes most of the MUF and skip error of a climatological model, and about two thirds of the registration error.
2. The topside shape (scale height, topside option) adds nothing below the peak.
3. The benefit requires a peak error smaller than the model's: about 3 % in foF2 and 15 km in hmF2 or better for registration; the MUF benefit is small by about
   10 % in foF2 (10.6 % against 12.0 %) and negative at 20 %.
   * With the errors of the simulated sounder (10 m, 500 and 700 km) the typical case is helped but the RMS MUF error is worse than the reference unless the update is used
     only where the reported hmF2 sigma is at most 20 km; the gated update improves skip and registration by 18 to 29 % of the squared error, the ungated one at 500 km by 47 % and 29 %, and at 700 km it is worse in both.
   * With the errors measured on ISIS-2 ionograms (TOPIST and layered peaks) the update hurts MUF and registration.  SCI-01 is not verified on ISIS data (hmF2 46.6 km).
   * Through a TEC, a measured topside shape cuts the foF2 error of a TEC-inferred peak from 13 % to 2 to 6 % in simulation, and the MUF error to 6 to 8 %.
4. Not claimed: a measured topside correlation with the bottomside; any result that carries the simulated accuracy over to real data.

`Whitepaper/APPLICATION_REFERENCES.md` found no paper showing a direct topside benefit to OTHR or geolocation; this study supplies a quantified, model-based
statement of the route through the peak and of its limits.

## Limits

* Ordinary mode, field-free, one hop, no tilts or horizontal gradients; checked against PHaRLAP on one profile only.
* The simulated truth is IRI-shaped (perturbed), so it understates real variation (see the radar result).  The radar truth interpolates sparse bins and is
  noisy; windows number 30.
* Not covered: satellite spatial coverage, and a TEC assimilation with real GNSS data.

## Run

```
tss study topside_bottomside_link --out results/topside_bottomside_link --strict --set topside_bottomside_link.generate=true
tss study topside_bottomside_link_isr --out results/topside_bottomside_link_isr --strict --set topside_bottomside_link_isr.generate=true
tss figure link_peak_share; tss figure link_update_dose; tss figure link_isr_check
```

The simulated-sounder study reads the two pins `topside_bottomside_link` and `wp7_p3_sweep_defaults2`; the TEC study makes its own profiles (`--set topside_bottomside_link_tec.generate=true`, about 10 minutes).  The first needs MATLAB and PHaRLAP (about 25 minutes on 8 workers); the second also reads the radar and TOPIST files named in its docstring.
