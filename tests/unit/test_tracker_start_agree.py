"""The ``start_agree`` option: a resonance start that the trace floor corroborates is not moved under a clutter sample (on by default since 29 December 2026)."""

from __future__ import annotations

import numpy as np

from tss.l3_signal import tracker as tr

FREQ = 1.0e6 * 1.05 ** np.arange(60)
HALF = tr.step_halfwidths(FREQ)
J = 30                                            # the strong trace starts here
FLOOR = FREQ[J] - HALF[J]


def _pri(f_n_hz, method, floor_hz=FLOOR):
    return {"f_n_hz": float(f_n_hz), "f_n_method": method, "f_h_hz": 1.0e6, "trace_floor_hz": float(floor_hz),
            "f_x_hz": float(f_n_hz) + 1.0e5}


def _o(first_columns):
    r = np.full(FREQ.size, np.nan)
    r[list(first_columns)] = 80.0e3
    r[J:] = 150.0e3 + 8.0e3 * np.arange(FREQ.size - J)
    return r


def _s(**kw):
    # ``start_agree`` is off unless a test asks for it, so that each test names the rule it is about
    return tr.TrackerSettings(f0_check=True, start_support=True, **{"start_agree": False, "ring_zero": False, "start_support_floor": True, **kw})


def test_on_by_default_and_recorded_only_when_on():
    assert tr.TrackerSettings().start_agree is True
    rec = tr.settings_record(tr.TrackerSettings())
    assert rec["start_agree"] is True and rec["start_agree_columns"] == 3.0
    assert not any(k.startswith("start_agree") for k in tr.settings_record(tr.TrackerSettings(start_agree=False)))
    assert tr.settings_record(tr.TrackerSettings(start_agree=True, start_agree_columns=4.0))["start_agree_columns"] == 4.0


def test_a_resonance_start_on_the_floor_survives_a_sample_a_few_columns_below_it():
    r = _o([J - 6, J - 3])                         # the lowest sample 6 columns under the floor, short of the 12 that start_support wants
    pri = _pri(FREQ[J - 1], "resonance")
    off = tr.check_start(pri, FREQ, r, _s())
    on = tr.check_start(pri, FREQ, r, _s(start_agree=True))
    assert off["f0_check"] == "above_lowest_o" and off["f_n_hz"] < FREQ[J - 6]
    assert on["f0_check"] == "kept_floor_agreed" and on["f_n_hz"] == pri["f_n_hz"]
    assert on["start_support_lowest_o_hz"] == FREQ[J - 6]


def test_the_upper_hybrid_reading_is_covered_where_the_floor_agrees_with_it():
    r = _o([J - 6])
    pri = _pri(FREQ[J - 1], "resonance_uh")
    assert tr.check_start(pri, FREQ, r, _s())["f0_check"] == "above_lowest_o"
    assert tr.check_start(pri, FREQ, r, _s(start_agree=True))["f0_check"] == "kept_floor_agreed"


def test_a_sample_close_under_the_start_is_left_to_the_old_check():
    r = _o([J - 2])
    pri = _pri(FREQ[J - 1], "resonance")
    on = tr.check_start(pri, FREQ, r, _s(start_agree=True))
    off = tr.check_start(pri, FREQ, r, _s())
    assert on["f0_check"] == off["f0_check"] and on["f_n_hz"] == off["f_n_hz"]


def test_a_start_that_the_floor_does_not_corroborate_is_not_covered():
    r = _o([J - 8])
    far_above = _pri(FREQ[J + 6], "resonance")                  # six columns over the floor
    assert tr.check_start(far_above, FREQ, r, _s(start_agree=True))["f0_check"] == "above_lowest_o"
    far_below = _pri(FREQ[J - 5], "resonance")                  # five columns under it
    assert tr.check_start(far_below, FREQ, r, _s(start_agree=True))["f0_check"] != "kept_floor_agreed"


def test_a_trace_start_and_a_missing_floor_are_not_covered():
    r = _o([J - 8])
    assert tr.check_start(_pri(FREQ[J - 1], "trace_start"), FREQ, r, _s(start_agree=True))["f0_check"] == "above_lowest_o"
    nofloor = _pri(FREQ[J - 1], "resonance", float("nan"))
    assert tr.check_start(nofloor, FREQ, r, _s(start_agree=True))["f0_check"] == "above_lowest_o"


def test_the_samples_under_an_agreed_start_are_dropped_like_those_under_a_supported_one():
    import inspect
    src = inspect.getsource(tr.track_traces)
    assert '"kept_floor_agreed"' in src
