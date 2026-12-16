"""The threshold rule of ``scripts/fit_depletion_reader.py``.  Nothing is trained here.

Layer: tests
WP: WP6
Claims: C2
Requirements: -
"""

from __future__ import annotations

import importlib.util
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[2]


@pytest.fixture(scope="module")
def script():
    spec = importlib.util.spec_from_file_location("fit_depletion_reader", REPO / "scripts" / "fit_depletion_reader.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_the_most_detection_inside_the_false_alarm_cap_is_taken(script):
    assert script.choose([(0.95, 0.08, "a"), (0.85, 0.03, "b"), (0.88, 0.04, "c")])[2] == "c"


def test_equal_detection_goes_to_the_fewer_false_alarms_then_the_first_listed(script):
    assert script.choose([(0.88, 0.03, "a"), (0.88, 0.02, "b"), (0.88, 0.02, "c")])[2] == "b"


def test_with_nothing_inside_the_cap_the_fewest_false_alarms_are_taken(script):
    assert script.choose([(0.95, 0.09, "a"), (0.90, 0.06, "b")])[2] == "b"


def test_the_slope_rule_scores_each_value_of_the_grid(script, monkeypatch):
    by_slope = {v: (0.80 + v, 0.02 if v <= 0.030 else 0.06) for v in script.DEV_SLOPE_GRID}
    monkeypatch.setattr(script, "rates", lambda rows, read, sig: by_slope[sig["slope_m_per_hz"]])
    slope, table = script.choose_slope([], [], {"late_hz": 3.5e5, "window": 3, "slope_m_per_hz": 0.02})
    assert slope == 0.030 and [r["slope_m_per_hz"] for r in table] == list(script.DEV_SLOPE_GRID)
