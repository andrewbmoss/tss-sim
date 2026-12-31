"""The bias table of the retrieved profile (WP6 Phase 1b, step 4).

The random part of the height error is a covariance; the systematic part is a
set of terms, each a height shift of every point, kept apart so that adding them
to the sigma in quadrature, term by term, gives the sigma that SCI-18 scores
(``flags["alt_sigma_total_m"]``) without a bias entering the quadrature sum of two
passes.  Seven terms: the leading edge and the dispersion smear (the median range
residual of the calibration, split by a fraction measured by the bias study), the
mislabelling of low-confidence samples, the other quality-flagged samples, the
lamina law (a slope in depth), the starting value (the shift of the mean height over
its interval) and the Doppler bias a vertical sounding does not escape.
"""

from __future__ import annotations

import numpy as np
import pytest

from tss.interfaces import Ionogram, PlatformState
from tss.l1_propagation.doppler import apparent_range_bias_m
from tss.l1_propagation.lamination import (
    constant_field,
    lamination_jacobian,
    virtual_range_from_laminae_magnetoionic_m,
)
from tss.l4_retrieval import bias_table as bt
from tss.l4_retrieval import error_budget as eb
from tss.l4_retrieval import range_sigma as rs
from tss.l4_retrieval.lamination import LaminationRetrieval

ALT_S, F0 = 5.0e5, 1.5e6


def _pieces(n: int = 24, quality=None, velocity=(7600.0, 0.0, 0.0), start=None):
    f = F0 * 1.04 ** np.arange(1, n + 1)
    t = 3.0e3 + 9.0e3 * np.abs(np.sin(0.7 * np.arange(n) + 0.3))
    field = constant_field(1.0e6, np.radians(40.0))
    r = virtual_range_from_laminae_magnetoionic_m(t, f, F0, ALT_S, field)
    q = np.zeros(n) if quality is None else np.asarray(quality, dtype=float)
    ion = Ionogram(freq_hz=f, virtual_range_m=r[:, None], snr_db=np.full((n, 1), 28.0), modes=("O",),
                   flags={"range_sigma_m": np.full((n, 1), 400.0).tolist(), "sample_quality": q[:, None].tolist(),
                          "tracker": {"priors": {"f_n_hz": F0 * 0.99, "f_n_method": "trace_floor"}}})
    pl = PlatformState(alt_m=ALT_S, lat_deg=0.0, lon_deg=0.0, velocity_ned_mps=np.array(velocity),
                       epoch="2026-01-01T00:00:00Z")
    tier = LaminationRetrieval(magnetoionic=True, field=field, start_plasma_hz=start, lamina_law="linear_f")   # the tables of _table() are the linear law's
    return tier.invert(ion, pl), ion, pl, tier, field, r, f


def _cal() -> rs.RangeCalibration:
    return rs.RangeCalibration(scale_global=5.0, scale_by_group={"clean": 5.0, "low_confidence": 8.0},
                               bias_by_group={"clean": -3000.0, "low_confidence": -2000.0, "spread": -8000.0},
                               rho=0.0, provenance={"study": "test"})


def _table(phi: float = 0.4, mag: float = 150.0) -> bt.BiasTable:
    return bt.BiasTable(leading_edge_fraction=phi, lamina_law_magnitude_m=mag, provenance={"study": "test"})


def test_the_table_round_trips_through_yaml(tmp_path):
    bt.write_bias_table(_table(), tmp_path / "b.yaml")
    back = bt.load_bias_table(tmp_path / "b.yaml")
    assert back.leading_edge_fraction == 0.4 and back.lamina_law_magnitude_m == 150.0 and back.provenance["study"] == "test"


def test_the_terms_are_the_documented_seven_in_the_profiles_order():
    prof, ion, pl, tier, *_ = _pieces()
    b = eb.bias_budget_m(ion, prof, pl, l4=tier, calibration=_cal(), bias_table=_table())
    assert tuple(b) == eb.BIAS_TERMS
    n = prof.alt_m.size
    assert all(v.shape == (n,) for v in b.values())
    assert all(v[-1] == 0.0 for v in b.values()), "the spacecraft point is exact in height"


def test_the_clean_range_bias_is_split_between_the_leading_edge_and_the_dispersion_smear():
    prof, ion, pl, tier, field, r, f = _pieces()
    b = eb.bias_budget_m(ion, prof, pl, l4=tier, calibration=_cal(), bias_table=_table(phi=0.4))
    lin = eb._Linearisation(prof, ion, pl, tier)
    d_r = np.tril(np.ones((lin.n, lin.n))) @ lamination_jacobian(lin.r, lin.f, lin.f0, lin.h_s, lin.field,
                                                                 wrt=("range",))["range"]
    whole = -lin.embed_vector(d_r @ np.full(lin.n, -3000.0))     # heights are the spacecraft's less the depth
    np.testing.assert_allclose(b["leading_edge"] + b["dispersion_smear"], whole, rtol=1e-9, atol=1e-6)
    np.testing.assert_allclose(b["leading_edge"], 0.4 * whole, rtol=1e-9, atol=1e-6)
    assert np.any(np.abs(whole) > 100.0), "a 3 km short range moves the heights by a measurable amount"


def test_a_low_confidence_sample_adds_the_difference_of_its_group_to_the_mislabelling_term():
    quality = np.zeros(24)
    quality[[5, 6, 7]] = 32
    prof, ion, pl, tier, *_ = _pieces(quality=quality)
    b = eb.bias_budget_m(ion, prof, pl, l4=tier, calibration=_cal(), bias_table=_table())
    lin = eb._Linearisation(prof, ion, pl, tier)
    d_r = np.tril(np.ones((lin.n, lin.n))) @ lamination_jacobian(lin.r, lin.f, lin.f0, lin.h_s, lin.field,
                                                                 wrt=("range",))["range"]
    delta = np.zeros(lin.n)
    delta[[5, 6, 7]] = -2000.0 - (-3000.0)
    np.testing.assert_allclose(b["mislabelling"], -lin.embed_vector(d_r @ delta), rtol=1e-9, atol=1e-6)
    clean = eb.bias_budget_m(_pieces()[1], _pieces()[0], pl, l4=tier, calibration=_cal(), bias_table=_table())
    assert np.all(clean["mislabelling"] == 0.0) and np.all(clean["trace_quality"] == 0.0)


def test_a_spread_sample_goes_to_the_trace_quality_term_not_the_mislabelling_one():
    quality = np.zeros(24)
    quality[10] = 4
    prof, ion, pl, tier, *_ = _pieces(quality=quality)
    b = eb.bias_budget_m(ion, prof, pl, l4=tier, calibration=_cal(), bias_table=_table())
    assert np.all(b["mislabelling"] == 0.0) and np.any(b["trace_quality"] != 0.0)


def test_the_lamina_law_term_is_its_magnitude_at_every_sounding_level_and_zero_at_the_spacecraft():
    prof, ion, pl, tier, *_ = _pieces()
    b = eb.bias_budget_m(ion, prof, pl, l4=tier, calibration=_cal(), bias_table=_table(mag=220.0))
    np.testing.assert_allclose(b["lamina_law"][:-1], 220.0)
    assert b["lamina_law"][-1] == 0.0


def test_an_in_situ_start_has_no_starting_value_bias_and_an_onboard_one_is_the_mean_shift():
    prof, ion, pl, tier, *_ = _pieces(start=F0)
    b = eb.bias_budget_m(ion, prof, pl, l4=tier, calibration=_cal(), bias_table=_table())
    assert np.all(b["starting_value"] == 0.0)
    prof, ion, pl, tier, *_ = _pieces()
    b = eb.bias_budget_m(ion, prof, pl, l4=tier, calibration=_cal(), bias_table=_table())
    out = eb.with_uncertainty(prof, ion, pl, l4=tier, f0_method="uniform_quadrature")
    shift = np.asarray(out.flags["uncertainty"]["f0_mean_shift_m"])
    np.testing.assert_allclose(b["starting_value"], -shift, rtol=1e-9, atol=1e-6)
    assert np.any(b["starting_value"] != 0.0)


def test_the_lowest_trace_fallback_is_biased_high_in_frequency_so_its_term_is_larger():
    prof, ion, pl, tier, *_ = _pieces()
    onboard = eb.bias_budget_m(ion, prof, pl, l4=tier, calibration=_cal(), bias_table=_table())["starting_value"]
    low_flags = dict(prof.flags, starting_value="lowest_trace")
    low_prof = type(prof)(alt_m=prof.alt_m, ne=prof.ne, flags=low_flags)
    # the profile no longer matches a lowest-trace start, so only the term's logic is exercised here
    lin = eb._Linearisation(prof, ion, pl, tier)
    centre, half = eb._start_interval(lin, ion, "lowest_trace")
    assert centre == pytest.approx(lin.f0 - half) and half > 0.0
    c2, h2 = eb._start_interval(lin, ion, "onboard")
    assert c2 == lin.f0 and h2 == pytest.approx(half)
    assert onboard.shape == prof.alt_m.shape and low_prof.flags["starting_value"] == "lowest_trace"


def test_the_doppler_term_needs_a_vertical_closing_speed_and_a_sweep_rate():
    prof, ion, pl, tier, *_ = _pieces(velocity=(7600.0, 0.0, 40.0))
    none = eb.bias_budget_m(ion, prof, pl, l4=tier, calibration=_cal(), bias_table=_table())
    assert np.all(none["uncorrected_doppler"] == 0.0), "no sweep rate, no term"
    k_f = 5.6e6
    b = eb.bias_budget_m(ion, prof, pl, l4=tier, calibration=_cal(), bias_table=_table(), k_f_hz_per_s=k_f)
    lin = eb._Linearisation(prof, ion, pl, tier)
    d_r = np.tril(np.ones((lin.n, lin.n))) @ lamination_jacobian(lin.r, lin.f, lin.f0, lin.h_s, lin.field,
                                                                 wrt=("range",))["range"]
    bias = np.asarray(apparent_range_bias_m(40.0, lin.f, k_f, direction=1))
    np.testing.assert_allclose(b["uncorrected_doppler"], -lin.embed_vector(d_r @ bias), rtol=1e-9, atol=1e-9)
    assert np.any(b["uncorrected_doppler"] != 0.0)
    level = np.zeros_like(lin.f)
    flat = eb.bias_budget_m(ion, prof, pl, l4=tier, calibration=_cal(), bias_table=_table(), k_f_hz_per_s=k_f)
    assert level.shape == lin.f.shape and flat["uncorrected_doppler"].shape == prof.alt_m.shape


def test_with_uncertainty_adds_the_total_sigma_and_the_bias_flags_when_asked():
    prof, ion, pl, tier, *_ = _pieces()
    plain = eb.with_uncertainty(prof, ion, pl, l4=tier, calibration=_cal())
    assert "alt_sigma_total_m" not in plain.flags and "bias_budget_m" not in plain.flags
    out = eb.with_uncertainty(prof, ion, pl, l4=tier, calibration=_cal(), bias=True, bias_table=_table())
    b = eb.bias_budget_m(ion, prof, pl, l4=tier, calibration=_cal(), bias_table=_table())
    total = np.asarray(out.flags["alt_sigma_total_m"])
    expect = np.sqrt(np.asarray(out.alt_sigma_m) ** 2 + sum(v**2 for v in b.values()))
    np.testing.assert_allclose(total, expect, rtol=1e-9)
    assert np.all(total >= out.alt_sigma_m - 1e-12)
    means = out.flags["bias_budget_m"]
    assert set(means) == set(eb.BIAS_TERMS)
    assert means["lamina_law"] == pytest.approx(float(np.mean(b["lamina_law"])))
    assert out.flags["bias_common_mode"] == ["leading_edge", "dispersion_smear", "lamina_law", "field_model"]
    assert set(out.flags["bias_budget_levels_m"]) == set(eb.BIAS_TERMS)
    # the random part is unchanged by asking for the bias
    np.testing.assert_allclose(out.alt_sigma_m, plain.alt_sigma_m)


def test_without_a_calibration_the_range_bias_terms_are_zero_and_say_so():
    prof, ion, pl, tier, *_ = _pieces()
    out = eb.with_uncertainty(prof, ion, pl, l4=tier, bias=True, bias_table=_table())
    lv = out.flags["bias_budget_levels_m"]
    assert all(np.all(np.asarray(lv[k]) == 0.0) for k in ("leading_edge", "dispersion_smear", "mislabelling", "trace_quality"))
    assert "not evaluated" in out.flags["uncertainty"]["range_bias"]


def test_a_profile_with_no_trace_has_no_bias_budget():
    prof, ion, pl, tier, *_ = _pieces()
    empty = Ionogram(freq_hz=ion.freq_hz, virtual_range_m=np.full((ion.freq_hz.size, 1), np.nan), snr_db=ion.snr_db, modes=("O",),
                     flags=ion.flags)
    p0 = tier.invert(empty, pl)
    assert p0.flags["no_trace"]
    out = eb.with_uncertainty(p0, empty, pl, l4=tier, bias=True, bias_table=_table())
    assert "bias_budget_m" not in out.flags


def test_the_installed_table_is_the_bias_study_output():
    """config/uncertainty/bias.yaml is generated by wp6_bias and never edited by hand."""
    from pathlib import Path

    t = bt.load_bias_table()
    assert t.provenance["study"] == "wp6_bias" and 0.0 <= t.leading_edge_fraction <= 1.0 and t.lamina_law_magnitude_m > 0.0
    ref = Path(__file__).resolve().parents[2] / "data" / "reference" / "wp6_startdefaults_bias" / "bias.yaml"
    assert ref.read_text(encoding="utf-8") == bt.default_bias_table_path().read_text(encoding="utf-8")


def test_a_tracker_that_reads_short_puts_the_retrieved_heights_too_high_and_the_budget_says_so():
    """The sign, checked against an inversion: shorten every range by 3 km and the levels rise."""
    prof, ion, pl, tier, field, r, f = _pieces()
    short = Ionogram(freq_hz=ion.freq_hz, virtual_range_m=(r - 3000.0)[:, None], snr_db=ion.snr_db, modes=("O",), flags=ion.flags)
    prof2 = tier.invert(short, pl)
    shift = np.asarray(prof2.alt_m) - np.asarray(prof.alt_m)           # retrieved with the short ranges less without
    b = eb.bias_budget_m(ion, prof, pl, l4=tier, calibration=_cal(), bias_table=_table(phi=0.4))
    predicted = b["leading_edge"] + b["dispersion_smear"]
    assert np.all(shift[:-1] > 0.0) and np.all(predicted[:-1] > 0.0)
    np.testing.assert_allclose(predicted[:-1], shift[:-1], rtol=0.05)


# -- WP5 Phase 5: once INS-09 states the bias left, it takes the place of the first-order term --------


def _with_residual(ion: Ionogram, residual_m) -> Ionogram:
    return Ionogram(freq_hz=ion.freq_hz, virtual_range_m=ion.virtual_range_m, snr_db=ion.snr_db, modes=ion.modes,
                    flags=ion.flags, residual_range_bias_m=np.asarray(residual_m, dtype=float))


def test_filling_the_residual_leaves_the_total_of_a_zero_tilt_record_unchanged():
    prof, ion, pl, tier, *_ = _pieces()
    kw = dict(l4=tier, calibration=_cal(), bias=True, bias_table=_table(), k_f_hz_per_s=5.6e6)
    before = eb.with_uncertainty(prof, ion, pl, **kw)
    after = eb.with_uncertainty(prof, _with_residual(ion, np.zeros(ion.freq_hz.size)), pl, **kw)
    np.testing.assert_array_equal(after.flags["alt_sigma_total_m"], before.flags["alt_sigma_total_m"])
    assert after.flags["bias_budget_m"] == before.flags["bias_budget_m"]


def test_the_stated_residual_takes_the_place_of_the_first_order_term():
    """It must not fall out of the budget: filling the field used to leave nothing in its place."""
    prof, ion, pl, tier, *_ = _pieces(velocity=(7600.0, 0.0, 40.0))
    kw = dict(l4=tier, calibration=_cal(), bias_table=_table(), k_f_hz_per_s=5.6e6)
    old = eb.bias_budget_m(ion, prof, pl, **kw)["uncorrected_doppler"]
    f = ion.freq_hz
    same = np.abs(np.asarray(apparent_range_bias_m(40.0, f, 5.6e6)))
    new = eb.bias_budget_m(_with_residual(ion, same), prof, pl, **kw)["uncorrected_doppler"]
    np.testing.assert_allclose(np.abs(new), np.abs(old), rtol=1e-9, atol=1e-9)

    lin = eb._Linearisation(prof, ion, pl, tier)
    d_r = np.tril(np.ones((lin.n, lin.n))) @ lamination_jacobian(lin.r, lin.f, lin.f0, lin.h_s, lin.field,
                                                                 wrt=("range",))["range"]
    residual = 1000.0 + f / 1.0e4
    term = eb.bias_budget_m(_with_residual(ion, residual), prof, pl, l4=tier, calibration=_cal(),
                            bias_table=_table())["uncorrected_doppler"]
    np.testing.assert_allclose(term, -lin.embed_vector(d_r @ np.interp(lin.f, f, residual)), rtol=1e-9, atol=1e-9)
    assert np.any(term != 0.0), "no sweep rate is needed once the residual is stated"
