# wp6_depletion

WP6 P5: detection and false alarm of the depletion screen on a synthetic set

Status: **implemented**.  Work packages: WP6.  Claims: C2.  Requirements: SCI-09.

# wp6_depletion: detecting a depletion crossing from the trace

660 cases on 18 workers, 13.8 min.  The thresholds were set on the development set; the test set is the result.

## dev set

Detection 0.73 of 88 crossings that gave a profile (0 gave none); false alarm 0.111 of 90 level cases.

| Profile | crossings | detection | level | false alarm |
|---|---|---|---|---|
| mid_day_max | 15 | 1.00 | 15 | 0.13 |
| mid_day_min | 13 | 1.00 | 15 | 0.27 |
| mid_night_min | 15 | 0.33 | 15 | 0.00 |
| eq_evening_max | 15 | 0.73 | 15 | 0.07 |
| high_night | 15 | 0.33 | 15 | 0.07 |
| smoke | 15 | 1.00 | 15 | 0.13 |

Median height error (km): level 1.3; crossings caught 29.8, the levels kept 1.2; crossings missed 38.7.  Of the 1068 levels of the caught crossings, 114 are kept.

## test set

Detection 0.75 of 240 crossings that gave a profile (0 gave none); false alarm 0.125 of 240 level cases.

| Profile | crossings | detection | level | false alarm |
|---|---|---|---|---|
| mid_day_max | 40 | 1.00 | 40 | 0.03 |
| mid_day_min | 40 | 0.93 | 40 | 0.35 |
| mid_night_min | 40 | 0.50 | 40 | 0.03 |
| eq_evening_max | 40 | 0.62 | 40 | 0.03 |
| high_night | 40 | 0.55 | 40 | 0.10 |
| smoke | 40 | 0.93 | 40 | 0.23 |

Median height error (km): level 1.1; crossings caught 30.9, the levels kept 1.2; crossings missed 30.5.  Of the 3044 levels of the caught crossings, 316 are kept.

---

Run 2026-12-25T07:24:11+00:00.  Provenance is in `manifest.json` next to this file.  Rerunning `tss study wp6_depletion` from the same commit and the same configuration reproduces it.
