# oblique_a5

Oblique echoes A5: the arrival-angle accuracy and SNR the SCI-25 goal needs, from the aoa_options bounds

Status: **implemented**.  Work packages: WP2, WP11.  Claims: C2, C5.  Requirements: SCI-25, SCI-27, INS-18.

# oblique_a5: the arrival angle the goal of SCI-25 needs

Tilted layers up to 10 degrees count as vertical; a wall echo is separated from them at 3 sigma.  Cramer-Rao bound at 30 dB, one sweep (degrees): V6 1.81, V3E 5.19, V3H 5.36, WW 5.21.  Calibration rms (degrees): V6 0.32, V3E 11.19, V3H 4.62, WW 4.62.

| Echo angle off the nadir (deg) | sigma allowed (deg) | V6 SNR (dB) | V3E SNR (dB) | V3H SNR (dB) | WW SNR (dB) |
|---|---|---|---|---|---|
| 15 | 1.7 | 31 (31 with calibration) | 40 (calibration alone exceeds it) | 40 (calibration alone exceeds it) | 40 (calibration alone exceeds it) |
| 20 | 3.3 | 25 (25 with calibration) | 34 (calibration alone exceeds it) | 34 (calibration alone exceeds it) | 34 (calibration alone exceeds it) |
| 30 | 6.7 | 19 (19 with calibration) | 28 (calibration alone exceeds it) | 28 (31 with calibration) | 28 (31 with calibration) |
| 45 | 11.7 | 14 (14 with calibration) | 23 (34 with calibration) | 23 (24 with calibration) | 23 (24 with calibration) |
| 60 | 16.7 | 11 (11 with calibration) | 20 (22 with calibration) | 20 (20 with calibration) | 20 (20 with calibration) |
| 90 | 26.7 | 7 (7 with calibration) | 16 (17 with calibration) | 16 (16 with calibration) | 16 (16 with calibration) |

---

Run 2026-12-26T23:56:36+00:00.  Provenance is in `manifest.json` next to this file.  Rerunning `tss study oblique_a5` from the same commit and the same configuration reproduces it.
