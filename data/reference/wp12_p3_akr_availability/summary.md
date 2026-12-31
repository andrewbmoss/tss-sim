# wp12_akr_availability

AKR-like emissions as an availability term, from the DEMETER statistics of Parrot et al. (2022)

Status: **implemented**.  Work packages: WP12.  Claims: C1.  Requirements: SCI-20, SCI-28.

AKR-like emissions as an availability term, from the DEMETER statistics of Parrot et al. (2022).  No data were fetched (DEMETER's archive needs a login).  Every number below is a lower bound for a sounder in a polar orbit, and the direction of each uncertainty is in the module docstring.

* **Event rate.**  2526 events in 115522 auroral-zone crossings: 2.19 % of crossings (2.49 % north, 1.89 % south), about 3.5 % of night crossings and 0.9 % of day crossings (night share read from Fig. 9).  Up to 3.7 % in a month (north, May).
* **Coverage limit.**  DEMETER recorded to 65 degrees geomagnetic latitude, which is an invariant latitude of 66.3 degrees at 660 km, where the histogram peaks (Fig. 10).  The rate is a lowest value.
* **Level.**  At 0.33 MHz the weakest and strongest events are 46 to 75 dB above the working floor (central, 1.45e+07 K; 47 to 76 dB at the low end and 42 to 72 dB at the high end), one axis against one axis.  Against Cane at 0.4 MHz it is +42 to +71 dB, where the memo's crude figure was +37 to +67 dB.  Order of magnitude: the waves are guided modes in a magnetised plasma, and a factor of 3 (5 dB) belongs to the axis alone.
* **Frequency.**  47 % of events peak at 0.33 to 0.6 MHz, 8 % at 0.6 to 1.04 MHz and 45 % below 0.33 MHz (Fig. 12, 252 events); the share that reaches a band is at least its peak share.
* **RRI.**  The quiet floor at 0.33 MHz is 0.062 uV/m in 5 kHz; against a minimum of 1 uV/m RRI is blind to it by 24 dB, and sees the events (12 to 354 uV/m in 5 kHz).  So RRI can give event statistics and not the floor.  The 1 uV/m is not checked against the instrument paper.
* **O1 (80 degrees), 900 km, 0.33 to 0.6 MHz, noise rise of 10 dB.**  4 crossings per orbit, 1.03 % of crossings, 0.04 to 0.16 % of the orbit's soundings (1 to 4 min per event).  With every segment counted, 0.07 to 0.27 %.  These are lowest values.
* **O2 (30 degrees).**  The orbit reaches an invariant latitude of 36 degrees; Fig. 10 shows no event below about 55, so the exposure is zero in these data (at most 5.2e-05 per crossing at 95 % confidence, rule of three).

Share of an orbit's soundings with an event above the floor in 0.33 to 0.6 MHz, lower bound, 1 to 4 min per event.  The 40 m echo is lost only above its threshold, so its share depends on how the events' power is spread (Parrot 2022 gives the range and not the distribution): the log-uniform value is the middle figure and the range runs from none (every event at its weakest) to all of them (every event at its strongest).

| orbit | crossings per orbit | 10 dB, and echo lost for 5 to 20 m | echo lost, 40 m (log-uniform) | 40 m, range |
|---|---|---|---|---|
| O1 900 km | 4 | 0.04 to 0.16 % | 0.03 to 0.13 % | 0.00 to 0.16 % |
| O1 1400 km | 4 | 0.04 to 0.14 % | 0.03 to 0.12 % | 0.00 to 0.14 % |
| 65 deg 900 km | 2 | 0.02 to 0.08 % | 0.02 to 0.06 % | 0.00 to 0.08 % |
| 55 deg 900 km | 2 | 0.02 to 0.08 % | 0.02 to 0.06 % | 0.00 to 0.08 % |
| O2 900 km | 0 | 0.00 to 0.00 % | 0.00 to 0.00 % | 0.00 to 0.00 % |
| O2 1400 km | 0 | 0.00 to 0.00 % | 0.00 to 0.00 % | 0.00 to 0.00 % |

Noise rise that takes the reference-geometry echo to 0 dB SNR at the working central floor (dB): 5 m 18.2, 10 m 29.9, 20 m 39.2, 40 m 47.9.  Events lie 46 to 75 dB above the floor at 0.33 MHz, so the echo is lost in every event for the 5, 10 and 20 m dipoles, and for the 40 m dipole in all events but those at the weak end of the range.

---

Run 2026-12-31T05:00:24+00:00.  Provenance is in `manifest.json` next to this file.  Rerunning `tss study wp12_akr_availability` from the same commit and the same configuration reproduces it.
