# WP12 P4: can the ISIS-1 and Alouette-2 ionograms give the sky below 0.6 MHz?  The feasibility check

Written 30 December 2026 for tier T4 of `WP12_sky_noise_recommendation.md` (Dissertation folder).  This is the cheap check
only: nothing was downloaded, no ionogram was reduced, and no study was written.  The decision to go on is Andrew's.

## Recommendation

**No-go on the full T4 as written** (an absolute brightness temperature from the background of digitised ionograms).  **A smaller
go is open, and it is Andrew's call:** a census of intense noise bands on ISIS ionograms (proposed on ISIS-1 between 900 and 1400 km; run on ISIS-2 mostly, see the update at the end), which would give a
measured occurrence at the sounder's own altitude (the supply side of SCI-28) and needs no calibration.  It would need about 20 MB of
ISIS-1 files (permission to be asked first) and Hartz (1969) read first (read on 31 December 2026: see the update at the end).  Reasons follow.

## What was checked, and what each source says

1. **Franklin and MacLean's lower limit (Proc. IEEE 57, 897-929, 1969; local copy `Dissertation\References\FranklinMacLean1969.pdf`).**
   0.6 MHz is the limit of their *measurements*, not a choice of analysis.
   * "Radio noise measurements in Alouette I and II using simple dipole antennas have, over a period of several years, established
     galactic noise levels within the frequency range 0.6 to 14 MHz to an accuracy of +/- 2 dB" (p. 900, pdf p. 4).
   * They did not measure below it: "Extrapolating from the values measured above 0.6 MHz, the galactic noise temperature from 0.1 to
     0.6 MHz is probably in the range 2 x 10^7 to 3 x 10^7 K" (p. 900).  **That is their own extrapolation, 2e7 to 3e7 K (the TV already
     quotes it, `tv_instrument.tex`), and it is not the power law the L2 chain continues (4.37e7 K at 0.33 MHz).**  It sits inside the working bracket's upper half and above the
     Wind central value of 1.45e7 K.
   * Why they stopped: the galactic noise exceeds the receiver noise "from 0.9 to 11 MHz" for the Alouette II antenna and bandwidth,
     5 uV rms against about 1 uV (p. 917, pdf p. 21), and "at low frequencies the antenna mismatch loss increases at 12 dB per octave as the
     frequency falls" (p. 917).  Below about 0.9 MHz the sky stops dominating the receiver on that antenna.  ISIS-1 is better placed
     (a 73.2 m dipole "much better performance at low frequencies", p. 905; a 0.1 to 1 MHz channel with a 12.5 dB noise figure, p. 917) but
     no sensitivity below 0.6 MHz is stated for it.
2. **Alouette 2 and ISIS-1 reach down.**  Alouette II sweeps 0.12 to 14.5 MHz (p. 897) and Table II (p. 906) gives ISIS-1 as 0.1 to 10 MHz (the NSSDCA
   text quoted in the WP12 memo says 0.1 to 20 MHz).  ISIS-1 also has a *mixed mode*, the transmitter fixed and the receiver swept (p. 905).  Table II
   marks 0.82 MHz with an asterisk whose footnote did not survive the text extraction, so the mixed mode's frequency was not confirmed.
3. **Is the AGC state recoverable?**  In principle yes, in practice not from the digitised ionograms.
   * The AGC voltage "is telemetered to the ground and used to measure the galactic noise environment" (abstract, p. 897), and the ISIS-1
     receiver "can be calibrated in orbit with CW and pulsed signals of various levels" (p. 905).  So the calibration existed.
   * But the AGC holds "the output variation ... to about 3 dB for a 50 dB change in input noise" (p. 917).  The video background of an
     ionogram therefore carries almost nothing of the input noise level.  The AGC voltage carries it, and it is a separate telemetry channel.
   * The digitised OS2 ionograms of the SPDF hold 22 frequency-marker lines and 8-bit amplitudes "of an unknown (film-digitised) transfer curve"
     (`src/tss/data/isis_os2.py`).  The reader finds no AGC channel in the format as it has been read.  Whether the film has an AGC trace was not
     established.
   * The cached sample confirms what the AGC does.  The 46 ISIS-2 OS2 ionograms already held in `data/external/spdf_topist/os2/` (Ottawa, Resolute
     Bay and Quito, 1975 to 1979, altitude 1362 to 1432 km, swept part from 0.1 MHz in every file) have a far-range background that is nearly
     flat in frequency: median counts 47.5, 42.4, 37.4, 47.5, 59.3 and 52.9 in the bands 0.1-0.3, 0.3-0.6, 0.6-1, 1-2, 2-4 and 4-8 MHz, with a
     spread between files (10th to 90th percentile) of about +/- 10 counts.  The median file differs by 4 counts between 0.3-0.6 and 1-2 MHz.  A
     sky that changes by 10 dB or more between those bands (the Franklin law) would show nothing here, as the AGC says.  This is ISIS-2, not
     ISIS-1, and is a check on the format only.
4. **Hartz (1969, Proc. IEEE 57, 1042-1050, doi 10.1109/PROC.1969.7150).**  Not read when this note was written (the written-at-the-time text
   said a search summary gave galactic values between 0.6 and 12 MHz).  Andrew saved it to `References` on 31 December 2026 and it was read
   in full the same day: the abstract says 0.8 to 12 MHz, the plotted curve begins near 0.56 MHz, and there is nothing below it.  See the
   section at the end.
5. **Prior work on noise *bands* in the ionograms.**  Benson (NASA TM 86091, April 1984; local copy `Benson1984.pdf`) scaled "all observed
   noise bands" on nearly 200 Alouette 2 perigee ionograms (about 500 km, Quito, Ottawa and Resolute Bay) with the minimum and maximum
   frequency of each band, "in a manner similar to the recent investigation of auroral kilometric radiation (AKR) using nighttime auroral
   zone ISIS I ionograms recorded near apogee (3500 km) [Benson, 1983]".  That is the precedent for the census.  Benson (1983) was not
   found or read.  At perigee the bands he found were mainly sounder-generated.

## What each route gives

| Route | Gives | Needs | Verdict |
|---|---|---|---|
| Absolute T_sky below 0.6 MHz from the ionogram background | Nothing: the AGC flattens it | The AGC channel, its calibration and film transfer curves for every ionogram | **No-go** |
| Absolute T_sky from the telemetered AGC voltage | In principle a measurement, limited by receiver noise and mismatch below 0.9 MHz on Alouette II | The raw telemetry or AGC traces, which the SPDF OS2 files do not appear to hold | **No-go with what is in hand**; a sounder-team contact could change it |
| Noise-band census on ISIS ionograms near 900 to 1400 km (proposed on ISIS-1; run on ISIS-2 mostly), by invariant latitude and local time | A measured occurrence of intense bands, at the right altitude, to put beside the DEMETER lower bounds of P3 | Hartz and Benson read first; about 20 MB of ISIS-1 OS2 files (a handful of passes, hand-picked) | **Open, small, Andrew's call** |

The census would count bands that rise above the AGC-held background, so it gives an occurrence above an unknown threshold, not a level in
decibels above the sky.  It supports the *shape* of the availability (where in latitude and local time, and which frequencies), which is the
most of what SCI-28 needs, and it cannot move the quiet floor.

## What P4 changes elsewhere

* SCI-20 cites 0.6 MHz as the limit of Franklin and MacLean's noise reference.  That is correct for their measurements.  Their own
  extrapolation below it, 2e7 to 3e7 K, is the published value for 0.1 to 0.6 MHz that the TV already quotes (it is an extrapolation of
  their data and not a measurement), and it is consistent with the upper half of the working bracket.
* `sky_temperature(..., "franklin")` continues the power law below 0.6 MHz and gives 4.37e7 K at 0.33 MHz.  That is above Franklin and
  MacLean's own range for the extrapolation (2e7 to 3e7 K).
* The T4 line of the WP12 plan can be closed as "feasibility checked, not pursued" unless Andrew takes the census.

## Update, 31 December 2026: the census was run

Andrew approved the census on 31 December 2026 (answer 4 of the card that day).  It was run on ISIS-2 mostly (146 ionograms at 1,362 to 1,432 km, already held) and on 18 usable ISIS-1 ionograms of 1969, because the ISIS-1 passes at 900 to 1,400 km are in 1969 and a listing of that year could be read only after repeated failures, within the 20 MB approved.  The method, the numbers and the limits are in `docs/wp12-isis1-census.md` (study `wp12_isis_noise_bands`, pin `data/reference/wp12_p4_isis_census`).  The no-go on an absolute level stands: the census is an occurrence, an upper bound on natural bands, not a level.

## Hartz (1969) read, 31 December 2026

`Dissertation\References\Hartz1969.pdf` (T. R. Hartz, Radio noise levels within and above the ionosphere, Proc. IEEE 57(6), 1042-1050,
doi 10.1109/PROC.1969.7150; the BibTeX entry `Hartz1969` was checked against the document and Crossref: authors, title, volume, issue,
pages and year agree).  Read in full (11 pages).  The TV subsection is `sec:hartz`.

**What it contains.**  Alouette II receiver (0.1 to 15 MHz, 40 kHz bandwidth, dipoles of 23 and 73 m tip to tip, AGC time constants 0.50 s
and 0.11 s below 2 MHz, p. 1042).  The galactic spectrum of his Fig. 4 (p. 1046) is an antenna noise temperature from passes near the north
galactic pole, at low local density (below 100 cm^-3, upper hybrid frequency below about 0.5 MHz), preflight calibration only, scaling
uncertainty below +-1.5 dB and +-2.0 dB below about 0.9 MHz, an aperture of about 2 pi sr (p. 1045).  The abstract says 0.8 to 12 MHz; the
curve begins near 0.56 MHz.  For the noise bands below the upper hybrid frequency only relative intensities are given, because of antenna
impedance uncertainties (p. 1047).

**Fig. 4 read by eye.**  400 dpi render, axes calibrated on the printed ticks (x: 0.2 to 20 MHz at 808 px per decade; y: 1e5 to 1e9 K at
400 px per decade), curve centre read in the pixel column of each frequency: 2.5e7 K at 0.56 MHz, 2.4e7 K at 0.62 MHz, 1.8e7 K at 1.0 MHz,
1.7e7 K at 1.04 MHz (error about +-8 %, +-0.35 dB, against his own +-1.5 to +-2.0 dB).

| f (MHz) | Hartz (K) | Wind central (K) | Franklin and MacLean law (L2 default, K) | Hartz / Wind | Hartz / F and M |
|---|---|---|---|---|---|
| 0.28, 0.33, 0.43 | no data | 1.54e7, 1.43e7, 1.45e7 | 5.41e7, 4.33e7, 3.11e7 | | |
| 0.62 | 2.4e7 | 1.80e7 (budget 1.34e7 to 5.58e7) | 1.90e7 | +1.3 dB | +1.0 dB |
| 1.04 | 1.7e7 | 1.69e7 (budget 1.27e7 to 5.21e7) | 9.75e6 | +0.0 dB | +2.4 dB |

No unit conversion is needed for the table: both are in kelvin.  The identification of his antenna noise temperature with the equivalent
sky temperature of the Wind chain is an assumption (the paper defines it no further).  My extrapolation of his curve to 0.33 MHz (slopes
-0.42 to -0.58 in log T over log f from 2.5e7 K at 0.56 MHz) gives 3.1e7 to 3.4e7 K: the upper edge of the adopted range, above the Wind
central floor of 1.43e7 K, and below the 4.33e7 K of the L2 default.

**Noise bands.**  (1) A smooth band from about 0.1 MHz up to just below the gyrofrequency, up to 80 dB above receiver threshold, strongest
near 55 and 75 degrees invariant latitude at 0.2 MHz and low at low latitudes (pp. 1047 and 1048, Fig. 6); cyclotron emission of electrons
of a few keV.  One absolute estimate, about 1e-17 W m^-2 Hz^-1 at 0.2 MHz, probably not exceeded more than 10 % of the time at polar latitudes
(p. 1048).  As an equivalent temperature, T = S lambda^2 / (2 k Omega) with lambda = 1499 m, k = 1.381e-23 J/K, Omega = 2 pi sr (unpolarised,
filling the aperture): 1.3e11 K, 36 to 41 dB above 1.1e7 to 3.3e7 K and 39 dB above the Wind floor at 0.28 MHz; an order of magnitude only
(my conversion, his galactic aperture, 0.2 and not 0.33 MHz).  (2) A band that peaks between 1.0 and 1.5 MHz at all latitudes and times, up to
60 dB above threshold, tracking the local density, possibly a spacecraft interaction, not above 2 MHz (p. 1048).  (3, 4) Bands at the plasma and
upper hybrid frequencies, up to 80 dB (pp. 1048 and 1049).  Sporadic narrow signals above the upper hybrid frequency, including the second
harmonic of the gyrofrequency without the sounder transmitting (Fig. 3(c), p. 1049).

**What it changes and confirms.**
* The no-go on an absolute level below 0.6 MHz stands: no galactic value below 0.56 MHz, and no absolute level for the bands but the one
  estimate above.
* The adopted range of 1.1e7 to 3.3e7 K at 0.33 MHz is not contradicted; his curve points to its upper half (5 m dipole risk side).
* At 1.04 MHz the L2 default (Franklin and MacLean law as coded) is 2.4 dB below both Hartz and the Wind central floor, a little outside the
  +-2 dB Franklin and MacLean quote for 0.6 to 14 MHz.  The V3 replication has not run and is the place to resolve it.  It does not touch the
  band edge; a noise budget at 1 MHz from the default is about 2.4 dB optimistic.
* A natural polar emission below the gyrofrequency (band 1) is a further supply of loss at the bottom of the band that the sky range does
  not cover, and it is not in the AKR numbers.  Not quantified as a loss; for SCI-28.
* The census tag "on the gyro ladder" cannot be read as "sounder stimulated": Hartz sees the second harmonic of the gyrofrequency without
  the sounder.  The off-ladder count is not affected.
* The fixed 0.90 to 0.98 MHz interval resembles his band (2) in being present at all latitudes, but his maximum is at 1.0 to 1.5 MHz, on
  another satellite and receiver: a lead, not an identification; the test needs the plasma frequency of each ionogram.
* AKR is not mentioned (identified later) and no occurrence rate is given, so nothing to set against `wp12_p3_akr_availability`.
