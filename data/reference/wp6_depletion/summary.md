# wp6_depletion

WP6 P5: detection and false alarm of the depletion screen on a synthetic set

Status: **implemented**.  Work packages: WP6.  Claims: C2.  Requirements: SCI-09.

# wp6_depletion: detecting a depletion crossing from the trace

660 cases on 18 workers, 14.4 min.  The thresholds were set on the development set; the test set is the result.

## dev set

Detection 0.60 of 88 crossings that gave a profile (0 gave none); false alarm 0.044 of 90 level cases.

| Profile | crossings | detection | level | false alarm |
|---|---|---|---|---|
| mid_day_max | 15 | 0.87 | 15 | 0.00 |
| mid_day_min | 13 | 0.92 | 15 | 0.07 |
| mid_night_min | 15 | 0.27 | 15 | 0.00 |
| eq_evening_max | 15 | 0.67 | 15 | 0.07 |
| high_night | 15 | 0.20 | 15 | 0.00 |
| smoke | 15 | 0.73 | 15 | 0.13 |

Median height error (km): level 1.6; crossings caught 36.3, the levels kept 1.4; crossings missed 38.8.  Of the 822 levels of the caught crossings, 54 are kept.

## test set

Detection 0.70 of 240 crossings that gave a profile (0 gave none); false alarm 0.075 of 240 level cases.

| Profile | crossings | detection | level | false alarm |
|---|---|---|---|---|
| mid_day_max | 40 | 0.95 | 40 | 0.00 |
| mid_day_min | 40 | 0.82 | 40 | 0.20 |
| mid_night_min | 40 | 0.50 | 40 | 0.05 |
| eq_evening_max | 40 | 0.62 | 40 | 0.03 |
| high_night | 40 | 0.33 | 40 | 0.00 |
| smoke | 40 | 0.95 | 40 | 0.17 |

Median height error (km): level 1.4; crossings caught 39.5, the levels kept 1.1; crossings missed 42.9.  Of the 2573 levels of the caught crossings, 229 are kept.

---

Run 2026-12-12T21:17:37+00:00.  Provenance is in `manifest.json` next to this file.  Rerunning `tss study wp6_depletion` from the same commit and the same configuration reproduces it.
