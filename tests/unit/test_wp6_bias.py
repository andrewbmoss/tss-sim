"""The bias study (WP6 Phase 1b, step 4): its pieces.

It measures four things that the bias budget needs or that route two asks about:
the steady bias of the whole chain split into its causes, the slope of the lamina-law
bias against depth, the share of the tracker's range bias that is the leading edge, and
the bias of a difference of two retrievals of a profile that moved by a known amount.
"""

from __future__ import annotations

import numpy as np
import pytest

from tss.studies import STUDIES
from tss.studies import wp6_bias as wb
from tss.studies import wp6_uncertainty as wu


def test_the_study_is_registered_for_wp6():
    assert "wp6_bias" in STUDIES


def test_the_depth_slope_is_recovered_through_the_origin():
    rng = np.random.default_rng(1)
    d = np.linspace(1.0e3, 3.0e5, 80)
    e = 0.02 * d + rng.normal(0.0, 50.0, d.size)
    slope, r2 = wb.depth_slope(d, e)
    assert slope == pytest.approx(0.02, rel=0.02) and r2 > 0.99


def test_the_steady_bias_is_split_into_four_parts_that_add_up():
    parts = wb.split_steady_bias(full=4500.0, dispersion_off=2200.0, exact_tracker_start=800.0, exact_in_situ=300.0)
    assert parts["dispersion_smear"] == pytest.approx(2300.0)
    assert parts["leading_edge_and_extraction"] == pytest.approx(1400.0)
    assert parts["starting_value"] == pytest.approx(500.0)
    assert parts["lamina_discretisation"] == pytest.approx(300.0)
    assert sum(parts.values()) == pytest.approx(4500.0)


def test_the_leading_edge_fraction_is_the_ratio_of_the_dispersion_off_to_the_on_residual():
    assert wb.leading_edge_fraction(median_on=-3600.0, median_off=-1800.0) == pytest.approx(0.5)
    assert wb.leading_edge_fraction(median_on=-3600.0, median_off=-3900.0) == 1.0, "clipped to one"
    assert wb.leading_edge_fraction(median_on=-3600.0, median_off=500.0) == 0.0, "clipped to zero"


def test_the_exact_trace_inverted_with_the_true_start_has_only_the_lamina_law_error():
    case = wu.exponential_case(30.0)
    depth, err = wb.exact_trace_errors(case)
    assert depth.shape == err.shape and depth.size == case["freq_hz"].size
    assert np.max(np.abs(err)) < 1.5e3
    slope, _ = wb.depth_slope(depth, err)
    assert abs(slope) < 0.05


def test_the_differential_error_of_a_rigid_shift_is_small_with_the_true_start():
    cfg = wb._config()
    res = wb.pair_differences("mid_day_min", [1.0e3, 2.5e3, 4.0e3], cfg, start="in_situ", shape_factor=1.0)
    assert res["errors_m"].size > 20
    assert np.all(np.isfinite(res["errors_m"]))
    assert np.sqrt(np.mean(res["errors_m"] ** 2)) < 0.25 * 1.0e3


def test_the_tracker_start_makes_the_differential_error_larger_than_the_true_start_does():
    cfg = wb._config()
    deltas = [0.6e3, 1.1e3, 1.9e3, 2.7e3, 3.4e3, 4.2e3]
    a = wb.pair_differences("high_night", deltas, cfg, start="in_situ", shape_factor=1.0)
    b = wb.pair_differences("high_night", deltas, cfg, start="tracker", shape_factor=1.0)
    assert np.sqrt(np.mean(b["errors_m"] ** 2)) > np.sqrt(np.mean(a["errors_m"] ** 2))
