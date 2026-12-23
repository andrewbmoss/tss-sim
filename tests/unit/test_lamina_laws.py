"""Layer: L1
WP: WP6
Claims: C2
Status: implemented
Requirements: SCI-05, SCI-07

Jackson's lamina laws (``log`` and ``jackson``), the optional alternatives to plasma frequency
linear in height.  The checks are the ones that can fail for a reason: a round trip through the
forward operator, an exact closed-form profile the law must reproduce, a profile it must not
reproduce exactly (the default law's error is the reference), and the guard rails.
"""

from __future__ import annotations

import numpy as np
import pytest

from tss.l1_propagation.lamination import (
    LAMINA_LAWS,
    constant_field,
    lamina_thicknesses_magnetoionic_law_m,
    lamina_thicknesses_magnetoionic_m,
    virtual_range_from_laminae_law_m,
)
from tss.l1_propagation.magnetoionic import group_index

_GX, _GW = np.polynomial.legendre.leggauss(300)


def _exact_range_m(h_of_f, dh_dfn, f0, fk, f_h, theta):
    """Exact ordinary-wave group range of a profile, by the substitution f_N = f sin(phi)."""
    p0, p1 = np.arcsin(f0 / fk), np.pi / 2
    phi = 0.5 * (p1 + p0) + 0.5 * (p1 - p0) * _GX
    fn = fk * np.sin(phi)
    mu = group_index(np.sin(phi) ** 2, f_h / fk, theta, "O")
    return float(np.sum(mu * np.cos(phi) * dh_dfn(fn) * fk * _GW) * 0.5 * (p1 - p0))


def test_laws_are_named() -> None:
    assert LAMINA_LAWS == ("linear_f", "log", "jackson")


@pytest.mark.parametrize("law", ["log", "jackson"])
def test_forward_and_inverse_round_trip(law: str) -> None:
    f0 = 1.0e6
    f = f0 * 1.04 ** np.arange(1, 31)
    n = f.size
    rng = np.random.default_rng(3)
    span = np.log(f / np.concatenate(([f0], f[:-1])))
    a = np.empty(n)
    b = np.zeros(n)
    a[0] = 3.0e5
    for k in range(1, n):
        b[k] = rng.uniform(-0.1, 0.5) * 1.0e5 if law == "jackson" else 0.0
        a[k] = a[k - 1] + 2.0 * b[k - 1] * span[k - 1] if law == "jackson" else 3.0e5 * rng.uniform(0.7, 1.3)
    field = constant_field(0.7e6, np.radians(35.0))
    r = virtual_range_from_laminae_law_m(a, b, f, f0, 1.0e6, field)
    t, a2, b2 = lamina_thicknesses_magnetoionic_law_m(r, f, f0, 1.0e6, field, law)
    np.testing.assert_allclose(a2, a, rtol=1e-8)
    np.testing.assert_allclose(b2, b, rtol=1e-6, atol=1e-3)
    np.testing.assert_allclose(t, a * span + b * span**2, rtol=1e-8)


@pytest.mark.parametrize("law", ["log", "jackson"])
def test_exponential_topside_is_reproduced(law: str) -> None:
    """Height linear in ln f_N is an exponential density, so both laws are exact for it.

    The field is held constant in height, in the exact range and in the inversion alike, so the
    only error left is the quadrature.
    """
    f0, hs, h_scale = 1.0e6, 1.4e6, 5.0e5
    f = 2.0 * f0 * 1.01 ** np.arange(0, 60)
    field = constant_field(0.7e6, 0.6)
    r = np.array([
        _exact_range_m(lambda x: hs - 2 * h_scale * np.log(x / f0), lambda x: 2 * h_scale / x, f0, fk, 0.7e6, 0.6)
        for fk in f
    ])
    t, _, _ = lamina_thicknesses_magnetoionic_law_m(r, f, f0, hs, field, law)
    z = hs - np.cumsum(t)
    z_true = hs - 2 * h_scale * np.log(f / f0)
    assert np.max(np.abs(z - z_true)) < 1.0      # metres


def test_default_law_is_wrong_on_the_same_exponential_by_tens_of_kilometres() -> None:
    f0, hs, h_scale = 1.0e6, 1.4e6, 5.0e5
    f = 2.0 * f0 * 1.01 ** np.arange(0, 60)
    field = constant_field(0.7e6, 0.6)
    r = np.array([
        _exact_range_m(lambda x: hs - 2 * h_scale * np.log(x / f0), lambda x: 2 * h_scale / x, f0, fk, 0.7e6, 0.6)
        for fk in f
    ])
    t = lamina_thicknesses_magnetoionic_m(r, f, f0, hs, field)
    z_true = hs - 2 * h_scale * np.log(f / f0)
    assert (hs - np.cumsum(t) - z_true)[0] > 5.0e4   # +64 km at the first level, as the docs say


def test_jackson_law_beats_log_law_where_density_is_not_exponential() -> None:
    """A Chapman topside curves; the parabolic law follows it and the log law lags."""
    hm, h_scale, fo, hs = 3.0e5, 8.0e4, 8.0e6, 9.0e5
    hh = np.linspace(hm, hm + 25 * h_scale, 200001)
    z = (hh - hm) / h_scale
    fn_grid = fo * np.exp(0.25 * (1 - z - np.exp(-z)))
    h_of_f = lambda x: np.interp(x, fn_grid[::-1], hh[::-1])         # noqa: E731

    def dh(x):
        e = 1e-5 * x
        return (h_of_f(x - e) - h_of_f(x + e)) / (2 * e)

    f0 = float(np.interp(hs, hh, fn_grid))
    f = 1.2 * f0 * 1.05 ** np.arange(0, 60)
    f = f[f < 7.9e6]
    r = np.array([_exact_range_m(h_of_f, dh, f0, fk, 0.7e6, 0.6) for fk in f])
    field = constant_field(0.7e6, 0.6)
    err = {}
    for law in ("log", "jackson"):
        t, _, _ = lamina_thicknesses_magnetoionic_law_m(r, f, f0, hs, field, law)
        err[law] = np.sqrt(np.mean((hs - np.cumsum(t) - h_of_f(f)) ** 2))
    t = lamina_thicknesses_magnetoionic_m(r, f, f0, hs, field)
    err["linear_f"] = np.sqrt(np.mean((hs - np.cumsum(t) - h_of_f(f)) ** 2))
    assert err["jackson"] < 0.5 * err["log"] < err["linear_f"]
    assert err["jackson"] < 1.0e3


def test_default_law_is_not_accepted_by_the_law_solver() -> None:
    f = np.array([2.0e6, 2.1e6])
    with pytest.raises(ValueError, match="law must be"):
        lamina_thicknesses_magnetoionic_law_m(np.array([1e5, 1.1e5]), f, 1.0e6, 1.0e6, constant_field(1e6, 0.5), "linear_f")


def test_start_at_or_above_first_frequency_is_refused() -> None:
    with pytest.raises(ValueError, match="evanescent"):
        lamina_thicknesses_magnetoionic_law_m(
            np.array([1e5]), np.array([1.0e6]), 1.0e6, 1.0e6, constant_field(1e6, 0.5), "log"
        )


def test_retrieval_option_is_off_by_default_and_refuses_the_uncertainty() -> None:
    from tss.interfaces import DensityProfile
    from tss.l4_retrieval.error_budget import with_uncertainty
    from tss.l4_retrieval.lamination import MagnetoionicLaminationRetrieval

    assert MagnetoionicLaminationRetrieval().lamina_law == "linear_f"
    assert MagnetoionicLaminationRetrieval(lamina_law="jackson")._settings()["lamina_law_name"] == "jackson"
    with pytest.raises(ValueError, match="needs the magnetoionic"):
        from tss.l4_retrieval.lamination import LaminationRetrieval

        LaminationRetrieval(lamina_law="log")
    with pytest.raises(ValueError, match="unknown lamina_law"):
        MagnetoionicLaminationRetrieval(lamina_law="parabolic")
    prof = DensityProfile(alt_m=np.array([1.0, 2.0]), ne=np.array([1.0, 2.0]), flags={"lamina_law_name": "log"})
    with pytest.raises(ValueError, match="default lamina law"):
        with_uncertainty(prof, None, None)   # type: ignore[arg-type]
