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

## What the dissertation can claim

1. A topside-derived peak, if accurate, removes most of the MUF and skip error of a climatological model, and about two thirds of the registration error.
2. The topside shape (scale height, topside option) adds nothing below the peak.
3. The benefit requires a peak error smaller than the model's: about 3 % in foF2 and 15 km in hmF2 or better for registration; the MUF benefit is small by about
   10 % in foF2 (10.6 % against 12.0 %) and negative at 20 %.  With the real-data errors measured so far (hmF2 46 km on ISIS-1, layered peak MUF error 31 %) the update would hurt.
4. Not claimed: a measured topside correlation with the bottomside; any result that carries the simulated accuracy over to real data.

`Whitepaper/APPLICATION_REFERENCES.md` found no paper showing a direct topside benefit to OTHR or geolocation; this study supplies a quantified, model-based
statement of the route through the peak and of its limits.

## Limits

* Ordinary mode, field-free, one hop, no tilts or horizontal gradients; checked against PHaRLAP on one profile only.
* The simulated truth is IRI-shaped (perturbed), so it understates real variation (see the radar result).  The radar truth interpolates sparse bins and is
  noisy; windows number 30.
* Not covered: TEC and assimilation as the route that carries the topside to the bottomside (an optional follow-up: topside-option spread in slab thickness
  mapped to NmF2, then through the response table), and satellite spatial coverage.

## Run

```
tss study topside_bottomside_link --out results/topside_bottomside_link --strict --set topside_bottomside_link.generate=true
tss study topside_bottomside_link_isr --out results/topside_bottomside_link_isr --strict --set topside_bottomside_link_isr.generate=true
tss figure link_peak_share; tss figure link_update_dose; tss figure link_isr_check
```

The first needs MATLAB and PHaRLAP (about 25 minutes on 8 workers); the second also reads the radar and TOPIST files named in its docstring.
