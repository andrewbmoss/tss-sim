# aoa_options

Arrival-angle options for route three, against the drift requirement

Status: **implemented**.  Work packages: WP11.  Claims: C3, C5.  Requirements: SCI-15, SCI-27, INS-18.

Arrival-angle options for route three.  The rest of the route-one budget is 6.97 m/s, its largest total without fading with the sample clock and both chains on one reference (decision (hh), a Rev H item).  Requirement (deg, goal/threshold) by effective heading: {'90': (0.324, 0.701), '45': (0.459, 0.992), '15': (1.253, 2.71), '5': (3.722, 8.047), '2': (9.296, 20.096)}.  Per-sweep SNR the six-component sensor needs at 45 sweeps (dB): {'90': (28.4, 21.7), '45': (25.4, 18.7), '15': (16.7, 10.0), '5': (7.2, 0.5), '2': (-0.7, -7.4)}.  V6 calibration bias (deg rms): {'cal_tight': 0.142, 'cal_good': 0.285, 'cal_cassini': 0.653}.  Loops sky-noise limited above (MHz): {'0.3 m': 2.61, '0.5 m': 1.34, '1 m': 0.69, '2 m': 0.35}.

---

Run 2026-11-29T20:52:45+00:00.  Provenance is in `manifest.json` next to this file.  Rerunning `tss study aoa_options` from the same commit and the same configuration reproduces it.
