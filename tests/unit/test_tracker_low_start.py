"""WP6 follow-on tracker: the ``low_start`` preset (ledge falls and the downward extension), off by default."""

from __future__ import annotations

import numpy as np
import pytest

from tss.l3_signal import tracker as tr

N_C, N_R = 40, 300


def _trace_img(ranges_cells: dict[int, int], snr_db: float = 20.0, seed: int = 5) -> np.ndarray:
    rng = np.random.default_rng(seed)
    img = 10 * np.log10(rng.exponential(size=(N_C, N_R)))
    for c, r in ranges_cells.items():
        img[c, r] = snr_db
    return img


def _ledge_trace() -> dict[int, int]:
    """A trace that rises to a ledge at column 19, falls 73 cells (146 km at 2 km) and rises again."""
    return {**{c: 100 + 5 * c for c in range(20)}, **{c: 122 + 2 * (c - 20) for c in range(20, 40)}}


def _path(img, s, **kw):
    start = np.zeros((N_C, N_R))
    path, _ = tr.viterbi_path(tr._llr(img, s), np.ones_like(img, dtype=bool), start, s.grid_m, s, **kw)
    return path


def test_the_preset_is_off_by_default():
    s = tr.TrackerSettings()
    assert s.preset == "current" and s.ledge_down_m == 0.0 and s.extend_low is False
    on = tr.TrackerSettings(preset="low_start")
    assert on.ledge_down_m > 0.0 and on.extend_low is True


def test_low_start_refuses_a_conflicting_field():
    with pytest.raises(ValueError):
        tr.TrackerSettings(preset="low_start", ledge_down_m=10e3)


def test_the_settings_record_is_unchanged_when_the_preset_is_off():
    keys = set(tr.settings_record(tr.TrackerSettings()))
    assert not {k for k in keys if k.startswith(("ledge_", "extend_"))}
    assert {"grid_m", "tbd_bias", "preset", "f0_check"} <= keys
    on = tr.settings_record(tr.TrackerSettings(preset="low_start"))
    assert on["extend_low"] is True and on["ledge_down_m"] > 0.0


def test_a_ledge_fall_splits_the_path_unless_it_is_allowed():
    truth = _ledge_trace()
    img = _trace_img(truth)
    off = _path(img, tr.TrackerSettings())
    assert sum(off[c] == r for c, r in truth.items()) <= 30  # part of one side is lost
    s = tr.TrackerSettings(preset="low_start")
    on = _path(img, s, ledges=True)
    assert sum(on[c] == r for c, r in truth.items()) >= 38


def test_ledges_are_off_unless_asked_for():
    """The X and ground searches do not pass ``ledges``, so the preset does not change them."""
    img = _trace_img(_ledge_trace())
    s = tr.TrackerSettings(preset="low_start")
    assert np.array_equal(_path(img, s), _path(img, tr.TrackerSettings()))


def test_one_strong_cell_below_a_ledge_is_not_tacked_on():
    truth = {c: 150 + c for c in range(30)}
    img = _trace_img(truth)
    img[31, 100] = 30.0  # one cell, 80 cells under the trace
    s = tr.TrackerSettings(preset="low_start")
    path = _path(img, s, ledges=True)
    assert path[31] != 100 and np.count_nonzero(path[:30] >= 0) >= 28


def test_the_extension_carries_the_path_down_to_the_start_of_the_trace():
    truth = {c: 100 + 3 * c for c in range(30)}
    img = _trace_img(truth)
    s = tr.TrackerSettings(preset="low_start")
    path = np.full(N_C, -1)
    for c in range(12, 30):
        path[c] = truth[c]
    out = tr.extend_low(path, img, np.ones_like(img, dtype=bool), s.grid_m, s)
    assert all(out[c] == truth[c] for c in range(2, 30))
    assert np.array_equal(out[12:], path[12:])


def test_the_extension_crosses_a_ledge_and_a_masked_column():
    truth = _ledge_trace()
    img = _trace_img(truth)
    allowed = np.ones_like(img, dtype=bool)
    allowed[10] = False  # a streak column
    s = tr.TrackerSettings(preset="low_start")
    path = np.full(N_C, -1)
    for c in range(20, 40):
        path[c] = truth[c]
    out = tr.extend_low(path, img, allowed, s.grid_m, s)
    assert sum(out[c] == truth[c] for c in range(20)) >= 18 and out[10] == -1


def test_the_extension_does_not_walk_into_noise():
    img = _trace_img({c: 150 + c for c in range(20, 40)}, seed=11)
    s = tr.TrackerSettings(preset="low_start")
    path = np.full(N_C, -1)
    for c in range(20, 40):
        path[c] = 150 + c
    out = tr.extend_low(path, img, np.ones_like(img, dtype=bool), s.grid_m, s)
    assert np.count_nonzero(out[:20] >= 0) <= 2


def test_the_extension_is_nothing_without_a_path():
    img = _trace_img({})
    s = tr.TrackerSettings(preset="low_start")
    path = np.full(N_C, -1)
    assert np.array_equal(tr.extend_low(path, img, np.ones_like(img, dtype=bool), s.grid_m, s), path)
