# Results: jicamarca, occultation against radar

## 1. Counts

| window | mission | pairs | occultation profiles | days |
|---|---|---|---|---|
| tight | cosmic1 | 9 | 9 | 9 |
| tight | cosmic2 | 20 | 20 | 9 |
| tight | both | 29 | 29 | 18 |
| primary | cosmic1 | 37 | 37 | 31 |
| primary | cosmic2 | 89 | 89 | 15 |
| primary | both | 126 | 126 | 46 |
| wide | cosmic1 | 171 | 171 | 76 |
| wide | cosmic2 | 372 | 372 | 18 |
| wide | both | 543 | 543 | 93 |

## 2. Peak height and density (primary window)

| group | pairs | within 10 km | within 20 km | within 40 km | dh median, 16 to 84 % (km) | dh 5 to 95 % (km) | dN median, 16 to 84 % (%) |
|---|---|---|---|---|---|---|---|
| all | 126 | 29 % (25 to 34) | 56 % (52 to 60) | 85 % (81 to 89) | +5, -17 to +33 | -39 to +51 | -4, -16 to +15 |
| COSMIC-1 | 37 | 27 % (21 to 34) | 54 % (47 to 62) | 76 % (69 to 82) | -2, -15 to +36 | -85 to +78 | -1, -15 to +14 |
| COSMIC-2 | 89 | 30 % (25 to 37) | 56 % (52 to 60) | 89 % (84 to 95) | +8, -19 to +30 | -35 to +44 | -6, -16 to +16 |

By window, all pairs:

| window | pairs | within 20 km | RMS dh (km) | median abs dh (km) | RMS dN (%) | median RMS ln topside |
|---|---|---|---|---|---|---|
| tight | 29 | 48 % (37 to 61) | 36 | 21 | 17 | 0.18 |
| primary | 126 | 56 % (52 to 59) | 41 | 15 | 25 | 0.17 |
| wide | 543 | 48 % (47 to 50) | 40 | 21 | 37 | 0.21 |

## 3. Topside error by peak class (primary window)

| class | pairs | topside RMS ln error under 20 % | error at 450 km within 20 % | median error at 350 / 450 / 600 km (%) | median RMS ln | median scale-height error (km) |
|---|---|---|---|---|---|---|
| all pairs | 126 (n=126) | 54 % (48 to 59) | 63 % (57 to 68) | +1 / +5 / -4 | 0.17 | -1 |
| good peak (|dh| <= 20 km and |dN| <= 20 %) | 56 (n=56) | 64 % (57 to 71) | 73 % (66 to 81) | +0 / +4 / +3 | 0.14 | +5 |
| bad peak | 70 (n=70) | 46 % (38 to 53) | 54 % (48 to 60) | +4 / +6 / -17 | 0.20 | -10 |

## 4. Strata (primary window; shown only with at least 30 pairs on at least 10 days)

| stratum | pairs | days | within 20 km | good peak | topside under 20 % | median dh (km) |
|---|---|---|---|---|---|---|
| mission cosmic1 | 37 | 31 | 54 % | 49 % | 41 % | -2 |
| mission cosmic2 | 89 | 15 | 56 % | 43 % | 60 % | +8 |
| local time dawn 05 to 08 | 15 | 11 | too few | | | |
| local time day 08 to 16 | 49 | 23 | 41 % | 39 % | 67 % | +13 |
| local time dusk 16 to 20 | 21 | 17 | too few | | | |
| local time night 20 to 05 | 41 | 17 | 51 % | 29 % | 39 % | -2 |
| F10.7 low (< 69 sfu) | 34 | 14 | 44 % | 35 % | 50 % | +9 |
| F10.7 middle (69 to 98 sfu) | 48 | 16 | 54 % | 50 % | 50 % | +12 |
| F10.7 high (>= 98 sfu) | 42 | 16 | 64 % | 48 % | 64 % | -5 |
| azimuth -180 to -150 deg | 1 | 1 | too few | | | |
| azimuth -150 to -120 deg | 19 | 14 | too few | | | |
| azimuth -120 to -90 deg | 11 | 10 | too few | | | |
| azimuth -90 to -60 deg | 16 | 8 | too few | | | |
| azimuth -60 to -30 deg | 18 | 12 | too few | | | |
| azimuth -30 to 0 deg | 6 | 6 | too few | | | |
| azimuth 0 to 30 deg | 15 | 15 | too few | | | |
| azimuth 30 to 60 deg | 9 | 6 | too few | | | |
| azimuth 60 to 90 deg | 10 | 7 | too few | | | |
| azimuth 90 to 120 deg | 5 | 4 | too few | | | |
| azimuth 120 to 150 deg | 15 | 11 | too few | | | |
| azimuth 150 to 180 deg | 1 | 1 | too few | | | |

## 5. Radar error and separation

Quoted radar density error at the peak (primary window): median 0.7 %, 16 to 84 % 0.5 to 1.5 %.

- dh_km: RMS over the wide window 40.04 km (n=543); fitted s0 = 40.04 km (16 to 84 %: 35.99 to 42.71); distance term at 500 km 0.00 km; time term at 30 min 0.00 km.
- dN_pct: RMS over the wide window 36.61 % (n=543); fitted s0 = 0.00 % (16 to 84 %: 0.00 to 15.19); distance term at 500 km 24.07 %; time term at 30 min 12.84 %.
- rms_ln: RMS over the wide window 0.53 ln (n=543); fitted s0 = 0.00 ln (16 to 84 %: 0.00 to 0.23); distance term at 500 km 0.29 ln; time term at 30 min 0.34 ln.
