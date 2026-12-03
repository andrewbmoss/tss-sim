"""The full-chain Monte Carlo and the route-two table (WP6 Phase 1b, step 6): their pieces.

The Monte Carlo runs a Chapman profile through the chain with many noise seeds and compares the
spread of the retrieved heights at fixed plasma frequencies with the range term of the L4-level
sigma model (the starting-value error is the same in every draw, a fixed offset, so it is not in
the spread).  The route-two table turns the model's sigma_z, for three treatments of the starting
value and with and without the lag-1 band of the range errors, into the vertical drift error.
"""

from __future__ import annotations

import math

import numpy as np
import pytest

from tss.studies import STUDIES
from tss.studies import wp6_mc as wm


def test_the_study_is_registered_for_wp6():
    assert "wp6_mc" in STUDIES and STUDIES["wp6_mc"].work_packages == ("WP6",)


def test_the_draw_seeds_are_disjoint_from_the_harness_seeds():
    seeds = wm.draw_seeds(100)
    assert len(seeds) == 100 and len(set(seeds)) == 100 and not set(seeds) & {1, 2, 3, 4, 5}


def test_the_empirical_sigma_is_the_spread_over_draws_at_each_level():
    rng = np.random.default_rng(1)
    z = 300.0e3 + rng.normal(0.0, 120.0, (400, 7))
    np.testing.assert_allclose(wm.empirical_sigma(z), 120.0, rtol=0.12)


def test_the_comparison_reports_the_ratio_and_the_share_within_twenty_percent():
    emp = np.array([100.0, 110.0, 150.0, 80.0])
    mod = np.array([100.0, 100.0, 100.0, 100.0])
    c = wm.compare_sigma(emp, mod)
    assert c["median_ratio"] == pytest.approx(1.05) and c["within_20"] == pytest.approx(0.75) and c["n"] == 4


def test_a_level_covered_by_too_few_draws_is_not_compared():
    z = np.full((10, 3), np.nan)
    z[:, 0] = np.arange(10.0)
    z[:3, 1] = 1.0
    s = wm.empirical_sigma(z, min_draws=8)
    assert np.isfinite(s[0]) and np.isnan(s[1]) and np.isnan(s[2])


def test_the_vertical_drift_error_is_root_two_sigma_over_the_interval():
    rows = wm.drift_rows({"a": 300.0}, dts_s=(60.0, 264.0))
    assert rows[0]["sigma_w_mps"] == pytest.approx(math.sqrt(2.0) * 300.0 / 60.0)
    assert rows[1]["sigma_w_mps"] == pytest.approx(math.sqrt(2.0) * 300.0 / 264.0)


def test_the_step_of_the_sweep_across_a_frequency_is_the_local_grid_spacing():
    from tss.studies import wp6_campaign as wc

    grid = np.array([1.0, 2.0, 3.0, 4.5, 6.0]) * 1e6
    assert wc._step_at(grid, 2.5e6) == pytest.approx(1.0e6)
    assert wc._step_at(grid, 5.0e6) == pytest.approx(1.5e6)
    assert np.isnan(wc._step_at(grid, float("nan")))


def test_a_start_left_to_the_trackers_rule_has_a_wider_term_than_one_good_to_a_half_percent():
    from tss.studies import wp6_uncertainty as wu

    case = wu.exponential_case(30.0)
    narrow = wu.sigma_z_levels(case, range_sigma_m=300.0, f0_frac=0.005)
    rule = wu.sigma_z_levels(case, range_sigma_m=300.0, f0_frac=None)
    assert np.all(np.isfinite(rule["f0"])) and np.median(rule["f0"]) > np.median(narrow["f0"])


def test_the_error_splits_into_a_part_repeated_in_every_draw_and_a_part_that_changes():
    rng = np.random.default_rng(3)
    repeated = np.array([500.0, -300.0, 100.0, 0.0])
    e = repeated + rng.normal(0.0, 40.0, (300, 4))
    s = wm.split_error(e)
    assert s["repeatable_rms_m"] == pytest.approx(np.sqrt(np.mean(repeated**2)), rel=0.03)
    assert s["draw_rms_m"] == pytest.approx(40.0, rel=0.1)
    assert s["total_rms_m"] == pytest.approx(np.sqrt(s["repeatable_rms_m"] ** 2 + s["draw_rms_m"] ** 2), rel=0.02)


def test_a_level_reached_by_too_few_draws_is_left_out_of_the_split():
    e = np.full((10, 3), np.nan)
    e[:, 0] = 100.0
    e[:2, 1] = 5.0
    s = wm.split_error(e, min_draws=8)
    assert s["repeatable_rms_m"] == pytest.approx(100.0) and s["n_levels"] == 1
