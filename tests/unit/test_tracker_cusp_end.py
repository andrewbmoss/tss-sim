"""``cusp_end`` (tracker, off by default): end the O trace where it leaves the cusp curve."""

from __future__ import annotations

import numpy as np

from tss.l3_signal import tracker as tk


def _cusp(f_hz, fo_hz=6.0e6, a_m=300.0e3, b_m=40.0e3):
    return a_m + b_m * tk._cusp_shape(np.asarray(f_hz) / fo_hz)


def _trace(n_true=16, ghost=None, fo_hz=6.0e6):
    f = np.linspace(3.0e6, 0.985 * fo_hz, n_true)
    r = _cusp(f, fo_hz)
    if ghost is not None:
        fg = f[-1] + np.arange(1, len(ghost) + 1) * 0.012 * fo_hz
        f = np.concatenate([f, fg])
        r = np.concatenate([r, np.asarray(ghost, float)])
    return f, r, np.zeros(f.size, dtype=np.int64)


def test_it_is_off_by_default_and_absent_from_the_settings_record():
    s = tk.TrackerSettings()
    assert s.cusp_end is False
    rec = tk.settings_record(s)
    assert not any(k.startswith("cusp_end") for k in rec)
    assert "cusp_end" in tk.settings_record(tk.TrackerSettings(cusp_end=True))


def test_a_trace_that_follows_the_curve_is_not_cut():
    f, r, q = _trace()
    assert np.isnan(tk.cusp_end(f, r, q, tk.TrackerSettings(cusp_end=True)))


def test_a_flat_ghost_run_after_the_cusp_is_cut_at_its_first_sample():
    f, r, q = _trace(ghost=[r_ + 0 for r_ in [362.0e3] * 12])
    f_cut = tk.cusp_end(f, r, q, tk.TrackerSettings(cusp_end=True))
    assert f_cut == f[16]                      # the first sample past the last one on the curve


def test_a_falling_run_is_cut_too_and_a_rejected_sample_is_ignored():
    ghost = list(np.linspace(380.0e3, 340.0e3, 15))
    f, r, q = _trace(ghost=ghost)
    s = tk.TrackerSettings(cusp_end=True)
    assert tk.cusp_end(f, r, q, s) == f[16]
    q2 = q.copy()
    q2[16:] |= tk.Q_REJECTED                   # already cut by an earlier step: nothing left to cut
    assert np.isnan(tk.cusp_end(f, r, q2, s))


def test_noise_on_the_curve_within_the_rms_limit_does_not_cut():
    rng = np.random.default_rng(3)
    f, r, q = _trace(n_true=20)
    r = r + rng.normal(0.0, 1.5e3, r.size)
    assert np.isnan(tk.cusp_end(f, r, q, tk.TrackerSettings(cusp_end=True)))


def test_too_few_samples_leave_the_trace_alone():
    f, r, q = _trace(n_true=5)
    assert np.isnan(tk.cusp_end(f, r, q, tk.TrackerSettings(cusp_end=True)))


def test_the_window_fit_agrees_with_the_tracker_cusp_fit():
    f, r, _ = _trace(n_true=8)
    a = tk._cusp_fit_window(f, r, fo_hint_hz=None)
    b = tk._cusp_fit_once(f, r, fo_hint_hz=None, n_top=8)
    assert a is not None and b is not None
    assert abs(a["fo_hz"] - b["fo_hz"]) / b["fo_hz"] < 1e-12 and abs(a["rms_m"] - b["rms_m"]) < 1e-6
