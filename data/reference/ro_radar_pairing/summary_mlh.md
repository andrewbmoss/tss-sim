# Results: mlh, occultation against radar

## 1. Counts

| window | mission | pairs | occultation profiles | days |
|---|---|---|---|---|
| tight | cosmic1 | 110 | 110 | 92 |
| tight | cosmic2 | 0 | 0 | 0 |
| tight | both | 110 | 110 | 92 |
| primary | cosmic1 | 476 | 476 | 238 |
| primary | cosmic2 | 0 | 0 | 0 |
| primary | both | 476 | 476 | 238 |
| wide | cosmic1 | 1880 | 1880 | 282 |
| wide | cosmic2 | 0 | 0 | 0 |
| wide | both | 1880 | 1880 | 282 |

## 2. Peak height and density (primary window)

| group | pairs | within 10 km | within 20 km | within 40 km | dh median, 16 to 84 % (km) | dh 5 to 95 % (km) | dN median, 16 to 84 % (%) |
|---|---|---|---|---|---|---|---|
| all | 476 | 24 % (21 to 26) | 64 % (62 to 67) | 95 % (94 to 96) | -16, -25 to -5 | -37 to +5 | +21, -2 to +47 |
| COSMIC-1 | 476 | 24 % (22 to 26) | 64 % (62 to 67) | 95 % (94 to 96) | -16, -25 to -5 | -37 to +5 | +21, -2 to +47 |

By window, all pairs:

| window | pairs | within 20 km | RMS dh (km) | median abs dh (km) | RMS dN (%) | median RMS ln topside |
|---|---|---|---|---|---|---|
| tight | 110 | 69 % (64 to 74) | 20 | 17 | 118 | 0.30 |
| primary | 476 | 64 % (62 to 67) | 31 | 16 | 49 | 0.28 |
| wide | 1880 | 58 % (56 to 59) | 39 | 18 | 88 | 0.26 |

## 3. Topside error by peak class (primary window)

| class | pairs | topside RMS ln error under 20 % | error at 450 km within 20 % | median error at 350 / 450 / 600 km (%) | median RMS ln | median scale-height error (km) |
|---|---|---|---|---|---|---|
| all pairs | 476 (n=476) | 30 % (28 to 33) | 74 % (72 to 76) | +1 / +1 / -1 | 0.28 | -3 |
| good peak (|dh| <= 20 km and |dN| <= 20 %) | 168 (n=168) | 38 % (34 to 41) | 83 % (80 to 86) | -4 / -5 / -7 | 0.23 | -0 |
| bad peak | 308 (n=308) | 27 % (24 to 29) | 69 % (66 to 71) | +6 / +5 / +2 | 0.30 | -5 |

## 4. Strata (primary window; shown only with at least 30 pairs on at least 10 days)

| stratum | pairs | days | within 20 km | good peak | topside under 20 % | median dh (km) |
|---|---|---|---|---|---|---|
| mission cosmic1 | 476 | 238 | 64 % | 35 % | 30 % | -16 |
| local time dawn 05 to 08 | 45 | 42 | 49 % | 24 % | 11 % | -19 |
| local time day 08 to 16 | 183 | 127 | 61 % | 30 % | 45 % | -17 |
| local time dusk 16 to 20 | 104 | 82 | 68 % | 40 % | 43 % | -16 |
| local time night 20 to 05 | 144 | 107 | 71 % | 42 % | 9 % | -13 |
| F10.7 low (< 72 sfu) | 155 | 83 | 63 % | 35 % | 25 % | -17 |
| F10.7 middle (72 to 84 sfu) | 159 | 70 | 62 % | 31 % | 29 % | -16 |
| F10.7 high (>= 84 sfu) | 159 | 83 | 68 % | 39 % | 37 % | -13 |
| azimuth -180 to -150 deg | 82 | 70 | 67 % | 34 % | 46 % | -15 |
| azimuth -150 to -120 deg | 43 | 35 | 67 % | 35 % | 26 % | -16 |
| azimuth -120 to -90 deg | 7 | 7 | too few | | | |
| azimuth -90 to -60 deg | 30 | 28 | 57 % | 30 % | 10 % | -17 |
| azimuth -60 to -30 deg | 49 | 47 | 69 % | 39 % | 24 % | -13 |
| azimuth -30 to 0 deg | 53 | 50 | 55 % | 43 % | 34 % | -18 |
| azimuth 0 to 30 deg | 55 | 52 | 73 % | 38 % | 24 % | -16 |
| azimuth 30 to 60 deg | 66 | 59 | 55 % | 18 % | 33 % | -17 |
| azimuth 60 to 90 deg | 5 | 5 | too few | | | |
| azimuth 120 to 150 deg | 21 | 20 | too few | | | |
| azimuth 150 to 180 deg | 65 | 58 | 69 % | 38 % | 26 % | -14 |
| storm (Kp >= 5 in the hour) | 5 | 4 | too few | | | |

## 5. Radar error and separation

Quoted radar density error at the peak (primary window): median 0.3 %, 16 to 84 % 0.1 to 0.7 %.

- dh_km: RMS over the wide window 38.82 km (n=1880); fitted s0 = 34.48 km (16 to 84 %: 28.12 to 38.83); distance term at 500 km 12.70 km; time term at 30 min 0.00 km.
- dN_pct: RMS over the wide window 87.52 % (n=1880); fitted s0 = 68.34 % (16 to 84 %: 51.04 to 82.09); distance term at 500 km 38.95 %; time term at 30 min 0.00 %.
- rms_ln: RMS over the wide window 0.48 ln (n=1878); fitted s0 = 0.33 ln (16 to 84 %: 0.25 to 0.39); distance term at 500 km 0.16 ln; time term at 30 min 0.25 ln.
