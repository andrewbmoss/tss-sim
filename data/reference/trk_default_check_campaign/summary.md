# wp6_campaign

WP6 Phase 1b harness: Chapman, ISIS-1 sample and exponential cases with calibration intermediates kept

Status: **implemented**.  Work packages: WP6.  Claims: C2.  Requirements: SCI-05, SCI-07, SCI-18.

60 chain runs (0 failed) on 18 workers, 1.3 min wall, 0.34 CPU h; uncertainty switch on.

| Set | Clutter | Runs | SCI-05 median | SCI-07 km median | f0 source (onboard / lowest_trace / other) | no trace | traced samples, median | levels, median |
|---|---|---|---|---|---|---|---|---|
| chapman | on | 10 | 0.0062 | 1.17 | 10 / 0 / 0 | 0 | 8 | 10 |
| chapman | off | 10 | 0.0236 | 3.61 | 10 / 0 / 0 | 0 | 10 | 12 |
| isis1 | on | 20 | 0.0368 | 8.94 | 20 / 0 / 0 | 0 | 33 | 34 |
| isis1 | off | 20 | 0.0387 | 6.45 | 20 / 0 / 0 | 0 | 25 | 26 |

Against the trk_m2 references (the uncertainty switch must change no score; the Chapman reference csv holds six decimals, so differences up to 5e-7 are its rounding): chapman_on: 10 runs, largest difference 4.83e-07; chapman_off: 10 runs, largest difference 4.32e-07; isis1: 40 runs, largest difference 0.

---

Run 2026-12-05T00:32:19+00:00.  Provenance is in `manifest.json` next to this file.  Rerunning `tss study wp6_campaign` from the same commit and the same configuration reproduces it.
