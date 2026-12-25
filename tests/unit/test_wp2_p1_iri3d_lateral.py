"""The WP2 P1 follow-up on the 3-D IRI lateral offset and its pinned reference.

The study needs MATLAB and PHaRLAP to trace new rays, but the pin carries the ray files, so these tests read the pin
and the closed form needs nothing.
"""

from __future__ import annotations

import json

import numpy as np
import pytest

from tss.config import repo_root
from tss.studies import wp2_p1_iri3d_lateral as study

PIN = repo_root() / "data" / "reference" / "wp2_p1_iri3d_lateral"


def _linear_profile(depth_km: float, freq_mhz: float, sat_km: float = 500.0):
    """X = (depth from the spacecraft) / depth_km, so the cutoff is depth_km below the spacecraft."""
    alt = np.arange(0.0, 601.0, 2.0)
    x = np.clip((sat_km - alt) / depth_km, 0.0, None)
    return alt, x * freq_mhz**2 / study.PF2_MHZ2_PER_M3


def test_the_first_order_shift_has_the_closed_form_for_a_linear_profile_and_a_constant_gradient():
    # mu y' = integral of d mu / d y: for X linear in depth and G constant, y = -G d_r^2 / 2.
    alt, ne = _linear_profile(100.0, 5.0)
    g = 1.0e-3
    z_r, shift_m = study.first_order_shift_m(alt, ne, np.full_like(alt, g), 5.0)
    assert z_r == pytest.approx(400.0, abs=1e-6)
    assert shift_m == pytest.approx(-0.5 * g * 100.0**2 * 1e3, rel=5e-3)


def test_the_first_order_shift_is_linear_in_the_gradient_and_zero_without_one():
    alt, ne = _linear_profile(80.0, 6.0)
    one = study.first_order_shift_m(alt, ne, np.full_like(alt, 1e-3), 6.0)[1]
    two = study.first_order_shift_m(alt, ne, np.full_like(alt, 2e-3), 6.0)[1]
    neg = study.first_order_shift_m(alt, ne, np.full_like(alt, -1e-3), 6.0)[1]
    zero = study.first_order_shift_m(alt, ne, np.zeros_like(alt), 6.0)[1]
    assert two == pytest.approx(2.0 * one, rel=1e-9) and neg == pytest.approx(-one, rel=1e-9) and zero == 0.0
    assert one < 0.0                      # the ray bends toward the lower density, which is to the south for a gradient to the north


def test_the_first_order_shift_refuses_a_frequency_that_does_not_reach_the_cutoff():
    alt, ne = _linear_profile(100.0, 5.0)
    with pytest.raises(ValueError):
        study.first_order_shift_m(alt, ne, np.zeros_like(alt), 50.0)   # X never reaches 1 below the spacecraft


@pytest.mark.skipif(not PIN.is_dir(), reason="the pinned follow-up reference is not in this checkout")
def test_the_pin_says_what_the_summary_cites():
    c = json.loads((PIN / "wp2_p1_iri3d_lateral.json").read_text(encoding="utf-8"))["checks"]
    assert c["n_rays"] == 24 and c["reproduces_pin_max_m"] < 0.01                      # the same trace as the pinned wp6_p4_lateral
    assert c["n_within_10pct_uniform"] == 24 and c["n_rows_all_within_10pct_iri3d"] == 0   # the finding being explained
    assert max(c["tolerance_max_m_O"], c["tolerance_max_m_X"], c["grid_max_m_O"], c["grid_max_m_X"]) < 50.0   # not the toolkit
    assert c["replay_rel_diff_max"] < 0.02                                             # one gradient at the origin is enough
    lo, hi = c["estimate_north_ratio_range"]
    assert 1.05 < lo < hi < 1.25                                                      # the independent estimate, high by 10 to 17 %
    assert c["sum_residual_max_m"] < 400.0
    manifest = json.loads((PIN / "manifest.json").read_text(encoding="utf-8"))
    assert manifest["git"]["dirty"] is False                                           # run with --strict on a clean tree


@pytest.mark.skipif(not PIN.is_dir(), reason="the pinned follow-up reference is not in this checkout")
def test_the_pin_rebuilds_from_its_own_copies_of_the_inputs():
    rays = study.load_rays(PIN / f"wp2p1_iri3d_rays_{study.TAG}.csv")
    grad = study.load_gradient(PIN / f"wp2p1_iri3d_gradient_{study.TAG}.csv")
    pin = study.load_pin(repo_root() / "data" / "reference" / "wp6_p4_lateral" / study.LAT_PIN_FILE)
    rows = study.build_rows(rays, grad, pin)
    again = study.checks(rows)
    saved = json.loads((PIN / "wp2_p1_iri3d_lateral.json").read_text(encoding="utf-8"))["checks"]
    assert again["sum_residual_max_m"] == pytest.approx(saved["sum_residual_max_m"])
    assert again["replay_rel_diff_max"] == pytest.approx(saved["replay_rel_diff_max"])
