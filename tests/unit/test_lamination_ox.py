"""Layer: L1, L4
WP: WP6
Claims: C2
Status: partial
Requirements: SCI-05, SCI-07

The X trace in the layered retrieval (``use_x``, off by default): the joint O and X lamination of
:mod:`tss.l1_propagation.lamination_ox` and the option on :class:`tss.l4_retrieval.lamination.LaminationRetrieval`.

The checks that can fail for a reason: the X row reduces to the O row as the field goes to zero, a round trip through
the forward operator in a field that changes with height, the O-only set reproducing the existing inversion, and a profile
with a known truth (the scene of ``scripts/x_trace_check.py``) whose exact ranges are integrated independently.  The last one
is the regression for the field-gradient error that a gyrofrequency held constant over a lamina gave (5 to 14 km).
"""

from __future__ import annotations

import importlib.util
import pathlib
import sys

import numpy as np
import pytest

from tss.interfaces import Ionogram, PlatformState
from tss.l1_propagation.lamination import lamina_thicknesses_magnetoionic_m
from tss.l1_propagation.lamination_ox import (
    lamina_thicknesses_ox_m,
    lamination_row_mode,
    virtual_range_from_laminae_ox_m,
    x_frequency_hz,
    x_level_hz,
)
from tss.l4_retrieval import LaminationRetrieval
from tss.l4_retrieval.error_budget import with_uncertainty

REPO = pathlib.Path(__file__).resolve().parents[2]


def _script():
    spec = importlib.util.spec_from_file_location("x_trace_check", REPO / "scripts" / "x_trace_check.py")
    mod = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    sys.modules["x_trace_check"] = mod                # a dataclass looks its module up here
    spec.loader.exec_module(mod)
    return mod


@pytest.fixture(scope="module")
def xs():
    return _script()


@pytest.fixture(scope="module")
def scene(xs):
    return xs.Scene(fo_hz=7.0e6, hm_m=300.0e3, h0_m=45.0e3, field=xs.make_field())


@pytest.fixture(scope="module")
def base(xs, scene):
    return xs.exact_ranges(scene, step=0.03)


def test_x_level_and_x_frequency_are_inverses() -> None:
    lv = np.array([0.5e6, 2.0e6, 6.0e6])
    f = x_frequency_hz(lv, 0.9e6)
    np.testing.assert_allclose(x_level_hz(f, 0.9e6), lv, rtol=1e-12)
    assert np.all(f > lv)
    assert np.isnan(x_level_hz(0.8e6, 0.9e6))              # at or below the gyrofrequency there is no X reflection


def test_the_x_row_reduces_to_the_field_free_closed_form_as_the_field_goes_to_zero() -> None:
    lo, up = np.array([1.0e6, 1.2e6]), np.array([1.2e6, 1.5e6])
    fh, th = np.array([1.0, 1.0]), np.array([0.5, 0.5])
    f_k = float(x_frequency_hz(1.5e6, 1.0))
    f_o = float(up[-1])                                                           # the level, which is the field-free sounding frequency
    exact = f_o * (np.arcsin(up / f_o) - np.arcsin(lo / f_o)) / (up - lo)         # the classical lamination coefficient
    np.testing.assert_allclose(lamination_row_mode(f_k, "X", lo, up, fh, th), exact, rtol=1e-5)


def test_an_unknown_mode_is_refused() -> None:
    with pytest.raises(ValueError, match="mode"):
        lamination_row_mode(2.0e6, "Z", np.array([1.0e6]), np.array([2.0e6]), np.array([1.0e5]), np.array([0.3]))


def _inverse_cube_field(theta_deg: float = 30.0, hs_m: float = 1.0e6):
    def field(alt_m):
        h = np.atleast_1d(np.asarray(alt_m, dtype=float))
        return 0.8e6 * ((6.371e6 + hs_m) / (6.371e6 + h)) ** 3, np.full_like(h, np.radians(theta_deg))

    return field


def test_a_round_trip_through_the_forward_operator_in_a_field_that_changes_with_height() -> None:
    fld, hs, f0 = _inverse_cube_field(), 1.0e6, 1.0e6
    rng = np.random.default_rng(4)
    levels = f0 * 1.045 ** np.arange(1, 25)
    is_x = np.arange(24) % 3 == 1
    fh_guess = 1.0e6
    freq = np.where(is_x, x_frequency_hz(levels, fh_guess), levels)           # X frequencies are only approximately on their levels
    r = np.sort(rng.uniform(5.0e5, 2.0e6, 24))
    lam = lamina_thicknesses_ox_m(freq, r, is_x, f0, hs, fld, drop_x_nonpositive=False)     # random ranges: some laminae are negative
    back = virtual_range_from_laminae_ox_m(lam, freq, f0, hs, fld)
    np.testing.assert_allclose(back, r[lam.index], rtol=1e-9)
    assert not lam.skipped


def test_the_order_of_the_input_does_not_matter() -> None:
    fld, hs, f0 = _inverse_cube_field(), 1.0e6, 1.0e6
    rng = np.random.default_rng(5)
    levels = f0 * 1.05 ** np.arange(1, 17)
    is_x = np.arange(16) % 2 == 0
    freq = np.where(is_x, x_frequency_hz(levels, 0.9e6), levels)
    r = np.cumsum(rng.uniform(2.0e4, 6.0e4, 16)) + 3.0e5
    a = lamina_thicknesses_ox_m(freq, r, is_x, f0, hs, fld)
    p = rng.permutation(16)
    b = lamina_thicknesses_ox_m(freq[p], r[p], is_x[p], f0, hs, fld)
    np.testing.assert_allclose(a.thickness_m, b.thickness_m, rtol=1e-10)
    np.testing.assert_allclose(a.level_hz, b.level_hz, rtol=1e-12)


def test_an_o_only_set_is_the_existing_inversion() -> None:
    fld, hs, f0 = _inverse_cube_field(), 1.0e6, 1.0e6
    f = f0 * 1.04 ** np.arange(1, 30)
    r = 3.0e5 + np.cumsum(np.full(29, 4.0e4))
    lam = lamina_thicknesses_ox_m(f, r, np.zeros(29, dtype=bool), f0, hs, fld)
    np.testing.assert_allclose(lam.thickness_m, lamina_thicknesses_magnetoionic_m(r, f, f0, hs, fld), rtol=1e-9)


def test_samples_that_cannot_be_laminae_are_left_out_and_counted() -> None:
    fld, hs, f0 = _inverse_cube_field(), 1.0e6, 1.0e6
    f = np.array([0.5e6, 1.1e6, 1.3e6, 1.3e6, 0.7e6, np.nan, 2.0e6])
    r = np.array([5.0e5, 5.0e5, 6.0e5, 6.0e5, 5.0e5, 5.0e5, 7.0e5])
    is_x = np.array([False, False, False, False, True, False, False])
    lam = lamina_thicknesses_ox_m(f, r, is_x, f0, hs, fld)
    assert lam.skipped["below_start"] == [0]
    assert lam.skipped["x_below_gyro"] == [4]
    assert lam.skipped["not_finite"] == [5]
    assert len(lam.skipped["not_above_previous"]) == 1               # the second of the two samples at 1.3 MHz
    assert lam.n == 3


def test_the_x_trace_reaches_the_peak_where_o_does_not_and_is_as_accurate(xs, scene, base) -> None:
    rng = np.random.default_rng(0)
    s = xs.samples(scene, base, reach_o=0.53, reach_x=0.94, noise_m=0.0, rng=rng)
    o_only = xs.invert(scene, s, use_x=False)
    joint = xs.invert(scene, s, use_x=True)
    assert o_only.level_hz.max() < 0.55 * scene.fo_hz
    assert joint.level_hz.max() > 0.90 * scene.fo_hz
    err, lv = xs.level_errors_m(scene, joint)
    assert np.sqrt(np.mean(err**2)) < 1.5e3
    assert not joint.skipped.get("evanescent")


def test_x_alone_is_as_accurate_as_o_alone_in_a_field_that_changes_with_height(xs, scene, base) -> None:
    """The regression: a gyrofrequency held constant over each lamina made the X-only profile 5 to 14 km wrong here."""
    rng = np.random.default_rng(0)
    s = xs.samples(scene, base, reach_o=0.94, reach_x=0.94, noise_m=0.0, rng=rng)
    s_o, s_x = dict(s), dict(s)
    s_o["x_m"] = np.full_like(s["x_m"], np.nan)
    s_x["o_m"] = np.full_like(s["o_m"], np.nan)
    err_o, _ = xs.level_errors_m(scene, xs.invert(scene, s_o, use_x=False))
    err_x, _ = xs.level_errors_m(scene, xs.invert(scene, s_x, use_x=True))
    assert np.sqrt(np.mean(err_x**2)) < 1.5 * np.sqrt(np.mean(err_o**2)) + 200.0


def test_a_pass_with_the_two_traces_swapped_is_worse_than_the_right_labels(xs, scene, base) -> None:
    rng = np.random.default_rng(0)
    right = xs.invert(scene, xs.samples(scene, base, reach_o=0.53, reach_x=0.94, noise_m=0.0, rng=rng), use_x=True)
    swapped = xs.invert(scene, xs.samples(scene, base, reach_o=0.53, reach_x=0.94, noise_m=0.0, rng=rng, swap_all=True), use_x=True)
    e_right = np.sqrt(np.mean(xs.level_errors_m(scene, right)[0] ** 2))
    e_swapped = np.sqrt(np.mean(xs.level_errors_m(scene, swapped)[0] ** 2))
    assert e_swapped > 5.0 * e_right


# -- the option on the retrieval tier ---------------------------------------------------------------------------------


def _ionogram_from(s, modes=("O", "X")) -> Ionogram:
    cols = [s["o_m"], s["x_m"]][: len(modes)]
    vr = np.column_stack(cols)
    return Ionogram(freq_hz=s["freq_hz"], virtual_range_m=vr, snr_db=np.where(np.isfinite(vr), 25.0, np.nan), modes=modes)


@pytest.fixture(scope="module")
def case(xs, scene, base):
    s = xs.samples(scene, base, reach_o=0.53, reach_x=0.94, noise_m=0.0, rng=np.random.default_rng(0))
    plat = PlatformState(alt_m=scene.hs_m, lat_deg=0.0, lon_deg=0.0, velocity_ned_mps=np.array([7000.0, 0.0, 0.0]),
                         epoch="2026-01-01T00:00:00Z")
    return s, plat, scene.field


def test_use_x_is_off_by_default_and_the_x_column_is_then_ignored(case) -> None:
    s, plat, fld = case
    two = _ionogram_from(s)
    one = _ionogram_from(s, modes=("O",))
    kw = {"magnetoionic": True, "field": fld, "start_plasma_hz": s["f0_hz"]}
    default = LaminationRetrieval(**kw).invert(two, plat)
    explicit = LaminationRetrieval(use_x=False, **kw).invert(two, plat)
    o_alone = LaminationRetrieval(**kw).invert(one, plat)
    np.testing.assert_array_equal(default.alt_m, explicit.alt_m)
    np.testing.assert_array_equal(default.alt_m, o_alone.alt_m)
    assert "x_trace_used" not in default.flags
    assert LaminationRetrieval()._settings()["use_x"] is False


def test_use_x_extends_the_profile_toward_the_peak_and_records_what_it_used(case, scene, xs) -> None:
    s, plat, fld = case
    kw = {"magnetoionic": True, "field": fld, "start_plasma_hz": s["f0_hz"]}
    o = LaminationRetrieval(**kw).invert(_ionogram_from(s), plat)
    j = LaminationRetrieval(use_x=True, **kw).invert(_ionogram_from(s), plat)
    assert j.flags["x_trace_used"] is True
    assert j.flags["x_laminae"] > 0 and j.flags["o_laminae"] > 0
    assert j.flags["n_laminae"] == j.flags["x_laminae"] + j.flags["o_laminae"]
    assert j.flags["top_plasma_frequency_hz"] > 0.9 * scene.fo_hz
    assert j.flags["lowest_retrieved_alt_m"] < o.flags["lowest_retrieved_alt_m"] - 20.0e3
    assert np.all(np.diff(j.alt_m) > 0.0)
    # the density at each retrieved height is the plasma frequency of its level, not the sounding frequency
    err = j.alt_m[1:] - scene.height_of_level(np.sqrt(j.ne[1:]) * 8.98)
    assert np.max(np.abs(err)) < 2.0e3


def test_use_x_without_an_x_column_inverts_from_o_and_says_so(case) -> None:
    s, plat, fld = case
    kw = {"magnetoionic": True, "field": fld, "start_plasma_hz": s["f0_hz"]}
    j = LaminationRetrieval(use_x=True, **kw).invert(_ionogram_from(s, modes=("O",)), plat)
    o = LaminationRetrieval(lamina_law="linear_f", **kw).invert(_ionogram_from(s, modes=("O",)), plat)   # use_x is the linear law's
    np.testing.assert_array_equal(j.alt_m, o.alt_m)
    assert "no column labelled X" in j.flags["x_trace_note"]


def test_use_x_has_its_guard_rails(case) -> None:
    s, plat, fld = case
    with pytest.raises(ValueError, match="magnetoionic"):
        LaminationRetrieval(use_x=True)
    with pytest.raises(ValueError, match="default lamina law"):
        LaminationRetrieval(use_x=True, magnetoionic=True, lamina_law="jackson")
    j = LaminationRetrieval(use_x=True, magnetoionic=True, field=fld, start_plasma_hz=s["f0_hz"]).invert(_ionogram_from(s), plat)
    with pytest.raises(ValueError, match="O trace only"):
        with_uncertainty(j, _ionogram_from(s), plat, l4=LaminationRetrieval(use_x=True, magnetoionic=True, field=fld,
                                                                            start_plasma_hz=s["f0_hz"]))


def test_x_samples_above_the_stop_level_are_left_out(xs, scene, base) -> None:
    s = xs.samples(scene, base, reach_o=0.53, reach_x=0.94, noise_m=0.0, rng=np.random.default_rng(0))
    fo, ro = np.isfinite(s["o_m"]), np.isfinite(s["x_m"])
    f_all = np.concatenate((s["freq_hz"][fo], s["freq_hz"][ro]))
    r_all = np.concatenate((s["o_m"][fo], s["x_m"][ro]))
    is_x = np.concatenate((np.zeros(int(fo.sum()), dtype=bool), np.ones(int(ro.sum()), dtype=bool)))
    stop = 0.8 * scene.fo_hz
    lam = lamina_thicknesses_ox_m(f_all, r_all, is_x, s["f0_hz"], scene.hs_m, scene.field, x_max_level_hz=stop)
    assert lam.level_hz[lam.is_x].max() <= stop
    assert len(lam.skipped["above_max_level"]) > 0
    free = lamina_thicknesses_ox_m(f_all, r_all, is_x, s["f0_hz"], scene.hs_m, scene.field)
    assert free.level_hz.max() > stop


def test_the_retrieval_stops_the_x_trace_at_the_trackers_cusp(case) -> None:
    s, plat, fld = case
    ig = _ionogram_from(s)
    ig = Ionogram(freq_hz=ig.freq_hz, virtual_range_m=ig.virtual_range_m, snr_db=ig.snr_db, modes=ig.modes,
                  flags={"tracker": {"cusp": {"fo_hz": 5.0e6}}})
    kw = {"magnetoionic": True, "field": fld, "start_plasma_hz": s["f0_hz"], "use_x": True}
    stopped = LaminationRetrieval(**kw).invert(ig, plat)
    free = LaminationRetrieval(x_stop_frac=None, **kw).invert(ig, plat)
    assert stopped.flags["x_stop_hz"] == pytest.approx(0.97 * 5.0e6)
    assert stopped.flags["x_laminae"] < free.flags["x_laminae"]
    with pytest.raises(ValueError, match="x_stop_frac"):
        LaminationRetrieval(use_x=True, magnetoionic=True, x_stop_frac=-1.0)


def test_an_x_sample_that_needs_a_negative_lamina_is_dropped_and_an_o_sample_is_not() -> None:
    fld, hs, f0 = _inverse_cube_field(), 1.0e6, 1.0e6
    levels = f0 * 1.05 ** np.arange(1, 13)
    is_x = np.arange(12) == 6
    freq = np.where(is_x, x_frequency_hz(levels, 0.9e6), levels)
    r = 3.0e5 + 4.0e4 * np.arange(12)
    r[6] = r[5] - 3.0e5                               # the X sample's range falls: its lamina would be negative
    r[9] = r[8] - 3.0e5                               # the same for an O sample
    lam = lamina_thicknesses_ox_m(freq, r, is_x, f0, hs, fld)
    assert lam.skipped["x_nonpositive"] == [6]
    assert 9 in lam.index and np.count_nonzero(lam.thickness_m <= 0.0) >= 1
    keep = lamina_thicknesses_ox_m(freq, r, is_x, f0, hs, fld, drop_x_nonpositive=False)
    assert 6 in keep.index
