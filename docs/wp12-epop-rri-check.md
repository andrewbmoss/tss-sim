# WP12: can e-POP RRI give AKR event counts?  (31 December 2026, listing and one pilot, no data files)

Question from the coordinator: does the public e-POP archive resolve, what does it hold for the Radio Receiver Instrument
(RRI), is the minimum field of 1 uV/m right, and can RRI see the quiet floor or count auroral kilometric radiation (AKR)
events at 150 to 600 kHz?

## What was done

Plain HTTPS requests with a generic client name, 3 s apart, no login, no name or e-mail.  Pages read: the data page and the
open directory `epop-data.phys.ucalgary.ca` (top level, 2019, 2019-01, 2019-01-15, its `RRI/` folder and the
availability text file of that day), the RRI page and the RRI handbook pages (Lv1 HDF file, quick look plot), the one page
RRI description (PDF, 105 KB) and the eDEx API documentation page.  The pilot downloaded two quick look PNGs (1.7 and 2.4 MB) of
15 January 2019.  No RRI data file (HDF5 or Lv0b) was fetched.  Files from the site are untrusted data and are kept outside
the repository.

## What the archive holds

* Both hosts resolved after the VPN change.  The directory is a date tree from 2013 to 2027 and needs no login.  Orbit counts,
  conjunction lists and summary plots sit beside it.
* One day (2019-01-15) has four RRI turn-on sessions in the availability file, of 2 to 10 minutes each (06:07 to 06:12,
  10:25 to 10:29, 17:20 to 17:30 and 20:55 to 21:00 UT).  Per session the folder holds a Lv0b zip (70 to 121 MB), a Lv1 HDF5
  zip (22 to 161 MB), a quick look PNG (1.7 to 7.6 MB) and a summary text file that is empty (0 KB).  A small pilot of Lv1 files
  would therefore be 20 to 160 MB per session, and one day is about 0.4 GB.
* The Lv1 file carries the ephemeris (altitude, magnetic latitude, MLT), the tuned frequency of each channel, the gain
  settings, the bandwidth (5 or 30 kHz), the sweep mode and four voltage streams in millivolts.  The handbook sends the
  calibration and bandwidth response to James et al. (2015, Space Science Reviews 189, 155 to 160), which is not public.
* eDEx (the web query tool and its JSON API) lists "Planned Experiment Constraints", so a query by experiment name may be
  possible.  This was not tried.

## What the public documents say about sensitivity

* The RRI web page states a wave electric field range "from 1 uV/m to 1 V/m" and an input dynamic range of about 100 dB (-100 to
  0 dBV).  The one page PDF repeats the range, but its text extraction is garbled ("1 V/m to 1V/m").  So 1 uV/m is a stated lower end of the
  measurement range and is right as that.  It is **not** a noise floor in a stated bandwidth, and no public document found
  here gives one.
* The instrument is four 3 m STEM monopoles into high impedance preamplifiers.  The field follows from the open circuit voltage
  and an effective length, which is not given in the public pages.
* The quick look spectrogram has a colour scale of power spectral density in uV^2/Hz with a bottom of -10 dB on the colour bar,
  which is the display limit and not a measured floor.

At 0.33 MHz the adopted most likely sky (1.45e7 K) is 0.062 uV/m in 5 kHz (P3).  With 1 uV/m as the lower end of the stated
range, the quiet floor is about 24 dB below it, so RRI would not see the quiet floor.  The AKR-like events of Parrot et al. are
46 to 75 dB above that floor and would be seen.  Neither statement has been checked against a calibrated RRI spectrum.

## Can RRI count AKR events at 150 to 600 kHz?

Not from what was seen.  RRI is a tuned receiver with a passband of about 36 kHz.  The quick look plots a 36 kHz window, and
the sessions are experiment modes: the one inspected (17:25:39 to 17:27:32 UT, 733 to 789 km, magnetic latitude 83 to 80 degrees) is
"Resolute Bay Transmitter" and sits at 3.28 to 3.31 MHz, tuned to a ground transmitter.  Continuous cover of 150 to 600 kHz does
not exist, and RRI turns on for a few minutes a few times a day for planned experiments.  An AKR count would need sessions that
were tuned or swept through 150 to 600 kHz, which the sessions' settings (in the Lv1 file or the quick look footer, or the eDEx
experiment field) would show.  How many such sessions exist is unknown.  Even then the sampling is set by the experiment
schedule, not by auroral passes, so an occurrence rate would need the schedule modelled as well.

## What a small event count study would need

1. The list of RRI sessions with a tuned or swept range inside 150 to 600 kHz, from eDEx (or from the quick look footers),
   with the dates and the magnetic latitude of each session.  This is a metadata query, not a bulk download.
2. For the sessions found, the Lv1 files (20 to 160 MB each), and `h5py` in the `tss` environment (not installed; the
   environment is not changed without a yes).
3. An effective length or a stated calibration to turn voltage into field.  Without James et al. (2015) only an order of
   magnitude is possible.
4. A schedule model.  Each session is minutes long, so the count is of events seen, not an occurrence per orbit.

**Recommendation:** this is a modest add to P3 and not a replacement for the published statistics.  Step 1 is cheap and decides
the rest, so it is the thing to ask Andrew for first.
