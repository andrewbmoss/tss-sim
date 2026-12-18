# wp6_campaign

WP6 Phase 1b harness: Chapman, ISIS-1 sample and exponential cases with calibration intermediates kept

Status: **implemented**.  Work packages: WP6.  Claims: C2.  Requirements: SCI-05, SCI-07, SCI-18.

860 chain runs (0 failed) on 18 workers, 14.7 min wall, 4.34 CPU h; uncertainty switch on.

| Set | Clutter | Runs | SCI-05 median | SCI-07 km median | f0 source (onboard / lowest_trace / other) | no trace | traced samples, median | levels, median |
|---|---|---|---|---|---|---|---|---|
| chapman | on | 30 | 0.0096 | 1.35 | 30 / 0 / 0 | 0 | 15 | 16 |
| chapman | off | 30 | 0.0074 | 1.26 | 30 / 0 / 0 | 0 | 17 | 18 |
| isis1 | on | 400 | 0.0292 | 5.08 | 400 / 0 / 0 | 0 | 30 | 31 |
| isis1 | off | 400 | 0.0303 | 4.87 | 400 / 0 / 0 | 0 | 29 | 30 |

Against the wp5_rebaseline_m2 references (the uncertainty switch must change no score; the Chapman reference csv holds six decimals, so differences up to 5e-7 are its rounding): chapman_on: 30 runs, largest difference 4.39e-07; chapman_off: 30 runs, largest difference 4.74e-07.

---

Run 2026-12-17T05:24:56+00:00.  Provenance is in `manifest.json` next to this file.  Rerunning `tss study wp6_campaign` from the same commit and the same configuration reproduces it.
