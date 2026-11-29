# route_one_tilt_map

Route one drift error against facet tilt, frequency, depth and range

Status: **implemented**.  Work packages: WP5.  Claims: C3.  Requirements: SCI-15.

Route one's tilt error is v_s mu_f sin(a)/mu_sat, confirmed by the forward model at
19 spot checks to within 0.66 %
(1 aliased at the 45 Hz drift-mode Nyquist limit,
0 declined).  Tolerable facet tilt over 106 grid points
(two profiles, 3 to 20 MHz, facet index 0.2 to 0.95; 1 with the power
envelope narrower than 4 sweeps, where the peak cannot be timed), linear sum with the random budget:
goal 0.29 to 1.70 deg without fading,
0.07 to 1.55 deg with fading at 0.5 s;
threshold 0.70 to 3.57 and
0.48 to 3.44 deg.

The random budget takes the oscillator with the sample clock and both chains on one
reference (decision (hh), a Rev H item): the residual measured at 3, 5 and 10 MHz
(0.031, 0.057, 0.101 m/s), interpolated linearly in frequency between them and above
10 MHz scaled from the 10 MHz value by f/10, the conservative side.

---

Run 2026-11-29T20:54:58+00:00.  Provenance is in `manifest.json` next to this file.  Rerunning `tss study route_one_tilt_map` from the same commit and the same configuration reproduces it.
