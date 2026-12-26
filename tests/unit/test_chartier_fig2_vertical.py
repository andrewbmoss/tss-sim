"""The Chartier et al. (2022) Fig. 2 vertical replication: the ionosphere and the comparison arithmetic (WP8, V3)."""

from __future__ import annotations

import math

import numpy as np

from tss.constants import plasma_frequency
from tss.studies import chartier_fig2_vertical as c


def test_the_ionosphere_has_the_plasma_frequencies_nisc_verify_reports():
    """nisc-verify: 2.50 and 2.60 MHz at the satellites, vertical traces closing to 10.2 and 10.6 MHz."""
    for lon, f_sat, f_peak in ((-80.0, 2.50, 10.2), (-70.0, 2.60, 10.6)):
        ne = c.chapman_ne(c.ALT_GRID_M, lon)
        fn = plasma_frequency(ne) / 1e6
        assert abs(float(np.interp(c.PLATFORM_ALT_M, c.ALT_GRID_M, fn)) - f_sat) < 0.01
        assert abs(float(fn.max()) - f_peak) < 0.05
        assert abs(c.ALT_GRID_M[int(np.argmax(ne))] / 1e3 - 300.0) < 5.0


def test_the_longitude_gradient_scales_only_nmf2():
    ne80 = c.chapman_ne(np.array([300.0e3]), -80.0)[0]
    ne70 = c.chapman_ne(np.array([300.0e3]), -70.0)[0]
    assert ne70 / ne80 > 1.08           # 1.04 / 0.96 on the F2 term
    e80, e70 = (c.chapman_ne(np.array([110.0e3]), lon)[0] for lon in (-80.0, -70.0))
    assert abs(e80 / e70 - 1.0) < 0.002  # the E layer barely moves (only the F2 tail does)


def test_the_collision_fit_is_the_two_scale_form_of_nisc_verify():
    nu = c.collision_frequency(np.array([60.0e3, 90.0e3, 300.0e3]))
    assert abs(nu[0] / 9.80e6 - 1.0) < 0.01           # 1e11 exp(-60/6.5)
    assert nu[1] == 6.0e5                              # the upper form starts at 90 km
    assert abs(nu[2] / 1.034e3 - 1.0) < 0.01           # 6e5 exp(-210/33)


def test_the_frequency_grid_is_the_papers_91_steps():
    assert c.FREQ_HZ.size == 91
    assert c.FREQ_HZ[0] == 2.0e6 and c.FREQ_HZ[-1] == 20.0e6
    assert np.isclose(c.FREQ_HZ[10], 4.0e6)


def test_the_nose_is_found_by_interpolation_on_the_rising_trace():
    f = np.array([8.0, 9.0, 10.0, 11.0])
    p = np.array([1000.0, 1600.0, 2000.0, np.nan])
    assert abs(c.nose_mhz(f, p, 1800.0) - 9.5) < 1e-9
    assert math.isnan(c.nose_mhz(f, p, 2500.0))
    assert abs(c.interp_path_km(f, p, 8.5) - 1300.0) < 1e-9


def test_a_difference_within_one_range_cell_agrees_and_an_echo_mismatch_does_not():
    f = np.array([5.0e6, 6.0e6, 7.0e6, 8.0e6])
    nisc = np.array([1.0e6, 1.2e6, 1.4e6, np.nan])        # full group paths, m
    tss = np.array([1.0e6 + 1.0e3, 1.2e6 + 40.0e3, 1.4e6, 1.6e6])
    rows = c.compare_link(f, tss, nisc)
    assert rows[0]["agrees"] is True                       # 0.5 km on the half range, a cell is 1 km
    assert rows[1]["agrees"] is False                      # 20 km
    assert rows[2]["agrees"] is True
    assert rows[3]["echo_disagreement"] is True and rows[3]["agrees"] is False
