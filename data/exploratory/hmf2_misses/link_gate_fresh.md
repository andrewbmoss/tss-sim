# link re-scoring with the flagged profiles left out (fresh; simulated)

RMS error at 1000 km (a flagged or gated-out profile leaves the reference ionosphere):

| scenario | share of profiles used | MUF % | skip km | registration (elevation) km | registration (delay) km | pointing km |
|---|---|---|---|---|---|---|
| reference |  | 11.4 | 185 | 119 | 64 | 108 |
| sim_500:10|bound | 0.99 | 12.7 | 100 | 95 | 56 | 102 |
| sim_500:10|combined@10 | 0.92 | 6.2 | 79 | 86 | 52 | 85 |
| sim_500:10|combined@20 | 0.85 | 6.5 | 90 | 88 | 53 | 85 |
| sim_500:10|cusp_rms@10 | 0.90 | 7.7 | 86 | 89 | 53 | 89 |
| sim_500:10|cusp_rms@20 | 0.83 | 7.3 | 92 | 88 | 50 | 85 |
| sim_500:10|nogate | 1.00 | 14.8 | 103 | 97 | 56 | 105 |
| sim_500:10|sigma20 | 0.39 | 9.9 | 145 | 104 | 57 | 96 |
| sim_700:10|bound | 0.94 | 15.4 | 159 | 131 | 57 | 129 |
| sim_700:10|combined@10 | 0.75 | 8.9 | 129 | 107 | 52 | 100 |
| sim_700:10|combined@20 | 0.63 | 8.6 | 130 | 104 | 53 | 96 |
| sim_700:10|cusp_rms@10 | 0.79 | 16.0 | 157 | 122 | 55 | 113 |
| sim_700:10|cusp_rms@20 | 0.64 | 15.1 | 161 | 117 | 54 | 101 |
| sim_700:10|nogate | 1.00 | 21.2 | 162 | 133 | 57 | 135 |
| sim_700:10|sigma20 | 0.33 | 12.5 | 161 | 111 | 58 | 104 |
| upd_f0_h0 |  | 2.2 | 32 | 65 | 41 | 59 |

RMS error at 2000 km (a flagged or gated-out profile leaves the reference ionosphere):

| scenario | share of profiles used | MUF % | skip km | registration (elevation) km | registration (delay) km | pointing km |
|---|---|---|---|---|---|---|
| reference |  | 12.0 | 307 | 234 | 30 | 207 |
| sim_500:10|bound | 0.99 | 12.4 | 183 | 180 | 24 | 186 |
| sim_500:10|combined@10 | 0.92 | 6.5 | 144 | 165 | 22 | 161 |
| sim_500:10|combined@20 | 0.85 | 6.8 | 161 | 170 | 22 | 163 |
| sim_500:10|cusp_rms@10 | 0.90 | 7.9 | 156 | 169 | 23 | 169 |
| sim_500:10|cusp_rms@20 | 0.83 | 7.5 | 161 | 169 | 22 | 164 |
| sim_500:10|nogate | 1.00 | 14.3 | 190 | 183 | 24 | 190 |
| sim_500:10|sigma20 | 0.39 | 10.1 | 242 | 204 | 26 | 184 |
| sim_700:10|bound | 0.94 | 15.1 | 313 | 227 | 28 | 226 |
| sim_700:10|combined@10 | 0.75 | 9.3 | 241 | 197 | 25 | 185 |
| sim_700:10|combined@20 | 0.63 | 9.0 | 233 | 197 | 25 | 179 |
| sim_700:10|cusp_rms@10 | 0.79 | 15.0 | 302 | 212 | 26 | 203 |
| sim_700:10|cusp_rms@20 | 0.64 | 14.1 | 298 | 206 | 25 | 187 |
| sim_700:10|nogate | 1.00 | 20.4 | 324 | 230 | 28 | 234 |
| sim_700:10|sigma20 | 0.33 | 12.3 | 268 | 216 | 27 | 194 |
| upd_f0_h0 |  | 2.3 | 61 | 124 | 17 | 117 |

RMS error at 3000 km (a flagged or gated-out profile leaves the reference ionosphere):

| scenario | share of profiles used | MUF % | skip km | registration (elevation) km | registration (delay) km | pointing km |
|---|---|---|---|---|---|---|
| reference |  | 11.7 | 499 | 312 | 25 | 261 |
| sim_500:10|bound | 0.99 | 10.3 | 272 | 235 | 18 | 201 |
| sim_500:10|combined@10 | 0.92 | 6.0 | 228 | 215 | 18 | 195 |
| sim_500:10|combined@20 | 0.85 | 6.4 | 254 | 223 | 18 | 200 |
| sim_500:10|cusp_rms@10 | 0.90 | 7.1 | 250 | 220 | 18 | 197 |
| sim_500:10|cusp_rms@20 | 0.83 | 7.0 | 260 | 219 | 18 | 196 |
| sim_500:10|nogate | 1.00 | 11.6 | 279 | 239 | 18 | 201 |
| sim_500:10|sigma20 | 0.39 | 9.6 | 397 | 271 | 21 | 229 |
| sim_700:10|bound | 0.94 | 13.1 | 391 | 299 | 21 | 233 |
| sim_700:10|combined@10 | 0.75 | 8.7 | 327 | 258 | 20 | 224 |
| sim_700:10|combined@20 | 0.63 | 8.7 | 353 | 260 | 20 | 225 |
| sim_700:10|cusp_rms@10 | 0.79 | 12.7 | 380 | 280 | 20 | 224 |
| sim_700:10|cusp_rms@20 | 0.64 | 12.1 | 399 | 275 | 20 | 219 |
| sim_700:10|nogate | 1.00 | 16.8 | 398 | 299 | 20 | 229 |
| sim_700:10|sigma20 | 0.33 | 11.3 | 435 | 286 | 22 | 241 |
| upd_f0_h0 |  | 1.9 | 97 | 162 | 14 | 149 |
