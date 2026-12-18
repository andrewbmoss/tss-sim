# wp5_tilt_map

WP5 P4 A1: the tilt map at signal level, with noise, fading, oscillator and leakage

Status: **implemented**.  Work packages: WP5.  Claims: C3.  Requirements: SCI-15, INS-26.

# wp5_tilt_map: the tilt map at signal level

906 rows; seeds per case 100 (zero tilt) and 50 (tilted).  Definitions in the module `tss.studies.wp5_tilt_map`; every row in `wp5_tilt_map_echoes.csv.gz`.

## joint_fading, SNR per sweep 10.0

| MHz | mu_f | tau_c s | formed | sigma rms | sigma no outliers | outliers | goal rss rms | goal rss no outliers | goal lin rms | thr rss rms | thr lin rms | Nyquist |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 5 | 0.5 | 0.5 | 40/100 | 9.2 | 7.4 | 5.0% | 0.71 | 0.71 | 0.59 | 1.43 | 1.31 | 3.2 |
| 5 | 0.5 | none | 35/100 | 2.3 | 2.3 | 0.0% | 0.72 | 0.72 | 0.69 | 1.44 | 1.41 | 3.2 |

## joint, SNR per sweep 10.0

| MHz | mu_f | tau_c s | formed | sigma rms | sigma no outliers | outliers | goal rss rms | goal rss no outliers | goal lin rms | thr rss rms | thr lin rms | Nyquist |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 5 | 0.5 | 0.5 | 40/100 | 24.0 | 8.7 | 40.0% | 0.63 | 0.71 | 0.37 | 1.40 | 1.09 | 3.2 |
| 5 | 0.5 | none | 35/100 | 2.1 | 2.1 | 0.0% | 0.72 | 0.72 | 0.69 | 1.44 | 1.41 | 3.2 |

## pinned, SNR per sweep 10.0

| MHz | mu_f | tau_c s | formed | sigma rms | sigma no outliers | outliers | goal rss rms | goal rss no outliers | goal lin rms | thr rss rms | thr lin rms | Nyquist |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 5 | 0.5 | 0.5 | 40/100 | 22.0 | 9.2 | 37.5% | 0.65 | 0.71 | 0.40 | 1.40 | 1.12 | 3.2 |
| 5 | 0.5 | none | 35/100 | 7.4 | 3.7 | 28.6% | 0.71 | 0.72 | 0.61 | 1.43 | 1.33 | 3.2 |

---

Run 2026-12-18T15:14:04+00:00.  Provenance is in `manifest.json` next to this file.  Rerunning `tss study wp5_tilt_map` from the same commit and the same configuration reproduces it.
