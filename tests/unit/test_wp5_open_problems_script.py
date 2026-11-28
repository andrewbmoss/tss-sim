"""The diagnosis of the three open problems of ``wp5_route_one`` (``scripts/wp5_open_problems.py``)."""

from __future__ import annotations

import dataclasses
import importlib.util
import math
import sys
from pathlib import Path

import numpy as np
import pytest

from tss.studies import c3_verify as cv


@pytest.fixture(scope="module")
def script():
    path = Path(__file__).resolve().parents[2] / "scripts" / "wp5_open_problems.py"
    spec = importlib.util.spec_from_file_location("wp5_open_problems", path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod  # for the process pool
    spec.loader.exec_module(mod)
    return mod


@dataclasses.dataclass(frozen=True)
class _Record:
    samples: np.ndarray
    fs_hz: float


def test_following_a_tone_keeps_its_phase_at_the_gates_centre(script):
    fs, n, first, ref = 1.0e5, 2000, 400, 20.0e3
    t = np.arange(n) / fs
    t_ref = float(np.mean(t[first:]))
    beats = np.array([ref + 40.0, ref - 25.0])
    records = [_Record(np.exp(1j * (2 * math.pi * f * (t - t_ref) + 0.7))[None, :], fs) for f in beats]
    for record in script.follow_gate(records, beats, ref, first):
        z = np.sum(record.samples[0][first:] * np.exp(-2j * math.pi * ref * (t[first:] - t_ref)))
        assert abs(z) == pytest.approx(n - first, rel=1e-9)
        assert np.angle(z) == pytest.approx(0.7, abs=1e-9)


@pytest.mark.parametrize("name", ["free_5MHz_500km", "plasma_5MHz_mu0.5"])
@pytest.mark.parametrize("drift", [0.0, 25.0])
def test_the_exact_geometry_of_the_facets_centre_gives_the_predicted_tilt_bias(script, name, drift):
    env = {e.name: e for e in cv.ENVIRONMENTS}[name]
    a = math.radians(1.0)
    got = script.exact_tilt_bias_mps(env, a, drift)
    assert got == pytest.approx(cv.predicted_tilt_bias_mps(env, a), abs=0.02)


def test_a_long_curved_sheet_sweeps_by_its_heading_and_curvature(script):
    h, radius = 500e3, 2310e3
    along = h / (h + radius)
    assert script.sheet_slope_ratio_geometry(0.0, h, radius) == pytest.approx(along)
    assert script.sheet_slope_ratio_geometry(math.pi / 2, h, radius) == pytest.approx(1.0)
    assert script.sheet_slope_ratio_geometry(math.pi / 4, h, radius) == pytest.approx(0.5 + 0.5 * along)


@pytest.mark.slow
def test_the_tiers_following_gate_meets_the_tilt_test_where_the_fixed_one_missed(script):
    """The largest miss of the reference run: plasma 3 MHz, 1 degree, ``joint``."""
    rows = {r["estimator"]: r for r in script.tilt_case("B_plasma_3MHz_mu0.5_t1_v0")}
    row = rows["joint"]
    allowed = 0.01 * abs(row["formula_bias_mps"])
    assert abs(row["fixed_gate_minus_formula_mps"]) > allowed
    assert abs(row["tier_follow_minus_formula_mps"]) < allowed
