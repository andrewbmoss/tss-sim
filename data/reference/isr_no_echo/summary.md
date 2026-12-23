# isr_no_echo

WP6: the no_echo_reject switch on the radar-coincident ISIS ionograms

Status: **partial**.  Work packages: WP6.  Claims: C2.  Requirements: SCI-01.

- default, design: rejects 25 of 64 with an echo and 24 of 27 without.
- default, test: rejects 21 of 42 with an echo and 18 of 18 without.
- default, all: rejects 46 of 106 with an echo and 42 of 45 without.
  Of the 46 with an echo it rejects, the path was at least half on the echo in 5.
- f4, design: rejects 0 of 64 with an echo and 24 of 27 without.
- f4, test: rejects 0 of 42 with an echo and 10 of 18 without.
- f4, all: rejects 0 of 106 with an echo and 34 of 45 without.
  Of the 0 with an echo it rejects, the path was at least half on the echo in 0.

Caveats: whether there is an echo was read by eye by one reader; the rule was chosen on the design half; it has not been tried on FMCW scenes.

---

Run 2026-12-23T22:20:13+00:00.  Provenance is in `manifest.json` next to this file.  Rerunning `tss study isr_no_echo` from the same commit and the same configuration reproduces it.
