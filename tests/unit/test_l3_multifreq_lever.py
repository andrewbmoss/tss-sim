"""WP5 P4 step B2: the joint fit of the drift and the tilt term across sub-bands (TV equation c3multifreq).

Route one at frequency ``f_i`` returns ``v_i = w + B g(f_i)`` with ``g = mu_f / mu_sat`` and ``B = -v_s sin(alpha)``
(the bias is negative for a facet leaning toward +x, ``c3_verify.predicted_tilt_bias_mps``).  The fit is linear in
``w`` and ``B``.
"""

from __future__ import annotations

import math

import numpy as np
import pytest

from tss.l3_signal.novel.multifreq_lever import fit_lever, lever_g, tilt_deg
from tss.studies.route_one_multifreq import lever

F_NSAT, F_NF = 1.5e6, 2.5e6


def test_g_is_the_ratio_of_the_two_indices():
    f = 3.0e6
    want = math.sqrt((1 - (F_NF / f) ** 2) / (1 - (F_NSAT / f) ** 2))
    assert lever_g(f, F_NF, F_NSAT) == pytest.approx(want, rel=1e-12)
    np.testing.assert_allclose(lever_g(np.array([3.0e6, 4.0e6]), F_NF, F_NSAT)[0], want)


def test_below_the_facets_plasma_frequency_g_is_not_defined():
    assert math.isnan(float(lever_g(2.4e6, F_NF, F_NSAT)))


def test_the_fit_recovers_the_drift_and_the_tilt_from_exact_values():
    f = np.array([2.6e6, 2.8e6, 3.0e6])
    g = lever_g(f, F_NF, F_NSAT)
    for alpha in (0.0, 0.3, 1.0, 3.0):
        b = -7600.0 * math.sin(math.radians(alpha))
        fit = fit_lever(25.0 + b * g, g)
        assert fit.w_mps == pytest.approx(25.0, abs=1e-9)
        assert fit.b_mps == pytest.approx(b, abs=1e-9)
        assert tilt_deg(fit.b_mps) == pytest.approx(alpha, abs=1e-9)
        assert fit.n == 3


def test_the_error_factors_are_the_screening_studys():
    """For equal independent errors the fit multiplies them by the factors of ``route_one_multifreq.lever``."""
    ratio, g, amp_w, amp_b = lever(1.5e6, 2.5e6, 0.4, 3)
    fit = fit_lever(np.zeros(3), g)
    assert math.sqrt(fit.cov[0, 0]) == pytest.approx(amp_w, rel=1e-9)
    assert math.sqrt(fit.cov[1, 1]) == pytest.approx(amp_b, rel=1e-9)


def test_a_weighted_fit_follows_the_sigmas():
    g = np.array([0.3, 0.5, 0.7])
    v = np.array([25.0 + 10.0 * 0.3 + 0.0, 25.0 + 10.0 * 0.5 + 5.0, 25.0 + 10.0 * 0.7])
    plain = fit_lever(v, g)
    heavy = fit_lever(v, g, sigma_mps=np.array([1.0, 100.0, 1.0]))  # the middle value is not trusted
    assert abs(heavy.w_mps - 25.0) < abs(plain.w_mps - 25.0)
    assert heavy.b_mps == pytest.approx(10.0, abs=0.2)


def test_one_band_or_equal_g_cannot_separate_the_drift_from_the_tilt():
    with pytest.raises(ValueError, match="at least two"):
        fit_lever(np.array([1.0]), np.array([0.5]))
    with pytest.raises(ValueError, match="differ"):
        fit_lever(np.array([1.0, 2.0]), np.array([0.5, 0.5]))


def test_nan_bands_are_left_out_and_the_count_says_so():
    g = np.array([0.3, 0.5, 0.7])
    fit = fit_lever(np.array([25.0 + 3.0, math.nan, 25.0 + 7.0]), g)
    assert fit.n == 2 and fit.w_mps == pytest.approx(25.0) and fit.b_mps == pytest.approx(10.0)


def test_the_tilt_of_a_term_beyond_the_platform_speed_is_nan():
    assert math.isnan(tilt_deg(-9000.0))
