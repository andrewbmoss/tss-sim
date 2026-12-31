"""Layer: tests
WP: WP7
Claims: C2
Status: implemented
Requirements: SCI-07, INS-08

The ``ox_gap`` option of the tracker (on by default since 29 December 2026): an O path that crosses a gap and lands on the X echo the O samples before
the gap imply does not keep those samples as O.  Built on the synthetic two-mode scene of ``test_tracker_xo_order``.
"""

from __future__ import annotations

import numpy as np
from tests.unit.test_tracker_xo_order import _two_mode_scene

from tss.l3_signal import isis_tracking as it
from tss.l3_signal import ox_jumps as oj
from tss.l3_signal import tracker as trk

GRID = 15.0e3


def _scene():
    ion, truth, x_truth = _two_mode_scene()
    spectra = it.columns_from_ionogram(ion)[0]
    f_img, r_img, img = oj.image_from_spectra(spectra)
    r_grid = (np.arange(img.shape[1]) + 0.5) * GRID
    return ion, f_img, r_grid, np.where(truth >= 0, truth, -1), np.where(x_truth >= 0, x_truth, -1)


def _call(ion, f_img, r_grid, p_o, p_x, **kw):
    s = trk.TrackerSettings(ox_gap=True, **kw)
    return trk.drop_gap_x(p_o, p_x, r_grid, f_img, f_start_hz=1.0e6, h_sat_m=float(ion.alt_km) * 1e3, fld=ion.dipole_field, s=s)


def test_the_option_is_on_by_default_and_recorded_only_when_on():
    s = trk.TrackerSettings()
    assert s.ox_gap is True
    rec = trk.settings_record(s)
    assert rec["ox_gap"] is True and rec["ox_gap_hop_m"] == 50.0e3 and rec["ox_gap_min_cols"] == 3
    assert not any(k.startswith("ox_gap") for k in trk.settings_record(trk.TrackerSettings(ox_gap=False)))


def test_the_real_isis_settings_and_the_old_presets_leave_it_off():
    for preset in ("legacy", "start_fix", "pre_freeze"):
        assert trk.TrackerSettings(preset=preset).ox_gap is False
    for preset in ("low_start", "current"):
        assert trk.TrackerSettings(preset=preset).ox_gap is True
    assert trk.settings_from(**it.ISIS_SETTINGS).ox_gap is False


def test_samples_after_a_gap_that_sit_on_the_predicted_x_echo_are_taken_off_the_o_path():
    ion, f_img, r_grid, truth, x_truth = _scene()
    gap = (f_img > 2.9e6) & (f_img < 3.5e6) & (truth >= 0)
    on_x = (f_img >= 3.5e6) & (f_img < 4.3e6) & (x_truth >= 0) & (truth >= 0)
    assert gap.sum() >= 3 and on_x.sum() >= 5
    assert np.median(x_truth[on_x] - truth[on_x]) * GRID > 50.0e3           # the X echo stands well beyond O
    back = (f_img >= 4.3e6) & (f_img < 4.6e6) & (truth >= 0)                # a second gap, and then O again
    p_o = np.where(gap | back, -1, truth)
    p_o = np.where(on_x, x_truth, p_o)                                      # the path crossed the gap onto X
    p_x = np.full_like(p_o, -1)
    new_o, new_x, info = _call(ion, f_img, r_grid, p_o, p_x)
    assert np.all(new_o[on_x] == -1)
    assert np.all(new_x[on_x] == x_truth[on_x])                             # the samples go to the X path
    after = (f_img >= 4.6e6) & (truth >= 0)
    assert np.array_equal(new_o[after], p_o[after]) and np.array_equal(new_o[f_img < 2.9e6], p_o[f_img < 2.9e6])
    assert info["dropped_columns"] == int(on_x.sum()) and info["dropped_segments"] == 1


def test_a_gap_that_o_crosses_to_o_changes_nothing():
    ion, f_img, r_grid, truth, x_truth = _scene()
    gap = (f_img > 2.9e6) & (f_img < 3.5e6) & (truth >= 0)
    p_o = np.where(gap, -1, truth)
    new_o, new_x, info = _call(ion, f_img, r_grid, p_o, np.full_like(p_o, -1))
    assert np.array_equal(new_o, p_o) and info["dropped_columns"] == 0


def test_a_jump_that_is_not_on_the_predicted_x_echo_is_kept():
    ion, f_img, r_grid, truth, x_truth = _scene()
    gap = (f_img > 2.9e6) & (f_img < 3.5e6) & (truth >= 0)
    far = (f_img >= 3.5e6) & (f_img < 4.3e6) & (truth >= 0)
    p_o = np.where(gap, -1, truth)
    p_o = np.where(far, truth + 12, p_o)                                    # 180 km beyond O, and not where X is
    new_o, _, info = _call(ion, f_img, r_grid, p_o, np.full_like(p_o, -1))
    assert np.array_equal(new_o, p_o) and info["dropped_columns"] == 0


def test_a_hop_under_the_limit_is_not_examined():
    ion, f_img, r_grid, truth, x_truth = _scene()
    gap = (f_img > 2.9e6) & (f_img < 3.5e6) & (truth >= 0)
    on_x = (f_img >= 3.5e6) & (f_img < 4.3e6) & (x_truth >= 0) & (truth >= 0)
    p_o = np.where(on_x, x_truth, np.where(gap, -1, truth))
    new_o, _, info = _call(ion, f_img, r_grid, p_o, np.full_like(p_o, -1), ox_gap_hop_m=1.0e7)
    assert np.array_equal(new_o, p_o) and info["dropped_columns"] == 0


def test_a_short_path_before_the_gap_is_not_enough_to_predict_from():
    ion, f_img, r_grid, truth, x_truth = _scene()
    on = np.flatnonzero(truth >= 0)
    p_o = np.full_like(truth, -1)
    p_o[on[:2]] = truth[on[:2]]
    x_on = np.flatnonzero((x_truth >= 0) & (f_img > 3.5e6))[:6]
    p_o[x_on] = x_truth[x_on]
    new_o, _, info = _call(ion, f_img, r_grid, p_o, np.full_like(p_o, -1))
    assert np.array_equal(new_o, p_o) and info["dropped_columns"] == 0


def test_a_one_step_rise_onto_the_x_echo_with_no_gap_is_taken_off_the_o_path_too():
    ion, f_img, r_grid, truth, x_truth = _scene()
    on_x = (f_img >= 3.5e6) & (f_img < 4.3e6) & (x_truth >= 0) & (truth >= 0)
    back = (f_img >= 4.3e6) & (f_img < 4.6e6) & (truth >= 0)
    p_o = np.where(back, -1, truth)
    p_o = np.where(on_x, x_truth, p_o)                                      # no column is missing before the X run
    assert not np.any((p_o < 0) & (f_img > 2.0e6) & (f_img < 3.5e6) & (truth >= 0))
    new_o, new_x, info = _call(ion, f_img, r_grid, p_o, np.full_like(p_o, -1))
    assert np.all(new_o[on_x] == -1) and np.all(new_x[on_x] == x_truth[on_x])
    assert info["dropped_columns"] == int(on_x.sum())


def _bridged_scene():
    """The O path crosses a gap onto X and goes on over X after a second gap: a run that the next run continues."""
    ion, f_img, r_grid, truth, x_truth = _scene()
    gap = (f_img > 2.9e6) & (f_img < 3.5e6) & (truth >= 0)
    on_x = (f_img >= 3.5e6) & (f_img < 4.3e6) & (x_truth >= 0) & (truth >= 0)
    gap2 = (f_img >= 4.3e6) & (f_img < 4.6e6) & (truth >= 0)
    cont = (f_img >= 4.6e6) & (f_img < 5.2e6) & (x_truth >= 0) & (truth >= 0)
    assert on_x.sum() >= 5 and cont.sum() >= 3
    p_o = np.where(gap | gap2, -1, truth)
    p_o = np.where(on_x | cont, x_truth, p_o)
    return ion, f_img, r_grid, p_o, on_x, cont


def test_the_bridge_option_is_off_by_default_and_recorded_only_when_on():
    assert trk.TrackerSettings().ox_gap_bridge is False
    assert "ox_gap_bridge" not in trk.settings_record(trk.TrackerSettings())
    assert trk.settings_record(trk.TrackerSettings(ox_gap_bridge=True))["ox_gap_bridge"] is True
    assert "ox_gap_bridge" not in trk.settings_record(trk.TrackerSettings(ox_gap=False, ox_gap_bridge=True))


def test_a_run_that_the_next_run_continues_is_kept_with_the_bridge_and_dropped_without():
    ion, f_img, r_grid, p_o, on_x, cont = _bridged_scene()
    p_x = np.full_like(p_o, -1)
    plain, _, info = _call(ion, f_img, r_grid, p_o, p_x)
    assert info["dropped_columns"] >= int(on_x.sum()) and np.all(plain[on_x] == -1)
    bridged, _, info = _call(ion, f_img, r_grid, p_o, p_x, ox_gap_bridge=True)
    assert info["dropped_columns"] == 0 and np.array_equal(bridged, p_o)


def test_the_bridge_leaves_a_run_that_the_o_path_leaves_again_to_the_rule():
    ion, f_img, r_grid, truth, x_truth = _scene()
    gap = (f_img > 2.9e6) & (f_img < 3.5e6) & (truth >= 0)
    on_x = (f_img >= 3.5e6) & (f_img < 4.3e6) & (x_truth >= 0) & (truth >= 0)
    back = (f_img >= 4.3e6) & (f_img < 4.6e6) & (truth >= 0)
    p_o = np.where(on_x, x_truth, np.where(gap | back, -1, truth))
    new_o, _, info = _call(ion, f_img, r_grid, p_o, np.full_like(p_o, -1), ox_gap_bridge=True)
    assert np.all(new_o[on_x] == -1) and info["dropped_columns"] == int(on_x.sum())
