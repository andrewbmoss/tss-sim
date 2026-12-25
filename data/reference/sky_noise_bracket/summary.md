# sky_noise_bracket

Carry the 1e7 to 4e7 K sky bracket at 0.33 MHz through the link budget

Status: **implemented**.  Work packages: WP12.  Claims: C1.  Requirements: INS-01a, INS-01b, INS-10.

The sky at 0.33 MHz was bracketed at 1e+07 to 4e+07 K.  The Cane and Dulk polar value is 2.57e+07 K and the Franklin and MacLean law continued downward gives 4.37e+07 K, which is +0.4 dB against the top of the bracket.

Sky-dominance margin and whole-budget SNR at the bracket ends (1 W, the same dipole on both ends, reference geometry):

| length (m) | efficiency (dB) | margin at 1e7 K (dB) | margin at 4e7 K (dB) | SNR at 1e7 K (dB) | SNR at 4e7 K (dB) | sky may fall below Cane by (dB) before a 3 dB penalty |
|---|---|---|---|---|---|---|
| 5 | -46.1 | -3.7 | +2.3 | 18.7 | 15.9 | 0.4 |
| 10 | -37.6 | +4.8 | +10.8 | 31.2 | 26.1 | 8.9 |
| 20 | -29.0 | +13.4 | +19.4 | 40.8 | 34.9 | 17.4 |
| 40 | -20.4 | +22.0 | +28.0 | 49.5 | 43.5 | 26.0 |

The 5 m dipole keeps a non-negative margin from 0.44 MHz upward if the sky is 1e+07 K across 0.33 to 0.6 MHz, and from 0.40 MHz upward if it is half of the Cane polar value.

Absolute SNR is for the reference geometry in the metrics and means nothing beyond it.  The bracket is not a measurement.  It bounds the answer and leaves WP12 T2 to T4 open.

---

Run 2026-12-24T20:30:45+00:00.  Provenance is in `manifest.json` next to this file.  Rerunning `tss study sky_noise_bracket` from the same commit and the same configuration reproduces it.
