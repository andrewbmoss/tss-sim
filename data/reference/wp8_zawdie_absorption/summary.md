# zawdie_absorption

5 MHz vertical HF absorption, IRI-2020 and NRLMSISE-00, against Fig. 1 of Zawdie et al. (2017)

Status: **implemented**.  Work packages: WP8.  Claims: C1.  Requirements: INS-10.

2 of 18 items reproduced at the primary hours (day 10 LT, night 04 LT).  Field-free absorption coefficient with the electron-ion and electron-neutral collision frequency, integrated from 65 km to the O cutoff; the X-mode cutoff height is reported beside it.  The paper's wave is the extraordinary mode in the Earth's field, and the field's effect on the coefficient is not included.  The paper's values are readings by eye of Fig. 1.

| item | paper | tss | outcome |
|---|---|---|---|
| day total (round trip) | 44.7 +/- 1 dB | 19.2 dB | not reproduced |
| day reflection height | 178 +/- 4 km | 140 km | not reproduced |
| day D peak (rough reading) | 0.29 +/- 0.1 dB/km | 0.188 dB/km | not reproduced |
| day D peak height (rough reading) | 72 +/- 5 km | 90 km | not reproduced |
| day E peak | 1 +/- 0.05 dB/km | 0.341 dB/km | not reproduced |
| day E peak height | 95 +/- 3 km | 96.4 km | reproduced |
| day F peak | 1.65 +/- 0.1 dB/km | nan dB/km | not reproduced |
| day F peak height | 178 +/- 4 km | nan km | not reproduced |
| day D share | 0.3 +/- 0.1  | 0.18  | differs, cause not isolated |
| day E share | 0.6 +/- 0.1  | 0.82  | not reproduced |
| day F share | 0.1 +/- 0.1  | 0  | reproduced |
| night total (round trip) | 2.3 +/- 0.05 dB | nan dB | not reproduced |
| night reflection height | 262 +/- 5 km | nan km | not reproduced |
| night F peak (rough reading) | 1.5 +/- 0.2 dB/km | nan dB/km | not reproduced |
| night F peak height (rough reading) | 262 +/- 5 km | nan km | not reproduced |
| night D share | 0.15 +/- 0.1  | nan  | not reproduced |
| night E share | 0.15 +/- 0.1  | nan  | not reproduced |
| night F share | 0.7 +/- 0.1  | nan  | not reproduced |

Sweep over the local hour (not used for any outcome; the hours of Fig. 1 are not stated):

| LT | peak fp MHz | O reflection km | X reflection km | round trip dB | dB, electron-ion only | dB, to the X cutoff |
|---|---|---|---|---|---|---|
| 00 | 3.67 | nan | nan | nan | nan | nan |
| 02 | 3.67 | nan | nan | nan | nan | nan |
| 04 | 2.65 | nan | nan | nan | nan | nan |
| 06 | 4.13 | nan | nan | nan | nan | nan |
| 08 | 6.87 | 161 | 152 | 10.6 | 1.2 | 9.6 |
| 10 | 8.90 | 140 | 130 | 19.2 | 3.0 | 16.8 |
| 12 | 10.36 | 139 | 128 | 22.2 | 3.6 | 19.5 |
| 14 | 10.18 | 158 | 149 | 16.7 | 2.0 | 15.6 |
| 16 | 9.40 | 168 | 159 | 10.3 | 1.2 | 9.5 |
| 18 | 7.69 | 195 | 188 | 4.0 | 0.4 | 3.7 |
| 20 | 5.42 | 255 | 243 | 1.5 | 0.9 | 0.8 |
| 22 | 4.08 | nan | nan | nan | nan | nan |

Diagnostic, decides no outcome: the tss field-free absorption on the paper's own day profile (Fig. 1 density, Fig. 2 collision frequency, both read from the plots) to its reflection height of 178 km gives 26.3 dB round trip (band 15.2 to 43.9 dB) and an E peak of 0.57 dB/km at 95 km (band 0.33 to 0.94), against 44.7 dB and 1 dB/km in the paper.  The ratios are 1.70 and 1.75.

---

Run 2026-12-26T20:18:35+00:00.  Provenance is in `manifest.json` next to this file.  Rerunning `tss study zawdie_absorption` from the same commit and the same configuration reproduces it.
