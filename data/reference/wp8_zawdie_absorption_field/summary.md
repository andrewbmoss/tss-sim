# zawdie_absorption_field

Zawdie et al. (2017) 5 MHz absorption with the geomagnetic field, beside the field-free result

Status: **implemented**.  Work packages: WP8.  Claims: C1.  Requirements: INS-10.

3 of 18 items reproduced with the field at the primary hours (day 10 LT, night 04 LT), against 2 field-free.  Complete collisional Appleton-Hartree X wave, vertical wave normal, IRI-2020 and NRLMSISE-00 profiles of the pinned study, collision frequency electron-ion plus electron-neutral, integrated from 65 km to the collisionless X cutoff.  The paper's values are readings by eye of Fig. 1.

| item | paper | tss with field | outcome with field | tss field-free | outcome field-free |
|---|---|---|---|---|---|
| day total (round trip) | 44.7 +/- 1 dB | 29 dB | not reproduced | 19.2 | not reproduced |
| day reflection height | 178 +/- 4 km | 130 km | not reproduced | 140 | not reproduced |
| day D peak (rough reading) | 0.29 +/- 0.1 dB/km | 0.261 dB/km | reproduced | 0.188 | not reproduced |
| day D peak height (rough reading) | 72 +/- 5 km | 90 km | not reproduced | 90 | not reproduced |
| day E peak | 1 +/- 0.05 dB/km | 0.488 dB/km | not reproduced | 0.341 | not reproduced |
| day E peak height | 95 +/- 3 km | 96.5 km | reproduced | 96.4 | reproduced |
| day F peak | 1.65 +/- 0.1 dB/km | nan dB/km | not reproduced | nan | not reproduced |
| day F peak height | 178 +/- 4 km | nan km | not reproduced | nan | not reproduced |
| day D share | 0.3 +/- 0.1  | 0.163  | differs, cause not isolated | 0.18 | differs, cause not isolated |
| day E share | 0.6 +/- 0.1  | 0.837  | not reproduced | 0.82 | not reproduced |
| day F share | 0.1 +/- 0.1  | 0  | reproduced | 0 | reproduced |
| night total (round trip) | 2.3 +/- 0.05 dB | nan dB | not reproduced | nan | not reproduced |
| night reflection height | 262 +/- 5 km | nan km | not reproduced | nan | not reproduced |
| night F peak (rough reading) | 1.5 +/- 0.2 dB/km | nan dB/km | not reproduced | nan | not reproduced |
| night F peak height (rough reading) | 262 +/- 5 km | nan km | not reproduced | nan | not reproduced |
| night D share | 0.15 +/- 0.1  | nan  | not reproduced | nan | not reproduced |
| night E share | 0.15 +/- 0.1  | nan  | not reproduced | nan | not reproduced |
| night F share | 0.7 +/- 0.1  | nan  | not reproduced | nan | not reproduced |

Sweep over the local hour (decides nothing; the hours of Fig. 1 are not stated):

| LT | peak fp MHz | X reflection km | round trip dB with field | dB field-free to the O cutoff | dB field-free to the X cutoff |
|---|---|---|---|---|---|
| 00 | 3.67 | - | - | - | - |
| 02 | 3.67 | - | - | - | - |
| 04 | 2.65 | - | - | - | - |
| 06 | 4.13 | - | - | - | - |
| 08 | 6.87 | 152.4 | 14.6 | 10.6 | 9.6 |
| 10 | 8.90 | 130.5 | 29.0 | 19.2 | 16.8 |
| 12 | 10.36 | 128.2 | 38.8 | 22.2 | 19.5 |
| 14 | 10.18 | 148.6 | 24.7 | 16.7 | 15.6 |
| 16 | 9.40 | 158.8 | 14.4 | 10.3 | 9.5 |
| 18 | 7.69 | 188.0 | 5.4 | 4.0 | 3.7 |
| 20 | 5.42 | 243.4 | 1.5 | 1.5 | 0.8 |
| 22 | 4.08 | - | - | - | - |

Diagnostic, decides no outcome: the X-mode absorption with the field on the paper's own day profile to its reflection height of 178 km gives 39.1 dB round trip (band 21.8 to 67.2 dB) and an E peak of 0.83 dB/km at 95 km (band 0.47 to 1.38), against 44.7 dB and 1 dB/km in the paper.  Field-free the same profile gave 26.3 dB (band 15.2 to 43.9 dB).  The field is 37.5 uT at 100 km, 53 deg from the vertical.

---

Run 2026-12-31T21:57:48+00:00.  Provenance is in `manifest.json` next to this file.  Rerunning `tss study zawdie_absorption_field` from the same commit and the same configuration reproduces it.
