# Occultation against radar: Jicamarca, Arecibo and Millstone Hill

Protocol: `docs/ro-radar-pairing-protocol.md` (commit d86ae69, with eight logged deviations and clarifications, all made before any occultation-minus-radar difference of the site concerned was computed).  Scripts: `scripts/ro_pairing/`.  Raw data (CDAAC COSMIC-1 `repro2021` and COSMIC-2 `provisional/spaceWeather` ionPrf files, and Madrigal density profiles) are in `data/external/ro_pairing/` and are not committed.  Per-pair metrics are in `data/reference/ro_radar_pairing/pairs_<radar>_<window>.csv`, the per-radar tables in `summary_<radar>.md` and the pooled table in `summary_pooled.md`.  Uncertainties in brackets are the 2.5th to 97.5th percentile (pooled table) or the 16th to 84th percentile (per-radar tables) of a bootstrap over days, as labelled.

## 0. Result for the three radars

**Counts first (primary window, 500 km and 30 min).**

| radar | pairs | radar days | COSMIC-1 | COSMIC-2 | tight window | wide window |
|---|---|---|---|---|---|---|
| Jicamarca (equatorial) | 126 | 46 | 37 | 89 | 29 | 543 |
| Arecibo (low latitude) | 136 | 96 | 136 | 0 | 37 | 479 |
| Millstone Hill (mid-latitude) | 476 | 238 | 476 | 0 | 110 | 1880 |
| Total | 738 | 380 | 649 | 89 | 176 | 2902 |

These counts are enough for a number per radar and for the pooled number.  They are too few for dawn, dusk, most azimuth bins and storm conditions at every radar, and for any COSMIC-2 statement outside the equatorial case, because COSMIC-2 contributes only at Jicamarca (15 days).  The tight and wide counts are limited to the experiments selected with the primary window (deviation 5), so the wide count is a lower bound.  No claim is made for solar maximum or for storms.

**Pooled primary window** (bootstrap over radar-days, 2.5th to 97.5th percentile):

| radar | pairs | within 10 km | within 20 km | within 40 km | median dh (km) | good peak | topside under 20 %, all | good peak | bad peak |
|---|---|---|---|---|---|---|---|---|---|
| Jicamarca | 126 | 29 % (21 to 40) | 56 % (48 to 63) | 85 % (77 to 93) | +5 | 44 % (36 to 53) | 54 % (42 to 65) | 64 % (49 to 76) | 46 % (31 to 60) |
| Arecibo | 136 | 46 % (38 to 55) | 76 % (69 to 83) | 97 % (94 to 99) | -8 | 53 % (44 to 62) | 60 % (51 to 68) | 69 % (58 to 81) | 48 % (36 to 61) |
| Millstone Hill | 476 | 24 % (19 to 28) | 64 % (60 to 69) | 95 % (93 to 97) | -16 | 35 % (31 to 39) | 30 % (26 to 35) | 38 % (30 to 45) | 27 % (21 to 32) |
| All three | 738 | 29 % (25 to 33) | 65 % (61 to 69) | 94 % (92 to 96) | -13 | 40 % (36 to 44) | 40 % (36 to 44) | 50 % (44 to 56) | 33 % (28 to 38) |

RMS dh is 41, 19 and 31 km at Jicamarca, Arecibo and Millstone Hill (31 km pooled).  "Topside under 20 %" is an RMS of ln(Ne_RO / Ne_radar) of at most ln 1.2 from 30 km above the higher peak to the top of the common range (deviation 4).

**Reading of the result.**

- The occultation peak height is within 20 km of the radar peak height for about two thirds of occultations (65 %, 61 to 69 %) and within 40 km for 94 %, with no pair selected on its peak.  The spread is 19 to 41 km RMS, which is larger than the 7 to 9 km of the idealised simulation and comparable to the 14 to 30 km against ionosondes in the published work reviewed in `Plans/occultation_accuracy_evidence_2027-01-01.md` (Dissertation repository).  The comparison is approximate, because the reference here is a radar fit and not a scaled ionogram.
- At Arecibo and Millstone Hill the occultation peak is below the radar peak by a median of 8 and 16 km, and at Jicamarca it is above by 5 km.  A bias of this size can come from the occultation, from the radar range resolution and pulse length, or from the parabola fit on a regridded profile.  This test does not separate the three.
- The topside is within 20 % RMS for 40 % of all pairs (36 to 44 %), for 50 % of pairs with a good peak and for 33 % of pairs with a bad peak.  A good peak raises the chance of a good topside, but half of the pairs with a good peak still miss the 20 % level.  So the peak height being right is not sufficient for the topside being right.  The median signed error at 350, 450 and 600 km is within a few percent at the low and mid latitude radars, so the topside error is scatter and not a bias.
- The topside agreement differs by site: 54 %, 60 % and 30 % of pairs are under 20 % at Jicamarca, Arecibo and Millstone Hill.  At Millstone Hill it is poor at night (9 % under 20 %, 144 pairs) and moderate by day (45 %, 183 pairs).  At Arecibo the night value is 38 % (40 pairs) and the day value 73 % (51 pairs).  Whether the night value is a property of the occultation (low nighttime density and a weak peak) or of the radar (low signal to noise in the topside) is not known from these data.
- Separation does not explain the peak-height spread: in the fit of the squared difference over the wide window, the zero-separation term accounts for 40, 30 and 34 km of the RMS dh at Jicamarca, Arecibo and Millstone Hill, and only Millstone Hill has a distance term (13 km at 500 km).  For the topside the fit gives a zero-separation term of 0.00 ln (no lower bound), 0.16 ln and 0.33 ln, with time terms of 0.25 to 0.34 ln at 30 min.  The radar contribution cannot be separated from the occultation contribution: the quoted statistical density error at the peak is 0.3 to 0.7 % (median), which is far below any realistic radar error, so the zero-separation term is an upper bound on the sum of the two errors.

**What this means for the TSS.**  Against incoherent scatter radar the occultation profile has the right peak height (within 20 km) for about two thirds of profiles and the right topside (within 20 % RMS) for about two fifths, measured without selecting pairs.  These numbers include the radar error, so they are lower bounds on the agreement of the two techniques.  A sounder that measures the peak and the topside directly has something to add for the roughly one third of occultations whose peak is off by more than 20 km and the three fifths whose topside misses 20 %, provided the mismatch belongs to the occultation, and this test does not show that.  The statement for the whitepaper is that the topside shape error of occultation against radar is now measured at three sites (738 pairs, COSMIC-1 at low and mid latitude, COSMIC-1 and COSMIC-2 at the equator), and that it is large enough to matter.

**Caveats that apply to every row.**  Radar products: Jicamarca, Faraday long pulse (kindat 1800 to 1802, 15 km gates); Millstone Hill, zenith single pulse (kindat 3420); Arecibo, kindat 2010 and 2020 (deviation 6).  Gates below 150 km were set to missing (deviation 3).  The radar profile accuracy is not independent of each site's calibration.  Where several versions of a radar file exist, the default (final) version is used (deviation 7).  COSMIC-1 for 2014 to 2019 contributes few profiles.  COSMIC-2 for Millstone Hill was not downloaded (edge of the COSMIC-2 coverage).  The solar-activity terciles use F10.7 from Madrigal.

### 0.1 Radar noise floor (check added after scoring, deviation 9)

The random error of the radar mean profile was estimated for every primary-window pair (alternate-half split and scatter about a quadratic, both upper bounds), and removed in quadrature from the topside RMS error.  Table: `data/reference/ro_radar_pairing/summary_noise_floor.md`.

| site | local time | pairs | radar noise, median (ln) | pairs where noise alone exceeds 20 % | topside under 20 %, measured | with radar noise removed (upper bound) |
|---|---|---|---|---|---|---|
| Jicamarca | all | 126 | 0.06 | 2 % | 54 % (42 to 65) | 55 % (43 to 65) |
| Arecibo | all | 136 | 0.01 | 0 % | 60 % (51 to 68) | 60 % (52 to 68) |
| Millstone Hill | all | 476 | 0.14 | 18 % | 30 % (26 to 35) | 38 % (33 to 43) |
| Millstone Hill | day | 183 | 0.12 | 10 % | 45 % (37 to 54) | 54 % (45 to 62) |
| Millstone Hill | night | 144 | 0.19 | 32 % | 9 % (5 to 14) | 13 % (8 to 18) |
| All three | all | 738 | 0.10 | 12 % | 40 % (35 to 44) | 45 % (41 to 49) |
| All three | day | 283 | 0.07 | 7 % | 54 % (47 to 61) | 59 % (52 to 66) |
| All three | night | 225 | 0.13 | 22 % | 20 % (14 to 27) | 22 % (16 to 29) |

- At Jicamarca and Arecibo the radar random noise is 0.01 to 0.06 ln (1 to 6 %), far below the 20 % level, and accounts for 0 to 5 % of the squared topside error.  Arecibo has about 45 integrations per window, Jicamarca and Millstone Hill about 6.  The quoted Madrigal error is lower than the empirical noise (0.02 against 0.06 ln at Jicamarca, 0.01 against 0.01 at Arecibo), so it understates the noise, but both are small.
- At Millstone Hill the noise is 0.14 ln (median), 0.12 by day and 0.19 at night, where the topside density is low (median 2.1e10 m-3).  In 32 % of the night pairs the noise of the radar alone exceeds 20 %.  So part of the poor Millstone night result is radar scatter, but removing it raises the night share only from 9 % to 13 %.  The noise accounts for about 10 % of the squared night error (median).  Most of the Millstone night disagreement (median RMS 0.45 ln, 0.42 ln after the correction) is not random radar noise.  It is either occultation error at low nighttime density, radar systematic error (for example a calibration or range-resolution effect), or separation, and these data do not decide between them.
- Over all three radars, the topside is under 20 % RMS for 40 % of pairs as measured and for at most 45 % (41 to 49) with the radar noise removed, so the statement that about two fifths of occultation topsides agree with radar within 20 % stands, and the radar noise can raise it by at most 5 percentage points (to 41 to 49 % at the 95 % interval).  By day the figures are 54 % and at most 59 %, and at night 20 % and at most 22 %.
- The noise estimate does not contain radar systematic error, so the true agreement of the occultation with the ionosphere is not bounded by it from above or below.

## A. Jicamarca detail

### A1. Counts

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

### A2. Peak height and density (primary window)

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

### A3. Topside error by peak class (primary window)

| class | pairs | topside RMS ln error under 20 % | error at 450 km within 20 % | median error at 350 / 450 / 600 km (%) | median RMS ln | median scale-height error (km) |
|---|---|---|---|---|---|---|
| all pairs | 126 (n=126) | 54 % (48 to 59) | 63 % (57 to 68) | +1 / +5 / -4 | 0.17 | -1 |
| good peak (|dh| <= 20 km and |dN| <= 20 %) | 56 (n=56) | 64 % (57 to 71) | 73 % (66 to 81) | +0 / +4 / +3 | 0.14 | +5 |
| bad peak | 70 (n=70) | 46 % (38 to 53) | 54 % (48 to 60) | +4 / +6 / -17 | 0.20 | -10 |

### A4. Strata (primary window; shown only with at least 30 pairs on at least 10 days)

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

### A5. Radar error and separation

Quoted radar density error at the peak (primary window): median 0.7 %, 16 to 84 % 0.5 to 1.5 %.

- dh_km: RMS over the wide window 40.04 km (n=543); fitted s0 = 40.04 km (16 to 84 %: 35.99 to 42.71); distance term at 500 km 0.00 km; time term at 30 min 0.00 km.
- dN_pct: RMS over the wide window 36.61 % (n=543); fitted s0 = 0.00 % (16 to 84 %: 0.00 to 15.19); distance term at 500 km 24.07 %; time term at 30 min 12.84 %.
- rms_ln: RMS over the wide window 0.53 ln (n=543); fitted s0 = 0.00 ln (16 to 84 %: 0.00 to 0.23); distance term at 500 km 0.29 ln; time term at 30 min 0.34 ln.

### A6. Reading of the result (Jicamarca only; the three-radar reading is in Section 0)

- The occultation peak height is within 20 km of the radar peak height for 56 % of pairs (52 to 60 %) and within 40 km for 85 %, in the primary window, with no pair selected on its peak.  The distribution has a long tail: the RMS of dh is 41 km while the median absolute dh is 15 km.
- The topside is under 20 % in RMS ln error for 54 % of all pairs, for 64 % of pairs with a good peak and for 46 % of pairs with a bad peak.  A good peak raises the chance that the topside is good, but about a third of pairs with a good peak still miss the 20 % level, so at Jicamarca a matching peak does not guarantee a good topside.
- The difference does not grow between the tight (250 km, 15 min), primary and wide windows (RMS dh 36, 41 and 40 km), and the fit of the squared difference puts all of the dh variance into the zero-separation term.  That says the dh spread at Jicamarca is not a matter of spatial or temporal separation at these scales, which leaves retrieval error, radar error or real ionospheric structure on a scale the separation model does not capture.  The separation model assumes a quadratic growth, and 29 tight pairs is too few to tell these apart.
- Arecibo and Millstone Hill are in `summary_ao.md` and `summary_mlh.md`, and pooled in Section 0.

