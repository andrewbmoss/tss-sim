# topside_bottomside_link

How much of the oblique HF error of a reference ionosphere an F2-peak update from a topside sounding removes, against a truth with a different bottomside

Status: **partial**.  Work packages: WP2, WP6, WP7.  Claims: C2.  Requirements: SCI-01.

Exploratory, not strict, not citable until pinned.  Ordinary wave, one hop, stratified, field-free; IRI-2020 through PHaRLAP.

1536 truths (peak and bottomside both differ from the reference's).

Share of the reference's squared error (RMS) removed by a perfect peak (the oracle), by observable and ground range:

| range km | MUF % | registration with elevation | registration from delay | pointing | skip |
|---|---|---|---|---|---|
| 1000 | 96 % | 70 % | 60 % | 70 % | 97 % |
| 2000 | 96 % | 72 % | 65 % | 68 % | 96 % |
| 3000 | 97 % | 73 % | 67 % | 68 % | 96 % |

RMS error against the truth (km, MUF in %), reference then oracle:

* 1000 km: muf_pct 11.38 to 2.25; reg_el_km 118.91 to 64.97; reg_delay_km 64.44 to 40.73; plan_km 107.74 to 58.95; skip_km 184.80 to 31.51
* 2000 km: muf_pct 11.96 to 2.26; reg_el_km 234.14 to 124.18; reg_delay_km 29.54 to 17.49; plan_km 207.31 to 117.04; skip_km 306.92 to 60.66
* 3000 km: muf_pct 11.70 to 1.93; reg_el_km 312.45 to 162.20; reg_delay_km 24.62 to 14.24; plan_km 261.19 to 148.64; skip_km 498.99 to 96.86

---

Run 2027-01-01T00:21:00+00:00.  Provenance is in `manifest.json` next to this file.  Rerunning `tss study topside_bottomside_link` from the same commit and the same configuration reproduces it.
