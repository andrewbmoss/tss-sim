# Receive-null scan (candidate C4): the signal-level study

WP5, claim C3, requirement SCI-15.  Study `wp5_null_scan`, module
`src/tss/studies/wp5_null_scan.py`; estimators `src/tss/l3_signal/novel/null_scan.py`; tests
`tests/unit/test_null_scan.py`.  Status: **the fading-only block is run and pinned** (`data/reference/wp5_null_scan`, `--strict` at bde1ef1 from
a clean tree, 18 December 2026; Andrew approved the run on a decision card the same day).  The oscillator block
has not been run.  **Home: WP11** (G3 item 4A, accepted 21 December 2026; Andrew's card of 18 December had been 4B, keep
in WP5).  The study was written and pinned in WP5 because G3 asked for a pinned result on the re-baselined chain; it is now
transferred to WP11 as its starting result.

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

## Result: the fading-only block (pin `wp5_null_scan`, 18 December 2026)

`tss study wp5_null_scan --out results/wp5_null_scan --strict`, defaults: dither +/-2 and +/-5 degrees at 0.05 Hz,
20 and 30 dB per sweep, decorrelation time none, 0.1, 0.5 and 1.0 s, 100 seeds, 1801 sweeps (40 s), tilt 0.5 degree,
attitude error 0 and a draw of 0.1 degree RMS (a constant pitch offset per job); no oscillator.  1,600 jobs, 0 failed,
116 s wall on 14 processes (0.77 s per job).  Drift error is `v_s sigma_a` with `v_s` = 7,600 m/s.  Files:
`null_scan_summary.csv` (one row per case and estimator), `wp5_null_scan_rows.csv.gz` (every estimate).

Kalman ML estimator, RMS drift error in m/s (the estimator is told the true SNR and decorrelation time):

| Dither | SNR per sweep | no fading | 0.1 s | 0.5 s | 1.0 s |
|---|---|---|---|---|---|
| +/-2 deg | 20 dB | 13.2 | 25.2 | 24.1 | 24.4 |
| +/-2 deg | 30 dB | 3.9 | 8.2 | 9.8 | 9.0 |
| +/-5 deg | 20 dB | 12.3 | 23.8 | 27.4 | 29.6 |
| +/-5 deg | 30 dB | 4.7 | 8.6 | 10.5 | 13.2 |

With the 0.1 degree attitude error the range over all 16 cases is 12.7 to 31.5 m/s (0 error: 3.9 to 29.6).

* **Against SCI-15.**  Accuracy goal 50 m/s and threshold 100 m/s.  The Kalman estimator meets the goal in all 32
  cells (largest 31.5 m/s).  The power estimator meets the goal in 18 of 32 cells and the threshold in 28 (largest
  105.9 m/s).  The coherent estimator meets the goal in 8 and the threshold in 11 (largest 385.5 m/s); its windows
  of half a decorrelation time are too short for the signal across the null.
* **Reproduction of the screening** (`Plans/wp5_screening/null_scan.py`, 24 November 2026): +/-2 degrees, 20 dB with
  fading: 24.1 to 25.2 m/s here against 23 to 26; at 30 dB with fading: 8.2 to 9.8 here against 8 to 9.  The
  screening's attitude figure, 13 m/s for 0.1 degree, shows as the step from 3.9 to 14.8 m/s at 30 dB without
  fading (quadrature of 3.9 and 13).  The production chain's fading and the screening's gain process agree.
* The mean pattern loss on an aligned dipole is -31.7 dB for +/-2 degrees and -24.1 dB for +/-5 degrees; the gain
  power per job is 0.62 to 1.52 of its mean before the rescaling to one.

### Limits of this result

1. **Constant tilt over the dwell.**  The study takes the wave normal at the platform as constant at the plate's tilt
   for 40 s, as a plane mirror gives.  The facet tier's extended plate is not a plane mirror: its group delay
   follows the plate's centre (159 us over the dwell), and the platform moves 304 km.  Whether the screening's
   constant tilt holds for a real extended layer is not tested.
2. **The estimators are told the truth.**  The decorrelation time and the SNR given to the Kalman estimator are the
   true ones.  A wrong decorrelation time or a residual Doppler (the screening's B2 and B3) is not run here.
3. **Not modelled:** the plasma's longitudinal field component, the O/X polarisation, the boom's dynamics, and any
   attitude error other than a constant offset; the receiver without the oscillator (INS-26), thermal noise and
   leakage; one scene (free space, 5 MHz, 500 km, a 400 km plate, tilt 0.5 degree) and one dither rate.
4. **The gain** is the chain's fading with the geometry phase divided out as an ideal demodulation and the range gate
   taken from the facet's own delay; the receive pattern and the noise are the screening's model.
5. **Attitude knowledge** is the dominant open term: 0.1 degree RMS costs 13 m/s on its own.
