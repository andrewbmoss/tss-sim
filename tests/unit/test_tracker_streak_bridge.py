"""Layer: tests
WP: WP6
Claims: C2
Status: implemented
Requirements: SCI-05

The ringing bridge of the tracker (F4, blocker 1).  Columns that ring (a carrier, resonance ringing) are cut out of the
search, and a path may skip only ``max_gap`` columns, so a run of ringing columns longer than that ends the path and the O
trace starts after the last long run: on 46 ISIS-2 passes 41 % of the columns between TOPIST's first O sample and the
tracker's first are ringing columns.  ``streak_bridge=True`` lets a path cross them, at no cost and without counting against
``max_gap``, since a ringing column carries no evidence either way.  Off by default; the default tracker is not changed.
"""

from __future__ import annotations

import dataclasses

import numpy as np
from tests.unit.test_isis_tracking import _ionogram

from tss.l3_signal import isis_tracking as it
from tss.l3_signal import tracker as trk

RUN = 8                  # ringing columns, more than the default max_gap of 3
LEAD = 30                # trace columns before the run


def _ringing_scene():
    """The synthetic trace of ``test_isis_tracking`` with ``RUN`` ringing columns (the first 90 cells 40 dB hot) after the first ``LEAD``
    trace columns: the early part of the trace is cut off from the rest by a run longer than ``max_gap``."""
    ion, truth = _ionogram()
    on = np.flatnonzero(truth >= 0)
    ring = on[LEAD: LEAD + RUN]
    amp = ion.amplitude.astype(float).copy()
    amp[ring, :90] += 40.0 / 0.376                    # the near cells, 40 per cent of the column, ring: the carrier of a real pass
    return dataclasses.replace(ion, amplitude=np.clip(np.round(amp), 0, 255).astype(np.uint8)), truth, on[:LEAD], ring


def _found(res, truth, idx):
    return float(np.mean(np.abs(res.range_m[idx, 0] / 15.0e3 - truth[idx]) <= 1.5))


def test_the_switch_is_off_by_default_and_a_flag():
    assert trk.TrackerSettings().streak_bridge is False
    assert trk.TrackerSettings(streak_bridge=True).streak_bridge is True


def test_the_settings_record_names_the_switch_only_while_it_is_on():
    assert "streak_bridge" not in trk.settings_record(trk.TrackerSettings())
    assert trk.settings_record(trk.TrackerSettings(streak_bridge=True))["streak_bridge"] is True


def test_a_run_of_ringing_columns_cuts_the_default_path_and_the_bridge_crosses_it():
    ion, truth, lead, ring = _ringing_scene()
    s = trk.settings_from(**it.ISIS_SETTINGS)
    assert ring.size > s.max_gap
    kw = {"ground_min_frac_hsat": 9.0, "xo_order": "predicted"}      # the O path searched first, so X does not take the trace
    base = it.track_ionogram(ion, ion.dipole_field, **kw)
    new = it.track_ionogram(ion, ion.dipole_field, streak_bridge=True, **kw)
    after = np.flatnonzero(truth >= 0)[LEAD + RUN:]
    assert _found(base, truth, lead) < 0.3            # the default keeps the later part only
    assert _found(new, truth, lead) >= 0.8            # the bridge keeps the early part as well
    assert _found(new, truth, after) >= _found(base, truth, after) - 0.05 and _found(new, truth, after) >= 0.4
    assert np.all(np.isnan(new.range_m[ring, 0]))     # nothing is claimed in a ringing column


def test_the_bridge_does_not_change_a_scene_without_ringing():
    ion, truth = _ionogram()
    a = it.track_ionogram(ion, ion.dipole_field, ground_min_frac_hsat=9.0)
    b = it.track_ionogram(ion, ion.dipole_field, ground_min_frac_hsat=9.0, streak_bridge=True)
    assert np.array_equal(a.range_m, b.range_m, equal_nan=True) and np.array_equal(a.quality, b.quality)


def test_the_default_named_gives_the_same_traces():
    ion, _, _, _ = _ringing_scene()
    a = it.track_ionogram(ion, ion.dipole_field, ground_min_frac_hsat=9.0)
    b = it.track_ionogram(ion, ion.dipole_field, ground_min_frac_hsat=9.0, streak_bridge=False)
    assert np.array_equal(a.range_m, b.range_m, equal_nan=True) and np.array_equal(a.quality, b.quality)
