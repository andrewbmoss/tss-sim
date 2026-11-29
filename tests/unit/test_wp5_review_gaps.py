"""WP5 independent test review (2026-11-29): tests for changed lines that no other test ran.

A coverage run of the suite at master 16d2572, restricted to the lines WP5 added
or changed (``git diff b3b5d7e~1..master``), listed the statements below as never
executed.  Each test here runs one of them and checks the result against a
value that does not come from the code under test: a closed-form path in free
space, the plate model's own entry, or the documented behaviour.  Most are the
refusal and masking branches (contract rule 3: a facet the wave cannot reach is
a masked row, not an error), so the tests are short.
"""

from __future__ import annotations

import math
import types

import numpy as np
import pytest

from tss import sweep_law
from tss.interfaces import EchoSet, PlatformState, ReceivedSequence, ReceivedSignal
from tss.l1_propagation import plate_echo as pe
from tss.l1_propagation import sheet_echo as se
from tss.l1_propagation.sphere import SphericalMedium, bouguer_paths, ray_paths
from tss.l2_instrument.baseline import BaselineInstrument, RealizationWindow
from tss.l3_signal.drift import (
    DriftProcessing,
    OnboardPrior,
    onboard_prior_from_ionogram,
    range_gate_from_ionogram,
)
from tss.l3_signal.novel import drift_crb as crb
from tss.l3_signal.novel import route_one_joint as rj
from tss.pipeline import Pipeline
from tss.registry import build

PROF = pe.ExponentialTopside()


# ---------------------------------------------------------------------------
# plate_echo.echo_track and point_paths in free space, and their refusals
# ---------------------------------------------------------------------------


def test_echo_track_in_free_space_follows_the_platforms_own_depth():
    """The free-space branch with a nonzero ``extra_depth_m`` (the orbit's 2-D plate in free space)."""
    plate = pe.Plate(x_m=1.0e3, depth_m=500e3, drift_mps=25.0, drift_x_mps=3.0)
    t = np.array([-0.5, 0.0, 0.7])
    along = 7600.0 * t
    extra = np.array([-80.0, 0.0, 120.0])
    got = pe.echo_track(t, 5.0e6, plate, None, along_m=along, extra_depth_m=extra)
    want = np.hypot(along - plate.x_m - plate.drift_x_mps * t, plate.depth_m - plate.drift_mps * t - extra)
    assert got.group_path_m == pytest.approx(want, rel=1e-12)
    assert np.array_equal(got.phase_path_m, got.group_path_m)
    # A platform 100 m higher sees what a plate 100 m deeper shows a platform that has not moved.
    higher = pe.echo_track(np.array([0.0]), 5.0e6, plate, None, extra_depth_m=np.array([-100.0]))
    deeper = pe.echo_track(np.array([0.0]), 5.0e6, pe.Plate(x_m=1.0e3, depth_m=500.1e3, drift_mps=25.0,
                                                          drift_x_mps=3.0), None)
    assert higher.field[0] == pytest.approx(deeper.field[0], rel=1e-9)
    assert higher.group_path_m[0] == pytest.approx(deeper.group_path_m[0], rel=1e-12)


def test_echo_track_refuses_a_track_that_does_not_match_the_times():
    plate = pe.Plate(depth_m=500e3)
    with pytest.raises(ValueError, match="must match"):
        pe.echo_track(np.zeros(3), 5.0e6, plate, None, along_m=np.zeros(2))
    with pytest.raises(ValueError, match="must match"):
        pe.echo_track(np.zeros(3), 5.0e6, plate, None, extra_depth_m=np.zeros(4))


def test_echo_track_and_point_paths_refuse_a_plate_at_the_reflection_level():
    deep = pe.Plate(depth_m=400e3)  # f_N = 11 MHz there; 1.6 MHz does not reach it
    with pytest.raises(ValueError, match="reflection level"):
        pe.echo_track(np.array([0.0]), 1.6e6, deep, PROF)
    with pytest.raises(ValueError, match="reflection level"):
        pe.point_paths(np.array([0.0]), 1.6e6, deep, PROF, np.array([0.0, 100.0]))


def test_point_paths_in_free_space_are_the_straight_distances():
    plate = pe.Plate(x_m=500.0, depth_m=500e3, drift_mps=25.0, drift_x_mps=2.0)
    t = np.array([-1.0, 0.0, 1.5])
    s = np.array([-3e3, 0.0, 1.0e3, 6.0e3])  # points beyond the plate's ends are allowed
    phase, group = pe.point_paths(t, 5.0e6, plate, None, s)
    assert phase.shape == group.shape == (3, 4)
    xi, di = pe._point_coordinates(plate, s)
    for j, tj in enumerate(t):
        want = np.hypot(7600.0 * tj - xi - plate.drift_x_mps * tj, di - plate.drift_mps * tj)
        assert phase[j] == pytest.approx(want, rel=1e-12)
    assert np.array_equal(phase, group)
    assert phase is not group
    # The point at the plate's centre is the ray echo_track follows.
    centre, _ = pe.point_paths(t, 5.0e6, plate, None, np.array([0.0]))
    assert centre[:, 0] == pytest.approx(pe.echo_track(t, 5.0e6, plate, None).group_path_m, rel=1e-12)


def test_point_paths_in_plasma_agree_with_the_centre_ray_of_echo_track():
    plate = pe.Plate(depth_m=PROF.depth_for_mu(5.0e6, 0.5), drift_mps=25.0)
    t = np.array([-0.5, 0.0, 0.5])
    phase, group = pe.point_paths(t, 5.0e6, plate, PROF, np.array([0.0]))
    ref = pe.echo_track(t, 5.0e6, plate, PROF)
    assert phase[:, 0] == pytest.approx(ref.phase_path_m, rel=1e-9)
    assert group[:, 0] == pytest.approx(ref.group_path_m, rel=1e-9)
    assert np.all(phase < group)


def test_a_sheet_at_the_reflection_level_is_refused():
    sheet = se.FieldAlignedSheet(width_m=1.3e3, length_m=30e3)
    # The platform is where the wave propagates (index squared 0.06), but the sheet's far points,
    # 5 km deeper, are past index squared 0.05.
    height = PROF.depth_for_mu(5.0e6, 0.245)
    with pytest.raises(ValueError, match="reflection level"):
        se.echo_track(np.array([0.0, 0.1]), 5.0e6, sheet, PROF, height_m=height, heading_rad=0.0)
    # One well inside the plasma is fine.
    ok = se.echo_track(np.array([0.0, 0.1]), 5.0e6, sheet, PROF, height_m=PROF.depth_for_mu(5.0e6, 0.5),
                       heading_rad=0.0)
    assert np.all(np.isfinite(ok.group_path_m)) and np.all(ok.phase_path_m < ok.group_path_m)


# ---------------------------------------------------------------------------
# sphere
# ---------------------------------------------------------------------------


def test_free_space_medium_has_unit_index_at_every_height():
    m = SphericalMedium(None, 300e3)
    assert np.array_equal(m.mu_squared(5.0e6, np.array([0.0, 1e3, -50e3])), np.ones(3))
    assert m.shifted(10.0).rise_m == 10.0


def test_a_ray_that_meets_the_reflection_level_is_refused():
    medium = SphericalMedium(PROF, 0.0)  # depth is counted from the frame radius
    r0 = RE_M + 600e3
    p = np.array([0.0, 0.0, 0.0])
    x = np.array([[10e3, 0.0, -400e3]])
    with pytest.raises(ValueError, match="reflection"):
        ray_paths(p, x, 1.6e6, medium, r0)
    with pytest.raises(ValueError, match="reflection"):
        bouguer_paths(r0, r0 - 400e3, 1e-3, 1.6e6, lambda f, r: PROF.mu_squared(f, r0 - r))


def test_bouguer_paths_of_a_vertical_ray_are_the_depth():
    r0 = RE_M + 600e3
    phase, group = bouguer_paths(r0, r0 - 100e3, 0.0, 5.0e6, lambda f, r: np.ones_like(r))
    assert phase == pytest.approx(100e3, rel=1e-9)
    assert group == pytest.approx(100e3, rel=1e-9)


RE_M = 6371.2e3


# ---------------------------------------------------------------------------
# sweep_law and the pipeline
# ---------------------------------------------------------------------------


def test_drift_mode_refuses_what_it_cannot_sweep():
    with pytest.raises(ValueError, match="positive"):
        sweep_law.drift_mode(5.0e6, bandwidth_hz=0.0)
    with pytest.raises(ValueError, match="positive"):
        sweep_law.drift_mode(5.0e6, repetition_hz=-1.0)
    with pytest.raises(ValueError, match="above 0 Hz"):
        sweep_law.drift_mode(50e3)  # the 150 kHz sub-band would reach below 0 Hz


def test_drift_mode_times_start_at_t0_and_step_by_the_repetition_period():
    t = sweep_law.drift_mode_times(4, repetition_hz=20.0, t0_s=1.0)
    assert t == pytest.approx([1.0, 1.05, 1.10, 1.15])


def test_run_sequence_needs_one_platform_state_per_sweep():
    tiers = {"l0": build("l0", "chapman"), "l1": build("l1", "facet"), "l2": BaselineInstrument()}
    with pytest.raises(ValueError, match="one platform state per sweep"):
        Pipeline(tiers, seed=1).run_sequence(
            "x", sweep=sweep_law.drift_mode(5.0e6), t_s=np.arange(3) / 45.0,
            platforms=[PlatformState(alt_m=600e3, lat_deg=0.0, lon_deg=0.0)] * 2,
            alt_m=np.linspace(100e3, 600e3, 11), epoch="2026-01-01T12:00:00Z")


# ---------------------------------------------------------------------------
# L2 sequence helpers
# ---------------------------------------------------------------------------


def _echo_set(n=1):
    return EchoSet(freq_hz=np.full(n, 5.0e6), mode=np.array(["O"] * n, dtype=object),
                   group_delay_s=np.full(n, 3.0e-3), amplitude_db=np.full(n, -100.0),
                   absorption_db=np.zeros(n), doppler_hz=np.zeros(n),
                   flags=np.array(["facet:f1"] * n, dtype=object))


def test_receive_sequence_needs_one_echo_set_per_sweep():
    with pytest.raises(ValueError, match="one echo set per sweep"):
        BaselineInstrument().receive_sequence([_echo_set()], sweep_law.drift_mode(5.0e6),
                                              np.arange(2) / 45.0, np.random.default_rng(1))


def test_no_fading_model_means_no_gains_and_an_empty_dict_leaves_the_echo_set_alone():
    inst = BaselineInstrument()
    assert inst.fading_gains([_echo_set()], np.array([0.0]), np.random.default_rng(1)) == {}
    e = _echo_set()
    assert BaselineInstrument._apply_gains(e, {}, 0) is e
    assert BaselineInstrument._apply_gains(_replace_flags(e, None), {"f1": None}, 0).flags is None


def _replace_flags(e, flags):
    import dataclasses

    return dataclasses.replace(e, flags=flags)


def test_a_realization_window_cuts_each_phase_series_to_its_sweep():
    n_all = 100
    base = types.SimpleNamespace(
        fs=1.0e5, imp=None, tx_phase=lambda tau=0.0: np.arange(n_all) + tau,
        ref_phase=lambda: np.arange(n_all) * 2.0,
        tx_amplitude=lambda tau=0.0: np.arange(n_all) * 3.0,
        residual_phase=lambda tau: np.arange(n_all) * 4.0,
    )
    w = RealizationWindow(base, 30, 20)
    assert w.tx_phase(0.5) == pytest.approx(np.arange(30, 50) + 0.5)
    assert w.ref_phase() == pytest.approx(np.arange(30, 50) * 2.0)
    assert w.tx_amplitude() == pytest.approx(np.arange(30, 50) * 3.0)
    assert w.residual_phase(1e-3) == pytest.approx(np.arange(30, 50) * 4.0)
    assert w.t0 == 0.0 and w.fs == 1.0e5


# ---------------------------------------------------------------------------
# the drift tier's inputs and refusals
# ---------------------------------------------------------------------------

FS = 200.0e3
SWEEP = sweep_law.drift_mode(5.0e6)
N_SAMPLES = int(SWEEP.sweep_period_s * FS)


def _noise_sequence(m=30, scale=1.0, seed=3):
    rng = np.random.default_rng(seed)
    recs = [ReceivedSignal(samples=scale * (rng.standard_normal((1, N_SAMPLES))
                                            + 1j * rng.standard_normal((1, N_SAMPLES))) / math.sqrt(2),
                           fs_hz=FS, sweep=SWEEP, flags={}, source="test") for _ in range(m)]
    return ReceivedSequence(records=recs, t_s=np.arange(m) / 45.0,
                            platforms=[PlatformState(alt_m=600e3, lat_deg=0.0, lon_deg=0.0)] * m)


def test_the_drift_tier_refuses_bad_settings_and_an_empty_sequence():
    with pytest.raises(ValueError, match="detector"):
        DriftProcessing(detector="peak")
    with pytest.raises(ValueError, match="window_sweeps"):
        DriftProcessing(window_sweeps=0)
    with pytest.raises(ValueError, match="empty sequence"):
        DriftProcessing().process_sequence(ReceivedSequence(records=[], t_s=np.array([]), platforms=[]))


@pytest.mark.parametrize("detector", ["windowed", "summed"])
def test_a_search_band_too_narrow_to_hold_three_range_bins_finds_nothing(detector):
    """``min_range_m`` close to ``max_range_m``: no cells, so no echoes and no error."""
    tier = DriftProcessing(prior=OnboardPrior.exponential(), detector=detector,
                           min_range_m=20e3, max_range_m=21e3)
    got = tier.process_sequence(_noise_sequence())
    assert list(got.echo_id) == [] and got.flags["detected"] == 0
    if detector == "windowed":
        assert got.flags["detection"]["n_cells"] == 0


def _ionogram(freq, vr, flags=None):
    return types.SimpleNamespace(freq_hz=np.asarray(freq, dtype=float),
                                 virtual_range_m=np.asarray(vr, dtype=float), flags=flags or {})


def test_the_onboard_prior_needs_a_trace_to_check_f_n_against():
    flags = {"tracker": {"priors": {"f_n_hz": 1.4e6, "f_n_method": "test"}}}
    platform = types.SimpleNamespace(alt_m=600e3)
    # A virtual range with the wrong shape, then one with no detection at all.
    for vr in (np.zeros((2, 1)), np.full((3, 1), np.nan)):
        prior, report = onboard_prior_from_ionogram(_ionogram([1e6, 2e6, 3e6], vr, flags), platform)
        assert prior is None and "no trace was detected" in report["reason"]
    ok_prior, ok = onboard_prior_from_ionogram(
        _ionogram([1.5e6, 2e6, 3e6], np.array([[1e5], [2e5], [3e5]]), flags), platform)
    assert ok["reason"] == "accepted" and ok_prior.source == "onboard"


def test_the_range_gate_reports_why_it_has_none():
    gate, rep = range_gate_from_ionogram(_ionogram([1e6, 2e6, 3e6], np.zeros((2, 1))), 2.5e6)
    assert gate is None and rep["reason"] == "no usable trace column"
    ion = _ionogram([1e6, 2e6, 3e6, 4e6], np.array([[500e3], [600e3], [700e3], [800e3]]))
    gate, rep = range_gate_from_ionogram(ion, 2.5e6, mode_index=5)  # no such column
    assert gate is None and "no trace column brackets" in rep["reason"]
    gate, rep = range_gate_from_ionogram(ion, 2.5e6, margin_m=10e3)
    assert gate == pytest.approx(650e3 + 10e3) and rep["columns_used"] == [0]


# ---------------------------------------------------------------------------
# the Cramer-Rao harness and the joint estimators
# ---------------------------------------------------------------------------


def test_the_bound_refuses_an_unknown_fading_shape():
    with pytest.raises(ValueError, match="fading_kind"):
        crb.fisher_route_one(np.arange(21) / 45.0, snr_db=10.0, width_s=1.0, f_hz=5e6, mu_sat=0.9,
                             p_prime_m=500e3, tau_c_s=0.5, fading_kind="lorentz")


KW = {"f_hz": 4.988e6, "group_path_m": 529.8e3, "mu_sat": 0.9537, "v_s_mps": 7600.0}
T = (np.arange(209) - 104) / 45.0


def _field(snr_db=25.0, seed=5):
    rng = np.random.default_rng(seed)
    y = 10 ** (snr_db / 20) * rj.joint_model(T, t0_s=0.0, drift_mps=25.0, width_s=0.9, **KW)
    return y + (rng.standard_normal(T.size) + 1j * rng.standard_normal(T.size)) / math.sqrt(2)


def test_the_fading_fit_refuses_too_short_or_non_finite_records():
    y = _field()
    assert not rj.estimate_route_one_joint_fading(T[:7], y[:7], noise_var=1.0, **KW).ok
    bad = y.copy()
    bad[10] = np.nan
    got = rj.estimate_route_one_joint_fading(T, bad, noise_var=1.0, **KW)
    assert not got.ok and got.reason == "too few finite samples"
    assert rj.estimate_route_one_joint_fading(T, y, noise_var=0.0, **KW).reason == "no noise variance"


def _fake_least_squares(success=True, jac=None):
    def fake(fun, x0, **kw):
        n = fun(np.asarray(x0)).size
        return types.SimpleNamespace(success=success, message="stub", x=np.asarray(x0, dtype=float),
                                     jac=np.zeros((n, 3)) if jac is None else jac(n))
    return fake


@pytest.mark.parametrize("success,jac,reason", [
    (False, None, "fit did not converge"),
    (True, None, "singular information matrix"),
    (True, lambda n: np.full((n, 3), np.nan), "covariance not positive"),
])
def test_the_deterministic_fit_says_why_it_gave_no_answer(monkeypatch, success, jac, reason):
    import scipy.optimize

    monkeypatch.setattr(scipy.optimize, "least_squares", _fake_least_squares(success, jac))
    got = rj.estimate_route_one_joint(T, _field(), t0_start_s=0.0, drift_start_mps=20.0, **KW)
    assert not got.ok and got.reason.startswith(reason)
    assert math.isnan(got.drift_mps)


def test_a_joint_fit_needs_a_finite_start():
    got = rj.estimate_route_one_joint(T, _field(), t0_start_s=math.nan, drift_start_mps=20.0, **KW)
    assert not got.ok and "no finite start" in got.reason


def test_the_fading_fit_reports_a_failed_search_and_an_indefinite_information_matrix(monkeypatch):
    import scipy.optimize

    y = _field()
    start = {"t0_start_s": 0.0, "drift_start_mps": 25.0}
    real_minimize = scipy.optimize.minimize
    # An indefinite Hessian: the fit stands, with no sigma and a reason that says so.
    monkeypatch.setattr(rj, "_hessian", lambda fun, q, steps: -np.eye(q.size))
    got = rj.estimate_route_one_joint_fading(T, y, noise_var=1.0, **start, **KW)
    assert got.ok and "not positive definite" in got.reason
    assert math.isnan(got.drift_sigma_mps) and math.isnan(got.nll_margin) and math.isfinite(got.drift_mps)
    monkeypatch.undo()
    # No local fit returns a finite likelihood.
    monkeypatch.setattr(scipy.optimize, "minimize",
                        lambda *a, **k: types.SimpleNamespace(fun=math.nan, x=np.zeros(5)))
    got = rj.estimate_route_one_joint_fading(T, y, noise_var=1.0, **start, **KW)
    assert not got.ok and "no local fit" in got.reason
    monkeypatch.setattr(scipy.optimize, "minimize", real_minimize)


# ---------------------------------------------------------------------------
# the facet tier: configuration, masked rows and the paths no other test took
# ---------------------------------------------------------------------------

from tss.interfaces import IonosphereState  # noqa: E402
from tss.l1_propagation.facet import FacetSpec, FacetTier, SheetSpec  # noqa: E402
from tss.platform.orbits import CircularOrbit, platform_state_at  # noqa: E402

F5 = 5.0e6
DEPTH = PROF.depth_for_mu(F5, 0.5)
STATE = build("l0", "chapman").state_at(0.0, 0.0, "2026-01-01T12:00:00Z", np.linspace(100e3, 600e3, 51))
PLAT = PlatformState(alt_m=600e3, lat_deg=0.0, lon_deg=0.0, t_s=0.0)
RNG = np.random.default_rng(0)


def test_a_facet_is_placed_by_its_index_at_a_frequency():
    spec = FacetSpec.from_mapping({"id": "m", "mu_facet": 0.5, "mu_at_hz": F5}, PROF, orbit=False)
    assert spec.plate.depth_m == pytest.approx(DEPTH)
    assert PROF.mu_squared(F5, spec.plate.depth_m) == pytest.approx(0.25)
    with pytest.raises(ValueError, match="only inside the exponential plasma"):
        FacetSpec.from_mapping({"mu_facet": 0.5, "mu_at_hz": F5}, None, orbit=False)
    with pytest.raises(ValueError, match="depth_m, or mu_facet"):
        FacetSpec.from_mapping({"id": "x"}, PROF, orbit=False)
    with pytest.raises(ValueError, match="lat_deg, lon_deg and alt_m"):
        FacetSpec.from_mapping({"id": "x", "depth_m": 1e5}, PROF, orbit=True)


@pytest.mark.parametrize("spelling", ["inf", "flat", "straight", "INF"])
def test_a_sheet_s_curvature_may_be_spelled_as_a_word(spelling):
    spec = SheetSpec.from_mapping({"height_m": 300e3, "curvature_radius_m": spelling}, orbit=False)
    assert spec.curvature == math.inf and spec.describe()["curvature_radius_m"] == math.inf


def test_a_sheet_refuses_what_it_cannot_place():
    with pytest.raises(ValueError, match="a number, inf or 'dipole'"):
        SheetSpec.from_mapping({"height_m": 300e3, "curvature_radius_m": "bent"}, orbit=False)
    with pytest.raises(ValueError, match="needs height_m"):
        SheetSpec.from_mapping({}, orbit=False)
    with pytest.raises(ValueError, match="give curvature_radius_m as a number"):
        SheetSpec.from_mapping({"height_m": 300e3, "curvature_radius_m": "dipole"}, orbit=False)
    with pytest.raises(ValueError, match="lat_deg, lon_deg and alt_m"):
        SheetSpec.from_mapping({"height_m": 300e3}, orbit=True)
    with pytest.raises(ValueError, match="halo is modelled around a plate"):
        SheetSpec.from_mapping({"height_m": 300e3, "halo": {"k": 3.0}}, orbit=False)


@pytest.mark.parametrize("kw,message", [
    ({"medium": "ice"}, "medium"),
    ({"profile": "gaussian"}, "profile"),
    ({"geometry": "polar"}, "geometry"),
    ({"plate_model": "4d"}, "plate_model"),
    ({"field_model": "wmm"}, "field_model"),
    ({"doppler_dt_s": 0.0}, "doppler_dt_s"),
    ({"geometry": "orbit"}, "ref_alt_m"),
    ({"profile": "l0"}, "ref_alt_m"),
    ({"facets": [{"id": "a", "depth_m": 1e5}, {"id": "a", "depth_m": 2e5}]}, "unique"),
    ({"facets": [{"id": "a", "kind": "disc"}]}, "facet kind"),
    ({"profile": "l0", "ref_alt_m": 600e3, "facets": [{"id": "s", "kind": "sheet", "height_m": 3e5}]},
     "straight-track sheet"),
    ({"geometry": "orbit", "ref_alt_m": 600e3, "plate_model": "2d",
      "facets": [{"id": "o", "lat_deg": 0.0, "lon_deg": 0.0, "alt_m": 3e5, "halo": {"k": 3.0}}]}, "3d"),
])
def test_the_facet_tier_refuses_a_configuration_it_cannot_run(kw, message):
    with pytest.raises(ValueError, match=message):
        FacetTier(**kw)


def _orbit_scene(f_hz=F5, plate_model="3d", **extra):
    orbit = CircularOrbit(600e3, 60.0, u0_deg=20.0)
    under = platform_state_at(orbit, 0.0)
    facet = {"id": "o", "lat_deg": under.lat_deg, "lon_deg": under.lon_deg, "alt_m": 600e3 - DEPTH,
             "length_m": 2.0e3, "drift_mps": 25.0, **extra}
    tier = build("l1", "facet", facets=[facet], geometry="orbit", ref_alt_m=600e3, plate_model=plate_model)
    return tier, under


def _exp_state():
    alt = np.linspace(50e3, 700e3, 131)
    return IonosphereState(alt_m=alt, ne=1.5e6**2 * np.exp((600e3 - alt) / 200e3) / 80.6163)


@pytest.mark.parametrize("plate_model", ["2d", "3d"])
def test_an_orbit_facet_is_masked_where_the_wave_cannot_reach_it(plate_model):
    tier, under = _orbit_scene(plate_model=plate_model)
    # 1.0 MHz is below the plasma frequency at the platform (1.5 MHz); 1.6 MHz reaches the platform
    # but not the facet, 300 km down, where f_N is far higher.
    for f in (1.0e6, 1.6e6):
        e = tier.echoes(_exp_state(), under, np.array([f]), np.random.default_rng(0))
        assert str(e.flags[0]).endswith(";beyond_reflection")
        assert np.isnan(e.group_delay_s[0]) and np.isnan(e.phase_delay_s[0]) and np.isnan(e.doppler_hz[0])
    ok = tier.echoes(_exp_state(), under, np.array([F5]), np.random.default_rng(0))
    assert np.isfinite(ok.group_delay_s[0]) and str(ok.flags[0]) == "facet:o"


@pytest.mark.parametrize("plate_model", ["2d", "3d"])
def test_an_orbit_facet_needs_the_platform_velocity(plate_model):
    tier, under = _orbit_scene(plate_model=plate_model)
    still = PlatformState(alt_m=under.alt_m, lat_deg=under.lat_deg, lon_deg=under.lon_deg, t_s=0.0)
    with pytest.raises(ValueError, match="platform velocity"):
        tier.echoes(_exp_state(), still, np.array([F5]), np.random.default_rng(0))


def test_the_tier_reports_the_azimuth_it_latched_for_a_3d_plate():
    tier, under = _orbit_scene()
    assert "azimuth_deg_used" not in tier.describe()["facets"][0]
    tier.echoes(_exp_state(), under, np.array([F5]), np.random.default_rng(0))
    used = tier.describe()["facets"][0]["azimuth_deg_used"]
    v = np.asarray(under.velocity_ned_mps)
    # The facet is under the platform at t = 0, so the platform's heading from north is the azimuth.
    assert used == pytest.approx(math.degrees(math.atan2(v[1], v[0])), abs=1e-6)


def test_a_straight_track_sheet_is_masked_in_the_same_two_cases_as_a_plate():
    sheet = {"id": "s", "kind": "sheet", "height_m": PROF.depth_for_mu(F5, 0.5), "curvature_radius_m": math.inf}
    tier = build("l1", "facet", facets=[sheet])
    ok = tier.echoes(STATE, PLAT, np.array([F5]), RNG)
    assert str(ok.flags[0]) == "facet:s;sheet" and np.isfinite(ok.group_delay_s[0])
    below_plasma_frequency = tier.echoes(STATE, PLAT, np.array([1.0e6]), RNG)
    assert str(below_plasma_frequency.flags[0]).endswith(";beyond_reflection")
    near_reflection = build("l1", "facet", facets=[{**sheet, "height_m": PROF.depth_for_mu(F5, 0.245)}])
    e = near_reflection.echoes(STATE, PLAT, np.array([F5]), RNG)
    assert str(e.flags[0]) == "facet:s;sheet;beyond_reflection" and np.isnan(e.group_delay_s[0])


def _orbit_sheet_tier(**extra):
    orbit = CircularOrbit(600e3, 60.0, u0_deg=20.0)
    under = platform_state_at(orbit, 0.0)
    sheet = {"id": "s", "kind": "sheet", "lat_deg": under.lat_deg, "lon_deg": under.lon_deg, "alt_m": 300e3,
             **extra}
    return build("l1", "facet", facets=[sheet, {"id": "p", "lat_deg": under.lat_deg, "lon_deg": under.lon_deg,
                                                "alt_m": 300e3}],
                 geometry="orbit", ref_alt_m=600e3, field_model="dipole")


def test_a_sheet_s_field_direction_is_latched_and_each_override_is_kept_alone():
    both = _orbit_sheet_tier(dip_deg=50.0, declination_deg=4.0)
    geo = both.sheet_geometry("s")
    assert (geo["dip_deg"], geo["declination_deg"], geo["field_model"]) == (50.0, 4.0, "override")
    assert both.sheet_geometry("s") is geo  # latched on first use
    # One given, the other from the dipole field at the epoch of the state: the field's own value is kept.
    state = types_state("2026-01-01T12:00:00Z")
    field = _orbit_sheet_tier().sheet_geometry("s", state=state)
    assert field["dip_deg"] != 50.0 and field["declination_deg"] != 7.0
    dip_only = _orbit_sheet_tier(dip_deg=50.0).sheet_geometry("s", state=state)
    assert dip_only["dip_deg"] == 50.0 and dip_only["declination_deg"] == pytest.approx(field["declination_deg"])
    dec_only = _orbit_sheet_tier(declination_deg=7.0).sheet_geometry("s", state=state)
    assert dec_only["declination_deg"] == 7.0 and dec_only["dip_deg"] == pytest.approx(field["dip_deg"])
    with pytest.raises(ValueError, match="is not a sheet on an orbit"):
        both.sheet_geometry("p")


def types_state(epoch):
    return types.SimpleNamespace(epoch=epoch)


def test_a_halo_beyond_the_reflection_level_is_one_masked_row_and_the_facet_keeps_its_own():
    """A 30 deg plate: the halo's far points are 2 km deeper than the plate's centre."""
    depth = PROF.depth_for_mu(F5, math.sqrt(0.052)) - 1.0e3  # index squared 0.052 at the plate's far edge
    facet = {"id": "f1", "depth_m": depth, "tilt_deg": 30.0, "length_m": 2.0e3,
             "halo": {"k": 3.0, "ratio": 4.0, "n_points": 20, "seed": 1}}
    e = build("l1", "facet", facets=[facet]).echoes(STATE, PLAT, np.array([F5]), RNG)
    assert [str(f) for f in e.flags] == ["facet:f1", "halo:f1;beyond_reflection"]
    assert np.isfinite(e.group_delay_s[0]) and np.isnan(e.group_delay_s[1])


def test_a_3d_plate_on_the_straight_track_carries_a_halo_whose_points_are_further_than_its_centre():
    facet = {"id": "f1", "depth_m": DEPTH, "length_m": 2.0e3, "drift_mps": 25.0,
             "halo": {"k": 3.0, "ratio": 2.0, "n_points": 40, "seed": 2}}
    tier = build("l1", "facet", facets=[facet], plate_model="3d", flat_radius_m=1e15)
    e = tier.echoes(STATE, PLAT, np.array([F5]), RNG)
    is_halo = np.array([str(f).startswith("halo:") for f in e.flags])
    assert int(is_halo.sum()) == 40 and str(e.flags[0]) == "facet:f1"
    assert np.all(np.isfinite(e.group_delay_s)) and np.all(np.isfinite(e.phase_delay_s))
    # Overhead at t = 0, every scatterer along the track lies at or beyond the centre's range.
    assert np.all(e.group_delay_s[is_halo] >= e.group_delay_s[0] * (1.0 - 1e-9))
    # K is the facet's power over the halo's mean power at overflight: the halo's scatterers share
    # the facet's overflight power / K between them, so their summed amplitude squared is |E|^2 / K
    # before each one's own spreading loss.
    lam = 299792458.0 / F5
    spreading_db = 20.0 * np.log10(lam / (4.0 * np.pi * 2.0 * (e.group_delay_s * 299792458.0 / 2.0)))
    halo_power = np.sum(10.0 ** ((e.amplitude_db[is_halo] - spreading_db[is_halo]) / 10.0))
    facet_power = 10.0 ** ((e.amplitude_db[0] - spreading_db[0]) / 10.0)
    assert halo_power == pytest.approx(facet_power / 3.0, rel=0.05)


def test_the_layer_echo_is_masked_where_there_is_none_and_the_row_set_may_be_empty():
    tier = build("l1", "facet", facets=[{"id": "f1", "depth_m": DEPTH}], layer_echo=True)
    e = tier.echoes(STATE, PLAT, np.array([1.0e6, F5, 40.0e6]), RNG)
    layer = [str(f) for f in e.flags if str(f).startswith("layer:")]
    assert layer == ["layer:O;no_echo", "layer:O" if np.isfinite(e.group_delay_s[4]) else "layer:O;no_echo",
                     "layer:O;no_echo"]
    assert np.isnan(e.group_delay_s[3]) and np.isnan(e.group_delay_s[5])  # below f_N at the platform; above the layer
    empty = tier.echoes(STATE, PLAT, np.array([]), RNG)
    assert empty.freq_hz.size == 0 and empty.group_delay_s.size == 0 and empty.flags.size == 0


# ---------------------------------------------------------------------------
# the study wp5_route_one: configuration refusals, the report text and a failed job
# ---------------------------------------------------------------------------

import io  # noqa: E402
import json  # noqa: E402

from tss.studies import run_study  # noqa: E402
from tss.studies import wp5_route_one as W  # noqa: E402


@pytest.mark.parametrize("block,message", [
    ({"nonsense": 1}, "unknown wp5_route_one keys"),
    ({"levels": "10"}, "needs a JSON list"),
    ({"blocks": ["scenes", "dessert"]}, "unknown blocks"),
])
def test_the_study_refuses_a_configuration_it_cannot_run(block, message):
    with pytest.raises(ValueError, match=message):
        W.settings({"wp5_route_one": block})


def test_settings_turn_json_lists_into_tuples_and_read_levels_as_numbers_or_link():
    s = W.settings({"wp5_route_one": {"levels": [5, "link"], "tau_c_s": ["none", 0.5], "blocks": ["scenes"]}})
    assert s.levels == (5.0, "link") and s.tau_c_s == (None, 0.5) and s.blocks == ("scenes",)


def _row(**kw):
    base = {n: math.nan for n in W.ROW_FIELDS}
    base.update({"block": "monte_carlo", "scene_id": "A_free_10MHz_500km_x0_v25", "group": "A_untilted",
                 "echo_class_truth": "compact_facet", "medium": "free", "f_mhz": 10.0, "level_db": 10.0,
                 "oscillator": "threshold", "halo": "none", "estimator": "pinned", "echo_id": "e1",
                 "facet_echo": True, "detected": True, "formed": True, "echo_class": "compact_facet",
                 "truth_mps": 25.0, "bias_mps": 0.0, "drift_mps": 26.0, "err_mps": 1.0, "snr_db": 10.0,
                 "n_sweeps": 101, "w_s": 0.45, "p_group_m": 500e3, "mu_sat": 1.0, "flags": ""})
    base.update(kw)
    return base


def test_the_report_has_a_section_for_every_block_it_was_given_rows_of():
    rows = []
    for est in ("pinned", "joint", "joint_fading"):
        rows += [_row(block="scenes", group="A_untilted", level_db="none", oscillator="none", estimator=est),
                 _row(block="scenes", group="B_tilted", level_db="none", oscillator="none", estimator=est,
                      truth_mps=25.0, bias_mps=2.0, err_mps=2.02)]
        for scene, f in (("E_plasma_5MHz_P500km_v25", 5.0), ("E_plasma_10MHz_P500km_v25", 10.0)):
            for tau in (math.nan, 0.5):
                rows += [_row(scene_id=scene, group="E_budget", f_mhz=f, tau_c_s=tau, estimator=est, err_mps=3.0),
                         _row(scene_id=scene, group="E_budget", f_mhz=f, tau_c_s=tau, estimator=est,
                              level_db="link", snr_db=9.5, err_mps=-3.0)]
        rows += [_row(block="oscillator", oscillator="goal", estimator=est, level_db="link"),
                 _row(block="halo", halo="K3", halo_ratio=2.0, estimator=est),
                 _row(block="orbit", scene_id="O_plasma_5MHz_mu0.5", group="O_orbit", h_assumed_km=100.0,
                      estimator=est)]
    s = W.settings({})
    text, metrics = W._report(rows, W.summarise(rows), s, ["monte_carlo__x__s0: KeyError: 'x'"])
    for heading in ("## Noise-free scenes", "## The budget points at 10 dB beside TV Table c3r1budget",
                    "## Drift-mode SNR per sweep at the link budget", "## Monte Carlo", "## Oscillator at the INS-26 goal",
                    "## Halo: availability and error against strength", "## Orbit: the prior's scale height",
                    "## Failed jobs"):
        assert heading in text, heading
    assert "error / predicted bias 1.010 to 1.010" in text
    assert "- monte_carlo__x__s0: KeyError: 'x'" in text
    # The budget rows carry the TV total beside the RMS: 10.8 m/s at 5 MHz, free of fading.
    assert metrics["rows"] == len(rows) and metrics["jobs_failed"] == 1
    assert metrics["link_snr_db_E_plasma_5MHz_P500km_v25"] == pytest.approx(9.5)
    assert W._fmt("text") == "text" and W._fmt(math.nan) == "-" and W._fmt(1.2345, ".1f") == "1.2"


def test_the_bound_is_not_a_number_where_the_inputs_are_not():
    first = {"w_s": 0.45, "p_group_m": 500e3, "mu_sat": 1.0, "f_mhz": 10.0, "n_sweeps": 101, "tau_c_s": math.nan}
    assert W._bound(first, 10.0, math.nan) > 0.0
    assert math.isnan(W._bound(first, "link", math.nan))  # a link row without a measured SNR
    assert math.isnan(W._bound({**first, "w_s": math.nan}, 10.0, 10.0))  # a scene without a width (a sheet)


def test_a_job_that_raises_is_reported_and_the_run_exits_nonzero(tmp_path):
    out = tmp_path / "run"
    overrides = ['wp5_route_one.scene_ids=["no_such_scene"]', 'wp5_route_one.blocks=["scenes"]',
                 "wp5_route_one.processes=1"]
    code = run_study("wp5_route_one", out, overrides, stream=io.StringIO())
    assert code != 0
    summary = json.loads((out / "wp5_route_one.json").read_text(encoding="utf-8"))
    assert len(summary["failed"]) == 1 and "KeyError" in summary["failed"][0]
    assert "## Failed jobs" in (out / "summary.md").read_text(encoding="utf-8")
    assert json.loads((out / "progress.json").read_text(encoding="utf-8"))["failed"] == 1


@pytest.mark.slow
def test_the_study_runs_its_jobs_in_worker_processes_and_gives_the_rows_a_single_process_gives(tmp_path):
    common = ['wp5_route_one.blocks=["monte_carlo"]', 'wp5_route_one.mc_scenes=["A_free_10MHz_500km_x0_v25"]',
              'wp5_route_one.levels=[20]', 'wp5_route_one.tau_c_s=["none"]', "wp5_route_one.seeds=1"]
    rows = {}
    for processes in (1, 2):
        out = tmp_path / f"p{processes}"
        assert run_study("wp5_route_one", out, [*common, f"wp5_route_one.processes={processes}"],
                         stream=io.StringIO()) == 0
        assert (out / "cache").is_dir() and any((out / "cache").glob("*.pkl"))
        import csv
        import gzip

        with gzip.open(out / "wp5_route_one_echoes.csv.gz", "rt", encoding="utf-8") as fh:
            rows[processes] = list(csv.DictReader(fh))
    assert len(rows[1]) == len(rows[2]) == 3  # one echo, three estimators
    assert rows[1] == rows[2]  # same seeds, same rows, however the work is spread


# ---------------------------------------------------------------------------
# The WP5 scripts: their ``main`` functions and the pieces no other test ran
# ---------------------------------------------------------------------------
# A script's ``main`` fans the work out over a process pool and writes the CSV
# and the text summary.  The tests run it with the pool replaced by an inline
# one and ``trial`` by a stub that returns rows of the script's own schema, so
# they test the plumbing (jobs, files, the summary arithmetic) in milliseconds.
# The trials themselves are run for real by the scripts' own tests.

import csv  # noqa: E402
import importlib.util  # noqa: E402
import sys  # noqa: E402
from pathlib import Path  # noqa: E402

SCRIPTS = Path(__file__).resolve().parents[2] / "scripts"


class _InlinePool:
    """``ProcessPoolExecutor`` that runs in this process."""

    instances: list = []

    def __init__(self, *args, **kw):
        self.args, self.shut = args, False
        _InlinePool.instances.append(self)

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False

    def map(self, fn, iterable, chunksize=None):
        return map(fn, iterable)

    def shutdown(self):
        self.shut = True


def _script(name, monkeypatch):
    path = SCRIPTS / f"{name}.py"
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    monkeypatch.setitem(sys.modules, name, mod)
    spec.loader.exec_module(mod)
    monkeypatch.setattr(mod, "ProcessPoolExecutor", _InlinePool)
    _InlinePool.instances.clear()
    return mod


def _csv_rows(path):
    with open(path, newline="", encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


def test_the_halo_script_writes_its_rows_and_a_summary_of_the_errors(tmp_path, monkeypatch):
    mod = _script("wp5_halo", monkeypatch)

    def trial(job):
        case, seed = job
        err = 1.0 if seed == 0 else -1.0
        return [{"case": case, "seed": seed, "level_db": level, "estimator": est, "detected": True,
                 "formed": True, "err_mps": err} for level in (None, 20.0) for est in ("pinned", "joint")]

    monkeypatch.setattr(mod, "trial", trial)
    mod.main([str(tmp_path / "halo"), "--seeds", "2", "--jobs", "1"])
    rows = _csv_rows(tmp_path / "halo" / "echoes.csv")
    assert len(rows) == len(mod.CASES) * 2 * 4
    text = (tmp_path / "halo" / "summary.txt").read_text(encoding="utf-8")
    first = text.splitlines()[1]
    # Errors +1 and -1 m/s: RMS 1, bias 0, robust spread 1.4826 times the median |e - 0| = 1.
    assert first.split()[:2] == [next(iter(mod.CASES)).split()[0], "no"] or "no noise" in first
    assert "2/2" in first and " 1.00" in first and " +0.00" in first and "1.48" in first
    assert "20 dB" in text


def test_the_poole_script_writes_its_rows_and_summarises_poole_against_the_tier(tmp_path, monkeypatch):
    mod = _script("wp5_poole", monkeypatch)

    def trial(job):
        scene, seed = job
        sign = 1.0 if seed == 0 else -1.0
        return [{"scene": scene, "seed": seed, "level_db": level, "detected": True,
                 "poole_pair_rms_mps": 3.0, "tier_pair_rms_mps": 1.0, "poole_minus_tier_rms_mps": 2.0,
                 "err_poole_peak": 2.0 * sign, "err_poole_mean": sign,
                 **{f"err_{e}": 0.5 * sign for e in mod.ESTIMATORS}} for level in (None, 20.0)]

    monkeypatch.setattr(mod, "trial", trial)
    mod.main([str(tmp_path / "p"), "--seeds", "2", "--jobs", "1"])
    assert len(_csv_rows(tmp_path / "p" / "sequences.csv")) == len(mod.SCENES) * 2 * 2
    text = (tmp_path / "p" / "summary.txt").read_text(encoding="utf-8")
    assert text.count("== ") == len(mod.SCENES) * 2
    assert "detected 2/2" in text and "Poole 3.00, tier 1.00" in text and "against the tier 2.00 m/s" in text
    peak = next(line for line in text.splitlines() if "poole_peak" in line)
    assert "rms     2.00" in peak and "bias    +0.00" in peak


def test_the_poole_summary_leaves_a_case_that_never_formed_as_not_a_number(script_poole=None):
    mod = importlib.util.module_from_spec(importlib.util.spec_from_file_location(
        "wp5_poole_nan", SCRIPTS / "wp5_poole.py"))
    mod.__spec__.loader.exec_module(mod)  # type: ignore[union-attr]
    assert mod._stats([math.nan, math.inf])["n"] == 0
    assert math.isnan(mod._stats([])["rms"]) and mod._stats([3.0, 4.0])["rms"] == pytest.approx(math.sqrt(12.5))


@pytest.mark.slow
def test_the_poole_trial_adds_noise_to_the_halo_scene_and_marks_a_buried_echo_as_not_detected(monkeypatch):
    mod = _script("wp5_poole", monkeypatch)
    rows = mod.trial(("halo r2 K3", 4), estimators=("pinned",), levels=(20.0, -40.0))
    clean, buried = rows
    assert clean["detected"] and math.isfinite(clean["err_pinned"]) and math.isfinite(clean["poole_pair_rms_mps"])
    assert not buried["detected"] and math.isnan(buried["err_pinned"]) and math.isnan(buried["err_poole_mean"])
    # The halo's own seed is the job's: another seed is another realisation.
    other = mod.trial(("halo r2 K3", 5), estimators=("pinned",), levels=(None,))[0]
    first = mod.trial(("halo r2 K3", 4), estimators=("pinned",), levels=(None,))[0]
    assert other["err_pinned"] != first["err_pinned"]


def test_the_power_cut_script_reports_availability_gained_and_lost_at_each_cut(tmp_path, monkeypatch):
    mod = _script("wp5_power_cut", monkeypatch)

    def trial(job):
        snr, tau, seed = job
        formed = {c: (c != mod.CUTS[0] or seed % 2 == 0) for c in mod.CUTS}
        row = {"snr_db": snr, "tau_c_s": tau, "seed": seed, "fading_err": 0.5 if seed % 2 else 1.5}
        for c in mod.CUTS:
            row[f"formed_{c:g}"] = formed[c]
            row[f"pinned_err_{c:g}"] = 1.0 if formed[c] else math.nan
            row[f"slope_ratio_{c:g}"] = 1.0
        return row

    monkeypatch.setattr(mod, "trial", trial)
    monkeypatch.setattr(mod, "noise_free", lambda cut: f"cut {cut:g}: stubbed check")
    mod.main([str(tmp_path / "pc"), "--seeds", "4", "--seed0", "0", "--jobs", "1"])
    rows = _csv_rows(tmp_path / "pc" / "echoes.csv")
    assert len(rows) == len(mod.TAUS_S) * len(mod.SNRS_DB) * 4
    text = (tmp_path / "pc" / "summary.txt").read_text(encoding="utf-8")
    # Four seeds, the even two form at the first cut: availability 50 %, then 100 % with two gained.
    assert f"cut {mod.CUTS[0]:g}: formed  50.0% (+0 -0 against {mod.CUTS[0]:g})" in text
    assert f"cut {mod.CUTS[1]:g}: formed 100.0% (+2 -0 against {mod.CUTS[0]:g})" in text
    assert "formed at all cuts 2" in text and "rms   1.00 robust" in text
    assert text.rstrip().splitlines()[-1] == f"   cut {mod.CUTS[-1]:g}: stubbed check"
    summary = mod.summarise([trial((15.0, None, seed)) for seed in range(4)])
    assert summary[(15.0, None)]["cuts"][mod.CUTS[0]]["lost"] == 0
    assert math.isnan(mod._spread(np.array([1.0]))["rms"]) and mod._spread(np.array([1.0]))["n"] == 1


def test_the_power_cut_noise_free_check_runs_c3_verify_with_the_cut_and_puts_the_estimator_back(monkeypatch):
    from tss.l3_signal.novel import route_one_estimator as r1
    from tss.studies import c3_verify as cv

    mod = _script("wp5_power_cut", monkeypatch)
    seen = []
    monkeypatch.setattr(r1, "estimate_route_one", lambda t, field, **kw: seen.append(kw["main_lobe"]) or "est")
    original = cv.estimate_route_one

    def trials(seed):
        assert cv.estimate_route_one(None, None) == "est"
        mk = types.SimpleNamespace
        return [mk(case="A_1", separable=True, drift_err_mps=-0.2, slope_ratio=0.99, plate_km=0.0),
                mk(case="A_2", separable=True, drift_err_mps=0.1, slope_ratio=1.01, plate_km=0.0),
                mk(case="B_1", separable=True, drift_err_mps=0.0, slope_ratio=1.0, plate_km=0.0),
                mk(case="C_1", separable=False, drift_err_mps=math.nan, slope_ratio=2.0, plate_km=0.0),
                mk(case="D_1", separable=True, drift_err_mps=0.0, slope_ratio=1.0, plate_km=20.0),
                mk(case="D_2", separable=False, drift_err_mps=math.nan, slope_ratio=1.0, plate_km=40.0)]

    monkeypatch.setattr(cv, "_all_trials", trials)
    text = mod.noise_free(0.25)
    assert seen == [0.25] and cv.estimate_route_one is original
    assert text == ("cut 0.25: A formed 2/2, max |err| 0.200 m/s, slope ratio 0.990-1.010; B formed 1/1; "
                    "C declined 1/1; D formed at plate lengths (km) [20.0]")


@pytest.mark.slow
def test_the_power_cut_noise_free_check_on_the_real_scenes_forms_every_untilted_plate(monkeypatch):
    mod = _script("wp5_power_cut", monkeypatch)
    text = mod.noise_free(0.1)
    a_part = text.split(";")[0]
    num, den = a_part.split("formed ")[1].split(",")[0].split("/")
    assert num == den
    assert float(a_part.split("max |err| ")[1].split(" ")[0]) < 1.0
    assert "C declined" in text


def test_the_rough_test_script_calibrates_on_the_true_reflectors_and_reports_the_rejected_share(tmp_path,
                                                                                               monkeypatch):
    mod = _script("wp5_rough_test", monkeypatch)

    def trial(job):
        case, seed = job
        rows = []
        for level in mod.LEVELS:
            row = {"case": case, "seed": seed, "level_db": level, "formed": True,
                   "err_joint_mps": float(seed % 5000), "err_pinned_mps": 0.0}
            row.update({name: float(seed % 5000) for name in mod.STATISTICS})
            rows.append(row)
        return rows

    monkeypatch.setattr(mod, "trial", trial)
    mod.main([str(tmp_path / "r"), "--seeds", "3", "--jobs", "1"])
    assert len(_csv_rows(tmp_path / "r" / "echoes.csv")) == (len(mod.CASES) * 3 + 6) * len(mod.LEVELS)
    text = (tmp_path / "r" / "summary.txt").read_text(encoding="utf-8")
    assert "== 20 dB: calibration 6 formed true reflectors" in text
    # Calibration values 0..5: the 95 % quantile is 4.75, so held-out 0..2 are all kept, and
    # the 5 % quantile of the contrast (low is suspect) is 0.25, so the held-out 0 is rejected.
    assert "residual_over_noise > 4.75 (set for 5%)" in text and "contrast < 0.25 (set for 5%)" in text
    lines = text.splitlines()
    high = lines.index("   residual_over_noise > 4.75 (set for 5%)")
    assert "formed   3/3   rejected   0 (  0.0%)  joint rms    1.29 ->    1.29 of 3" in lines[high + 1]
    low = lines.index("   contrast < 0.25 (set for 5%)")
    assert "rejected   1 ( 33.3%)  joint rms    1.29 ->    1.58 of 2" in lines[low + 1]


def test_the_rough_test_report_counts_a_case_with_no_formed_echoes_as_empty():
    mod = importlib.util.module_from_spec(importlib.util.spec_from_file_location(
        "wp5_rough_empty", SCRIPTS / "wp5_rough_test.py"))
    mod.__spec__.loader.exec_module(mod)  # type: ignore[union-attr]
    rows = []
    for level in mod.LEVELS:
        rows += [{"case": "no halo", "seed": 5000, "level_db": level, "formed": True, "err_joint_mps": 1.0,
                  **{n: 1.0 for n in mod.STATISTICS}},
                 {"case": "r2 K3", "seed": 1, "level_db": level, "formed": False, "err_joint_mps": math.nan,
                  **{n: math.nan for n in mod.STATISTICS}}]
    text = mod._report(rows)
    line = next(ln for ln in text.splitlines() if ln.strip().startswith("r2 K3"))
    assert "formed   0/1" in line and "nan" in line


@pytest.mark.slow
def test_the_rough_test_fading_case_scales_the_echo_by_a_slow_gain_and_its_trial_gives_a_row(monkeypatch):
    mod = _script("wp5_rough_test", monkeypatch)
    plain = mod._plain()[0].sequence
    slow = mod._sequence("fading 2 s", 1)
    fast = mod._sequence("fading 0.5 s", 1)
    assert len(slow.records) == len(plain.records) == mod.N_SWEEPS

    def gain(seq):
        out = []
        for a, b in zip(seq.records, plain.records, strict=True):
            i = int(np.argmax(np.abs(b.samples[0])))
            out.append(a.samples[0][i] / b.samples[0][i])
        return np.array(out)

    def lag1(g):
        x = g - g.mean()
        return float(np.real(np.vdot(x[:-1], x[1:])) / np.real(np.vdot(x, x)))

    g_slow, g_fast = gain(slow), gain(fast)
    assert not np.allclose(g_slow, 1.0) and lag1(g_slow) > lag1(g_fast) > 0.5
    # The same job again gives the same fading.
    assert np.array_equal(gain(mod._sequence("fading 2 s", 1)), g_slow)
    (row,) = mod.trial(("fading 2 s", 1), levels=(20.0,))
    assert row["case"] == "fading 2 s" and row["level_db"] == 20.0 and row["detected"]
    assert row["formed"] == math.isfinite(row["err_joint_mps"])


def test_the_oscillator_check_script_runs_every_scene_writes_its_tables_and_closes_its_pool(tmp_path, monkeypatch):
    mod = _script("wp5_oscillator_check", monkeypatch)
    calls = []

    def run_case(scene, *, draws, control_draws, pool):
        calls.append((scene, dict(draws), control_draws, pool is not None))
        return {"drift": [{"scene_id": scene, "estimator": "pinned", "ratio": 1.0 + len(calls), "draws": 4}],
                "phase_step": [{"scene_id": scene, "ratio": 0.5}]}

    monkeypatch.setattr(mod, "run_case", run_case)
    scenes = ["A_free_5MHz_500km_x0_v25", "E_plasma_5MHz_P500km_v25"]
    mod.main([str(tmp_path / "o"), "--draws", "8", "--jobs", "2", "--scenes", *scenes])
    # Only the two scenes the script names as controls get control draws.
    assert calls == [(scenes[0], {"threshold": 8, "goal": 4}, 4, True), (scenes[1], {"threshold": 8, "goal": 4}, 0, True)]
    assert [p.shut for p in _InlinePool.instances] == [True]
    drift = _csv_rows(tmp_path / "o" / "drift.csv")
    assert [r["scene_id"] for r in drift] == scenes and [r["ratio"] for r in drift] == ["2.0", "3.0"]
    text = (tmp_path / "o" / "summary.md").read_text(encoding="utf-8")
    assert "## drift" in text and "## phase_step" in text and "| A_free_5MHz_500km_x0_v25 | pinned | 2 | 4 |" in text
    manifest = json.loads((tmp_path / "o" / "manifest.json").read_text(encoding="utf-8"))
    assert manifest["study"] == "wp5_oscillator_check" and len(manifest["outputs"]) == 3
    # One job runs in this process, with no pool.
    mod.main([str(tmp_path / "o1"), "--draws", "2", "--jobs", "1", "--scenes", scenes[0]])
    assert calls[-1][3] is False and len(_InlinePool.instances) == 1


def test_the_oscillator_checks_map_runs_in_the_pool_when_it_has_one_and_in_line_when_not(monkeypatch):
    mod = _script("wp5_oscillator_check", monkeypatch)
    assert mod._map(None, lambda a: a + 1, [1, 2, 3]) == [2, 3, 4]
    assert mod._map(_InlinePool(), lambda a: 2 * a, [1, 2, 3]) == [2, 4, 6]
    assert type(mod._instrument(None)).__name__ == "BaselineInstrument"
    goal = mod._instrument(3.2e-9)
    assert float(np.asarray(goal.oscillator.sigma_y(1.0))) == pytest.approx(3.2e-9)
    assert float(np.asarray(mod._instrument(None).oscillator.sigma_y(1.0))) != pytest.approx(3.2e-9)


@pytest.mark.slow
def test_the_oscillator_checks_drift_is_not_a_number_when_the_facets_echo_is_not_found(monkeypatch):
    from tss.studies import wp5_route_one as study

    mod = _script("wp5_oscillator_check", monkeypatch)
    case = mod.prepare("A_free_10MHz_500km_x0_v25")
    assert case.drift0["pinned"] == pytest.approx(25.0, abs=1.0)
    monkeypatch.setattr(study, "_facet_echo", lambda prod, fb, k: None)
    v, prod, j = mod._drift(case.got, case.got["base"], case.fb_hz, "pinned")
    assert math.isnan(v) and j == -1 and prod is not None


@pytest.mark.slow
def test_the_oscillator_check_runs_the_control_draws_with_an_independent_reference(monkeypatch):
    mod = _script("wp5_oscillator_check", monkeypatch)
    rows = mod.run_case("A_free_10MHz_500km_x0_v25", draws={"goal": 2}, control_draws=2, estimators=("pinned",),
                        pool=None)
    assert [(r["oscillator"], r["reference"], r["draws"]) for r in rows["phase_step"]] == [
        ("goal", "shared", 2), ("threshold", "independent", 2)]
    assert [r["reference"] for r in rows["drift"]] == ["shared", "independent"]
    # The control is the threshold oscillator with no shared reference: more phase noise than the goal's.
    goal, control = rows["phase_step"]
    assert control["simulated_rms_rad"] > goal["simulated_rms_rad"]


# --- open problems -----------------------------------------------------------------------------------


@pytest.fixture
def op(monkeypatch):
    return _script("wp5_open_problems", monkeypatch)


def test_the_measured_beat_finds_a_tone_to_the_half_hertz_inside_the_search_band(op):
    fs, n, f0 = 1.0e5, 4000, 1234.5
    t = np.arange(n) / fs
    record = types.SimpleNamespace(samples=np.exp(2j * np.pi * f0 * t)[None, :], fs_hz=fs)
    for near in (f0 - 200.0, f0, f0 + 250.0):
        assert op._measured_beat(record, 100, near) == pytest.approx(f0, abs=0.5)
    # A tone outside the +-300 Hz band is not found: the answer stays inside the band.
    far = op._measured_beat(record, 100, f0 + 1000.0)
    assert abs(far - f0) > 500.0 and abs(far - (f0 + 1000.0)) <= 300.0


def test_the_open_problems_lists_each_problems_cases_from_the_campaign(op):
    from tss.studies.wp5_campaign import SCENES

    by_id = {s.scene_id: s for s in SCENES}
    fn, cases = op._cases("range")
    assert fn is op.range_case
    for scene_id in op.RANGE_SCENES:
        halves = [h for sid, h in cases if sid == scene_id]
        assert halves[0] is None and 1 <= len(halves) <= 1 + len(op.HALF_WINDOWS_S)
        assert all(h in op.HALF_WINDOWS_S for h in halves[1:])
    fn, cases = op._cases("tilt")
    assert fn is op.tilt_case
    tilted = [c for c in cases if by_id[c].group == "B_tilted"]
    plain = [c for c in cases if by_id[c].group == "A_untilted"]
    assert tilted and len(plain) + len(tilted) == len(cases) and cases[: len(plain)] == plain
    assert all(by_id[c].x_m == 0.0 for c in plain)
    assert all(any((by_id[p].environment, by_id[p].drift_mps) == (by_id[c].environment, by_id[c].drift_mps)
                   for p in plain) for c in tilted)
    fn, cases = op._cases("sheet")
    assert fn is op.sheet_case and cases == [s.scene_id for s in SCENES if s.group == "S_sheet"] and cases


def test_the_open_problems_script_runs_each_named_problem_and_writes_its_rows(tmp_path, op, monkeypatch):
    def fake_cases(problem):
        return (lambda case: [{"case": case, "value": 1.5}, {"case": case, "value": 2.5}]), ["a", "b", "c"]

    monkeypatch.setattr(op, "_cases", fake_cases)
    op.main([str(tmp_path / "op"), "--problem", "sheet", "tilt", "--jobs", "1"])
    for name in ("sheet", "tilt"):
        rows = _csv_rows(tmp_path / "op" / f"{name}.csv")
        assert [r["case"] for r in rows] == ["a", "a", "b", "b", "c", "c"] and rows[1]["value"] == "2.5"


@pytest.mark.slow
def test_a_sheet_scenes_slope_ratio_in_the_tier_follows_the_closed_form_and_its_specular_point_travels(op):
    free = "S_free_dip10_psi15_phi5"
    rows = op.sheet_case(free)
    assert [r["estimator"] for r in rows] == list(op.ESTIMATORS)
    for r in rows:
        assert r["medium"] == "free" and r["slope_ratio_closed_form"] > 0
        assert abs(r["slope_ratio_tier"] - r["slope_ratio_closed_form"]) < 0.04
        assert r["slope_test_passes"] == (abs(r["slope_ratio_tier"] - 1.0) <= 0.2)
        assert r["contrast_test_passes"] == (r["peak_contrast_tier"] >= 4.0)
        assert 8.0 < r["specular_travel_half_power_km"] < 25.0
        assert r["range_km"] > 0 and r["fresnel_radius_km"] > 0 and r["half_power_duration_s"] > 0


@pytest.mark.slow
def test_a_plasma_sheet_scene_has_no_closed_form_and_no_specular_travel(op):
    r = op.sheet_case("S_plasma_dip10_psi0_phi5")[0]
    assert r["medium"] == "plasma" and math.isnan(r["slope_ratio_closed_form"])
    assert math.isnan(r["specular_travel_half_power_km"]) and r["range_km"] > 0


@pytest.mark.slow
def test_a_short_window_range_case_gives_every_gate_and_estimator_and_the_followed_gate_keeps_the_drift(op):
    rows = op.range_case(("D_free_5MHz_500km_L0.5", 3.0))
    assert len(rows) == len(op.GATES) * len(op.ESTIMATORS)
    assert {r["half_window_s"] for r in rows} == {3.0}
    assert {(r["gate"], r["estimator"]) for r in rows} == {(g, e) for g in op.GATES for e in op.ESTIMATORS}
    head = rows[0]
    assert head["range_walk_window_m"] >= head["range_walk_lobe_m"] > 0 and head["range_cell_m"] > 0
    assert head["predicted_beat_error_hz_max"] < 5.0
    by = {(r["gate"], r["estimator"]): r for r in rows}
    for est in op.ESTIMATORS:
        assert by[("tier", est)]["formed"] and abs(by[("tier", est)]["err_mps"]) < 0.5
        assert abs(by[("follow", est)]["err_mps"]) < 0.5
    # The own window of the scene is the default.
    assert math.isfinite(by[("fixed", "pinned")]["ideal_field_err_mps"])


# ---------------------------------------------------------------------------
# Rows the engine refuses are masked rows (contract rule 3), and a few small pieces
# ---------------------------------------------------------------------------

from tss.l1_propagation import facet as facet_module  # noqa: E402


def _refuse(*args, **kw):
    raise ValueError("the wave does not reach the facet")


def test_a_straight_track_plate_the_engine_refuses_is_a_masked_row(monkeypatch):
    tier = build("l1", "facet", facets=[{"id": "p", "depth_m": DEPTH, "length_m": 2.0e3, "drift_mps": 25.0}])
    ok = tier.echoes(STATE, PLAT, np.array([F5]), RNG)
    assert np.isfinite(ok.group_delay_s[0])
    monkeypatch.setattr(facet_module, "echo_track", _refuse)
    e = tier.echoes(STATE, PLAT, np.array([F5]), RNG)
    assert str(e.flags[0]).endswith(";beyond_reflection") and np.isnan(e.group_delay_s[0])


@pytest.mark.parametrize("plate_model", ["2d", "3d"])
def test_an_orbit_plate_the_engine_refuses_is_a_masked_row(plate_model, monkeypatch):
    tier, under = _orbit_scene(plate_model=plate_model)
    ok = tier.echoes(_exp_state(), under, np.array([F5]), np.random.default_rng(0))
    assert np.isfinite(ok.group_delay_s[0])
    monkeypatch.setattr(facet_module, "echo_track", _refuse)
    monkeypatch.setattr(facet_module, "ray_paths", _refuse)
    e = tier.echoes(_exp_state(), under, np.array([F5]), np.random.default_rng(0))
    assert str(e.flags[0]).endswith(";beyond_reflection") and np.isnan(e.group_delay_s[0])


def test_an_orbit_plate_with_a_halo_the_ray_trace_refuses_is_a_masked_row(monkeypatch):
    tier, under = _orbit_scene(halo={"ratio": 2.0, "k": 3.0, "seed": 1})
    ok = tier.echoes(_exp_state(), under, np.array([F5]), np.random.default_rng(0))
    assert np.isfinite(ok.group_delay_s[0])
    real = facet_module.ray_paths
    calls = []

    def refuse_after_the_centre(*args, **kw):
        calls.append(1)
        if len(calls) > 1:
            raise ValueError("no ray")
        return real(*args, **kw)

    monkeypatch.setattr(facet_module, "ray_paths", refuse_after_the_centre)
    tier2, under2 = _orbit_scene(halo={"ratio": 2.0, "k": 3.0, "seed": 1})
    e = tier2.echoes(_exp_state(), under2, np.array([F5]), np.random.default_rng(0))
    assert str(e.flags[0]).endswith(";beyond_reflection") and np.isnan(e.group_delay_s[0])


def test_free_space_has_a_squared_index_of_one_at_every_depth():
    mu2 = facet_module._FreeSpace().mu_squared(5.0e6, np.array([0.0, 1.0e3, 5.0e5]))
    assert np.array_equal(mu2, np.ones(3))


def test_the_group_curvature_is_one_where_the_prior_has_no_plasma_to_reach_and_the_search_band_may_be_empty():
    from tss.l3_signal import drift as drift_module

    prior = OnboardPrior.exponential(f_n_sat_hz=1.5e6, scale_height_m=200e3, ref_alt_m=600e3, source="truth")
    # A prior whose squared index is not positive anywhere on the path: nothing to say, so 1.
    dead = types.SimpleNamespace(mu_squared=lambda f, alt: np.full(np.shape(alt), -0.1), source="stub")
    live = drift_module.group_curvature_factor(prior, 5.0e6, 600e3, 520e3, 6978e3)
    assert live >= 1.0
    real = drift_module.effective_speed_ratio
    try:
        drift_module.effective_speed_ratio = lambda *a, **k: (1.0, 80e3)
        assert drift_module.group_curvature_factor(dead, 5.0e6, 600e3, 520e3, 6978e3) == 1.0
    finally:
        drift_module.effective_speed_ratio = real
    # A search band narrower than three frequency bins holds no echo: the summed detector returns none.
    record = _noise_sequence().records[0]
    x = np.stack([record.samples[0]] * 3)
    tier = DriftProcessing(detector="summed", min_range_m=20e3, max_range_m=20e3 + 0.01)
    assert tier._detect(x, record.fs_hz, record.sweep.k_f_hz_per_s) == []
    assert DriftProcessing(detector="summed")._detect(x, record.fs_hz, record.sweep.k_f_hz_per_s) is not None


def test_the_exponential_prior_the_study_describes_is_the_one_it_builds():
    medium = W._ExponentialL0()
    d = medium.describe()
    assert d["f_n_sat_hz"] == 1.5e6 and d["scale_height_m"] == 200e3 and d["layer"] == "l0"
    state = medium.state_at(0.0, 0.0, "2026-01-01T12:00:00Z", np.array([W.PLATFORM_ALT_M, W.PLATFORM_ALT_M - 200e3]))
    ratio = state.ne[1] / state.ne[0]
    assert ratio == pytest.approx(math.e)
    assert 80.6163 * state.ne[0] == pytest.approx(1.5e6**2)


def test_a_fading_instrument_has_the_requested_correlation_time_and_none_without_one():
    plain = W._instrument(5.8e-8)
    faded = W._instrument(5.8e-8, tau_c_s=0.5)
    assert getattr(plain, "fading", None) is None
    assert faded.fading is not None and faded.fading.tau_i_s == 0.5


def test_the_facets_echo_is_found_within_two_range_cells_of_its_beat_and_nowhere_else():
    k = 1.0e9
    beat = 2.0 * k * 500e3 / 299792458.0
    prod = types.SimpleNamespace(echo_id=["e1", "e2"], products={"range_beat_m": np.array([500e3, 560e3])})
    assert W._facet_echo(prod, beat, k) == 0
    far = types.SimpleNamespace(echo_id=["e2"], products={"range_beat_m": np.array([560e3])})
    assert W._facet_echo(far, beat, k) is None
    assert W._facet_echo(types.SimpleNamespace(echo_id=[], products={}), beat, k) is None


def test_the_reference_refuses_a_noise_free_record_with_no_echo(monkeypatch):
    from tss.l3_signal import drift as drift_module

    class NoEcho:
        def __init__(self, **kw):
            pass

        def process_sequence(self, seq):
            return types.SimpleNamespace(echo_id=[])

    monkeypatch.setattr(drift_module, "DriftProcessing", NoEcho)
    got = {"setup": types.SimpleNamespace(medium="free", scene_id="X_scene"), "base": None}
    with pytest.raises(RuntimeError, match="X_scene: no echo in the noise-free record"):
        W._reference(got, W.settings({}))


def test_a_job_whose_facet_is_not_found_gives_one_undetected_row_per_estimator():
    s = W.settings({"wp5_route_one": {"seeds": 1, "mc_scenes": [FAST_SCENE_ID], "levels": [-40.0],
                                      "tau_c_s": [0.5], "halo_points": 12}})
    jobs = [j for j in W.jobs(s) if j.block == "monte_carlo"]
    cache = {key: W.prepare(key, s) for key in W.needed_caches(jobs, s)}
    rows = [r for r in W.run_job(jobs[0], s, cache) if r["facet_echo"]]
    assert {r["estimator"] for r in rows} == set(s.estimators)
    assert all(r["tau_c_s"] == 0.5 and r["level_db"] == -40.0 for r in rows)
    assert not any(r["detected"] for r in rows) and not any(r["formed"] for r in rows)
    assert all(r["echo_id"] == "" for r in rows)


def test_a_summary_leaves_out_a_group_that_has_no_facet_echo():
    rows = [{**{n: math.nan for n in W.ROW_FIELDS}, "block": "monte_carlo", "scene_id": "X", "level_db": 10.0,
             "tau_c_s": math.nan, "oscillator": "threshold", "halo": "none", "h_assumed_km": math.nan,
             "estimator": "pinned", "facet_echo": False, "detected": True, "formed": True, "err_mps": 3.0,
             "group": "A_untilted", "echo_class": "", "echo_class_truth": "compact_facet"}]
    assert W.summarise(rows) == []


FAST_SCENE_ID = "A_free_10MHz_500km_x0_v25"


def test_the_power_cut_echo_is_the_model_alone_without_fading_and_scaled_by_a_slow_gain_with_it(monkeypatch):
    from tss.l3_signal.novel.route_one_joint import joint_model

    mod = _script("wp5_power_cut", monkeypatch)
    t = mod._times()
    s = joint_model(t, t0_s=0.0, drift_mps=mod.DRIFT_MPS, width_s=mod.WIDTH_S, **mod.KW)
    strong = np.abs(s) > 0.5 * np.abs(s).max()
    scale = 10 ** (80 / 20)  # 80 dB: the unit noise is 1e-4 of the echo
    plain = mod._echo(80.0, None, 3)
    assert np.allclose(plain[strong] / (scale * s[strong]), 1.0, atol=1e-3)
    faded = mod._echo(80.0, 2.0, 3)
    g = (faded[strong] / (scale * s[strong]))
    assert not np.allclose(g, 1.0, atol=0.05)
    x = g - g.mean()
    lag1 = float(np.real(np.vdot(x[:-1], x[1:])) / np.real(np.vdot(x, x)))
    assert lag1 > 0.9  # 2 s correlation time, 1/45 s apart
    assert np.array_equal(mod._echo(80.0, 2.0, 3), faded)


def test_a_halo_whose_ray_trace_the_engine_refuses_on_the_straight_track_is_masked(monkeypatch):
    facet = {"id": "f1", "depth_m": DEPTH, "length_m": 2.0e3, "drift_mps": 25.0,
             "halo": {"k": 3.0, "ratio": 2.0, "n_points": 12, "seed": 2}}
    tier = build("l1", "facet", facets=[facet], plate_model="3d", flat_radius_m=1e15)
    real = facet_module.ray_paths
    state = {"n": 0}

    def refuse_the_reference(*args, **kw):
        # The three track times trace; the overflight reference, the call after them, is refused.
        state["n"] += 1
        if state["n"] > 3:
            raise ValueError("no ray")
        return real(*args, **kw)

    monkeypatch.setattr(facet_module, "ray_paths", refuse_the_reference)
    e = tier.echoes(STATE, PLAT, np.array([F5]), RNG)
    assert [str(f) for f in e.flags][:1] == ["facet:f1"]
    assert str(e.flags[1]).endswith(";beyond_reflection") and np.isnan(e.group_delay_s[1])
    assert np.isfinite(e.group_delay_s[0])


def test_the_3d_scatter_row_never_takes_a_straight_track_sheet():
    tier = build("l1", "facet", facets=[{"id": "s", "kind": "sheet", "height_m": DEPTH,
                                         "curvature_radius_m": math.inf}])
    with pytest.raises(ValueError, match="flat sheet model"):
        tier._scatter_row(tier.facets[0], F5, 0.0, PLAT, None, STATE)


@pytest.mark.parametrize("name", sorted(p.stem for p in SCRIPTS.glob("wp5_*.py")))
def test_every_wp5_script_run_as_a_program_prints_its_usage_and_exits_cleanly(name, monkeypatch, capsys):
    import runpy

    monkeypatch.setattr(sys, "argv", [f"{name}.py", "--help"])
    with pytest.raises(SystemExit) as stop:
        runpy.run_path(str(SCRIPTS / f"{name}.py"), run_name="__main__")
    assert stop.value.code == 0
    out = capsys.readouterr().out
    assert out.startswith("usage:") and "out" in out
