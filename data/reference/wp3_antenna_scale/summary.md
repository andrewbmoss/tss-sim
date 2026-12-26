# antenna_scale

Price every practical antenna length against the band edge

Status: **implemented**.  Work packages: WP3.  Claims: C1.  Requirements: INS-01a, INS-01b, INS-10, INS-14.

A half-wave dipole resonant at the 0.33 MHz band edge is
454 m.  That is not deployable from a nanosatellite, so the trade is
over electrically short antennas and what their inefficiency costs.

Radiation efficiency was evaluated for 7 deployed lengths at
6 frequencies.  The loss is dominated by the matching coil rather than
by the conductor, and it falls on transmit alone, because receive efficiency
cancels from the SNR while the antenna temperature is sky-dominated.

The 5 m antenna is where sky dominance runs out.  Its efficiency at the band
edge is -46.1 dB, and its sky-dominance margin there is
+0.5 dB against 2.6e7 K and -2.5 dB against 1.3e7 K, the
bracket the requirement set uses.  At 0.6 MHz on the Franklin and MacLean sky
it is +7.1 dB.  The model is an optimistic bound (no bus mutual
impedance, no plasma sheath), so the receive-efficiency cancellation should not
be assumed for a 5 m antenna at the band bottom.

---

Run 2026-12-26T19:18:59+00:00.  Provenance is in `manifest.json` next to this file.  Rerunning `tss study antenna_scale` from the same commit and the same configuration reproduces it.
