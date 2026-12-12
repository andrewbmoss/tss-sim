# Depletion crossings: the minimum (WP6 P5)

A spacecraft inside the plasma that crosses a depletion sounds down through a density that does not rise all the way
to the peak.  The inversion assumes that it does, so the heights under the crossing are wrong and nothing in the
profile says so.  WP6 Phase 5 (decision D7, option A of the WP6 plan) detects the crossing from the trace and
withholds what lies under it.  Inversion across the crossing, and the oblique echoes off the walls, are WP10.

## What is built

| Part | Where |
|---|---|
| Signatures: late trace start, flat or falling stretch, non-positive lamina | `l4_retrieval/depletion.py`, `trace_signatures` |
| Levels from the first affected sounding down withheld, `flags["depletion"]` | `screen_depletion` |
| Switch: campaign block `depletion: {enabled: true}`, **off by default** | `pipeline.py` |
| Synthetic set and scoring | study `wp6_depletion` |

A first echo more than 0.35 MHz above the plasma frequency at the spacecraft is late.  Four traced points over which
the virtual range grows by less than 10 km per MHz are flat.  Where a crossing is detected no peak is estimated.

**The synthetic set** is a vertical one-dimensional bite-out in the six Chapman profiles of `wp4_campaign`: a zonal
half width of 300 km, a depth of 1 to 3 decades, random height, offset, hmF2 and scale height, and as many level
cases.  The thresholds were set on seed 101; seed 202 is kept for the test.

## Result on the development set: the exit is not met

The exit asks for at least 90 % detection at no more than 5 % false alarms.  On the development set (180 cases, 88
of them crossings), the detector as built:

| | |
|---|---|
| Detection | 60 % (53 of 88) |
| False alarm | 4.4 % (4 of 90) |
| Detection by profile | mid day 87 and 92 %, smoke 73 %, equatorial evening 67 %, mid night 27 %, high night 20 % |
| Median height error | level 1.6 km; crossings caught 37 km before the screen; crossings missed 38 km |

These are **exploratory figures**: the thresholds were chosen on this set, the runs were not `--strict`, and they are
not to be cited.  The test set (`tss study wp6_depletion`, seed 202) **has not been run**.

What limits it:

* A missed crossing is as wrong as a caught one (38 km), so **a clean flag does not mean a smooth layer.**
* At night the trace has about five soundings, and a narrow or weak bite-out leaves no mark in it.
* The non-positive lamina never occurred in the set; it is kept as a guard.
* Looser thresholds reach about 69 % at 10 % false alarms, and no setting of these signatures comes near 90 %.
* Comparing the trace with a smooth Chapman fit reached about 80 % at 12 % false alarms.  It was not adopted: it
  leans on the truth being a Chapman layer, which the synthetic set guarantees and the ionosphere does not.
