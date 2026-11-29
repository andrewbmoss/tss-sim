"""Arrival-angle options: the bounds, the plasma fields and the requirement mapping."""

from __future__ import annotations

import numpy as np
import pytest

from tss.studies import aoa_options as ao


@pytest.mark.parametrize("p", [(2.9, 0.3, 0.4, 0.7), (2.5, 1.9, 0.1, -1.0), (2.8, 2.0, 0.0, 0.0)])
def test_six_component_bound_is_one_over_root_n_snr(p):
    # Independent of direction and polarization, linear polarization included.
    got = ao.direction_crb_deg(*p, 100.0, 4, ao.CHANNELS["V6"])
    assert got == pytest.approx(np.degrees(1.0 / np.sqrt(4 * 100.0)), rel=1e-6)


def test_three_element_sensors_lose_direction_for_linear_polarization():
    for opt in ("V3E", "V3H"):
        assert not np.isfinite(ao.direction_crb_deg(2.8, 2.0, 0.0, 0.0, 100.0, 1, ao.CHANNELS[opt]))


def test_required_snr_inverts_the_bound():
    snr_db = ao.required_snr_per_sweep_db(0.5, 45)
    got = ao.direction_crb_deg(2.9, 0.3, 0.4, 0.7, 10 ** (snr_db / 10), 45, ao.CHANNELS["V6"])
    assert got == pytest.approx(0.5, rel=1e-6)


def test_plasma_wave_h_is_transverse_and_e_is_not():
    b = np.array([np.cos(np.radians(30)), 0.0, -np.sin(np.radians(30))])
    th, ph = 2.9, 0.4
    k = np.array([np.sin(th) * np.cos(ph), np.sin(th) * np.sin(ph), np.cos(th)])
    f = ao.plasma_fields(th, ph, 0.09, 0.2, b, "O")
    assert abs(np.dot(f[3:], k)) < 1e-12
    assert abs(np.dot(f[:3], k)) > 1e-3
    vac = ao.plasma_fields(th, ph, 1e-9, 1e-9, b, "O")
    assert abs(np.dot(vac[:3], k)) < 1e-9


def test_loops_measure_the_wave_normal_without_plasma_bias():
    b = np.array([np.cos(np.radians(30)), 0.0, -np.sin(np.radians(30))])
    r = ao.plasma_bias_deg("V3H", 0.09, 0.2, b, "O", rng=np.random.default_rng(1), n_draws=4)
    assert r["max_deg"] < 1e-4
    r6 = ao.plasma_bias_deg("V6", 0.09, 0.2, b, "O", rng=np.random.default_rng(1), n_draws=4)
    assert 0.2 < r6["rms_deg"] < 1.0


def test_requirement_mapping():
    assert ao.angle_requirement_deg(50.0, 90.0, 12.0) == pytest.approx(np.degrees(38.0 / 7600.0))
    assert ao.angle_requirement_deg(50.0, 15.0) > ao.angle_requirement_deg(50.0, 90.0) * 3.8


def test_the_rest_of_the_budget_is_the_largest_shared_total_without_fading():
    rest = ao.reference_sigma_rest_mps()
    assert rest == pytest.approx(6.968, abs=0.001)
    assert ao.angle_requirement_deg(50.0, 90.0) == pytest.approx(np.degrees((50.0 - rest) / 7600.0))


def test_the_baseline_angles_are_derived_from_the_requirement():
    # With the former 12 m/s they are the angles of the old table.
    assert ao.baseline_angles_deg(12.0) == (0.29, 0.66, 1.1, 3.3)
    assert ao.baseline_angles_deg(ao.reference_sigma_rest_mps()) == (0.32, 0.70, 1.3, 3.7)


def _study_rows():
    """The rows the graded table reads, as the reference run of seed 20261009 has them."""
    crb = [("V6", 30.0, 45, 0.270095, 0.270095, 0), ("V3E", 30.0, 45, 0.725899, 2.94585, 0),
           ("V3H", 30.0, 45, 0.7962, 4.03634, 0), ("WW", 30.0, 45, 0.777848, 3.76564, 0)]
    sysr = [("V6", "cal_tight", 0.142108, 0.208523), ("V6", "cal_good", 0.284628, 0.478472),
            ("V6", "cal_cassini", 0.653334, 0.976708), ("V3E", "cal_good", 4.54475, 1.35806),
            ("V3H", "cal_good", 11.4692, 1.88543)]
    return crb, sysr, [("Y_1pct", "O", 0.026339, 0.0367138)]


def test_the_graded_table_with_the_former_budget_is_the_printed_one_to_two_metres_per_second():
    graded = {(r[0], r[1] if np.isfinite(r[1]) else None): r[2:] for r in ao.graded_options(*_study_rows(), 12.0)}
    # TV Table c3aoaopts as printed: drift at psi 90, 45 and 15 deg.
    printed = {("six-component, tight calibration", None): (53, 41, 23),
               ("six-component, good calibration", None): (64, 49, 25),
               ("six-component, moderate calibration", None): (105, 78, 36),
               ("three dipoles, mode known", None): (217, 157, 65), ("three loops", None): (284, 205, 82),
               ("Watson-Watt", None): (285, 205, 83), ("interferometer, 10 m", 5.0): (267, None, 78),
               ("interferometer, 10 m", 10.0): (140, None, 45), ("interferometer, 10 m", 20.0): (76, None, 29),
               ("interferometer, 20 m", 20.0): (44, None, 20), ("bistatic pair, 2 km", None): (17, None, None),
               ("bistatic pair, 10 km", None): (13, None, None)}
    assert set(graded) == set(printed)
    for key, want in printed.items():
        for got, value in zip(graded[key][1:], want, strict=True):
            if value is not None:
                assert abs(got - value) <= 2.5, (key, got, value)


def test_the_credit_lowers_every_graded_drift_by_the_change_in_the_budget():
    old = ao.graded_options(*_study_rows(), 12.0)
    new = ao.graded_options(*_study_rows(), 7.0)
    for a, b in zip(old, new, strict=True):
        assert a[2] == b[2]
        for x, y in zip(a[3:], b[3:], strict=True):
            assert np.isnan(x) or x - y == pytest.approx(5.0)


def test_the_snr_needed_with_calibration_reproduces_the_former_figures():
    rows = {(r[0], r[1]): r[2:] for r in ao.graded_snr_db(*_study_rows(), 12.0)}
    # TV: tight calibration meets the compact-facet goal at 30.8 dB, good the threshold at 23.1 dB.
    assert rows[("cal_tight", 90.0)][0] == pytest.approx(30.8, abs=0.05)
    assert rows[("cal_good", 90.0)][1] == pytest.approx(23.1, abs=0.05)
    assert np.isnan(rows[("cal_cassini", 90.0)][0])


def test_interferometer_baseline_matches_the_tv_table():
    # TV Table c3baseline: 2 deg phase, 0.38 deg at 5 MHz -> 51 m.
    assert ao.interferometer_baseline_m(5e6, 0.38, 2.0) == pytest.approx(50.5, abs=1.0)


def test_bigger_loops_are_sky_limited_lower():
    assert ao.loop_sky_limited_floor_mhz(1.0) < ao.loop_sky_limited_floor_mhz(0.5) < ao.loop_sky_limited_floor_mhz(0.3)
