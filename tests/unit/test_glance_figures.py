"""Layer: tests
WP: WP7
Claims: C1, C2, C3, C4, C5
Status: implemented
Requirements: SCI-01, SCI-05, SCI-07, SCI-15, SCI-23, INS-01a, INS-16

The at-a-glance figure set (processing train, defaults and performance): every figure is registered with declared inputs, each reader of
a pinned table picks the right rows from small fixtures, the live-defaults reader agrees with the code, and the stored case reads back.
"""

from __future__ import annotations

import numpy as np
import pytest

NAMES = (
    "glance_chain", "glance_case_chain", "glance_tracker", "glance_retrieval", "glance_instrument", "glance_switchboard",
    "glance_m2_gate", "glance_defaults_effect", "glance_height_budget", "glance_wp7_map",
    "glance_band_edge", "glance_oblique", "glance_sci01_isis", "glance_c3_drift", "glance_scorecard", "glance_defaults_timeline",
)


@pytest.mark.parametrize("name", NAMES)
def test_the_figure_is_registered_as_implemented_with_inputs(name):
    from tss.figures import figures

    record = figures.FIGURES[name]
    assert record.status == "implemented" and record.inputs


# -- the performance readers (glance_perf) ----------------------------------------------------------------------------------------------


def _m2(verdict5, verdict7, band="0-1.5 MHz", stratum="mid-lat day", clutter="on", error=""):
    return {"clutter": clutter, "error": error, "sci05_span_verdict": verdict5, "sci07_span_verdict": verdict7, "fn_band": band, "stratum": stratum}


def test_the_m2_shares_count_goal_and_threshold_as_met_and_split_by_segment():
    from tss.figures import glance_perf as gp

    rows = [_m2("goal", "threshold"), _m2("threshold", "fail"), _m2("fail", "fail", band=">= 4 MHz"), _m2("goal", "goal", clutter="off"),
            _m2("goal", "goal", error="boom")]
    out = gp.m2_segment_shares(rows)
    assert out["all"]["all"]["n"] == 3
    assert out["all"]["all"]["sci05"] == pytest.approx(2 / 3)
    assert out["fn_band"]["0-1.5 MHz"]["sci07"] == pytest.approx(0.5)
    assert out["fn_band"][">= 4 MHz"]["sci05"] == 0.0


def test_the_chapman_profile_shares_are_per_profile():
    from tss.figures import glance_perf as gp

    rows = [{"profile": "a", "sci05_verdict": "goal", "sci07_verdict": "fail"}, {"profile": "a", "sci05_verdict": "fail", "sci07_verdict": "fail"},
            {"profile": "b", "sci05_verdict": "threshold", "sci07_verdict": "goal"}]
    out = gp.chapman_profile_shares(rows)
    assert out["a"] == {"n": 2, "sci05": 0.5, "sci07": 0.0}
    assert out["b"]["sci07"] == 1.0


def test_the_span_shares_use_the_thresholds_of_the_requirements():
    from tss.figures import glance_perf as gp

    camp = [{"set": "isis1", "clutter": "on", "error": "", "index": "3", "sci05_span": "0.10", "sci07_span_m": "19000"},
            {"set": "isis1", "clutter": "on", "error": "", "index": "4", "sci05_span": "0.20", "sci07_span_m": "21000"},
            {"set": "chapman", "clutter": "on", "error": "", "index": "9", "sci05_span": "0.01", "sci07_span_m": "100"}]
    assert gp.campaign_sample_indices(camp) == {3, 4}
    out = gp.span_shares_campaign(camp)
    assert out == {"n": 2, "sci05": 0.5, "sci07": 0.5}
    m2 = [{"clutter": "on", "index": "3", "sci05_span_verdict": "goal", "sci07_span_verdict": "fail"},
          {"clutter": "on", "index": "5", "sci05_span_verdict": "fail", "sci07_span_verdict": "fail"}]
    assert gp.span_shares_m2(m2, {3, 4})["n"] == 1


def test_the_wilson_interval_brackets_the_share_and_is_nan_for_no_data():
    from tss.figures import glance_perf as gp

    lo, hi = gp.wilson(30, 100)
    assert lo < 0.3 < hi
    assert all(np.isnan(v) for v in gp.wilson(0, 0))
    assert gp.wilson(0, 10)[0] == 0.0


def test_the_budget_terms_take_the_median_magnitude_per_configuration_and_clutter():
    from tss.figures import glance_perf as gp

    cols = [c for _, c in gp.C4_TERMS]

    def row(run, cfg, v):
        r = {c: "" for c in cols}
        r.update({"run_id": run, "configuration": cfg, "sigma_range_m": str(v), "bias_lamina_law_m": "nan"})
        return r

    rows = [row("x:on", "c1", 10.0), row("y:on", "c1", -30.0), row("z:on", "c1", 20.0), row("x:off", "c1", 999.0)]
    out = gp.budget_terms(rows)
    assert out["c1"]["sigma_range_m"] == 20.0
    assert np.isnan(out["c1"]["bias_lamina_law_m"])


def test_the_tilt_totals_are_sorted_by_tilt_and_use_one_clutter_setting():
    from tss.figures import glance_perf as gp

    rows = [{"clutter": "on", "configuration": "c", "tilt_deg": "10", "total_median_m": "3270"},
            {"clutter": "on", "configuration": "c", "tilt_deg": "0", "total_median_m": "1170"},
            {"clutter": "off", "configuration": "c", "tilt_deg": "5", "total_median_m": "1"}]
    assert gp.tilt_totals(rows) == {"c": [(0.0, 1170.0), (10.0, 3270.0)]}


def test_a_closing_cell_is_told_from_one_that_misses_at_a_goal_altitude():
    from tss.figures import glance_perf as gp

    assert gp.closing_state({"label": "closes at threshold where evaluated (11 of 21)"}) == "closes"
    assert gp.closing_state({"label": "does not close at a goal altitude"}) == "goal_altitude"
    assert gp.closing_state({"label": "does not close"}) == "open"
    cells = {(500, 5, "O1", "min"): {"label": "closes", "sci05_share_threshold": "0.9", "sci07_share_threshold": "0.95"}}
    assert gp.closing_map(cells)[("O1", "min")][(500, 5)] == {"state": "closes", "sci05": 0.9, "sci07": 0.95}


def test_the_route_two_readers_pick_the_start_the_case_and_the_profile():
    from tss.figures import glance_perf as gp

    summary = {"pairs": [{"case": "shift", "start": "tracker", "dt_s": 120.0, "sigma_w_robust_mps": 3.0},
                         {"case": "shift", "start": "tracker", "dt_s": 60.0, "sigma_w_robust_mps": 9.0},
                         {"case": "shift", "start": "truth", "dt_s": 60.0, "sigma_w_robust_mps": 7.0}],
               "by_profile": [{"profile": "p", "case": "shift", "start": "tracker", "dt_s": 120.0, "coverage": 0.86}]}
    assert gp.route_two_points(summary) == [(1.0, 9.0), (2.0, 3.0)]
    assert gp.profile_coverage(summary, "p", 120.0) == 0.86
    assert gp.profile_coverage(summary, "p", 60.0) is None


# -- the limits readers (glance_limits) -------------------------------------------------------------------------------------------------


def test_the_band_edge_curves_join_the_nequick_cases_and_the_ensemble_for_one_solar_case():
    from tss.figures import glance_limits as gl

    summary = [{"solar": "min", "topside": "NeQuick", "orbit_class": "O1", "altitude_km": "900", "f_min_for_95pct_coverage_MHz": "0.334",
                "f_min_for_99pct_coverage_MHz": "0.5"},
               {"solar": "max", "topside": "NeQuick", "orbit_class": "O1", "altitude_km": "900", "f_min_for_95pct_coverage_MHz": "9",
                "f_min_for_99pct_coverage_MHz": "9"},
               {"solar": "min", "topside": "IRI", "orbit_class": "O1", "altitude_km": "500", "f_min_for_95pct_coverage_MHz": "9",
                "f_min_for_99pct_coverage_MHz": "9"}]
    ens = [{"solar": "min", "orbit_class": "O1", "altitude_km": "1400", "f_min_95_ensemble_MHz": "0.7", "f_min_99_ensemble_MHz": "1.0"}]
    out = gl.band_edge_curves(summary, ens)
    assert out["O1"]["95"] == [(900.0, 0.334), (1400.0, 0.7)]
    assert out["O1"]["99"][-1] == (1400.0, 1.0)


def test_the_sky_curves_are_sorted_by_temperature_for_each_length():
    from tss.figures import glance_limits as gl

    rows = [{"length_m": "5", "t_sky_k": "2e7", "snr_db": "10"}, {"length_m": "5", "t_sky_k": "1e6", "snr_db": "20"}]
    assert gl.sky_snr_curves(rows) == {5.0: [(1e6, 20.0), (2e7, 10.0)]}


def _wall(k_c, n_c, k_d, n_d, change=None):
    return {"contaminated": {"k": k_c, "n": n_c}, "detected_contaminated": {"k": k_d, "n": n_d}, "flagged_other_walls": {"k": 1, "n": 10},
            "median_error_change_contaminated_m": {"n": 0 if change is None else 5, "median": change}}


def test_the_oblique_rows_come_in_distance_order_and_the_near_walls_are_pooled():
    from tss.figures import glance_limits as gl

    d = {"50 km": _wall(10, 100, 6, 10, 120.0), "20 km": _wall(20, 100, 13, 20), "400 km": _wall(0, 100, 0, 0)}
    rows = gl.oblique_distance_rows(d)
    assert [r["walls_km"] for r in rows] == [20.0, 50.0, 400.0]
    assert rows[0]["median_change_m"] is None and rows[1]["median_change_m"] == 120.0
    tot = gl.oblique_near_totals(rows)
    assert (tot["kc"], tot["nc"], tot["kd"], tot["nd"]) == (30, 200, 19, 30)
    assert tot["rate_d"] == pytest.approx(19 / 30)


def test_the_hmf2_errors_are_split_by_band_and_the_chapman_runs_are_kept_apart():
    from tss.figures import glance_limits as gl

    rows = [{"set": "isis1", "fn_band": "0-1.5 MHz", "hmf2_error_m": "-46000", "clutter": "on"},
            {"set": "chapman", "fn_band": "", "hmf2_error_m": "3000", "clutter": "on"},
            {"set": "isis1", "fn_band": "0-1.5 MHz", "hmf2_error_m": "1000", "clutter": "off"},
            {"set": "isis1", "fn_band": ">= 4 MHz", "hmf2_error_m": "", "clutter": "on"}]
    out = gl.hmf2_abs_errors_by_band(rows)
    assert out["0-1.5 MHz"] == [46.0] and out["Chapman"] == [3.0] and out[">= 4 MHz"] == []


def test_the_drift_readers_choose_the_estimator_the_case_and_the_walls_reading():
    from tss.figures import glance_limits as gl

    rows = [{"estimator": "joint_fading", "f_mhz": "5", "tau_c_s": "0.1", "rms_mps": "12", "tv_total_mps": "15", "n": "40", "formed": "38"},
            {"estimator": "other", "f_mhz": "5", "tau_c_s": "0.1", "rms_mps": "1", "tv_total_mps": "1", "n": "1", "formed": "1"}]
    pts = gl.route_one_points(rows)
    assert len(pts) == 1 and pts[0]["rms"] == 12.0 and pts[0]["formed"] == 38
    summary = {"pairs": [{"case": "shift", "start": "tracker", "dt_s": 60.0, "sigma_w_robust_mps": 9.0},
                         {"case": "wall", "start": "tracker", "dt_s": 60.0, "sigma_w_robust_mps": 4.0}]}
    assert gl.route_two_cases(summary) == {"shift": [(1.0, 9.0)], "wall": [(1.0, 4.0)]}
    base = {"profile": "eq_evening_max", "config": "trace", "kind": "rigid", "width_change": "0", "rule": "change"}
    walls = [{**base, "dt_min": "8.7", "std_mps": "189"}, {**base, "dt_min": "4.4", "std_mps": "373"},
             {**base, "dt_min": "4.4", "std_mps": "1", "rule": "blind"}, {**base, "dt_min": "4.4", "std_mps": "1", "width_change": "0.2"},
             {**base, "dt_min": "4.4", "std_mps": "1", "kind": "other"}]
    assert gl.walls_scatter(walls) == [(4.4, 373.0), (8.7, 189.0)]


def test_the_status_counts_group_by_the_family_prefix():
    from tss.figures import glance_limits as gl

    entries = {"SCI-01": {"status": "open"}, "SCI-02": {"status": "verified"}, "INS-01a": {"status": "verified"}, "INS-02": {"status": "verified"}}
    assert gl.status_counts(entries) == {"SCI": {"open": 1, "verified": 1}, "INS": {"verified": 2}}


# -- the train readers (glance_train) ---------------------------------------------------------------------------------------------------


def test_the_cell_edges_bracket_the_centres_and_are_geometric_on_a_log_axis():
    from tss.figures import glance_train as gt

    c = np.array([1.0, 2.0, 3.0])
    e = gt.cell_edges(c)
    assert list(e) == [0.5, 1.5, 2.5, 3.5]
    el = gt.cell_edges(np.array([1.0, 4.0, 16.0]), log=True)
    assert el[1] == pytest.approx(2.0) and el[2] == pytest.approx(8.0) and el[0] == pytest.approx(0.5) and el[3] == pytest.approx(32.0)


def test_the_quality_classes_partition_the_samples_into_kept_flagged_and_cut():
    from tss.figures import glance_train as gt

    q = np.array([0, 1, 2, 4, 8, 32, 64, 128, 256, np.nan])
    c = gt.quality_classes(q)
    assert list(c["cut"]) == [False] * 6 + [True] * 3 + [False]
    assert list(c["flagged"])[2:6] == [True] * 4
    assert (c["kept"] | c["flagged"] | c["cut"]).all()
    assert not (c["kept"] & c["flagged"]).any()
    assert c["kept"][0] and c["kept"][1] and c["kept"][-1]


def test_the_alpha_chapman_peaks_at_the_given_height_and_falls_away_on_both_sides():
    from tss.figures import glance_train as gt

    h = np.array([200e3, 300e3, 400e3])
    ne = gt.alpha_chapman(h, 1.0e12, 300e3, 50e3)
    assert ne[1] == pytest.approx(1.0e12) and ne[0] < ne[1] > ne[2]
    assert gt.plasma_hz(np.array([1.24e11]))[0] == pytest.approx(3.16e6, rel=0.01)


def test_the_fit_window_is_the_lowest_points_and_the_step_law_caps_at_150_khz():
    from tss.figures import glance_train as gt

    assert list(gt.fit_window(np.array([500.0, 300.0, 400.0, 350.0]), 2)) == [1, 3]
    f = np.array([0.33e6, 2.0e6, 20e6])
    s = gt.step_law_hz(f, 0.05, 150e3)
    assert list(s) == [pytest.approx(16.5e3), pytest.approx(100e3), 150e3]


def test_the_sweep_has_the_159_steps_of_the_baseline_and_ends_at_the_top_of_the_band():
    from tss.figures import glance_train as gt

    d = gt.live_defaults()
    f = gt.sweep_frequencies(d["sweep"])
    assert len(f) == 159
    assert f[0] == pytest.approx(0.33e6) and f[-1] <= 20e6 * (1.0 + 1e-9)
    assert len(f) * float(d["sweep"]["step_dwell_s"]) == pytest.approx(4.26, abs=0.01)


def test_the_efficiency_curves_are_sorted_by_frequency_for_each_length():
    from tss.figures import glance_train as gt

    rows = [{"length_m": "5", "f_mhz": "5", "radiation_efficiency_db": "-10"}, {"length_m": "5", "f_mhz": "1", "radiation_efficiency_db": "-30"}]
    assert gt.efficiency_curves(rows) == {5.0: [(1.0, -30.0), (5.0, -10.0)]}


def test_the_live_defaults_match_the_code_and_the_switchboard_names_every_setting_once():
    from tss.figures import glance_train as gt
    from tss.l3_signal.tracker import TrackerSettings

    d = gt.live_defaults()
    live = TrackerSettings()
    for field in ("ring_zero", "start_agree", "ox_gap", "ring_partner", "start_support"):
        assert d["tracker"][field] is True and getattr(live, field) is True
    for field in ("start_support_floor", "ox_gap_bridge", "ox_pair"):
        assert d["tracker"][field] is False
    assert d["l4"]["lamina_law"] == "jackson" and d["l4"]["use_x"] is False
    assert d["peak"]["n_fit"] == 8 and d["budget"]["lateral_tilt_deg"] == 10.0 and d["budget"]["lateral_offset"] is False
    assert d["pipeline"]["depletion_screen"] is False
    rows = gt.switchboard_rows(d)
    names = [(r["group"], r["name"]) for r in rows]
    assert len(names) == len(set(names))
    by = {r["name"]: r for r in rows}
    assert by["ox_gap"]["on"] is True and by["ox_gap_bridge"]["on"] is False and by["start_support_floor"]["on"] is False
    assert by["sheet_branch"]["on"] is False and by["depletion screen"]["on"] is False
    assert all(r["note"] for r in rows if r["on"] is False)


def test_the_stored_case_reads_back_with_its_arrays_and_its_metadata():
    from tss.figures import glance_train as gt

    arrays, meta = gt.load_case()
    assert arrays["image_db"].ndim == 2 and arrays["image_freq_hz"].size == arrays["image_db"].shape[0]
    assert meta["run_row"]["hmf2_true_m"] > 1e5 and meta["git"]["dirty"] in (False, True)


# -- the figures that read pinned results draw ------------------------------------------------------------------------------------------


@pytest.mark.parametrize("name", NAMES)
def test_each_figure_draws_in_both_formats_when_its_pins_are_on_this_machine(name, tmp_path):
    from tss.config import repo_root
    from tss.figures import figures

    if not all((repo_root() / p).exists() for p in figures.FIGURES[name].inputs):
        pytest.skip("a pin of this figure is not on this machine")
    paths = figures.FIGURES[name].draw(tmp_path)
    assert {p.suffix for p in paths} == {".pdf", ".png"} and all(p.stat().st_size > 1000 for p in paths)


# -- the WP7 closing count of the glance set: the final state -------------------------------------------------------------------------------


def test_the_glance_closing_count_is_the_final_state_and_the_timeline_keeps_the_stored_sweeps():
    from tss.config import repo_root
    from tss.figures import glance_limits as gl

    root = repo_root()
    if not all((root / "data/reference" / p / "trade_space_cells.csv").exists()
               for p in ("wp7_p3_sweep", "wp7_p3_sweep_defaults", "wp7_p3_sweep_defaults2", "wp7_p3_refine_borderline")):
        pytest.skip("a WP7 pin is not on this machine")
    counts = gl.wp7_closing_counts(root)
    assert [counts[k] for k in ("wp7_p3_sweep", "wp7_p3_sweep_defaults", "wp7_p3_sweep_defaults2", "final")] == [(32, 64), (42, 64), (42, 64), (41, 64)]
    rows = gl.timeline_rows(root)
    assert rows[-1]["date"] == "31 Dec" and "42 to 41 of 64" in rows[-1]["effect"]
    wp7 = next(r for r in gl.scorecard_rows(root) if r["id"] == "WP7")
    assert wp7["value"] == "41 of 64 crossed cells close at threshold"
