"""WP5 G3 4B: the receive-null scan estimators and the study ``wp5_null_scan`` (smoke trial).

No chain is run here: the estimators see a synthetic gain, and the study's settings and job list are checked.
"""

from __future__ import annotations

import math

import numpy as np
import pytest

from tss.l3_signal.novel import null_scan as N
from tss.studies import STUDIES
from tss.studies import wp5_null_scan as S


def test_study_registered() -> None:
    assert STUDIES["wp5_null_scan"].status == "partial"


def test_shape_has_its_null_at_the_wave_normal() -> None:
    assert N.shape(np.array([0.01]), 0.01)[0] == 0.0
    assert abs(N.shape(np.array([0.2]), 0.0)[0]) > 0.1


def test_estimators_recover_the_tilt_without_fading() -> None:
    rng = np.random.default_rng(3)
    t = np.arange(int(20 * N.REPETITION_HZ)) / N.REPETITION_HZ
    amp, alpha = math.radians(2.0), math.radians(0.5)
    beta = N.dither_angle(t, amplitude_rad=amp, rate_hz=0.05)
    v = N.voltages(N.gain_process(t.size, None, rng), beta, alpha, 40.0, rng)
    got = N.estimate(v, beta, snr_db=40.0, tau_c_s=None, lo_rad=-amp, hi_rad=amp)
    assert set(got) == set(N.ESTIMATORS)
    for name, est in got.items():
        assert abs(est - alpha) < math.radians(0.05), name


def test_attitude_offset_moves_the_estimate_by_that_offset() -> None:
    rng = np.random.default_rng(5)
    t = np.arange(int(20 * N.REPETITION_HZ)) / N.REPETITION_HZ
    amp, alpha, off = math.radians(2.0), math.radians(0.5), math.radians(0.1)
    beta = N.dither_angle(t, amplitude_rad=amp, rate_hz=0.05)
    v = N.voltages(N.gain_process(t.size, None, rng), beta, alpha, 40.0, rng)
    got = N.estimate(v, beta + off, snr_db=40.0, tau_c_s=None, lo_rad=-amp, hi_rad=amp, estimators=("kalman",))
    assert got["kalman"] - alpha == pytest.approx(off, abs=math.radians(0.03))


def test_unknown_estimator_refused() -> None:
    with pytest.raises(ValueError, match="unknown estimator"):
        N.estimate(np.ones(5, dtype=complex), np.zeros(5), snr_db=20.0, tau_c_s=None, lo_rad=-0.01, hi_rad=0.01,
                   estimators=("nonsense",))


def test_settings_and_jobs() -> None:
    with pytest.raises(ValueError, match="unknown wp5_null_scan keys"):
        S.settings({"wp5_null_scan": {"nonsense": 1}})
    s = S.settings({"wp5_null_scan": {"seeds": 3, "tau_c_s": ["none", 0.5], "amplitudes_deg": [2],
                                      "levels_db": [20]}})
    work = S.jobs(s)
    assert len(work) == 6
    assert len({j.job_id for j in work}) == 6
    assert S.Settings().oscillator is None
