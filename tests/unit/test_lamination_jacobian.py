"""Unit tests for ``lamination_jacobian`` (WP6 Phase 1a).

The derivative of the lamina thicknesses with respect to the measured virtual
ranges, the starting plasma frequency and a gyrofrequency scale.  Exact for the
field-free inversion, which is linear, and by central differences through the
solve for the magnetoionic one; the frozen-field form is checked against it.
"""

from __future__ import annotations

import numpy as np
import pytest

from tss.l1_propagation.lamination import (
    constant_field,
    lamina_thicknesses_m,
    lamina_thicknesses_magnetoionic_m,
    lamination_jacobian,
    lamination_matrix,
    virtual_range_from_laminae_m,
    virtual_range_from_laminae_magnetoionic_m,
)

ALT_S = 5.0e5
F0 = 1.5e6
F_H = 1.0e6
THETA = np.radians(40.0)


def _grid(n: int = 40) -> tuple[np.ndarray, np.ndarray]:
    """Sounding frequencies 4 % apart above F0 and lamina thicknesses of 3 to 12 km."""
    f = F0 * 1.04 ** np.arange(1, n + 1)
    t = 3.0e3 + 9.0e3 * np.abs(np.sin(0.7 * np.arange(n) + 0.3))
    return f, t


def _field_free_case(n: int = 40):
    f, t = _grid(n)
    return f, t, virtual_range_from_laminae_m(t, f, F0)


def _magnetoionic_case(n: int = 40):
    f, t = _grid(n)
    field = constant_field(F_H, THETA)
    return f, t, virtual_range_from_laminae_magnetoionic_m(t, f, F0, ALT_S, field), field


def _central(fun, x0: float, step: float) -> np.ndarray:
    return (fun(x0 + step) - fun(x0 - step)) / (2.0 * step)


# ---------------------------------------------------------------------------
# The Jacobian
# ---------------------------------------------------------------------------


def test_field_free_range_jacobian_is_the_inverse_of_the_lamination_matrix():
    f, _, r = _field_free_case()
    jac = lamination_jacobian(r, f, F0)
    np.testing.assert_allclose(jac["range"], np.linalg.inv(lamination_matrix(f, F0)), rtol=1e-9, atol=1e-12)
    assert np.allclose(np.triu(jac["range"], 1), 0.0), "a thickness depends on its own and shallower ranges only"


def test_field_free_jacobian_matches_central_differences_to_1e_6():
    f, _, r = _field_free_case(24)
    jac = lamination_jacobian(r, f, F0)
    num_r = np.empty((f.size, f.size))
    for j in range(f.size):
        def solve(x, j=j):
            rr = r.copy()
            rr[j] = x
            return lamina_thicknesses_m(rr, f, F0)
        num_r[:, j] = _central(solve, r[j], 10.0)
    assert np.max(np.abs(jac["range"] - num_r)) <= 1e-6 * np.max(np.abs(num_r))
    num_f0 = _central(lambda x: lamina_thicknesses_m(r, f, x), F0, F0 * 1e-6)
    assert np.max(np.abs(jac["f0"] - num_f0)) <= 1e-6 * np.max(np.abs(num_f0))


def test_the_starting_value_moves_every_lamina_below_it():
    f, _, r = _field_free_case()
    d_f0 = lamination_jacobian(r, f, F0, wrt=("f0",))["f0"]
    assert np.all(np.isfinite(d_f0))
    assert np.count_nonzero(d_f0) == f.size, "an error in f0 reaches every thickness"
    # A higher f0 narrows the first lamina in frequency, f_1 - f0, and the group
    # path per metre of a lamina grows as the square root of 1 / (f_1 - f0), so
    # the same measured range is a thinner lamina.
    assert d_f0[0] < 0.0


def test_magnetoionic_jacobian_predicts_a_perturbed_solve():
    f, _, r, field = _magnetoionic_case(30)
    jac = lamination_jacobian(r, f, F0, ALT_S, field, wrt=("range", "f0"), method="fd")
    rng = np.random.default_rng(3)
    dr = rng.normal(0.0, 40.0, f.size)
    t0 = lamina_thicknesses_magnetoionic_m(r, f, F0, ALT_S, field)
    t1 = lamina_thicknesses_magnetoionic_m(r + dr, f, F0, ALT_S, field)
    pred = jac["range"] @ dr
    assert np.max(np.abs((t1 - t0) - pred)) <= 1e-3 * np.max(np.abs(t1 - t0))
    df0 = 2.0e3
    t2 = lamina_thicknesses_magnetoionic_m(r, f, F0 + df0, ALT_S, field)
    assert np.max(np.abs((t2 - t0) - jac["f0"] * df0)) <= 2e-2 * np.max(np.abs(t2 - t0))


def test_the_frozen_field_jacobian_agrees_with_finite_differences():
    f, _, r, field = _magnetoionic_case(30)
    fd = lamination_jacobian(r, f, F0, ALT_S, field, method="fd")
    fz = lamination_jacobian(r, f, F0, ALT_S, field, method="frozen")
    assert np.max(np.abs(fd["range"] - fz["range"])) <= 5e-3 * np.max(np.abs(fd["range"]))
    assert np.max(np.abs(fd["f0"] - fz["f0"])) <= 5e-2 * np.max(np.abs(fd["f0"]))


def test_the_field_term_is_zero_without_a_field_and_finite_with_one():
    f, _, r = _field_free_case(12)
    assert np.all(lamination_jacobian(r, f, F0, wrt=("field",))["field"] == 0.0)
    f, _, r, field = _magnetoionic_case(12)
    d = lamination_jacobian(r, f, F0, ALT_S, field, wrt=("field",))["field"]
    assert d.shape == (f.size,) and np.all(np.isfinite(d)) and np.any(d != 0.0)
    # A larger gyrofrequency raises the group index, so the same range is a thinner lamina.
    assert d[-1] < 0.0 or d[0] < 0.0


def test_the_jacobian_refuses_what_the_solve_refuses():
    f, _, r = _field_free_case(5)
    with pytest.raises(ValueError, match="evanescent"):
        lamination_jacobian(r, f, f[0] * 1.01)
    with pytest.raises(ValueError, match="requires"):
        lamination_jacobian(r, f, F0, method="fd")
    with pytest.raises(ValueError, match="wrt"):
        lamination_jacobian(r, f, F0, wrt=("nonsense",))


def test_the_magnetoionic_round_trip_is_exact_with_a_field_that_varies_with_height():
    """The field stored for a lamina is the one that fixed its thickness (iterated, not corrected once)."""
    f, t = _grid(40)
    r_e = 6.371e6

    def field(h):
        h = np.asarray(h, dtype=float)
        gyro = F_H * ((r_e + ALT_S) / (r_e + h)) ** 3
        return gyro, np.radians(40.0 + 20.0 * (ALT_S - h) / ALT_S) * np.ones_like(h)

    r = virtual_range_from_laminae_magnetoionic_m(t, f, F0, ALT_S, field)
    back = lamina_thicknesses_magnetoionic_m(r, f, F0, ALT_S, field)
    assert np.max(np.abs(back - t)) < 1e-6  # one correction left 0.12 m here
