"""Layer: tests
WP: WP6
Claims: C2
Status: implemented
Requirements: SCI-05

The O and X order switch of the tracker (F4, blocker 3).  The default rule of the tracker keeps O beyond X at every
frequency, but the X trace that the forward model implies from an O trace is the farther one over much of an ISIS-2 pass
(above about 2.4 MHz).  ``xo_order="predicted"`` replaces the rule by a separation of the two paths, with the predicted
X trace as the gate that tells them apart.  Off by default; the default tracker is not changed.
"""

from __future__ import annotations

import dataclasses

import numpy as np
import pytest
from tests.unit.test_isis_tracking import _ionogram

from tss.l3_signal import isis_tracking as it
from tss.l3_signal import tracker as trk


def _two_mode_scene():
    """The synthetic O trace of ``test_isis_tracking`` plus the X trace the tracker's own forward model implies, which
    lies a median of six cells beyond O above about 2.4 MHz."""
    ion, truth = _ionogram()
    ion = dataclasses.replace(ion, gyro_mhz=1.6)      # a strong field, so that the X trace stands a few cells off O as on a real pass
    f = ion.freq_mhz
    on = truth >= 0
    idx = np.flatnonzero(on)
    xp = trk.predict_x_range_m(f[idx] * 1e6, truth[idx] * 15.0e3, 1.0e6, 1400.0e3, ion.dipole_field, f[idx] * 1e6)
    amp = ion.amplitude.astype(float).copy()
    x_truth = np.full(f.size, -1)
    for i, x in zip(idx, xp, strict=True):
        if np.isfinite(x):
            j = int(round(x / 15.0e3))
            x_truth[i] = j
            amp[i, j] += 26.0 / 0.376
            amp[i, j - 1] += 13.0 / 0.376
    return dataclasses.replace(ion, amplitude=np.clip(np.round(amp), 0, 255).astype(np.uint8)), truth, x_truth


def _shares(res, ion, truth, x_truth):
    cells = res.range_m / 15.0e3
    hi = (truth >= 0) & (ion.freq_mhz > 2.4) & (x_truth >= 0)
    o = float(np.mean(np.abs(cells[hi, 0] - truth[hi]) <= 1.5))
    x = float(np.mean(np.abs(cells[hi, 1] - x_truth[hi]) <= 1.5))
    return o, x, int(hi.sum())


def test_the_switch_is_off_by_default_and_checked():
    assert trk.TrackerSettings().xo_order == "o_beyond"
    assert trk.TrackerSettings(xo_order="predicted").xo_order == "predicted"
    with pytest.raises(ValueError, match="xo_order"):
        trk.TrackerSettings(xo_order="x_beyond")


def test_the_settings_record_names_the_switch_only_while_it_is_on():
    assert "xo_order" not in trk.settings_record(trk.TrackerSettings())
    assert trk.settings_record(trk.TrackerSettings(xo_order="predicted"))["xo_order"] == "predicted"


def test_where_x_is_the_farther_trace_the_default_loses_it_and_the_switch_finds_both():
    ion, truth, x_truth = _two_mode_scene()
    assert np.sum((truth >= 0) & (ion.freq_mhz > 2.4) & (x_truth > truth)) >= 25      # the scene has X beyond O
    base = _shares(it.track_ionogram(ion, ion.dipole_field, ground_min_frac_hsat=9.0), ion, truth, x_truth)
    new = _shares(it.track_ionogram(ion, ion.dipole_field, ground_min_frac_hsat=9.0, xo_order="predicted"), ion, truth, x_truth)
    assert base[2] >= 40
    assert base[1] < 0.3                                  # the default finds the farther X on 11 % of them
    assert new[0] >= 0.8 and new[1] >= 0.6
    assert new[0] > base[0] and new[1] > base[1]


def test_the_default_tracker_gives_the_same_traces_with_the_default_named():
    ion, _ = _ionogram()
    a = it.track_ionogram(ion, ion.dipole_field, ground_min_frac_hsat=9.0)
    b = it.track_ionogram(ion, ion.dipole_field, ground_min_frac_hsat=9.0, xo_order="o_beyond")
    assert np.array_equal(a.range_m, b.range_m, equal_nan=True) and np.array_equal(a.quality, b.quality)
