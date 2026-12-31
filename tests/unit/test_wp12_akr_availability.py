"""WP12 P3: the AKR availability study (``wp12_akr_availability``) runs from published statistics and fetches nothing."""

from __future__ import annotations

import pytest

from tss.studies import wp12_akr_availability as st


def test_floor_psd_follows_the_working_sky_curve():
    from tss.l2_instrument import linkbudget as lb
    from tss.l2_instrument import natural_interference as ni

    t = float(lb.sky_temperature(0.33, "franklin", edge_k=1.45e7))
    assert t == pytest.approx(1.45e7)
    assert st.floor_field_psd(0.33, 1.45e7) == pytest.approx(float(ni.brightness_to_field_psd(1.45e7, 0.33)))
    # the curve is the Franklin law above 0.6 MHz whatever the edge
    assert st.floor_field_psd(0.9, 1.1e7) == pytest.approx(st.floor_field_psd(0.9, 3.3e7))


def test_working_bracket_is_ordered_and_documented():
    lo, mid, hi = st.WORKING_BRACKET_K
    assert lo < mid < hi
    assert (lo, mid, hi) == (1.1e7, 1.45e7, 3.3e7)


def test_run_writes_tables_and_metrics(tmp_path):
    res = st.run(tmp_path, config={}, manifest=None)
    names = {p.name for p in res.outputs}
    assert {"wp12_akr_conversion.csv", "wp12_akr_availability.csv"} <= names
    m = res.metrics
    assert m["fetched_data"] is False
    assert m["o2_900km_crossings_per_orbit"] == 0
    o1 = m["o1_900km_0.33_0.6_mhz_10db"]
    assert o1["crossings_per_orbit"] == 4
    lo, hi = o1["orbit_time_loss_1_to_4_min"]
    assert 3.0e-4 < lo < hi < 2.0e-3
    # events are tens of decibels above the floor
    lo_db, hi_db = m["event_excess_over_floor_db_at_0.33_mhz"]["central"]
    assert 44.0 < lo_db < 48.0 and 73.0 < hi_db < 77.0
    # RRI cannot see the quiet floor if its minimum field is 1 uV/m, and sees every event
    assert m["rri"]["5_khz"]["blind_by_db"] > 18.0
    assert m["rri"]["5_khz"]["weakest_event_uv_m"] > 1.0
    # the echo-loss thresholds rise with antenna length (a longer dipole has more SNR to lose)
    th = m["echo_lost_threshold_db"]
    assert th["5"] < th["10"] < th["20"] < th["40"]
    assert "lower bound" in res.summary or "lowest values" in res.summary
