# chartier_fig2_vertical

the two vertical ionograms of Chartier et al. (2022) Fig. 2 through the PHaRLAP tier, against nisc-verify

Status: **implemented**.  Work packages: WP8.  Claims: C1.  Requirements: INS-01a, INS-01b.

3 of 8 items reproduced.  Vertical case only; the oblique and constellation parts of the paper are not simulated.  The paper's values are readings by eye of Fig. 2.

| item | outcome | detail |
|---|---|---|
| sat1 vertical trace against the nisc tracer | reproduced | 39 of 39 rows agree; 0 disagree on whether there is an echo; largest half-range difference 1.31 km |
| sat1: virtual range near 4 MHz | differs, cause not isolated | paper 900 to 1000 km, tss 758 km |
| sat1: virtual range near 6 MHz | reproduced | paper 1200 to 1300 km, tss 1119 km |
| sat1: frequency at which the trace reaches 1800 km | differs, cause not isolated | paper 9.0 MHz, tss 9.78 MHz, nisc 9.78 MHz |
| sat2 vertical trace against the nisc tracer | reproduced | 40 of 40 rows agree; 0 disagree on whether there is an echo; largest half-range difference 28.77 km |
| sat2: virtual range near 4 MHz | differs, cause not isolated | paper 900 to 1000 km, tss 720 km |
| sat2: virtual range near 6 MHz | differs, cause not isolated | paper 1200 to 1300 km, tss 1083 km |
| sat2: frequency at which the trace reaches 1800 km | differs, cause not isolated | paper 9.0 MHz, tss 10.17 MHz, nisc 10.18 MHz |

---

Run 2026-12-26T19:59:37+00:00.  Provenance is in `manifest.json` next to this file.  Rerunning `tss study chartier_fig2_vertical` from the same commit and the same configuration reproduces it.
