# wp6_depletion

WP6 P5: detection and false alarm of the depletion screen on a synthetic set

Status: **implemented**.  Work packages: WP6.  Claims: C2.  Requirements: SCI-09.

# wp6_depletion: detecting a depletion crossing from the trace

480 cases on 18 workers, 12.0 min.  The thresholds were set on the development set; the test set is the result.

## test set

Detection 0.87 of 237 crossings that gave a profile (1 gave none); false alarm 0.029 of 240 level cases.

| Profile | crossings | detection | level | false alarm |
|---|---|---|---|---|
| mid_day_max | 40 | 1.00 | 40 | 0.03 |
| mid_day_min | 38 | 1.00 | 40 | 0.10 |
| mid_night_min | 39 | 0.56 | 40 | 0.03 |
| eq_evening_max | 40 | 0.95 | 40 | 0.00 |
| high_night | 40 | 0.78 | 40 | 0.03 |
| smoke | 40 | 0.95 | 40 | 0.00 |

Median height error (km): level 1.2; crossings caught 32.3, the levels kept 1.3; crossings missed 5.8.  Of the 3361 levels of the caught crossings, 225 are kept.

---

Run 2026-12-25T07:36:16+00:00.  Provenance is in `manifest.json` next to this file.  Rerunning `tss study wp6_depletion` from the same commit and the same configuration reproduces it.
