# Oblique echoes: SCI-25 and INS-16

Andrew decided on 26 December 2026 that oblique echoes are inside the dissertation and are to be modelled and
characterized.  This page records the cases, what each phase measured, and what the numbers do not say.  The plan is
`oblique_echo_plan_2026-12-26.md` (project files and `Dissertation\Plans\`).

**Status of the numbers below:** A3, A4 and A5 are pinned (strict, clean tree, on the PC, 26 and 27 December 2026).  The
numbers to cite are `data/reference/oblique_a3_rates` (756 chain runs, seeds 31 to 37 for walls and 31 to 48 for clean cases, the
flag frozen at revision 2) and `oblique_a5`.  The two earlier 126-run pins, `oblique_a3` (seeds 21 to 23) and `oblique_a3_dev`
(seeds 11 to 13), have 18 clean and 18 contaminated cases each and disagree on the flag's detection rate (56 % against 39 %),
so they are kept as a record and not cited.  The first scratch runs of 26 December, made in a cloud container, gave different
counts on the same seeds (11 of 126 cases changed contaminated status, which a one-sample change in a count against a
threshold of three can do), so the chain's case-level calls are not reproducible across machines and only the rates are
meaningful.  The A2 is pinned in `data/reference/oblique_a2` and `oblique_a2_uniform` (strict, 27 December 2026, after the longitude-scale
correction described under A2).

## Case A: an off-vertical echo back to the same spacecraft

| Phase | Module or study | Status |
|---|---|---|
| A1 truth echoes | `tss.l1_propagation.offvertical` (`TiltedLayer`, `BubbleWall`) | Done, merged (PR 130) |
| A2 PHaRLAP fan check of A1 | study `oblique_a2`, `matlab/tss/tss_offvertical_fan.m` | Pinned, with a uniform-profile control |
| A3 profile bias and visibility | study `oblique_a3`, injector `OffVerticalInjector` | Pinned |
| A4 INS-16 flag against truth | `tss.l3_signal.offvertical_flag`, study `oblique_a3` | Pinned |
| A5 arrival angle for the SCI-25 goal | study `oblique_a5` | Pinned, closed form on pinned tables |

### A3: what a wall does to the retrieved profile

756 chain runs (6 Chapman profiles; 108 clean cases, 630 wall cases of 5 distances, 3 density ratios and 7 seeds, and 18 tilt
cases), 36.9 min on four workers.  The wall is an infinite smooth plane, so the echo strength is an upper bound.  Numbers are
from the pin `oblique_a3_rates`.

* The wall echo is visible (SNR of 10 dB or more at three or more frequencies) in all 630 wall cases.
* The tracker follows it for three or more samples in 124 of the 630 cases, 20 % (17 to 23 %, 95 % Wilson).  Those profiles are
  called contaminated.  Contamination is zero for a wall at 400 km, and 12 % to 44 % (15 to 55 of 126) for walls at 20 to 200 km.
  The share depends on the profile: 60 of the 124 are in the high-night profile.
* In a contaminated profile the matched-density height error grows by a median of 12.4 km (95 % bootstrap interval 4.6 to 14.3 km,
  n = 124), 62 km at 20 km, 47 km at 50 km, 15 km at 100 km and 0.6 km at 200 km.  Over all wall cases the median change is 0.1 km,
  so the effect is confined to the contaminated cases.  The scratch run of 26 December gave 25 km on 17 cases, which the interval
  of 4 to 57 km on that run covers.
* **By wall distance** (`oblique_a3_by_distance`, derived from the pinned cases, no run repeated; `scripts/oblique_a3_by_distance.py`).
  A1 holds up best for the near walls (A2 agreement 92 % at 20 km and 74 % at 50 km), so the walls at 20 and 50 km are the headline:
  46 of 252 contaminated, 18 % (14 to 23 %), median height-error change 54 km (bootstrap 49 to 60 km), flag detection 18 of 46,
  39 % (26 to 54 %), other near walls flagged 18 of 206, 9 % (6 to 13 %).  The pooled figures are not an upper bound on these: the share
  is the same, the pooled median error is lower (12.4 km) because 55 of the 124 contaminated profiles are walls at 200 km, where the
  change is 0.6 km and A2 finds no PHaRLAP echo for about half of the rows, and the pooled detection is higher (49 %).  33 of the 46
  near contaminated profiles are in the high-night class (79 % of its near walls), against 0 to 17 % in the other five.
* **Rescored with only the echoes that ray tracing confirms (the headline, `oblique_a3_confirmed`, `oblique_a3_confirmed_by_distance`).**
  A1 gives an echo where PHaRLAP finds none in 1803 of 5580 A2 rows (`oblique_a2_all`, 90 structures at 62 frequencies, agreement 93, 73,
  53, 29 and 18 % at 20, 50, 100, 200 and 400 km), so the 756 chain runs were repeated with the same seeds, design and frozen flag
  and one change: an A1 wall row is kept only where the PHaRLAP fan of the same structure returned at the nearest traced frequency (the
  A1 range is kept, and the 72 rows that only ray tracing finds are not added).  This drops 27 % of the wall rows (8 % at 20 km, 9 % at
  50 km, 20 % at 100 km, 35 % at 200 km, 61 % at 400 km), and the echo is visible in 509 of 630 cases.  Walls at 20 and 50 km together:
  contaminated 36 of 252, 14 % (11 to 19 %); median height-error change 47 km (bootstrap 17.5 to 57.7 km); flag detection 23 of 36,
  64 % (48 to 78 %); other near walls flagged 23 of 216, 11 % (7 to 15 %).  All distances: contaminated 42 of 630, 7 % (5 to 9 %), median
  48.2 km (23.7 to 57.7 km), detection 24 of 42, 57 % (42 to 71 %), other walls 58 of 588, 10 % (8 to 13 %), clean cases flagged 10 of 108
  (unchanged).  By distance: 20 km 15 contaminated (65 km), 50 km 21 (17.5 km), 100 km 5, 200 km 1, 400 km 0.  27 of the 36 near
  contaminated profiles are the high-night class (the others are 5 equatorial-evening and 4 mid-night minimum), so these describe
  six profile classes.  The 50 km median (17.5 km against 47 km unconfirmed) rests on 21 cases, and the 100 and 200 km rows
  have too few cases to read.  The unconfirmed rates above are the comparison.  Confirmation removes the echoes A1 invents, but it
  also compares one A1 range with a ray that leaves 8 degrees below the horizontal, so a kept row is a row where an echo exists and
  not one whose A1 range is exact.
* A tilted layer of 2, 5 and 10 degrees changes the height error by -0.5 to 0.3 km (6 cases each).  This agrees with the 1.5 %
  range change of cos(10 degrees), and it means that tilt alone is not the INS-16 problem.

### A4: the single-antenna INS-16 flag

The flag uses only the traced ordinary range and the lamination's non-positive-layer count: a jump, a falling trace and a
non-positive layer.  It is a stand-in for "range discontinuities and shape anomalies" of Rev H, and it sees only what the
tracker passes on.  Revision 1 fired on half of the clean cases of a scratch run (9 of 18), all of them the jump rule at the
steep rise of the group range as the frequency approaches the layer's critical frequency, which is the ordinary trace and not an
off-vertical echo.  Revision 2 ignores a jump among the last three traced samples.  It was made after seeing seeds 11 to 13 and is
frozen for the pin, which uses seeds it was not made from.

| Rate, `oblique_a3_rates` | Count | Share | 95 % Wilson interval |
|---|---|---|---|
| Clean cases flagged (false alarm) | 10 of 108 | 9 % | 5 to 16 % |
| Contaminated walls flagged (detection) | 61 of 124 | 49 % | 41 to 58 % |
| Other walls flagged | 50 of 506 | 10 % | 8 to 13 % |

The pooled rates hide a wide spread.  By profile (clean flagged; contaminated walls flagged; other walls flagged): mid-day maximum
0 of 18, 19 of 23, 1 of 82; mid-day minimum 2 of 18, 3 of 4, 18 of 101; mid-night minimum 0 of 18, 4 of 14, 7 of 91;
equatorial evening 1 of 18, 1 of 9, 10 of 96; high night 1 of 18, 22 of 60, 2 of 45; smoke 6 of 18, 12 of 14, 12 of 91.  By wall
distance the detection is 67 % at 20 km, 26 % at 50 km, 30 % at 100 km and 65 % at 200 km, and walls at 200 km are flagged in 42 % of
all cases although their error change is 0.6 km, so there the flag fires on structure that does not hurt the profile.  The Wilson
intervals treat cases as independent, but they share six profiles, so the intervals describe these six profiles and not
ionospheres in general.

What this shows: with one antenna and a trace-only flag, about half of the contaminated profiles are caught at a false-alarm
rate of about one in ten on clean profiles and on walls that did not contaminate, and the detection depends strongly on the
profile.  What it does not show: the misses are contaminations where the tracker follows the wall echo smoothly, which no
trace-only rule can see.  The goal of SCI-25, discrimination by arrival angle, needs the vector receive of WP11.

### A5: the arrival angle that goal needs

Tilted layers up to 10 degrees count as vertical, and a wall echo is separated from them at 3 sigma, so the allowed
error is (angle - 10 degrees) / 3.  Cramer-Rao bounds at 30 dB for one sweep are from the pinned
`aoa_options_credit` tables, and the calibration rms of each antenna option is added in quadrature.

| Echo angle (deg) | sigma allowed (deg) | V6 SNR (dB) | V3E SNR (dB) | V3H SNR (dB) | WW SNR (dB) |
|---|---|---|---|---|---|
| 15 | 1.7 | 31 | 40, calibration alone exceeds it | 40, calibration alone exceeds it | 40, calibration alone exceeds it |
| 30 | 6.7 | 19 | 28, calibration alone exceeds it | 28 (31 with calibration) | 28 (31 with calibration) |
| 45 | 11.7 | 14 | 23 (34 with calibration) | 23 (24 with calibration) | 23 (24 with calibration) |
| 90 | 26.7 | 7 | 16 (17 with calibration) | 16 (16 with calibration) | 16 (16 with calibration) |

Only the V6 option separates a wall echo at 15 to 30 degrees at a plausible SNR.  This is a closed form on the pinned
tables and does not model a receive chain.

### A2: PHaRLAP fan check of the A1 wall echo

`oblique_a2_all` (d7b72fe, 3.7 min) repeats the fan for every A3 wall structure (six profiles, walls to 400 km, 62 frequencies,
agreement 62 % over 5580 rows, 1803 only in A1 and 72 only in PHaRLAP) and feeds the rescore of A3 below.

Pins `oblique_a2` (commit c3071cf, 40.9 s on the PC) and `oblique_a2_uniform` (a0cb4f1, 45.7 s), both strict from a clean
tree at 7728690.  A vertical wall in a Chapman profile at 500 km (profiles mid_day_max, mid_night_min, high_night), wall
distance 20, 50, 100 and 200 km, density ratio 3, 10 and 100, scale length 10 km, no field, O mode.  Per structure 26
frequencies run from 0.9 times the inner plasma frequency across the echo band to 1.05 times sqrt(ratio) times it.  A fan of
launch elevations from -30 to 10 degrees in 0.2 degree steps is homed by bisection on the signed height miss where the ray
crosses the spacecraft's longitude westward (0.05 km), and the one-way group range is compared with A1 at the V2 agreement
rule.  PHaRLAP's `raytrace_3d` costs about 0.1 ms per ray.

**The comparison is only valid after a correction, and the first pins were invalid.**  The first version of
`tss_offvertical_fan.m` converted longitude to kilometres at the ground radius (111.195 km per degree) while the wall is
defined at the spacecraft's height, so the wall sat 7.9 % too far (6871 km against 6371 km) and every PHaRLAP range was
about 8 % long.  The `oblique_a2_uniform` control (the same walls with no vertical gradient, so A1 is exact apart from the
curved Earth) exposed it: it disagreed by +8.2 % where it should agree.  The study now converts at the spacecraft radius.
The pins made before the correction (branches `claude/oblique-pins3` and `claude/oblique-pins4`) are not to be merged or
cited.  The lesson for any later ray-trace comparison is to run the uniform control first.

Result (936 structure-frequency rows per pin):

| | Echo in both | Only in A1 | Only in PHaRLAP | Neither | Agree (V2 rule) | Median signed relative difference |
|---|---|---|---|---|---|---|
| `oblique_a2` (vertical gradient) | 643 | 221 | 34 | 38 | 68 % | -0.3 % |
| `oblique_a2_uniform` (control) | 859 | 5 | 0 | 72 | 94 % | +0.3 % |

* The control agrees: the median absolute difference is 0.46 km, the 95th percentile 2.87 km and the largest 8.01 km.  A1 is
  therefore a correct model of a wall in a uniform medium, to a few tenths of a percent.
* With the vertical gradient the median range difference is small (median absolute 0.73 km, signed -0.3 %), but the 95th
  percentile is 23.9 km and the largest 46.3 km.  The median launch angle is 82.2 degrees from the nadir, so the ray leaves
  8 degrees below the horizontal and is bent up, where A1 assumes 90 degrees.
* Agreement falls with wall distance: 92 % at 20 km, 74 % at 50 km, 57 % at 100 km and 28 % at 200 km (median absolute
  difference 0.34, 0.78, 1.36 and 3.05 km).  By density ratio it is 74 %, 63 % and 70 % for 3, 10 and 100.
* The disagreement on whether an echo exists is the larger finding.  A1 has an echo and PHaRLAP none in 221 rows, mostly at
  200 km and ratio 3, and only 5 rows in the control.  The vertical gradient, which A1 neglects, is therefore what removes
  those echoes: the ray is bent away before it reaches a distant wall.  PHaRLAP has an echo that A1 lacks in 34 rows, 9 for
  each wall distance up to 100 km, whose cause is not isolated.
* A1 is therefore an upper bound on how often a wall echo appears, as stated in the plan, and the bound is loose at long
  wall distance.  The A3 and A4 results use A1 echoes, so they overstate the visibility of distant walls.  A3 already finds
  no contamination at 400 km.

Limits: no field, O mode only, a smooth vertical wall, a Chapman background.  The 3-D IRI background and the magnetic field
are not part of this check.

## Case B: oblique links between spacecraft

MIS-06 and Open Item 14 (SCI-28 was set on 31 December 2026 with the demand side left open).  Chartier (2022) counts 129 unique vertical and oblique raypaths of 273 (two vertical and one
oblique link at 91 frequencies), with no split, so the count is not an oblique count.  The folder `nisc-verify` in
`Chartier Verification` was read (27 December 2026, read only): it reproduces Fig. 2 with its own ray tracer and a Chapman
ionosphere and finds 100 (39 + 40 vertical, 21 oblique), has never run the authors' vendored MATLAB, and has no availability
over time or constellation-scale run.  The plan is `case_B_plan_2026-12-27.md` (project files and `Dissertation\Plans\`):
B1 runs the authors' scripts through PHaRLAP and IRI on the PC beside the tracer's 100, and B2 builds a closure test on the
A2 ray-trace code and runs a small constellation first.  The 128-sensor run needs Andrew's yes.  (B2 below built the closure test on
the stratified link code of WP5 instead, which is exact for a symmetric ionosphere and was checked against both tracers.)

**B1 result (27 December 2026, PC, `data/reference/chartier2022_b1`; a run of the authors' vendored script, not a tss-sim study
and not `--strict`).**  `runners\run_fig02.m` with PHaRLAP 4.7.4, IRI-2020, R12 = 100, 21 September 2019 0 UT, the authors' 91
frequencies from 2 to 20 MHz, in 68.6 s (25 s for the IRI grid, 35 s for homing).  Edits to the script are in `run_fig02_b1.diff`:
an unused YAML configuration call that MATLAB R2026a rejects, the output folder, timing and a per-attempt record, and the loop
`s2 = s1:N` changed to `1:N` so that the reverse oblique link 2 to 1 is traced as `twosat_synth.m` does.

| Link | Closed of 91 | Frequency range (MHz) |
|---|---|---|
| Sat 1 vertical | 36 | 2.0 to 9.0 |
| Sat 1 to Sat 2 oblique | 28 | 5.0 to 10.4 |
| Sat 2 vertical | 34 | 2.0 to 8.8 |
| Sat 2 to Sat 1 oblique (reverse) | 28 | 5.0 to 10.4 |

The three links of the paper's plot close 98 of 273 (36 %), and all four 126 of 364 (35 %), against the paper's 129.  The
nisc-verify tracer with a Chapman ionosphere finds 39, 21 and 40 (100).  PHaRLAP with IRI-2020 has a foF2 about 1 MHz lower
(9.08 MHz at 80 W, 8.82 MHz at 70 W, against 10.2 and 10.6 MHz for the Chapman profile), closes the vertical links down to
2.0 MHz, and starts the oblique link at 5.0 MHz where the Chapman run starts at 7.8 MHz.  The 5.0 MHz start agrees with the
paper's statement that no oblique path exists below 5 MHz.  The reverse link closes at the same frequencies and with ranges
within 1 km of the forward link.  The count of 129 is closest to the four-link total (2 %), so it plausibly counts the homed
entries of `twosat_synth.m`, which traces both directions, but the IRI version differs from the authors' (they ran IRI-2016) and
this is consistent with that reading and no stronger.  One closed vertical entry at 2.0 MHz has a reflection height of 884 km,
an echo from just above the plasma frequency at the spacecraft, which the script counts as closed.

### B2: the closure test, and what a constellation can link (27 December 2026)

`tss.l1_propagation.oblique_links` and the study `oblique_b2` (pin `data/reference/oblique_b2`, strict, 43 s, manifest commit
1ac289b, no randomness; IRI profiles in `data/reference/oblique_b2_iri_profiles`).  Two spacecraft at one radius in a spherically
stratified ionosphere are joined by a reflected ray at a frequency only when their central angle lies on the reflected branch of
that frequency (`link_table._branch`).  The branch depends on the profile, the radius and the frequency and not on the pair, so
one table per frequency serves every pair of a constellation, and the flat-mirror prefilter and the homing search of a ray
tracer are not needed.  It does not hold for a horizontal gradient, the field, a wall or pairs at different radii.

**Check on Chartier Fig. 2** (two spacecraft at 890 km, 26 N, 80 W and 70 W, central angle 8.99 deg, 999 km on the ground, 91
frequencies).  Closed frequencies (vertical sat 1, oblique, vertical sat 2, total on three links):

| Source | Vertical 1 | Oblique | Vertical 2 | Total, 3 links | Total, 4 links |
|---|---|---|---|---|---|
| stratified closure, Chapman | 40 (2.6 to 10.4 MHz) | 21 (7.8 to 11.8) | 40 (2.6 to 10.4) | 101 | 122 |
| nisc-verify tracer, Chapman | 39 (2.6 to 10.2) | 21 (7.8 to 11.8) | 40 (2.8 to 10.6) | 100 | n/a |
| stratified closure, IRI-2020 profiles | 36 (2.0 to 9.0) | 28 (5.0 to 10.4) | 35 (2.0 to 8.8) | 99 | 127 |
| PHaRLAP with IRI-2020 (B1) | 36 (2.0 to 9.0) | 28 (5.0 to 10.4) | 34 (2.0 to 8.8) | 98 | 126 |

On the same Chapman ionosphere the closure test reproduces the oblique link of the tracer exactly, and with three IRI profiles
(at the two spacecraft and their midpoint, from `gen_iono_grid_3d`, R12 = 100) it reproduces the oblique link of PHaRLAP, 28
frequencies from 5.0 to 10.4 MHz, so the horizontal gradient across 10 degrees of longitude does not change closure for this
geometry.  Sat 2 differs by one frequency.  This is one geometry, in the quiet ionosphere that the paper used, and not a
statement about the gradient in general.  Both four-link totals, 127 and 126, are within 2 % of the paper's 129.

**Reach** (the largest central angle that closes at any frequency of 2 to 20 MHz, uniform ionosphere of a WP4 profile class):

| Altitude | mid_day_max | mid_day_min | mid_night_min | eq_evening_max | high_night |
|---|---|---|---|---|---|
| 500 km | 290 km | 513 km | 210 km | 101 km | 291 km |
| 900 km | 1752 km | 3259 km | 1393 km | 909 km | 2086 km |
| 1400 km | 3775 km | 5163 km | 3913 km | 2801 km | 4782 km |

Oblique links need spacecraft well above the F peak.  At 500 km the reach is 100 to 500 km, shorter than the nearest-neighbour
distance of any constellation here, so none close.

**Constellations** (Walker delta, 80 deg, 8 snapshots over one orbit, a uniform ionosphere of each class; mean over the
snapshots):

| Constellation | Pairs with a link | Spacecraft with a partner | (Pair, frequency) closed |
|---|---|---|---|
| 12 on 3 planes, 500 km | 0 % | 0 % | 0 % |
| 36 on 6 planes, 500 km | 0 % | 0 to 6 % | 0 % |
| 12 on 3 planes, 900 km | 0 to 2 % | 0 to 17 % | 0 % |
| 36 on 6 planes, 900 km | 0 to 5 % | 11 to 92 % | 0 to 1 % |
| 12 on 3 planes, 1400 km | 2 to 9 % | 17 to 58 % | 0 to 3 % |
| 36 on 6 planes, 1400 km | 4 to 14 % | 92 to 100 % | 0 to 5 % |

The ranges are over the five profile classes, and `summary.md` has each class.  The shares of pairs are small because most
pairs of a global constellation are thousands of kilometres apart; the useful measure is the share of spacecraft with at least
one partner.  At 1400 km with 36 spacecraft every class gives every spacecraft a partner except the equatorial-evening class (92 %),
with 1.4 to 4.8 partners each.  A spherically symmetric ionosphere that is the same everywhere is not a day-night
constellation, so a class says what a constellation sees if the whole of it were in that ionosphere.  The pair evaluation of a
128-spacecraft snapshot over the whole scan took 0.01 s, and the closure table 4 to 5 s per profile and altitude.

**The 128-sensor run** (`data/reference/oblique_b2_128`, strict, 43 s, manifest commit 3612a2e; coordinator's call, 27 December 2026):
128 spacecraft on 8 planes at 80 degrees, 8 snapshots, the median nearest neighbour 996 km (9 degrees).  The pair evaluation of a
snapshot is not measurable (0.00 s) and the closure tables are 4 s per profile and altitude.  Share of spacecraft with at least
one partner in the scan, then partners per spacecraft, by profile class (mid_day_max, mid_day_min, mid_night_min,
eq_evening_max, high_night):

| Altitude | Spacecraft with a partner | Partners per spacecraft | Pairs with a link |
|---|---|---|---|
| 500 km | 6, 6, 0, 0, 6 % | 0.1, 0.1, 0, 0, 0.1 | 0 % |
| 900 km | 97, 100, 75, 34, 97 % | 2.1, 8.8, 1.1, 0.3, 2.4 | 0 to 7 % |
| 1400 km | 100 % in all five | 12.1, 22.9, 12.0, 7.5, 17.3 | 6 to 18 % |

At 500 km almost nothing links.  At 900 km it depends strongly on the ionosphere and at 1400 km every spacecraft of the pattern
has a partner in every class.  Each class is one uniform ionosphere, which is a bound on neither extreme.

**Where the link results are recorded (Andrew, 27 December 2026).**  The link results are recorded under MIS-06, the
inter-satellite geometry goal, and not under SCI-28.  SCI-28 asks for a fraction of ionograms that deliver a valid profile in
the natural interference, by band segment and region, and its value is TBD under Open Item 14.  Open Item 14 needs a demand
side, how many valid profiles and oblique paths the constellation science needs, and a supply side, how often interference
spoils a scan.  B2 gives only geometry for the demand side: the share of spacecraft that can have an oblique partner at all,
with no noise or interference in it, which is the tables above.  A threshold such as "at least 90 % of spacecraft have a
closed oblique link in a scan" was proposed on 27 December and is withdrawn, because it measures link geometry and not the
availability that SCI-28 states.  SCI-28 was set on 31 December 2026 with the demand side left open.
