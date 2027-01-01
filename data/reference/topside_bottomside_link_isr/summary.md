# topside_bottomside_link_isr

The topside-to-bottomside link against measured ISR profiles: IRI reference, radar peak, TOPIST peak and layered peak

Status: **partial**.  Work packages: WP2, WP6, WP7.  Claims: C2.  Requirements: SCI-01.

Exploratory, not strict, not citable until pinned.  Radar profiles of the ISIS-1 and ISIS-2 coincidences as truth; IRI-2020 as reference.

30 radar windows (ISIS-1 and ISIS-2) and 27 ISIS-2 ionograms in 7 passes with a radar peak.

Share of the IRI reference's squared error removed by the radar's own peak (the oracle), all windows:

| range km | MUF % | registration with elevation | registration from delay | pointing | skip |
|---|---|---|---|---|---|
| 1000 | 89 % | -86 % | 36 % | -19 % | 90 % |
| 2000 | 86 % | -82 % | -9 % | 52 % | 81 % |
| 3000 | 89 % | -48 % | -26 % | 28 % | 79 % |

The 22 ISIS-2 cases with all four profiles (reference, radar peak, TOPIST peak, layered peak): RMS error, km (MUF in %):

* 1000 km, reference: muf_pct 9.5; reg_el_km 51.2; reg_delay_km 43.8; plan_km 69.2; skip_km 195.3
* 1000 km, radar_peak: muf_pct 3.9; reg_el_km 92.5; reg_delay_km 44.1; plan_km 76.2; skip_km 57.7
* 1000 km, topist: muf_pct 16.7; reg_el_km 253.9; reg_delay_km 331.1; plan_km 188.1; skip_km 260.4
* 1000 km, layered: muf_pct 28.3; reg_el_km 253.8; reg_delay_km 362.4; plan_km 293.6; skip_km 412.8
* 2000 km, reference: muf_pct 8.8; reg_el_km 199.1; reg_delay_km 44.3; plan_km 245.7; skip_km 251.8
* 2000 km, radar_peak: muf_pct 5.0; reg_el_km 310.4; reg_delay_km 52.5; plan_km 182.0; skip_km 139.0
* 2000 km, topist: muf_pct 20.5; reg_el_km 297.3; reg_delay_km 54.8; plan_km 289.5; skip_km 471.1
* 2000 km, layered: muf_pct 30.8; reg_el_km 370.5; reg_delay_km 76.0; plan_km 499.8; skip_km 795.8
* 3000 km, reference: muf_pct 8.8; reg_el_km 573.4; reg_delay_km 45.9; plan_km 364.7; skip_km 409.8
* 3000 km, radar_peak: muf_pct 4.7; reg_el_km 743.0; reg_delay_km 59.9; plan_km 287.6; skip_km 225.3
* 3000 km, topist: muf_pct 18.6; reg_el_km 505.1; reg_delay_km 47.2; plan_km 362.8; skip_km 645.0
* 3000 km, layered: muf_pct 27.4; reg_el_km 700.8; reg_delay_km 58.0; plan_km 535.1; skip_km 821.2

---

Run 2027-01-01T00:22:12+00:00.  Provenance is in `manifest.json` next to this file.  Rerunning `tss study topside_bottomside_link_isr` from the same commit and the same configuration reproduces it.
