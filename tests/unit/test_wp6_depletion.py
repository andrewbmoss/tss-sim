"""WP6 P5, the minimum on depletion crossings: the synthetic set and the study."""

from __future__ import annotations

import numpy as np
import pytest

from tss.studies import wp6_depletion as s

ALT_M = np.arange(9.0e4, 5.0e5 + 1.0, 500.0)
EPOCH = "2026-01-01T12:00:00Z"


def _chapman():
    from tss.studies import wp4_campaign as w

    return w._l0_for("mid_day_max")


def test_a_bite_out_takes_the_stated_share_of_the_density_at_its_centre():
    base = _chapman().state_at(40.0, 0.0, EPOCH, ALT_M)
    bitten = s.BiteOut(_chapman(), decades=2.0, half_height_m=3.0e4, centre_alt_m=4.0e5,
                       centre_lat_deg=40.0, centre_lon_deg=0.0).state_at(40.0, 0.0, EPOCH, ALT_M)
    at = np.argmin(np.abs(ALT_M - 4.0e5))
    assert bitten.ne[at] == pytest.approx(0.01 * base.ne[at])
    assert bitten.ne[-1] == pytest.approx(base.ne[-1], rel=1e-3)        # 3.3 half-heights away
    np.testing.assert_array_equal(bitten.b_field_t, base.b_field_t)


def test_the_envelope_is_300_km_across_at_half_depth_in_the_zonal_direction():
    bite = s.BiteOut(_chapman(), decades=2.0, half_height_m=3.0e4, centre_alt_m=4.0e5,
                     centre_lat_deg=0.0, centre_lon_deg=0.0)
    half_deg = np.degrees(1.5e5 / 6371.0e3)
    assert bite.share(0.0, 0.0) == pytest.approx(1.0)
    assert bite.share(0.0, half_deg) == pytest.approx(0.5, rel=1e-3)
    assert bite.share(20.0, 0.0) == pytest.approx(1.0)                  # field aligned: no change along the meridian


def test_translated_carries_the_bite_east_at_the_zonal_speed():
    from tss.l0_ionosphere import TranslatedTruth

    bite = s.BiteOut(_chapman(), decades=2.0, half_height_m=3.0e4, centre_alt_m=4.0e5,
                     centre_lat_deg=0.0, centre_lon_deg=0.0)
    moved = TranslatedTruth(bite, drift_east_mps=150.0, ref_epoch=EPOCH)
    later = "2026-01-01T12:16:40Z"                                      # 1000 s: 150 km east
    east = float(np.degrees(1.5e5 / 6371.0e3))
    np.testing.assert_allclose(moved.state_at(0.0, east, later, ALT_M).ne,
                               bite.state_at(0.0, 0.0, EPOCH, ALT_M).ne, rtol=1e-6)


def test_the_set_is_drawn_inside_its_stated_ranges_and_reproduces():
    a = s.draw_cases(20, seed=7, depleted=True)
    assert a == s.draw_cases(20, seed=7, depleted=True)
    assert len(a) == 20 * 6
    for c in a:
        assert 1.0 <= c["decades"] <= 3.0
        assert 2.0e4 <= c["half_height_m"] <= 5.0e4
        assert abs(c["offset_m"]) <= 1.5e5
        assert c["hmf2_m"] < c["centre_alt_m"] < 5.0e5
    b = s.draw_cases(20, seed=7, depleted=False)
    assert all(c["decades"] == 0.0 for c in b)


def test_only_an_echo_delayed_without_bound_is_dropped():
    from tss.interfaces import EchoSet

    e = EchoSet(freq_hz=np.array([2.0e6, 3.0e6, 4.0e6]), mode=np.array(["O", "O", "X"]),
                group_delay_s=np.array([2.0e-3, 2.0e4, 3.0e-3]), amplitude_db=np.zeros(3), absorption_db=np.zeros(3))
    got = s.drop_unbounded_delays(e)
    np.testing.assert_array_equal(got.freq_hz, [2.0e6, 4.0e6])
    np.testing.assert_array_equal(got.mode, ["O", "X"])
    assert s.drop_unbounded_delays(got) is got


def test_the_true_o_range_is_the_shortest_o_echo_of_each_sounding():
    from tss.constants import C_LIGHT
    from tss.interfaces import EchoSet

    e = EchoSet(freq_hz=np.array([2.0e6, 2.0e6, 2.0e6, 3.0e6]), mode=np.array(["O", "O", "X", "X"]),
                group_delay_s=np.array([2.0e-3, 1.0e-3, 0.5e-3, 3.0e-3]), amplitude_db=np.zeros(4),
                absorption_db=np.zeros(4))
    got = s.true_o_range_m(e, np.array([2.0e6, 3.0e6]))
    assert got[0] == pytest.approx(C_LIGHT * 1.0e-3 / 2.0) and np.isnan(got[1])


def test_a_crossing_is_a_truth_whose_plasma_frequency_falls_again_downward():
    f = np.array([2.0, 3.0, 5.0, 4.0, 6.0]) * 1e6        # listed from the spacecraft down
    assert s.is_crossing(f)
    assert not s.is_crossing(np.array([2.0, 3.0, 4.0, 5.0]) * 1e6)


def test_rates_count_a_withheld_profile_as_caught_and_a_false_alarm_on_level_ones():
    rows = [
        {"depleted": True, "crossing": True, "n_trace": 10, "detected": True, "profile": "a"},
        {"depleted": True, "crossing": True, "n_trace": 10, "detected": False, "profile": "a"},
        {"depleted": True, "crossing": True, "n_trace": 0, "detected": False, "profile": "b"},   # no profile at all
        {"depleted": False, "crossing": False, "n_trace": 10, "detected": True, "profile": "a"},
        {"depleted": False, "crossing": False, "n_trace": 10, "detected": False, "profile": "a"},
    ]
    r = s.rates(rows)
    assert r["n_crossing_with_profile"] == 2 and r["detection"] == pytest.approx(0.5)
    assert r["n_crossing_without_profile"] == 1
    assert r["n_level_with_profile"] == 2 and r["false_alarm"] == pytest.approx(0.5)


def test_the_threshold_sweep_counts_each_pair_of_thresholds_from_the_stored_measures():
    rows = [
        {"depleted": True, "crossing": True, "n_trace": 9, "late_by_hz": 6.0e5, "min_slope_m_per_hz": 0.05,
         "nonpositive": 0},
        {"depleted": True, "crossing": True, "n_trace": 9, "late_by_hz": 1.0e5, "min_slope_m_per_hz": 0.005,
         "nonpositive": 0},
        {"depleted": False, "crossing": False, "n_trace": 9, "late_by_hz": 2.0e5, "min_slope_m_per_hz": 0.05,
         "nonpositive": 0},
    ]
    got = {(r["late_hz"], r["slope_m_per_hz"]): r for r in s.threshold_sweep(rows, late_hz=(3.5e5, 1.0e9),
                                                                             slope_m_per_hz=(-1.0, 0.01))}
    assert got[(3.5e5, 0.01)]["detection"] == 1.0 and got[(3.5e5, 0.01)]["false_alarm"] == 0.0
    assert got[(1.0e9, -1.0)]["detection"] == 0.0
    assert got[(3.5e5, -1.0)]["detection"] == 0.5


@pytest.mark.slow
def test_one_case_of_each_kind_runs_through_the_chain():
    from tss.config import load_yaml, resolve_path

    config = load_yaml(resolve_path("default"))
    a = s.score_case({**s.draw_cases(1, seed=3, depleted=False)[0], "set": "test"}, config)
    b = s.score_case({**s.draw_cases(1, seed=3, depleted=True)[0], "set": "test"}, config)
    assert a["n_trace"] > 5 and not a["crossing"] and b["crossing"]
    assert np.isfinite(a["error_all_m"]) and a["error_all_m"] < 1.0e4
    assert b["error_all_m"] > a["error_all_m"]


@pytest.mark.slow
def test_the_second_reader_is_scored_beside_the_trace():
    from tss.config import load_yaml, resolve_path

    config = load_yaml(resolve_path("default"))
    config["wp6_depletion"] = {"reader": "second"}
    row = s.score_case({**s.draw_cases(1, seed=3, depleted=True)[0], "set": "test"}, config)
    assert row["crossing"] and isinstance(row["detected_trace"], bool) and isinstance(row["detected"], bool)
    got = s.summarise([row])["test"]
    assert "on_the_trace" in got and "on_true_readings" in got


def test_the_depletion_figure_reads_the_pinned_run(tmp_path):
    from tss.config import repo_root
    from tss.figures import figures

    record = figures.FIGURES["wp6_depletion"]
    assert record.inputs == ("data/reference/wp6_depletion/wp6_depletion_cases.csv",)
    got = figures.depletion_rates_by_profile(figures.read_table(repo_root() / record.inputs[0]))
    assert got["all"] == pytest.approx((167 / 240, 18 / 240))
    assert got["mid_day_max"] == pytest.approx((38 / 40, 0.0))
    paths = record.draw(tmp_path)
    assert {p.suffix for p in paths} == {".pdf", ".png"} and all(p.stat().st_size > 1000 for p in paths)


def test_the_reader_figure_reads_its_pinned_run(tmp_path):
    from tss.config import repo_root
    from tss.figures import figures

    record = figures.FIGURES["wp6_depletion_reader"]
    assert record.inputs == ("data/reference/wp6_p6b_depletion_reader/wp6_depletion_cases.csv",)
    rows = figures.read_table(repo_root() / record.inputs[0])
    assert figures.depletion_rates_by_profile(rows)["all"] == pytest.approx((207 / 237, 7 / 240))
    assert figures.depletion_rates_by_profile(rows, key="detected_trace")["all"] == pytest.approx((184 / 237, 29 / 240))
    paths = record.draw(tmp_path)
    assert {q.suffix for q in paths} == {".pdf", ".png"} and all(q.stat().st_size > 1000 for q in paths)



def test_the_true_range_of_a_mode_is_the_shortest_echo_of_that_mode():
    from tss.constants import C_LIGHT
    from tss.interfaces import EchoSet

    e = EchoSet(freq_hz=np.array([2.0e6, 2.0e6, 2.0e6, 3.0e6]), mode=np.array(["O", "O", "X", "X"]),
                group_delay_s=np.array([2.0e-3, 1.0e-3, 0.5e-3, 3.0e-3]), amplitude_db=np.zeros(4),
                absorption_db=np.zeros(4))
    x = s.true_range_m(e, np.array([2.0e6, 3.0e6]), "X")
    assert x[0] == pytest.approx(C_LIGHT * 0.5e-3 / 2.0) and x[1] == pytest.approx(C_LIGHT * 3.0e-3 / 2.0)
    np.testing.assert_array_equal(s.true_range_m(e, np.array([2.0e6, 3.0e6]), "O"),
                                  s.true_o_range_m(e, np.array([2.0e6, 3.0e6])))
