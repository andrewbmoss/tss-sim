"""A down sweep through L3 (WP5 Phase 5): the columns ascending and the echo's lag the other way."""

from __future__ import annotations

import numpy as np

from tss import sweep_law


def test_the_columns_of_a_down_sweep_are_in_ascending_frequency():
    from tss.interfaces import ReceivedSignal
    from tss.l3_signal import BaselineSignalProcessing

    down = sweep_law.stepped_schedule(2.0e6, 1.2e7, 26.8e-3, direction=-1)
    fs = 8.0e4
    n = int(down.sweep_period_s * fs)
    rec = ReceivedSignal(samples=np.zeros((1, n), dtype=complex), fs_hz=fs, sweep=down)
    centres = [sp.centre_frequency_hz for sp in BaselineSignalProcessing(dispersion="none").spectra(rec)]
    assert np.all(np.diff(centres) > 0.0)


def test_the_echo_lag_correction_changes_sign_on_a_down_sweep():
    from tss.l3_signal import tracker as tk

    class _Spectrum:
        beat_hz = np.arange(4.0) * 100.0
        range_m = np.arange(4.0) * 1.0e3
        range_resolution_m = 1.0e3
        window = "hann"
        centre_frequency_hz = 5.0e6
        enbw_bins = 1.5
        bin_spacing_m = 250.0

    s = tk.TrackerSettings(edge_policy="peak")     # no smear term, the lag alone
    freq = np.array([4.0e6, 5.0e6, 6.0e6])
    rng = np.array([[3.0e5], [4.0e5], [5.0e5]])
    bins = np.zeros((3, 1), dtype=int)
    spectra = [_Spectrum()] * 3
    up = tk._dispersion_corrections(spectra, freq, rng, bins, s, direction=1)
    down = tk._dispersion_corrections(spectra, freq, rng, bins, s, direction=-1)
    assert np.all(up > 0.0)
    np.testing.assert_allclose(down, -up)
