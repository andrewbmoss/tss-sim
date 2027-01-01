# Occultation against radar: Jicamarca results (first radar)

Protocol: `docs/ro-radar-pairing-protocol.md` (commit d86ae69, with four logged deviations and clarifications, all made before any occultation-minus-radar difference was computed).  Scripts: `scripts/ro_pairing/`.  Raw data (CDAAC COSMIC-1 `repro2021` and COSMIC-2 `provisional/spaceWeather` ionPrf files, Madrigal Faraday long-pulse profiles, kindat 1800, 1801, 1802) are in `data/external/ro_pairing/` and are not committed.  Per-pair metrics are in `data/reference/ro_radar_pairing/pairs_jicamarca_*.csv`.  Uncertainties in brackets are the 16th to 84th percentile of a bootstrap over days.

**Status.**  This is one radar.  Millstone Hill and Arecibo are not included: the Madrigal experiment-listing service timed out or returned HTTP 500 for both, so their pairs do not exist yet.  Jicamarca is on the magnetic equator, the hardest case for the spherical-symmetry assumption of the Abel inversion, so these numbers are not a mid-latitude result.  The COSMIC-2 pairs come from 15 days and the COSMIC-1 pairs from 31 days, so the strata are thin.

**Caveats that apply to every row.**  The radar profile is the Faraday-rotation long-pulse product, 15 km gates, and its own accuracy is not independent of the Jicamarca calibration.  The quoted radar density error at the peak is 0.7 % (median), which is the statistical error only and is almost certainly far below the true error, so the radar floor in the separation fit is not known.  Jicamarca gates below 150 km were set to missing (deviation 3).  The azimuth strata, and dawn and dusk, have too few pairs to interpret.  The solar-activity terciles use F10.7 from Madrigal.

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

## 6. Reading of the result (Jicamarca only)

- The occultation peak height is within 20 km of the radar peak height for 56 % of pairs (52 to 60 %) and within 40 km for 85 %, in the primary window, with no pair selected on its peak.  The distribution has a long tail: the RMS of dh is 41 km while the median absolute dh is 15 km.
- The topside is under 20 % in RMS ln error for 54 % of all pairs, for 64 % of pairs with a good peak and for 46 % of pairs with a bad peak.  A good peak raises the chance that the topside is good, but about a third of pairs with a good peak still miss the 20 % level, so at Jicamarca a matching peak does not guarantee a good topside.
- The difference does not grow between the tight (250 km, 15 min), primary and wide windows (RMS dh 36, 41 and 40 km), and the fit of the squared difference puts all of the dh variance into the zero-separation term.  That says the dh spread at Jicamarca is not a matter of spatial or temporal separation at these scales, which leaves retrieval error, radar error or real ionospheric structure on a scale the separation model does not capture.  The separation model assumes a quadratic growth, and 29 tight pairs is too few to tell these apart.
- No claim is made for Millstone Hill, Arecibo, mid-latitudes, or the equatorial-anomaly or storm conditions beyond what the strata show.

