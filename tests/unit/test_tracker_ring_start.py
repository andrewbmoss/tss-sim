"""The ``ring_zero`` start rule: a resonance column has to ring from zero range (on by default since 29 December 2026)."""

from __future__ import annotations

import numpy as np

from tss.l3_signal import tracker as tr

FREQ = 338e3 * 1.05 ** np.arange(50)
N_R = 300
GRID_M = 2.0e3


def _col(f_hz: float) -> int:
    return int(np.argmin(np.abs(FREQ - f_hz)))


def _noise(seed: int = 3) -> np.ndarray:
    rng = np.random.default_rng(seed)
    return np.minimum(10 * np.log10(rng.exponential(size=(FREQ.size, N_R))), 6.0)


def _scene():
    """A resonance at f_N, and a first trace column four columns above it that is hot over a third of the range."""
    f_n = 800e3
    img = _noise()
    i_n = _col(f_n)
    img[i_n, :] = 30.0                       # the ring: hot from the first cell outwards
    i_t = i_n + 4
    img[i_t, 40:140] = 25.0                  # the echo of a strong antenna: hot from 80 km, a third of the column
    for i in range(i_t + 1, FREQ.size):
        img[i, 150] = 25.0                   # the trace goes on
    return img, i_n, i_t


def _priors(s: tr.TrackerSettings):
    img, i_n, i_t = _scene()
    streak = tr.streak_columns(img, GRID_M, s)
    ring = tr.ring_columns(img, GRID_M, s)
    return tr.onboard_priors(FREQ, img, streak, 0.13e6, GRID_M, s, ring=ring), i_n, i_t, streak, ring


def test_the_option_is_on_by_default_and_not_recorded_while_off():
    s = tr.TrackerSettings()
    assert s.ring_zero is True
    rec = tr.settings_record(s)
    assert rec["ring_zero"] is True and rec["ring_zero_m"] == 22.0e3 and rec["ring_zero_fraction"] == 0.09
    off = tr.settings_record(tr.TrackerSettings(ring_zero=False))
    assert not any(k.startswith("ring_zero") for k in off)


def test_a_column_that_rings_from_zero_range_is_a_ring_and_an_echo_column_is_not():
    s = tr.TrackerSettings(ring_zero=True, uh_start=False)
    img, i_n, i_t = _scene()
    ring = tr.ring_columns(img, GRID_M, s)
    assert ring[i_n] and not ring[i_t]
    streak = tr.streak_columns(img, GRID_M, s)
    assert streak[i_n] and streak[i_t], "the whole-column rule takes both, which is the fault"


def test_off_the_start_is_the_echo_column_and_on_it_is_the_resonance():
    off, i_n, i_t, _, _ = _priors(tr.TrackerSettings(ring_zero=False, uh_start=False))
    assert off["f_n_hz"] == FREQ[i_t] and off["f_n_method"] == "resonance"
    on, _, _, _, _ = _priors(tr.TrackerSettings(ring_zero=True, uh_start=False))
    assert on["f_n_hz"] == FREQ[i_n] and on["f_n_method"] == "resonance"


def test_no_ring_argument_leaves_the_start_alone_even_with_the_option_on():
    s = tr.TrackerSettings(ring_zero=True, uh_start=False)
    img, i_n, i_t = _scene()
    streak = tr.streak_columns(img, GRID_M, s)
    got = tr.onboard_priors(FREQ, img, streak, 0.13e6, GRID_M, s)
    assert got["f_n_hz"] == FREQ[i_t]


def test_a_ring_with_a_ripple_in_it_still_counts():
    """A resonance's rows are spaced; the first cell or two may be under the threshold."""
    s = tr.TrackerSettings(ring_zero=True, uh_start=False)
    img = _noise()
    i_n = _col(800e3)
    img[i_n, :] = 30.0
    img[i_n, 0:3] = 0.0
    img[i_n, 5:200:11] = 0.0
    assert tr.ring_columns(img, GRID_M, s)[i_n]


def test_a_partner_column_that_does_not_ring_from_zero_still_leaves_the_upper_hybrid_reading_ambiguous():
    """The partner check asks whether a line sits where f_UH would be; a column that is not a zero-range ring may still be f_UH.

    In a 5 m scene the real upper hybrid first rang 12 km out (with a 16 km window).  Taking it out of the check read f_N as an upper hybrid and put the start at
    0.55 f_N.  The check keeps every streak column; only the candidates for the start are limited to rings.
    """
    import math

    f_n, f_h = 800e3, 250e3
    f_uh = math.hypot(f_n, f_h)
    img = _noise()
    i_n, i_u = _col(f_n), _col(f_uh)
    img[i_n, :] = 30.0
    img[i_u, 14:] = 30.0                                   # rings, but from 28 km: not a zero-range ring
    s = tr.TrackerSettings(ring_zero=True)
    streak = tr.streak_columns(img, GRID_M, s)
    ring = tr.ring_columns(img, GRID_M, s)
    assert streak[i_u] and not ring[i_u]
    on = tr.onboard_priors(FREQ, img, streak, f_h, GRID_M, s, ring=ring)
    off = tr.onboard_priors(FREQ, img, streak, f_h, GRID_M, tr.TrackerSettings(ring_zero=False))
    assert on["f_n_hz"] == off["f_n_hz"] == FREQ[i_n] and on["f_n_method"] != "resonance_uh"
