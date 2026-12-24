"""Layer: L1
WP: WP6
Claims: C2
Status: implemented
Requirements: SCI-05, SCI-07

Jackson's lamina laws (``log`` and ``jackson``), the optional alternatives to plasma frequency
linear in height.  The checks are the ones that can fail for a reason: a round trip through the
forward operator, an exact closed-form profile the law must reproduce, a profile it must not
reproduce exactly (the default law's error is the reference), and the guard rails.
"""

from __future__ import annotations

import numpy as np
import pytest

from tss.l1_propagation.lamination import (
    LAMINA_LAWS,
    constant_field,
    lamina_thicknesses_magnetoionic_law_m,
    lamina_thicknesses_magnetoionic_m,
    virtual_range_from_laminae_law_m,
)
from tss.l1_propagation.magnetoionic import group_index

_GX, _GW = np.polynomial.legendre.leggauss(300)


def _exact_range_m(h_of_f, dh_dfn, f0, fk, f_h, theta):
    """Exact ordinary-wave group range of a profile, by the substitution f_N = f sin(phi)."""
    p0, p1 = np.arcsin(f0 / fk), np.pi / 2
    phi = 0.5 * (p1 + p0) + 0.5 * (p1 - p0) * _GX
    fn = fk * np.sin(phi)
    mu = group_index(np.sin(phi) ** 2, f_h / fk, theta, "O")
    return float(np.sum(mu * np.cos(phi) * dh_dfn(fn) * fk * _GW) * 0.5 * (p1 - p0))


def test_laws_are_named() -> None:
    assert LAMINA_LAWS == ("linear_f", "log", "jackson")


@pytest.mark.parametrize("law", ["log", "jackson"])
def test_forward_and_inverse_round_trip(law: str) -> None:
    f0 = 1.0e6
    f = f0 * 1.04 ** np.arange(1, 31)
    n = f.size
    rng = np.random.default_rng(3)
    span = np.log(f / np.concatenate(([f0], f[:-1])))
    a = np.empty(n)
    b = np.zeros(n)
    a[0] = 3.0e5
    for k in range(1, n):
        b[k] = rng.uniform(-0.1, 0.5) * 1.0e5 if law == "jackson" else 0.0
        a[k] = a[k - 1] + 2.0 * b[k - 1] * span[k - 1] if law == "jackson" else 3.0e5 * rng.uniform(0.7, 1.3)
    field = constant_field(0.7e6, np.radians(35.0))
    r = virtual_range_from_laminae_law_m(a, b, f, f0, 1.0e6, field)
    t, a2, b2 = lamina_thicknesses_magnetoionic_law_m(r, f, f0, 1.0e6, field, law)
    np.testing.assert_allclose(a2, a, rtol=1e-8)
    np.testing.assert_allclose(b2, b, rtol=1e-6, atol=1e-3)
    np.testing.assert_allclose(t, a * span + b * span**2, rtol=1e-8)


@pytest.mark.parametrize("law", ["log", "jackson"])
def test_exponential_topside_is_reproduced(law: str) -> None:
    """Height linear in ln f_N is an exponential density, so both laws are exact for it.

    The field is held constant in height, in the exact range and in the inversion alike, so the
    only error left is the quadrature.
    """
    f0, hs, h_scale = 1.0e6, 1.4e6, 5.0e5
    f = 2.0 * f0 * 1.01 ** np.arange(0, 60)
    field = constant_field(0.7e6, 0.6)
    r = np.array([
        _exact_range_m(lambda x: hs - 2 * h_scale * np.log(x / f0), lambda x: 2 * h_scale / x, f0, fk, 0.7e6, 0.6)
        for fk in f
    ])
    t, _, _ = lamina_thicknesses_magnetoionic_law_m(r, f, f0, hs, field, law)
    z = hs - np.cumsum(t)
    z_true = hs - 2 * h_scale * np.log(f / f0)
    assert np.max(np.abs(z - z_true)) < 1.0      # metres


def test_default_law_is_wrong_on_the_same_exponential_by_tens_of_kilometres() -> None:
    f0, hs, h_scale = 1.0e6, 1.4e6, 5.0e5
    f = 2.0 * f0 * 1.01 ** np.arange(0, 60)
    field = constant_field(0.7e6, 0.6)
    r = np.array([
        _exact_range_m(lambda x: hs - 2 * h_scale * np.log(x / f0), lambda x: 2 * h_scale / x, f0, fk, 0.7e6, 0.6)
        for fk in f
    ])
    t = lamina_thicknesses_magnetoionic_m(r, f, f0, hs, field)
    z_true = hs - 2 * h_scale * np.log(f / f0)
    assert (hs - np.cumsum(t) - z_true)[0] > 5.0e4   # +64 km at the first level, as the docs say


def test_jackson_law_beats_log_law_where_density_is_not_exponential() -> None:
    """A Chapman topside curves; the parabolic law follows it and the log law lags."""
    hm, h_scale, fo, hs = 3.0e5, 8.0e4, 8.0e6, 9.0e5
    hh = np.linspace(hm, hm + 25 * h_scale, 200001)
    z = (hh - hm) / h_scale
    fn_grid = fo * np.exp(0.25 * (1 - z - np.exp(-z)))
    h_of_f = lambda x: np.interp(x, fn_grid[::-1], hh[::-1])         # noqa: E731

    def dh(x):
        e = 1e-5 * x
        return (h_of_f(x - e) - h_of_f(x + e)) / (2 * e)

    f0 = float(np.interp(hs, hh, fn_grid))
    f = 1.2 * f0 * 1.05 ** np.arange(0, 60)
    f = f[f < 7.9e6]
    r = np.array([_exact_range_m(h_of_f, dh, f0, fk, 0.7e6, 0.6) for fk in f])
    field = constant_field(0.7e6, 0.6)
    err = {}
    for law in ("log", "jackson"):
        t, _, _ = lamina_thicknesses_magnetoionic_law_m(r, f, f0, hs, field, law)
        err[law] = np.sqrt(np.mean((hs - np.cumsum(t) - h_of_f(f)) ** 2))
    t = lamina_thicknesses_magnetoionic_m(r, f, f0, hs, field)
    err["linear_f"] = np.sqrt(np.mean((hs - np.cumsum(t) - h_of_f(f)) ** 2))
    assert err["jackson"] < 0.5 * err["log"] < err["linear_f"]
    assert err["jackson"] < 1.0e3


def test_default_law_is_not_accepted_by_the_law_solver() -> None:
    f = np.array([2.0e6, 2.1e6])
    with pytest.raises(ValueError, match="law must be"):
        lamina_thicknesses_magnetoionic_law_m(np.array([1e5, 1.1e5]), f, 1.0e6, 1.0e6, constant_field(1e6, 0.5), "linear_f")


def test_start_at_or_above_first_frequency_is_refused() -> None:
    with pytest.raises(ValueError, match="evanescent"):
        lamina_thicknesses_magnetoionic_law_m(
            np.array([1e5]), np.array([1.0e6]), 1.0e6, 1.0e6, constant_field(1e6, 0.5), "log"
        )


def test_jackson_is_the_default_of_the_magnetoionic_form_only_and_bad_settings_are_refused() -> None:
    from tss.l4_retrieval.lamination import (
        DEFAULT_LAMINA_LAW,
        LaminationRetrieval,
        MagnetoionicLaminationRetrieval,
    )

    assert DEFAULT_LAMINA_LAW == "jackson"
    assert MagnetoionicLaminationRetrieval().lamina_law == "jackson"              # Andrew, 24 December 2026
    assert MagnetoionicLaminationRetrieval(lamina_law="linear_f").lamina_law == "linear_f"
    assert LaminationRetrieval().lamina_law == "linear_f"                         # the field-free form has no other law
    assert MagnetoionicLaminationRetrieval(use_x=True).lamina_law == "linear_f"   # use_x is written for the linear law
    assert MagnetoionicLaminationRetrieval(lamina_law="jackson")._settings()["lamina_law_name"] == "jackson"
    with pytest.raises(ValueError, match="needs the magnetoionic"):
        LaminationRetrieval(lamina_law="log")
    with pytest.raises(ValueError, match="unknown lamina_law"):
        MagnetoionicLaminationRetrieval(lamina_law="parabolic")


def _case(label: str = "mid_day_min"):
    from tss.studies import base_config
    from tss.studies import wp6_uncertainty as wu

    return wu.chapman_case(label, base_config([]), "leo_500km_single")


@pytest.mark.parametrize("law", ["log", "jackson"])
def test_jacobian_of_a_law_is_the_derivative_of_its_own_solve(law: str) -> None:
    from tss.l1_propagation.lamination import lamination_jacobian

    c = _case()
    f, r, f0, hs, field = c["freq_hz"][:12], c["range_m"][:12], c["f0_hz"], c["h_s_m"], c["field"]
    jac = lamination_jacobian(r, f, f0, hs, field, wrt=("range", "f0", "field"), law=law)
    assert np.allclose(np.triu(jac["range"], 1), 0.0)           # a lamina does not depend on a deeper range
    rng = np.random.default_rng(3)
    dr = rng.normal(0.0, 200.0, r.size)
    t0 = lamina_thicknesses_magnetoionic_law_m(r, f, f0, hs, field, law)[0]
    t1 = lamina_thicknesses_magnetoionic_law_m(r + dr, f, f0, hs, field, law)[0]
    assert np.allclose(t1 - t0, jac["range"] @ dr, rtol=0.02, atol=2.0)
    assert np.all(np.isfinite(jac["f0"])) and np.all(np.isfinite(jac["field"]))
    with pytest.raises(ValueError, match="written for the default lamina law"):
        lamination_jacobian(r, f, f0, hs, field, method="frozen", law=law)
    with pytest.raises(ValueError, match="field model"):
        lamination_jacobian(r, f, f0, hs, None, law=law)


def test_propagated_sigma_of_jackson_matches_a_monte_carlo_of_the_inversion() -> None:
    from tss.l4_retrieval.error_budget import with_uncertainty
    from tss.studies import wp6_uncertainty as wu

    c = _case()
    ion, tier, prof = wu.production_objects(c, 300.0, "jackson")
    out = with_uncertainty(prof, ion, c["platform"], l4=tier, f0_method="linear", f0_sigma_hz=1.0e-3)
    assert out.flags["uncertainty"]["lamina_law"] == "jackson" and out.flags["uncertainty"]["jacobian"] == "fd"
    cov = np.asarray(out.alt_cov_m2)
    assert np.allclose(cov, cov.T) and np.min(np.linalg.eigvalsh(0.5 * (cov + cov.T))) > -1e-6 * np.max(np.diag(cov))
    rng = np.random.default_rng(11)
    heights = []
    for _ in range(300):
        cc = dict(c)
        cc["range_m"] = c["range_m"] + rng.normal(0.0, 300.0, c["range_m"].size)
        heights.append(np.asarray(wu.production_objects(cc, 300.0, "jackson")[2].alt_m, dtype=float))
    mc = np.std(np.asarray(heights), axis=0, ddof=1)
    sig = np.asarray(out.alt_sigma_m)
    sel = slice(3, None)                                         # the first levels carry the (tiny) starting-value term
    assert np.allclose(sig[sel], mc[sel], rtol=0.15)


def test_bias_budget_of_a_law_uses_its_own_magnitude_and_a_law_with_no_table_has_no_first_lamina_term() -> None:
    from tss.l4_retrieval.bias_table import BiasTable, load_bias_table
    from tss.l4_retrieval.error_budget import bias_budget_m, with_uncertainty
    from tss.studies import wp6_uncertainty as wu

    c = _case()
    ion, tier, prof = wu.production_objects(c, 300.0, "jackson")
    table = load_bias_table()
    assert 100.0 < table.magnitude_for("jackson") < table.magnitude_for("linear_f")
    terms = bias_budget_m(ion, prof, c["platform"], l4=tier, first_lamina=True)   # f1 / f0 of this case is below 1.1
    lam = np.asarray(terms["lamina_law"])
    assert np.allclose(lam[lam != 0.0], table.magnitude_for("jackson"))
    assert not np.any(terms["first_lamina"])
    out = with_uncertainty(prof, ion, c["platform"], l4=tier, bias=True, first_lamina=True)
    assert out.flags["first_lamina"]["lamina_law"] == "jackson" and "not_evaluated_for_law" not in out.flags["first_lamina"]
    assert out.flags["first_lamina"]["term_m"] == 0.0     # at a ratio of 1.1 or less every law's term is zero
    with pytest.raises(ValueError, match="no lamina-law magnitude"):
        BiasTable(lamina_law_magnitude_m=964.0).magnitude_for("jackson")
    with pytest.raises(ValueError, match="no lamina-law magnitude"):
        bias_budget_m(ion, prof, c["platform"], l4=tier, bias_table=BiasTable(lamina_law_magnitude_m=964.0))


def test_default_law_uncertainty_is_that_of_the_jackson_law_and_linear_f_is_still_there() -> None:
    from tss.l4_retrieval.error_budget import with_uncertainty
    from tss.studies import wp6_uncertainty as wu

    c = _case()
    ion, tier, prof = wu.production_objects(c, 300.0)
    out = with_uncertainty(prof, ion, c["platform"], l4=tier)
    assert out.flags["uncertainty"]["lamina_law"] == "jackson"
    ion2, tier2, prof2 = wu.production_objects(c, 300.0, "jackson")
    out2 = with_uncertainty(prof2, ion2, c["platform"], l4=tier2)
    assert np.array_equal(out.alt_cov_m2, out2.alt_cov_m2)
    ion3, tier3, prof3 = wu.production_objects(c, 300.0, "linear_f")
    out3 = with_uncertainty(prof3, ion3, c["platform"], l4=tier3)
    assert out3.flags["uncertainty"]["lamina_law"] == "linear_f"
    assert not np.array_equal(out.alt_cov_m2, out3.alt_cov_m2)


def test_first_lamina_term_is_the_tables_of_the_profiles_law() -> None:
    from tss.constants import plasma_frequency
    from tss.l4_retrieval.error_budget import first_lamina_of
    from tss.l4_retrieval.first_lamina import first_lamina_table_for_law, resolve_first_lamina_table
    from tss.studies import wp6_uncertainty as wu

    c = _case()
    _, _, prof = wu.production_objects(c, 300.0, "jackson")
    f1 = float(np.min(plasma_frequency(np.asarray(prof.ne, dtype=float)[np.asarray(prof.ne) > 0])[1:]))
    f0 = f1 / 2.0                                         # a wide first lamina, f1 / f0 = 2 (the term reads the profile's own f1)
    assert first_lamina_table_for_law("linear_f") is resolve_first_lamina_table(None)
    jt = first_lamina_table_for_law("jackson")
    assert jt is not None and jt.provenance.get("lamina_law") == "jackson"
    dflt = first_lamina_of(prof, f0)["term_m"]
    jack = first_lamina_of(prof, f0, law="jackson")
    assert jack["lamina_law"] == "jackson" and "not_evaluated_for_law" not in jack
    assert jack["term_m"] != dflt and abs(jack["term_m"]) < abs(dflt)    # jackson's first lamina is far less exposed
    if first_lamina_table_for_law("log") is None:
        log = first_lamina_of(prof, f0, law="log")
        assert log["term_m"] == 0.0 and log["not_evaluated_for_law"] == "log" and not log["in_budget"]


def test_field_model_table_of_a_law_falls_back_to_the_default_laws_table() -> None:
    from tss.l4_retrieval.field_model_error import (
        field_model_table_for_law,
        resolve_field_model_table,
    )

    assert field_model_table_for_law("linear_f") is resolve_field_model_table(None)
    jt = field_model_table_for_law("jackson")
    assert jt.provenance.get("lamina_law") == "jackson" and jt is not resolve_field_model_table(None)
    assert max(abs(a - b) for a, b in zip(jt.total_m, resolve_field_model_table(None).total_m, strict=True)) < 0.2 * max(jt.total_m)
    assert field_model_table_for_law("log") is resolve_field_model_table(None) or field_model_table_for_law("log").provenance.get("lamina_law") == "log"
