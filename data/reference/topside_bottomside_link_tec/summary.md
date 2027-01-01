# topside_bottomside_link_tec

How far a measured topside shape improves the F2 peak inferred from a TEC, and the skywave error left

Status: **partial**.  Work packages: WP2, WP6, WP7.  Claims: C2.  Requirements: SCI-01.

# topside_bottomside_link_tec

NmF2 inferred from a TEC with and without a measured topside shape (simulated truths).

| scheme | foF2 error rms % | foF2 bias % | hmF2 error rms km |
|---|---|---|---|
| tec_model|tec0 | 13.2 | 6.8 | 20.5 |
| tec_model|tec0.1 | 14.1 | 6.8 | 20.5 |
| tec_topside_hmref|tec0.1|scale0 | 5.3 | 0.5 | 20.5 |
| tec_topside_hmref|tec0.1|scale0.05 | 5.4 | -1.3 | 20.5 |
| tec_topside_hmref|tec0.1|scale0.1 | 6.0 | -3.1 | 20.5 |
| tec_topside_hmref|tec0|scale0 | 2.2 | 0.5 | 20.5 |
| tec_topside_hmref|tec0|scale0.05 | 2.5 | -1.3 | 20.5 |
| tec_topside_hmref|tec0|scale0.1 | 3.7 | -3.1 | 20.5 |
| tec_topside|tec0.1|scale0 | 5.3 | 0.5 | 0.0 |
| tec_topside|tec0.1|scale0.05 | 5.4 | -1.3 | 10.0 |
| tec_topside|tec0.1|scale0.1 | 6.0 | -3.1 | 10.0 |
| tec_topside|tec0|scale0 | 2.2 | 0.5 | 0.0 |
| tec_topside|tec0|scale0.05 | 2.5 | -1.3 | 10.0 |
| tec_topside|tec0|scale0.1 | 3.7 | -3.1 | 10.0 |

Slab thickness error of the reference model (truth 238 km topside, 76 km bottomside, on average): topside part 80 km rms, bottomside part 13 km, total 83 km; the two errors correlate 0.06.

foF2 error (rms %) of the TEC and measured-topside scheme against the error of the measured topside scale (truths with another topside than the reference's in brackets):

| TEC error | scale 0 | scale 0.05 | scale 0.1 | scale 0.2 | scale 0.3 | scale 0.4 | scale 0.5 |
|---|---|---|---|---|---|---|---|
| 0.00 | 2.2 (2.0) | 2.5 (2.4) | 3.7 (3.7) | 6.6 (6.7) | 9.5 (9.6) | 12.1 (12.3) | 14.5 (14.7) |
| 0.10 | 5.3 (5.2) | 5.4 (5.3) | 6.0 (6.0) | 8.0 (8.1) | 10.4 (10.6) | 12.8 (13.0) | 15.1 (15.3) |

RMS error at 2000 km:

| scenario | MUF % | skip km | registration (elevation) km | registration (delay) km | pointing km |
|---|---|---|---|---|---|
| reference | 12.3 | 305 | 248 | 28 | 190 |
| tec_model|tec0 | 16.2 | 283 | 220 | 28 | 208 |
| tec_model|tec0.1 | 16.7 | 299 | 221 | 28 | 217 |
| tec_topside_hmref|tec0.1|scale0 | 8.6 | 214 | 221 | 29 | 198 |
| tec_topside_hmref|tec0|scale0 | 7.3 | 178 | 217 | 28 | 192 |
| tec_topside|tec0.1|scale0 | 6.1 | 155 | 132 | 16 | 108 |
| tec_topside|tec0.1|scale0.05 | 6.9 | 182 | 159 | 22 | 133 |
| tec_topside|tec0.1|scale0.1 | 7.5 | 209 | 165 | 23 | 139 |
| tec_topside|tec0|scale0 | 3.3 | 84 | 111 | 15 | 101 |
| tec_topside|tec0|scale0.05 | 4.6 | 120 | 146 | 20 | 125 |
| tec_topside|tec0|scale0.1 | 5.5 | 149 | 150 | 21 | 127 |

---

Run 2027-01-01T01:13:00+00:00.  Provenance is in `manifest.json` next to this file.  Rerunning `tss study topside_bottomside_link_tec` from the same commit and the same configuration reproduces it.
