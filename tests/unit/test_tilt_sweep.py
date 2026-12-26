"""Layer: tests
WP: WP6
Claims: C2
Status: implemented
Requirements: SCI-07, SCI-18

The tilt sweep re-evaluates the pinned budget at any tilt from the lateral term at its pinned tilt: closed form, no chain run.
"""

from __future__ import annotations

import math

import numpy as np
import pandas as pd
import pytest

from tss.l4_retrieval import tilt_sweep as ts


def test_offsets_invert_the_term_at_the_reference_tilt():
    lateral = np.array([0.0, 100.0, np.nan])
    off = ts.offsets_m(lateral, 10.0)
    assert off[1] * math.tan(math.radians(10.0)) == pytest.approx(100.0)
    assert off[2] == 0.0
    with pytest.raises(ValueError):
        ts.offsets_m(lateral, 0.0)


def test_the_total_is_the_quadrature_of_random_bias_and_lateral_terms():
    rows = ts.sweep_cell([3.0], {"a": [4.0], "b": [0.0]}, [1000.0], [0.0], (0.0, 45.0))
    assert rows[0]["total_median_m"] == pytest.approx(5.0)
    assert rows[1]["lateral_median_m"] == pytest.approx(1000.0)
    assert rows[1]["total_median_m"] == pytest.approx(math.hypot(5.0, 1000.0))
    assert rows[1]["total_over_no_lateral"] == pytest.approx(math.hypot(5.0, 1000.0) / 5.0)


def test_the_total_never_falls_with_the_tilt_and_the_coverage_never_falls():
    rng = np.random.default_rng(1)
    n = 400
    rows = ts.sweep_cell(rng.uniform(50, 200, n), {"x": rng.normal(0, 30, n)}, rng.uniform(0, 2000, n), rng.normal(0, 300, n))
    tot = [r["total_median_m"] for r in rows]
    cov = [r["within_1sigma"] for r in rows]
    assert tot == sorted(tot) and cov == sorted(cov)
    assert rows[0]["tilt_deg"] == 0.0 and rows[0]["lateral_median_m"] == 0.0


def test_the_tilt_for_a_ratio_is_found_between_rows():
    rows = [{"tilt_deg": 0.0, "total_over_no_lateral": 1.0}, {"tilt_deg": 2.0, "total_over_no_lateral": 1.2}]
    assert ts.tilt_for_ratio(rows, 1.1) == pytest.approx(1.0)
    assert math.isnan(ts.tilt_for_ratio(rows, 2.0))
    assert ts.tilt_for_ratio([{"tilt_deg": 3.0, "total_over_no_lateral": 1.0}, {"tilt_deg": 4.0, "total_over_no_lateral": 1.0}], 0.9) == 3.0


def test_the_expected_tilts_lie_on_the_axis():
    assert all(0.0 <= lo < hi <= 10.0 for _, lo, hi, _ in ts.EXPECTED_TILTS)
    assert ts.TILTS_DEG[0] == 0.0 and ts.TILTS_DEG[-1] == ts.REFERENCE_TILT_DEG


def test_the_table_refuses_a_missing_sweep(tmp_path):
    with pytest.raises(FileNotFoundError):
        ts.tilt_table("wp7_a1_900km_20m", folder=tmp_path)


PIN = "data/reference/wp6_p6d_budget"


def test_the_sweep_reproduces_the_pinned_budget_at_ten_and_zero_degrees():
    from tss.config import repo_root
    from tss.studies.wp6_tilt_sweep import check_against_pin, sweep_levels

    pin = repo_root() / PIN
    if not (pin / "wp6_budget_levels.csv.gz").exists():
        pytest.skip("the wp6_budget pin is not on this machine")
    levels = pd.read_csv(pin / "wp6_budget_levels.csv.gz")
    rows = sweep_levels(levels, (0.0, 3.0, 10.0), 10.0)
    check = check_against_pin(rows, pd.read_csv(pin / "wp6_budget_table.csv"), 10.0)
    assert check["at_reference_tilt_m"] < 1e-6 and check["at_zero_tilt_m"] < 1e-6
    ref = {(r["configuration"], r["clutter"], r["tilt_deg"]): r for r in rows}
    assert ref[("wp7_a1_900km_20m", "on", 10.0)]["total_median_m"] > ref[("wp7_a1_900km_20m", "on", 3.0)]["total_median_m"]


def test_the_table_returns_one_configuration_by_tilt(tmp_path):
    rows = [
        {"configuration": c, "clutter": cl, "tilt_deg": t, "total_median_m": 10.0 * (1 + t)}
        for c in ("wp7_a1_900km_20m", "wp7_a1_900km_5m") for cl in ("on", "off") for t in (5.0, 0.0)
    ]
    pd.DataFrame(rows).to_csv(tmp_path / "wp6_tilt_sweep.csv", index=False)
    got = ts.tilt_table("wp7_a1_900km_20m", folder=tmp_path)
    assert list(got["tilt_deg"]) == [0.0, 5.0] and list(got["total_median_m"]) == [10.0, 60.0]
    assert list(got.columns) == ["tilt_deg", "total_median_m"]
    with pytest.raises(KeyError):
        ts.tilt_table("wp7_a1_700km_20m", folder=tmp_path)
    with pytest.raises(KeyError):
        ts.tilt_table({"altitude_km": 900, "antenna_length_m": 20, "sweep": "A2"}, folder=tmp_path)
    assert list(ts.tilt_table({"altitude_km": 900, "antenna_length_m": 5}, folder=tmp_path, clutter="off")["tilt_deg"]) == [0.0, 5.0]
