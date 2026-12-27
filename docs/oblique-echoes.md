# Oblique echoes: SCI-25 and INS-16

Andrew decided on 26 December 2026 that oblique echoes are inside the dissertation and are to be modelled and
characterized.  This page records the cases, what each phase measured, and what the numbers do not say.  The plan is
`oblique_echo_plan_2026-12-26.md` (project files and `Dissertation\Plans\`).

**Status of the numbers below:** A3, A4 and A5 are pinned (strict, clean tree, on the PC, 27 December 2026):
`data/reference/oblique_a5`, `oblique_a3` (test seeds 21 to 23) and `oblique_a3_dev` (development seeds 11 to 13).  The
first scratch runs of 26 December, made in a cloud container, gave slightly different counts on the same seeds (for
example 17 contaminated walls where the pin has 18), so the pins, not the scratch figures, are the ones to cite.  The
A2 smoke result is not pinned.  The Technical Volume section waits for the A2 study.

## Case A: an off-vertical echo back to the same spacecraft

| Phase | Module or study | Status |
|---|---|---|
| A1 truth echoes | `tss.l1_propagation.offvertical` (`TiltedLayer`, `BubbleWall`) | Done, merged (PR 130) |
| A2 PHaRLAP fan check of A1 | not yet a study | Smoke run only (below) |
| A3 profile bias and visibility | study `oblique_a3`, injector `OffVerticalInjector` | Pinned |
| A4 INS-16 flag against truth | `tss.l3_signal.offvertical_flag`, study `oblique_a3` | Pinned |
| A5 arrival angle for the SCI-25 goal | study `oblique_a5` | Pinned, closed form on pinned tables |

### A3: what a wall does to the retrieved profile

126 chain runs per seed set (6 Chapman profiles, a clean control, 5 wall distances, 3 density ratios, 3 tilts), about 6 min
on the PC.  The wall is an infinite smooth plane, so the echo strength is an upper bound.  Numbers are from the pin
`oblique_a3` (seeds 21 to 23); the development seeds `oblique_a3_dev` agree in kind.

* The wall echo is visible (SNR of 10 dB or more at three or more frequencies) in all 90 wall cases.
* The tracker follows it for three or more samples in 18 of the 90 cases (20 %) on both seed sets.  Those profiles are
  called contaminated.  Contamination is zero for a wall at 400 km, and is largest for walls at 50 to 200 km.
* In a contaminated profile the matched-density height error grows by a median of 12.9 km on the test seeds (8.5 km on
  the development seeds), up to 66 km for a wall at 20 km and 52 km at 50 km.  Over all wall cases the median change is 0.1 km, so
  the effect is confined to the contaminated cases.
* A tilted layer of 2, 5 and 10 degrees changes the height error by 0.0 to 0.8 km.  This agrees with the 1.5 % range
  change of cos(10 degrees), and it means that tilt alone is not the INS-16 problem.

### A4: the single-antenna INS-16 flag

The flag uses only the traced ordinary range and the lamination's non-positive-layer count: a jump, a falling trace and a
non-positive layer.  It is a stand-in for "range discontinuities and shape anomalies" of Rev H, and it sees only what the
tracker passes on.

| Pin (flag revision, seeds) | Clean control, flagged | Contaminated walls, flagged | Other walls, flagged |
|---|---|---|---|
| `oblique_a3`, revision 2, test seeds 21 to 23 | 2 of 18 (11 %) | 10 of 18 (56 %) | 7 of 72 (10 %) |
| `oblique_a3_dev`, revision 2, development seeds 11 to 13 | 4 of 18 (22 %) | 7 of 18 (39 %) | 7 of 72 (10 %) |
| Scratch run, revision 1, seeds 11 to 13 (not pinned) | 9 of 18 (50 %) | 12 of 18 (67 %) | 25 of 72 (35 %) |

Revision 1 (rules fixed before the run) fired on half of the clean cases in the scratch run.  All of them were the jump
rule, at the steep rise of the group range as the frequency approaches the layer's critical frequency, which is the
ordinary trace and not an off-vertical echo.  Revision 2 ignores a jump among the last three traced samples.  It was made
after seeing the revision-1 control cases, so the cited run is on seeds it was not made from (21 to 23, same six
profiles; the false-alarm rate on other profiles is not known).  The shares rest on 18 clean cases and 2 to 8
contaminated cases per wall distance, so the difference between the two seed sets (56 % against 39 % detected) is about
what the sample size allows.  The pinned summaries still say "rules fixed before the run", which is true of revision 1
only.

What this shows: with one antenna and a trace-only flag, between 40 and 55 % of the contaminated profiles are caught at a
false-alarm rate of 10 to 20 % on clean profiles and about 10 % on walls that did not contaminate.  What it does not
show: the misses are contaminations where the tracker follows the wall echo smoothly, which no trace-only rule can see.
The goal of SCI-25, discrimination by arrival angle, needs the vector receive of WP11.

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

### A2: PHaRLAP fan check, smoke result (26 December 2026, PC, MATLAB scratch only)

A vertical wall at 50 km, density ratio 10, scale length 10 km, no field, O mode, spacecraft at 500 km.  `raytrace_3d`
costs about 0.1 ms per ray.  At 1.5, 2.0 and 2.5 times the local plasma frequency a ray launched 8 to 9 degrees below
the horizontal returns to 500 km, with a one-way group range of 57, 64 and 73 km.  Rays are bent upward by the vertical
gradient, which the A1 model neglects.  At 1.2 and 3.0 times, no ray returns, which are the edges of the echo band.
The full study (grid build, homing, comparison with A1 at the V2 agreement rule) is still to do.

## Case B: oblique links between spacecraft

MIS-06, SCI-28 and Open Item 14 (Chartier 2022, 129 of 273 raypaths).  Not started.  Before it starts, the
`nisc-verify` folder in `Chartier Verification` is to be read to see what it already covers.
