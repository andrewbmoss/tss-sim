# topside_bottomside_link_sim

Skywave error left after an F2-peak update with the peak errors of the simulated sounder (paired foF2 and hmF2, 10 m antenna, 500 and 700 km)

Status: **partial**.  Work packages: WP2, WP6, WP7.  Claims: C2.  Requirements: SCI-01.

# topside_bottomside_link_sim

Skywave error left after updating the reference with the peak errors of the simulated sounder (10 m antenna).  Simulated, not ISIS data.

Peak errors of the simulated sounder (pinned trade-space scenes, in-band):
* 500 km, 10 m: peak delivered 100 % of scenes; foF2 rms 6.8 % (median abs 0.5 %), hmF2 rms 26.4 km (median abs 3.8 km), correlation -0.89
* 700 km, 10 m: peak delivered 100 % of scenes; foF2 rms 17.1 % (median abs 0.8 %), hmF2 rms 61.3 km (median abs 7.8 km), correlation -0.95
* 500 km, reported hmF2 sigma at most 20 km: 41 % of scenes; foF2 rms 4.1 %, hmF2 rms 15.0 km
* 500 km, reported hmF2 sigma at most 40 km: 76 % of scenes; foF2 rms 6.0 %, hmF2 rms 23.2 km
* 700 km, reported hmF2 sigma at most 20 km: 33 % of scenes; foF2 rms 6.6 %, hmF2 rms 24.9 km
* 700 km, reported hmF2 sigma at most 40 km: 70 % of scenes; foF2 rms 11.6 %, hmF2 rms 43.9 km

RMS error at 1000 km:

| scenario | MUF % | skip km | registration (elevation) km | registration (delay) km | pointing km |
|---|---|---|---|---|---|
| reference | 11.4 | 185 | 119 | 64 | 108 |
| sim_500:10 | 19.1 | 120 | 106 | 56 | 117 |
| sim_500:10_sig20 | 11.6 | 154 | 106 | 57 | 98 |
| sim_500:10_sig40 | 17.2 | 138 | 106 | 55 | 112 |
| sim_700:10 | 20.7 | 170 | 140 | 57 | 136 |
| sim_700:10_sig20 | 11.7 | 157 | 109 | 57 | 103 |
| sim_700:10_sig40 | 17.2 | 143 | 112 | 54 | 119 |
| upd_f0_h0 | 2.2 | 32 | 65 | 41 | 59 |
| upd_f10_h15 | 11.2 | 186 | 114 | 55 | 96 |
| upd_f10_h40 | 16.5 | 217 | 186 | 65 | 158 |
| upd_f3_h15 | 5.3 | 71 | 96 | 49 | 86 |

RMS error at 2000 km:

| scenario | MUF % | skip km | registration (elevation) km | registration (delay) km | pointing km |
|---|---|---|---|---|---|
| reference | 12.0 | 307 | 234 | 30 | 207 |
| sim_500:10 | 18.8 | 223 | 197 | 25 | 208 |
| sim_500:10_sig20 | 11.8 | 259 | 210 | 26 | 188 |
| sim_500:10_sig40 | 17.0 | 239 | 202 | 26 | 203 |
| sim_700:10 | 20.1 | 343 | 242 | 28 | 236 |
| sim_700:10_sig20 | 12.0 | 262 | 212 | 27 | 197 |
| sim_700:10_sig40 | 16.8 | 251 | 215 | 27 | 212 |
| upd_f0_h0 | 2.3 | 61 | 124 | 17 | 117 |
| upd_f10_h15 | 11.4 | 313 | 215 | 25 | 171 |
| upd_f10_h40 | 16.5 | 421 | 346 | 40 | 275 |
| upd_f3_h15 | 5.6 | 138 | 179 | 25 | 162 |

RMS error at 3000 km:

| scenario | MUF % | skip km | registration (elevation) km | registration (delay) km | pointing km |
|---|---|---|---|---|---|
| reference | 11.7 | 499 | 312 | 25 | 261 |
| sim_500:10 | 15.5 | 329 | 257 | 18 | 210 |
| sim_500:10_sig20 | 10.9 | 408 | 272 | 22 | 230 |
| sim_500:10_sig40 | 14.5 | 373 | 263 | 20 | 214 |
| sim_700:10 | 16.6 | 402 | 305 | 21 | 237 |
| sim_700:10_sig20 | 11.1 | 426 | 284 | 22 | 240 |
| sim_700:10_sig40 | 14.1 | 386 | 283 | 21 | 229 |
| upd_f0_h0 | 1.9 | 97 | 162 | 14 | 149 |
| upd_f10_h15 | 11.0 | 524 | 311 | 22 | 229 |
| upd_f10_h40 | 14.7 | 642 | 453 | 33 | 310 |
| upd_f3_h15 | 5.0 | 217 | 233 | 21 | 214 |

Share of truths where the update's MUF error is smaller / larger than the reference's (2000 km):
* sim_500:10: MUF better 71 %, worse 28 %; registration better 63 %, worse 36 %
* sim_500:10_sig20: MUF better 33 %, worse 8 %; registration better 27 %, worse 12 %
* sim_500:10_sig40: MUF better 56 %, worse 18 %; registration better 49 %, worse 24 %
* sim_700:10: MUF better 62 %, worse 37 %; registration better 55 %, worse 44 %
* sim_700:10_sig20: MUF better 27 %, worse 7 %; registration better 22 %, worse 11 %
* sim_700:10_sig40: MUF better 49 %, worse 21 %; registration better 42 %, worse 27 %

Share of the reference's squared error removed (negative: worse than leaving the model alone):
* sim_500:10, 1000 km: MUF -182 %, skip 58 %, registration 21 %, pointing -18 %
* sim_500:10, 2000 km: MUF -146 %, skip 47 %, registration 29 %, pointing -0 %
* sim_500:10, 3000 km: MUF -77 %, skip 56 %, registration 32 %, pointing 35 %
* sim_500:10_sig20, 1000 km: MUF -5 %, skip 31 %, registration 20 %, pointing 17 %
* sim_500:10_sig20, 2000 km: MUF 2 %, skip 29 %, registration 19 %, pointing 18 %
* sim_500:10_sig20, 3000 km: MUF 14 %, skip 33 %, registration 24 %, pointing 23 %
* sim_500:10_sig40, 1000 km: MUF -127 %, skip 44 %, registration 21 %, pointing -9 %
* sim_500:10_sig40, 2000 km: MUF -103 %, skip 39 %, registration 25 %, pointing 4 %
* sim_500:10_sig40, 3000 km: MUF -53 %, skip 44 %, registration 29 %, pointing 33 %
* sim_700:10, 1000 km: MUF -231 %, skip 15 %, registration -38 %, pointing -60 %
* sim_700:10, 2000 km: MUF -183 %, skip -25 %, registration -7 %, pointing -29 %
* sim_700:10, 3000 km: MUF -102 %, skip 35 %, registration 4 %, pointing 17 %
* sim_700:10_sig20, 1000 km: MUF -5 %, skip 28 %, registration 15 %, pointing 8 %
* sim_700:10_sig20, 2000 km: MUF 0 %, skip 27 %, registration 18 %, pointing 10 %
* sim_700:10_sig20, 3000 km: MUF 10 %, skip 27 %, registration 17 %, pointing 16 %
* sim_700:10_sig40, 1000 km: MUF -128 %, skip 40 %, registration 12 %, pointing -21 %
* sim_700:10_sig40, 2000 km: MUF -96 %, skip 33 %, registration 16 %, pointing -4 %
* sim_700:10_sig40, 3000 km: MUF -45 %, skip 40 %, registration 18 %, pointing 23 %
* upd_f0_h0, 1000 km: MUF 96 %, skip 97 %, registration 70 %, pointing 70 %
* upd_f0_h0, 2000 km: MUF 96 %, skip 96 %, registration 72 %, pointing 68 %
* upd_f0_h0, 3000 km: MUF 97 %, skip 96 %, registration 73 %, pointing 68 %
* upd_f10_h15, 1000 km: MUF 3 %, skip -2 %, registration 8 %, pointing 21 %
* upd_f10_h15, 2000 km: MUF 10 %, skip -4 %, registration 16 %, pointing 32 %
* upd_f10_h15, 3000 km: MUF 11 %, skip -10 %, registration 1 %, pointing 23 %
* upd_f10_h40, 1000 km: MUF -110 %, skip -38 %, registration -145 %, pointing -115 %
* upd_f10_h40, 2000 km: MUF -90 %, skip -89 %, registration -118 %, pointing -75 %
* upd_f10_h40, 3000 km: MUF -58 %, skip -66 %, registration -110 %, pointing -41 %
* upd_f3_h15, 1000 km: MUF 79 %, skip 85 %, registration 35 %, pointing 37 %
* upd_f3_h15, 2000 km: MUF 78 %, skip 80 %, registration 41 %, pointing 39 %
* upd_f3_h15, 3000 km: MUF 81 %, skip 81 %, registration 44 %, pointing 33 %

---

Run 2027-01-01T01:22:12+00:00.  Provenance is in `manifest.json` next to this file.  Rerunning `tss study topside_bottomside_link_sim` from the same commit and the same configuration reproduces it.
