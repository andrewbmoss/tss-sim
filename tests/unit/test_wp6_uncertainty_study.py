"""The ``wp6_uncertainty`` study (WP6 Phase 1a): its pieces, and its answer on one case.

The question the study answers is whether the linear propagation of
:mod:`tss.l4_retrieval.error_budget` agrees with a Monte Carlo of the inversion.
The slow test runs one exponential case at L4 level and holds the range term and
the small-error starting-value term to 15 %, which at 150 draws is about twice
the sampling error of a standard deviation.
"""

from __future__ import annotations

import numpy as np
import pytest

from tss.studies import STUDIES
from tss.studies import wp6_uncertainty as wu


def test_the_study_is_registered_for_wp6():
    s = STUDIES["wp6_uncertainty"]
    assert s.work_packages == ("WP6",) and "SCI-18" in s.requirements


def test_the_tracker_start_is_half_a_step_below_the_first_sounding():
    grid = 1.0e6 * 1.05 ** np.arange(0, 30)
    f_first = grid[7]
    half = 0.5 * 0.5 * (grid[7] - grid[6] + grid[8] - grid[7])
    assert wu.tracker_start_hz(grid, f_first) == pytest.approx(f_first - half)


def test_the_agreement_summary_counts_levels_within_tolerance_and_lists_the_rest():
    lin = np.array([100.0, 100.0, 100.0, 100.0, np.nan])
    emp = np.array([95.0, 112.0, 60.0, 100.0, 50.0])
    ag = wu._agreement(lin, emp)
    assert ag["n"] == 4 and ag["within"] == pytest.approx(0.5)
    assert ag["failing"] == [1, 2] and ag["worst_ratio"] == pytest.approx(0.6)


def test_the_sigma_rules_scale_with_the_local_step():
    grid = 1.0e6 * 1.04 ** np.arange(0, 30)
    f0 = 0.5 * (grid[3] + grid[4])
    step = grid[4] - grid[3]
    assert wu._f0_sigma_hz(grid, f0, "frac:0.005") == pytest.approx(0.005 * f0)
    assert wu._f0_sigma_hz(grid, f0, "half_step") == pytest.approx(0.5 * step)
    assert wu._f0_sigma_hz(grid, f0, "uniform") == pytest.approx(step / np.sqrt(12.0))


@pytest.mark.slow
def test_linear_and_monte_carlo_agree_on_an_exponential_case():
    opts = {**wu.DEFAULTS, "draws": 150, "range_sigma_m": [300.0], "f0_rules": ["frac:0.005"],
            "mc_f0_rules": ["frac:0.005"], "workers": 1}
    res = wu.run_case((0, {"kind": "exponential", "theta_deg": 30.0}, opts))
    assert res["n"] == 53 and res["monotone"]
    assert res["path_check"] < 1e-9, "with_uncertainty through the tier equals the direct sum"
    lin = res["linear"]["300|frac:0.005"]
    for term, ref in (("range", lin["range"]), ("f0|frac:0.005", lin["f0"]), ("both|frac:0.005", lin["total"])):
        emp = res["mc"][term]["sigma_z_m"]
        ratio = emp / ref
        assert np.nanmedian(ratio) == pytest.approx(1.0, abs=0.08), term
        assert np.mean(np.abs(ratio - 1.0) <= 0.20) >= 0.90, term
    # the same seed, the same draws
    again = wu.run_case((0, {"kind": "exponential", "theta_deg": 30.0}, opts))
    np.testing.assert_array_equal(again["mc"]["range"]["sigma_z_m"], res["mc"]["range"]["sigma_z_m"])
