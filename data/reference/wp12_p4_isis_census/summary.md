# wp12_isis_noise_bands

Census of intense noise bands on ISIS ionograms near 1400 km, by region, band segment and year

Status: **implemented**.  Work packages: WP12.  Claims: C1.  Requirements: SCI-20, SCI-28.

WP12 P4: CENSUS OF INTENSE NOISE BANDS ON ISIS IONOGRAMS NEAR THE SOUNDER'S ALTITUDE
164 ionograms in 68 passes between 900 and 1432 km (ISIS-1 18, ISIS-2 146); by year group {'1969 to 1970 (ISIS-1)': 18, '1975 to 1978': 112, '1979': 34}; by region {'auroral': 46, 'mid-latitude': 52, 'equatorial': 66}.  Left out: {'unreadable': 0, 'outside_altitude': 9, 'no_frequency_axis': 7}.
Andrew's request named ISIS-1.  ISIS-1 is at 900 to 1400 km on the legs of its orbit, which in the station listings read for this census (Ottawa and Quito) fall in 1969; the listings of 1969 are large (the Ottawa one is 5.4 MB for 29,696 ionograms) and, with the 20 MB the work was allowed to fetch, only 18 ISIS-1 ionograms in the window could be taken, chosen from the listing and the ISIS-1 profile file by position.  The rest of the census, 146 ionograms, is ISIS-2 (1362 to 1432 km), which was already held for WP6.  An altitude of 1360 to 1430 km is inside the 1400 km class of the sounder and above its 900 km class: the census supports the occurrence of bands at about 1400 km and says nothing at 900 km.
320 bands; 52 % of them centred within 15 % of n times the gyro-frequency (n = 1 to 5): sounder-stimulated resonances.
OCCURRENCE MEANS enhanced receiver output over the full range scale in a frequency segment, on film of unknown transfer curve.  It is an upper bound on natural bands and not a level; nothing here is a field strength or a brightness temperature.
Share of ionograms with a band off the gyro ladder and the fixed intervals (class 1 or more), all regions, Wilson 95 % interval (the share with a band off the ladder alone is in the occurrence table):
  1969 to 1970 (ISIS-1): 0.1-0.33 MHz 11 % [3, 33] (n=18); 0.33-0.6 MHz 17 % [6, 39] (n=18); 0.6-1.04 MHz 11 % [3, 33] (n=18); 1.04-1.2 MHz 11 % [3, 33] (n=18)
  1975 to 1978: 0.1-0.33 MHz 10 % [6, 17] (n=112); 0.33-0.6 MHz 17 % [11, 25] (n=112); 0.6-1.04 MHz 47 % [38, 57] (n=112); 1.04-1.2 MHz 36 % [27, 45] (n=112)
  1979: 0.1-0.33 MHz 3 % [1, 15] (n=34); 0.33-0.6 MHz 3 % [1, 15] (n=34); 0.6-1.04 MHz 24 % [12, 40] (n=34); 1.04-1.2 MHz 32 % [19, 49] (n=34)
Frequency intervals covered by a band in at least half of the ionograms (a fixed feature, not natural): 1969 to 1970 (ISIS-1): none; 1975 to 1978: 0.90-0.98 MHz (60 %); 1979: none
The next step, not done here: a plasma-frequency mask for every ionogram (TOPIST or a profile), hand checks of the bands that remain, and about 100 to 150 MB of ionograms.

---

Run 2026-12-31T15:42:15+00:00.  Provenance is in `manifest.json` next to this file.  Rerunning `tss study wp12_isis_noise_bands` from the same commit and the same configuration reproduces it.
