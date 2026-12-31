"""The named WP12 sky levels (``tss.l2_instrument.sky_reference``) and their use in the baseline instrument."""

from __future__ import annotations

import numpy as np
import pytest

from tss.l2_instrument import sky_reference as sr
from tss.l2_instrument.baseline import BaselineInstrument


def test_the_working_bracket_is_the_documented_one_and_the_old_one_is_kept():
    assert sr.WORKING_BRACKET_K == (1.1e7, 1.45e7, 3.3e7)
    assert sr.OLD_BRACKET_K == (1.0e7, 4.0e7)
    assert sr.edge_k("wp12_working_low") == 1.1e7
    assert sr.edge_k("wp12_working_central") == 1.45e7
    assert sr.edge_k("wp12_working_high") == 3.3e7
    assert sr.edge_k("p1_low") == 1.0e7 and sr.edge_k("p1_high") == 4.0e7


def test_every_level_has_a_source_and_a_kind():
    for name in sr.names():
        lv = sr.LEVELS[name]
        assert lv.edge_k > 0.0 and lv.source.strip()
        assert lv.kind in {"adopted", "measured", "model", "published", "previous"}


def test_a_working_level_carries_the_caveats_and_says_andrew_adopted_it():
    d = sr.describe("wp12_working_central")
    assert d["sky_edge_k"] == 1.45e7 and d["kind"] == "adopted"
    assert any("adopted by Andrew on 31 December 2026" in c and "default model is unchanged" in c for c in d["caveats"])
    assert any("era A" in c for c in d["caveats"])
    assert "caveats" not in sr.describe("p1_low")


def test_an_unknown_name_is_refused_by_name():
    with pytest.raises(ValueError, match="unknown sky reference"):
        sr.edge_k("wp12_working_middle")
    with pytest.raises(ValueError, match="unknown sky reference"):
        sr.describe("nope")


def test_the_default_instrument_is_unchanged_and_records_no_reference():
    base = BaselineInstrument()
    assert base.sky_reference is None and base.sky_edge_k is None
    f = np.array([0.33, 0.45, 0.6, 2.0])
    assert np.array_equal(base.antenna_temperature_k(f), BaselineInstrument(sky_edge_k=None).antenna_temperature_k(f))
    assert "sky_reference" not in base.describe()


def test_a_name_resolves_to_the_same_instrument_as_its_edge_level():
    named = BaselineInstrument(sky_reference="wp12_working_central")
    direct = BaselineInstrument(sky_edge_k=1.45e7)
    assert named.sky_edge_k == 1.45e7 and named.sky_reference == "wp12_working_central"
    f = np.linspace(0.33, 3.0, 20)
    assert np.array_equal(named.antenna_temperature_k(f), direct.antenna_temperature_k(f))
    assert named.describe()["sky_reference"] == "wp12_working_central"
    assert named.describe()["sky_edge_k"] == 1.45e7


def test_a_name_together_with_a_level_is_an_error_and_so_is_a_name_on_another_sky_model():
    with pytest.raises(ValueError, match="not both"):
        BaselineInstrument(sky_reference="wp12_working_low", sky_edge_k=1.0e7)
    with pytest.raises(ValueError, match="franklin"):
        BaselineInstrument(sky_model="itu", sky_reference="wp12_working_low")
    with pytest.raises(ValueError, match="unknown sky reference"):
        BaselineInstrument(sky_reference="nope")


def test_the_reference_is_set_through_the_l2_spec_of_a_campaign():
    from tss.config import load_campaign
    from tss.studies import build_instrument

    config = dict(load_campaign("trade_space").config)
    inst = build_instrument({"name": "baseline", "sky_reference": "wp12_working_high"}, config, None)
    assert inst.sky_edge_k == 3.3e7 and inst.sky_reference == "wp12_working_high"
    assert build_instrument("baseline", config, None).sky_reference is None


def test_the_sky_above_the_anchor_does_not_move_with_the_level():
    low = BaselineInstrument(sky_reference="wp12_working_low")
    high = BaselineInstrument(sky_reference="wp12_working_high")
    assert low.antenna_temperature_k(2.0) == pytest.approx(high.antenna_temperature_k(2.0))
    assert float(low.antenna_temperature_k(0.33)) < float(high.antenna_temperature_k(0.33))
