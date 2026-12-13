# wp6_depletion

WP6 P5: detection and false alarm of the depletion screen on a synthetic set

Status: **implemented**.  Work packages: WP6.  Claims: C2.  Requirements: SCI-09.

# wp6_depletion: detecting a depletion crossing from the trace

480 cases on 12 workers, 11.8 min.  The thresholds were set on the development set; the test set is the result.

## test set

Detection 0.85 of 239 crossings that gave a profile (1 gave none); false alarm 0.021 of 239 level cases.

| Profile | crossings | detection | level | false alarm |
|---|---|---|---|---|
| mid_day_max | 40 | 0.97 | 40 | 0.00 |
| mid_day_min | 40 | 0.97 | 40 | 0.05 |
| mid_night_min | 39 | 0.44 | 39 | 0.05 |
| eq_evening_max | 40 | 0.97 | 40 | 0.03 |
| high_night | 40 | 0.78 | 40 | 0.00 |
| smoke | 40 | 0.93 | 40 | 0.00 |

Median height error (km): level 1.3; crossings caught 39.1, the levels kept 1.3; crossings missed 39.4.  Of the 2984 levels of the caught crossings, 215 are kept.

---

Run 2026-12-12T23:41:41+00:00.  Provenance is in `manifest.json` next to this file.  Rerunning `tss study wp6_depletion` from the same commit and the same configuration reproduces it.
