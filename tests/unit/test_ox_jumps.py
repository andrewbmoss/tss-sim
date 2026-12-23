"""Layer: tests
WP: WP6
Claims: C2
Status: implemented
Requirements: SCI-05

Sorting the jumps of a tracked trace (``tss.l3_signal.ox_jumps``): the jump finder, the runs, and the labels on the synthetic
two-mode scene of ``test_tracker_xo_order``, where the O trace and the X trace the forward model implies are both in the image.
"""

from __future__ import annotations

import numpy as np
from tests.unit.test_isis_tracking import _ionogram  # noqa: F401  (the scene builder imports it)
from tests.unit.test_tracker_xo_order import _two_mode_scene

from tss.l3_signal import isis_tracking as it
from tss.l3_signal import ox_jumps as oj

CELL = 15.0e3


def test_find_jumps_needs_a_step_over_three_cells_and_over_the_local_step():
    r = np.array([1000.0, 1004, 1008, 1012, 1100, 1104, 1108, 1112, 1116, 1120]) * 1e3
    assert oj.find_jumps(r) == [(3, 4)]
    # a steady climb of 20 km a sample is not a jump, and a step of 40 km (under three cells) is not one
    assert oj.find_jumps(np.arange(10) * 20.0e3 + 1.0e6) == []
    assert oj.find_jumps(np.array([1.0e6, 1.04e6, 1.0e6, 1.04e6])) == []
    # NaN samples are skipped over; the step is between the neighbouring tracked samples
    r2 = np.array([1000.0, np.nan, 1004, 1008, np.nan, 1200, 1204, 1208]) * 1e3
    assert oj.find_jumps(r2) == [(3, 5)]


def test_runs_between_cuts_at_the_jumps():
    r = np.array([1000.0, 1004, 1008, 1012, 1100, 1104, 1108, 1112]) * 1e3
    runs = oj.runs_between(r, [(3, 4)])
    assert [list(x) for x in runs] == [[0, 1, 2, 3], [4, 5, 6, 7]]


def test_coherent_mask_keeps_a_trace_and_drops_a_lone_cell():
    rng = np.arange(0.0, 3000.0e3, CELL)
    img = np.random.default_rng(3).normal(0.0, 1.0, (250, rng.size))
    img[20:80, 80] += 30.0
    img[230, 100] += 30.0
    m = oj.coherent_mask(img, rng)
    assert m[30:70, 80].all()
    assert not m[230, 100]


def _hopping_path(res, ion, truth, x_truth, hops):
    """The tracker's O path with the samples in ``hops`` (frequency ranges, MHz) replaced by the X trace, as when the path hops."""
    f = np.asarray(res.freq_hz, dtype=float) / 1e6
    r = np.full(f.size, np.nan)
    on_o, on_x = truth >= 0, x_truth >= 0
    r[on_o] = truth[on_o] * CELL
    for lo, hi in hops:
        sel = (f >= lo) & (f < hi) & on_x
        r[sel] = x_truth[sel] * CELL
    return f * 1e6, r


def test_a_hop_between_the_o_and_the_x_trace_is_ox_and_a_hop_to_noise_is_not():
    ion, truth, x_truth = _two_mode_scene()
    res = it.track_ionogram(ion, ion.dipole_field, ground_min_frac_hsat=9.0)
    spectra = it.columns_from_ionogram(ion)[0]
    f_img, r_img, img = oj.image_from_spectra(spectra)
    f, r = _hopping_path(res, ion, truth, x_truth, [(3.0, 3.4), (4.0, 4.3)])
    common = {"power_db": img, "image_freq_hz": f_img, "image_range_m": r_img, "f_start_hz": 1.0e6,
              "h_sat_m": float(ion.alt_km) * 1e3, "fld": ion.dipole_field, "f_min_hz": 1.8e6, "jump_m": 2.0 * CELL}
    js = oj.classify_jumps(f, r, **common)
    ox = [j for j in js if j.label == "ox"]
    assert len(ox) >= 2
    assert all(j.evidence["lands_on_second_echo"] == 1.0 for j in ox)
    pair = oj.pair_summary(f, r, **{k: v for k, v in common.items() if k != "jump_m"})
    assert pair["o_is"] != 0.0 and pair["n_both"] > 20
    # a path that jumps to an empty range and back is clutter, not a pair
    r_noise = r.copy()
    k = np.flatnonzero(np.isfinite(r) & (f > 5.0e6))[:6]
    r_noise[k] = 3200.0e3
    labels = [j.label for j in oj.classify_jumps(f, r_noise, **common) if j.freq_a_hz > 4.9e6]
    assert labels and "ox" not in labels


def test_a_step_to_twice_the_range_is_a_multiple():
    f = np.linspace(2.0e6, 4.0e6, 40)
    r = np.full(40, 1000.0e3)
    r[20:] = 2010.0e3
    js = oj.classify_jumps(f, r, power_db=None, image_freq_hz=None, image_range_m=None, f_start_hz=1.0e6, h_sat_m=1.4e6,
                           fld=lambda h: (np.full(np.shape(h), 1.0e6), np.full(np.shape(h), 1.0)))
    assert [j.label for j in js] == ["multiple"]
