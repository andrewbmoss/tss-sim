# wp5_halo_fading

WP5 P4 B1: the rough patch and the halo with fading, and the ROUGH_PATCH_SUSPECT flag

Status: **implemented**.  Work packages: WP5.  Claims: C3.  Requirements: SCI-15.

# wp5_halo_fading: the rough patch and the halo with fading

5433 rows; seeds 100 of the true reflector (the first 50 set the thresholds) and 50 of each halo case, all held out.  Definitions in the module `tss.studies.wp5_halo_fading`; every row in `wp5_halo_fading_echoes.csv.gz`.

Thresholds from the true reflector's calibration seeds (false-flag share 5%): power away from the peak 0.0383 of the peak, window ends 0.0276 of the peak.

## Held-out seeds: the flag on the drifts formed

| halo | length | tau_c s | level | formed / n | flagged | wrong | wrong, unflagged | RMS m/s | RMS unflagged |
|---|---|---|---|---|---|---|---|---|---|
| K0 | 2 | none | 10.0 | 31/50 | 100% | 58% | 0% | 74.4 | - |
| K0 | 2 | none | link | 23/50 | 100% | 70% | 0% | 73.5 | - |
| K0f | 2 | none | 10.0 | 18/50 | 11% | 6% | 6% | 19.1 | 19.9 |
| K0f | 2 | none | link | 41/50 | 17% | 10% | 7% | 26.6 | 24.0 |
| K10 | 2 | 0.5 | 10.0 | 32/50 | 59% | 16% | 9% | 37.5 | 38.8 |
| K10 | 2 | 0.5 | link | 42/50 | 74% | 5% | 2% | 26.3 | 33.3 |
| K10 | 2 | none | 10.0 | 38/50 | 66% | 50% | 16% | 69.0 | 60.5 |
| K10 | 2 | none | link | 50/50 | 88% | 30% | 2% | 53.3 | 33.2 |
| K10f | 2 | 0.5 | 10.0 | 26/50 | 0% | 0% | 0% | 9.3 | 9.3 |
| K10f | 2 | 0.5 | link | 34/50 | 9% | 0% | 0% | 4.0 | 4.1 |
| K10f | 2 | none | 10.0 | 30/50 | 7% | 0% | 0% | 4.1 | 4.1 |
| K10f | 2 | none | link | 50/50 | 2% | 0% | 0% | 2.2 | 2.1 |
| K3 | 2 | 0.5 | 10.0 | 36/50 | 92% | 25% | 0% | 45.9 | 14.3 |
| K3 | 2 | 0.5 | link | 38/50 | 92% | 8% | 5% | 24.3 | 56.2 |
| K3 | 2 | none | 10.0 | 40/50 | 92% | 38% | 5% | 61.4 | 48.8 |
| K3 | 2 | none | link | 35/50 | 94% | 46% | 3% | 62.5 | 50.0 |
| K3f | 2 | 0.5 | 10.0 | 17/50 | 18% | 0% | 0% | 9.0 | 9.4 |
| K3f | 2 | 0.5 | link | 35/50 | 11% | 0% | 0% | 5.3 | 5.3 |
| K3f | 2 | none | 10.0 | 28/50 | 4% | 0% | 0% | 5.4 | 5.5 |
| K3f | 2 | none | link | 48/50 | 8% | 2% | 2% | 12.2 | 12.7 |
| none | - | 0.1 | 10.0 | 15/50 | 0% | 0% | 0% | 15.7 | 15.7 |
| none | - | 0.1 | link | 21/50 | 0% | 0% | 0% | 11.1 | 11.1 |
| none | - | 0.5 | 10.0 | 17/50 | 0% | 0% | 0% | 6.3 | 6.3 |
| none | - | 0.5 | link | 33/50 | 0% | 0% | 0% | 3.7 | 3.7 |
| none | - | 1.0 | 10.0 | 20/50 | 0% | 0% | 0% | 5.1 | 5.1 |
| none | - | 1.0 | link | 41/50 | 2% | 0% | 0% | 2.8 | 2.8 |
| none | - | none | 10.0 | 18/50 | 17% | 0% | 0% | 2.4 | 2.5 |
| none | - | none | link | 50/50 | 0% | 0% | 0% | 0.4 | 0.4 |

---

Run 2026-12-02T06:23:07+00:00.  Provenance is in `manifest.json` next to this file.  Rerunning `tss study wp5_halo_fading` from the same commit and the same configuration reproduces it.
