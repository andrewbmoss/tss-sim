# WP12 P5: the noise model at the band edge, the working bracket and what a default change would move

Written 31 December 2026.  Code: `src/tss/l2_instrument/sky_reference.py`, `src/tss/studies/wp12_band_edge_working.py`.  Pin:
`data/reference/wp12_p5_band_edge_working` (strict, from a clean tree; the commit is in its manifest).  Nothing in the
default chain changed, and no pin of WP6 or WP7 was touched.

## The status of the working bracket

The working bracket (1.1e7 to 3.3e7 K at 0.33 MHz, most likely 1.45e7 K) was the coordinator session's working choice of
30 December 2026, taken from the Wind/WAVES result so that the chain could be run on it.  **Andrew adopted it on
31 December 2026 as the band-edge sky range ("Adopt the new range and leave the default model alone").**  The L2
default model is unchanged by that decision, so no WP6 or WP7 pin moved.  Every table that carries the range also
carries the P1 bracket (1.0e7 to 4.0e7 K).  The names keep `working` so that the pin and manifests that cite them still
resolve.

## What was added

* `tss.l2_instrument.sky_reference`: named levels with provenance (`wp12_working_low/central/high`, `p1_low/high`,
  `wind_era_a_lowest/highest`, `cane_polar`, `novaco_brown`, `fm_extrapolation_low/high`), the caveats that go with the
  working levels, and `edge_k(name)` and `describe(name)`.
* `BaselineInstrument(sky_reference="wp12_working_central")`, or in a campaign
  `tiers: {l2: {name: baseline, sky_reference: wp12_working_central}}`.  It resolves to `sky_edge_k` and nothing else, so the
  curve is the one of `docs/sky-edge-level.md`.  A name together with `sky_edge_k` is an error.  `describe()` carries
  `sky_reference` only when it is set, so every existing record is unchanged.
* The Wind/WAVES result with its era-A and era-B/C caveats is carried as the named levels `wind_era_a_lowest` and
  `wind_era_a_highest` and in `CAVEATS` (era A only, before 4 August 2000; later eras are upper limits below 0.5 MHz).
* The intermittent emission of P3 stays in `tss.l2_instrument.natural_interference` as an availability (a share of
  soundings), never as a level.  The study reports it beside the level.
* Study `wp12_band_edge_working`: the band-edge result at the working bracket with the P1 rows beside it.

## The result (all at 0.33 MHz, 3 dB noise figure, from the pin)

| Length (m) | eta (dB) | margin at 1.0e7 K (P1 low) | 1.1e7 K | 1.45e7 K | 3.3e7 K | 4.0e7 K (P1 high) | verdict, working | verdict, P1 |
|---|---|---|---|---|---|---|---|---|
| 5 | -46.1 | -3.7 dB | -3.3 dB | -2.1 dB | +1.5 dB | +2.3 dB | conditional on the bracket | conditional |
| 10 | -37.6 | +4.8 dB | +5.2 dB | +6.4 dB | +10.0 dB | +10.8 dB | closed | closed |
| 20 | -29.0 | +13.4 dB | +13.8 dB | +15.0 dB | +18.5 dB | +19.4 dB | closed | closed |
| 40 | -20.4 | +22.0 dB | +22.4 dB | +23.6 dB | +27.1 dB | +28.0 dB | closed | closed |

The P1 columns reproduce `data/reference/sky_noise_bracket` (a test compares them).  A margin below 0 dB means the receive
efficiency no longer cancels from the signal-to-noise ratio; the penalty against a sky-limited receiver is then 3 dB or
more.  At the most likely level the 5 m dipole loses 4.2 dB, the 10 m dipole 0.9 dB, the 20 m dipole 0.1 dB and the 40 m
dipole 0.0 dB.

The frequency at which the 5 m dipole clears sky dominance is 0.42 MHz (sky held flat at 1.1e7 K, the P1 method) and
0.40 MHz (along the curve the chain uses), 0.39 and 0.38 MHz at 1.45e7 K, and 0.33 MHz at 3.3e7 K.  The other three
lengths clear at the band edge at every level.

### The C1 verdict at the band edge, as the evidence supports it

* **10, 20 and 40 m: closed as stated.**  The margin is positive across both brackets and across Franklin and MacLean's
  own extrapolation (2e7 to 3e7 K).
* **5 m: closed as conditional on the bracket.**  Sky-dominated operation at 0.33 MHz needs the sky above
  2.35e7 K (margin 0 dB; 1.45e7 K is 2.1 dB short).  The Wind floor puts the sky below that in era A, so the 5 m dipole has a
  receive penalty against a sky-limited receiver of 4.9 dB at 1.1e7 K, 4.2 dB at 1.45e7 K and 2.3 dB at 3.3e7 K at the band
  edge, and it clears sky dominance by 0.40 to 0.42 MHz at the low end.  The ionogram is
  still produced; what is lost is the claim that the antenna's efficiency cancels from the SNR there.
* The direction of the uncertainty matters: the margin is 10 log10 of the sky, so every halving of the sky below the working
  low end (1.1e7 K) takes 3 dB off the 5 m margin.  The Wind budget's low end is 1.1e7 K, and Hillan et al.'s calibration, the era-A day count (6 to 11 days at
  0.28 to 0.43 MHz) and the kernel choice carry that uncertainty (RESUME, WP12 P2).

## What a default change would move

The default `sky_model="franklin"` continues the Franklin and MacLean power law below 0.6 MHz and gives 4.37e7 K at
0.33 MHz.  Changing the default to a named level would lower the sky from 0.6 MHz down.  At 1.45e7 K the antenna
temperature falls by 3.3 dB (5 m) and 4.7 dB (20 m) at 0.33 MHz, by 2.5 and 3.2 dB at 0.4 MHz, by 1.3 and 1.5 dB at 0.5 MHz,
and not at all at 0.6 MHz and above.  Studies that use frequencies of 0.6 MHz and above only are unaffected.

Every chain run of the baseline instrument sweeps from 0.33 MHz, so any pin whose numbers come from sampled chain runs
could move.  The pins that name the baseline tier are: wp6 108, wp5 54, wp7 26, trk 19, wp4 19, oblique 10, wp3 5, route 4,
wp8 3, isr 2, wp2 2, and one each of aoa, field, sky, wp0 and wp9 (260 in all, including the closed-form ones, which cannot
move, and three WP12 pins).  This is an upper bound.  The sensitivity that is measured is the WP7 sky slice
(`wp7_p3_sweep`, 900 km, O1, solar minimum, sky 1e7 against 4e7 K at the band edge):

* Columns are SCI-05 threshold / goal share, SCI-07 threshold / goal share, then the height sigma without and with the
  lateral term (m).  5 m (1e7 against 4e7 K): SCI-05 0.842 / 0.800 both; SCI-07 0.789 both at threshold and 0.642 against 0.631
  at goal; sigma 5535 against 5537 m and 10046 against 10191 m.
* 20 m: SCI-05 at goal 0.768 against 0.736; SCI-07 0.916 both at threshold and 0.410 against 0.389 at goal; sigma 2515
  against 2579 m and 7933 against 8137 m.

So over a factor of four in the sky the movement is none at threshold and up to 0.03 in the goal shares, with a few percent in
sigma.  A default change from 4.37e7 K to 1.45e7 K is a smaller step than that slice, but this is an expectation from one slice
(900 km, O1, solar minimum), not a result: a default change needs the families below rerun.

Families that would have to be rerun and compared before a default change (the TV files that cite them are in brackets):

| Family | Pins | TV files that cite them |
|---|---|---|
| `wp5_*`, `wp6_*` start, coverage, campaigns, budgets, walls, route two, mc, field-model budget, peak, first lamina | about 160 | `tv_c3.tex`, `tv_instrument.tex`, `tv_architecture.tex`, `tv_glance.tex` |
| `wp7_p2_pilot`, `wp7_p3_*` | 26 | `tv_glance.tex` and the WP7 sections |
| `trk_*`, `wp4_*`, `oblique_*` | about 48 | `tv_c3.tex`, `tv_instrument.tex` |

The exact list of tables is not derivable without the reruns; each rerun gets a new folder and is compared with the pinned
one (rule 3 of `CLAUDE.md`).  **Recommendation to Andrew:** keep the default as it is until the WP7 sweep is final, run the
`sky_reference` name only in new studies, and decide the default once WP8 and the WP7 close-out are known.  The cost of
waiting is a conservative sky below 0.6 MHz in every pinned number (a higher noise, which makes the result safe).

## Where the older 1e7 and 4e7 K sky slice is still used (listed after the adoption of 31 December 2026)

Andrew adopted the range as the band-edge sky range and left the default alone.  Nothing was rerun, so these results still
carry the P1 levels (1e7 and 4e7 K at 0.33 MHz) and are listed here so that the mismatch is stated and not hidden:

| Result | Where | What it carries |
|---|---|---|
| `sky_noise_bracket` (P1) | pin `data/reference/sky_noise_bracket`; TV `tab:bandedgebracket`, `fig:bracketmargin`, `fig:glancebandedge` | the bracket of the time, kept beside the adopted range in `wp12_band_edge_working` |
| WP7 sky slice | pins `wp7_p3_sweep`, `wp7_p3_sweep_defaults`, `wp7_p3_sweep_defaults2` (cells named `_sky1e07k`, `_sky4e07k`); TV `tv_wp7.tex` paragraph "Sky level" and `tab:wp7slices` where the slice is quoted | two cells at the P1 levels; not rerun at 1.1e7 to 3.3e7 K |
| the other WP5, WP6 and WP7 tables | `sky_model="franklin"` continuation, 4.37e7 K at 0.33 MHz | the default, which is above the top of the adopted range; the two differ only below 0.6 MHz |

## Open items and where they stand

* The antenna break dates behind era A (4 August 2000, 25 September 2002) are in RESUME, WP12 P2.
* The intermittent term is an availability: SCI-28 stays TBD.  A proposal is in `docs/wp12-sci28-proposal.md`.
* P4: no-go on an absolute T_sky below 0.6 MHz; a small noise-band census is Andrew's call
  (`docs/wp12-p4-isis-feasibility.md`).
