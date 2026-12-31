"""WP12 P3: the AKR-like emission availability model (``tss.l2_instrument.natural_interference``), no data, no network."""

from __future__ import annotations

import math

import numpy as np
import pytest

from tss.l2_instrument import natural_interference as ni


def test_field_and_brightness_round_trip():
    for f in (0.2, 0.33, 0.6):
        for comps in (1, 3):
            psd = ni.brightness_to_field_psd(1.45e7, f, components=comps)
            assert float(ni.field_psd_to_brightness_k(psd, f, components=comps)) == pytest.approx(1.45e7, rel=1e-12)


def test_three_axes_are_three_times_one_axis():
    one = float(ni.brightness_to_field_psd(2.0e7, 0.4, components=1))
    three = float(ni.brightness_to_field_psd(2.0e7, 0.4, components=3))
    assert three == pytest.approx(3.0 * one)


def test_isotropic_sky_field_by_hand():
    """1.45e7 K at 0.33 MHz: Z0 8 pi k T / (3 lambda^2) = 7.66e-19 V^2 m^-2 Hz^-1 per axis (about 0.06 uV/m in 5 kHz)."""
    psd = float(ni.brightness_to_field_psd(1.45e7, 0.33))
    assert psd == pytest.approx(7.66e-19, rel=0.01)
    assert math.sqrt(psd * 5.0e3) * 1.0e6 == pytest.approx(0.062, abs=0.002)


def test_impedance_of_free_space():
    assert ni.Z0_OHM == pytest.approx(376.730, abs=0.001)


def test_coverage_limit_is_the_histogram_peak():
    """65 degrees geomagnetic at 660 km is 66.3 degrees invariant: where Fig. 10 of Parrot 2022 peaks and stops."""
    assert ni.invariant_latitude_deg(65.0, 660.0) == pytest.approx(66.3, abs=0.1)
    assert ni.invariant_latitude_deg(0.0, 660.0) == pytest.approx(math.degrees(math.acos(math.sqrt(6371.0 / 7031.0))), abs=1e-9)


def test_invariant_latitude_inverts():
    for lam in (10.0, 45.0, 63.0):
        for h in (660.0, 900.0, 1400.0):
            assert ni.geomagnetic_latitude_for_invariant_deg(ni.invariant_latitude_deg(lam, h), h) == pytest.approx(lam, abs=1e-9)


def test_orbit_period_of_known_orbits():
    assert ni.orbit_period_min(900.0) == pytest.approx(102.8, abs=0.2)
    assert ni.orbit_period_min(660.0) == pytest.approx(98.0, abs=0.3)   # DEMETER's period was 98.3 min


def test_time_above_latitude_limits():
    assert ni.time_fraction_above_invariant_latitude(30.0, 900.0, 60.0) == 0.0
    # a polar orbit spends a third of its time poleward of 60 degrees invariant, about, and less for a higher cut
    f60 = ni.time_fraction_above_invariant_latitude(90.0, 900.0, 60.0)
    f70 = ni.time_fraction_above_invariant_latitude(90.0, 900.0, 70.0)
    assert 0.30 < f60 < 0.40
    assert 0.0 < f70 < f60
    # inclination 80 is a little less than 90, 100 is the same orbit as 80
    assert ni.time_fraction_above_invariant_latitude(80.0, 900.0, 60.0) < f60
    assert ni.time_fraction_above_invariant_latitude(100.0, 900.0, 60.0) == pytest.approx(
        ni.time_fraction_above_invariant_latitude(80.0, 900.0, 60.0))


def test_crossings_per_orbit_by_class():
    assert ni.crossings_per_orbit(ni.ORBIT_CLASS_INCLINATION_DEG["O1"], 900.0) == 4
    assert ni.crossings_per_orbit(ni.ORBIT_CLASS_INCLINATION_DEG["O2"], 900.0) == 0
    assert ni.crossings_per_orbit(98.3, 660.0) == 4      # DEMETER: 115,522 crossings in 34,571 orbits is about 3.3 per orbit used
    assert ni.crossings_per_orbit(55.0, 900.0) == 2


def test_demeter_counts_are_consistent():
    s = ni.PARROT_2022
    assert s["events_north"] + s["events_south"] == s["events_total"]
    assert s["crossings_total"] == 2 * s["half_orbits_used"]
    assert ni.event_rate_per_crossing("both") == pytest.approx(2526 / 115522)
    assert 100 * ni.event_rate_per_crossing("both") > 2.0                  # "more than 2 %" (p. 6)
    assert ni.event_rate_per_crossing("north") == pytest.approx(1437 / 57761)
    assert ni.event_rate_per_crossing("north") / ni.event_rate_per_crossing("south") == pytest.approx(1.32, abs=0.01)  # "32 % larger"
    assert sum(s["peak_hist_counts"]) == pytest.approx(s["peak_hist_events"], abs=2)   # read from Fig. 12


def test_night_and_day_rates_average_to_the_all_rate():
    night = ni.event_rate_per_crossing("both", local_time="night")
    day = ni.event_rate_per_crossing("both", local_time="day")
    assert 0.5 * (night + day) == pytest.approx(ni.event_rate_per_crossing("both"))
    assert night > 3.0 * day


def test_peak_share_is_a_distribution():
    assert ni.peak_frequency_share(0.0, 2.0) == pytest.approx(1.0)
    parts = ni.peak_frequency_share(0.0, 0.33) + ni.peak_frequency_share(0.33, 0.6) + ni.peak_frequency_share(0.6, 2.0)
    assert parts == pytest.approx(1.0)
    assert 0.40 < ni.peak_frequency_share(0.33, 0.6) < 0.55      # about 47 % (Fig. 12)
    assert ni.peak_frequency_share(0.6, 1.04) < 0.12


def test_events_sit_far_above_the_floor_and_the_range_is_the_psd_range():
    lo, hi = ni.event_excess_range_db(0.33, 1.45e7)
    assert 44.0 < lo < 48.0 and 73.0 < hi < 77.0
    assert hi - lo == pytest.approx(10.0 * math.log10(25.0 / 0.03), abs=1e-9)
    # a lower floor makes every event stand out more
    assert ni.event_excess_range_db(0.33, 1.1e7)[0] > lo > ni.event_excess_range_db(0.33, 3.3e7)[0]


def test_exceedance_fraction_bounds_and_monotony():
    f, t = 0.33, 1.45e7
    lo, hi = ni.event_excess_range_db(f, t)
    assert ni.event_exceedance_fraction(10.0, f, t) == 1.0
    assert ni.event_exceedance_fraction(hi + 1.0, f, t) == 0.0
    mid = 0.5 * (lo + hi)
    assert ni.event_exceedance_fraction(mid, f, t) == pytest.approx(0.5)
    xs = np.linspace(0.0, 90.0, 60)
    vals = [ni.event_exceedance_fraction(x, f, t) for x in xs]
    assert all(a >= b for a, b in zip(vals, vals[1:], strict=False))
    for x in xs:
        w = ni.event_exceedance_fraction(x, f, t, distribution="weakest")
        s = ni.event_exceedance_fraction(x, f, t, distribution="strongest")
        u = ni.event_exceedance_fraction(x, f, t)
        assert w <= s + 1e-12 or w == 1.0 and x <= lo          # weakest is bounded by the strongest case above lo
        assert 0.0 <= u <= 1.0
    with pytest.raises(ValueError):
        ni.event_exceedance_fraction(1.0, f, t, distribution="gaussian")


def test_orbit_availability_o1_and_o2():
    r1 = ni.orbit_availability(80.0, 900.0, 0.33, 0.6, 10.0, 1.7e7)
    lo, hi = r1["orbit_time_loss"]["weakest"]
    assert hi == pytest.approx(4.0 * lo)                     # 1 to 4 min
    assert 3.0e-4 < lo < 5.0e-4 and 1.2e-3 < hi < 2.0e-3
    assert r1["per_crossing_probability"]["weakest"] == pytest.approx(
        ni.event_rate_per_crossing("both") * ni.peak_frequency_share(0.33, 0.6))
    r2 = ni.orbit_availability(30.0, 900.0, 0.33, 0.6, 10.0, 1.7e7)
    assert r2["crossings_per_orbit"] == 0
    assert r2["orbit_time_loss"]["weakest"] == (0.0, 0.0)


def test_a_threshold_above_the_strongest_event_loses_nothing():
    f, t = 0.465, 1.7e7
    _, hi = ni.event_excess_range_db(f, t)
    r = ni.orbit_availability(80.0, 900.0, 0.33, 0.6, hi + 5.0, t)
    assert all(v == (0.0, 0.0) for v in r["orbit_time_loss"].values())


def test_hemisphere_and_local_time_are_checked():
    with pytest.raises(ValueError):
        ni.event_rate_per_crossing("east")
    with pytest.raises(ValueError):
        ni.event_rate_per_crossing("both", local_time="dusk")
