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
| A second reading of the soundings, for the screen only: `reader: second`, off by default | `l3_signal/second_reading.py`, `config/depletion/reader.json` |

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

## Why tuning does not close the gap (second round, development set only)

After the unseen-set result Andrew chose one more tuning round.  It ended early, on the development set (seed 101),
without a fresh unseen set: **no setting tried reaches the bar for one (85 % detection at 5 % false alarms).**  The
unseen result above stands.  Everything here is exploratory (settings changed in memory, nothing strict, not to be
cited), and no code changed.

The same detector, same thresholds, on different traces of the same 180 cases:

| Trace given to the detector | Detection (of 88) | False alarm (of 90) | Night detection |
|---|---|---|---|
| The tracker's, as it is | 53 (60 %) | 4 | 7 of 30 |
| True echo ranges, only at the soundings the tracker reads | 56 (64 %) | 1 | 10 of 30 |
| True echo ranges at every sounding that has an echo | 83 (94 %) | 0 | 27 of 30 |

**The limit is the trace reader, not the detector.**

* The tracker reads no value at 22 % of the soundings with an echo for a level layer and 36 % for a depleted one, and
  9 to 18 % of the values it does read are more than 10 km out.
* The echo is mostly there: more than half of the missed soundings have a return over 25 dB above the column's median
  at the true range.
* The soundings just above the plasma frequency at the spacecraft matter most, and they are often among the missed.

What was tried:

| Tried | Result |
|---|---|
| Thresholds of late start and flat stretch; extra gap, step and fall signatures | 60 % at 4.4 % false alarms stays the best |
| The tracker's rise limit relaxed (the P6a short read, `docs/route-two.md`) | 55 of 88, 6 false alarms: no real gain |
| Falls allowed in the tracker's path | worse, 18 false alarms |
| Longer gaps allowed in the path | 55 of 87, 4 false alarms: the best of the settings |
| Earlier start of the path | no change |
| Streak masking off, shadow suppression off, weak tracks kept, or all together | more soundings read, but 11 to 51 false alarms |
| A plain reader of the strongest echoes in place of the tracker | over 25 % false alarms |

Reaching the target needs a trace reader that recovers the missed soundings without admitting wrong ones.  That is L3
development of its own, not tuning.  It could be added as a second reading for the screen alone, which would leave the
inversion's trace and the pinned results as they are.

## A second reading for the screen

Andrew chose to improve the reading, for the detector alone.  `tss.l3_signal.second_reading` reads the soundings again;
the tracker, the inversion and every pinned result are as they were.  Switch it on with
`depletion: {enabled: true, reader: second}`; the default stays the trace, and the screen itself stays off.

1. Each sounding's **candidates** are the peaks of its range spectrum at least 10 dB over the column's median.
2. A **small network** (23 local clues, 12 hidden units) scores each as the O echo, against "none".  The clues are
   strength, the detector's decision, place among the other strong returns, and distance from the tracker's two traces
   and their interpolation.  The X echo lies nearer than the O echo and is often the stronger.
3. A **path** takes one candidate or none per sounding, preferring continuity, with no limit on the size of a step.
4. The signatures are the same, with a flat stretch at 25 km per MHz instead of 10.

The network is trained on seeds 103 and 104 (`scripts/fit_depletion_reader.py`); the path and thresholds were chosen
there by training on one seed and reading the other, and the flat threshold alone was then moved from 20 to 25 km per
MHz on the development seeds.

**The network is a small fitted model, trained on simulated cases of the same kind it is scored on.**  Its performance
on other ionospheres, on ray-traced echoes or on recorded ionograms has not been shown.

For the frozen tracker of 15 December 2026 the network is refitted with `--simulator rebaseline --tune-dev`: the same
training seeds, and the flat threshold taken on the development seeds by a rule written into the script before the run
(the most detection with false alarms at most 4 %).  It is then scored once, on seed 404.

### Refitted on the frozen tracker: unseen set of seed 404 (15 December 2026)

`data/reference/wp6_depletion_reader_frozen`, strict at a2d6eeb, re-baseline simulator; figure
`tss figure wp6_depletion_reader_frozen`.  On the development seeds the rule took a flat threshold of 20 km per MHz
(87.6 % detection, 3.4 % false alarms).  The reader was committed, and seed 404 (480 cases; one crossing gave no
profile) was then run once.  Intervals are 95 % (Wilson).

| Unseen set, seed 404 | Refitted second reading | Frozen tracker's trace, same cases |
|---|---|---|
| Detection | **87.3 %** (207 of 237; 83 to 91 %) | 77.6 % (184 of 237; 72 to 82 %) |
| False alarm | **2.9 %** (7 of 240; 1.4 to 5.9 %) | 12.1 % (29 of 240; 8.5 to 16.8 %) |
| Day, detection / false alarm | 98.3 % (116 of 118) / 4.2 % (5 of 120) | 95.8 % / 19.2 % |
| Evening | 95.0 % (38 of 40) / 0 % (0 of 40) | 77.5 % / 2.5 % |
| Night | 67.1 % (53 of 79; 56 to 76 %) / 2.5 % (2 of 80) | 50.6 % / 6.2 % |
| Mid-latitude night | **56.4 %** (22 of 39; 41 to 71 %) / 2.5 % (1 of 40) | 46.2 % / 2.5 % |

![Detection and false alarm by profile on the unseen set of seed 404](figures/wp6_depletion_reader_frozen.png)

* **The exit (90 % at 5 %) is not met.**  Detection is 2.7 points short, with 90 % inside its interval.  The false alarm
  rate is under 5 %, with 5 % inside its interval.
* **Mid-latitude night remains the weak case.**  `high_night` is 77.5 % (31 of 40).
* **False alarms are uneven by profile**: 4 of the 7 are in `mid_day_min` (10 % of its level cases).
* **Detections on a wrong reading**: 8 of the 207 disappear when every reading more than 20 km from the true O range is
  removed.  On true readings only, detection is 85.2 % (202 of 237) at 2.5 % false alarms.
* Against the reader of 12 December (84.5 % at 2.1 %, seed 303) the difference is within the intervals.  The sets, the
  tracker and the simulator all differ.
* **The ISIS-1 false alarm rate has not been measured.**  The plan turns the screen on unless that rate is above 5 %.
  The screen and the second reader are still off by default.

### On ISIS-1: 77 % false alarms (16 December 2026)

`data/reference/wp5_depletion_isis`, `scripts/score_depletion_isis.py`, clean tree at abc8324.  All 7,790 records,
clutter on and off, frozen tracker, re-baseline simulator.  Each record is simulated as a single N(h) with no
depletion, so every flag is a false alarm.  The screen is applied to the output of one run of the chain; with it off,
all 15,580 runs reproduce the span scores of `wp5_tracker_choice_full_relaxed060_low` exactly.  The rate and the 5 %
condition were fixed in the script before the run.  Intervals are 95 %, bootstrap over records.

| Runs with a profile | runs | Second reading | Tracker's trace |
|---|---|---|---|
| **all** | 15,576 | **77.4 %** (76.6 to 78.2) | 66.8 % (66.0 to 67.7) |
| clutter on | 7,786 | 79.0 % (78.1 to 79.9) | 71.3 % (70.3 to 72.3) |
| clutter off | 7,790 | 75.8 % (74.9 to 76.7) | 62.4 % (61.3 to 63.5) |
| day | 8,279 | 84.0 % (83.1 to 84.9) | 72.9 % (71.9 to 74.0) |
| night | 7,297 | 70.0 % (68.7 to 71.3) | 59.9 % (58.6 to 61.2) |
| low latitude | 7,523 | 80.6 % (79.6 to 81.7) | 66.7 % (65.5 to 67.9) |
| mid latitude | 5,010 | 81.5 % (80.2 to 82.7) | 73.3 % (71.9 to 74.7) |
| high latitude | 3,043 | 62.8 % (60.7 to 64.9) | 56.6 % (54.5 to 58.8) |
| high solar activity | 15,284 | 77.5 % (76.7 to 78.3) | 66.9 % (66.0 to 67.8) |
| low solar activity | 292 | 72.6 % (66.4 to 78.8) | 62.7 % (55.8 to 69.5) |
| f_N under 1.5 MHz | 4,588 | 78.8 % (77.3 to 80.3) | 68.7 % (67.1 to 70.3) |
| f_N 1.5 to 2.5 MHz | 5,138 | 77.3 % (75.8 to 78.6) | 67.3 % (65.8 to 68.8) |
| f_N 2.5 to 4 MHz | 3,590 | 78.1 % (76.5 to 79.7) | 67.2 % (65.5 to 68.9) |
| f_N 4 MHz and over | 2,260 | 73.8 % (71.7 to 75.8) | 61.4 % (59.3 to 63.5) |

![False alarms of the depletion screen on ISIS-1 by regime](figures/wp5_depletion_isis.png)

| Passing over the measured span, of 15,580 | Screen off | Second reading | Tracker's trace |
|---|---|---|---|
| SCI-05 | 14,142 | 10,548 | 11,882 |
| SCI-07 | 14,620 | 10,110 | 11,492 |
| both | **13,985** | **10,098** | 11,479 |

* **The condition for turning the screen on (5 %) is far from met, in every regime.**  It stays off.
* **The synthetic false alarm rate (2.9 %) does not carry over to measured profile shapes.**  It holds for the Chapman
  family the reader was fitted and scored on.
* Most flags are the flat-stretch signature (11,877 of the 12,057 include it).
* An exploratory check, not pinned and not to be cited: the same detector on the *true* O echo ranges of 60 of these
  records (clutter off) flags 93 %, and 88 % with the measured points interpolated by a monotone cubic instead of
  straight lines in log density.  That points to the detector's premise, a virtual range that grows steadily over a
  layer without a depletion, and away from reading errors as the cause.  It has not been studied further.

### Result on a fresh unseen set: better, and the exit is still not met

`data/reference/wp6_depletion_reader`, strict at 19caf09, 12 December 2026; figure `tss figure wp6_depletion_reader`.
Seed 303 (480 cases; one crossing gave no trace and one level case likewise, leaving 239 of each) was run once, after
the reader was committed; nothing was changed afterwards.  Intervals are 95 % (Wilson).

| Unseen set, seed 303 | Second reading | Tracker's trace, same cases |
|---|---|---|
| Detection | **84.5 %** (202 of 239; 79 to 89 %) | 71.1 % (170 of 239; 65 to 77 %) |
| False alarm | **2.1 %** (5 of 239; 1 to 5 %) | 7.1 % (17 of 239; 4 to 11 %) |
| Day, detection / false alarm | 95.8 % (115 of 120) / 1.7 % | 81.7 % / 13.3 % |
| Evening | 97.5 % (39 of 40) / 2.5 % | 77.5 % / 0 % |
| Night | **60.8 %** (48 of 79; 50 to 71 %) / 2.5 % | 51.9 % / 1.3 % |

![Detection and false alarm by profile on the unseen set of seed 303](figures/wp6_depletion_reader.png)

* **The exit (90 % at 5 %) is not met.**  The false alarm bar is; detection is 5.5 points short, and its interval does
  not reach 90 %.  It is also half a point under the 85 % asked of the development cases before this run.
* **Mid-latitude night is not improved**: `mid_night_min` 44 % (17 of 39), against 46 % on the trace.  `high_night`
  rises from 58 % to 78 %.
* **Detections on a wrong reading**: 6 of the 202 (3 %) disappear when every reading more than 20 km from the true O
  range is removed.  Counting only those, detection is 83.3 % at 1.3 % false alarms.
* **The levels kept are not all good.**  215 of 2,984 levels of the caught crossings are kept (7 %).  The median error
  of the kept levels is 1.3 km, over the 37 crossings that keep any, but in 12 of those 37 it is over 10 km.  On the
  trace screen, same cases: 16.2 km, 17 of 34.
* Median height error: caught crossings before the screen 39.1 km, missed 39.4 km, level layers 1.3 km.

### On the development cases

![One night case: the tracker reads nothing near the plasma frequency, the second reading does](figures/wp6_depletion_reading.png)

| Development cases | Second reading | Tracker's trace, same cases |
|---|---|---|
| Seed 101, the original development set | **86 %** (76 of 88), false alarm 2.2 % | 60 % (53 of 88), 4.4 % |
| Seed 102 | **90 %** (81 of 90), false alarm 2.2 % | 78 % (70 of 90), 7.8 % |
| Day, both seeds | 100 % (88 of 88), 1.1 % | 89 %, 10.0 % |
| Evening | 97 % (29 of 30), 6.7 % (2 of 30) | 73 %, 3.3 % |
| Night | **67 %** (40 of 60), 1.7 % | 38 %, 1.7 % |

Median height error of the levels kept of the caught crossings: 1.1 km (on the trace screen, same cases, 4.6 km).
4 % of those crossings' levels are kept.

**Against the unseen result**, the development numbers were high by about 4 points in detection (88 % over both
seeds against 84.5 %): the clues, the network's size and the flat threshold were chosen while looking at them.

**A fault in the simulator, met on the way.**  A sounding frequency that lands on a layer's peak gets an echo delay
without bound (18,653 s in one training case), and the instrument model sizes its record by it.  The study drops echoes
delayed more than 3,000 s; no pinned case has one.  Since 13 December 2026 the instrument model ignores such an echo
itself (`MAX_ECHO_DELAY_S` in `l2_instrument/baseline.py`, the same 3,000 s), so a study that does not drop them cannot
run out of memory.  The bound is not the record's length (4.26 s): the pinned cases carry delays up to 1,876 s, which
add nothing to the record and still size its impairment draw, and a tighter bound would change their noise.
