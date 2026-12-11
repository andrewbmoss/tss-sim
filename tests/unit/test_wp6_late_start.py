"""The WP6 follow-on diagnosis (study wp6_late_start): the case sets and the causes of a lost echo."""

from __future__ import annotations

from types import SimpleNamespace

from tss.studies import wp6_late_start as ls

SEARCH = SimpleNamespace(down_tol_m=4e3, up_max_m=60e3, up_frac=0.35, up_cap_m=150e3, max_gap=3)


def _row(i, ratio, f0, *, clutter="on", band="1-1.5 MHz", kind="isis1"):
    return {"run_id": f"isis:{i}:{i + 1}:{clutter}", "set": kind, "clutter": clutter, "fn_band": band,
            "f0_true_hz": str(f0), "ratio_true": str(ratio)}


def test_the_controls_are_matched_by_band_and_start_frequency_and_used_once():
    rows = [_row(1, 1.5, 1.0e6), _row(2, 1.3, 1.1e6), _row(3, 1.05, 1.02e6), _row(4, 1.01, 1.12e6),
            _row(5, 1.02, 1.0e6, band="over 2 MHz"), _row(6, 1.15, 1.0e6), _row(7, 1.6, 1.0e6, clutter="off")]
    sets = ls.case_sets(rows)
    assert sets["exposed"] == [1, 2] and sets["exposed_off"] == [1, 2]
    assert sets["control"] == [3, 4] and sets["control_off"] == [3, 4]


def test_a_step_is_a_fall_a_steep_rise_or_neither():
    assert ls.step_cause(400e3, 395e3, SEARCH) == "fall"
    assert ls.step_cause(400e3, 397e3, SEARCH) == ""
    assert ls.step_cause(100e3, 170e3, SEARCH) == "steep_rise"
    assert ls.step_cause(400e3, 530e3, SEARCH) == ""


def test_the_chain_cause_is_the_first_obstacle_on_the_way_to_the_join():
    ahead = [(11, 320e3), (12, 340e3), (13, 220e3), (14, 225e3)]
    assert ls.chain_cause(10, 300e3, ahead, 14, SEARCH) == ("fall", -120e3, 13)
    assert ls.chain_cause(10, 300e3, ahead, 12, SEARCH)[0] == "outscored"
    assert ls.chain_cause(10, 300e3, [(16, 310e3)], 16, SEARCH)[0] == "gap"
    assert ls.chain_cause(10, 300e3, [], None, SEARCH)[0] == "outscored"


def test_the_study_is_registered():
    from tss.studies import STUDIES

    assert "wp6_late_start" in STUDIES
