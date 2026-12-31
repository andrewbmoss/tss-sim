"""The ``ring_partner`` start option: the f_N partner of a ringing upper hybrid need not ring from zero range (on by default)."""

from __future__ import annotations

import numpy as np

from tss.l3_signal import tracker as tr

FREQ = 338e3 * 1.05 ** np.arange(50)
N_R = 300
GRID_M = 2.0e3
F_H = 350e3
F_N = 800e3


def _col(f_hz: float) -> int:
    return int(np.argmin(np.abs(FREQ - f_hz)))


def _noise(seed: int = 3) -> np.ndarray:
    rng = np.random.default_rng(seed)
    return np.minimum(10 * np.log10(rng.exponential(size=(FREQ.size, N_R))), 6.0)


def _scene(weak_f_n: bool = True):
    """The upper hybrid rings from the first cell; f_N rings from cell 14 (28 km) on, past the 22 km window, when ``weak_f_n``."""
    img = _noise()
    i_n = _col(F_N)
    i_uh = _col(float(np.hypot(F_N, F_H)))
    img[i_uh, :] = 30.0
    img[i_n, 14 if weak_f_n else 0:] = 30.0
    for i in range(i_uh + 2, FREQ.size):
        img[i, 150] = 25.0                   # the trace goes on above the upper hybrid
    return img, i_n, i_uh


def _priors(s: tr.TrackerSettings, weak_f_n: bool = True):
    img, i_n, i_uh = _scene(weak_f_n)
    streak = tr.streak_columns(img, GRID_M, s)
    ring = tr.ring_columns(img, GRID_M, s)
    return tr.onboard_priors(FREQ, img, streak, F_H, GRID_M, s, ring=ring), i_n, i_uh, ring


def test_the_option_is_on_by_default_and_not_recorded_while_off():
    s = tr.TrackerSettings()
    assert s.ring_partner is True and tr.settings_record(s)["ring_partner"] is True
    assert "ring_partner" not in tr.settings_record(tr.TrackerSettings(ring_partner=False))
    assert "ring_partner" not in tr.settings_record(tr.TrackerSettings(ring_zero=False))


def test_a_weak_f_n_fails_the_ring_test_and_the_upper_hybrid_is_read_as_f_n_while_the_option_is_off():
    got, i_n, i_uh, ring = _priors(tr.TrackerSettings(uh_start=False, ring_partner=False))
    assert ring[i_uh] and not ring[i_n]
    assert got["f_n_method"] == "resonance" and got["f_n_hz"] == FREQ[i_uh]


def test_on_the_weak_f_n_is_the_partner_of_the_ringing_upper_hybrid():
    got, i_n, i_uh, _ = _priors(tr.TrackerSettings(uh_start=False))
    assert got["f_n_method"] == "resonance_pair" and got["f_n_hz"] == FREQ[i_n]


def test_the_option_changes_nothing_when_f_n_rings_from_zero_already():
    off, i_n, _, _ = _priors(tr.TrackerSettings(uh_start=False, ring_partner=False), weak_f_n=False)
    on, _, _, _ = _priors(tr.TrackerSettings(uh_start=False), weak_f_n=False)
    assert off["f_n_hz"] == on["f_n_hz"] == FREQ[i_n] and off["f_n_method"] == on["f_n_method"] == "resonance_pair"


def test_a_column_that_is_not_where_f_n_would_be_is_not_taken():
    """No streak column at the partner position: the upper hybrid stays the reading."""
    s = tr.TrackerSettings(uh_start=False)
    img, i_n, i_uh = _scene()
    img[i_n, :] = _noise()[i_n, :]
    streak = tr.streak_columns(img, GRID_M, s)
    ring = tr.ring_columns(img, GRID_M, s)
    got = tr.onboard_priors(FREQ, img, streak, F_H, GRID_M, s, ring=ring)
    assert got["f_n_method"] == "resonance" and got["f_n_hz"] == FREQ[i_uh]


def test_without_ring_zero_the_option_is_ignored():
    off, _, _, _ = _priors(tr.TrackerSettings(uh_start=False, ring_zero=False, ring_partner=False))
    on, _, _, _ = _priors(tr.TrackerSettings(uh_start=False, ring_zero=False))
    assert off["f_n_hz"] == on["f_n_hz"] and off["f_n_method"] == on["f_n_method"]
