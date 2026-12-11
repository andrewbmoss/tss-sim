"""The field a retrieval uses when its model is wrong by a stated amount (WP6 P3).

Zero perturbation reproduces the unperturbed retrieval exactly; a magnitude error scales the gyrofrequency; a
direction error in the plane of the field and the vertical moves the angle by its size; and the sign of the
retrieved height error follows the change the error makes in the ordinary wave's group index.
"""

from __future__ import annotations

import numpy as np
import pytest

from tss.l1_propagation.lamination import (
    constant_field,
    lamina_thicknesses_magnetoionic_m,
    perturbed_field,
)
from tss.l1_propagation.magnetoionic import group_index
from tss.studies.field_inversion import F_H_HZ, F_SAT_HZ, SCALE_HEIGHT_M, exponential_trace_m

ALT_SAT_M = 8.0e5
ALT = np.linspace(3.0e5, 8.0e5, 11)


def _freq() -> np.ndarray:
    f = F_SAT_HZ * 1.05 ** np.arange(1, 80)
    return f[f <= F_SAT_HZ * np.exp((ALT_SAT_M - 3.0e5) / (2.0 * SCALE_HEIGHT_M))]


def test_zero_perturbation_is_the_same_field():
    base = constant_field(F_H_HZ, np.radians(40.0))
    same = perturbed_field(base)
    assert same is base
    assert perturbed_field(base, magnitude_frac=0.0, direction_deg=0.0, azimuth_deg=73.0) is base


def test_zero_perturbation_reproduces_the_retrieval_exactly():
    theta = np.radians(30.0)
    f = _freq()
    trace = exponential_trace_m(f, theta)
    base = constant_field(F_H_HZ, theta)
    a = lamina_thicknesses_magnetoionic_m(trace, f, F_SAT_HZ, ALT_SAT_M, base)
    b = lamina_thicknesses_magnetoionic_m(trace, f, F_SAT_HZ, ALT_SAT_M, perturbed_field(base))
    assert np.array_equal(a, b)


def test_the_magnitude_scales_the_gyrofrequency_and_keeps_the_angle():
    base = constant_field(F_H_HZ, np.radians(40.0))
    f_h, th = perturbed_field(base, magnitude_frac=0.01)(ALT)
    np.testing.assert_allclose(f_h, 1.01 * F_H_HZ, rtol=1e-14)
    np.testing.assert_allclose(th, np.radians(40.0), rtol=1e-14)


@pytest.mark.parametrize("theta_deg", [10.0, 40.0, 80.0])
def test_a_tilt_in_the_meridian_moves_the_angle_by_its_size(theta_deg):
    base = constant_field(F_H_HZ, np.radians(theta_deg))
    _, toward = perturbed_field(base, direction_deg=0.5, azimuth_deg=0.0)(ALT)
    _, away = perturbed_field(base, direction_deg=0.5, azimuth_deg=180.0)(ALT)
    np.testing.assert_allclose(np.degrees(toward), theta_deg - 0.5, atol=1e-9)
    np.testing.assert_allclose(np.degrees(away), theta_deg + 0.5, atol=1e-9)
    _, side = perturbed_field(base, direction_deg=0.5, azimuth_deg=90.0)(ALT)
    second = 0.5 * np.radians(0.5) ** 2 / np.tan(np.radians(theta_deg))   # second order only: (d^2 / 2) cot(theta)
    np.testing.assert_allclose(side - np.radians(theta_deg), second, rtol=0.02)


def test_the_angle_stays_between_zero_and_a_right_angle():
    base = constant_field(F_H_HZ, np.radians(0.2))
    _, th = perturbed_field(base, direction_deg=0.5, azimuth_deg=0.0)(ALT)
    np.testing.assert_allclose(np.degrees(th), 0.3, atol=1e-9)    # through the vertical and out the other side
    base = constant_field(F_H_HZ, np.radians(89.8))
    _, th = perturbed_field(base, direction_deg=0.5, azimuth_deg=180.0)(ALT)
    np.testing.assert_allclose(np.degrees(th), 89.7, atol=1e-9)    # the angle is to the vertical, either way up


def _group_path_m(f_hz: float, f_h_hz: float, theta: float, *, n: int = 8000) -> float:
    """Ordinary-mode group path to reflection in the exponential topside, as field_inversion's quadrature."""
    p0 = np.arcsin(F_SAT_HZ / f_hz)
    phi = p0 + (np.pi / 2 - p0) * (np.arange(n) + 0.5) / n
    mu_g = group_index(np.sin(phi) ** 2, f_h_hz / f_hz, theta, "O")
    return float(np.sum(mu_g * 2.0 * SCALE_HEIGHT_M / np.tan(phi)) * (np.pi / 2 - p0) / n)


@pytest.mark.parametrize("theta_deg", [10.0, 50.0, 80.0])
@pytest.mark.parametrize("kw", [{"magnitude_frac": 0.01}, {"magnitude_frac": -0.01},
                                {"direction_deg": 1.0, "azimuth_deg": 0.0}, {"direction_deg": 1.0, "azimuth_deg": 180.0}])
def test_the_height_error_follows_the_group_index(theta_deg, kw):
    """The first level is too high where the assumed field makes the group path to it longer, and too low where shorter.

    The retrieval divides the measured group path by the group index it assumes: a field that gives a larger
    ordinary group index along the first lamina gives a thinner lamina, so the level is too high.
    """
    theta = np.radians(theta_deg)
    f = _freq()
    trace = exponential_trace_m(f, theta)
    base = constant_field(F_H_HZ, theta)
    pert = perturbed_field(base, **kw)
    d0 = np.cumsum(lamina_thicknesses_magnetoionic_m(trace, f, F_SAT_HZ, ALT_SAT_M, base))
    d1 = np.cumsum(lamina_thicknesses_magnetoionic_m(trace, f, F_SAT_HZ, ALT_SAT_M, pert))
    first_error = d0[0] - d1[0]               # retrieved less true height: a shallower level is too high
    f_h1, th1 = pert(np.array([ALT_SAT_M]))
    longer = _group_path_m(f[0], f_h1[0], th1[0]) - _group_path_m(f[0], F_H_HZ, theta)
    assert longer != 0.0 and first_error != 0.0
    assert np.sign(first_error) == np.sign(longer)
