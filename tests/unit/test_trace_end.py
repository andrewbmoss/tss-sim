"""The tracker's ``trace_end`` switch: where the O trace is cut before the cusp fit."""

from __future__ import annotations

import numpy as np
import pytest

from tss.l3_signal import isis_tracking as it
from tss.l3_signal.tracker import (
    Q_REJECTED,
    Q_TRACK_ONLY,
    TrackerSettings,
    settings_from,
    settings_record,
    trace_end,
)


def _trace(track_only=(), rejected=()):
    freq = np.linspace(1.0e6, 6.0e6, 11)          # half of the span is 3.5 MHz
    rng = np.linspace(100.0e3, 600.0e3, freq.size)
    qual = np.zeros(freq.size, dtype=int)
    qual[list(track_only)] |= Q_TRACK_ONLY
    qual[list(rejected)] |= Q_REJECTED
    return freq, rng, qual


def test_on_by_default_with_the_cut_limited():
    s = TrackerSettings()
    assert s.trace_end is True and s.trace_end_max_cut == 0.15
    assert settings_record(s)["trace_end_max_cut"] == 0.15


@pytest.mark.parametrize("preset", ["legacy", "low_start", "start_fix", "pre_freeze"])
def test_earlier_trackers_keep_it_off_and_their_record_is_unchanged(preset):
    s = TrackerSettings(preset=preset)
    assert s.trace_end is False
    assert not {k for k in settings_record(s) if k.startswith("trace_end")}
    assert TrackerSettings(preset=preset, trace_end=True).trace_end is True


def test_it_can_be_switched_off():
    assert not {k for k in settings_record(TrackerSettings(trace_end=False)) if k.startswith("trace_end")}


def test_the_isis2_adapter_keeps_it_off():
    assert it.ISIS_SETTINGS["trace_end"] is False
    assert settings_from(**it.ISIS_SETTINGS).trace_end is False


def test_ends_at_the_first_track_only_sample_in_the_upper_part():
    freq, rng, qual = _trace(track_only=(2, 7, 9))
    assert trace_end(freq, rng, qual, TrackerSettings(trace_end_max_cut=1.0)) == freq[7]


def test_a_track_only_sample_low_in_the_band_is_kept():
    freq, rng, qual = _trace(track_only=(4,))     # 3.0 MHz, below the half-way point
    assert np.isnan(trace_end(freq, rng, qual, TrackerSettings(trace_end_max_cut=1.0)))


def test_rejected_samples_are_not_counted():
    freq, rng, qual = _trace(track_only=(7,), rejected=(7,))
    assert np.isnan(trace_end(freq, rng, qual, TrackerSettings(trace_end_max_cut=1.0)))


def test_a_short_trace_is_left_alone():
    freq, rng, qual = _trace(track_only=(9,))
    rng[4:9] = np.nan
    rng[10] = np.nan
    rng[3] = np.nan
    assert np.isnan(trace_end(freq, rng, qual, TrackerSettings(trace_end_max_cut=1.0)))


def test_a_run_of_weak_samples_can_be_required():
    freq, rng, qual = _trace(track_only=(6, 8, 9))
    assert trace_end(freq, rng, qual, TrackerSettings(trace_end_run=2, trace_end_max_cut=1.0)) == freq[8]


def test_a_single_weak_sample_at_the_top_still_ends_the_trace():
    freq, rng, qual = _trace(track_only=(10,))
    assert trace_end(freq, rng, qual, TrackerSettings(trace_end_run=3)) == freq[10]


def test_a_cut_longer_than_the_limit_is_not_made():
    freq, rng, qual = _trace(track_only=(6, 10))  # cutting at 6 removes 5 of 11
    s = TrackerSettings(trace_end_max_cut=0.2)
    assert trace_end(freq, rng, qual, s) == freq[10]
