"""The tracker's ``trace_end`` switch: where the O trace is cut before the cusp fit."""

from __future__ import annotations

import numpy as np

from tss.l3_signal.tracker import (
    Q_REJECTED,
    Q_TRACK_ONLY,
    TrackerSettings,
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


def test_off_by_default_and_left_out_of_the_record():
    s = TrackerSettings()
    assert not s.trace_end
    assert not {"trace_end", "trace_end_from"} & set(settings_record(s))
    assert settings_record(TrackerSettings(trace_end=True))["trace_end_from"] == 0.5


def test_ends_at_the_first_track_only_sample_in_the_upper_part():
    freq, rng, qual = _trace(track_only=(2, 7, 9))
    assert trace_end(freq, rng, qual, TrackerSettings(trace_end=True)) == freq[7]


def test_a_track_only_sample_low_in_the_band_is_kept():
    freq, rng, qual = _trace(track_only=(4,))     # 3.0 MHz, below the half-way point
    assert np.isnan(trace_end(freq, rng, qual, TrackerSettings(trace_end=True)))


def test_rejected_samples_are_not_counted():
    freq, rng, qual = _trace(track_only=(7,), rejected=(7,))
    assert np.isnan(trace_end(freq, rng, qual, TrackerSettings(trace_end=True)))


def test_a_short_trace_is_left_alone():
    freq, rng, qual = _trace(track_only=(9,))
    rng[4:9] = np.nan
    rng[10] = np.nan
    rng[3] = np.nan
    assert np.isnan(trace_end(freq, rng, qual, TrackerSettings(trace_end=True)))


def test_a_run_of_weak_samples_can_be_required():
    freq, rng, qual = _trace(track_only=(6, 8, 9))
    assert trace_end(freq, rng, qual, TrackerSettings(trace_end=True, trace_end_run=2)) == freq[8]


def test_a_single_weak_sample_at_the_top_still_ends_the_trace():
    freq, rng, qual = _trace(track_only=(10,))
    assert trace_end(freq, rng, qual, TrackerSettings(trace_end=True, trace_end_run=3)) == freq[10]


def test_a_cut_longer_than_the_limit_is_not_made():
    freq, rng, qual = _trace(track_only=(6, 10))  # cutting at 6 removes 5 of 11
    s = TrackerSettings(trace_end=True, trace_end_max_cut=0.2)
    assert trace_end(freq, rng, qual, s) == freq[10]
