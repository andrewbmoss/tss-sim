# sw03_mislabel

SW-03: the systematic density error when the X trace is read as O (mode-mislabel injection)

Status: **implemented**.  Work packages: WP8.  Claims: C2.  Requirements: SW-03, SCI-05, SCI-14.

X read as O: the density is too high, by a median of +32 % (+17 to +39 % over 12 scenes) and by up to +356 % at a level, against +0.9 % for the O trace labelled correctly.  The SCI-05 threshold is 15 %.  Noise-free synthetic scenes, no tracker.

| case | runs | median density error | range of the medians | largest error | runs over 15 % | median height error (km) |
|---|---|---|---|---|---|---|
| control | 12 | +0.9 % | +0.8 to +1.0 % | +1 % | 0 % | +1.7 |
| swap_0.1 | 60 | +0.4 % | -4.1 to +4.1 % | +17 % | 0 % | +1.1 |
| swap_0.25 | 60 | +0.4 % | -9.0 to +4.8 % | +22 % | 0 % | +1.1 |
| swap_0.5 | 60 | +0.2 % | -17.5 to +7.7 % | +24 % | 0 % | +0.8 |
| x_read_as_o | 12 | +31.9 % | +17.3 to +39.3 % | +356 % | 100 % | +47.7 |

---

Run 2026-12-31T05:08:09+00:00.  Provenance is in `manifest.json` next to this file.  Rerunning `tss study sw03_mislabel` from the same commit and the same configuration reproduces it.
