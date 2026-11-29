# route_two_network

Route two, phase 2: drift and tilt over an area from a constellation's oblique links, 9 vs 128

Status: **implemented**.  Work packages: WP5, WP7.  Claims: C3.  Requirements: SCI-15, SCI-23, SCI-27.

Route two, phase 2: drift and tilt over an area from oblique links at one instant.

| scenario | links (obl/vert) | drift+tilt, instant (10^6 km^2) | drift+tilt, 100 min (% Earth) | drift w/ 1 deg prior, instant (10^6 km^2) | same, 100 min (% Earth) | vertical only, 100 min (%) |
|---|---|---|---|---|---|---|
| cluster9_comoving_polar | 69/72 | 0 | 0 | 0.148 | 0.0291 | 0 |
| cluster9_mixed_polar | 69/72 | 0 | 0 | 0.643 | 0.126 | 0 |
| cluster9_mixed_53 | 69/72 | 0 | 0 | 0.198 | 0.0388 | 0 |
| walker9_star | 1/81 | 0 | 0 | 0 | 0 | 0 |
| star128 | 1607/1152 | 1.4 | 2.47 | 2.73 | 7.86 | 0.174 |
| delta128_53 | 1268/1152 | 0.0957 | 1.12 | 0.0957 | 1.12 | 1.06 |
| cluster9_mixed_polar_night | 12/27 | 0 | 0 | 0.297 | 0.0582 | 0 |
| star128_night | 204/384 | 0.448 | 1.12 | 0.742 | 1.96 | 0.174 |
| star128_diurnal | 905/768 | 0.936 | 1.84 | 1.74 | 5.01 | 0.174 |
| delta128_53_diurnal | 706/768 | 0.0938 | 1.11 | 0.0938 | 1.11 | 1.06 |
| star64 | 252/576 | 0.13 | 0.752 | 0.395 | 2.05 | 0 |
| star256 | 7391/2304 | 8.42 | 8.04 | 18 | 70.9 | 0.277 |
| star512 | 30875/4608 | 31.1 | 47.5 | 55.2 | 83.3 | 0.971 |
| cluster9_mixed_polar_noise2 | 69/72 | 0 | 0 | 0.643 | 0.126 | 0 |
| star128_noise2 | 1607/1152 | 0.953 | 2.08 | 1.98 | 6.51 | 0.174 |

links 2-20 MHz; SNR 10.0 dB at 1000 km, >= 0.0 dB; sigma 5.0 m/s, 100.0 m at 1000 km; patches 2.0 deg equal area; goal drift 25.0 m/s and tilt 0.32 deg per component.

128 polar star: 0.28% of the Earth meets the goal at any instant; the nine-satellite cluster 0 million km^2.

---

Run 2026-11-29T20:56:32+00:00.  Provenance is in `manifest.json` next to this file.  Rerunning `tss study route_two_network` from the same commit and the same configuration reproduces it.
