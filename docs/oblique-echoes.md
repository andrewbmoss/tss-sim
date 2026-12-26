# Oblique echoes: SCI-25 and INS-16

Andrew decided on 26 December 2026 that oblique echoes are inside the dissertation and are to be modelled and
characterized.  This page records the cases, what each phase measured, and what the numbers do not say.  The plan is
`oblique_echo_plan_2026-12-26.md` (project files and `Dissertation\Plans\`).

**Status of every number below:** exploratory.  The runs were made in a cloud scratch environment, not with `--strict` from a
clean tree, and no reference output is pinned.  None may be cited in the Technical Volume until the studies are re-run
with `--strict` on the PC (about 10 min each on four workers) and pinned.

## Case A: an off-vertical echo back to the same spacecraft

| Phase | Module or study | Status |
|---|---|---|
| A1 truth echoes | `tss.l1_propagation.offvertical` (`TiltedLayer`, `BubbleWall`) | Done, merged (PR 130) |
| A2 PHaRLAP fan check of A1 | not yet a study | Smoke run only (below) |
| A3 profile bias and visibility | study `oblique_a3`, injector `OffVerticalInjector` | Run, not pinned |
| A4 INS-16 flag against truth | `tss.l3_signal.offvertical_flag`, study `oblique_a3` | Run, not pinned |
| A5 arrival angle for the SCI-25 goal | study `oblique_a5` | Run, closed form on pinned tables |

### A3: what a wall does to the retrieved profile

126 chain runs per seed set (6 Chapman profiles, a clean control, 5 wall distances, 3 density ratios, 3 tilts), 14 s each.
The wall is an infinite smooth plane, so the echo strength is an upper bound.

* The wall echo is visible (SNR of 10 dB or more at three or more frequencies) in all 90 wall cases.
* The tracker follows it for three or more samples in 17 to 18 of the 90 cases (19 to 20 %).  Those profiles are
  called contaminated.  Contamination is zero for a wall at 400 km, and is largest for walls at 50 to 200 km.
* In a contaminated profile the matched-density height error grows by a median of 25 km (14.6 km on the first seed set,
  25.4 km on the second), up to 62 km for a wall at 20 km.  Over all wall cases the median change is 0.0 to 0.1 km, so
  the effect is confined to the contaminated cases.
* A tilted layer of 2, 5 and 10 degrees changes the height error by less than 1 km.  This agrees with the 1.5 % range
  change of cos(10 degrees), and it means that tilt alone is not the INS-16 problem.

### A4: the single-antenna INS-16 flag

The flag uses only the traced ordinary range and the lamination's non-positive-layer count: a jump, a falling trace and a
non-positive layer.  It is a stand-in for "range discontinuities and shape anomalies" of Rev H, and it sees only what the
tracker passes on.

| | Seeds | Clean control, flagged | Contaminated walls, flagged | Other walls, flagged |
|---|---|---|---|---|
| Revision 1 (rules fixed before the run) | 11, 12, 13 | 9 of 18 (50 %) | 12 of 18 (67 %) | 25 of 72 (35 %) |
| Revision 2 (cusp excluded) | 21, 22, 23 | 2 of 18 (11 %) | 11 of 17 (65 %) | 11 of 73 (15 %) |

Revision 1 fired on half of the clean cases.  All of them were the jump rule, at the steep rise of the group range as the
frequency approaches the layer's critical frequency, which is the ordinary trace and not an off-vertical echo.
Revision 2 ignores a jump among the last three traced samples.  The revision was made after seeing the revision-1
control cases, so its numbers are scored on seeds it was not made from (21 to 23).  Seeds 21 to 23 use the same six profiles.  The false-alarm
rate on other profiles is not known.

What this shows: with one antenna and a trace-only flag, about two thirds of the contaminated profiles are caught at a
false-alarm rate of about one in ten on clean profiles and 15 % on walls that did not contaminate.  What it does not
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
