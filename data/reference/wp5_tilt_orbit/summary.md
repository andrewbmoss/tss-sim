# wp5_tilt_orbit

WP5 P4 A1: tilted plates on the orbit against the straight-track bias law

Status: **implemented**.  Work packages: WP5.  Claims: C3.  Requirements: SCI-15.

# wp5_tilt_orbit: tilted plates on the orbit

Seeds per case 20; tilts [1.0] deg; link SNR.  Error over the straight-track bias law of c3_verify.

| scene | tilt deg | tau_c s | estimator | formed | straight bias m/s | noise-free err m/s | noise-free / bias | mean err m/s | mean / bias | RMS m/s |
|---|---|---|---|---|---|---|---|---|---|---|
| plasma_10MHz_mu0.8 | 1 | 0.5 | joint | 9/20 | -107.3 | -95.0 | 0.886 | -99.8 | 0.930 | 100.0 |
| plasma_10MHz_mu0.8 | 1 | 0.5 | joint_fading | 9/20 | -107.3 | -95.0 | 0.886 | -96.0 | 0.894 | 96.0 |
| plasma_10MHz_mu0.8 | 1 | 0.5 | pinned | 9/20 | -107.3 | -95.0 | 0.886 | -97.6 | 0.909 | 97.7 |
| plasma_10MHz_mu0.8 | 1 | none | joint | 20/20 | -107.3 | -95.0 | 0.886 | -95.0 | 0.885 | 95.0 |
| plasma_10MHz_mu0.8 | 1 | none | joint_fading | 20/20 | -107.3 | -95.0 | 0.886 | -95.0 | 0.885 | 95.0 |
| plasma_10MHz_mu0.8 | 1 | none | pinned | 20/20 | -107.3 | -95.0 | 0.886 | -95.0 | 0.886 | 95.0 |
| plasma_3MHz_mu0.5 | 1 | 0.5 | joint | 14/20 | -76.6 | -71.2 | 0.930 | -73.0 | 0.953 | 81.7 |
| plasma_3MHz_mu0.5 | 1 | 0.5 | joint_fading | 14/20 | -76.6 | -71.2 | 0.930 | -73.1 | 0.955 | 73.5 |
| plasma_3MHz_mu0.5 | 1 | 0.5 | pinned | 14/20 | -76.6 | -71.2 | 0.930 | -75.2 | 0.982 | 79.0 |
| plasma_3MHz_mu0.5 | 1 | none | joint | 20/20 | -76.6 | -71.2 | 0.930 | -71.1 | 0.929 | 71.2 |
| plasma_3MHz_mu0.5 | 1 | none | joint_fading | 20/20 | -76.6 | -71.2 | 0.930 | -71.1 | 0.928 | 71.1 |
| plasma_3MHz_mu0.5 | 1 | none | pinned | 20/20 | -76.6 | -71.2 | 0.930 | -71.2 | 0.930 | 71.2 |
| plasma_5MHz_mu0.5 | 1 | 0.5 | joint | 12/20 | -69.5 | -62.7 | 0.902 | -54.5 | 0.784 | 59.4 |
| plasma_5MHz_mu0.5 | 1 | 0.5 | joint_fading | 12/20 | -69.5 | -62.7 | 0.902 | -63.4 | 0.912 | 63.5 |
| plasma_5MHz_mu0.5 | 1 | 0.5 | pinned | 12/20 | -69.5 | -62.7 | 0.902 | -56.9 | 0.818 | 61.2 |
| plasma_5MHz_mu0.5 | 1 | none | joint | 20/20 | -69.5 | -62.7 | 0.902 | -62.7 | 0.902 | 62.7 |
| plasma_5MHz_mu0.5 | 1 | none | joint_fading | 20/20 | -69.5 | -62.7 | 0.902 | -62.7 | 0.902 | 62.7 |
| plasma_5MHz_mu0.5 | 1 | none | pinned | 20/20 | -69.5 | -62.7 | 0.902 | -62.7 | 0.902 | 62.7 |

---

Run 2026-12-01T04:15:58+00:00.  Provenance is in `manifest.json` next to this file.  Rerunning `tss study wp5_tilt_orbit` from the same commit and the same configuration reproduces it.
