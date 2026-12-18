# Receive-null scan (candidate C4): the signal-level study

WP5, claim C3, requirement SCI-15.  Study `wp5_null_scan`, module
`src/tss/studies/wp5_null_scan.py`; estimators `src/tss/l3_signal/novel/null_scan.py`; tests
`tests/unit/test_null_scan.py`.  Status: **smoke trial only**.  The full study has not been run and waits
for Andrew's decision (G3 item 4B, 18 December 2026: the null-scan work stays in WP5 and needs a pinned
study on the re-baselined chain before WP5 closes).

## Why

Route one's tilt bias, `v_s mu_f sin(a) / mu_sat`, is what the tilt allowance of the TV (`c3tiltallow`)
bounds.  Rolling the spacecraft so that one dipole of the crossed pair looks to nadir in the orbit plane,
and dithering the pitch `beta`, puts the receive null on the wave normal when `beta = a`.  The per-sweep
voltage is `V_n = g_n sin(beta_n - a) cos(beta_n - a) + w_n`; the position of the null gives `a`, and the
drift error is `v_s sigma_a` with no plasma factor.

Earlier evidence is the screening of 24 November 2026 (`Dissertation/Plans/wp5_screening/null_scan.py`,
`docs/drift-mode.md` section 10): a pitch dither of +/-2 degrees at 0.05 Hz over a 40 s dwell at 45 Hz gives
23 to 26 m/s at 20 dB per sweep with fading and 8 to 9 m/s at 30 dB, for about 0.63 deg/s, 4 mN m and
13 mN m s with I = 1.2 kg m^2; an attitude knowledge error of 0.1 degree costs 13 m/s.  That script drew its
own gain process.  The study takes the gain from the production chain.

## What the study does

1. The scene is an extended plate (free space, 5 MHz, 500 km, 400 km long, tilted 0.5 degree along track).
2. The chain's L1 `facet` and L2 `receive_sequence` give the echoes with specular Rayleigh fading at the
   stated decorrelation time, and the oscillator at the INS-26 threshold if `oscillator` is set.
3. A range gate follows the facet's own group delay, and the per-sweep value is read from the faded and the
   bare record.  The gain `g_n` is their ratio: fading and oscillator phase, with the geometry phase divided
   out as an ideal demodulation, rescaled to unit mean power.
4. The null-scan voltage model and three estimators (coherent, power, Kalman ML) read the gated values.
   The estimators are told the SNR and the decorrelation time, and see the pitch angle plus an attitude error.

## What it does not do

* The plasma's longitudinal field and the O/X polarisation, and the boom's dynamics, are not modelled.
* The facet tier's extended plate is not a plane mirror: its group delay follows the plate's centre as the
  platform passes (3.336 ms at the normal, 3.481 ms at 20 s either side, a walk of about 145 us), so the
  wave normal at the platform is not at the tilt throughout.  The study takes it constant at the tilt, which
  is what a plane mirror gives.  Whether the screening's constant tilt over 40 s holds for a real extended
  layer is a question for the full study.
* The oscillator costs the receiver time that grows as the square of the sweep count (measured 18 December
  2026 with 14 jobs running: 6 s for 91 sweeps, 25 s for 181, 67 s for 271; some 55 minutes extrapolated to
  the 1801 sweeps of a 40 s dwell; on an idle machine 2.2, 8.1, 17.8 and 48.3 s for 91, 181, 271 and 451
  sweeps, exponent 1.93, so about 12 minutes extrapolated), against 1 s without it for 1801 sweeps.  The default is no oscillator.
  The reason has not been traced beyond `l2_instrument/impairments.py` (`tx_phase`, `_delayed`) and
  `leakage.py` (`leakage_signal`).

## Running

```
tss study wp5_null_scan --out results/wp5_null_scan --strict
tss study wp5_null_scan --out results/wp5_null_scan_smoke --set wp5_null_scan.seeds=10 \
    --set wp5_null_scan.amplitudes_deg=[2] --set wp5_null_scan.levels_db=[20] \
    --set wp5_null_scan.tau_c_s=[0.5] --set wp5_null_scan.attitude_errors_deg=[0]
```

## Smoke trial (18 December 2026, exploratory, not pinned, not to be cited)

One case, 10 seeds, no oscillator: dither +/-2 degrees at 0.05 Hz, 20 dB per sweep, `tau_c` 0.5 s, tilt 0.5
degree, 40 s dwell (1801 sweeps), attitude error 0.  Ten processes, `results/wp5_null_scan_smoke`.

| Estimator | RMS error, deg | RMS error, m/s | Median-based spread, deg |
|---|---|---|---|
| Kalman ML | 0.137 | 18.2 | 0.164 |
| power | 0.515 | 68.4 | 0.395 |
| coherent (windows of 11 sweeps) | 1.495 | 198.2 | 0.766 |

* Time: 0.78 s per job on average (0.70 to 0.85 s), 2.4 s for the 10 jobs, 6 s to prepare the scene (L1 and
  the bare record), 8.6 s wall.  The receiver with fading but no oscillator is 1 s of the job.
* The Kalman estimator's 18 m/s sits under the screening's 23 to 26 m/s for the same case; with 10 seeds the
  RMS has a relative uncertainty of about 22 %, so this agrees with it and says nothing more.  The coherent
  estimator is poor here because its window is half the decorrelation time (11 sweeps) and the signal
  across the null is small (mean pattern loss -31.7 dB on an aligned dipole).
* The measured gain power was 0.92 to 1.14 of its mean per 40 s draw; the gain is rescaled to unit power.
* The delay walk over the dwell was 159 us (the plate's centre, not a plane mirror); see above.
