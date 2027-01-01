# Results: ao, occultation against radar

## 1. Counts

| window | mission | pairs | occultation profiles | days |
|---|---|---|---|---|
| tight | cosmic1 | 37 | 37 | 34 |
| tight | cosmic2 | 0 | 0 | 0 |
| tight | both | 37 | 37 | 34 |
| primary | cosmic1 | 136 | 136 | 96 |
| primary | cosmic2 | 0 | 0 | 0 |
| primary | both | 136 | 136 | 96 |
| wide | cosmic1 | 479 | 479 | 149 |
| wide | cosmic2 | 0 | 0 | 0 |
| wide | both | 479 | 479 | 149 |

## 2. Peak height and density (primary window)

| group | pairs | within 10 km | within 20 km | within 40 km | dh median, 16 to 84 % (km) | dh 5 to 95 % (km) | dN median, 16 to 84 % (%) |
|---|---|---|---|---|---|---|---|
| all | 136 | 46 % (42 to 50) | 76 % (72 to 79) | 97 % (96 to 99) | -8, -25 to +1 | -34 to +12 | +11, -4 to +32 |
| COSMIC-1 | 136 | 46 % (42 to 51) | 76 % (72 to 79) | 97 % (96 to 99) | -8, -25 to +1 | -34 to +12 | +11, -4 to +32 |

By window, all pairs:

| window | pairs | within 20 km | RMS dh (km) | median abs dh (km) | RMS dN (%) | median RMS ln topside |
|---|---|---|---|---|---|---|
| tight | 37 | 78 % (72 to 85) | 16 | 13 | 32 | 0.12 |
| primary | 136 | 76 % (72 to 79) | 19 | 11 | 39 | 0.14 |
| wide | 479 | 62 % (60 to 65) | 30 | 15 | 60 | 0.18 |

## 3. Topside error by peak class (primary window)

| class | pairs | topside RMS ln error under 20 % | error at 450 km within 20 % | median error at 350 / 450 / 600 km (%) | median RMS ln | median scale-height error (km) |
|---|---|---|---|---|---|---|
| all pairs | 136 (n=136) | 60 % (56 to 64) | 69 % (65 to 73) | +1 / +1 / +3 | 0.14 | -1 |
| good peak (|dh| <= 20 km and |dN| <= 20 %) | 72 (n=72) | 69 % (63 to 75) | 81 % (77 to 85) | -1 / -2 / -1 | 0.12 | +0 |
| bad peak | 64 (n=64) | 48 % (42 to 55) | 56 % (51 to 63) | +8 / +6 / +4 | 0.19 | -4 |

## 4. Strata (primary window; shown only with at least 30 pairs on at least 10 days)

| stratum | pairs | days | within 20 km | good peak | topside under 20 % | median dh (km) |
|---|---|---|---|---|---|---|
| mission cosmic1 | 136 | 96 | 76 % | 53 % | 60 % | -8 |
| local time dawn 05 to 08 | 18 | 17 | too few | | | |
| local time day 08 to 16 | 51 | 43 | 80 % | 61 % | 73 % | -8 |
| local time dusk 16 to 20 | 27 | 25 | too few | | | |
| local time night 20 to 05 | 40 | 34 | 70 % | 48 % | 38 % | -10 |
| F10.7 low (< 75 sfu) | 45 | 27 | 73 % | 49 % | 40 % | -10 |
| F10.7 middle (75 to 116 sfu) | 45 | 33 | 71 % | 56 % | 62 % | -7 |
| F10.7 high (>= 116 sfu) | 46 | 36 | 83 % | 54 % | 76 % | -10 |
| azimuth -180 to -150 deg | 29 | 28 | too few | | | |
| azimuth -150 to -120 deg | 16 | 15 | too few | | | |
| azimuth -90 to -60 deg | 3 | 3 | too few | | | |
| azimuth -60 to -30 deg | 13 | 13 | too few | | | |
| azimuth 30 to 60 deg | 19 | 19 | too few | | | |
| azimuth 120 to 150 deg | 4 | 4 | too few | | | |
| azimuth 150 to 180 deg | 52 | 42 | 73 % | 50 % | 58 % | -9 |
| storm (Kp >= 5 in the hour) | 2 | 2 | too few | | | |

## 5. Radar error and separation

Quoted radar density error at the peak (primary window): median 0.3 %, 16 to 84 % 0.1 to 0.8 %.

- dh_km: RMS over the wide window 29.90 km (n=479); fitted s0 = 29.90 km (16 to 84 %: 22.56 to 33.98); distance term at 500 km 0.00 km; time term at 30 min 0.00 km.
- dN_pct: RMS over the wide window 60.27 % (n=479); fitted s0 = 0.00 % (16 to 84 %: 0.00 to 0.00); distance term at 500 km 36.62 %; time term at 30 min 38.62 %.
- rms_ln: RMS over the wide window 0.35 ln (n=479); fitted s0 = 0.16 ln (16 to 84 %: 0.00 to 0.28); distance term at 500 km 0.12 ln; time term at 30 min 0.26 ln.
