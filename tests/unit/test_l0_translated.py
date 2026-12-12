"""``l0/translated``: any L0 tier displaced in height, the moving truth of route two (WP5 P6.1)."""

from __future__ import annotations

import numpy as np
import pytest

from tss.constants import R_EARTH_M, plasma_frequency
from tss.interfaces import IonosphereState
from tss.registry import build

EPOCH = "2026-01-01T12:00:00Z"
LATER = "2026-01-01T12:04:00Z"          # 240 s after EPOCH
ALT = np.arange(1.0e5, 1.0e6, 2.0e3)


def _fields(state: IonosphereState):
    return {name: getattr(state, name) for name in ("alt_m", "ne", "nu", "te", "b_field_t")}


def _same(a: IonosphereState, b: IonosphereState) -> None:
    for name, x in _fields(a).items():
        y = getattr(b, name)
        assert (x is None) == (y is None), name
        if x is not None:
            np.testing.assert_array_equal(x, y, err_msg=name)


class Sloped:
    """An inner tier whose peak rises with latitude and longitude, to show where it was asked."""

    name, layer = "sloped", "l0"

    def state_at(self, lat_deg, lon_deg, epoch, alt_m):
        alt = np.array(alt_m, dtype=float)
        peak = 3.0e5 + 1.0e4 * lat_deg + 2.0e3 * lon_deg
        return IonosphereState(alt_m=alt, ne=np.exp(-(((alt - peak) / 8.0e4) ** 2)) * 1.0e12, lat_deg=lat_deg,
                               lon_deg=lon_deg, epoch=epoch, source="sloped")

    def describe(self):
        return {"layer": "l0", "name": self.name}


def test_no_displacement_gives_the_inner_state_bit_for_bit():
    inner = build("l0", "chapman")
    for kwargs in ({}, {"tilt_deg": 3.0, "ref_lat_deg": 40.0, "ref_lon_deg": 10.0},
                   {"vertical_mps": 20.0, "ref_epoch": EPOCH}):
        got = build("l0", "translated", inner=inner, **kwargs).state_at(40.0, 10.0, EPOCH, ALT)
        want = inner.state_at(40.0, 10.0, EPOCH, ALT)
        _same(got, want)
        assert got.source == want.source and dict(got.extra) == dict(want.extra)


def test_a_rigid_shift_moves_the_plasma_and_leaves_the_field_where_it_is():
    inner = build("l0", "chapman")
    got = build("l0", "translated", inner=inner, offset_m=6.0e3).state_at(40.0, 10.0, EPOCH, ALT)
    base = inner.state_at(40.0, 10.0, EPOCH, ALT)
    moved = inner.state_at(40.0, 10.0, EPOCH, ALT - 6.0e3)
    np.testing.assert_array_equal(got.alt_m, ALT)
    np.testing.assert_allclose(got.ne, moved.ne, rtol=1e-12)
    np.testing.assert_allclose(got.nu, moved.nu, rtol=1e-12)
    np.testing.assert_array_equal(got.b_field_t, base.b_field_t)
    # three 2 km grid steps: the profile is the same array, three places up
    np.testing.assert_allclose(got.ne[3:], base.ne[:-3], rtol=1e-12)
    assert got.extra["displacement_m"] == 6.0e3
    assert got.extra["hmf2_km"] == pytest.approx(base.extra["hmf2_km"] + 6.0)
    assert "translated" in got.source


def test_the_displacement_is_offset_plus_ramp_plus_vertical_motion():
    tier = build("l0", "translated", offset_m=500.0, tilt_deg=2.0, tilt_azimuth_deg=0.0, ref_lat_deg=10.0,
                 ref_lon_deg=20.0, vertical_mps=-25.0, ref_epoch=EPOCH)
    north = np.radians(0.5) * R_EARTH_M
    want = 500.0 + north * np.tan(np.radians(2.0)) - 25.0 * 240.0
    assert tier.displacement_m(10.5, 20.0, LATER) == pytest.approx(want, rel=1e-12)
    # nothing along the other axis for a ramp that rises to the north
    assert tier.displacement_m(10.0, 21.0, EPOCH) == pytest.approx(500.0, abs=1e-9)
    east = build("l0", "translated", tilt_deg=1.0, tilt_azimuth_deg=90.0, ref_lat_deg=60.0, ref_lon_deg=179.5)
    want = np.radians(1.0) * R_EARTH_M * np.cos(np.radians(60.0)) * np.tan(np.radians(1.0))
    assert east.displacement_m(60.0, -179.5, EPOCH) == pytest.approx(want, rel=1e-9)     # across the date line


def test_thickening_stretches_the_layer_about_its_peak():
    inner = build("l0", "chapman")
    got = build("l0", "translated", inner=inner, thickness_factor=1.1).state_at(0.0, 0.0, EPOCH, ALT)
    hm = inner.hmf2_m
    want = inner.state_at(0.0, 0.0, EPOCH, hm + (ALT - hm) / 1.1)
    np.testing.assert_allclose(got.ne, want.ne, rtol=1e-6)
    assert got.ne.max() == pytest.approx(inner.state_at(0.0, 0.0, EPOCH, ALT).ne.max(), rel=2e-3)


def test_the_pattern_can_be_carried_horizontally():
    tier = build("l0", "translated", inner=Sloped(), drift_north_mps=100.0, drift_east_mps=-50.0, ref_epoch=EPOCH)
    got = tier.state_at(30.0, 40.0, LATER, ALT)
    lat_back = 30.0 - np.degrees(100.0 * 240.0 / R_EARTH_M)
    lon_back = 40.0 + np.degrees(50.0 * 240.0 / (R_EARTH_M * np.cos(np.radians(30.0))))
    np.testing.assert_allclose(got.ne, Sloped().state_at(lat_back, lon_back, LATER, ALT).ne, rtol=1e-12)
    assert (got.lat_deg, got.lon_deg, got.epoch) == (30.0, 40.0, LATER)


@pytest.mark.parametrize("kwargs", [{"vertical_mps": 10.0}, {"drift_east_mps": 10.0}, {"tilt_deg": 1.0},
                                    {"thickness_factor": 0.0}])
def test_a_setting_that_needs_a_reference_or_makes_no_layer_is_refused(kwargs):
    with pytest.raises(ValueError):
        build("l0", "translated", **kwargs)


def test_the_manifest_records_the_motion_and_the_inner_tier():
    record = build("l0", "translated", offset_m=2.0e3).describe()
    assert record["offset_m"] == 2.0e3 and record["inner"]["name"] == "chapman"


def test_a_retrieved_level_moves_by_the_displacement():
    """Noise-free, true starting value: the retrieved heights follow a 2 km shift to the retrieval's own error."""
    from tss.l4_retrieval.error_budget import height_at_plasma_frequency_m
    from tss.studies import base_config
    from tss.studies import wp4_campaign as w
    from tss.studies import wp6_uncertainty as wu

    config = base_config([])

    def retrieve(l0):
        case = wu.chapman_case("mid_day_min", config, "leo_500km_single", l0=l0)
        case["f0_hz"] = case["f0_true_hz"]
        _, _, profile = wu.production_objects(case, 300.0)
        return profile

    inner = w._l0_for("mid_day_min")
    a, b = retrieve(inner), retrieve(build("l0", "translated", inner=inner, offset_m=2.0e3))
    fa, fb = plasma_frequency(a.ne), plasma_frequency(b.ne)
    f = np.linspace(max(fa.min(), fb.min()) * 1.001, min(np.sort(fa)[-4], np.sort(fb)[-4]), 25)
    za, _ = height_at_plasma_frequency_m(a, f)
    zb, _ = height_at_plasma_frequency_m(b, f)
    moved = (zb - za)[np.isfinite(zb - za)]
    assert moved.size >= 20
    assert np.median(np.abs(moved - 2.0e3)) < 100.0
