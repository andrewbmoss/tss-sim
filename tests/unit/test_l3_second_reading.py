"""The second trace reading, used only by the depletion screen (WP6 P5)."""

from __future__ import annotations

import numpy as np
import pytest

from tss.l3_signal import second_reading as s


def _spectrum(peaks, n=2000, step=600.0, noise_db=-170.0):
    rng = np.arange(n) * step
    pw = np.full(n, noise_db)
    for r_m, db in peaks:
        k = int(round(r_m / step))
        pw[k - 2:k + 3] = noise_db + np.array([db - 9.0, db - 3.0, db, db - 3.0, db - 9.0])
    return rng, pw


def test_candidates_are_the_local_peaks_over_the_median_strongest_first():
    rng, pw = _spectrum([(150e3, 40.0), (90e3, 45.0), (152e3, 20.0), (400e3, 8.0)])
    mask = (rng > 140e3) & (rng < 160e3)
    got = s.column_candidates(rng, pw, mask)
    assert [round(c.range_m / 1e3) for c in got] == [90, 150]
    assert got[0].snr_db == pytest.approx(45.0) and not got[0].in_cfar and got[1].in_cfar
    assert got[1].centroid_m == pytest.approx(150e3, abs=300.0)


def test_every_feature_has_a_name_and_one_row_per_candidate():
    rng, pw = _spectrum([(150e3, 40.0), (90e3, 45.0)])
    cands = s.column_candidates(rng, pw, pw > -150.0)
    freq = 2.0e6 + 1.0e5 * np.arange(1, 6)
    o = np.array([60e3, np.nan, 150e3, 170e3, 200e3])
    nan = np.full(5, np.nan)
    F = s.column_features(1, cands, freq_hz=freq, o_range_m=o, x_range_m=nan, x_pred_m=nan, f0_hz=2.0e6)
    assert F.shape == (2, len(s.FEATURES)) and np.isfinite(F).all()
    assert s.column_features(1, [], freq_hz=freq, o_range_m=o, x_range_m=nan, x_pred_m=nan,
                             f0_hz=2.0e6).shape == (0, len(s.FEATURES))


def test_the_path_takes_the_continuous_candidate_over_a_slightly_better_far_one():
    ranges = [np.array([100e3]), np.array([120e3, 600e3]), np.array([140e3])]
    scores = [np.array([3.0]), np.array([1.0, 1.5]), np.array([3.0])]
    got = s.best_path(scores, ranges, lam=1.0, scale_m=40e3, cap=3.0, none_cost=1.0, down=1.0)
    assert got == [0, 0, 0]
    free = s.best_path(scores, ranges, lam=0.0, scale_m=40e3, cap=3.0, none_cost=1.0, down=1.0)
    assert free == [0, 1, 0]


def test_a_sounding_whose_candidates_all_score_badly_is_left_unread():
    ranges = [np.array([100e3]), np.array([120e3]), np.array([140e3])]
    scores = [np.array([3.0]), np.array([-6.0]), np.array([3.0])]
    assert s.best_path(scores, ranges, lam=0.5, scale_m=40e3, cap=3.0, none_cost=1.0, down=1.0) == [0, None, 0]


def test_the_installed_model_matches_the_features():
    model = s.load_model()
    n = len(s.FEATURES)
    assert model["features"] == list(s.FEATURES)
    assert np.shape(model["w1"])[0] == n and len(model["mu"]) == n and len(model["sd"]) == n
    assert set(model["signatures"]) == {"late_hz", "slope_m_per_hz", "window"}
    assert set(model["path"]) == {"lam", "scale_m", "cap", "none_cost", "down"}
    assert model["training"]["seeds"] == [103, 104]


def test_without_a_start_or_a_trace_nothing_is_read():
    rng, pw = _spectrum([(150e3, 40.0)])
    freq = 2.0e6 + 1.0e5 * np.arange(1, 6)
    nan = np.full(5, np.nan)
    got = s.read_trace([(rng, pw, pw > -150.0)] * 5, freq_hz=freq, o_range_m=nan, x_range_m=nan, x_pred_m=nan,
                       f0_hz=2.0e6)
    assert np.isnan(got).all()
    got = s.read_trace([(rng, pw, pw > -150.0)] * 5, freq_hz=freq, o_range_m=np.full(5, 150e3), x_range_m=nan,
                       x_pred_m=nan, f0_hz=None)
    assert np.isnan(got).all()
