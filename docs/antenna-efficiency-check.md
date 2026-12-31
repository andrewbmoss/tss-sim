# Antenna efficiency below 1 MHz: what the held value changes

31 December 2026 (WP8, requested by Andrew).  A check of an effect, not a change: the default and every pin are as they were.

## Question

The WP8 transcription check found that the Python link budget (`tss.l2_instrument.linkbudget.Antenna`) holds the antenna
efficiency at its value at 1 MHz, -11.76 dB, below 1 MHz.  A small antenna keeps getting worse as the frequency falls, so
this could be optimistic at the lower band edge, 0.33 MHz.  How much does it change the results, in particular the WP7
closure cells and the WP12 band-edge verdict?

## Answer

It changes none of the pinned results, because neither of them uses that table.

* The instrument model (`BaselineInstrument`) takes the efficiency from the physical short-dipole model
  (`tss.l2_instrument.antenna.ShortDipole`) at the antenna length of the configuration: -46.1 dB at 0.33 MHz for 5 m,
  -37.6 dB for 10 m, -29.0 dB for 20 m and -20.4 dB for 40 m.  The WP7 sweeps (`scripts/wp7_p3_run.py`, configurations from
  `trade_space.configuration_text`) and every WP4 to WP6 campaign build their instrument this way.
* The WP12 band-edge SNR (`sky_noise_bracket.budget_snr_db`, used by `wp12_band_edge_working`) passes a `ShortDipole` to the
  link budget as both antennas, so it does not reach the table either.
* The table is reached only by the inherited defaults: `SounderConfig()` and `legacy_echo_db` (5 MHz, unaffected) and the
  `link_budget` study (pin `wp3_link_budget`).  The default ionosphere of that budget does not reflect below 1 MHz, so the
  pinned `snr_vs_frequency.csv` has no SNR (`nan`) at the 0.33 to 1 MHz rows, and the held value never enters a number.
  The pinned `instrument_snr_at_rmax.csv` uses the dipole model.

## Size of the effect where the table would be used

`scripts/antenna_efficiency_check.py` runs the band-edge geometry of the WP12 bracket (900 km, 1 W, F2 peak of
1e11 m^-3 at 300 km) with a profile that does reflect.  SNR in dB at 0.33, 0.5, 0.7 and 1.0 MHz:

| Antenna | 1e7 K sky | 4e7 K sky |
| --- | --- | --- |
| Table held (the code) | 58.2, 50.0, 44.6, 39.5 | 52.2, 44.0, 38.6, 33.4 |
| Table extrapolated along its line (MATLAB before the fix) | 56.0, 48.7, 43.9, 39.5 | 50.0, 42.6, 37.9, 33.4 |
| Dipole 5 m | 18.7, 18.9, 19.2, 19.3 | 15.9, 14.5, 13.8, 13.5 |
| Dipole 10 m | 31.2, 29.3, 28.5, 28.0 | 26.1, 23.5, 22.6, 22.1 |
| Dipole 20 m | 40.8, 38.1, 37.1, 36.6 | 34.9, 32.2, 31.1, 30.5 |
| Dipole 40 m | 49.5, 46.7, 45.5, 44.5 | 43.5, 40.7, 39.5, 38.4 |

Holding the value instead of extrapolating the line costs 2.2 dB of SNR at 0.33 MHz (0.7 dB at 0.7 MHz).  The difference to
the physical model is far larger, 36 to 40 dB for 5 m at 0.33 MHz, but it is a difference between two models and the
physical one is what the results use.  The held table is pessimistic against the 40 m dipole (at 1 MHz it is 5 dB lower)
and optimistic against the 5 m dipole (20 dB higher).

## Recommendation

1. Leave the default and the pins alone.  No WP7 closure cell and no WP12 verdict moves.
2. Do not use the legacy `Antenna` below 1 MHz.  Its docstring now says so (this change) and the Technical Volume
   states that the instrument uses the dipole model (`tv_vv.tex`, transcription paragraph).
3. Optional and not done: make `Antenna.efficiency_db` raise or warn below its first reference point, so that a future
   study cannot reach the held value silently.  It would change a behaviour that the MATLAB transcription pin and
   `wp3_link_budget` depend on, so it needs a decision.
