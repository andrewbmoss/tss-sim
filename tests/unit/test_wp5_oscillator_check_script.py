"""The oscillator-cancellation check (``scripts/wp5_oscillator_check.py``): theory against closed forms."""

from __future__ import annotations

import importlib.util
import math
import sys
from pathlib import Path

import numpy as np
import pytest

from tss.constants import C_LIGHT
from tss.l2_instrument.oscillator import range_correlation_credit

ROOT = Path(__file__).resolve().parents[2]


@pytest.fixture(scope="module")
def script():
    path = ROOT / "scripts" / "wp5_oscillator_check.py"
    spec = importlib.util.spec_from_file_location("wp5_oscillator_check", path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod  # for the process pool and dataclasses
    spec.loader.exec_module(mod)
    return mod


def test_white_fm_leaves_the_closed_form_residual_variance(script):
    """One sample, no gate: var(phi(t) - phi(t - tau)) = 2 pi^2 f^2 h tau for S_y = h."""
    f, tau, sigma = 5.0e6, 3.3e-3, 1.0e-9
    h = 2.0 * 1.0 * sigma**2  # white FM: sigma^2 = h / (2 tau_a), tau_a = 1 s
    got = script.predicted_variance(
        np.array([1.0]), np.array([0.0]), f_carrier_hz=f, delay_s=tau, gate_s=0.0, sigma_y=sigma,
        noise_type="white_fm", sigma_at_s=1.0, f_max_hz=4.0e5, df_hz=0.05)
    assert got == pytest.approx(2.0 * math.pi**2 * f**2 * h * tau, rel=2e-3)


def test_a_step_between_sweeps_agrees_with_the_modules_flicker_credit(script):
    """The difference across T of the residual is the quantity ``range_correlation_credit`` integrates."""
    f, tau, sigma, t_c = 5.0e6, 3.3e-3, 5.8e-8, 1.15
    var = script.predicted_variance(
        np.array([-1.0, 1.0]), np.array([0.0, t_c]), f_carrier_hz=f, delay_s=tau, gate_s=0.0, sigma_y=sigma,
        noise_type="flicker_fm", sigma_at_s=1.0, f_max_hz=2.0e4, df_hz=0.002)
    credit = 2.0 * math.pi * f * t_c * sigma / math.sqrt(var)
    assert credit == pytest.approx(range_correlation_credit(t_c, tau, "flicker_fm"), rel=5e-3)


def test_an_independent_reference_leaves_twice_the_oscillators_spectrum(script):
    f = np.array([1.0, 10.0])
    kw = {"f_carrier_hz": 5.0e6, "delay_s": 3.0e-3, "sigma_y": 1e-9, "noise_type": "flicker_fm", "sigma_at_s": 1.0}
    shared = script.residual_psd(f, single_reference=True, **kw)
    separate = script.residual_psd(f, single_reference=False, **kw)
    assert shared / separate == pytest.approx(2.0 * np.sin(np.pi * f * 3.0e-3) ** 2)
    h = (1e-9) ** 2 / (2.0 * math.log(2.0))
    assert separate == pytest.approx(2.0 * (5.0e6) ** 2 * h / f**3)


def test_the_sum_on_the_simulators_grid_matches_the_integral_when_the_residual_converges(script):
    t = np.arange(-50, 51) / 45.0
    g = t / np.sum(t * t)  # a least-squares slope
    kw = {"f_carrier_hz": 5.0e6, "delay_s": 3.3e-3, "gate_s": 0.019, "sigma_y": 5.8e-8,
          "noise_type": "flicker_fm", "sigma_at_s": 1.0, "f_max_hz": 2.0e3}
    integral = script.predicted_variance(g, t, df_hz=0.005, **kw)
    grid = script.predicted_variance(g, t, df_hz=1.0 / 40.0, f_min_hz=1.0 / 40.0, **kw)
    assert grid == pytest.approx(integral, rel=0.02)


def test_the_unshared_tolerances_are_a_frequency_offset_and_a_white_phase(script):
    g = np.array([-3.0, 1.0, 2.0])
    t = np.array([0.0, 1.0, 2.0])
    got = script.unshared_tolerance(g, t, f_hz=10.0e6, mu_sat=1.0, drift_mps=0.1)
    assert got["frequency_offset_hz"] == pytest.approx(2.0 * 10.0e6 * 0.1 / C_LIGHT)
    assert got["white_phase_rad_per_sweep"] == pytest.approx(0.1 / math.sqrt(14.0))
    assert got["phase_ramp_rad_per_s_from_g"] == pytest.approx(0.1 / 5.0)


@pytest.mark.slow
def test_one_case_runs_and_the_simulated_shift_is_the_predicted_size(script):
    rows = script.run_case("A_free_10MHz_500km_x0_v25", draws={"threshold": 12}, control_draws=0,
                           estimators=("pinned",), pool=None)
    (row,) = [r for r in rows["drift"] if r["estimator"] == "pinned"]
    assert row["draws"] == 12
    # 12 draws: the RMS is good to a factor of about 1.5.
    assert 0.5 < row["simulated_rms_mps"] / row["predicted_rms_mps"] < 1.8
    assert row["predicted_rms_mps"] < 0.5 < row["budget_formula_mps"]
