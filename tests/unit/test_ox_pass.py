"""Layer: tests
WP: WP6
Claims: C2
Status: implemented
Requirements: SCI-05

The pass-level O and X decision (``tss.l3_signal.ox_pass``, off by default): runs of ionograms, the pooled test, and the forced
choice of the nearer or farther echo in ``ox_pair``.
"""

from __future__ import annotations

import numpy as np
from tests.unit.test_tracker_xo_order import _two_mode_scene

from tss.l3_signal import isis_tracking as it
from tss.l3_signal import ox_jumps as oj
from tss.l3_signal import ox_pair as op
from tss.l3_signal import ox_pass as pas
from tss.l3_signal import tracker as trk


def test_runs_by_time_splits_on_a_gap_and_on_the_key():
    t = [0.0, 14.0, 28.0, 500.0, 514.0, 10.0]
    keys = ["a", "a", "a", "a", "a", "b"]
    runs = pas.runs_by_time(t, keys, max_gap_s=60.0)
    assert sorted(map(sorted, runs)) == [[0, 1, 2], [3, 4], [5]]


def test_weighted_median_counts_each_value_as_often_as_its_weight():
    assert pas.weighted_median([1.0, 10.0], [1, 1]) in (1.0, 10.0)
    assert pas.weighted_median([1.0, 2.0, 100.0], [1, 1, 5]) == 100.0
    assert np.isnan(pas.weighted_median([np.nan], [3]))


def _info(lo, up, n=50):
    return {"n_both": n, "res_lower_is_o_m": lo, "res_upper_is_o_m": up}


def test_pool_decides_where_neither_ionogram_alone_would():
    # the first ionogram alone is not clear (70 against 120 km, ratio 0.58); the run's weighted medians are
    infos = [_info(70e3, 120e3), _info(60e3, 200e3), _info(65e3, 150e3)]
    out = pas.pool_orientation(infos)
    assert out["o_lower"] is True and out["n_used"] == 3


def test_pool_does_not_decide_on_one_ionogram_or_a_poor_fit():
    assert pas.pool_orientation([_info(60e3, 300e3)])["o_lower"] is None
    assert pas.pool_orientation([_info(250e3, 600e3), _info(260e3, 700e3)])["o_lower"] is None
    assert pas.pool_orientation([_info(80e3, 90e3), _info(85e3, 88e3)])["o_lower"] is None
    assert pas.pool_orientation([_info(300e3, 60e3), _info(250e3, 80e3)])["o_lower"] is False


def test_the_forced_choice_decides_and_the_default_is_not_forced():
    ion, truth, x_truth = _two_mode_scene()
    f_img, r_img, img = oj.image_from_spectra(it.columns_from_ionogram(ion)[0])
    grid = 15.0e3
    r_grid = (np.arange(img.shape[1]) + 0.5) * grid
    p_o = np.where(truth >= 0, truth, -1)
    p_x = np.where(x_truth >= 0, x_truth, -1)
    kw = dict(h_sat_m=float(ion.alt_km) * 1e3, fld=ion.dipole_field, f_start_hz=1.0e6, grid_m=grid, snr_db=10.0)
    _o, _x, free = op.pair_paths(img, r_grid, f_img, p_o, p_x, **kw)
    assert free["decision"] != "forced"
    assert free["n_a"] >= 5 and free["n_b"] >= 5
    for lower in (True, False):
        o, x, info = op.pair_paths(img, r_grid, f_img, p_o, p_x, force_o_lower=lower, **kw)
        assert info["decision"] == "forced" and info["o_is_lower"] is lower
        both = (o >= 0) & (x >= 0)
        if np.any(both):
            assert (np.median((o - x)[both]) < 0) == lower


def test_the_force_setting_is_not_in_the_record_while_unset():
    assert "ox_pair_force" not in trk.settings_record(trk.TrackerSettings(ox_pair=True))
    assert trk.settings_record(trk.TrackerSettings(ox_pair=True, ox_pair_force="lower"))["ox_pair_force"] == "lower"
