"""Layer: tests
WP: WP6
Claims: C2
Status: implemented
Requirements: SCI-05

The moving-trace start of the tracker (F4, blocker 1, the f_N prior).  ``fn_prior="trace_floor"`` (the default) takes the lowest
column with strong cells that persist, at any range, and on an ISIS-2 pass the spurs and smears of the low end satisfy that: the
floor is the first column of the sweep in 40 of 46 passes.  ``fn_prior="moving_trace"`` takes the lowest column from which a
chain of narrow hot cells rises scan line after scan line, as the group delay of the O echo does from the plasma frequency up
to the cusp: a fixed-range spur does not rise, a ringing bar is wide, and scattered cells seldom line up.  The default is not
changed.
"""

from __future__ import annotations

import dataclasses

import numpy as np
import pytest
from tests.unit.test_isis_tracking import _ionogram

from tss.l3_signal import isis_tracking as it
from tss.l3_signal import tracker as trk


def _spur_scene():
    """The synthetic trace of ``test_isis_tracking`` (it starts at 1.02 MHz and rises) with two narrow spurs at fixed ranges, 40
    cells apart, in every column below the trace: persistent strong cells that do not move."""
    ion, truth = _ionogram()
    amp = ion.amplitude.astype(float).copy()
    low = ion.freq_mhz < 1.0
    for j in (100, 140):
        amp[low, j] += 30.0 / 0.376
    return dataclasses.replace(ion, amplitude=np.clip(np.round(amp), 0, 255).astype(np.uint8)), truth


def _prior(ion, **kw):
    return it.track_ionogram(ion, ion.dipole_field, ground_min_frac_hsat=9.0, **kw).info["priors"]


def test_the_prior_is_checked_and_the_default_is_the_trace_floor():
    assert trk.TrackerSettings().fn_prior == "trace_floor"
    assert trk.TrackerSettings(fn_prior="moving_trace").fn_prior == "moving_trace"
    with pytest.raises(ValueError, match="fn_prior"):
        trk.TrackerSettings(fn_prior="rising")


def test_fixed_range_spurs_set_the_default_floor_and_the_moving_trace_looks_past_them():
    ion, _ = _spur_scene()
    base = _prior(ion)
    new = _prior(ion, fn_prior="moving_trace")
    assert base["f_n_hz"] < 0.6e6                                  # the default takes the spurs for a trace
    # the prior the search used (the later check against the lowest O sample may replace it: the low-end extension follows the spur)
    used = new.get("f_n_unchecked_hz", new["f_n_hz"])
    assert 0.9e6 <= used <= 1.05e6 and new.get("f_n_unchecked_method", new["f_n_method"]) == "moving_trace"   # the trace starts at 1.02 MHz


def test_the_moving_trace_start_follows_a_trace_that_rises():
    ion, truth = _ionogram()
    new = _prior(ion, fn_prior="moving_trace")
    assert 0.9e6 <= new.get("f_n_unchecked_hz", new["f_n_hz"]) <= 1.05e6


def test_nothing_rising_leaves_the_floor_prior():
    ion, _ = _ionogram()
    amp = np.full(ion.amplitude.shape, 60.0)                       # no echo at all, so no chain
    flat = dataclasses.replace(ion, amplitude=np.clip(np.round(amp), 0, 255).astype(np.uint8))
    a = it.track_ionogram(flat, flat.dipole_field, ground_min_frac_hsat=9.0)
    b = it.track_ionogram(flat, flat.dipole_field, ground_min_frac_hsat=9.0, fn_prior="moving_trace")
    np.testing.assert_equal(a.info["priors"]["f_n_hz"], b.info["priors"]["f_n_hz"])
    assert b.info["priors"]["f_n_method"] != "moving_trace"


def test_the_default_named_gives_the_same_traces():
    ion, _ = _spur_scene()
    a = it.track_ionogram(ion, ion.dipole_field, ground_min_frac_hsat=9.0)
    b = it.track_ionogram(ion, ion.dipole_field, ground_min_frac_hsat=9.0, fn_prior="trace_floor")
    assert np.array_equal(a.range_m, b.range_m, equal_nan=True) and np.array_equal(a.quality, b.quality)
