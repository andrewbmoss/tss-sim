"""SCI-18 in L5: a sigma for every point, and the coverage stated with its tails (WP6).

The height error at matched density is compared with ``alt_sigma_total_m`` (the random sigma
and the bias terms in quadrature, which is what the requirement asks of an uncertainty a user
compares with the truth), the same error with the random sigma alone, and the density error at
matched height with ``ne_sigma``.  The spacecraft's own point has no uncertainty and is left
out.  Gate G1 (Andrew, 5 December 2026): the requirement is scored on whether a sigma is
delivered for every point, and the coverage is stated with its tails (within 1 and 2 sigma,
beyond 3 sigma, the share too high outside 1 sigma), with no band and no pass or fail on it.
"""

from __future__ import annotations

import numpy as np
import pytest

from tss.constants import density_from_plasma_frequency
from tss.interfaces import DensityProfile, IonosphereState
from tss.l5_assessment.requirements_check import check_requirements
from tss.l5_assessment.scoring import profile_metrics

ALT_S, F0, H = 5.0e5, 5.0e5, 8.0e4


def _truth() -> IonosphereState:
    alt = np.linspace(2.0e5, ALT_S, 600)
    f_n = F0 * np.exp((ALT_S - alt) / (2.0 * H))
    return IonosphereState(alt_m=alt, ne=density_from_plasma_frequency(f_n), lat_deg=0.0, lon_deg=0.0,
                           epoch="2026-01-01T00:00:00Z", source="exponential topside")


def _profile(errors_m: np.ndarray, sigma_total: np.ndarray, sigma_random: np.ndarray | None = None, **flags) -> DensityProfile:
    """Points at densities of the truth, each displaced in height by its error; the last is the spacecraft's."""
    n = errors_m.size
    z_true = np.linspace(2.6e5, 4.8e5, n)
    f_n = F0 * np.exp((ALT_S - z_true) / (2.0 * H))
    ne = density_from_plasma_frequency(f_n)
    alt = z_true + errors_m
    sr = sigma_total if sigma_random is None else sigma_random
    return DensityProfile(alt_m=alt, ne=ne, alt_sigma_m=sr, ne_sigma=0.01 * ne,
                          flags={"magnetoionic": True, "alt_sigma_total_m": sigma_total.tolist(), **flags})


def test_the_coverage_is_the_share_of_points_inside_their_total_sigma():
    err = np.array([50.0, -80.0, 120.0, -30.0, 400.0, 90.0, -10.0, 60.0, 700.0, 20.0])
    sig = np.full(10, 100.0)
    m = profile_metrics(_profile(err, sig), _truth())
    assert m["height_coverage_1sigma"] == pytest.approx(0.7, abs=1e-6)       # 120, 400, 700 are outside
    assert m["height_coverage_1sigma_points"] == 10
    assert m["sigma_delivered_for_every_point"] is True


def test_the_tails_are_the_shares_within_two_and_beyond_three_sigma_and_the_side_they_fall():
    err = np.array([50.0, -80.0, 120.0, -30.0, 400.0, 90.0, -10.0, 60.0, 700.0, -250.0])
    m = profile_metrics(_profile(err, np.full(10, 100.0)), _truth())
    assert m["height_coverage_1sigma"] == pytest.approx(0.6, abs=1e-6)       # 120, 400, 700, -250 outside
    assert m["height_coverage_2sigma"] == pytest.approx(0.7, abs=1e-6)       # 400, 700 and -250 beyond 2 sigma
    assert m["height_beyond_3sigma"] == pytest.approx(0.2, abs=1e-6)         # 400 and 700 beyond 3 sigma
    assert m["height_outside_1sigma_high_share"] == pytest.approx(0.75)      # 3 of the 4 outside are too high


def test_the_random_only_coverage_is_lower_where_a_bias_is_in_the_total():
    rng = np.random.default_rng(3)
    err = 300.0 + rng.normal(0.0, 50.0, 400)        # a bias of 300 m and a random 50 m
    total = np.full(400, np.hypot(50.0, 300.0))
    random = np.full(400, 50.0)
    m = profile_metrics(_profile(err, total, random), _truth())
    assert 0.45 < m["height_coverage_1sigma"] < 0.6          # Phi(0.08) for a 300 m bias in a 304 m sigma
    assert m["height_coverage_1sigma_random"] < 0.02


def test_a_point_with_no_uncertainty_is_left_out_and_counted():
    err = np.array([10.0, 20.0, 30.0, 40.0, 0.0])
    sig = np.array([50.0, 50.0, 50.0, 50.0, 0.0])    # the last is exact
    m = profile_metrics(_profile(err, sig), _truth())
    assert m["height_coverage_1sigma"] == pytest.approx(1.0)
    assert m["n_exact_points"] == 1


def test_a_sigma_missing_at_a_point_means_it_was_not_delivered_for_every_point():
    err = np.array([10.0, 20.0, 30.0, 40.0])
    sig = np.array([50.0, np.nan, 50.0, 50.0])
    m = profile_metrics(_profile(err, sig), _truth())
    assert m["sigma_delivered_for_every_point"] is False


def test_without_a_total_sigma_there_is_no_coverage():
    p = DensityProfile(alt_m=np.linspace(3.0e5, 4.0e5, 8), ne=np.linspace(2.0e11, 1.0e11, 8), flags={"magnetoionic": True})
    m = profile_metrics(p, _truth())
    assert m.get("height_coverage_1sigma") is None


def test_the_density_coverage_uses_the_density_sigma_at_matched_height():
    z = np.linspace(2.6e5, 4.8e5, 40)
    truth = _truth()
    ne_t = np.interp(z, truth.alt_m, truth.ne)
    err = np.zeros(40)
    rng = np.random.default_rng(1)
    ne = ne_t * (1.0 + rng.normal(0.0, 0.03, 40))
    p = DensityProfile(alt_m=z, ne=ne, alt_sigma_m=np.full(40, 100.0), ne_sigma=0.03 * ne_t,
                       flags={"magnetoionic": True, "alt_sigma_total_m": [100.0] * 40})
    del err
    m = profile_metrics(p, truth)
    assert 0.55 < m["density_coverage_1sigma"] < 0.8


def _req(delivered, coverage=None):
    metrics: dict = {"profile_scorable": True} if delivered is not None else {}
    if delivered is not None:
        metrics["sigma_delivered_for_every_point"] = delivered
    if coverage is not None:
        metrics["height_coverage_1sigma"] = coverage
    return check_requirements(metrics)["SCI-18"]


@pytest.mark.parametrize("coverage", [0.0, 0.44, 0.68, 0.93, 1.0])
def test_sci_18_passes_on_a_sigma_for_every_point_whatever_the_coverage(coverage):
    r = _req(True, coverage)
    assert r["verdict"] == "goal" and r["metric"] == "sigma_delivered_for_every_point"


def test_sci_18_fails_when_a_point_has_no_sigma():
    assert _req(False, 0.68)["verdict"] == "fail"


def test_sci_18_is_not_evaluated_without_a_total_sigma_and_says_why():
    r = _req(None)
    assert r["verdict"] == "not_evaluated" and r["metric"] == "sigma_delivered_for_every_point" and r["reason"]


def test_the_g1_decision_has_no_band_on_the_coverage():
    from tss.requirements import load_requirements

    req = load_requirements()["SCI-18"]
    assert req.sense == "bool"
    assert "0.60 to 0.76" in req.notes and "withdrawn" in req.notes


def test_the_coverage_and_its_tails_are_carried_in_the_errors_not_scored():
    from tss.l5_assessment.requirements_check import CARRY_IN_ERRORS, METRIC_FOR_REQUIREMENT

    tails = {"height_coverage_1sigma", "height_coverage_2sigma", "height_beyond_3sigma", "height_outside_1sigma_high_share"}
    assert tails <= set(CARRY_IN_ERRORS)
    assert not tails & set(METRIC_FOR_REQUIREMENT.values())


def test_a_profile_cut_to_a_span_with_the_full_flags_is_left_alone():
    """isis1_retrieval scores a copy of the profile cut to the measured heights, with the flags of the whole."""
    from types import SimpleNamespace

    p = _profile(np.array([10.0, 20.0, 30.0, 40.0]), np.full(4, 50.0))
    cut = SimpleNamespace(alt_m=p.alt_m[:3], ne=p.ne[:3], flags=p.flags)
    m = profile_metrics(cut, _truth())
    assert m.get("height_coverage_1sigma") is None
