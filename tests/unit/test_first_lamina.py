"""The bias term and the flag of a wide first lamina (WP6 first-lamina plan, step 2, Option B).

The term comes from the step-1 synthetic sweep (``data/reference/wp6_first_lamina``), is zero at ``f1 / f0`` of
1.1 or less, is positive (the levels under a wide first lamina are too high), and enters the bias budget only
with its switch.  The flag marks ``f1 / f0`` of 1.2 or more.  Profiles under 1.1 are unchanged bit for bit,
and no profile is corrected.
"""

from __future__ import annotations

import math
from pathlib import Path

import numpy as np
import pytest

from tss.interfaces import Ionogram, PlatformState
from tss.l1_propagation.lamination import (
    constant_field,
    lamina_thicknesses_m,
    virtual_range_from_laminae_magnetoionic_m,
)
from tss.l4_retrieval import error_budget as eb
from tss.l4_retrieval import first_lamina as fl
from tss.l4_retrieval.bias_table import BiasTable
from tss.l4_retrieval.lamination import LaminationRetrieval

REPO = Path(__file__).resolve().parents[2]
SYNTH = REPO / "data" / "reference" / "wp6_first_lamina" / "wp6_first_lamina_synthetic.csv"
ALT_S, F0 = 5.0e5, 1.5e6


def _rows() -> list[dict]:
    return fl.read_synthetic_csv(SYNTH)


def _row(profile: str, target: float, grid: str = "topist") -> dict:
    return next(r for r in _rows() if r["profile"] == profile and r["grid"] == grid and float(r["ratio_target"]) == target)


# -- the table -----------------------------------------------------------------------------


def test_the_term_is_the_synthetic_sweep_less_its_ratio_one_row():
    t = fl.table_from_synthetic_rows(_rows())
    for shape, name in (("h500", "exp_1400km_wide"), ("h150", "exp_800km")):
        base = _row(name, 1.0)
        for target in (1.2, 1.4, 1.6, 1.8, 2.0, 2.5, 3.0):
            r = _row(name, target)
            ratio = float(r["ratio_actual"])
            first, _ = fl.first_lamina_bias_m(ratio, t, shape=shape, level_rule="first_level")
            med, _ = fl.first_lamina_bias_m(ratio, t, shape=shape, level_rule="profile_median")
            assert first == pytest.approx(float(r["err_first_m"]) - float(base["err_first_m"]), rel=1e-12)
            assert med == pytest.approx(float(r["err_median_m"]) - float(base["err_median_m"]), rel=1e-12)


def test_the_documented_values_at_a_ratio_of_two():
    """The figures quoted in docs/error-budget.md: about +78 km (H 500 km) and +25 km (H 150 km) at the first level."""
    t = fl.load_first_lamina_table()
    assert fl.first_lamina_bias_m(2.0, t, shape="h500")[0] == pytest.approx(78.2e3, abs=0.5e3)
    assert fl.first_lamina_bias_m(2.0, t, shape="h150")[0] == pytest.approx(25.0e3, abs=0.5e3)


def test_the_packaged_table_is_the_pinned_sweep():
    """config/uncertainty/first_lamina.yaml is written by scripts/make_first_lamina_table.py and never edited by hand."""
    packaged = fl.load_first_lamina_table()
    built = fl.table_from_synthetic_rows(_rows())
    assert packaged.shape == "h500" and packaged.level_rule == "first_level"
    assert packaged.ratio_zero == 1.1 and packaged.ratio_wide == 1.2
    for s in ("h150", "h500"):
        np.testing.assert_allclose(packaged.ratio[s], built.ratio[s], rtol=1e-12)
        np.testing.assert_allclose(packaged.first_level_m[s], built.first_level_m[s], rtol=1e-12)
        np.testing.assert_allclose(packaged.profile_median_m[s], built.profile_median_m[s], rtol=1e-12)
    assert packaged.provenance["study"] == "wp6_first_lamina"
    assert packaged.provenance["git_commit"].startswith("e7c0ddb")


def test_zero_at_and_below_1p1_and_positive_and_rising_above():
    t = fl.load_first_lamina_table()
    for r in (0.9, 1.0, 1.05, 1.0999, 1.1):
        assert fl.first_lamina_bias_m(r, t)[0] == 0.0
    grid = np.linspace(1.1001, 3.0, 200)
    for shape in ("h150", "h500"):
        for rule in fl.LEVEL_RULES:
            v = np.array([fl.first_lamina_bias_m(r, t, shape=shape, level_rule=rule)[0] for r in grid])
            assert np.all(v > 0.0)
            assert np.all(np.diff(v) > 0.0)


def test_the_first_level_rule_is_the_larger_and_the_500_km_shape_the_upper():
    t = fl.load_first_lamina_table()
    for r in (1.2, 1.5, 2.0, 2.8):
        first = fl.first_lamina_bias_m(r, t, shape="h500", level_rule="first_level")[0]
        assert first > fl.first_lamina_bias_m(r, t, shape="h500", level_rule="profile_median")[0]
        assert first > fl.first_lamina_bias_m(r, t, shape="h150", level_rule="first_level")[0]


def test_above_the_table_the_term_is_extrapolated_and_says_so():
    t = fl.load_first_lamina_table()
    v3, e3 = fl.first_lamina_bias_m(3.0, t)
    v4, e4 = fl.first_lamina_bias_m(4.0, t)
    assert not e3 and e4 and v4 > v3
    assert math.isnan(fl.first_lamina_bias_m(float("nan"), t)[0])


def test_the_first_level_bias_scales_with_the_scale_height():
    """Divided by the scale height, the first-level curve is nearly one curve (the shape argument of the docs)."""
    for target in (2.0, 3.0):
        per_h = [(float(_row(n, target)["err_first_m"]) - float(_row(n, 1.0)["err_first_m"])) / h
                 for n, h in (("exp_800km", 150e3), ("exp_1400km", 200e3), ("exp_1400km_wide", 500e3))]
        assert max(per_h) / min(per_h) < 1.08


def test_the_closed_form_of_one_linear_lamina_on_an_exponential():
    """Field free: a linear lamina from f0 to f1 = r f0 on an exponential of scale height H is too thin by
    2 H [ln r - (r - 1) arccosh(r) / (r arccos(1 / r))]."""
    h, f0 = 500e3, 1.2e6
    for r in (1.2, 2.0, 3.0):
        p_virtual = 2.0 * h * math.acosh(r)     # the group path to the f1 level of the exponential
        t = float(lamina_thicknesses_m(np.array([p_virtual]), np.array([r * f0]), f0)[0])
        depth = 2.0 * h * math.log(r)
        closed = 2.0 * h * (math.log(r) - (r - 1.0) * math.acosh(r) / (r * math.acos(1.0 / r)))
        assert depth - t == pytest.approx(closed, rel=1e-6)
        assert closed > 0.0


# -- the flag ------------------------------------------------------------------------------


def test_the_flag_marks_a_ratio_of_1p2_or_more():
    t = fl.load_first_lamina_table()
    assert fl.first_lamina_flag(1.0e6, 1.2e6, t, in_budget=False)["wide"]
    assert not fl.first_lamina_flag(1.0e6, 1.1999e6, t, in_budget=False)["wide"]
    f = fl.first_lamina_flag(1.0e6, 2.0e6, t, in_budget=True)
    assert f["ratio"] == pytest.approx(2.0) and f["in_budget"] and not f["corrects_profile"]
    assert f["term_m"] == f["term_first_level_m"]["h500"] > f["term_first_level_m"]["h150"] > 0.0
    assert set(f["term_profile_median_m"]) == {"h150", "h500"}
    none = fl.first_lamina_flag(1.0e6, float("nan"), t, in_budget=False)
    assert not none["wide"] and math.isnan(none["ratio"])


# -- in the bias budget --------------------------------------------------------------------


def _pieces(start: float | None):
    n = 24
    f = F0 * 1.04 ** np.arange(1, n + 1)
    t = 3.0e3 + 9.0e3 * np.abs(np.sin(0.7 * np.arange(n) + 0.3))
    field = constant_field(1.0e6, np.radians(40.0))
    r = virtual_range_from_laminae_magnetoionic_m(t, f, F0, ALT_S, field)
    ion = Ionogram(freq_hz=f, virtual_range_m=r[:, None], snr_db=np.full((n, 1), 28.0), modes=("O",),
                   flags={"range_sigma_m": np.full((n, 1), 400.0).tolist(), "sample_quality": np.zeros((n, 1)).tolist(),
                          "tracker": {"priors": {"f_n_hz": F0 * 0.99, "f_n_method": "trace_floor"}}})
    pl = PlatformState(alt_m=ALT_S, lat_deg=0.0, lon_deg=0.0, velocity_ned_mps=np.array([7600.0, 0.0, 0.0]),
                       epoch="2026-01-01T00:00:00Z")
    tier = LaminationRetrieval(magnetoionic=True, field=field, start_plasma_hz=start, lamina_law="linear_f")   # first_lamina.yaml is the linear law's
    return tier.invert(ion, pl), ion, pl, tier


_TABLE = BiasTable(leading_edge_fraction=0.4, lamina_law_magnitude_m=150.0, provenance={"study": "test"})


def _numbers(p) -> dict:
    out = {"alt_m": np.asarray(p.alt_m), "ne": np.asarray(p.ne), "alt_sigma_m": np.asarray(p.alt_sigma_m),
           "ne_sigma": np.asarray(p.ne_sigma), "alt_cov_m2": np.asarray(p.alt_cov_m2),
           "alt_sigma_total_m": np.asarray(p.flags["alt_sigma_total_m"])}
    out |= {f"bias_{k}": np.asarray(v) for k, v in p.flags["bias_budget_levels_m"].items() if k != "first_lamina"}
    return out


def test_under_1p1_a_profile_is_unchanged_bit_for_bit_by_the_switch():
    prof, ion, pl, tier = _pieces(start=None)          # the onboard start, f1 / f0 = 1.04 / 0.99
    off = eb.with_uncertainty(prof, ion, pl, l4=tier, bias=True, bias_table=_TABLE)
    on = eb.with_uncertainty(prof, ion, pl, l4=tier, bias=True, bias_table=_TABLE, first_lamina=True)
    assert off.flags["first_lamina"]["ratio"] < 1.1
    a, b = _numbers(off), _numbers(on)
    assert a.keys() == b.keys()
    for k in a:
        assert np.array_equal(a[k], b[k]), k
    assert np.all(np.asarray(on.flags["bias_budget_levels_m"]["first_lamina"]) == 0.0)
    assert on.flags["bias_budget_m"]["first_lamina"] == 0.0
    assert on.flags["first_lamina"]["term_m"] == 0.0 and not on.flags["first_lamina"]["wide"]


def test_the_total_without_the_term_is_the_seven_term_total_bit_for_bit():
    """Appending a zero term changes no sum: the total is what the seven terms give."""
    prof, ion, pl, tier = _pieces(start=None)
    out = eb.with_uncertainty(prof, ion, pl, l4=tier, bias=True, bias_table=_TABLE)
    lv = out.flags["bias_budget_levels_m"]
    seven = np.sqrt(np.asarray(out.alt_sigma_m) ** 2 + sum(np.asarray(lv[k]) ** 2 for k in eb.BIAS_TERMS if k != "first_lamina"))
    assert np.array_equal(np.asarray(out.flags["alt_sigma_total_m"]), seven)


def test_a_wide_first_lamina_is_flagged_and_enters_the_budget_only_with_the_switch():
    prof, ion, pl, tier = _pieces(start=F0 / 1.5)     # an in-situ start 1.5 times under the first echo
    off = eb.with_uncertainty(prof, ion, pl, l4=tier, bias=True, bias_table=_TABLE)
    on = eb.with_uncertainty(prof, ion, pl, l4=tier, bias=True, bias_table=_TABLE, first_lamina=True)
    flag = off.flags["first_lamina"]
    assert flag["wide"] and flag["ratio"] == pytest.approx(1.04 * 1.5, rel=1e-9)
    assert flag["term_m"] > 0.0 and not flag["in_budget"] and on.flags["first_lamina"]["in_budget"]
    assert np.all(np.asarray(off.flags["bias_budget_levels_m"]["first_lamina"]) == 0.0)
    term = np.asarray(on.flags["bias_budget_levels_m"]["first_lamina"])
    top = int(np.argmax(np.asarray(on.alt_m)))
    assert term[top] == 0.0                              # the spacecraft point is exact
    assert np.all(np.delete(term, top) == pytest.approx(flag["term_m"]))
    # the estimate and its random sigma do not move; the total grows
    for k in ("alt_m", "ne", "alt_sigma_m", "alt_cov_m2"):
        assert np.array_equal(np.asarray(getattr(on, k)), np.asarray(getattr(off, k))), k
    t_on, t_off = np.asarray(on.flags["alt_sigma_total_m"]), np.asarray(off.flags["alt_sigma_total_m"])
    assert np.all(t_on >= t_off) and np.all(np.delete(t_on, top) > np.delete(t_off, top))
    np.testing.assert_allclose(t_on, np.sqrt(t_off**2 + term**2), rtol=1e-12)


def test_the_flag_is_written_without_the_bias_budget():
    prof, ion, pl, tier = _pieces(start=F0 / 1.5)
    out = eb.with_uncertainty(prof, ion, pl, l4=tier)
    assert out.flags["first_lamina"]["wide"] and not out.flags["first_lamina"]["in_budget"]
    assert "bias_budget_m" not in out.flags


def test_a_switch_without_the_bias_budget_changes_nothing():
    prof, ion, pl, tier = _pieces(start=F0 / 1.5)
    a = eb.with_uncertainty(prof, ion, pl, l4=tier)
    b = eb.with_uncertainty(prof, ion, pl, l4=tier, first_lamina=True)
    assert np.array_equal(np.asarray(a.alt_sigma_m), np.asarray(b.alt_sigma_m))
    assert not b.flags["first_lamina"]["in_budget"]


def test_coverage_reads_levels_that_predate_the_term():
    from tss.studies import wp6_coverage as wc

    n = 5
    lv = {"height_error_m": np.linspace(-1e3, 1e3, n), "sigma_range_m": np.full(n, 300.0),
          "sigma_f0__quad_half_step_m": np.full(n, 200.0)}
    lv |= {f"bias_{t}_m": np.full(n, 100.0 * (i + 1)) for i, t in enumerate(eb.BIAS_TERMS) if t != "first_lamina"}
    with_zero = {**lv, "bias_first_lamina_m": np.zeros(n)}
    assert np.array_equal(wc.total_sigma(lv, "quad_half_step"), wc.total_sigma(with_zero, "quad_half_step"))
    assert np.array_equal(wc.predicted_bias(lv), wc.predicted_bias(with_zero))
