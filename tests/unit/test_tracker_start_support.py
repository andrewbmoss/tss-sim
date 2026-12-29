"""The ``start_support`` option: a correct start is not moved under a lowest O sample the trace does not support (on by default since 27 December 2026)."""

from __future__ import annotations

import numpy as np

from tss.l3_signal import tracker as tr

FREQ = 1.0e6 * 1.04 ** np.arange(60)                # 4 % steps, as A1
HALF = tr.step_halfwidths(FREQ)


def _pri(f_n_hz, method, floor_hz=float("nan")):
    return {"f_n_hz": float(f_n_hz), "f_n_method": method, "f_h_hz": 1.0e6, "trace_floor_hz": float(floor_hz),
            "f_x_hz": float(f_n_hz) + 1.0e5}


def _o(first_columns, j_trace):
    """Sparse weak samples at ``first_columns`` and a dense rising trace from column ``j_trace``."""
    r = np.full(FREQ.size, np.nan)
    r[list(first_columns)] = 80.0e3
    r[j_trace:] = 150.0e3 + 8.0e3 * np.arange(FREQ.size - j_trace)
    return r


# the start rules of 29 December 2026 (ring_zero, start_agree, start_support_floor False) are the defaults; these tests are about
# ``start_support`` as it was, so they set the earlier values (the rules have their own tests)
EARLIER = {"ring_zero": False, "start_agree": False, "start_support_floor": True}


def _on(**kw):
    return tr.TrackerSettings(f0_check=True, start_support=True, **{**EARLIER, **kw})


def _off():
    return tr.TrackerSettings(f0_check=True, start_support=False, **EARLIER)


def test_a_resonance_start_under_the_floor_survives_a_clutter_sample_far_below_it():
    j = 30                                                      # the strong trace starts here; the floor is half a step under it
    floor = FREQ[j] - HALF[j]
    r = _o([2, 5, 9, 14], j)                                    # the first of them 28 columns under the floor
    pri = _pri(FREQ[j - 2], "resonance_pair", floor)
    off = tr.check_start(pri, FREQ, r, _off())
    on = tr.check_start(pri, FREQ, r, _on())
    assert off["f0_check"] == "above_lowest_o" and off["f_n_hz"] < FREQ[2]            # the start taken from the clutter sample
    assert on["f0_check"] == "kept_floor_supported" and on["f_n_hz"] == pri["f_n_hz"]
    assert on["start_support_lowest_o_hz"] == FREQ[2]


def test_the_trace_floor_start_is_kept_too_and_a_trace_start_is_not_covered():
    j = 30
    floor = FREQ[j] - HALF[j]
    r = _o([2, 5], j)
    kept = tr.check_start(_pri(floor, "trace_floor", floor), FREQ, r, _on())
    assert kept["f0_check"] == "kept_floor_supported" and kept["f_n_hz"] == floor
    near = tr.check_start(_pri(FREQ[j - 1], "trace_start", floor), FREQ, r, _on())
    assert near["f0_check"] == "above_lowest_o"                                     # a near-range start is not a resonance


def test_a_lowest_sample_close_under_the_floor_is_still_believed():
    j = 30
    floor = FREQ[j] - HALF[j]
    r = _o([j - 6], j)                                          # six columns under the floor: inside the 12 of start_support_columns
    pri = _pri(FREQ[j - 2], "resonance_pair", floor)
    assert tr.check_start(pri, FREQ, r, _on()) == tr.check_start(pri, FREQ, r, _off())
    assert tr.check_start(pri, FREQ, r, _on())["f0_check"] == "above_lowest_o"


def test_a_start_well_above_the_floor_is_not_supported_by_it():
    j = 30
    floor = FREQ[j] - HALF[j]
    r = _o([2], j)
    out = tr.check_start(_pri(FREQ[j + 5], "resonance", floor), FREQ, r, _on())
    assert out["f0_check"] == "above_lowest_o"


def test_with_no_floor_or_a_clean_trace_the_option_changes_nothing():
    j = 30
    floor = FREQ[j] - HALF[j]
    clean = _o([], j)
    for pri, r in ((_pri(FREQ[j - 2], "resonance_pair", floor), clean), (_pri(FREQ[j - 2], "resonance_pair"), _o([2], j)),
                   (_pri(float("nan"), "trace_start", floor), _o([2], j)), (_pri(FREQ[j + 1], "trace_floor", floor), clean)):
        assert tr.check_start(pri, FREQ, r, _on()) == tr.check_start(pri, FREQ, r, _off())


def test_the_option_is_on_by_default_and_recorded_only_when_on():
    s = tr.TrackerSettings()
    assert s.start_support is True and tr.settings_record(s)["start_support"] is True
    assert tr.settings_record(s)["start_support_columns"] == 12.0
    off = tr.TrackerSettings(start_support=False)
    assert "start_support" not in tr.settings_record(off) and "start_support_columns" not in tr.settings_record(off)


def test_the_earlier_presets_and_the_real_isis_settings_keep_the_old_start_check():
    from tss.l3_signal import isis_tracking as it

    for preset in ("legacy", "start_fix", "pre_freeze"):
        assert tr.TrackerSettings(preset=preset).start_support is False
    assert tr.TrackerSettings(preset="current").start_support is True and tr.TrackerSettings(preset="low_start").start_support is True
    assert tr.settings_from(**it.ISIS_SETTINGS).start_support is False


def test_with_the_option_off_the_start_is_checked_as_before():
    j = 30
    floor = FREQ[j] - HALF[j]
    r = _o([2, 5, 9, 14], j)
    pri = _pri(FREQ[j - 2], "resonance_pair", floor)
    out = tr.check_start(pri, FREQ, r, _off())
    assert out["f0_check"] == "above_lowest_o" and "start_support_lowest_o_hz" not in out


def test_the_columns_are_a_setting_and_the_samples_under_a_kept_start_leave_the_trace_flagged():
    j = 30
    floor = FREQ[j] - HALF[j]
    r = _o([j - 6], j)
    pri = _pri(FREQ[j - 2], "resonance_pair", floor)
    assert tr.check_start(pri, FREQ, r, _on(start_support_columns=4.0))["f0_check"] == "kept_floor_supported"
    assert tr.check_start(pri, FREQ, r, _on())["f0_check"] == "above_lowest_o"
    assert tr.Q_BELOW_START == 256 and tr.Q_BELOW_START & tr.Q_REJECTED == 0


def test_a_floor_start_is_not_its_own_witness_when_start_support_floor_is_off():
    """A trace-floor start is the lowest persistent trace; it cannot say that the weaker samples under it are clutter.

    In route two at 900 km with a 5 m antenna and f_N under the sweep, the floor lies 2 to 6 times f_N, the weak samples
    under it are the real trace, and keeping the floor start drops them.  ``start_support_floor=False`` leaves that start
    to the old check; ``True`` is the rule as it was (the default since 29 December 2026 is False).
    """
    j = 30
    floor = FREQ[j] - HALF[j]
    r = _o([2, 5], j)
    pri = _pri(floor, "trace_floor", floor)
    assert tr.check_start(pri, FREQ, r, _on(start_support_floor=True))["f0_check"] == "kept_floor_supported"
    off = tr.check_start(pri, FREQ, r, _on(start_support_floor=False))
    assert off["f0_check"] != "kept_floor_supported"
    res = tr.check_start(_pri(FREQ[j - 2], "resonance_pair", floor), FREQ, r, _on(start_support_floor=False))
    assert res["f0_check"] == "kept_floor_supported"          # a resonance start still is


def test_start_support_floor_is_off_by_default_and_recorded_while_off():
    assert tr.TrackerSettings().start_support_floor is False
    assert tr.settings_record(tr.TrackerSettings())["start_support_floor"] is False
    assert "start_support_floor" not in tr.settings_record(tr.TrackerSettings(start_support_floor=True))
