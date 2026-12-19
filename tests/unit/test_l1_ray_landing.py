"""Code review A-H02: the Newton ray solvers land on their offset or refuse.

Started from the paraxial ray ``q = X / P'``, a solver whose start lay beyond the
turning limit (0.95 times the least refractive index on the path) took
``sqrt(mu^2 - q^2)`` of a negative number and returned NaN, and one whose offset
was beyond the reach of the limit returned a ray that did not land.
"""

from __future__ import annotations

import numpy as np
import pytest

from tss.l1_propagation.plate_echo import (
    ExponentialTopside,
    _ray_integrals,
    _solve,
    check_rays_landed,
)
from tss.l1_propagation.sheet_echo import _rays

NODES, WEIGHTS = np.polynomial.legendre.leggauss(64)
PROFILE = ExponentialTopside()


def _reach_at_cap(f_hz, depth_m):
    db = np.array([depth_m])
    d = 0.5 * db[:, None] * (1.0 + NODES[None, :])
    half = 0.5 * db[:, None] * WEIGHTS[None, :]
    mu2 = PROFILE.mu_squared(f_hz, d)
    cap = 0.95 * np.sqrt(mu2.min(axis=1))
    return float(_ray_integrals(cap, mu2, half)[0][0]), float(np.sqrt(mu2.min()) * np.sum(half / np.sqrt(mu2)))


def test_a_start_beyond_the_cap_no_longer_gives_nan():
    f, depth = 5.0e6, 400.0e3
    reach, paraxial_threshold = _reach_at_cap(f, depth)
    offset = 0.5 * (paraxial_threshold + reach)          # start beyond the cap, ray still reachable
    assert paraxial_threshold < offset < reach
    p, pg = _solve(np.array([offset]), 0.0, np.array([depth]), f, PROFILE, NODES, WEIGHTS, 8)
    assert np.isfinite(p[0]) and np.isfinite(pg[0]) and pg[0] >= depth


def test_an_offset_beyond_the_reach_of_the_cap_is_refused():
    f, depth = 5.0e6, 400.0e3
    reach, _ = _reach_at_cap(f, depth)
    with pytest.raises(ValueError, match="does not reach"):
        _solve(np.array([1.5 * reach]), 0.0, np.array([depth]), f, PROFILE, NODES, WEIGHTS, 8)


def test_a_near_offset_still_lands_as_before():
    f, depth = 5.0e6, 400.0e3
    offset = 50.0e3
    p, _ = _solve(np.array([offset]), 0.0, np.array([depth]), f, PROFILE, NODES, WEIGHTS, 8)
    assert np.isfinite(p[0]) and p[0] >= np.hypot(offset, depth) * 0.5


def test_the_sheet_solver_has_the_same_guard():
    f, depth = 5.0e6, 400.0e3
    reach, paraxial_threshold = _reach_at_cap(f, depth)
    offset = 0.5 * (paraxial_threshold + reach)
    p, pg, q = _rays(np.array([offset]), 0.0, np.array([depth]), f, PROFILE, NODES, WEIGHTS, 8, None)
    assert np.all(np.isfinite(p)) and np.all(np.isfinite(pg)) and np.all(np.isfinite(q))
    with pytest.raises(ValueError, match="does not reach"):
        _rays(np.array([1.5 * reach]), 0.0, np.array([depth]), f, PROFILE, NODES, WEIGHTS, 8, None)


def test_check_rays_landed_treats_nan_as_a_miss():
    check_rays_landed(np.array([1000.0]), np.array([1000.0]))
    with pytest.raises(ValueError):
        check_rays_landed(np.array([np.nan]), np.array([1000.0]))
