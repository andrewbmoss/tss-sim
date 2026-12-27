"""The sky level at the band edge as an option of L2 (WP7 P3 preparation, WP12 bracket 1e7 to 4e7 K at 0.33 MHz)."""

from __future__ import annotations

import numpy as np
import pytest

from tss.l2_instrument import antenna as ant
from tss.l2_instrument import linkbudget as lb
from tss.l2_instrument.baseline import BaselineInstrument
from tss.studies import build_instrument
from tss.studies import sky_noise_bracket as sb


def test_without_a_level_the_curve_is_the_franklin_curve_as_it_was():
    f = np.array([0.33, 0.5, 0.6, 2.0, 12.0])
    assert np.array_equal(lb.sky_temperature(f), lb.sky_temperature(f, "franklin", edge_k=None))
    assert lb.sky_temperature(0.6) == pytest.approx(2.0e7)
    assert lb.sky_temperature(12.0) == pytest.approx(4.0e5)


@pytest.mark.parametrize("level", [1.0e7, 2.5e7, 4.0e7])
def test_the_level_is_the_temperature_at_the_band_edge_and_the_curve_above_the_anchor_is_unchanged(level):
    assert float(lb.sky_temperature(0.33, "franklin", edge_k=level)) == pytest.approx(level, rel=1e-12)
    f = np.array([0.6, 0.8, 2.0, 5.0, 12.0])
    assert np.allclose(lb.sky_temperature(f, "franklin", edge_k=level), lb.sky_temperature(f))
    # continuous at the anchor, a straight line in log-log between the anchor and the edge
    f = np.array([0.33, 0.45, 0.6 - 1e-9])
    t = lb.sky_temperature(f, "franklin", edge_k=level)
    slope = np.diff(np.log10(t)) / np.diff(np.log10(f))
    assert slope[0] == pytest.approx(slope[1], rel=1e-6)
    assert t[-1] == pytest.approx(2.0e7, rel=1e-6)


def test_the_franklin_value_at_the_edge_as_the_level_gives_the_franklin_curve_back():
    edge = float(lb.sky_temperature(0.33))
    f = np.linspace(0.33, 12.0, 50)
    assert np.allclose(lb.sky_temperature(f, "franklin", edge_k=edge), lb.sky_temperature(f), rtol=1e-12)


def test_the_level_is_refused_for_another_model_or_a_non_positive_value():
    with pytest.raises(ValueError):
        lb.sky_temperature(0.33, "itu", edge_k=1e7)
    with pytest.raises(ValueError):
        lb.sky_temperature(0.33, "franklin", edge_k=0.0)
    with pytest.raises(ValueError):
        BaselineInstrument(sky_model="itu", sky_edge_k=1e7)
    with pytest.raises(ValueError):
        BaselineInstrument(sky_edge_k=-1.0)


def test_the_instrument_default_is_unchanged_and_the_level_is_in_the_record_only_when_set():
    base = BaselineInstrument()
    assert base.sky_edge_k is None
    f = np.array([0.33, 1.0, 5.0])
    assert np.array_equal(base.antenna_temperature_k(f), BaselineInstrument(sky_edge_k=None).antenna_temperature_k(f))
    low = BaselineInstrument(sky_edge_k=1.0e7)
    assert low.sky_edge_k == 1.0e7
    # the antenna temperature at the edge is eta T_sky + (1 - eta) T_phys with the level as T_sky
    eta = float(10.0 ** (low.efficiency_db(0.33) / 10.0))
    t_phys = low.antenna.physical_temperature
    assert float(low.antenna_temperature_k(0.33)) == pytest.approx(eta * 1.0e7 + (1.0 - eta) * t_phys, rel=1e-9)
    # above the anchor the two instruments see the same sky
    assert low.antenna_temperature_k(2.0) == pytest.approx(base.antenna_temperature_k(2.0))


def test_the_level_is_set_through_the_l2_spec_of_a_campaign():
    from tss.config import load_campaign

    config = dict(load_campaign("trade_space").config)
    spec = {"name": "baseline", "sky_edge_k": 4.0e7}
    inst = build_instrument(spec, config, None)
    assert isinstance(inst, BaselineInstrument) and inst.sky_edge_k == 4.0e7
    assert build_instrument("baseline", config, None).sky_edge_k is None


@pytest.mark.parametrize("length_m, low_db, high_db", [(5.0, -3.7, 2.3)])
def test_the_five_metre_margin_at_the_bracket_ends_is_the_pinned_table_value(length_m, low_db, high_db):
    """The sky-dominance margin of ``sky_noise_bracket`` (``tab:bandedgebracket``) is the one the instrument sees at the edge."""
    eta = float(np.asarray(ant.short_dipole_efficiency(0.33e6, length_m)[0]).ravel()[0])
    for level, want in ((sb.BRACKET_LOW_K, low_db), (sb.BRACKET_HIGH_K, high_db)):
        t_sky = float(lb.sky_temperature(0.33, "franklin", edge_k=level))
        assert float(ant.sky_dominance_margin_db(eta, t_sky)) == pytest.approx(want, abs=0.05)
