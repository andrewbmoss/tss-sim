"""The off-by-default tracker columns of ``wp6_coverage`` (``wp6_coverage.tracker_levels``).

The pure helpers (range jumps, distance to a flag, state changes) on small arrays, and that the switch leaves the hook alone
unless it is asked for.
"""

from __future__ import annotations

import numpy as np

from tss.studies import wp6_coverage as wc


def test_jump_flags_mark_a_step_back_and_a_long_step() -> None:
    r = np.array([100.0, 110.0, 120.0, 200.0, 210.0, 205.0, 215.0])
    f = wc.jump_flags(r)
    assert f.tolist() == [False, False, False, True, False, True, False]


def test_jump_flags_of_a_short_trace() -> None:
    assert not wc.jump_flags(np.array([5.0])).any()
    assert wc.jump_flags(np.array([5.0, 4.0])).tolist() == [False, True]


def test_distance_to_flag() -> None:
    f = np.array([False, False, True, False, False, False])
    assert wc.distance_to_flag(f).tolist() == [2.0, 1.0, 0.0, 1.0, 2.0, 3.0]
    assert wc.distance_to_flag(np.zeros(4, dtype=bool)).tolist() == [4.0] * 4


def test_switch_flags_count_state_changes() -> None:
    s = np.array([False, False, True, True, False, True])
    assert wc.switch_flags(s).tolist() == [False, False, True, False, True, True]


def test_tracker_columns_are_off_by_default() -> None:
    assert wc.DEFAULTS["tracker_levels"] is False
    assert len(set(wc.TRACKER_COLUMNS)) == len(wc.TRACKER_COLUMNS)
