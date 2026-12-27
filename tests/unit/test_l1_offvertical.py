"""Phase A1 of the oblique-echo plan: the off-vertical truth echoes of tss.l1_propagation.offvertical.

A tilted layer must reproduce the vertical tier at zero tilt and shorten the group path by cos(tilt), a bubble wall
must reflect only between the local plasma frequency and sqrt(density_ratio) times it, and the integral behind both
must match a closed form.
"""

from __future__ import annotations

import math

import numpy as np
import pytest

from tss.constants import C_LIGHT, PLASMA_CONST
from tss.interfaces import IonosphereState, PlatformState
from tss.l1_propagation import offvertical as ov
from tss.l1_propagation.analytic import AnalyticPropagation
from tss.l1_propagation.clutter import is_clutter_flag

H_SAT = 700e3
FREQ = np.arange(1.0e6, 9.0e6, 0.25e6)


def _state():
    alt = np.linspace(200e3, 1000e3, 801)
    h = (alt - 300e3) / 60e3
    ne = 1e12 * np.exp(0.5 * (1.0 - h - np.exp(-h)))
    return IonosphereState(alt_m=alt, ne=ne, nu=np.full(alt.shape, 100.0), lat_deg=0.0, lon_deg=0.0)


def _platform(v_ned=(0.0, 0.0, 0.0)):
    return PlatformState(alt_m=H_SAT, lat_deg=0.0, lon_deg=0.0, velocity_ned_mps=np.array(v_ned, dtype=float))


def _fn_sat(state):
    return float(PLASMA_CONST * math.sqrt(np.interp(H_SAT, state.alt_m, state.ne)))


def _vertical(state, platform):
    return AnalyticPropagation(modes=("O",)).echoes(state, platform, FREQ, np.random.default_rng(0))


def _match(base, extra):
    """Base rows (real echoes) at the frequencies of ``extra``."""
    idx = [int(np.where(np.isclose(base.freq_hz, f))[0][0]) for f in extra.freq_hz]
    return np.asarray(idx)


def test_zero_tilt_layer_reproduces_the_vertical_tier():
    state, plat = _state(), _platform()
    base = _vertical(state, plat)
    e = ov.off_vertical_echoes(state, plat, FREQ, structure=ov.TiltedLayer(tilt_deg=0.0))
    i = _match(base, e)
    assert e.freq_hz.size > 10
    assert np.allclose(e.group_delay_s, base.group_delay_s[i], rtol=1e-4)
    assert np.allclose(e.absorption_db, base.absorption_db[i], rtol=1e-3, atol=1e-4)
    assert np.allclose(e.reflection_alt_m, base.reflection_alt_m[i], atol=50.0)


@pytest.mark.parametrize("tilt", [3.0, 10.0, 25.0])
def test_a_tilted_layer_shortens_the_group_path_by_cos_tilt(tilt):
    state, plat = _state(), _platform()
    base = _vertical(state, plat)
    e = ov.off_vertical_echoes(state, plat, FREQ, structure=ov.TiltedLayer(tilt_deg=tilt, azimuth_deg=40.0))
    i = _match(base, e)
    c = math.cos(math.radians(tilt))
    assert np.allclose(e.group_delay_s, c * base.group_delay_s[i], rtol=1e-4)
    assert np.allclose(e.absorption_db, c * base.absorption_db[i], rtol=2e-3, atol=1e-4)
    assert np.allclose(e.aoa_deg, tilt)
    assert all(is_clutter_flag(x) and ov.is_offvertical_flag(x) for x in e.flags)


def test_the_group_path_integral_matches_a_linear_ramp():
    # X = s / s_r gives the integral of ds / sqrt(1 - s / s_r) = 2 s_r.
    f, s_r = 5.0e6, 120e3
    n_c = (f / PLASMA_CONST) ** 2

    def ne(s):
        return n_c * np.asarray(s, dtype=float) / s_r

    p, a = ov._path(ne, lambda s: np.zeros(np.shape(s)), f, s_r)
    assert p == pytest.approx(2.0 * s_r, rel=1e-5)
    assert a == pytest.approx(0.0, abs=1e-9)
    assert ov._first_crossing(ne, n_c, 300e3) == pytest.approx(s_r, rel=1e-9)
    assert ov._first_crossing(ne, n_c, 100e3) is None


def test_a_wall_echo_exists_only_between_the_band_edges():
    state, plat = _state(), _platform()
    ratio = 10.0
    wall = ov.BubbleWall(distance_m=80e3, scale_length_m=8e3, density_ratio=ratio, tilt_deg=90.0)
    e = ov.off_vertical_echoes(state, plat, FREQ, structure=wall)
    f_in = _fn_sat(state)
    f_out = f_in * math.sqrt(ratio)
    assert e.freq_hz.size > 5
    assert e.freq_hz.min() > f_in and e.freq_hz.max() < f_out
    inside = (FREQ > f_in * 1.001) & (FREQ < f_out * 0.999)
    assert set(e.freq_hz) == set(FREQ[inside])
    # The group delay is never shorter than the straight path to the reflection point.
    geo = ov.wall_echo_geometry(state, plat, wall, e.freq_hz)
    assert np.all(e.group_delay_s * C_LIGHT / 2.0 >= geo["s_reflect_m"] - 1.0)
    assert np.allclose(e.aoa_deg, 90.0)
    assert np.allclose(geo["reflection_alt_m"], H_SAT)


def test_mid_band_wall_echo_sits_near_the_wall_distance():
    state, plat = _state(), _platform()
    wall = ov.BubbleWall(distance_m=80e3, scale_length_m=2e3, density_ratio=100.0)
    e = ov.off_vertical_echoes(state, plat, np.array([_fn_sat(state) * 5.0]), structure=wall)
    r_km = e.group_delay_s[0] * C_LIGHT / 2e3
    assert 79.0 < r_km < 90.0


def test_structures_that_cannot_reflect_are_refused():
    with pytest.raises(ValueError):
        ov.BubbleWall(distance_m=50e3, density_ratio=1.0)
    with pytest.raises(ValueError):
        ov.TiltedLayer(tilt_deg=90.0)


def test_doppler_follows_the_line_of_sight_to_the_wall():
    state = _state()
    v = 7500.0
    plat = _platform((v, 0.0, 0.0))
    f = np.array([_fn_sat(state) * 2.0])
    along = ov.off_vertical_echoes(state, plat, f, structure=ov.BubbleWall(distance_m=60e3, azimuth_deg=0.0))
    across = ov.off_vertical_echoes(state, plat, f, structure=ov.BubbleWall(distance_m=60e3, azimuth_deg=90.0))
    mu = math.sqrt(1.0 - (_fn_sat(state) / f[0]) ** 2)
    assert along.doppler_hz[0] == pytest.approx(2.0 * mu * v * f[0] / C_LIGHT, rel=1e-9)
    assert across.doppler_hz[0] == pytest.approx(0.0, abs=1e-9)


def test_short_dipole_pattern_is_broadside_to_the_nadir_and_null_along_the_axis():
    assert ov.short_dipole_two_way_db(0.0, 0.0, 0.0) == pytest.approx(0.0, abs=1e-9)
    assert ov.short_dipole_two_way_db(90.0, 90.0, 0.0) == pytest.approx(0.0, abs=1e-9)
    assert ov.short_dipole_two_way_db(90.0, 0.0, 0.0) == pytest.approx(-40.0)
    state, plat = _state(), _platform()
    wall = ov.BubbleWall(distance_m=80e3, azimuth_deg=60.0)
    a = ov.off_vertical_echoes(state, plat, FREQ, structure=wall)
    b = ov.off_vertical_echoes(state, plat, FREQ, structure=wall, dipole_azimuth_deg=0.0)
    expect = ov.short_dipole_two_way_db(90.0, 60.0, 0.0)
    assert np.allclose(b.amplitude_db - a.amplitude_db, expect)
    r = ov.off_vertical_echoes(state, plat, FREQ, structure=ov.BubbleWall(distance_m=80e3, azimuth_deg=60.0,
                                                                          roughness_loss_db=12.0))
    assert np.allclose(a.amplitude_db - r.amplitude_db, 12.0)


def test_merge_adds_rows_and_keeps_the_vertical_trace():
    state, plat = _state(), _platform()
    base = _vertical(state, plat)
    wall = ov.off_vertical_echoes(state, plat, FREQ, structure=ov.BubbleWall(distance_m=80e3))
    m = ov.merge_off_vertical(base, wall)
    n0 = base.freq_hz.size
    assert m.freq_hz.size == n0 + wall.freq_hz.size
    assert np.array_equal(np.asarray(m.group_delay_s)[:n0], base.group_delay_s, equal_nan=True)
    assert np.all(np.isnan(m.aoa_deg[:n0])) and np.allclose(m.aoa_deg[n0:], 90.0)
    assert all(ov.is_offvertical_flag(x) for x in m.flags[n0:])


def test_merge_with_a_tilted_layer_replaces_the_vertical_rows():
    state, plat = _state(), _platform()
    base = _vertical(state, plat)
    tl = ov.off_vertical_echoes(state, plat, FREQ, structure=ov.TiltedLayer(tilt_deg=10.0))
    m = ov.merge_off_vertical(base, tl, replace_vertical=True)
    assert m.freq_hz.size == tl.freq_hz.size
    assert np.allclose(m.group_delay_s, tl.group_delay_s)


def test_no_echo_set_when_nothing_reflects():
    state, plat = _state(), _platform()
    e = ov.off_vertical_echoes(state, plat, np.array([0.5e6, 0.8e6]), structure=ov.BubbleWall(distance_m=50e3))
    assert e.freq_hz.size == 0 and e.group_delay_s.size == 0


def test_the_injector_keep_function_drops_wall_rows_and_changes_nothing_else():
    import numpy as np

    from tss.l1_propagation import offvertical as ov

    e = ov.EchoSet(freq_hz=np.array([1e6, 2e6, 3e6]), mode=np.array(["O"] * 3, dtype=object),
                   group_delay_s=np.array([1e-3, 2e-3, 3e-3]), amplitude_db=np.zeros(3), absorption_db=np.zeros(3),
                   flags=np.array(["clutter:offvertical:wall"] * 3, dtype=object))
    cut = ov.subset_echoes(e, np.array([True, False, True]))
    assert list(cut.freq_hz) == [1e6, 3e6] and list(cut.group_delay_s) == [1e-3, 3e-3] and cut.doppler_hz is None
