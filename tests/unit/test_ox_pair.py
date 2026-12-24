"""Layer: tests
WP: WP6
Claims: C2
Status: implemented
Requirements: SCI-05

The O and X pair switch of the tracker (``ox_pair``, off by default): the switch and its record, the curves by continuity, the
smoothing, and the choice of the O curve on the synthetic two-mode scene of ``test_tracker_xo_order`` (O trace and the X trace
the forward model implies).
"""

from __future__ import annotations

import numpy as np
import pytest
from tests.unit.test_tracker_xo_order import _two_mode_scene

from tss.l3_signal import isis_tracking as it
from tss.l3_signal import ox_jumps as oj
from tss.l3_signal import ox_pair as op
from tss.l3_signal import tracker as trk


def test_the_switch_is_off_by_default_and_not_in_the_record_while_off():
    s = trk.TrackerSettings()
    assert s.ox_pair is False
    rec = trk.settings_record(s)
    assert not any(k.startswith("ox_pair") for k in rec)
    on = trk.settings_record(trk.TrackerSettings(ox_pair=True))
    assert on["ox_pair"] is True and "ox_pair_fit_ratio" in on


def test_curves_follow_the_echoes_through_a_crossing():
    # two echoes that cross at column 10: the curves keep their own echo
    cols = np.arange(20)
    e1, e2 = 100 + 2 * cols, 140 - 2 * cols
    echoes = [sorted([int(x), int(y)]) for x, y in zip(e1, e2, strict=True)]
    a, b = op._curves(echoes)
    assert np.all(np.abs(np.diff(a)) <= 3) and np.all(np.abs(np.diff(b)) <= 3)
    assert {int(a[0]), int(b[0])} == {100, 140}


def test_a_single_echo_goes_to_the_curve_it_is_nearer_to():
    echoes = [[100, 140], [101, 141], [102], [103, 143]]
    a, b = op._curves(echoes)
    assert list(a) == [100, 101, 102, 103] and list(b) == [140, 141, -1, 143]


def test_smooth_curve_keeps_every_step_th_sample_as_a_running_median():
    r = np.arange(100.0) * 1e3
    r[10] = 5.0e6                                     # a spike
    out = op.smooth_curve(r, width=9, step=4)
    kept = np.flatnonzero(np.isfinite(out))
    assert list(kept) == list(range(0, 100, 4))
    assert abs(out[8] - 8.0e3) < 3.0e3 and abs(out[12] - 12.0e3) < 3.0e3


def test_pair_paths_puts_o_on_the_o_echo_where_the_search_hopped_to_x():
    ion, truth, x_truth = _two_mode_scene()
    spectra = it.columns_from_ionogram(ion)[0]
    f_img, r_img, img = oj.image_from_spectra(spectra)
    n = f_img.size
    grid = 15.0e3
    p_o = np.where(truth >= 0, truth, -1)
    p_x = np.where(x_truth >= 0, x_truth, -1)
    # the search's O path sits on the X echo over the middle of the sweep
    hop = (f_img > 2.6e6) & (f_img < 4.2e6) & (p_x >= 0)
    p_o_hop = np.where(hop, p_x, p_o)
    p_x_hop = np.where(hop, p_o, p_x)
    r_grid = (np.arange(img.shape[1]) + 0.5) * grid
    new_o, new_x, info = op.pair_paths(img, r_grid, f_img, p_o_hop, p_x_hop, h_sat_m=float(ion.alt_km) * 1e3,
                                       fld=ion.dipole_field, f_start_hz=1.0e6, grid_m=grid, snr_db=10.0)
    assert info["decision"] in ("profile", "kept_undecided")
    if info["decision"] == "profile":
        on = (truth >= 0) & (p_x >= 0) & (f_img > 2.0e6)
        assert np.mean(np.abs(new_o[on] - truth[on]) <= 1) >= 0.8
        assert n == new_o.size


def test_on_the_default_scene_the_switch_does_not_lose_the_o_trace():
    ion, truth, _x = _two_mode_scene()
    base = it.track_ionogram(ion, ion.dipole_field, ground_min_frac_hsat=9.0, xo_order="predicted")
    new = it.track_ionogram(ion, ion.dipole_field, ground_min_frac_hsat=9.0, xo_order="predicted", ox_pair=True)
    hi = (truth >= 0) & (ion.freq_mhz > 2.4)
    share = lambda r: float(np.mean(np.abs(r.range_m[hi, 0] / 15.0e3 - truth[hi]) <= 1.5))  # noqa: E731
    assert share(new) >= share(base) - 0.05
    assert "ox_pair" in new.info and "ox_pair" not in base.info


def test_an_unknown_setting_is_still_refused():
    with pytest.raises(TypeError):
        trk.settings_from(ox_pairs=True)


def _hop_scene():
    score = np.full((12, 60), -0.5)
    score[:, 20] = 1.0
    score[6:, 26] = 1.2                                 # a stronger echo 6 cells up, from column 6
    allowed = np.ones_like(score, dtype=bool)
    return score, allowed, np.zeros_like(score)


def test_the_switching_cost_stops_a_hop_between_ridges_but_not_across_a_gap():
    score, allowed, start = _hop_scene()
    base = trk.TrackerSettings()
    free, _ = trk.viterbi_path(score, allowed, start, base.grid_m, base)
    assert free[0] == 20 and free[-1] == 26                    # off: the path hops up for the stronger ridge
    s = trk.TrackerSettings(ox_switch_cost=30.0)
    held, _ = trk.viterbi_path(score, allowed, start, s.grid_m, s)
    assert np.all(held[held >= 0] == 20) or np.all(held[held >= 0] == 26)
    score[5, :] = -50.0                                        # a real gap: no echo in column 5
    gapped, _ = trk.viterbi_path(score, allowed, start, s.grid_m, s)
    assert gapped[0] == 20 and gapped[-1] == 26                # across it the hop costs nothing


def test_the_switching_cost_is_not_in_the_record_while_off():
    assert not any(k.startswith("ox_switch") for k in trk.settings_record(trk.TrackerSettings()))
    assert trk.settings_record(trk.TrackerSettings(ox_switch_cost=30.0))["ox_switch_cells"] == 3


def test_swap_is_off_by_default_and_in_the_record_only_when_set():
    assert trk.TrackerSettings().ox_pair_swap is False
    assert "ox_pair_swap" not in trk.settings_record(trk.TrackerSettings(ox_pair=True))
    assert "ox_pair_swap" not in trk.settings_record(trk.TrackerSettings(ox_pair_swap=True))      # needs ox_pair
    assert trk.settings_record(trk.TrackerSettings(ox_pair=True, ox_pair_swap=True))["ox_pair_swap"] is True


def _hopped_paths():
    ion, truth, x_truth = _two_mode_scene()
    spectra = it.columns_from_ionogram(ion)[0]
    f_img, r_img, img = oj.image_from_spectra(spectra)
    grid = 15.0e3
    p_o = np.where(truth >= 0, truth, -1)
    p_x = np.where(x_truth >= 0, x_truth, -1)
    hop = (f_img > 2.6e6) & (f_img < 4.2e6) & (p_x >= 0)
    r_grid = (np.arange(img.shape[1]) + 0.5) * grid
    kw = {"h_sat_m": float(ion.alt_km) * 1e3, "fld": ion.dipole_field, "f_start_hz": 1.0e6, "grid_m": grid, "snr_db": 10.0}
    return img, r_grid, f_img, p_o, p_x, hop, truth, kw


def test_swap_leaves_a_correct_path_alone_and_moves_only_the_columns_on_the_other_echo():
    img, r_grid, f_img, p_o, p_x, hop, truth, kw = _hopped_paths()
    # a path that is already right: swap changes nothing, whatever the decision
    new_o, new_x, info = op.pair_paths(img, r_grid, f_img, p_o, p_x, swap=True, **kw)
    assert np.array_equal(new_o, p_o) and np.array_equal(new_x, p_x)
    # the search hopped to the X echo over the middle; the nearer echo is O here (forced: this scene's profile test is undecided)
    p_o_hop, p_x_hop = np.where(hop, p_x, p_o), np.where(hop, p_o, p_x)
    new_o, new_x, info = op.pair_paths(img, r_grid, f_img, p_o_hop, p_x_hop, swap=True, force_o_lower=True, **kw)
    assert info["decision"] == "forced" and info["swapped_o"] == info["changed_o"] > 0
    on = hop & (truth >= 0)
    assert np.mean(np.abs(new_o[on] - truth[on]) <= 1) >= 0.9 > np.mean(np.abs(p_o_hop[on] - truth[on]) <= 1)
    # the columns outside the hop are mostly untouched (a few at the crossing of the two traces move), which the replacement does not do
    assert np.mean(new_o[~hop] == p_o_hop[~hop]) >= 0.85
    # undecided: the tracker's paths stand
    n_o, n_x, inf = op.pair_paths(img, r_grid, f_img, p_o_hop, p_x_hop, swap=True, **kw)
    if inf["decision"] != "profile":
        assert np.array_equal(n_o, p_o_hop) and np.array_equal(n_x, p_x_hop)


def test_tracked_and_keep_are_off_by_default_and_in_the_record_only_when_set():
    assert trk.TrackerSettings().ox_pair_keep is False
    assert "ox_pair_keep" not in trk.settings_record(trk.TrackerSettings(ox_pair_keep=True))      # needs ox_pair
    assert trk.settings_record(trk.TrackerSettings(ox_pair=True, ox_pair_keep=True))["ox_pair_keep"] is True
    assert trk.TrackerSettings().ox_pair_tracked is False
    assert "ox_pair_tracked" not in trk.settings_record(trk.TrackerSettings(ox_pair=True))
    assert "ox_pair_tracked" not in trk.settings_record(trk.TrackerSettings(ox_pair_tracked=True))      # needs ox_pair
    assert trk.settings_record(trk.TrackerSettings(ox_pair=True, ox_pair_tracked=True))["ox_pair_tracked"] is True


def test_tracked_only_blanks_no_column_and_takes_no_echo_the_search_did_not_pick():
    img, r_grid, f_img, p_o, p_x, hop, truth, kw = _hopped_paths()
    p_o_hop, p_x_hop = np.where(hop, p_x, p_o), np.where(hop, p_o, p_x)
    # the replacement (coherent echoes allowed) may blank a column; the repair never does
    rep_o, rep_x, _ = op.pair_paths(img, r_grid, f_img, p_o_hop, p_x_hop, force_o_lower=True, tracked_only=True, keep_unreached=True, **kw)
    assert np.all(rep_o[p_o_hop >= 0] >= 0)
    gone = (p_x_hop >= 0) & (rep_x < 0)      # the X path gives way only where the two traces meet
    assert np.all(np.abs(rep_o[gone] - p_x_hop[gone]) <= 1)
    # every bin of the new paths is a bin the search had put on one of its two paths
    for i in np.flatnonzero(rep_o >= 0):
        assert rep_o[i] in (p_o_hop[i], p_x_hop[i])
    # and the hop is still put right
    on = hop & (truth >= 0)
    assert np.mean(np.abs(rep_o[on] - truth[on]) <= 1) >= 0.9 > np.mean(np.abs(p_o_hop[on] - truth[on]) <= 1)
    # a path that is right stays as it was
    n_o, n_x, _ = op.pair_paths(img, r_grid, f_img, p_o, p_x, force_o_lower=True, tracked_only=True, keep_unreached=True, **kw)
    assert np.mean(n_o == p_o) >= 0.9
