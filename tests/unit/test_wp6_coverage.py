"""The coverage study (WP6 Phase 1b, step 5): its pieces on synthetic levels.

``wp6_coverage`` runs the harness cases with the uncertainty switch on at its calibrated,
bias-carrying settings and scores the fraction of retrieved points whose height error is
within their reported 1 sigma, for several treatments of the starting value, by set and
clutter state.  The pure parts are the recombination of the stored terms into a total sigma
and the tabulation.
"""

from __future__ import annotations

import numpy as np
import pytest

from tss.studies import STUDIES
from tss.studies import wp6_coverage as wcov


def test_the_study_is_registered_for_wp6():
    assert "wp6_coverage" in STUDIES and STUDIES["wp6_coverage"].work_packages == ("WP6",)


def _levels(n: int, err: np.ndarray, *, f0: float = 100.0, rng_: float = 100.0, bias: float = 0.0) -> dict[str, np.ndarray]:
    lv = {"height_error_m": err, "sigma_range_m": np.full(n, rng_), "alt_sigma_m": np.full(n, np.hypot(rng_, f0)),
          "sigma_f0__v1_m": np.full(n, f0)}
    for term in wcov.BIAS_TERMS:
        lv[f"bias_{term}_m"] = np.zeros(n)
    lv["bias_leading_edge_m"] = np.full(n, bias)
    return lv


def test_the_total_sigma_adds_the_range_the_start_and_every_bias_term_in_quadrature():
    lv = _levels(5, np.zeros(5), f0=30.0, rng_=40.0, bias=120.0)
    lv["bias_lamina_law_m"] = np.full(5, 50.0)
    t = wcov.total_sigma(lv, "v1")
    np.testing.assert_allclose(t, np.sqrt(30.0**2 + 40.0**2 + 120.0**2 + 50.0**2))


def test_the_random_sigma_leaves_the_bias_out():
    lv = _levels(5, np.zeros(5), f0=30.0, rng_=40.0, bias=120.0)
    np.testing.assert_allclose(wcov.random_sigma(lv, "v1"), 50.0)


def test_the_coverage_counts_points_inside_their_sigma_and_leaves_out_exact_ones():
    err = np.array([10.0, 90.0, 120.0, 400.0, 0.0])
    lv = _levels(5, err, f0=0.0, rng_=100.0)
    lv["sigma_range_m"][-1] = 0.0
    lv["sigma_f0__v1_m"][-1] = 0.0
    c = wcov.coverage_of([lv], "v1")
    assert c["n"] == 4 and c["within_1"] == pytest.approx(0.5) and c["within_2"] == pytest.approx(0.75)


def test_a_sigma_that_is_right_gives_the_normal_coverage():
    rng = np.random.default_rng(7)
    err = rng.normal(0.0, 100.0, 5000)
    c = wcov.coverage_of([_levels(5000, err, f0=0.0, rng_=100.0)], "v1")
    assert c["within_1"] == pytest.approx(0.683, abs=0.03) and c["within_2"] == pytest.approx(0.954, abs=0.02)


def test_the_random_only_coverage_is_low_where_the_error_is_a_bias():
    rng = np.random.default_rng(8)
    err = 300.0 + rng.normal(0.0, 50.0, 3000)
    lv = _levels(3000, err, f0=0.0, rng_=50.0, bias=300.0)
    c = wcov.coverage_of([lv], "v1")
    assert c["within_1_random"] < 0.02 and 0.45 < c["within_1"] < 0.6


def test_the_predicted_signed_bias_excludes_the_unsigned_lamina_term():
    lv = _levels(4, np.zeros(4), bias=100.0)
    lv["bias_lamina_law_m"] = np.full(4, 900.0)
    lv["bias_starting_value_m"] = np.full(4, -30.0)
    np.testing.assert_allclose(wcov.predicted_bias(lv), 70.0)


def test_the_band_verdict_follows_the_g1_criterion():
    assert wcov.band_verdict(0.68) == "in band" and wcov.band_verdict(0.60) == "in band" and wcov.band_verdict(0.76) == "in band"
    assert wcov.band_verdict(0.59) == "below" and wcov.band_verdict(0.80) == "above"
