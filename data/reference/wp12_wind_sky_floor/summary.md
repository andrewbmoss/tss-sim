# wp12_wind_sky_floor

Quiet sky floor 0.25-1 MHz from Wind/WAVES RAD1 (Hillan chain, SP channel, L3 spin-phase term)

Status: **implemented**.  Work packages: WP12.  Claims: C1.  Requirements: SCI-20.

Wind/WAVES RAD1 quiet floor, 122 days (L2 SP channel, 5th percentile, quiet days per frequency).

Era A (before 4 Aug 2000), absolute chain, no Cane or Novaco and Brown input.  `lowest` is kappa L_eff^2 = 10472 m^2, `highest` is 4654 m^2 (factor 2.25).  Medians over days, K:

| f (MHz) | days | lowest | highest | Cane | Novaco and Brown | Franklin and MacLean | tau (quiet) | era C scaled |
|---|---|---|---|---|---|---|---|---|
| 0.280 | 6 | 1.54e+07 | 3.46e+07 | 2.76e+07 | 8.89e+06 | 5.41e+07 | 0.051 | 3.23e+07 |
| 0.332 | 9 | 1.43e+07 | 3.21e+07 | 2.57e+07 | 1.20e+07 | 4.33e+07 | 0.066 | 2.40e+07 |
| 0.428 | 11 | 1.45e+07 | 3.26e+07 | 2.31e+07 | 1.63e+07 | 3.11e+07 | 0.114 | 1.83e+07 |
| 0.624 | 20 | 1.80e+07 | 4.04e+07 | 1.97e+07 | 1.94e+07 | 1.90e+07 | 0.152 | 1.89e+07 |
| 1.040 | 25 | 1.69e+07 | 3.80e+07 | 1.60e+07 | 1.65e+07 | 9.75e+06 | 0.135 | 1.62e+07 |

Scale the models need: era A 10583 m^2 against the physical maximum 10472 m^2; era C 3734 m^2 (L_eff 29.9 m for the unpolarised kernel; Hillan et al. find 27 to 30 m).

Budget of the era A floor (central value at the lowest kappa L_eff^2; low and high edges include the kernel bound):

| f (MHz) | central (K) | low (K) | high (K) |
|---|---|---|---|
| 0.280 | 1.54e+07 | 1.14e+07 | 4.59e+07 |
| 0.332 | 1.43e+07 | 1.10e+07 | 4.26e+07 |
| 0.428 | 1.45e+07 | 1.11e+07 | 4.38e+07 |
| 0.624 | 1.80e+07 | 1.34e+07 | 5.58e+07 |
| 1.040 | 1.69e+07 | 1.27e+07 | 5.21e+07 |

After the breaks the floor is the era A floor times 0.321 plus 9.22e-16 V^2/Hz (6.1 times the receiver noise), flat in frequency, to 4.3 percent rms over 0.33 to 1.04 MHz.  The S to SP ratio at 0.33 MHz is 1.12 before and 1.23 after, so the extra power is correlated between X and Z: it is not sky.  The scaled floors after the breaks therefore carry that power below about 0.5 MHz and the era A floor is the primary result.

At 0.33 MHz the quiet floor is 1.43e+07 K at the lowest kappa L_eff^2 (median of 9 days), 0.56 of Cane and 1.19 of Novaco and Brown.  With the budget the sky is between 1.10e+07 K and 4.26e+07 K; the P1 bracket was 1e+07 to 4e+07 K.  Over the 12 choices of percentile and quiet-day cut the central value runs 1.35e+07 to 1.60e+07 K.  The kernel bound is one-sided: the chain cannot give less than the central value unless the calibration is high, and non-Galactic power only adds, so a sky below the central value needs the calibration terms of the budget, not noise.

Sky-dominance margin at 0.33 MHz (dB) at the low, central and high edges of that range, as in `sky_noise_bracket`:

* 5 m dipole: -3.3, -2.1, +2.6
* 10 m dipole: +5.2, +6.4, +11.1

Below 250 kHz the quasi-thermal noise and the receiver make the floor an upper limit on the sky; above it the floor is the sky less whatever non-Galactic power is left in the 5th percentile.  The L2 samples are at a fixed spin phase, so each level carries the spin-phase term in the budget; the L3 flux is not used.

---

Run 2026-12-26T19:11:22+00:00.  Provenance is in `manifest.json` next to this file.  Rerunning `tss study wp12_wind_sky_floor` from the same commit and the same configuration reproduces it.
