"""The truth height at the density of each retrieved point (WP6 Phase 1b).

SCI-07 scores the height error at matched density, and SCI-18's coverage needs
that error point by point, with the points that have no match marked rather
than dropped.  ``truth_altitude_at_density_m`` returns one entry per retrieved
point, NaN where the density falls outside what the truth topside covers, and
``height_error_at_matched_density_m`` is its finite part, unchanged.
"""

from __future__ import annotations

import numpy as np

from tss.constants import density_from_plasma_frequency
from tss.interfaces import DensityProfile, IonosphereState
from tss.l5_assessment.scoring import height_error_at_matched_density_m, truth_altitude_at_density_m

ALT_S, F0, H = 5.0e5, 5.0e5, 8.0e4


def _truth() -> IonosphereState:
    alt = np.linspace(2.0e5, ALT_S, 400)
    f_n = F0 * np.exp((ALT_S - alt) / (2.0 * H))
    return IonosphereState(alt_m=alt, ne=density_from_plasma_frequency(f_n), lat_deg=0.0, lon_deg=0.0,
                           epoch="2026-01-01T00:00:00Z", source="exponential topside")


def _profile(offset_m: float, alt: np.ndarray) -> DensityProfile:
    f_n = F0 * np.exp((ALT_S - (alt - offset_m)) / (2.0 * H))
    return DensityProfile(alt_m=alt, ne=density_from_plasma_frequency(f_n))


def test_the_truth_height_at_each_density_is_the_retrieved_height_less_the_offset():
    alt = np.linspace(2.5e5, 4.9e5, 40)
    t = truth_altitude_at_density_m(_profile(700.0, alt), _truth())
    assert t.shape == alt.shape
    inside = np.isfinite(t)
    assert np.count_nonzero(inside) > 30
    np.testing.assert_allclose(alt[inside] - t[inside], 700.0, atol=2.0)


def test_points_outside_the_truth_density_range_are_nan_not_dropped():
    alt = np.array([1.0e5, 3.0e5, 4.0e5, 6.0e5])   # below the peak side and above the top
    t = truth_altitude_at_density_m(_profile(0.0, alt), _truth())
    assert t.shape == (4,)
    assert np.isnan(t[3]) and np.isfinite(t[1]) and np.isfinite(t[2])


def test_the_height_error_is_the_finite_part_of_it():
    alt = np.linspace(1.5e5, 5.5e5, 80)
    p = _profile(-350.0, alt)
    t = truth_altitude_at_density_m(p, _truth())
    ok = np.isfinite(t)
    np.testing.assert_array_equal(height_error_at_matched_density_m(p, _truth()), (alt - t)[ok])


def test_a_profile_with_a_nan_point_keeps_its_place():
    alt = np.linspace(2.5e5, 4.9e5, 10)
    p = _profile(0.0, alt)
    ne = p.ne.copy()
    ne[4] = np.nan
    t = truth_altitude_at_density_m(DensityProfile(alt_m=alt, ne=ne), _truth())
    assert t.shape == alt.shape and np.isnan(t[4]) and np.all(np.isfinite(np.delete(t, 4)))


def test_a_dip_in_the_truth_topside_does_not_leave_the_height_non_monotonic():
    """Code review M-06: the kept truth points are strictly monotonic in density, not only against a neighbour."""
    truth = _truth()
    ne = truth.ne.copy()
    # Going up in altitude: n, 0.85 n, 0.8 n, then the original 0.97 n.  Read from the top the density rises
    # 0.97, 0.8, 0.85, 1.0, so a test against the neighbour alone keeps 0.85, which is below the 0.97 above it.
    ne[200], ne[201] = 0.85 * ne[199], 0.80 * ne[199]
    ne[202] = 0.97 * ne[199]
    dipped = IonosphereState(alt_m=truth.alt_m, ne=ne, lat_deg=0.0, lon_deg=0.0,
                             epoch="2026-01-01T00:00:00Z", source="topside with a dip")
    # 0.98 n is crossed first at 351.1 km on the way down from the top.  A test against the neighbour alone keeps
    # the 0.85 n point, interpolates between it and the 1.0 n point below, and returns 349.7 km, under the point
    # that has 0.97 n.
    probe = DensityProfile(alt_m=np.array([3.50e5]), ne=np.array([0.98 * ne[199]]))
    t = truth_altitude_at_density_m(probe, dipped)
    assert np.isfinite(t[0]) and t[0] > 3.505e5
