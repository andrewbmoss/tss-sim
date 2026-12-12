# wp6_start_unseen

WP6 follow-on: start_fix and the resonance row jitter on ISIS-1 records outside the development sample

Status: **implemented**.  Work packages: WP6.  Claims: C2.  Requirements: SCI-05, SCI-07.

200 ISIS-1 records outside the development sample, drawn by seed 20261212 from those with an archive f_N below 1.2 MHz, clutter on, in four variants (module docstring).

| Group | Variant | Runs | Start > 1.08 | > 1.2 | < 0.9 | SCI-05 pass | SCI-07 pass | SCI-05 median | SCI-07 median, km | SCI-05 better / worse | Fail to pass / pass to fail | Read as f_UH (closer / farther) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| isis1, unseen records | off | 200 | 27 | 21 | 1 | 118 (59.0%) | 146 (73.0%) | 0.080 | 8.86 | 0 / 0 | 0 / 0 | 0 (0 / 0) |
| isis1, unseen records | start_fix | 200 | 7 | 4 | 3 | 133 (66.5%) | 160 (80.0%) | 0.066 | 7.86 | 28 / 2 | 15 / 0 | 37 (23 / 11) |
| isis1, unseen records | jitter | 200 | 23 | 20 | 0 | 119 (59.5%) | 147 (73.5%) | 0.080 | 8.90 | 12 / 13 | 4 / 3 | 0 (0 / 0) |
| isis1, unseen records | both | 200 | 4 | 3 | 3 | 128 (64.0%) | 159 (79.5%) | 0.070 | 7.97 | 31 / 13 | 12 / 2 | 30 (18 / 10) |

`wp6_start_unseen.png`: start used over true f_N against true f_N, and SCI-05 with each switch against SCI-05 off.

No run failed.

---

Run 2026-12-12T00:43:03+00:00.  Provenance is in `manifest.json` next to this file.  Rerunning `tss study wp6_start_unseen` from the same commit and the same configuration reproduces it.
