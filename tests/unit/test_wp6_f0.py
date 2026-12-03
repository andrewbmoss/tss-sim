"""The starting-frequency study (WP6 Phase 1b, step 3): its pieces on synthetic data.

The study asks how wrong the onboard starting plasma frequency is against the
truth at the spacecraft, whether two passes along one ground track make
independent errors, whether the quadrature over the bounded interval closes the
gap the derivative leaves, and what a given accuracy of ``f_0`` costs in height
and in the vertical drift of route two.
"""

from __future__ import annotations

import math

import numpy as np
import pytest

from tss.studies import STUDIES
from tss.studies import wp6_f0 as wf


def test_the_study_is_registered_for_wp6():
    assert "wp6_f0" in STUDIES


def _runs(n: int = 200, seed: int = 3):
    """Runs whose onboard start is half a step below the first sounding: the error is uniform in the step."""
    rng = np.random.default_rng(seed)
    out = []
    for i in range(n):
        step = 100.0e3
        f_true = 3.0e6 + 1.0e5 * i + rng.uniform(0.0, step)
        grid_next = math.ceil(f_true / step) * step
        f0 = grid_next - 0.5 * step
        out.append({"run_id": f"r{i}", "f0_hz": f0, "fn_sat_true_hz": f_true, "f0_source": "onboard",
                    "f0_method": "trace_floor" if i % 2 else "resonance", "set": "chapman", "clutter": "off",
                    "step_hz": step})
    return out


def test_the_error_table_groups_by_source_and_method_and_measures_in_steps():
    t = wf.error_table(_runs())
    assert set(t) == {"onboard|trace_floor", "onboard|resonance", "all"}
    g = t["onboard|trace_floor"]
    assert g["n"] == 100
    # uniform over a step: sd of a step over root twelve, all within half a step
    assert g["rms_steps"] == pytest.approx(1.0 / math.sqrt(12.0), rel=0.15)
    assert g["within_half_step"] == pytest.approx(1.0, abs=1e-9)
    assert g["within_uniform_sigma"] == pytest.approx(1.0 / math.sqrt(3.0), abs=0.12)


def test_pairs_are_disjoint_at_the_wanted_offset_and_on_one_pass():
    t = np.array([0.0, 28.0, 56.0, 84.0, 3000.0, 3028.0, 3056.0, 3284.0])
    alt = np.array([800.0, 805.0, 810.0, 815.0, 800.0, 805.0, 810.0, 820.0])
    pairs = wf.select_pairs(t, alt, offset_s=56.0, tol_s=5.0, n=10, seed=1, dalt_max_km=100.0)
    assert pairs and all(abs((t[j] - t[i]) - 56.0) <= 5.0 for i, j in pairs)
    used = [k for p in pairs for k in p]
    assert len(used) == len(set(used)), "no record is used twice"
    none = wf.select_pairs(t, alt, offset_s=56.0, tol_s=5.0, n=10, seed=1, dalt_max_km=1.0)
    assert none == []


def test_independent_errors_give_no_correlation_and_a_difference_variance_of_the_sum():
    rng = np.random.default_rng(2)
    a, b = rng.uniform(-0.5, 0.5, 400), rng.uniform(-0.5, 0.5, 400)
    s = wf.pair_statistics(a, b, np.zeros(400))
    assert abs(s["corr"]) < 0.12
    assert s["var_diff_over_sum"] == pytest.approx(1.0, abs=0.15)


def test_the_same_error_twice_cancels_in_the_difference():
    a = np.random.default_rng(2).uniform(-0.5, 0.5, 400)
    s = wf.pair_statistics(a, a + 0.01 * np.random.default_rng(3).standard_normal(400), np.zeros(400))
    assert s["corr"] > 0.95 and s["var_diff_over_sum"] < 0.05


def test_the_pair_statistics_are_binned_by_how_far_the_true_frequency_moved():
    rng = np.random.default_rng(4)
    a = rng.uniform(-0.5, 0.5, 600)
    moved = np.where(np.arange(600) < 300, 0.1, 3.0)          # in steps
    b = np.where(np.arange(600) < 300, a, rng.uniform(-0.5, 0.5, 600))
    s = wf.pair_statistics(a, b, moved)
    bins = {r["bin"]: r for r in s["by_move"]}
    assert bins["<0.5"]["corr"] > 0.95 and abs(bins[">=2"]["corr"]) < 0.2


def test_the_sensitivity_converts_a_height_sigma_to_a_vertical_drift_error():
    rows = wf.drift_error_rows({"case_a": 100.0, "case_b": 300.0}, dts_s=(60.0, 264.0))
    by = {(r["case"], r["dt_s"]): r["sigma_w_mps"] for r in rows}
    assert by[("case_a", 60.0)] == pytest.approx(math.sqrt(2.0) * 100.0 / 60.0)
    assert by[("case_b", 264.0)] == pytest.approx(math.sqrt(2.0) * 300.0 / 264.0)
