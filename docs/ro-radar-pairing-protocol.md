# Occultation against radar: pairing protocol

Written 1 January 2027, before any occultation-minus-radar difference was computed.  It is committed first so that the rules cannot be tuned to the result.  Any later change is listed under "Deviations" at the end with the date and the reason, and is not made silently.

**Purpose.**  The review in `Dissertation\Plans\occultation_accuracy_evidence_2027-01-01.md` found that the claim "the occultation topside is accurate when the retrieved peak matches the truth" (Shaikh et al. 2018) rests on 31 radar profiles chosen because their peaks already matched.  This test pairs every available radar profile with every occultation profile inside a fixed window, with no selection on the result, and measures (1) how often the occultation peak height is right, (2) the topside shape error for all pairs and for pairs with a good peak, and (3) how much of the difference is the radar's own error and the separation in space and time.

## 1. Data

- **Occultation profiles.**  UCAR CDAAC electron density profiles, file type `ionPrf` (standard Abel inversion), open access at `data.cosmic.ucar.edu`.  COSMIC-1 from the `repro2013` reprocessing (2006 to 2014).  COSMIC-2 from the post-processed or rapid level-2 archive (2019 onward), one release only, the one with the longest coverage.  The NmF2-aided `igaPrf` product is a secondary comparison, scored only if it exists for the same days.
- **Radar profiles.**  CEDAR Madrigal, electron density against altitude.  Primary radars: Millstone Hill (zenith antenna, code 32, and steerable antenna at vertical pointing, code 31), Jicamarca (10), Arecibo (vertical line feed, 20).  Secondary radars, counted and scored only if the primary set is done: Poker Flat (61), Resolute North (91) and South (92), Sondrestrom (80).  Only products that give a density profile in altitude are used, and only the vertical or nearest-vertical beam.
- Identity for Madrigal is given through environment variables and is not written to any file.  Raw downloads live in `data/external/` and are not committed.

## 2. Pairing (fixed now)

- **Primary window.**  The occultation tangent point at the retrieved F2 peak height is within 500 km (great circle) of the radar site, and the radar profile is the average of data within 30 minutes of the time of the retrieved peak.  The time used for the radar is the mid time of each radar integration, and integrations that are not within 30 minutes are not used.
- **Tight window.**  250 km and 15 minutes.  **Wide window.**  1000 km and 60 minutes.  Both reported.  The primary window is the one used for every headline number.
- A radar profile may be paired with more than one occultation profile and an occultation profile with more than one radar profile.  The counts state both, and all statistics use one row per distinct pair, with the uncertainty given by bootstrap over days, not over pairs, because pairs on the same day share the same ionosphere.
- **Location of the occultation profile** is the tangent point at the retrieved peak height, from the `GEO_lat` and `GEO_lon` of the profile (for the profile's peak level).

## 3. Quality screens (fixed now, none uses the comparison)

- **Occultation.**  Profile retrieved (non-missing), an electron density maximum between 150 and 600 km, and at least 10 valid points above the peak up to 100 km above it.  No screen that uses the radar.  The number of profiles removed is reported.  The CDAAC quality flags, where present, are reported and not used to remove pairs in the primary analysis.
- **Radar.**  Valid density for at least 3 range gates within ±50 km of the radar peak and up to at least 100 km above it, the peak not at the first or last valid range gate, and the radar's own error estimate below 30 % at the peak.  These are screens on the radar profile alone.
- No pair is removed because its peak height or density differs.  No pair is removed by eye.

## 4. Metrics (fixed now)

Errors are occultation minus radar.

1. **Peak height error**, `dh = hmF2_RO - hmF2_radar` in km, each peak found by a parabola fit to the five highest points of the profile.  The radar uncertainty of the peak is taken from the fit.
2. **Peak density error**, `dN = 100 (NmF2_RO / NmF2_radar - 1)` in %.
3. **Topside density error** at fixed heights of 350, 400, 450, 500, 600 km, where both profiles have valid data and both heights are above both peaks, as `100 (Ne_RO / Ne_radar - 1)`, and as the RMS of `ln(Ne_RO / Ne_radar)` over the common height range from 30 km above the higher peak to the top of the shorter profile.
4. **Topside scale height error**, from a straight-line fit of `ln Ne` against height from 50 to 200 km above the respective peak, in km.
5. **Peak match**, a pair with a good peak is defined now as `|dh| <= 20 km` and `|dN| <= 20 %`.  The shares within 10, 20 and 40 km are reported, with the spread (median, 16th, 84th and 5th, 95th percentiles).

Topside metrics are reported for all pairs, and separately for pairs with a good peak, and for pairs with a bad peak.  The probability that the topside error is under 20 % given each class of peak error is the main table.

## 5. Strata and separation

- **Strata**, each reported where there are at least 30 pairs on at least 10 distinct days, otherwise marked too few and not interpreted: radar site (magnetic latitude); local time (day 08 to 16, dusk 16 to 20, night 20 to 05, dawn 05 to 08); solar activity (F10.7 tercile of the paired days); mission (COSMIC-1, COSMIC-2); azimuth of the occultation plane (bins of 30 degrees, for the Shaikh effect); storm (Kp at or above 5 in the preceding 3 hours), as far as counts allow.
- **Radar's own error and the separation.**  (a) The radar's fit uncertainty of the peak height and the quoted density errors are propagated to the error columns.  (b) The separation effect is estimated by fitting the squared difference against distance and time difference (`d^2 = s0^2 + a*distance^2 + b*dt^2`, in the tight, primary and wide windows) and taking `s0` as the error that remains at zero separation.  This is a model of the difference, and it assumes the growth with separation is quadratic.  The fit and its uncertainty are reported, and where it is not stable it is not used.  (c) The radar's own error is taken from its reported error and is the floor of `s0`.

## 6. What is reported, in order

1. Counts of pairs, profiles and days, per radar and per mission, for the three windows, with a plain statement where the counts are too few for a claim.
2. Share of pairs with peak height within 10, 20 and 40 km, and the spread.
3. Topside shape error for all pairs and for pairs with a good peak.
4. The strata.
5. The separation and radar-error decomposition.

## Deviations

1. **31 December 2026, COSMIC-1 release.**  The protocol named `repro2013` (2006 to 2014).  The archive also holds `repro2021`, which covers the full mission (2006 to 2020) and is the current reprocessing, so `repro2021` is used instead.  It was decided before any profile was paired or any error was computed.  COSMIC-2 uses the `provisional/spaceWeather` level-2 `ionPrf` files (2019 onward), the release with the longest coverage (the `rapid` archive starts in 2022).
2. **31 December 2026, extractor check.**  The profile time is the `year` to `second` attributes of the file (the peak time), converted from GPS to UTC with the leap-second count.  This was tested on one COSMIC-1 day (2008 day 150) for file structure only, and no radar data were compared.
3. **1 January 2027, radar gates below 150 km.**  The first build of the Jicamarca pairs (primary window, 500 km and 30 min) removed 69 candidate pairs under the screen "peak not at the first or last valid range gate".  An inspection of the Jicamarca radar profiles alone, with no occultation profile and no difference computed, showed that the cause is unphysical densities of 1e12 to 1e13 m^-3 at the lowest gates (105 to 120 km) of the Faraday long-pulse products, which put the maximum at the first gate of profiles whose F region looks ordinary.  Radar gates below 150 km are therefore set to missing before averaging and before the screens, the same 150 km floor that the occultation screen uses for its peak.  This was decided before any occultation-minus-radar difference was computed, applies to every radar and every window, and is the only change to the screens.  The first-build counts (66 pairs, 23 COSMIC-1 and 43 COSMIC-2) are in the results file for reference.
4. **1 January 2027, clarification of the main table (before any difference was computed).**  Section 4 leaves open what "topside error under 20 %" means.  It is taken as the RMS of ln(Ne_RO / Ne_radar) over the common height range, from 30 km above the higher peak upward, being below 0.182 (which is a factor of 1.2).  The same table is also given with the error at 450 km alone, using |100 (Ne_RO / Ne_radar - 1)| below 20 %.  The solar-activity terciles and Kp use the F10.7 and Kp values that Madrigal supplies with the radar files, because the GFZ index server could not be reached.  The separation fit uses the wide-window pairs, which span the separations.

5. **1 January 2027, day selection for Millstone Hill and Arecibo (before any radar profile of these sites was read).**  The Madrigal experiment listing was obtained one year at a time (`scripts/ro_pairing/list_radar_experiments_yearly.sh`), because the full 2006 to 2026 window times out.  All Millstone experiments are filed under instrument code 30 (codes 31 and 32 return no experiments), and Arecibo under codes 20 and 21 (2006 to 2020).  Candidate days are those with an experiment that is not a calibration, USRP, plasma-line-only or development run, so that a density profile can be expected.  Stage 1 downloads COSMIC-1 for candidate days from 2006-04-22 to 2013-12-31 (341 days) and COSMIC-2 for the Arecibo candidate days after 2019-10-01.  Radar profiles are then fetched only for days on which an extracted RO profile (tangent point at the peak within 500 km of the site) lies inside an experiment's time window plus 30 min.  This selects days by geometry and not by agreement, so the conditions of Section 3 are unchanged.  COSMIC-1 for 2014 to 2019 and COSMIC-2 for Millstone Hill (edge of the COSMIC-2 latitude coverage) are deferred and will be added, if at all, under this same rule.
6. **1 January 2027, Millstone Hill and Arecibo data products and day coverage (before any radar profile of these sites was read).**  After the COSMIC-1 download was extended to 2014 to 2019 (coordinator decision, same day rule as deviation 5), 180 Millstone Hill and 161 Arecibo experiments were found to hold an RO profile that passes the RO screen, has its peak within 500 km of the site, and lies within the experiment window plus 30 min.  The radar products are fixed now as follows.  **Millstone Hill:** kindat 3420 (zenith single-pulse basic parameters), which reaches the topside, and not the alternating-code product 3425, the combined file 3410 or the steerable products, so that each time has one source.  **Arecibo:** kindat 2010 (MRACF basic derived parameters) and 2020 (coded long pulse mode), both of which carry `NE`, and not the plasma-line products 2040 and 2041, the Barker-code product 2015 or the topside single-ion fit 2018.  The radar screens of Section 3 are unchanged, including deviation 3.  The COSMIC-2 download for Millstone Hill stays out, because the site is at the edge of the COSMIC-2 coverage.
