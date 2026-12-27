"""Case B, phase B2: the stratified closure test of oblique links and its study."""

from __future__ import annotations

import math

import numpy as np

from tss.l1_propagation import oblique_links as ol
from tss.l1_propagation.stratified_link import QUIET_DAYTIME
from tss.studies import oblique_b2 as b

R = 6371.0e3


def test_the_tabulated_profile_reproduces_the_chapman_one_and_its_closure():
    h = np.arange(60e3, 1000e3, 5e3)
    tp = ol.TabulatedProfile(h, QUIET_DAYTIME.density(h))
    assert np.allclose(tp.density(300e3), QUIET_DAYTIME.density(300e3), rtol=1e-4)
    f = np.array([6e6, 10e6])
    a = ol.closure_ranges(QUIET_DAYTIME, R + 890e3, f)
    c = ol.closure_ranges(tp, R + 890e3, f)
    assert np.allclose(a, c, atol=1e-5)


def test_the_two_satellite_chartier_geometry_reproduces_the_nisc_oblique_link():
    """The same Chapman ionosphere as nisc-verify: 21 frequencies from 7.8 to 11.8 MHz at 0.2 MHz steps."""
    res = b.two_satellite_check({**b.DEFAULTS})
    d = res["cases"]["chapman_chartier"]["oblique"]
    assert d["closed"] == 21 and math.isclose(d["f_min_mhz"], 7.8) and math.isclose(d["f_max_mhz"], 11.8)
    assert math.isclose(res["central_angle_deg"], 8.99, abs_tol=0.01)


def test_the_vertical_link_closes_between_the_plasma_frequency_at_the_spacecraft_and_the_peak():
    f = np.arange(1e6, 14e6, 1e6)
    ok = ol.vertical_closes(QUIET_DAYTIME, 890e3, f)
    assert not ok[0] and ok[5] and not ok[-1]


def test_walker_pattern_has_the_requested_size_and_equal_radius():
    orbits = ol.walker_orbits(900e3, 80.0, 12, 3, 1)
    assert len(orbits) == 12
    u = ol.unit_vectors(orbits, 0.0)
    assert np.allclose(np.linalg.norm(u, axis=1), 1.0)
    th = ol.central_angles(u)
    assert np.allclose(np.diag(th), 0.0, atol=1e-6) and np.allclose(th, th.T)


def test_snapshot_metrics_counts_pairs_inside_the_closure_range():
    theta = np.radians(np.array([[0.0, 5.0, 40.0], [5.0, 0.0, 40.0], [40.0, 40.0, 0.0]]))
    rng = np.array([[0.0, math.radians(10.0)], [math.radians(30.0), math.radians(50.0)], [np.nan, np.nan]])
    m = b.snapshot_metrics(theta, rng, np.array([3.0, 6.0, 12.0]))
    assert m["n_pairs"] == 3 and m["pairs_closed_any"] == 3
    assert math.isclose(m["share_pair_freq"], 3 / 9) and m["share_sats_with_partner"] == 1.0


def test_reach_grows_with_altitude_for_a_profile():
    f = np.array([4e6, 8e6])
    low = np.nanmax(ol.closure_ranges(QUIET_DAYTIME, R + 500e3, f)[:, 1])
    high = np.nanmax(ol.closure_ranges(QUIET_DAYTIME, R + 1400e3, f)[:, 1])
    assert high > low
