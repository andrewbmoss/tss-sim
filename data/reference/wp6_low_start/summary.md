# wp6_low_start

WP6 follow-on tracker step 3: the low_start preset off and on, late runs, controls and Chapman

Status: **implemented**.  Work packages: WP6.  Claims: C2.  Requirements: SCI-05, SCI-07.

The tracker's `low_start` preset off and on, on the late-start runs of `wp6_late_start`, their controls and the Chapman profiles (module docstring).  `f1/f0` is on the true f_N at the spacecraft, the flag on the value used.

| Set | Preset | Runs | f1/f0 >= 1.2 | Flagged | SCI-05 fail | SCI-07 fail | SCI-05 median | SCI-07 median, km | Coverage gap, km | O completeness | O samples | Wrong |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| exposed, clutter off | off | 23 | 11 | 1 | 19 | 17 | 0.579 | 94.7 | 53.4 | 0.36 | 532 | 21.2% |
| exposed, clutter off | on | 23 | 10 | 0 | 18 | 16 | 0.475 | 77.3 | 53.4 | 0.37 | 571 | 21.9% |
| exposed, clutter on | off | 23 | 23 | 14 | 22 | 22 | 0.618 | 97.3 | 59.5 | 0.28 | 471 | 32.5% |
| exposed, clutter on | on | 23 | 17 | 10 | 17 | 17 | 0.386 | 70.6 | 45.8 | 0.32 | 555 | 31.9% |
| control, clutter off | off | 23 | 2 | 0 | 7 | 5 | 0.076 | 8.8 | 15.5 | 0.54 | 666 | 13.4% |
| control, clutter off | on | 23 | 2 | 0 | 6 | 5 | 0.075 | 6.0 | 14.7 | 0.55 | 694 | 14.4% |
| control, clutter on | off | 23 | 0 | 0 | 5 | 3 | 0.040 | 5.6 | 23.9 | 0.49 | 668 | 16.9% |
| control, clutter on | on | 23 | 0 | 0 | 3 | 3 | 0.038 | 5.1 | 15.7 | 0.49 | 699 | 18.5% |
| chapman, clutter off | off | 30 | 0 | 0 | 0 | 0 | 0.016 | 1.8 | 22.3 | 1.00 | 555 | 4.7% |
| chapman, clutter off | on | 30 | 0 | 0 | 0 | 0 | 0.016 | 1.8 | 22.3 | 1.00 | 555 | 4.7% |
| chapman, clutter on | off | 30 | 0 | 0 | 0 | 0 | 0.011 | 1.4 | 6.7 | 0.79 | 489 | 8.2% |
| chapman, clutter on | on | 30 | 0 | 0 | 0 | 0 | 0.011 | 1.4 | 6.7 | 0.79 | 491 | 8.6% |

SCI-05 moved by more than 0.02: better in 31 runs, worse in 1; fail to pass 9, pass to fail 0.
Preset-off SCI-05 against the pinned `trk_both_campaign/wp6_campaign_runs.csv`: the same in 152 of 152 runs.

`wp6_low_start.png`: the three late-start runs (clutter on) that gain most correct samples with the preset, and the run that loses most (last panel).

No run failed.

---

Run 2026-12-11T06:57:01+00:00.  Provenance is in `manifest.json` next to this file.  Rerunning `tss study wp6_low_start` from the same commit and the same configuration reproduces it.
