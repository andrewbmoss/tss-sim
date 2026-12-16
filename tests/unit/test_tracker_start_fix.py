"""The ``start_fix`` preset: a lone resonance read as the upper hybrid (``uh_start``), off by default."""

from __future__ import annotations

import math

import numpy as np

from tss.l3_signal import tracker as tr

FREQ = 338e3 * 1.05 ** np.arange(50)
N_R = 300


def _col(f_hz: float) -> int:
    return int(np.argmin(np.abs(FREQ - f_hz)))


def _noise(seed: int = 3) -> np.ndarray:
    rng = np.random.default_rng(seed)
    return np.minimum(10 * np.log10(rng.exponential(size=(FREQ.size, N_R))), 6.0)


def _priors(lines_hz, f_h_hz, *, on: bool, trace_from_hz: float | None = None):
    img = _noise()
    streak = np.zeros(FREQ.size, dtype=bool)
    for f in lines_hz:
        streak[_col(f)] = True
        img[_col(f), :] = 30.0
    if trace_from_hz is not None:
        for i in range(_col(trace_from_hz), FREQ.size):
            if not streak[i]:
                img[i, 150] = 25.0
    s = tr.TrackerSettings(uh_start=bool(on))
    return tr.onboard_priors(FREQ, img, streak, f_h_hz, s.grid_m, s)


def test_a_lone_upper_hybrid_line_is_read_back_to_f_n():
    f_n, f_h = 800e3, 400e3
    f_uh = math.hypot(f_n, f_h)
    off = _priors([f_uh], f_h, on=False)
    assert off["f_n_method"] == "resonance" and off["f_n_hz"] == FREQ[_col(f_uh)]
    on = _priors([f_uh], f_h, on=True)
    assert on["f_n_method"] == "resonance_uh"
    assert abs(on["f_n_hz"] - f_n) / f_n < 0.05
    assert on["f_x_hz"] == 0.5 * f_h + math.sqrt(0.25 * f_h**2 + on["f_n_hz"] ** 2)


def test_it_reads_the_upper_hybrid_above_the_trace_floor():
    """The upper hybrid lies above the lowest persistent trace, so the floored rule drops it."""
    f_n, f_h = 1100e3, 1080e3
    f_uh = math.hypot(f_n, f_h)
    off = _priors([f_uh], f_h, on=False, trace_from_hz=1350e3)
    assert off["f_n_method"] == "trace_floor"
    on = _priors([f_uh], f_h, on=True, trace_from_hz=1350e3)
    assert on["f_n_method"] == "resonance_uh" and abs(on["f_n_hz"] - f_n) / f_n < 0.05


def test_a_visible_pair_is_left_alone():
    f_n, f_h = 800e3, 600e3
    lines = [f_n, math.hypot(f_n, f_h)]
    off, on = _priors(lines, f_h, on=False), _priors(lines, f_h, on=True)
    assert on["f_n_hz"] == off["f_n_hz"] == FREQ[_col(f_n)] and on["f_n_method"] == off["f_n_method"]


def test_a_line_whose_partner_would_hide_in_a_gyro_column_is_left_alone():
    f_h = 600e3
    f_n = math.sqrt(3.0) * f_h  # then f_UH = 2 f_H, a column the gyroharmonic hides
    off, on = _priors([f_n], f_h, on=False), _priors([f_n], f_h, on=True)
    assert on["f_n_method"] == "resonance" and on["f_n_hz"] == off["f_n_hz"]


def test_a_gyro_column_near_the_partner_leaves_the_reading_ambiguous():
    """Where f_UH would be if the line were f_N lies a column from a gyroharmonic, the two readings cannot be told apart."""
    f_h = 500e3
    line = float(FREQ[20])  # 897 kHz; its partner, 1027 kHz, is 38 kHz from the 2 f_H column
    off, on = _priors([line], f_h, on=False), _priors([line], f_h, on=True)
    assert on["f_n_method"] == "resonance" and on["f_n_hz"] == off["f_n_hz"]


def test_a_second_harmonic_just_outside_the_gyro_mask_is_not_the_upper_hybrid():
    """18 kHz from 2 f_H the line is beyond the mask (14 kHz) but within two steps of it (28 kHz): a harmonic."""
    f_h = 280e3
    line = float(FREQ[11])
    off, on = _priors([line], f_h, on=False), _priors([line], f_h, on=True)
    assert off["f_n_hz"] == line and on["f_n_method"] == "resonance" and on["f_n_hz"] == line


def test_a_line_below_the_gyrofrequency_cannot_be_the_upper_hybrid():
    off, on = _priors([500e3], 900e3, on=False), _priors([500e3], 900e3, on=True)
    assert on["f_n_method"] == "resonance" and on["f_n_hz"] == off["f_n_hz"]


def test_a_trace_below_the_reading_refuses_it():
    f_h = 600e3
    off = _priors([1600e3], f_h, on=False, trace_from_hz=900e3)
    on = _priors([1600e3], f_h, on=True, trace_from_hz=900e3)
    assert on["f_n_hz"] == off["f_n_hz"] and on["f_n_method"] == off["f_n_method"] == "trace_floor"


def test_the_start_check_keeps_the_reading_far_below_the_first_echo():
    pri = {"f_n_hz": 400e3, "f_n_method": "resonance_uh", "f_h_hz": 1000e3}
    range_o = np.where(FREQ >= 1500e3, 500e3, np.nan)
    out = tr.check_start(pri, FREQ, range_o, tr.TrackerSettings())
    assert out["f0_check"] == "kept" and out["f_n_hz"] == 400e3


def test_the_switch_is_on_by_default_and_off_with_uh_start_false_or_legacy():
    s = tr.TrackerSettings()
    assert s.uh_start is True and tr.settings_record(s)["uh_start"] is True
    assert not {k for k in tr.settings_record(tr.TrackerSettings(preset="start_fix")) if k.startswith(("ledge_", "extend_"))}
    for off in (tr.TrackerSettings(uh_start=False), tr.TrackerSettings(preset="legacy")):
        assert off.uh_start is False and "uh_start" not in tr.settings_record(off)
    assert tr.TrackerSettings(preset="start_fix").uh_start is True
    assert tr.TrackerSettings(preset="low_start").uh_start is True and tr.TrackerSettings(preset="low_start").extend_low is True
