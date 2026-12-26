"""WP12 P2: the Wind/WAVES sky floor chain and day selection, on synthetic data (no network, no CDF files)."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date

import numpy as np
import pytest

from tss.studies import wp12_wind_sky_floor as sf


def test_kernel_range_is_the_documented_factor():
    assert sf.K_HIGH / sf.K_LOW == pytest.approx((4 * np.pi / 3) / (8 * np.pi / 9) * 1.5)      # 2.25
    assert sf.L_X_MIN_M == pytest.approx(40.82, abs=0.01)


def test_era_boundaries():
    assert sf.era(date(2000, 8, 3)) == "A"
    assert sf.era(date(2000, 8, 4)) == "B"
    assert sf.era(date(2002, 9, 24)) == "B"
    assert sf.era(date(2002, 9, 25)) == "C"


def test_chain_round_trips_a_known_sky():
    """Build the SP level that a known sky would give, run the chain, and recover the sky."""
    f = 5.0e5
    t_true = 2.0e7
    lam = sf.C_LIGHT / f
    i_true = 2 * sf.K_B * t_true / lam**2
    k_geom = sf.K_HIGH
    va2 = sf.Z0_OHM * k_geom * i_true
    r = 4.5
    psd = sf.V2_REC + sf.G_R1**2 * sf.GAMMA_X**2 * (1 + 1 / r**2) * (va2 + float(sf.qtn_v2hz(f)))
    assert float(sf.floor_temperature_k(psd, f, k_geometry=k_geom, r_sum=r)) == pytest.approx(t_true, rel=1e-12)


def test_qtn_is_small_above_a_quarter_megahertz_and_falls_as_f_cubed():
    assert float(sf.qtn_v2hz(2.5e5)) < 0.1 * 1.0e-15          # under a tenth of a typical floor
    assert float(sf.qtn_v2hz(1.0e5) / sf.qtn_v2hz(2.0e5)) == pytest.approx(8.0)


def test_temperature_scales_inversely_with_k_and_gain_squared():
    psd = 1.0e-14
    t1 = float(sf.floor_temperature_k(psd, 5e5, k_geometry=5000.0))
    t2 = float(sf.floor_temperature_k(psd, 5e5, k_geometry=10000.0))
    assert t1 / t2 == pytest.approx(2.0)
    hi = float(sf.floor_temperature_k(psd, 5e5, k_geometry=5000.0, g_r1=sf.G_R1 + sf.G_R1_SIGMA))
    assert hi < t1
    assert hi / t1 == pytest.approx((sf.G_R1 / (sf.G_R1 + sf.G_R1_SIGMA)) ** 2, rel=1e-3)


def test_novaco_brown_matches_the_values_used_in_the_analysis():
    t = sf.brightness_temperature_k(sf.novaco_brown_i(0.33e6), 0.33e6)
    assert 1.1e7 < float(t) < 1.3e7           # about 1.2e7 K at 0.33 MHz
    t1 = sf.brightness_temperature_k(sf.novaco_brown_i(1.04e6), 1.04e6)
    assert 1.5e7 < float(t1) < 1.8e7


def test_nearest_target_tolerance():
    assert sf.nearest_target_khz(148.0) == 150
    assert sf.nearest_target_khz(152.0) == 150
    assert sf.nearest_target_khz(1040.0) == 1040
    assert sf.nearest_target_khz(60.0) is None


@dataclass
class _L2:
    day: date
    freq_khz: np.ndarray
    psd_sp_v2hz: np.ndarray
    psd_s_v2hz: np.ndarray
    num: np.ndarray


@dataclass
class _L3:
    freq_khz: np.ndarray
    modulation_rate: np.ndarray


def _synthetic_day(quiet: bool, n: int = 400):
    rng = np.random.default_rng(3)
    base = np.array([3.0e-15, 3.5e-14])
    lvl = base[None, :] * (1 + 0.05 * rng.random((n, 2)))
    if not quiet:
        lvl[: n // 2] *= 5.0                                  # a burst-laden half day
    num = np.tile(np.arange(n)[:, None], (1, 2)).astype(float)
    num = np.vstack([num, num])                               # every sample duplicated, as in the files
    lvl = np.vstack([lvl, lvl])
    return _L2(date(1998, 6, 15), np.array([332.0, 1040.0]), lvl, lvl * 1.02, num)


def test_day_rows_accepts_a_quiet_day_and_rejects_a_burst_laden_one():
    l3 = _L3(np.repeat([332.0, 1040.0], 100), np.tile(np.linspace(0.04, 0.2, 100), 2))
    quiet = {r.f_khz: r for r in sf.day_rows(_synthetic_day(True), l3)}
    assert quiet[332].accepted and quiet[1040].accepted
    assert quiet[332].n == 400                                # duplicates dropped
    assert quiet[332].tau_quiet == pytest.approx(np.percentile(np.linspace(0.04, 0.2, 100), 25))
    burst = {r.f_khz: r for r in sf.day_rows(_synthetic_day(False), None)}
    assert not burst[332].accepted
    assert np.isnan(burst[332].tau_quiet)


def test_floor_must_clear_the_receiver_noise():
    d = _synthetic_day(True)
    d.psd_sp_v2hz[:] = 2.0e-16                                # barely above V_REC
    rows = sf.day_rows(d, None)
    assert rows and not any(r.accepted for r in rows)


def _rows(day, f_khz, p5_sp, ratio_s=1.0, n=3):
    return [
        sf.FloorRow(date(day.year, day.month, d), f_khz, 500, p5_sp, p5_sp * ratio_s, 1.1, 0.1, True)
        for d in range(1, 1 + n)
    ]


def test_after_break_fit_recovers_scale_and_flat_additive_term():
    fs = (332, 428, 484, 624, 804, 1040)
    p_a = {f: 2e-15 + 3e-14 * (f / 1040.0) ** 2 for f in fs}
    scale, b = 0.33, 8.0e-16
    rows = []
    for f in fs:
        rows += _rows(date(1998, 6, 15), f, p_a[f])
        rows += _rows(date(2009, 6, 15), f, b + scale * (p_a[f] - sf.V2_REC))
    fit = sf.after_break_additive_fit(rows, "C")
    assert fit is not None
    assert fit["scale"] == pytest.approx(scale, rel=1e-6)
    assert fit["b_v2hz"] == pytest.approx(b, rel=1e-6)
    assert fit["b_over_v2_rec"] == pytest.approx(b / sf.V2_REC)
    assert fit["rms_relative_residual"] < 1e-9


def test_after_break_fit_needs_enough_frequencies():
    rows = _rows(date(1998, 6, 15), 332, 3e-15) + _rows(date(2009, 6, 15), 332, 2e-15)
    assert sf.after_break_additive_fit(rows, "C") is None


def test_s_over_sp_ratio_by_era():
    rows = _rows(date(1998, 6, 15), 332, 3e-15, ratio_s=1.12) + _rows(date(2009, 6, 15), 332, 2e-15, ratio_s=1.23)
    out = sf.s_over_sp_by_era(rows)
    assert out["A"]["332"] == pytest.approx(1.12)
    assert out["C"]["332"] == pytest.approx(1.23)
    assert "332" not in out["B"]


def test_budget_central_is_the_lowest_kernel_and_bounds_widen_upward():
    rows = []
    for f in (332,):
        for k, d in enumerate(range(1, 8)):
            rows.append(sf.FloorRow(date(1998, 6, d), f, 500, 3.0e-15 * (1 + 0.01 * k), 3.2e-15, 1.1, 0.07, True))
    b = sf.budget_at(rows, 332)
    assert b is not None
    expected = float(np.median(sf.floor_temperature_k([r.p5_sp for r in rows], 332e3, k_geometry=sf.K_HIGH)))
    assert b["central_k"] == pytest.approx(expected)
    assert b["low_k"] < b["central_k"] < b["central_k"] * sf.K_HIGH / sf.K_LOW < b["high_k"]
    assert b["terms_factor_low_high"]["calibration_G_R1"][0] < 1.0 < b["terms_factor_low_high"]["calibration_G_R1"][1]
    assert sf.budget_at(rows[:2], 332) is None
