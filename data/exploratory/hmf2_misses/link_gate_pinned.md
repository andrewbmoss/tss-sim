# link re-scoring with the flagged profiles left out (pinned; simulated)

RMS error at 1000 km (a flagged or gated-out profile leaves the reference ionosphere):

| scenario | share of profiles used | MUF % | skip km | registration (elevation) km | registration (delay) km | pointing km |
|---|---|---|---|---|---|---|
| reference |  | 11.4 | 185 | 119 | 64 | 108 |
| reference |  | 11.4 | 185 | 119 | 64 | 108 |
| sim_500:10|bound | 0.99 | 15.3 | 110 | 102 | 56 | 111 |
| sim_500:10|combined@10 | 0.88 | 8.9 | 89 | 89 | 54 | 87 |
| sim_500:10|combined@20 | 0.81 | 6.6 | 94 | 88 | 54 | 84 |
| sim_500:10|cusp_rms@10 | 0.89 | 8.1 | 92 | 92 | 53 | 97 |
| sim_500:10|cusp_rms@20 | 0.82 | 7.2 | 94 | 89 | 49 | 86 |
| sim_500:10|nogate | 1.00 | 18.8 | 119 | 105 | 57 | 118 |
| sim_500:10|sigma20 | 0.41 | 11.5 | 152 | 105 | 57 | 98 |
| sim_700:10|bound | 0.94 | 18.0 | 166 | 134 | 57 | 129 |
| sim_700:10|combined@10 | 0.75 | 9.2 | 134 | 112 | 55 | 101 |
| sim_700:10|combined@20 | 0.64 | 8.9 | 132 | 104 | 57 | 99 |
| sim_700:10|cusp_rms@10 | 0.79 | 12.6 | 152 | 122 | 54 | 106 |
| sim_700:10|cusp_rms@20 | 0.66 | 12.0 | 154 | 117 | 54 | 100 |
| sim_700:10|nogate | 1.00 | 20.7 | 166 | 136 | 57 | 134 |
| sim_700:10|sigma20 | 0.33 | 11.9 | 160 | 111 | 58 | 105 |
| upd_f0_h0 |  | 2.2 | 32 | 65 | 41 | 59 |

RMS error at 2000 km (a flagged or gated-out profile leaves the reference ionosphere):

| scenario | share of profiles used | MUF % | skip km | registration (elevation) km | registration (delay) km | pointing km |
|---|---|---|---|---|---|---|
| reference |  | 12.0 | 307 | 234 | 30 | 207 |
| reference |  | 12.0 | 307 | 234 | 30 | 207 |
| sim_500:10|bound | 0.99 | 15.2 | 203 | 190 | 24 | 197 |
| sim_500:10|combined@10 | 0.88 | 8.8 | 164 | 172 | 22 | 163 |
| sim_500:10|combined@20 | 0.81 | 6.9 | 170 | 174 | 22 | 158 |
| sim_500:10|cusp_rms@10 | 0.89 | 8.2 | 165 | 175 | 23 | 175 |
| sim_500:10|cusp_rms@20 | 0.82 | 7.4 | 164 | 169 | 22 | 161 |
| sim_500:10|nogate | 1.00 | 18.5 | 219 | 196 | 25 | 206 |
| sim_500:10|sigma20 | 0.41 | 11.8 | 256 | 208 | 26 | 187 |
| sim_700:10|bound | 0.94 | 17.6 | 329 | 237 | 28 | 224 |
| sim_700:10|combined@10 | 0.75 | 9.6 | 254 | 208 | 25 | 187 |
| sim_700:10|combined@20 | 0.64 | 9.3 | 231 | 201 | 25 | 186 |
| sim_700:10|cusp_rms@10 | 0.79 | 12.5 | 306 | 216 | 25 | 192 |
| sim_700:10|cusp_rms@20 | 0.66 | 12.1 | 294 | 212 | 25 | 185 |
| sim_700:10|nogate | 1.00 | 20.0 | 335 | 239 | 28 | 230 |
| sim_700:10|sigma20 | 0.33 | 12.0 | 267 | 215 | 28 | 198 |
| upd_f0_h0 |  | 2.3 | 61 | 124 | 17 | 117 |

RMS error at 3000 km (a flagged or gated-out profile leaves the reference ionosphere):

| scenario | share of profiles used | MUF % | skip km | registration (elevation) km | registration (delay) km | pointing km |
|---|---|---|---|---|---|---|
| reference |  | 11.7 | 499 | 312 | 25 | 261 |
| reference |  | 11.7 | 499 | 312 | 25 | 261 |
| sim_500:10|bound | 0.99 | 12.8 | 303 | 250 | 19 | 210 |
| sim_500:10|combined@10 | 0.88 | 7.8 | 253 | 224 | 18 | 203 |
| sim_500:10|combined@20 | 0.81 | 6.5 | 265 | 225 | 18 | 202 |
| sim_500:10|cusp_rms@10 | 0.89 | 7.5 | 265 | 235 | 18 | 203 |
| sim_500:10|cusp_rms@20 | 0.82 | 7.1 | 267 | 225 | 18 | 198 |
| sim_500:10|nogate | 1.00 | 15.3 | 324 | 257 | 18 | 209 |
| sim_500:10|sigma20 | 0.41 | 10.8 | 408 | 273 | 21 | 230 |
| sim_700:10|bound | 0.94 | 14.6 | 408 | 299 | 21 | 237 |
| sim_700:10|combined@10 | 0.75 | 8.8 | 354 | 263 | 21 | 230 |
| sim_700:10|combined@20 | 0.64 | 8.7 | 354 | 261 | 21 | 231 |
| sim_700:10|cusp_rms@10 | 0.79 | 10.9 | 374 | 271 | 20 | 223 |
| sim_700:10|cusp_rms@20 | 0.66 | 10.7 | 379 | 265 | 20 | 221 |
| sim_700:10|nogate | 1.00 | 16.3 | 407 | 302 | 21 | 234 |
| sim_700:10|sigma20 | 0.33 | 11.0 | 435 | 286 | 22 | 243 |
| upd_f0_h0 |  | 1.9 | 97 | 162 | 14 | 149 |
