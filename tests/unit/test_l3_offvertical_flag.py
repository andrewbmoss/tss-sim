"""Phase A4 of the oblique-echo plan: the single-antenna INS-16 flag and the tilted-layer injector."""

from __future__ import annotations

import math

import numpy as np
from tests.unit.test_l1_offvertical import FREQ, _platform, _state

from tss.l1_propagation import offvertical as ov
from tss.l1_propagation.analytic import AnalyticPropagation
from tss.l3_signal.offvertical_flag import CUSP_SAMPLES, off_vertical_flag

F = np.linspace(1.0e6, 8.0e6, 64)
R = 300.0e3 + 10.0e3 * np.arange(64.0)


def test_a_smooth_rising_trace_is_not_flagged():
    v = off_vertical_flag(F, R)
    assert not v["flag"] and v["signatures"] == [] and v["first_affected_hz"] is None


def test_a_step_in_the_body_of_the_trace_is_flagged_as_a_jump():
    r = R.copy()
    r[40:] += 150.0e3
    v = off_vertical_flag(F, r)
    assert v["flag"] and v["signatures"] == ["jump"]
    assert math.isclose(v["first_affected_hz"], F[40], rel_tol=1e-9)


def test_a_step_at_the_cusp_is_the_ordinary_trace_and_is_ignored():
    r = R.copy()
    r[-2:] += 300.0e3
    assert not off_vertical_flag(F, r)["flag"]
    assert CUSP_SAMPLES == 3
    # Turning the exclusion off restores revision 1, which fired on the cusp.
    assert off_vertical_flag(F, r, cusp_samples=0)["flag"]


def test_a_falling_trace_is_flagged_and_a_short_dip_is_not():
    r = 2000.0e3 - 30.0e3 * np.arange(64.0)
    v = off_vertical_flag(F, r)
    assert v["signatures"] == ["falling"]
    r2 = R.copy()
    r2[30:33] = r2[30] - 5.0e3 * np.arange(3)
    assert "falling" not in off_vertical_flag(F, r2)["signatures"]


def test_non_positive_laminae_and_nan_samples():
    assert off_vertical_flag(F, R, profile_flags={"n_nonpositive_laminae": 2})["signatures"] == ["nonpositive"]
    r = R.copy()
    r[::3] = np.nan
    assert not off_vertical_flag(F, r)["flag"]
    assert not off_vertical_flag(F, np.full(F.size, np.nan))["flag"]


def test_the_trace_is_sorted_by_frequency_first():
    order = np.random.default_rng(0).permutation(F.size)
    assert off_vertical_flag(F[order], R[order]) == off_vertical_flag(F, R)


def test_tilting_a_vertical_tier_scales_range_and_absorption_by_cos_tilt():
    state, plat = _state(), _platform()
    base = AnalyticPropagation(modes=("O", "X")).echoes(state, plat, FREQ, np.random.default_rng(0))
    out = ov.tilt_vertical_echoes(base, 10.0)
    real = np.isfinite(base.group_delay_s)
    c = math.cos(math.radians(10.0))
    assert real.any()
    assert np.allclose(out.group_delay_s[real], base.group_delay_s[real] * c)
    assert np.allclose(out.absorption_db[real], base.absorption_db[real] * c)
    assert np.allclose(out.aoa_deg[real], 10.0)
    assert np.array_equal(np.isfinite(out.group_delay_s), real)


def test_the_injector_adds_a_wall_after_the_inner_generator_and_reports_rows():
    state, plat = _state(), _platform()
    base = AnalyticPropagation(modes=("O",)).echoes(state, plat, FREQ, np.random.default_rng(0))
    inj = ov.OffVerticalInjector(ov.BubbleWall(distance_m=50.0e3, scale_length_m=10.0e3, density_ratio=10.0))
    out = inj.augment(base, state, plat, FREQ, np.random.default_rng(1))
    assert out.freq_hz.size > base.freq_hz.size
    assert inj.last_report["offvertical_rows"] == out.freq_hz.size - base.freq_hz.size
