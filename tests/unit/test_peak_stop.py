"""The tracker's ``peak_stop`` switch: where the O trace is cut once the echo is lost."""

from __future__ import annotations

import numpy as np

from tss.l3_signal import isis_tracking as it
from tss.l3_signal.tracker import (
    Q_REJECTED,
    TrackerSettings,
    peak_stop,
    settings_from,
    settings_record,
)

ON = TrackerSettings(peak_stop=True)
KEYS = {"peak_stop", "peak_stop_snr_db", "peak_stop_penalty", "peak_stop_near_m"}


def _trace(n=20, strong_to=12, weak=(), strong=(), near=()):
    """``strong_to`` strong samples and then noise; ``weak`` and ``strong`` override single samples."""
    freq = np.linspace(1.0e6, 6.0e6, n)
    rng = np.full(n, 900.0e3)
    snr = np.where(np.arange(n) < strong_to, 40.0, 3.0)
    snr[list(weak)] = 3.0
    snr[list(strong)] = 40.0
    rng[list(near)] = 45.0e3
    return freq, rng, snr, np.zeros(n, dtype=int)


def test_off_by_default_and_left_out_of_the_record():
    s = TrackerSettings()
    assert s.peak_stop is False
    assert not KEYS & set(settings_record(s))
    assert not KEYS & set(settings_record(settings_from(**it.ISIS_SETTINGS)))
    assert KEYS <= set(settings_record(ON))


def test_cuts_where_the_echo_is_lost():
    freq, rng, snr, qual = _trace()
    assert peak_stop(freq, rng, snr, qual, ON) == freq[12]


def test_a_short_gap_and_a_lone_strong_sample_do_not_move_the_cut():
    freq, rng, snr, qual = _trace(weak=(6,), strong=(17,))
    assert peak_stop(freq, rng, snr, qual, ON) == freq[12]


def test_strong_resonances_at_near_range_do_not_count():
    freq, rng, snr, qual = _trace(strong_to=20, near=range(10, 20))
    assert peak_stop(freq, rng, snr, qual, ON) == freq[10]


def test_a_missing_snr_is_weak():
    freq, rng, snr, qual = _trace()
    snr[12:] = np.nan
    assert peak_stop(freq, rng, snr, qual, ON) == freq[12]


def test_nothing_is_cut_without_a_strong_sample_or_past_the_last_one():
    freq, rng, snr, qual = _trace(strong_to=0)
    assert np.isnan(peak_stop(freq, rng, snr, qual, ON))
    freq, rng, snr, qual = _trace(strong_to=20)
    assert np.isnan(peak_stop(freq, rng, snr, qual, ON))


def test_rejected_samples_are_not_read():
    freq, rng, snr, qual = _trace(strong_to=20)
    qual[15:] = Q_REJECTED
    assert np.isnan(peak_stop(freq, rng, snr, qual, ON))
