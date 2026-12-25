"""The WP12 P1 bracket: the sky at 0.33 MHz carried through the link budget (study ``sky_noise_bracket``)."""

from __future__ import annotations

import math

import numpy as np
import pytest

from tss.l2_instrument import antenna as ant
from tss.studies import sky_noise_bracket as sb


@pytest.mark.parametrize("length_m", sb.LENGTHS_M)
def test_penalty_is_three_decibels_where_the_margin_is_zero(length_m):
    eta = float(np.asarray(ant.short_dipole_efficiency(0.33e6, length_m)[0]).ravel()[0])
    t_zero = sb.tolerable_sky_k(eta, 10.0 * math.log10(2.0))
    assert float(ant.sky_dominance_margin_db(eta, t_zero)) == pytest.approx(0.0, abs=1e-6)
    assert sb.receive_penalty_db(eta, t_zero) == pytest.approx(10.0 * math.log10(2.0), abs=1e-6)


def test_the_penalty_agrees_with_the_budget():
    """The closed-form penalty is the SNR the budget loses against a sky-limited receiver."""
    length, t_sky, hot = 5.0, 2.0e7, 1.0e12
    eta = float(np.asarray(ant.short_dipole_efficiency(0.33e6, length)[0]).ravel()[0])
    snr, status = sb._budget_snr_db(length, t_sky)
    assert status == "ok"
    # A sky hot enough that receiver noise is negligible gives the sky-limited SNR, which scales as 1/T.
    snr_hot, _ = sb._budget_snr_db(length, hot)
    sky_limited = snr_hot + 10.0 * math.log10(hot / t_sky) + sb.receive_penalty_db(eta, hot)
    assert snr == pytest.approx(sky_limited - sb.receive_penalty_db(eta, t_sky), abs=1e-3)


def test_lower_sky_costs_the_small_antenna_more_than_the_large_one():
    margins = {}
    for length in sb.LENGTHS_M:
        eta = float(np.asarray(ant.short_dipole_efficiency(0.33e6, length)[0]).ravel()[0])
        margins[length] = float(ant.sky_dominance_margin_db(eta, sb.BRACKET_LOW_K))
    assert margins[5.0] < 0.0 < margins[10.0] < margins[20.0] < margins[40.0]


def test_the_reference_geometry_reflects_at_the_band_edge():
    for length in sb.LENGTHS_M:
        snr, status = sb._budget_snr_db(length, 2.0e7)
        assert status == "ok"
        assert np.isfinite(snr)


def test_the_lowest_clearing_frequency_is_monotone_in_the_sky():
    quiet = sb.lowest_clearing_frequency_mhz(5.0, 1.0e7, 0.33, 0.6)
    loud = sb.lowest_clearing_frequency_mhz(5.0, 4.0e7, 0.33, 0.6)
    assert quiet is not None and loud is not None
    assert loud <= quiet
    assert sb.lowest_clearing_frequency_mhz(5.0, 1.0e3, 0.33, 0.6) is None


def test_the_study_runs_and_reports_the_five_metre_shortfall(tmp_path):
    from tss.provenance import Manifest

    result = sb.run(tmp_path, config={}, manifest=Manifest(study="sky_noise_bracket"))
    m = result.metrics
    assert m["margin_db_5m_at_bracket_low"] < 0.0 < m["margin_db_5m_at_bracket_high"]
    assert m["margin_db_10m_at_bracket_low"] > 0.0
    assert m["settled"] is False
    assert (tmp_path / "sky_noise_bracket.csv").exists()


def test_the_study_refuses_a_band_edge_other_than_0p33_mhz(tmp_path):
    from tss.provenance import Manifest

    with pytest.raises(ValueError):
        sb.run(tmp_path, config={"sweep": {"f_start_hz": 5.0e5}}, manifest=Manifest(study="x"))
