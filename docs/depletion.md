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

## Result on the unseen set: the exit is not met

The exit asks for at least 90 % detection at no more than 5 % false alarms.  `data/reference/wp6_depletion`, strict at
4e457e5, 12 December 2026; figure `tss figure wp6_depletion`.  The test set (seed 202, 480 cases, 240 of them
crossings) was run once, with the detector as it stood; nothing was tuned before or after.

| | Test set (the result) | Development set (thresholds chosen on it) |
|---|---|---|
| Detection | **70 %** (167 of 240; 95 % interval 64 to 75 %) | 60 % (53 of 88) |
| False alarm | **7.5 %** (18 of 240; 5 to 11 %) | 4.4 % (4 of 90) |

| Local time (profiles) | Detection | False alarm | Median error: caught / missed / level (km) |
|---|---|---|---|
| Day (`mid_day_max`, `mid_day_min`, `smoke`) | 91 % (109 of 120) | 12.5 % (15 of 120) | 29 / 16 / 1.3 |
| Evening (`eq_evening_max`) | 62 % (25 of 40) | 2.5 % (1 of 40) | 42 / 51 / 1.0 |
| Night (`mid_night_min`, `high_night`) | 41 % (33 of 80) | 2.5 % (2 of 80) | 62 / 42 / 2.1 |

`smoke` is the Chapman default at noon, not a named ionosphere; without it day detection is 89 % (71 of 80) and the
false alarm 10 % (8 of 80).

* **Median height error**, all crossings: caught 40 km before the screen and 1.1 km on the levels kept; missed
  43 km; level layers 1.4 km.
* **The screen keeps little.**  Of the 2,573 levels of the caught crossings, 229 (9 %) are kept.
* **A clean flag does not mean a smooth layer**: a missed crossing is as wrong as a caught one.
* At night the trace has about eight soundings, and a narrow or weak bite-out leaves no mark in it.
* The non-positive lamina never fired in either set; it is kept as a guard.  Of the 18 false alarms, 15 are flat
  stretches and 3 late starts.
* The development set is small and came out lower in both rates than the test set, so a few points of either are
  within what another seed would give.

From the development set, not rerun: looser thresholds reach about 69 % at 10 % false alarms.  Comparing the trace
with a smooth Chapman fit reached about 80 % at 12 %, and was not adopted: it leans on the truth being a Chapman
layer, which the synthetic set guarantees and the ionosphere does not.
