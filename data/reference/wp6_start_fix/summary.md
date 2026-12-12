# wp6_start_fix

WP6 follow-on: clutter-on movement with the start_fix preset, the resonance row jitter and both

Status: **implemented**.  Work packages: WP6.  Claims: C2.  Requirements: SCI-05, SCI-07.

Clutter-on results with the tracker's `start_fix` preset, with the clutter model's resonance `row_jitter`, and with both, against the defaults (module docstring).  Pass is at the SCI-05 or SCI-07 limit or under.

| Group | Variant | Runs | Start > 1.08 | > 1.2 | < 0.9 | SCI-05 pass | SCI-07 pass | SCI-05 median | SCI-07 median, km | SCI-05 better / worse | Fail to pass / pass to fail | Read as f_UH (closer / farther) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| isis1, all | off | 400 | 12 | 6 | 0 | 346 (86.5%) | 360 (90.0%) | 0.029 | 4.44 | 0 / 0 | 0 / 0 | 0 (0 / 0) |
| isis1, all | start_fix | 400 | 4 | 3 | 0 | 345 (86.2%) | 364 (91.0%) | 0.028 | 4.21 | 11 / 2 | 0 / 1 | 33 (17 / 6) |
| isis1, all | jitter | 400 | 11 | 6 | 0 | 343 (85.8%) | 359 (89.8%) | 0.029 | 4.40 | 10 / 12 | 1 / 4 | 0 (0 / 0) |
| isis1, all | both | 400 | 2 | 2 | 1 | 343 (85.8%) | 363 (90.8%) | 0.028 | 4.23 | 19 / 12 | 2 / 5 | 31 (16 / 7) |
| isis1, development | off | 50 | 12 | 6 | 0 | 21 (42.0%) | 23 (46.0%) | 0.258 | 26.03 | 0 / 0 | 0 / 0 | 0 (0 / 0) |
| isis1, development | start_fix | 50 | 4 | 3 | 0 | 21 (42.0%) | 28 (56.0%) | 0.209 | 10.30 | 9 / 0 | 0 / 0 | 13 (10 / 1) |
| isis1, development | jitter | 50 | 11 | 6 | 0 | 20 (40.0%) | 22 (44.0%) | 0.295 | 28.32 | 4 / 4 | 0 / 1 | 0 (0 / 0) |
| isis1, development | both | 50 | 2 | 2 | 1 | 22 (44.0%) | 27 (54.0%) | 0.213 | 12.88 | 11 / 2 | 1 / 0 | 12 (9 / 2) |
| isis1, held out | off | 350 | 0 | 0 | 0 | 325 (92.9%) | 337 (96.3%) | 0.027 | 4.14 | 0 / 0 | 0 / 0 | 0 (0 / 0) |
| isis1, held out | start_fix | 350 | 0 | 0 | 0 | 324 (92.6%) | 336 (96.0%) | 0.027 | 4.01 | 2 / 2 | 0 / 1 | 20 (7 / 5) |
| isis1, held out | jitter | 350 | 0 | 0 | 0 | 323 (92.3%) | 337 (96.3%) | 0.027 | 4.20 | 6 / 8 | 1 / 3 | 0 (0 / 0) |
| isis1, held out | both | 350 | 0 | 0 | 0 | 321 (91.7%) | 336 (96.0%) | 0.027 | 4.04 | 8 / 10 | 1 / 5 | 19 (7 / 5) |
| chapman | off | 30 | 0 | 0 | 0 | 30 (100.0%) | 30 (100.0%) | 0.011 | 1.37 | 0 / 0 | 0 / 0 | 0 (0 / 0) |
| chapman | start_fix | 30 | 0 | 0 | 0 | 30 (100.0%) | 30 (100.0%) | 0.011 | 1.37 | 0 / 0 | 0 / 0 | 0 (0 / 0) |
| chapman | jitter | 30 | 0 | 0 | 0 | 30 (100.0%) | 30 (100.0%) | 0.011 | 1.37 | 0 / 0 | 0 / 0 | 0 (0 / 0) |
| chapman | both | 30 | 0 | 0 | 0 | 30 (100.0%) | 30 (100.0%) | 0.011 | 1.37 | 0 / 0 | 0 / 0 | 0 (0 / 0) |

Rows without clutter that are the `off` rows (run times aside): start_fix: 430 of 430; jitter: 430 of 430; both: 430 of 430.

`wp6_start_fix.png`: start used over true f_N against true f_N, and SCI-05 with each switch against SCI-05 off (ISIS-1, clutter on).

---

Run 2026-12-12T00:43:05+00:00.  Provenance is in `manifest.json` next to this file.  Rerunning `tss study wp6_start_fix` from the same commit and the same configuration reproduces it.
