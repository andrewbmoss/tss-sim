"""The two switches on the tracker's rise limit: ``rise_relaxed`` (on by default at 0.60 since the freeze of
15 December 2026) and ``rise_per_gap`` (off).  The path tests run on the tracker of before the freeze, at 0.45."""

import numpy as np
import pytest

from tss.l3_signal import tracker as tr

GRID_M = 2.0e3
N_R = 301


def _settings(**kw):
    return tr.TrackerSettings(**{"preset": "pre_freeze", "up_frac_relaxed": 0.45, **kw})


def _path(score, s, masked=()):
    n_c, n_r = score.shape
    allowed = np.ones((n_c, n_r), dtype=bool)
    allowed[list(masked)] = False
    path, _ = tr.viterbi_path(score, allowed, np.zeros((n_c, n_r)), s.grid_m, s)
    return path


def _image(ranges_m):
    """A score image: -6 everywhere (noise), +4 at the echo of each column that has one."""
    score = np.full((len(ranges_m), N_R), -6.0)
    for i, r in enumerate(ranges_m):
        if r is not None:
            score[i, int(round(r / GRID_M))] = 4.0
    return score


# A flat trace, one column without an echo, then 100 km higher: the limit at 220 km is 0.35 x 220 = 77 km.
GAPPED = [120e3, 120e3, 120e3, None, 220e3, 222e3, 224e3]


def _found(score_ranges, path):
    return [i for i, r in enumerate(score_ranges) if r is not None and path[i] == int(round(r / GRID_M))]


def test_the_default_relaxes_the_limit_to_060_and_leaves_per_gap_off():
    s = tr.TrackerSettings()
    assert s.rise_relaxed is True and s.rise_frac == s.up_frac_relaxed == 0.60 and s.rise_per_gap is False
    record = tr.settings_record(s)
    assert record["rise_relaxed"] is True and record["up_frac_relaxed"] == 0.60 and "rise_per_gap" not in record


@pytest.mark.parametrize("preset", ["legacy", "low_start", "start_fix", "pre_freeze"])
def test_an_earlier_tracker_keeps_the_limit_unless_the_switch_is_given(preset):
    assert tr.TrackerSettings(preset=preset).rise_relaxed is False
    on = tr.TrackerSettings(preset=preset, rise_relaxed=True, up_frac_relaxed=0.45)
    assert on.rise_relaxed is True and on.rise_frac == 0.45


def test_both_switches_off_are_not_recorded():
    s = _settings()
    assert s.rise_relaxed is False and s.rise_per_gap is False
    assert s.rise_frac == s.up_frac
    keys = set(tr.settings_record(s))
    assert not keys & {"rise_relaxed", "up_frac_relaxed", "rise_per_gap", "rise_per_gap_most"}


def test_each_switch_is_recorded_only_while_on():
    relaxed = tr.settings_record(_settings(rise_relaxed=True))
    assert relaxed["rise_relaxed"] is True and relaxed["up_frac_relaxed"] == 0.45 and "rise_per_gap" not in relaxed
    per_gap = tr.settings_record(_settings(rise_per_gap=True))
    assert per_gap["rise_per_gap"] is True and "rise_relaxed" not in per_gap and "up_frac_relaxed" not in per_gap
    assert _settings(rise_relaxed=True).rise_frac == 0.45


def test_the_per_gap_allowance_follows_a_rise_across_a_missing_sounding():
    score = _image(GAPPED)
    off = _path(score, _settings(), masked=[3])
    assert _found(GAPPED, off) != [0, 1, 2, 4, 5, 6]
    on = _path(score, _settings(rise_per_gap=True), masked=[3])
    assert _found(GAPPED, on) == [0, 1, 2, 4, 5, 6] and on[3] == -1


def test_the_per_gap_allowance_skips_where_the_fixed_limit_steps_through_noise():
    score = _image(GAPPED)
    off = _path(score, _settings())
    on = _path(score, _settings(rise_per_gap=True))
    assert off[3] >= 0 and on[3] == -1
    assert _found(GAPPED, on) == [0, 1, 2, 4, 5, 6]


def test_the_per_gap_allowance_leaves_a_step_between_neighbours_as_it_was():
    jump = [120e3, 120e3, 120e3, 220e3, 222e3, 224e3]
    score = _image(jump)
    off = _path(score, _settings())
    on = _path(score, _settings(rise_per_gap=True, max_gap=0))
    assert np.array_equal(_path(score, _settings(max_gap=0)), on)
    assert _found(jump, off) != list(range(6))


def test_without_skipped_columns_the_per_gap_switch_changes_nothing():
    score = np.random.default_rng(3).normal(-1.0, 4.0, size=(25, N_R))
    for extra in ({}, {"rise_relaxed": True}):
        a = _path(score, _settings(max_gap=0, **extra))
        b = _path(score, _settings(max_gap=0, rise_per_gap=True, **extra))
        assert np.array_equal(a, b)


def test_the_relaxed_limit_allows_a_step_between_the_two_limits():
    # 130 to 230 km is a rise of 100 km; at 230 km the limits are 80 km (0.35) and 104 km (0.45).
    step = [130e3, 130e3, 130e3, 230e3, 232e3, 234e3]
    score = _image(step)
    assert _found(step, _path(score, _settings())) != list(range(6))
    assert _found(step, _path(score, _settings(rise_relaxed=True))) == list(range(6))


@pytest.mark.parametrize("per_gap, reached", [(False, False), (True, True)])
def test_the_low_extension_counts_the_allowance_the_same_way(per_gap, reached):
    truth = [120e3, 120e3, 120e3, None, 220e3, 222e3, 224e3]
    img = np.full((len(truth), N_R), -20.0)
    for i, r in enumerate(truth):
        if r is not None:
            img[i, int(round(r / GRID_M))] = 20.0
    path = np.full(len(truth), -1)
    path[4:] = [110, 111, 112]
    s = _settings(rise_per_gap=per_gap, min_track_score=1.0)
    allowed = np.ones_like(img, dtype=bool)
    allowed[3] = False
    out = tr.extend_low(path, img, allowed, GRID_M, s)
    assert (out[:3].tolist() == [60, 60, 60]) is reached


def test_the_guarded_form_is_recorded_and_counts_the_limit_at_most_that_often():
    s = _settings(rise_per_gap=True, rise_per_gap_most=2)
    assert tr.settings_record(s)["rise_per_gap_most"] == 2
    assert "rise_per_gap_most" not in tr.settings_record(_settings(rise_per_gap=True))
    assert "rise_per_gap_most" not in tr.settings_record(_settings(rise_per_gap_most=2))
    assert [int(s.rise_times(n)) for n in (1, 2, 3, 4)] == [1, 2, 2, 2]
    assert [int(_settings(rise_per_gap=True).rise_times(n)) for n in (1, 2, 4)] == [1, 2, 4]
    assert [int(_settings().rise_times(n)) for n in (1, 2, 4)] == [1, 1, 1]
    with pytest.raises(ValueError, match="rise_per_gap_most"):
        _settings(rise_per_gap_most=-1)


def test_the_guarded_form_follows_one_missing_sounding_and_not_a_longer_climb_across_three():
    score = _image(GAPPED)
    one = _path(score, _settings(rise_per_gap=True, rise_per_gap_most=2), masked=[3])
    assert _found(GAPPED, one) == [0, 1, 2, 4, 5, 6]
    # Three soundings without an echo, then 310 km higher: within four times the limit at 430 km, not within twice.
    far = [120e3, 120e3, 120e3, None, None, None, 430e3, 432e3, 434e3]
    score = _image(far)
    masked = [3, 4, 5]
    assert _found(far, _path(score, _settings(rise_per_gap=True), masked=masked)) == [0, 1, 2, 6, 7, 8]
    guarded = _path(score, _settings(rise_per_gap=True, rise_per_gap_most=2), masked=masked)
    assert _found(far, guarded) != [0, 1, 2, 6, 7, 8]


def test_the_guarded_form_with_a_high_bound_is_the_unguarded_one():
    score = np.random.default_rng(5).normal(-1.0, 4.0, size=(25, N_R))
    a = _path(score, _settings(rise_per_gap=True))
    b = _path(score, _settings(rise_per_gap=True, rise_per_gap_most=10))
    assert np.array_equal(a, b)
