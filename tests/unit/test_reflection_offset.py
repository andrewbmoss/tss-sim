"""The reflection-point offset of a retrieved profile, and the gradient term of the bias budget (WP6 Phase 4).

The flag ``reflection_offset_m`` says where each retrieved level reflected relative to the point beneath the
spacecraft (north and east, ordinary wave).  It is off unless the switch is on, it never moves a level (reporting
only: whether to apply it is Andrew's decision at WP6 G3), and the bound it gives for a tilted isodensity surface
enters the budget only with the same switch, as an unsigned term like ``field_model``.
"""

from __future__ import annotations

import math

import numpy as np
import pytest

from tss.constants import plasma_frequency
from tss.interfaces import Ionogram, PlatformState
from tss.l0_ionosphere import geomag
from tss.l1_propagation import magnetoionic as mi
from tss.l1_propagation.lamination import constant_field, virtual_range_from_laminae_magnetoionic_m
from tss.l4_retrieval import error_budget as eb
from tss.l4_retrieval import lateral_offset as lo
from tss.l4_retrieval.bias_table import BiasTable
from tss.l4_retrieval.lamination import LaminationRetrieval

ALT_S, F0 = 5.0e5, 1.5e6
EPOCH = "2026-01-01T00:00:00Z"


def _pieces(lat_deg: float = 45.0, *, theta_deg: float = 40.0):
    n = 24
    f = F0 * 1.04 ** np.arange(1, n + 1)
    t = 3.0e3 + 9.0e3 * np.abs(np.sin(0.7 * np.arange(n) + 0.3))
    field = constant_field(1.0e6, np.radians(theta_deg))
    r = virtual_range_from_laminae_magnetoionic_m(t, f, F0, ALT_S, field)
    ion = Ionogram(freq_hz=f, virtual_range_m=r[:, None], snr_db=np.full((n, 1), 28.0), modes=("O",),
                   flags={"range_sigma_m": np.full((n, 1), 400.0).tolist(), "sample_quality": np.zeros((n, 1)).tolist(),
                          "tracker": {"priors": {"f_n_hz": F0 * 0.99, "f_n_method": "trace_floor"}}})
    pl = PlatformState(alt_m=ALT_S, lat_deg=lat_deg, lon_deg=-100.0, velocity_ned_mps=np.array([7600.0, 0.0, 0.0]),
                       epoch=EPOCH)
    tier = LaminationRetrieval(magnetoionic=True, field=field, lamina_law="linear_f")   # the tables are the linear law's
    return tier.invert(ion, pl), ion, pl, tier


_BIAS = BiasTable(leading_edge_fraction=0.4, lamina_law_magnitude_m=150.0, provenance={"study": "test"})


def test_the_gradient_bound_is_offset_times_the_tangent_of_the_tilt():
    along = np.array([0.0, -20.0e3, 40.0e3, np.nan])
    out = lo.gradient_bias_m(along, 3.0)
    assert out[0] == 0.0 and out[1] == pytest.approx(20.0e3 * math.tan(math.radians(3.0)))
    assert out[2] == pytest.approx(40.0e3 * math.tan(math.radians(3.0))) and out[3] == 0.0   # a missing offset adds nothing
    assert np.all(lo.gradient_bias_m(along, 0.0) == 0.0)
    assert np.all(out >= 0.0)                                                                # a magnitude
    with pytest.raises(ValueError):
        lo.gradient_bias_m(along, -1.0)
    assert lo.TILTS_DEG == (0.5, 1.0, 2.0, 3.0, 5.0, 10.0)
    assert lo.DEFAULT_TILT_DEG == 10.0 and lo.DEFAULT_TILT_DEG in lo.TILTS_DEG                # Andrew, 26 December 2026


def test_the_default_tilt_is_the_one_the_budget_and_the_flag_use_when_none_is_given():
    prof, ion, pl, tier = _pieces()
    on = eb.with_uncertainty(prof, ion, pl, l4=tier, bias=True, bias_table=_BIAS, lateral_offset=True)
    assert on.flags["reflection_offset_m"]["tilt_deg"] == lo.DEFAULT_TILT_DEG == 10.0
    two = eb.with_uncertainty(prof, ion, pl, l4=tier, bias=True, bias_table=_BIAS, lateral_offset=True, lateral_tilt_deg=1.0)
    ratio = np.nanmax(np.asarray(on.flags["bias_budget_levels_m"]["lateral_gradient"])) / np.nanmax(
        np.asarray(two.flags["bias_budget_levels_m"]["lateral_gradient"]))
    assert ratio == pytest.approx(math.tan(math.radians(10.0)) / math.tan(math.radians(1.0)))


def test_the_offset_of_a_profile_matches_the_direct_integral_at_each_level():
    prof, _, pl, _ = _pieces(lat_deg=45.0)
    off = lo.reflection_offset(prof, pl)
    alt = np.asarray(prof.alt_m, dtype=float)
    ne = np.asarray(prof.ne, dtype=float)
    b, _ = geomag.field_ned_t(pl.lat_deg, pl.lon_deg, alt, pl.epoch, prefer="auto")
    top = int(np.argmax(alt))
    assert off["along_m"][top] == 0.0 and off["north_m"][top] == 0.0 and off["east_m"][top] == 0.0
    for i in (0, 3, 10, top - 1):
        f_i = float(plasma_frequency(ne[i])) * (1.0 - 1.0e-9)
        want = mi.lateral_offset_ne_m(np.array([f_i]), alt, ne, b, mode="O")[0]
        assert off["north_m"][i] == pytest.approx(want[0], rel=1e-6, abs=1e-3)
        assert off["east_m"][i] == pytest.approx(want[1], rel=1e-6, abs=1e-3)
        assert math.hypot(off["north_m"][i], off["east_m"][i]) == pytest.approx(abs(off["along_m"][i]), rel=1e-3)   # the declination barely turns along the path


def test_the_ordinary_offset_is_equatorward_in_both_hemispheres():
    for lat in (45.0, -45.0):
        prof, _, pl, _ = _pieces(lat_deg=lat)
        off = lo.reflection_offset(prof, pl)
        alt = np.asarray(prof.alt_m, dtype=float)
        order = np.argsort(-alt)                                # from the spacecraft downward
        north = np.asarray(off["north_m"])[order]
        assert np.all(np.isfinite(north))
        assert np.all(np.sign(north[1:]) == -np.sign(lat))      # toward the equator
        assert np.all(np.abs(north[1:]) > 1.0e3)


def test_off_by_default_no_flag_and_the_budget_is_unchanged_bit_for_bit():
    prof, ion, pl, tier = _pieces()
    off = eb.with_uncertainty(prof, ion, pl, l4=tier, bias=True, bias_table=_BIAS)
    assert "reflection_offset_m" not in off.flags
    lv = off.flags["bias_budget_levels_m"]
    assert np.all(np.asarray(lv["lateral_gradient"]) == 0.0)
    others = np.sqrt(np.asarray(off.alt_sigma_m) ** 2 + sum(np.asarray(lv[k]) ** 2 for k in eb.BIAS_TERMS if k != "lateral_gradient"))
    assert np.array_equal(np.asarray(off.flags["alt_sigma_total_m"]), others)


def test_switched_on_the_flag_is_written_and_the_term_widens_the_total_only():
    prof, ion, pl, tier = _pieces()
    off = eb.with_uncertainty(prof, ion, pl, l4=tier, bias=True, bias_table=_BIAS)
    on = eb.with_uncertainty(prof, ion, pl, l4=tier, bias=True, bias_table=_BIAS, lateral_offset=True, lateral_tilt_deg=2.0)
    flag = on.flags["reflection_offset_m"]
    assert flag["mode"] == "O" and flag["applied"] is False and flag["corrects_profile"] is False
    assert flag["in_budget"] is True and flag["tilt_deg"] == 2.0
    n = np.asarray(prof.alt_m).size
    for k in ("north_m", "east_m", "along_m"):
        assert len(flag[k]) == n
    term = np.asarray(on.flags["bias_budget_levels_m"]["lateral_gradient"])
    np.testing.assert_allclose(term, np.abs(np.asarray(flag["along_m"])) * math.tan(math.radians(2.0)), rtol=1e-12)
    assert term.max() > 0.0
    for k in ("alt_m", "ne", "alt_sigma_m", "alt_cov_m2"):                  # reporting only: no level moves
        assert np.array_equal(np.asarray(getattr(on, k)), np.asarray(getattr(off, k))), k
    t_on, t_off = np.asarray(on.flags["alt_sigma_total_m"]), np.asarray(off.flags["alt_sigma_total_m"])
    np.testing.assert_allclose(t_on, np.sqrt(t_off**2 + term**2), rtol=1e-12)
    assert "lateral_gradient" not in on.flags["bias_common_mode"]           # a tilt is not repeated on a second pass


def test_the_flag_alone_leaves_the_budget_alone():
    """With the switch on but no bias budget requested, the flag is written and no total sigma is."""
    prof, ion, pl, tier = _pieces()
    on = eb.with_uncertainty(prof, ion, pl, l4=tier, lateral_offset=True)
    assert on.flags["reflection_offset_m"]["in_budget"] is False
    assert "alt_sigma_total_m" not in on.flags


def test_the_term_is_a_magnitude_and_never_enters_the_predicted_bias():
    from tss.studies import wp6_coverage as wc

    assert "lateral_gradient" in eb.UNSIGNED_BIAS_TERMS and "lateral_gradient" not in wc.SIGNED_TERMS
    n = 4
    lv = {"height_error_m": np.zeros(n), "sigma_range_m": np.full(n, 300.0), "sigma_f0__quad_half_step_m": np.full(n, 200.0),
          "bias_leading_edge_m": np.full(n, -50.0)}
    with_term = {**lv, "bias_lateral_gradient_m": np.full(n, 100.0)}
    assert np.array_equal(wc.predicted_bias(lv), wc.predicted_bias(with_term))


def test_a_horizontal_field_gives_no_offset_and_a_given_field_is_used():
    """At the dip equator the field is horizontal and the ray is not deviated; the field can be handed in."""
    prof, _, pl, _ = _pieces()
    n = np.asarray(prof.alt_m).size
    horizontal = np.vstack([np.full(n, 3.0e-5), np.zeros(n), np.zeros(n)])
    assert np.all(lo.reflection_offset(prof, pl, field_ned_t=horizontal)["along_m"] == 0.0)
    tilted = np.vstack([np.full(n, 2.0e-5), np.zeros(n), np.full(n, 3.0e-5)])
    assert np.nanmax(np.abs(lo.reflection_offset(prof, pl, field_ned_t=tilted)["along_m"])) > 1.0e3
    with pytest.raises(ValueError):
        lo.reflection_offset(prof, pl, field_ned_t=np.zeros((3, n + 1)))
