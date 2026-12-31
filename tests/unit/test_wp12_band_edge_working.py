"""``wp12_band_edge_working``: the band-edge result at the working sky bracket, with the P1 bracket beside it."""

from __future__ import annotations

import csv
import json
from pathlib import Path

import numpy as np
import pytest

from tss.studies import wp12_band_edge_working as be

REF = Path(__file__).resolve().parents[2] / "data" / "reference"


def test_the_verdict_rule():
    assert be.verdict(0.1, 5.0) == "closed"
    assert be.verdict(-0.1, 0.0) == "conditional on the bracket"
    assert be.verdict(-3.0, -0.1) == "open"


def test_the_clearing_frequency_falls_as_the_sky_rises_and_never_exceeds_the_flat_one_for_the_chain_curve():
    prev = None
    for edge in (1.0e7, 1.45e7, 3.3e7):
        flat = be.lowest_clearing_mhz(5.0, edge, curve="flat")
        chain = be.lowest_clearing_mhz(5.0, edge, curve="chain")
        assert flat is not None and chain is not None
        assert chain <= flat + 1e-9      # the chain's sky rises towards 0.6 MHz, the flat sky is the conservative one
        if prev is not None:
            assert flat <= prev + 1e-9
        prev = flat
    assert be.lowest_clearing_mhz(40.0, 1.0e7, curve="flat") == pytest.approx(0.33)
    with pytest.raises(ValueError):
        be.lowest_clearing_mhz(5.0, 1.0e7, curve="other")


def test_the_levels_in_both_brackets_are_in_increasing_order():
    lv = be._levels(2.57e7, 4.37e7)
    vals = [lv[n] for n in be.LEVEL_ORDER]
    assert vals == sorted(vals)


@pytest.mark.skipif(not (REF / "sky_noise_bracket" / "sky_noise_bracket.csv").exists(), reason="P1 pin not present")
def test_the_p1_levels_reproduce_the_pinned_p1_numbers(tmp_path):
    res = be.run(tmp_path, config={"sweep": {"f_start_hz": 0.33e6}}, manifest=None)
    pinned = list(csv.DictReader((REF / "sky_noise_bracket" / "sky_noise_bracket.csv").open()))
    mine = list(csv.DictReader((tmp_path / "wp12_band_edge_working.csv").open()))
    n = 0
    for p in pinned:
        for m in mine:
            if p["length_m"] == m["length_m"] and abs(float(p["t_sky_k"]) / float(m["t_sky_k"]) - 1.0) < 1e-6:
                assert float(m["sky_dominance_margin_db"]) == pytest.approx(float(p["sky_dominance_margin_db"]), abs=1e-9)
                assert float(m["snr_db"]) == pytest.approx(float(p["snr_db"]), abs=1e-9)
                n += 1
    assert n >= 12      # p1_low, cane_polar and p1_high for four lengths
    assert res.metrics["default_chain_changed"] is False


def test_the_study_states_the_status_of_the_bracket_and_the_verdicts(tmp_path):
    res = be.run(tmp_path, config={"sweep": {"f_start_hz": 0.33e6}}, manifest=None)
    m = res.metrics
    assert "adopted by Andrew on 31 December 2026" in m["working_bracket_status"]
    assert m["verdict_working"]["5"] == "conditional on the bracket"
    assert all(m["verdict_working"][k] == "closed" for k in ("10", "20", "40"))
    low, mid, high = m["five_m_margin_db_working"]
    assert low < mid < high and low < 0.0 < high
    assert "adopted by Andrew on 31 December 2026" in res.summary
    assert json.dumps(m["levels_k"])           # JSON-serialisable
    a = m["availability_term_10db_0p33_to_0p6mhz"]["O1_900km"]["orbit_time_loss_fraction"]["log_uniform"]
    assert 0.0 < a[0] <= a[1] < 0.01
    assert np.isfinite(m["per_length"]["5"]["levels"]["wp12_working_central"]["snr_db"])


def test_a_configuration_away_from_the_band_edge_is_refused(tmp_path):
    with pytest.raises(ValueError, match="0.33 MHz"):
        be.run(tmp_path, config={"sweep": {"f_start_hz": 0.5e6}}, manifest=None)
