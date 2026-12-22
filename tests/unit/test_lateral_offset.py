"""Lateral deviation of a vertically sounding ray (WP6 Phase 4; Budden 1961, section 13.13).

The wave normal of a vertical sounding stays vertical, but the ray does not: it is deviated in the magnetic
meridian by the slope of equation 13.44.  These tests hold the slope to its own definition (the normal to the
refractive-index surface, found by finite differences of the Appleton-Hartree index, which uses none of the algebra
of 13.43 and 13.44), to the two statements the book makes about it (the ordinary ray is perpendicular to the field
at its reflection level, and the ordinary ray goes toward the nearer magnetic pole and the extraordinary ray toward
the equator), and the offset to a quadrature of that independent slope.  The convention: x is toward magnetic north,
z is up, the slope ``dx/dz`` is that of the ray path, and the offset is the displacement of the reflection point
from the point beneath the spacecraft.
"""

from __future__ import annotations

import numpy as np
import pytest
from scipy.integrate import quad

from tss.constants import density_from_plasma_frequency, gyrofrequency, plasma_frequency
from tss.l1_propagation import magnetoionic as mi

# Magnetic dip (degrees, north positive) and the direction cosines of the field line:
# l along the horizontal toward magnetic north, n along the vertical, up positive.
DIPS_DEG = (-70.0, -45.0, -10.0, 10.0, 25.0, 45.0, 60.0, 80.0)


def line_cosines(dip_deg: float) -> tuple[float, float]:
    """Direction cosines (l, n) of a field that dips by ``dip_deg``, x magnetic north, z up (down in the north)."""
    d = np.radians(dip_deg)
    return float(np.cos(d)), float(-np.sin(d))


def slope_from_index_surface(x: float, y: float, lc: float, n: float, mode: str) -> float:
    """``dx/dz`` of the ray from the refractive-index surface, independent of Budden's 13.43 and 13.44.

    The ray is normal to the index surface ``r = mu(psi)``, with psi the angle the wave normal makes with the
    vertical, so ``dx/dz = -(1/mu) dmu/dpsi`` at psi = 0.  The angle between the wave normal and the field line
    follows from ``cos(theta_k) = n cos(psi) + l sin(psi)``.
    """
    h = 1.0e-6

    def mu(psi: float) -> float:
        c = n * np.cos(psi) + lc * np.sin(psi)
        theta_k = np.arccos(np.clip(c, -1.0, 1.0))
        return float(np.sqrt(mi.refractive_index_squared(x, y, theta_k, mode)))

    return -(mu(h) - mu(-h)) / (2.0 * h) / mu(0.0)


@pytest.mark.parametrize("mode", ["O", "X"])
@pytest.mark.parametrize("dip_deg", DIPS_DEG)
@pytest.mark.parametrize("y", [0.3, 0.7, 0.95])
def test_slope_is_the_normal_to_the_index_surface(mode, dip_deg, y):
    lc, n = line_cosines(dip_deg)
    top = 0.9 if mode == "O" else 0.9 * (1.0 - y)
    for x in np.linspace(0.05, 1.0, 6) * top:
        got = float(mi.lateral_slope(x, y, lc, n, mode))
        want = slope_from_index_surface(x, y, lc, n, mode)
        assert got == pytest.approx(want, rel=2.0e-5, abs=1.0e-8), (mode, dip_deg, y, x)


@pytest.mark.parametrize("dip_deg", DIPS_DEG)
def test_ordinary_ray_above_the_gyrofrequency_and_below_it(dip_deg):
    """Below the gyrofrequency the ordinary wave is still the upper-sign root, so the slope has the same form."""
    lc, n = line_cosines(dip_deg)
    for y in (1.3, 2.0):
        for x in (0.2, 0.6, 0.9):
            assert float(mi.lateral_slope(x, y, lc, n, "O")) == pytest.approx(
                slope_from_index_surface(x, y, lc, n, "O"), rel=2.0e-5, abs=1.0e-8)


@pytest.mark.parametrize("dip_deg", DIPS_DEG)
def test_ordinary_ray_is_perpendicular_to_the_field_where_it_reflects(dip_deg):
    """Budden p. 247: at X = 1, dx/dz = -n/l = -cot(theta), the ray path perpendicular to the field."""
    lc, n = line_cosines(dip_deg)
    s = float(mi.lateral_slope(1.0, 0.6, lc, n, "O"))
    assert s == pytest.approx(-n / lc, rel=1.0e-12)
    # the ray direction (s, 1) has no component along the field line (l, n)
    assert (s * lc + 1.0 * n) == pytest.approx(0.0, abs=1.0e-12)


@pytest.mark.parametrize("dip_deg", DIPS_DEG)
def test_ordinary_toward_the_nearer_pole_and_extraordinary_toward_the_equator(dip_deg):
    """Budden p. 247.  North is positive x; in the south the nearer pole is to the south."""
    lc, n = line_cosines(dip_deg)
    towards_pole = np.sign(dip_deg)                 # +1 north (pole is north), -1 south
    for x in (0.2, 0.5, 0.8):
        so = float(mi.lateral_slope(x, 0.5, lc, n, "O"))
        sx = float(mi.lateral_slope(x * 0.4, 0.5, lc, n, "X"))
        assert np.sign(so) == towards_pole
        assert np.sign(sx) == -towards_pole


def test_no_slope_at_the_magnetic_equator_or_pole_or_without_a_field():
    assert float(mi.lateral_slope(0.5, 0.5, 1.0, 0.0, "O")) == 0.0       # field horizontal
    assert float(mi.lateral_slope(0.5, 0.5, 0.0, 1.0, "O")) == 0.0       # field vertical
    assert float(mi.lateral_slope(0.5, 0.0, 0.6, 0.8, "O")) == 0.0       # no field
    assert float(mi.lateral_slope(0.0, 0.5, 0.6, 0.8, "O")) == 0.0       # no plasma


def test_slope_is_even_under_reversing_the_field_line():
    s1 = float(mi.lateral_slope(0.6, 0.5, 0.6, -0.8, "O"))
    s2 = float(mi.lateral_slope(0.6, 0.5, -0.6, 0.8, "O"))
    assert s1 == pytest.approx(s2, rel=1.0e-12)


# ---- the offset through a profile -------------------------------------------------------------------------------

ALT_TOP_M = 8.0e5


def ramp_profile(f_top_hz: float = 4.0e6, thickness_m: float = 3.0e5, n_pts: int = 301):
    """Plasma frequency rising linearly from 0 at the top of the profile to f_top_hz thickness_m below."""
    alt = np.linspace(ALT_TOP_M - thickness_m, ALT_TOP_M, n_pts)
    f_n = f_top_hz * (ALT_TOP_M - alt) / thickness_m
    return alt, density_from_plasma_frequency(f_n)


def uniform_field(b_t: float, dip_deg: float, n_pts: int, decl_deg: float = 0.0) -> np.ndarray:
    """(3, N) north, east, down in tesla for a field of constant magnitude, dip and declination."""
    d, dec = np.radians(dip_deg), np.radians(decl_deg)
    hor = b_t * np.cos(d)
    col = np.array([hor * np.cos(dec), hor * np.sin(dec), b_t * np.sin(d)])
    return np.repeat(col[:, None], n_pts, axis=1)


def quadrature_offset_m(freq_hz: float, alt, ne, dip_deg: float, b_t: float, mode: str) -> float:
    """The offset by scipy quadrature of the independent slope: -(integral of dx/dz from reflection to the top)."""
    lc, n = line_cosines(dip_deg)
    f_ce = float(gyrofrequency(b_t))
    y = f_ce / freq_hz
    f_grid = plasma_frequency(ne)
    # a ramp: f_N is linear in z, and so is the cutoff in f_N, so invert it for the reflection height
    cutoff = np.array([float(mi.cutoff_frequency(mode, f, f_ce)) for f in f_grid])
    z_r = float(np.interp(freq_hz, cutoff[::-1], alt[::-1]))
    top = float(alt[-1])

    def integrand(z: float) -> float:
        x = (float(np.interp(z, alt, f_grid)) / freq_hz) ** 2
        return slope_from_index_surface(x, y, lc, n, mode)

    value, _ = quad(integrand, z_r, top, limit=200)
    return -value


@pytest.mark.parametrize("mode", ["O", "X"])
@pytest.mark.parametrize("dip_deg", [-60.0, 20.0, 55.0, 75.0])
def test_offset_is_minus_the_integral_of_the_slope(mode, dip_deg):
    b_t = 4.0e-5
    alt, ne = ramp_profile()
    field = uniform_field(b_t, dip_deg, alt.size)
    freqs = np.array([1.5e6, 2.5e6])
    got = mi.lateral_offset_m(freqs, alt, ne, field, mode=mode, earth_radius_m=None)
    for f, g in zip(freqs, got, strict=True):
        want = quadrature_offset_m(float(f), alt, ne, dip_deg, b_t, mode)
        assert g == pytest.approx(want, rel=2.0e-4), (mode, dip_deg, f)


def test_the_offset_is_measured_on_the_ground_under_a_curved_shell():
    """The ray moves along the tangent at each height, and the ground distance under it is shorter by R / (R + z).

    The flat-Earth sum is the limit of a large radius, and the curved one is the flat integrand weighted by that factor,
    so it lies between the flat sum times R / (R + h_sat) and the flat sum.  (A PHaRLAP trace through a horizontally
    uniform ionosphere gave the same ratio: WP6 P4, ``docs/error-budget.md``.)
    """
    alt, ne = ramp_profile()
    f = np.array([1.5e6, 2.5e6])
    field = uniform_field(4.0e-5, 55.0, alt.size)
    flat = mi.lateral_offset_m(f, alt, ne, field, mode="O", earth_radius_m=None)
    huge = mi.lateral_offset_m(f, alt, ne, field, mode="O", earth_radius_m=1.0e15)
    np.testing.assert_allclose(huge, flat, rtol=1.0e-9)
    r = 6.371e6
    curved = mi.lateral_offset_m(f, alt, ne, field, mode="O", earth_radius_m=r)
    ratio = curved / flat
    assert np.all(ratio < 1.0) and np.all(ratio > r / (r + ALT_TOP_M))
    # against a quadrature of the weighted independent slope
    lc, n = line_cosines(55.0)
    f_ce = float(gyrofrequency(4.0e-5))
    f_grid = plasma_frequency(ne)
    for freq, got in zip(f, curved, strict=True):
        z_r = float(np.interp(freq, f_grid[::-1], alt[::-1]))

        def integrand(z, freq=freq):
            x = (float(np.interp(z, alt, f_grid)) / freq) ** 2
            return slope_from_index_surface(x, f_ce / freq, lc, n, "O") * r / (r + z)

        value, _ = quad(integrand, z_r, float(alt[-1]), limit=200)
        assert got == pytest.approx(-value, rel=2.0e-4)


def test_the_default_is_the_curved_ground_distance():
    alt, ne = ramp_profile()
    f = np.array([2.0e6])
    field = uniform_field(4.0e-5, 55.0, alt.size)
    assert mi.lateral_offset_m(f, alt, ne, field)[0] == mi.lateral_offset_m(f, alt, ne, field, earth_radius_m=6.371e6)[0]


def test_zero_field_gives_zero_offset():
    alt, ne = ramp_profile()
    zero = np.zeros((3, alt.size))
    out = mi.lateral_offset_m(np.array([1.0e6, 2.0e6, 3.0e6]), alt, ne, zero, mode="O")
    assert np.all(out == 0.0)


def test_zero_offset_at_the_dip_equator_and_over_the_pole():
    alt, ne = ramp_profile()
    for dip in (0.0, 90.0):
        out = mi.lateral_offset_m(np.array([2.0e6]), alt, ne, uniform_field(4.0e-5, dip, alt.size), mode="O")
        assert abs(out[0]) < 1.0e-6


def test_topside_signs_are_the_reverse_of_the_ground_sounder():
    """The ray from the spacecraft descends along the reversed path, so the ordinary reflection point lies on the
    equatorward side of the point beneath the spacecraft and the extraordinary one on the poleward side."""
    alt, ne = ramp_profile()
    f = np.array([2.0e6])
    north = uniform_field(4.0e-5, 55.0, alt.size)
    assert mi.lateral_offset_m(f, alt, ne, north, mode="O")[0] < 0.0
    assert mi.lateral_offset_m(f, alt, ne, north, mode="X")[0] > 0.0
    south = uniform_field(4.0e-5, -55.0, alt.size)
    assert mi.lateral_offset_m(f, alt, ne, south, mode="O")[0] > 0.0
    assert mi.lateral_offset_m(f, alt, ne, south, mode="X")[0] < 0.0


def test_mirror_hemisphere_flips_the_sign_only():
    alt, ne = ramp_profile()
    f = np.array([1.0e6, 3.0e6])
    a = mi.lateral_offset_m(f, alt, ne, uniform_field(4.0e-5, 50.0, alt.size), mode="O")
    b = mi.lateral_offset_m(f, alt, ne, uniform_field(4.0e-5, -50.0, alt.size), mode="O")
    assert np.allclose(a, -b, rtol=1.0e-12)


def test_offset_grows_with_depth():
    alt, ne = ramp_profile()
    f = np.array([0.5e6, 1.5e6, 2.5e6, 3.5e6])
    out = mi.lateral_offset_m(f, alt, ne, uniform_field(4.0e-5, 55.0, alt.size), mode="O")
    assert np.all(np.diff(np.abs(out)) > 0.0)


def test_no_reflection_gives_nan():
    alt, ne = ramp_profile(f_top_hz=4.0e6)
    f = np.array([5.0e6, 1.0e5])      # above the deepest plasma frequency; X below the gyrofrequency
    field = uniform_field(4.0e-5, 55.0, alt.size)
    assert np.isnan(mi.lateral_offset_m(f[:1], alt, ne, field, mode="O")[0])
    assert np.isnan(mi.lateral_offset_m(f[1:], alt, ne, field, mode="X")[0])


def test_geographic_components_follow_the_declination():
    alt, ne = ramp_profile()
    f = np.array([2.0e6])
    f_h = uniform_field(4.0e-5, 55.0, alt.size, decl_deg=0.0)
    along = mi.lateral_offset_m(f, alt, ne, f_h, mode="O")[0]
    ne_out = mi.lateral_offset_ne_m(f, alt, ne, uniform_field(4.0e-5, 55.0, alt.size, decl_deg=30.0), mode="O")
    assert ne_out.shape == (1, 2)
    assert ne_out[0, 0] == pytest.approx(along * np.cos(np.radians(30.0)), rel=1.0e-9)
    assert ne_out[0, 1] == pytest.approx(along * np.sin(np.radians(30.0)), rel=1.0e-9)


def test_a_field_of_the_wrong_shape_is_refused():
    alt, ne = ramp_profile()
    with pytest.raises(ValueError):
        mi.lateral_offset_m(np.array([2.0e6]), alt, ne, np.zeros((2, alt.size)), mode="O")


def test_unknown_mode_is_refused():
    with pytest.raises(ValueError):
        mi.lateral_slope(0.5, 0.5, 0.6, 0.8, "Z")
