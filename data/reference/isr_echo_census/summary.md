# isr_echo_census

WP6: what the radar-coincident ISIS ionograms can test, and how far the tracker follows their echo

Status: **partial**.  Work packages: WP6.  Claims: C2.  Requirements: SCI-01.

170 radar-coincident ISIS ionograms, 26 passes.

- Echo reaches 0.85 of the radar foF2: 63 (in 16 passes).  Ends lower: 35.  No echo seen: 38.  Sweep stops short: 15.  No frequency values: 19.
- With an echo (106): median share of tracked samples on it 0.89; tracked end within 15 % of the visible end on 76, short on 22, past it on 8; both that and at least 0.8 on echo on 63.
- No echo but data (45): a foF2 is given on 41.
- The cusp foF2 is more than 15 % above the tracked end on 44 of 97.
- Where the echo reaches: foF2 within 15 % of the radar 30, high 21, low 9, none 3.

Caveats: the end of each echo was read by eye by one reader; the end can belong to the X trace; neither measure says which branch was followed or how much echo was missed; the radar is up to 500 km away; the tracker here has the F4 switches and the peak stop on, which are off by default.

---

Run 2026-12-23T14:10:20+00:00.  Provenance is in `manifest.json` next to this file.  Rerunning `tss study isr_echo_census` from the same commit and the same configuration reproduces it.
