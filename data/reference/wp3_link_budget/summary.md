# link_budget

SNR against frequency for the corrected sensitivity model

Status: **implemented**.  Work packages: WP3.  Claims: C1.  Requirements: INS-10, INS-14.

SNR was evaluated at 239 frequencies from 0.33 to 20.0 MHz
against the default sounder configuration, which is the inherited TISC point
design (300 km reflection, legacy antenna curve, 1 km cell at 5.6 MHz/s) and not
the instrument the campaigns fly.  Its numbers are kept for the attribution
below; they are not the INS-10 figure.

On the instrument (baseline_6u: 5 m dipole with the Balanis reactance, A1 sweep,
Hann window), the free-space SNR per range cell at INS-04's 1050 km is
27.8 dB median over the 159 steps,
23.8 dB at 5 MHz and
-4.6 dB at the band edge; it is at least 10 dB
above 1.26 MHz
(`instrument_snr_at_rmax.csv`; the reference_echo study has the full table).

On the inherited design, the median SNR per range cell is 38.5 dB and the minimum
over the band is 33.1 dB, against the 10 dB threshold of
INS-10.

At 5 MHz the sky temperature Franklin and MacLean measured in orbit is
1.25e+06 K.  The legacy model used 300 K, so the inherited analysis was
36.2 dB optimistic on that term alone.

Caveats.  Below 0.6 MHz the sky noise reference is an extrapolation rather than a
measurement, so the SNR reported there inherits that uncertainty.  WP12 exists to
close it, and the sky_noise study bounds it in the meantime.  Leakage is not
modelled in this study, so no INS-11 or INS-24 verdict may be taken from it.

---

Run 2026-12-26T19:19:01+00:00.  Provenance is in `manifest.json` next to this file.  Rerunning `tss study link_budget` from the same commit and the same configuration reproduces it.
