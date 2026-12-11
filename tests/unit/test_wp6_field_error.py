"""The field-model error study (WP6 P3): its perturbations, its height shifts and one Chapman case."""

from __future__ import annotations

import math
from types import SimpleNamespace

import numpy as np
import pytest

from tss.studies import wp6_field_error as fe


def test_the_perturbations_follow_the_published_errors():
    p = fe.perturbations(50_000.0)
    assert p["magnitude+ sd"]["magnitude_frac"] == pytest.approx(178.0 / 50_000.0)
    assert p["magnitude- ci954"]["magnitude_frac"] == pytest.approx(-432.0 / 50_000.0)
    assert p["toward vertical sd"] == {"direction_deg": 0.29, "azimuth_deg": 0.0}
    assert p["away from vertical ci954"] == {"direction_deg": 0.52, "azimuth_deg": 180.0}
    assert len(p) == 8


def test_list_options_from_the_command_line():
    assert fe._as_list(None) == []
    assert fe._as_list("[smoke, mid_day_max]") == ["smoke", "mid_day_max"]
    assert fe._as_list([0, 40]) == [0, 40]


def _prof(alt_m, ne):
    return SimpleNamespace(alt_m=np.asarray(alt_m, dtype=float), ne=np.asarray(ne, dtype=float))


def test_the_shift_is_taken_at_equal_plasma_frequency():
    from tss.constants import plasma_frequency

    ne = np.array([1.0e10, 2.0e10, 4.0e10, 8.0e10])          # the spacecraft point first
    f0 = float(plasma_frequency(ne[0]))
    base = _prof([5.0e5, 4.6e5, 4.2e5, 3.8e5], ne)
    high = _prof([5.0e5, 4.61e5, 4.22e5, 3.83e5], ne)       # every level too high, by 1, 2 and 3 km
    truth = _prof(np.linspace(1.0e5, 1.0e6, 91), 1.0e12 * np.exp(-np.linspace(1.0e5, 1.0e6, 91) / 1.0e5))
    s = fe.shift_summary(base, high, truth, f0_hz=f0)
    assert s["n_levels"] == 3
    assert s["median_m"] == pytest.approx(2.0e3)
    assert s["deepest_m"] == pytest.approx(3.0e3)
    assert s["density_median_frac"] == pytest.approx(0.02, rel=1e-2)   # 2 km over a 100 km density scale
    with pytest.raises(ValueError):
        fe.shift_summary(base, _prof(base.alt_m, ne * 1.1), truth, f0_hz=f0)


def test_one_chapman_case_has_the_expected_signs():
    rows = fe.chapman_case("smoke", 40.0)
    by = {r["case"]: r for r in rows}
    assert set(by) == {*fe.perturbations(1.0), "dipole"}
    assert all(r["status"] == "ok" and r["n_levels"] > 3 for r in rows)
    # a stronger field, or one tilted toward the vertical, raises the ordinary group index: the levels come out too high
    assert by["magnitude+ sd"]["median_m"] > 0.0 > by["magnitude- sd"]["median_m"]
    assert by["toward vertical sd"]["median_m"] > 0.0 > by["away from vertical sd"]["median_m"]
    assert abs(by["magnitude+ ci954"]["median_m"]) > abs(by["magnitude+ sd"]["median_m"])
    # the IGRF error is tens of metres; the dipole is kilometres
    assert abs(by["magnitude+ sd"]["median_m"]) < 200.0 and abs(by["toward vertical sd"]["median_m"]) < 200.0
    assert abs(by["dipole"]["median_m"]) > 500.0
    assert 30.0 < by["dipole"]["theta_deg"] < 40.0


def test_the_table_by_latitude_takes_the_larger_of_plus_and_minus():
    base = {"profile": "a", "lat_deg": 10.0, "theta_deg": 30.0, "status": "ok", "n_levels": 5,
            "deepest_m": 0.0, "density_median_frac": 0.0}
    rows = [{**base, "case": "magnitude+ sd", "magnitude_frac": 0.004, "median_m": 12.0},
            {**base, "case": "magnitude- sd", "magnitude_frac": -0.004, "median_m": -13.0},
            {**base, "case": "toward vertical sd", "magnitude_frac": math.nan, "median_m": 40.0},
            {**base, "case": "away from vertical sd", "magnitude_frac": math.nan, "median_m": -41.0},
            {**base, "case": "dipole", "magnitude_frac": math.nan, "median_m": -900.0}]
    t = fe.by_latitude(rows, "sd")[0]
    assert t["magnitude_median_m_max"] == 13.0
    assert t["direction_median_m_max"] == 41.0
    assert t["dipole_median_m_max"] == 900.0
    assert t["dipole_median_m_signed_median"] == -900.0
    assert t["magnitude_frac"] == pytest.approx(0.004)


def test_the_exponential_sensitivity_vanishes_for_the_magnitude_across_the_field():
    rows = {r["theta_deg"]: r for r in fe.exponential_sensitivity()}
    assert rows[90.0]["per_pct_magnitude_median_m"] == pytest.approx(0.0, abs=1e-6)
    assert all(r["per_pct_magnitude_median_m"] > 0.0 for t, r in rows.items() if t < 90.0)
    assert all(r["per_deg_toward_vertical_median_m"] > 0.0 for r in rows.values())
