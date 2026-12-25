"""The ray-traced L1 tier reads PHaRLAP ray files, and refuses rather than falls back.

No test here needs MATLAB.  A ray file is written by the test in the format of
``matlab/tss/tss_raytrace_vertical.m``, and the checked-in fixture under
``tests/fixtures/bridge/`` is a real PHaRLAP run (see its README).
"""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pytest

from tss.constants import C_LIGHT
from tss.interfaces import IonosphereState, PlatformState
from tss.l1_propagation.raytrace import (
    RAY_COLUMNS,
    RaySetMissing,
    RaytracePropagation,
)
from tss.registry import build

FIXTURES = Path(__file__).resolve().parents[1] / "fixtures" / "bridge"


def _state(with_field: bool = True, with_nu: bool = True) -> IonosphereState:
    alt = np.arange(90e3, 700e3 + 1, 5e3)
    ne = 1e12 * np.exp(-0.5 * ((alt - 300e3) / 100e3) ** 2) + 1e9
    b = np.tile(np.array([[2.0e-5], [3.0e-7], [3.5e-5]]), (1, alt.size)) if with_field else None
    return IonosphereState(
        alt_m=alt, ne=ne, nu=np.full(alt.size, 1e3) if with_nu else None, b_field_t=b,
        lat_deg=45.0, lon_deg=0.0, epoch="2026-03-21T12:00:00Z", source="test",
    )


PLATFORM = PlatformState(alt_m=500e3, lat_deg=45.0, lon_deg=0.0)
FREQS = np.array([2.0e6, 4.0e6, 8.0e6])


def _write_rays(path: Path, tag: str, rows: list[list[float]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as fh:
        fh.write(",".join(RAY_COLUMNS) + "\n")
        for r in rows:
            fh.write(",".join("NaN" if not np.isfinite(v) else repr(float(v)) for v in r) + "\n")
    path.with_suffix(".json").write_text(
        json.dumps({"tag": tag, "pharlap_version": "test", "commit": "none", "tol": [1e-8, 0.01, 5.0], "grid_step_km": 5.0}),
        encoding="utf-8",
    )


def _row(mode: float, f_hz: float, status: int, refl_km=np.nan, group_km=np.nan, absorb=np.nan) -> list[float]:
    return [mode, f_hz / 1e6, status, 1.0, refl_km, group_km, absorb, 1.0e3, 0.0, 1.0e3, 0.0, 1400.0, 0.5, 1.0]


def _rows_for(freqs) -> list[list[float]]:
    rows = []
    for mode in (1.0, -1.0):
        rows.append(_row(mode, freqs[0], 1))                                    # evanescent
        rows.append(_row(mode, freqs[1], 0, refl_km=250.0, group_km=620.0, absorb=1.5))
        rows.append(_row(mode, freqs[2], 2))                                    # penetrating
    return rows


def test_a_whistler_branch_row_is_flagged_and_has_no_echo(tmp_path):
    tier = RaytracePropagation(bridge_dir=tmp_path)
    req = tier.build_request(_state(), PLATFORM, FREQS)
    rows = _rows_for(FREQS)
    rows[0] = _row(1.0, FREQS[0], 4)
    _write_rays(tier.rays_path(req), req.tag, rows)
    echoes = tier.echoes(_state(), PLATFORM, FREQS, np.random.default_rng(0))
    assert echoes.flags[0] == "whistler_branch" and np.isnan(echoes.group_delay_s[0])


def test_the_tag_names_the_inputs_and_nothing_else(tmp_path):
    tier = RaytracePropagation(bridge_dir=tmp_path)
    a = tier.build_request(_state(), PLATFORM, FREQS)
    assert a.tag == tier.build_request(_state(), PLATFORM, FREQS).tag
    assert len(a.tag) == 8
    assert a.tag != tier.build_request(_state(), PLATFORM, FREQS[::-1]).tag
    assert a.tag != tier.build_request(_state(), PlatformState(alt_m=900e3, lat_deg=45.0, lon_deg=0.0), FREQS).tag
    assert a.tag != tier.build_request(_state(with_field=False), PLATFORM, FREQS).tag
    assert a.tag != RaytracePropagation(bridge_dir=tmp_path, grid_step_km=2.0).build_request(_state(), PLATFORM, FREQS).tag
    assert a.tag != RaytracePropagation(bridge_dir=tmp_path, modes=("O",)).build_request(_state(), PLATFORM, FREQS).tag
    changed = _state()
    changed.ne[10] *= 1.001
    assert a.tag != tier.build_request(changed, PLATFORM, FREQS).tag


def test_the_request_carries_the_profile_the_field_and_the_frequencies(tmp_path):
    tier = RaytracePropagation(bridge_dir=tmp_path)
    req = tier.build_request(_state(), PLATFORM, FREQS)
    path = tier.write_request(req)
    loaded = json.loads(path.read_text())
    assert loaded["freq_mhz"] == [2.0, 4.0, 8.0]
    assert loaded["platform_alt_km"] == 500.0
    assert loaded["has_field"] and loaded["has_nu"]
    assert loaded["tag"] == req.tag
    lines = (tmp_path / "python" / req.profile_name).read_text().splitlines()
    assert lines[0] == "alt_km,ne_m3,nu_s,bn_t,be_t,bd_t"
    assert len(lines) == 1 + _state().alt_m.size
    first = [float(v) for v in lines[1].split(",")]
    assert first[0] == 90.0 and first[3] == pytest.approx(2.0e-5) and first[5] == pytest.approx(3.5e-5)


def test_a_missing_ray_file_raises_and_names_the_command_and_does_not_fall_back(tmp_path):
    tier = RaytracePropagation(bridge_dir=tmp_path)
    with pytest.raises(RaySetMissing) as err:
        tier.echoes(_state(), PLATFORM, FREQS, np.random.default_rng(0))
    text = str(err.value)
    assert "tss_raytrace_vertical" in text and "raytrace_v2_rays_" in text and "analytic" in text
    assert list((tmp_path / "python").glob("raytrace_v2_request_*.json")), "the request should have been written"
    assert isinstance(err.value, FileNotFoundError)


def test_a_missing_ray_file_writes_nothing_when_asked_not_to(tmp_path):
    tier = RaytracePropagation(bridge_dir=tmp_path, write_request_on_miss=False)
    with pytest.raises(RaySetMissing):
        tier.echoes(_state(), PLATFORM, FREQS, np.random.default_rng(0))
    assert not (tmp_path / "python").exists()


def test_a_ray_file_becomes_an_echo_set(tmp_path):
    tier = RaytracePropagation(bridge_dir=tmp_path)
    req = tier.build_request(_state(), PLATFORM, FREQS)
    _write_rays(tier.rays_path(req), req.tag, _rows_for(FREQS))
    echoes = tier.echoes(_state(), PLATFORM, FREQS, np.random.default_rng(0))

    assert list(echoes.mode) == ["O"] * 3 + ["X"] * 3
    assert np.allclose(echoes.freq_hz, np.tile(FREQS, 2))
    assert list(echoes.flags) == ["evanescent", "", "penetrating"] * 2
    assert np.isnan(echoes.group_delay_s[[0, 2, 3, 5]]).all()
    assert echoes.group_delay_s[1] == pytest.approx(620e3 / C_LIGHT)
    assert echoes.reflection_alt_m[1] == pytest.approx(250e3)
    assert echoes.absorption_db[1] == 1.5 and np.isnan(echoes.absorption_db[0])
    assert np.isfinite(echoes.amplitude_db[1]) and echoes.amplitude_db[1] < 0.0
    assert np.isnan(echoes.doppler_hz).all() and echoes.aoa_deg is None
    assert tier.last_tag == req.tag and tier.last_provenance["pharlap_version"] == "test"
    assert tier.last_rays["north_refl_m"][1] == 1.0e3
    assert tier.describe()["last_tag"] == req.tag
    json.dumps(dict(tier.describe()))


def test_the_amplitude_is_the_analytic_tiers_function_of_the_traced_range(tmp_path):
    from tss.l1_propagation.analytic import two_way_gain_db

    tier = RaytracePropagation(bridge_dir=tmp_path)
    req = tier.build_request(_state(), PLATFORM, FREQS)
    _write_rays(tier.rays_path(req), req.tag, _rows_for(FREQS))
    echoes = tier.echoes(_state(), PLATFORM, FREQS, np.random.default_rng(0))
    assert echoes.amplitude_db[1] == pytest.approx(two_way_gain_db(4.0e6, 310e3, 1.5))


def test_no_field_means_no_x_rows_and_the_flag_says_why(tmp_path):
    tier = RaytracePropagation(bridge_dir=tmp_path)
    state = _state(with_field=False)
    req = tier.build_request(state, PLATFORM, FREQS)
    rows = []
    for mode in (1.0, -1.0):
        for f in FREQS:
            rows.append(_row(mode, f, 0 if mode > 0 else 3, refl_km=250.0, group_km=620.0))
    _write_rays(tier.rays_path(req), req.tag, rows)
    echoes = tier.echoes(state, PLATFORM, FREQS, np.random.default_rng(0))
    assert list(echoes.flags[3:]) == ["x_mode_no_field"] * 3
    assert np.isfinite(echoes.group_delay_s[:3]).all()


def test_without_a_collision_frequency_the_absorption_and_amplitude_are_nan(tmp_path):
    tier = RaytracePropagation(bridge_dir=tmp_path)
    state = _state(with_nu=False)
    req = tier.build_request(state, PLATFORM, FREQS)
    assert req.request["has_nu"] is False
    _write_rays(tier.rays_path(req), req.tag, _rows_for(FREQS))
    echoes = tier.echoes(state, PLATFORM, FREQS, np.random.default_rng(0))
    assert np.isfinite(echoes.group_delay_s[1])
    assert np.isnan(echoes.absorption_db).all() and np.isnan(echoes.amplitude_db).all()


def test_a_ray_file_made_for_other_frequencies_is_refused(tmp_path):
    tier = RaytracePropagation(bridge_dir=tmp_path)
    req = tier.build_request(_state(), PLATFORM, FREQS)
    _write_rays(tier.rays_path(req), req.tag, _rows_for(FREQS * 1.1))
    with pytest.raises(ValueError, match="made for other inputs"):
        tier.echoes(_state(), PLATFORM, FREQS, np.random.default_rng(0))


def test_a_ray_file_with_the_wrong_row_count_or_columns_is_refused(tmp_path):
    tier = RaytracePropagation(bridge_dir=tmp_path)
    req = tier.build_request(_state(), PLATFORM, FREQS)
    _write_rays(tier.rays_path(req), req.tag, _rows_for(FREQS)[:-1])
    with pytest.raises(ValueError, match="rows"):
        tier.echoes(_state(), PLATFORM, FREQS, np.random.default_rng(0))
    bad = tier.rays_path(req)
    bad.write_text("a,b\n1,2\n", encoding="utf-8")
    with pytest.raises(ValueError, match="columns"):
        tier.echoes(_state(), PLATFORM, FREQS, np.random.default_rng(0))


def test_a_sidecar_for_another_tag_is_refused_and_a_missing_one_warns(tmp_path):
    tier = RaytracePropagation(bridge_dir=tmp_path)
    req = tier.build_request(_state(), PLATFORM, FREQS)
    path = tier.rays_path(req)
    _write_rays(path, "deadbeef", _rows_for(FREQS))
    with pytest.raises(ValueError, match="deadbeef"):
        tier.echoes(_state(), PLATFORM, FREQS, np.random.default_rng(0))
    path.with_suffix(".json").unlink()
    with pytest.warns(UserWarning, match="sidecar"):
        tier.echoes(_state(), PLATFORM, FREQS, np.random.default_rng(0))


def test_the_fan_is_not_implemented_and_says_so(tmp_path):
    tier = RaytracePropagation(bridge_dir=tmp_path, fan_half_angle_deg=5.0)
    with pytest.raises(NotImplementedError, match="WP2"):
        tier.build_request(_state(), PLATFORM, FREQS)


def test_it_is_registered_and_does_not_mutate_its_inputs(tmp_path):
    tier = build("l1", "raytrace", bridge_dir=tmp_path)
    state = _state()
    before = (state.alt_m.copy(), state.ne.copy(), state.b_field_t.copy())
    req = tier.build_request(state, PLATFORM, FREQS)
    _write_rays(tier.rays_path(req), req.tag, _rows_for(FREQS))
    tier.echoes(state, PLATFORM, FREQS, np.random.default_rng(0))
    assert all(np.array_equal(a, b) for a, b in zip(before, (state.alt_m, state.ne, state.b_field_t), strict=True))


def test_the_fallback_tolerances_are_in_the_request_and_change_the_tag(tmp_path):
    a = RaytracePropagation(bridge_dir=tmp_path)
    b = RaytracePropagation(bridge_dir=tmp_path, tolerance_fallback=())
    ra, rb = a.build_request(_state(), PLATFORM, FREQS), b.build_request(_state(), PLATFORM, FREQS)
    assert ra.request["tol_fallback"] == [[1e-9, 0.001, 1.0], [1e-8, 0.01, 5.0]]
    assert rb.request["tol_fallback"] == []
    assert ra.tag != rb.tag
    with pytest.raises(ValueError, match="fallback"):
        RaytracePropagation(bridge_dir=tmp_path, tolerance_fallback=((1e-9, 0.001),))


def test_tol_step_is_read_back(tmp_path):
    tier = RaytracePropagation(bridge_dir=tmp_path)
    req = tier.build_request(_state(), PLATFORM, FREQS)
    rows = _rows_for(FREQS)
    rows[1][-1] = 2.0
    _write_rays(tier.rays_path(req), req.tag, rows)
    tier.echoes(_state(), PLATFORM, FREQS, np.random.default_rng(0))
    assert list(tier.last_rays["tol_step"][:3]) == [1.0, 2.0, 1.0]
