# wp6_campaign

WP6 Phase 1b harness: Chapman, ISIS-1 sample and exponential cases with calibration intermediates kept

Status: **implemented**.  Work packages: WP6.  Claims: C2.  Requirements: SCI-05, SCI-07, SCI-18.

860 chain runs (0 failed) on 17 workers, 15.9 min wall, 4.44 CPU h; uncertainty switch on.

| Set | Clutter | Runs | SCI-05 median | SCI-07 km median | f0 source (onboard / lowest_trace / other) | no trace | traced samples, median | levels, median |
|---|---|---|---|---|---|---|---|---|
| chapman | on | 30 | 0.0163 | 2.65 | 30 / 0 / 0 | 0 | 16 | 16 |
| chapman | off | 30 | 0.0195 | 2.26 | 29 / 1 / 0 | 0 | 16 | 16 |
| isis1 | on | 400 | 0.0394 | 6.76 | 393 / 7 / 0 | 0 | 28 | 29 |
| isis1 | off | 400 | 0.0506 | 8.71 | 272 / 128 / 0 | 0 | 27 | 27 |

Against the wp4_m2 references (the uncertainty switch must change no score; the Chapman reference csv holds six decimals, so differences up to 5e-7 are its rounding): chapman_on: 30 runs, largest difference 4.99e-07; chapman_off: 30 runs, largest difference 4.68e-07; isis1: 800 runs, largest difference 0.

---

Run 2026-12-02T14:06:33+00:00.  Provenance is in `manifest.json` next to this file.  Rerunning `tss study wp6_campaign` from the same commit and the same configuration reproduces it.
