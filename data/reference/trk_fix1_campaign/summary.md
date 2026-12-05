# wp6_campaign

WP6 Phase 1b harness: Chapman, ISIS-1 sample and exponential cases with calibration intermediates kept

Status: **implemented**.  Work packages: WP6.  Claims: C2.  Requirements: SCI-05, SCI-07, SCI-18.

860 chain runs (0 failed) on 18 workers, 15.0 min wall, 4.45 CPU h; uncertainty switch on.

| Set | Clutter | Runs | SCI-05 median | SCI-07 km median | f0 source (onboard / lowest_trace / other) | no trace | traced samples, median | levels, median |
|---|---|---|---|---|---|---|---|---|
| chapman | on | 30 | 0.0108 | 1.37 | 30 / 0 / 0 | 0 | 16 | 16 |
| chapman | off | 30 | 0.0110 | 1.27 | 29 / 1 / 0 | 0 | 16 | 17 |
| isis1 | on | 400 | 0.0304 | 5.64 | 393 / 7 / 0 | 0 | 28 | 29 |
| isis1 | off | 400 | 0.0402 | 6.91 | 272 / 128 / 0 | 0 | 27 | 27 |

Against the wp4_m2 references (the uncertainty switch must change no score; the Chapman reference csv holds six decimals, so differences up to 5e-7 are its rounding): chapman_on: 30 runs, largest difference 0.0288; chapman_off: 30 runs, largest difference 0.0151; isis1: 800 runs, largest difference 0.148.

---

Run 2026-12-03T01:06:29+00:00.  Provenance is in `manifest.json` next to this file.  Rerunning `tss study wp6_campaign` from the same commit and the same configuration reproduces it.
