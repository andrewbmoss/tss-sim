# route_one

Route one of C3: the overflight-time Monte Carlo and the drift error budget

Status: **implemented**.  Work packages: WP5.  Claims: C3.  Requirements: SCI-15, INS-09, INS-15, INS-26.

Route one measures the drift of a compact scatterer from the zero crossing of
its Doppler history and the peak of its echo power.  The reference case is a
plasma frequency at the spacecraft of 1.5 MHz, so the refractive index
there is 0.87 at 3 MHz, 0.95 at 5 MHz and
0.99 at 10 MHz.  Ranges are apparent ranges.

For a 2 km facet at 10 dB per sweep and 45 Hz the total drift error is
10.4 to 12.2 m/s without fading and
14.5 to 33.7 m/s with fading at a correlation time of
0.5 s, over 3 to 10 MHz and 500 to 1000 km.  The oscillator allocation of
INS-26 dominates the first figure and the overflight time dominates the second.

Those totals take the oscillator with no cancellation.  With the shared-reference
term, 0.031, 0.057 and 0.101 m/s at 3, 5 and
10 MHz (measured, wp5_oscillator_check), the total is
5.1 to 7.0 m/s without fading and
11.5 to 32.1 m/s with it.  The shared term assumes that the
sample clock and both chains share one reference (a Requirements Rev H item,
decision (hh)).

A fading case at 0.1 s is not run: read as the spacecraft's motion past random
scatter it is a patch about 14 km long at 5 MHz and 500 km, an
extended reflector (0.5 s is about 2.8 km).

The envelope is an ideal sinc, the signal-to-noise ratio is assumed, and the
fading model is a choice.  1000 trials per case, seed 20261006.

---

Run 2026-11-29T19:29:14+00:00.  Provenance is in `manifest.json` next to this file.  Rerunning `tss study route_one` from the same commit and the same configuration reproduces it.
