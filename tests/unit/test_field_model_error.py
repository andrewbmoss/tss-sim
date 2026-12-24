"""The field-model term of the bias budget and its flag (WP6 Phase 3): the table, its lookup and the switch."""

from __future__ import annotations

import math
from pathlib import Path

import numpy as np
import pytest

from tss.interfaces import Ionogram, PlatformState
from tss.l1_propagation.lamination import constant_field, virtual_range_from_laminae_magnetoionic_m
from tss.l4_retrieval import error_budget as eb
from tss.l4_retrieval import field_model_error as fm
from tss.l4_retrieval.bias_table import BiasTable
from tss.l4_retrieval.lamination import LaminationRetrieval

REPO = Path(__file__).resolve().parents[2]
CASES = REPO / "data" / "reference" / "wp6_field_error" / "wp6_field_error_cases.csv"
ALT_S, F0 = 5.0e5, 1.5e6

# -- the table ------------------------------------------------------------------------------------------------


def _toy() -> fm.FieldModelTable:
    return fm.FieldModelTable(theta_deg=(10.0, 40.0, 80.0), total_m=(60.0, 120.0, 20.0), magnitude_m=(40.0, 30.0, 1.0),
                              inclination_m=(45.0, 116.0, 20.0), deepest_m=(100.0, 180.0, 40.0))


def test_the_lookup_is_linear_between_angles_and_held_at_the_ends():
    t = _toy()
    assert fm.field_model_bias_m(25.0, t) == pytest.approx(90.0)
    assert fm.field_model_bias_m(60.0, t) == pytest.approx(70.0)
    assert fm.field_model_bias_m(2.0, t) == 60.0 and fm.field_model_bias_m(89.0, t) == 20.0
    assert fm.field_model_bias_m(40.0, t, column="deepest_m") == 180.0
    assert math.isnan(fm.field_model_bias_m(math.nan, t))


def _case(profile, lat, theta, case, median, deepest=None):
    return {"profile": profile, "lat_deg": str(lat), "theta_deg": str(theta), "case": case, "status": "ok",
            "median_m": str(median), "deepest_m": str(2.0 * median if deepest is None else deepest)}


def test_the_table_is_the_larger_of_plus_and_minus_in_quadrature_and_the_largest_over_profiles():
    rows = []
    for prof, (m, i) in {"a": (30.0, 40.0), "b": (6.0, 8.0)}.items():
        rows += [_case(prof, 40, 35.5, "magnitude+ sd", m), _case(prof, 40, 35.5, "magnitude- sd", -m - 1.0),
                 _case(prof, 40, 35.5, "toward vertical sd", i - 1.0), _case(prof, 40, 35.5, "away from vertical sd", -i),
                 _case(prof, 40, 35.5, "dipole", 1500.0)]
    rows += [_case("a", 0, 63.4, "magnitude+ sd", 1.0), _case("a", 0, 63.4, "magnitude- sd", -1.0),
             _case("a", 0, 63.4, "toward vertical sd", 3.0), _case("a", 0, 63.4, "away from vertical sd", -4.0)]
    t = fm.table_from_study_rows(rows)
    assert t.theta_deg == (35.5, 63.4)                         # sorted by angle
    assert t.total_m[0] == pytest.approx(math.hypot(31.0, 40.0))
    assert t.magnitude_m[0] == 31.0 and t.inclination_m[0] == 40.0
    assert t.total_m[1] == pytest.approx(math.hypot(1.0, 4.0))
    with pytest.raises(ValueError):
        fm.table_from_study_rows(rows, level="ci954")


def test_the_packaged_table_is_the_pinned_study():
    """config/uncertainty/field_model.yaml is written by scripts/make_field_model_table.py and never edited by hand."""
    packaged = fm.load_field_model_table()
    built = fm.table_from_study_rows(fm.read_cases_csv(CASES))
    for k in ("theta_deg", "total_m", "magnitude_m", "inclination_m", "deepest_m"):
        np.testing.assert_allclose(getattr(packaged, k), getattr(built, k), rtol=1e-12)
    assert packaged.level == "sd"
    assert packaged.provenance["study"] == "wp6_field_error" and packaged.provenance["git_dirty"] is False
    assert packaged.provenance["errors"] == {"f_nt": 178.0, "i_deg": 0.29}
    # tens of metres, never more than a few hundred, and smallest with the field across the vertical
    assert 0.0 < min(packaged.total_m) and max(packaged.total_m) < 200.0
    assert packaged.total_m[-1] == min(packaged.total_m) and packaged.theta_deg[-1] > 80.0


# -- in the bias budget ---------------------------------------------------------------------------------------


def _pieces(theta_deg: float = 40.0, *, magnetoionic: bool = True):
    n = 24
    f = F0 * 1.04 ** np.arange(1, n + 1)
    t = 3.0e3 + 9.0e3 * np.abs(np.sin(0.7 * np.arange(n) + 0.3))
    field = constant_field(1.0e6, np.radians(theta_deg))
    r = virtual_range_from_laminae_magnetoionic_m(t, f, F0, ALT_S, field)
    ion = Ionogram(freq_hz=f, virtual_range_m=r[:, None], snr_db=np.full((n, 1), 28.0), modes=("O",),
                   flags={"range_sigma_m": np.full((n, 1), 400.0).tolist(), "sample_quality": np.zeros((n, 1)).tolist(),
                          "tracker": {"priors": {"f_n_hz": F0 * 0.99, "f_n_method": "trace_floor"}}})
    pl = PlatformState(alt_m=ALT_S, lat_deg=0.0, lon_deg=0.0, velocity_ned_mps=np.array([7600.0, 0.0, 0.0]),
                       epoch="2026-01-01T00:00:00Z")
    tier = LaminationRetrieval(magnetoionic=magnetoionic, field=field if magnetoionic else None, lamina_law="linear_f")   # the linear law's tables
    return tier.invert(ion, pl), ion, pl, tier


_BIAS = BiasTable(leading_edge_fraction=0.4, lamina_law_magnitude_m=150.0, provenance={"study": "test"})


def test_off_by_default_the_budget_is_unchanged_bit_for_bit():
    prof, ion, pl, tier = _pieces()
    off = eb.with_uncertainty(prof, ion, pl, l4=tier, bias=True, bias_table=_BIAS)
    lv = off.flags["bias_budget_levels_m"]
    assert np.all(np.asarray(lv["field_model"]) == 0.0)
    others = np.sqrt(np.asarray(off.alt_sigma_m) ** 2 + sum(np.asarray(lv[k]) ** 2 for k in eb.BIAS_TERMS if k != "field_model"))
    assert np.array_equal(np.asarray(off.flags["alt_sigma_total_m"]), others)
    flag = off.flags["field_model"]
    assert flag["theta_deg"] == pytest.approx(40.0) and not flag["in_budget"] and not flag["corrects_profile"]
    assert flag["term_m"] == pytest.approx(fm.field_model_bias_m(40.0, fm.resolve_field_model_table()))


def test_switched_on_the_term_widens_the_total_and_moves_nothing_else():
    prof, ion, pl, tier = _pieces(theta_deg=25.0)
    off = eb.with_uncertainty(prof, ion, pl, l4=tier, bias=True, bias_table=_BIAS)
    on = eb.with_uncertainty(prof, ion, pl, l4=tier, bias=True, bias_table=_BIAS, field_model=True,
                             field_model_table=_toy())
    assert on.flags["field_model"]["in_budget"]
    term = np.asarray(on.flags["bias_budget_levels_m"]["field_model"])
    top = int(np.argmax(np.asarray(on.alt_m)))
    assert term[top] == 0.0
    assert np.all(np.delete(term, top) == pytest.approx(90.0))   # the toy table at 25 deg
    for k in ("alt_m", "ne", "alt_sigma_m", "alt_cov_m2"):
        assert np.array_equal(np.asarray(getattr(on, k)), np.asarray(getattr(off, k))), k
    t_on, t_off = np.asarray(on.flags["alt_sigma_total_m"]), np.asarray(off.flags["alt_sigma_total_m"])
    np.testing.assert_allclose(t_on, np.sqrt(t_off**2 + term**2), rtol=1e-12)
    assert "field_model" in on.flags["bias_common_mode"]


def test_the_term_is_a_magnitude_and_never_enters_the_predicted_bias():
    from tss.studies import wp6_coverage as wc

    assert "field_model" in eb.UNSIGNED_BIAS_TERMS and "field_model" not in wc.SIGNED_TERMS
    n = 4
    lv = {"height_error_m": np.zeros(n), "sigma_range_m": np.full(n, 300.0), "sigma_f0__quad_half_step_m": np.full(n, 200.0),
          "bias_leading_edge_m": np.full(n, -50.0)}
    with_term = {**lv, "bias_field_model_m": np.full(n, 100.0)}
    assert np.array_equal(wc.predicted_bias(lv), wc.predicted_bias(with_term))
    np.testing.assert_allclose(wc.total_sigma(with_term, "quad_half_step") ** 2,
                               wc.total_sigma(lv, "quad_half_step") ** 2 + 100.0**2, rtol=1e-12)


def test_a_field_free_retrieval_has_no_term():
    prof, ion, pl, tier = _pieces(magnetoionic=False)
    on = eb.with_uncertainty(prof, ion, pl, l4=tier, bias=True, bias_table=_BIAS, field_model=True)
    assert not on.flags["field_model"]["magnetoionic"] and on.flags["field_model"]["term_m"] == 0.0
    assert np.all(np.asarray(on.flags["bias_budget_levels_m"]["field_model"]) == 0.0)


def test_a_switch_without_the_bias_budget_changes_nothing():
    prof, ion, pl, tier = _pieces()
    a = eb.with_uncertainty(prof, ion, pl, l4=tier)
    b = eb.with_uncertainty(prof, ion, pl, l4=tier, field_model=True)
    assert np.array_equal(np.asarray(a.alt_sigma_m), np.asarray(b.alt_sigma_m))
    assert not b.flags["field_model"]["in_budget"] and "bias_budget_m" not in b.flags


def test_the_inversions_field_record_survives_the_uncertainty_flag():
    """Code review B-M03: the error flag is merged into ``flags["field_model"]``, not written over it."""
    prof, ion, pl, tier = _pieces(theta_deg=40.0)
    before = dict(prof.flags["field_model"])
    out = eb.with_uncertainty(prof, ion, pl, l4=tier, bias=True, bias_table=_BIAS)
    after = out.flags["field_model"]
    for key, value in before.items():
        assert after[key] == value, key
    assert "model" in after and "field_angle_from_vertical_deg" in after
    assert after["theta_deg"] == pytest.approx(40.0) and "term_m" in after
