# WP12 P4: the census of noise bands on ISIS ionograms near the sounder's altitude

Written 31 December 2026.  Andrew answered the card on 31 December 2026 with "4. Yes, give me the citation for Hartz1969 if I need to retrieve it"; the coordinator session reported that as approval of the small census and about 20 MB of public files.  Hartz (1969) is not in `References` yet
and is **not read or cited here**.  Study `wp12_isis_noise_bands`; data source `spdf_isis1_os2` (`src/tss/data/spdf_isis1_os2.py`);
pin `data/reference/wp12_p4_isis_census`.  The feasibility check that led to it is `docs/wp12-p4-isis-feasibility.md`.

## What it answers, and what it does not

SCI-28 needs a measured occurrence of interference at the sounder's altitude, and the supply side so far was Auroral Kilometric
Radiation (AKR) alone, from DEMETER statistics at 660 km (`wp12_akr_availability`).  The digitised Alouette/ISIS ionograms hold no
AGC channel, so the level of the sky cannot be read from them, but they do show where the receiver output is raised over the whole
range scale in a frequency interval, a **noise band**.  Benson (NASA TM 86091, 1984) scaled the minimum and maximum frequency of every
noise band on nearly 200 Alouette 2 ionograms, and found that near perigee the bands of interest were mostly sounder generated.  This
study does the same with a rule instead of a hand and counts.

**Occurrence here means** enhanced receiver output over the full range scale in a frequency segment, on film of unknown transfer
curve.  It is an **upper bound on natural bands**, not a level, not a field strength and not a brightness temperature.  It also
includes sounder-stimulated resonances, which the study tags where it can (the gyro-harmonic ladder, and intervals that carry a band
in half of the ionograms) and cannot tag where it cannot (the plasma, upper hybrid and Z-mode features need a plasma frequency per
ionogram).

## The data, and why they are what they are

* **Andrew's request named ISIS-1.**  ISIS-1 is at 900 to 1,400 km on the legs of its orbit (the profile file has satellite altitudes of 578 to 3,550 km; Benson 1984 gives about 3,500 km for apogee).  Matching the ISIS-1
  profile file (`isis1_ne.asc`, 38,953 profiles, 14.5 % of them at 900 to 1,400 km, 4,805 of 5,660 in 1969) to the SPDF ionogram
  listings gave 106 candidate ionograms at Ottawa and 497 at Quito in 1969 (53 auroral, 50 mid-latitude and 3 equatorial at Ottawa; all
  equatorial at Quito).  The 1969 station listings are large (Ottawa 5.4 MB for 29,696 ionograms, Quito 0.9 MB) and the server dropped
  the connection on the first attempts, so they were read in the end by waiting for them.  The ionograms of 1970 that were fetched first
  (Ottawa and Resolute Bay, eight files) are at 1,915 to 3,496 km: outside the window.
* **The 20 MB.**  Listings, the eight pilot files and 26 chosen ionograms came to about 19 MB, so **only 26 ISIS-1 ionograms of 1969**
  were fetched (13 auroral, 9 mid-latitude, 4 equatorial, chosen by position down the matched list before any file was read:
  `scripts/fetch_isis1_census_sample.py`).  Of the 26, 18 are usable: 7 have no usable frequency vector (the digitisation's frequency
  markers failed; the "improved" ISIS-1 files of `ionogram_new_i1_cdf` are meant to fix this and exist for the stations OTT, QUI, SNT and ULA) and one is above 1,400 km.
* **ISIS-2 as the backbone.**  The 146 ISIS-2 ionograms already held for WP6 (`spdf_topist/os2` and `os2_b`, 0 MB to fetch) are at
  1,362 to 1,432 km: 88 at or below 1,400 km, 58 above it.  The altitude window of the study is a parameter (default 900 to 1,432 km).
  **What this altitude supports.**  1,360 to 1,430 km is inside the sounder's 1,400 km class and above its 900 km class, so the census
  supports the occurrence of bands at about 1,400 km and says **nothing at 900 km**.  Altitude matters because sounder-stimulated
  resonances and the plasma frequency at the satellite change with it.
* **Years.**  The census is stratified by year group: ISIS-1 of 1969 (18 ionograms), ISIS-2 of 1975 to 1978 (112) and ISIS-2 of 1979 (34).
  Of the 1979 ionograms only 11 of 34 show any band in 1.04 to 1.2 MHz and 1 of 34 in 0.1 to 0.33 MHz, against 82 of 112 and 11 of 112
  in 1975 to 1978; the cause (film, digitisation or the sky) was not traced.

## The rule (`find_bands`)

For each swept row between 0.1 and 1.2 MHz, less the frequency-marker rows and their neighbours, the level is the median 8-bit amplitude
over 45 to 80 % of the usable range scale.  The background is the median level over every swept row of the ionogram, so the film density
of the frame cancels.  A band is a run of at least 3 rows 15 or more counts above the background (one missing row is bridged), and its
class is 1, 2 or 3 from the peak excess (15, 30 and 60 counts).  Counts scatter by about +/- 10 between ionograms (feasibility note),
so class 1 is near the noise.  (Hartz 1969, read afterwards, sees natural emission at the second harmonic of the gyrofrequency without the sounder, so "on the ladder" is a location and not a proof of origin; see `docs/wp12-p4-isis-feasibility.md`.)  A band is **on the gyro ladder** when its centre is within 15 % of n times the gyro-frequency of the
header, n = 1 to 5 (these windows cover 17 % of the 0.1 to 1.2 MHz range on average, so a band is on the ladder by chance about one time
in six); and **fixed** when its centre lies in an interval that carries a band in at least half of the ionograms of its year group.
Regions use the invariant latitude (a centred dipole from the header, the same cut as SCI-28: auroral at or above 55 degrees; the
boundary between mid-latitude and equatorial is 40 degrees and is a parameter, because Rev H does not state it).  Passes are
ionograms of one year within 15 minutes of the last; the table gives shares of ionograms and of passes (the ionograms of a pass are not
independent: 164 ionograms are 68 passes).

## Results (pin `wp12_p4_isis_census`)

**Headline numbers** (`summary.md` of the pin): 164 ionograms in 68 passes between 900 and 1,432 km (ISIS-1 18, ISIS-2 146; auroral 46, mid-latitude 52, equatorial 66); 320 bands, 52 % of them on the gyro ladder; left out: 9 outside the altitude window, 7 without a usable frequency axis, 0 unreadable.  The figure `wp12_isis_noise_bands.png` shows the band centres over the gyro-frequency (peaks at n = 1 and 2) and the shares below.

Share of ionograms with a band **off the gyro ladder and the fixed intervals** (class 1 or more), as with-band over ionograms, the share and its Wilson 95 % interval, and the passes with a band over passes (a pass is ionograms of one year within 15 minutes):

**1969 to 1970 (ISIS-1)**

| Region | 0.1-0.33 MHz | 0.33-0.6 MHz | 0.6-1.04 MHz | 1.04-1.2 MHz |
|---|---|---|---|---|
| auroral | 2/8 = 25 % [7, 59]; passes 2/7 | 2/8 = 25 % [7, 59]; passes 2/7 | 2/8 = 25 % [7, 59]; passes 2/7 | 2/8 = 25 % [7, 59]; passes 2/7 |
| mid-latitude | 0/6 = 0 % [0, 39]; passes 0/5 | 1/6 = 17 % [3, 56]; passes 1/5 | 0/6 = 0 % [0, 39]; passes 0/5 | 0/6 = 0 % [0, 39]; passes 0/5 |
| equatorial | 0/4 = 0 % [0, 49]; passes 0/4 | 0/4 = 0 % [0, 49]; passes 0/4 | 0/4 = 0 % [0, 49]; passes 0/4 | 0/4 = 0 % [0, 49]; passes 0/4 |
| all | 2/18 = 11 % [3, 33]; passes 2/15 | 3/18 = 17 % [6, 39]; passes 3/15 | 2/18 = 11 % [3, 33]; passes 2/15 | 2/18 = 11 % [3, 33]; passes 2/15 |

**1975 to 1978**

| Region | 0.1-0.33 MHz | 0.33-0.6 MHz | 0.6-1.04 MHz | 1.04-1.2 MHz |
|---|---|---|---|---|
| auroral | 6/28 = 21 % [10, 40]; passes 3/12 | 6/28 = 21 % [10, 40]; passes 3/12 | 11/28 = 39 % [24, 58]; passes 7/12 | 16/28 = 57 % [39, 73]; passes 8/12 |
| mid-latitude | 4/25 = 16 % [6, 35]; passes 2/8 | 10/25 = 40 % [23, 59]; passes 5/8 | 14/25 = 56 % [37, 73]; passes 6/8 | 15/25 = 60 % [41, 77]; passes 6/8 |
| equatorial | 1/59 = 2 % [0, 9]; passes 1/17 | 3/59 = 5 % [2, 14]; passes 2/17 | 28/59 = 47 % [35, 60]; passes 13/17 | 9/59 = 15 % [8, 27]; passes 6/17 |
| all | 11/112 = 10 % [6, 17]; passes 6/36 | 19/112 = 17 % [11, 25]; passes 10/36 | 53/112 = 47 % [38, 57]; passes 25/36 | 40/112 = 36 % [27, 45]; passes 20/36 |

**1979**

| Region | 0.1-0.33 MHz | 0.33-0.6 MHz | 0.6-1.04 MHz | 1.04-1.2 MHz |
|---|---|---|---|---|
| auroral | 1/10 = 10 % [2, 40]; passes 1/4 | 1/10 = 10 % [2, 40]; passes 1/4 | 1/10 = 10 % [2, 40]; passes 1/4 | 3/10 = 30 % [11, 60]; passes 3/4 |
| mid-latitude | 0/21 = 0 % [0, 15]; passes 0/12 | 0/21 = 0 % [0, 15]; passes 0/12 | 7/21 = 33 % [17, 55]; passes 2/12 | 8/21 = 38 % [21, 59]; passes 2/12 |
| equatorial | 0/3 = 0 % [0, 56]; passes 0/3 | 0/3 = 0 % [0, 56]; passes 0/3 | 0/3 = 0 % [0, 56]; passes 0/3 | 0/3 = 0 % [0, 56]; passes 0/3 |
| all | 1/34 = 3 % [1, 15]; passes 1/17 | 1/34 = 3 % [1, 15]; passes 1/17 | 8/34 = 24 % [12, 40]; passes 3/17 | 11/34 = 32 % [19, 49]; passes 4/17 |

Fixed intervals (a band in at least half of the ionograms of the year group): 0.90 to 0.98 MHz in 1975 to 1978 (60 %); none in 1969 to 1970 or in 1979.  The full table, with the kinds 'any band', 'off the gyro ladder' and class 3 only, and the per-ionogram and per-band tables, are in the pin (`wp12_isis_census_occurrence.csv`, `wp12_isis_census_ionograms.csv`, `wp12_isis_census_bands.csv`; the inputs with their SHA-256 are in `wp12_isis_census_inputs.csv`).


## What this does and does not support for SCI-28

* The share of ionograms with a band **off the ladder and the fixed intervals** is the upper bound used below.  In 0.33 to 0.6 MHz
  at 1,400 km (ISIS-2, 1975 to 1978) it is 21 % in the auroral zone (95 % interval 10 to 40 %, 28 ionograms, 12 passes), 40 % at mid-latitude
  (23 to 59 %, 25 ionograms, 8 passes) and 5 % at the equator (2 to 14 %, 59 ionograms, 17 passes).  A band covers part of a segment,
  and a profile can survive a band, so **occurrence is not the loss of ionograms**.  The comparison with the 90 % and 95 % of SCI-28 is
  therefore one way only: the AKR supply side (0.04 to 0.16 % of polar soundings in 0.33 to 0.6 MHz at 900 km) is not the whole of the natural interference, and bands of enhanced
  output that cannot be excluded as natural occur in a fifth to two fifths of auroral and mid-latitude ionograms in the band 0.33 to
  0.6 MHz at 1,400 km.  Whether they remove the profile needs the WP7 scenes with the bands applied, which is the scoring of SCI-28
  (`docs/wp12-sci28-proposal.md`) and is not built.
* The count is **per ionogram of the archive**, which was sounded with the 1969 to 1979 instruments: ISIS-2 transmits strong pulses
  and the stimulated resonances are part of what is seen.  Whether a low-power FMCW sweep stimulates them in the same way is not known here; if it does not, the ladder bands are not an interference supply for it and the off-ladder bands are the part that counts.
* The 0.90 to 0.98 MHz interval is covered by a band in 60 % of the ionograms of 1975 to 1978 at every latitude.  Its cause is not
  known (a feature observed in the pilot; no source states one).  It is excluded as fixed, and the result for 0.6 to 1.04 MHz moves
  from 52 % to 47 % when it is.

## The next step, not done here

A census of natural noise bands needs a plasma-frequency mask for every ionogram (TOPIST profiles for ISIS-2, or a profile model),
hand checks of the bands that remain (the rule is stable and reproducible, but it cannot tell a natural band from an unmasked
resonance), the improved ISIS-1 files for the frequency vector, and about 100 to 150 MB of ionograms to give every region and year group
a few tens of passes.  That is a decision for Andrew.  The numbers here are a feasibility-grade occurrence, with intervals that are wide
because the auroral cell holds 12 passes.
