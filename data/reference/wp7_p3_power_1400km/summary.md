# trade_space

Feasibility per cell of the WP7 trade study grid (P1 smoke grid; P2 pilot on IRI scene sets, mode: pilot; P3 full sweep, mode: full)

Status: **partial**.  Work packages: WP7.  Claims: C2.  Requirements: INS-01a, INS-01b, INS-02, INS-03, INS-04, INS-05, INS-07, INS-10, INS-14, SCI-01, SCI-05, SCI-07, SCI-09, SCI-18.

P3 full sweep: 9 cells on IRI scenes (0 crossed and 900 slice runs planned), 0 Chapman cells, 900 chain runs, 0.41 h wall on 18 workers (0 min of it scene draws).  SCI-05 and SCI-07 are scored in two steps (coverage of the orbit class, then the weighted share of the scenes that start); INS-10, SCI-01 and SCI-18 are logged.  The 1400 km cells carry the goal-altitude note.  SCI-23 is in scope in O2 cells only.

| Cell | Label | Coverage | SCI-05 thr / goal | SCI-07 thr / goal | sigma no lateral m | sigma with lateral m | CPU-s/run |
|---|---|---|---|---|---|---|---|
| wp7_a1_1400km_5m_o1_min_p2w | does not close; goal altitude, expected exceedance | 0.706 | 0.955 / 0.955 | 0.864 / 0.545 | 13422 | 19162 | 25.0 |
| wp7_a1_1400km_5m_o1_min_p5w | does not close; goal altitude, expected exceedance | 0.706 | 0.737 / 0.737 | 0.632 / 0.474 | 12972 | 19806 | 25.7 |
| wp7_a1_1400km_5m_o1_min_p10w | does not close; goal altitude, expected exceedance | 0.706 | 0.717 / 0.679 | 0.585 / 0.434 | 16886 | 24987 | 24.9 |
| wp7_a1_1400km_10m_o1_min_p2w | does not close; goal altitude, expected exceedance | 0.706 | 0.812 / 0.768 | 0.638 / 0.406 | 13446 | 23893 | 25.4 |
| wp7_a1_1400km_10m_o1_min_p5w | does not close; goal altitude, expected exceedance | 0.706 | 0.843 / 0.843 | 0.671 / 0.457 | 12328 | 22639 | 25.3 |
| wp7_a1_1400km_10m_o1_min_p10w | does not close; goal altitude, expected exceedance | 0.706 | 0.873 / 0.817 | 0.718 / 0.437 | 11643 | 21715 | 26.2 |
| wp7_a1_1400km_20m_o1_min_p2w | does not close; goal altitude, expected exceedance | 0.706 | 0.972 / 0.930 | 0.775 / 0.507 | 9693 | 21296 | 26.3 |
| wp7_a1_1400km_20m_o1_min_p5w | does not close; goal altitude, expected exceedance | 0.706 | 0.986 / 0.972 | 0.789 / 0.479 | 8709 | 19855 | 27.0 |
| wp7_a1_1400km_20m_o1_min_p10w | does not close; goal altitude, expected exceedance | 0.706 | 0.958 / 0.958 | 0.732 / 0.437 | 7519 | 19373 | 27.5 |

O3 pairs: 0, of which 0 close in both planes.

---

Run 2026-12-31T22:27:27+00:00.  Provenance is in `manifest.json` next to this file.  Rerunning `tss study trade_space` from the same commit and the same configuration reproduces it.
