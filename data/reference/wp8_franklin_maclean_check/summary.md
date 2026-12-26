# franklin_maclean_check

the sky-noise model against the values Franklin and MacLean (1969) state

Status: **implemented**.  Work packages: WP8.  Claims: C1.  Requirements: INS-01a, INS-10, INS-14.

3 of 5 items reproduced; 1 of 3 that do not depend on how the model was built.  The two measured end points agree by construction.  The paper has no noise against frequency table or curve, so there is nothing else to compare above 0.6 MHz.

| item | f (MHz) | paper (K) | model (K) | difference (dB) | tolerance (dB) | outcome |
|---|---|---|---|---|---|---|
| end point, 0.6 MHz | 0.6 | 2e+07 | 2e+07 | +0.0 | 2.0 | reproduced |
| end point, 12 MHz | 12 | 4e+05 | 4e+05 | +0.0 | 2.0 | reproduced |
| Table I, 2 MHz | 2 | 9.17e+06 | 4.15e+06 | -3.4 | 2.5 | differs |
| extrapolation, 0.33 MHz | 0.33 | 2e+07 to 3e+07 | 4.37e+07 | +1.6 | 2.0 | reproduced |
| extrapolation, 0.1 MHz | 0.1 | 2e+07 to 3e+07 | 2.08e+08 | +8.4 | 2.0 | differs |

---

Run 2026-12-26T19:37:39+00:00.  Provenance is in `manifest.json` next to this file.  Rerunning `tss study franklin_maclean_check` from the same commit and the same configuration reproduces it.
