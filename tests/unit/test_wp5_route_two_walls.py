"""WP5 P6c: the entry edge of a depletion from the sweep sequence of a pass."""

from __future__ import annotations

import math

import numpy as np
import pytest

from tss.studies import wp5_route_two_walls as w

SPACING_M = 32.0e3


def test_settings_refuse_an_unknown_key_and_an_even_window():
    with pytest.raises(ValueError, match="unknown"):
        w.settings({"wp5_route_two_walls": {"sweep": 7}})
    with pytest.raises(ValueError, match="odd"):
        w.settings({"wp5_route_two_walls": {"sweeps": 6}})


def test_the_wall_is_half_way_at_the_edge_and_spans_its_stated_length():
    got = w.wall_share(np.array([-1.0e4, 0.0, 1.0e4, 1.5e5, 3.0e5]), 3.0e5, 2.0e4)
    assert got == pytest.approx([0.1, 0.5, 0.9, 1.0, 0.5], abs=1.0e-3)


def test_the_window_sits_a_stated_number_of_sweeps_off_the_edge():
    for phase in (0.0, 0.3, 0.999):
        c = w.sweep_centres_m(phase, SPACING_M, 9, offset=-2)
        assert c.size == 9
        assert np.diff(c) == pytest.approx(SPACING_M)
        assert abs(c[4] + 2 * SPACING_M) <= 0.5 * SPACING_M
        assert c[0] < 0.0 < c[-1]


def test_the_window_place_varies_and_keeps_the_edge_inside():
    s = w.Settings()
    offsets = [w.draw_case("smoke", n, s)["offset1"] for n in range(40)]
    assert set(offsets) == {-2, -1, 0, 1, 2}
    with pytest.raises(ValueError, match="jitter"):
        w.settings({"wp5_route_two_walls": {"sweeps": 5, "jitter": 2}})


def test_the_blind_rule_ignores_the_flags():
    c = w.sweep_centres_m(0.5, SPACING_M, 9, offset=2)
    for flags in ([False] * 9, [True] * 9):
        assert w.edge_estimate(flags, c, SPACING_M, "blind") == pytest.approx(2 * SPACING_M)


def test_a_width_change_about_the_same_centre_moves_the_entry_edge():
    edge, width, wall = w.evolved_geometry(3.0e5, 2.0e4, 0.2)
    assert (edge, width, wall) == pytest.approx((-3.0e4, 3.6e5, 2.4e4))
    assert edge + 0.5 * width == pytest.approx(1.5e5)


def test_perfect_flags_place_the_edge_within_half_a_spacing_with_every_rule():
    for phase in (0.0, 0.25, 0.75):
        c = w.sweep_centres_m(phase, SPACING_M, 7)
        for rule in ("first", "two", "change"):
            got = w.edge_estimate(c > 0.0, c, SPACING_M, rule)
            assert abs(got) <= 0.5 * SPACING_M + 1.0e-6


def test_one_false_alarm_moves_the_first_flag_and_not_the_other_rules():
    c = w.sweep_centres_m(0.5, SPACING_M, 7)
    flags = [True, False, False, True, True, True, True]
    assert w.edge_estimate(flags, c, SPACING_M, "first") == pytest.approx(c[0] - 0.5 * SPACING_M)
    assert w.edge_estimate(flags, c, SPACING_M, "two") == pytest.approx(c[3] - 0.5 * SPACING_M)
    assert w.edge_estimate(flags, c, SPACING_M, "change") == pytest.approx(c[3] - 0.5 * SPACING_M)


def test_no_flag_gives_no_edge():
    c = w.sweep_centres_m(0.5, SPACING_M, 7)
    for rule in ("first", "two", "change"):
        assert math.isnan(w.edge_estimate([False] * 7, c, SPACING_M, rule))


def test_the_passes_of_a_profile_hold_the_stated_shares():
    s = w.Settings()
    passes = [w.passes_of(w.draw_case("mid_day_max", n, s), n, s) for n in range(s.seeds)]
    names = [p["pass"] for case in passes for p in case]
    assert names.count("first") == names.count("second") == 40
    assert names.count("evolved") == 24
    assert names.count("shifted") == 4
    changes = [p["evolve"] for case in passes for p in case if p["pass"] == "evolved"]
    assert sorted(set(changes)) == [-0.2, -0.1, 0.1, 0.2]
    assert all(changes.count(c) == 6 for c in set(changes))


def test_a_case_is_the_same_whatever_the_run_size():
    a = w.draw_case("high_night", 3, w.Settings(seeds=1))
    assert a == w.draw_case("high_night", 3, w.Settings(seeds=40))
    assert a != w.draw_case("high_night", 4, w.Settings())


def _rows(flags_by_pass: dict[str, list[bool]], phase: float = 0.5) -> list[dict]:
    c = w.sweep_centres_m(phase, SPACING_M, 7)
    return [{"profile": "p", "seed": 0, "pass": name, "evolve": 0.0, "shift_m": 0.0, "k": k, "rel": k - 3,
             "x_m": float(c[k]),
             "edge_m": 0.0, "flag_trace": f, "flag_second": f}
            for name, flags in flags_by_pass.items() for k, f in enumerate(flags)]


def test_the_drift_error_is_the_edge_difference_over_the_interval_and_missed_pairs_count():
    on, late = [False] * 3 + [True] * 4, [False] * 4 + [True] * 3
    s = w.Settings(dts_min=(10.0,))
    got = w.summarise(_rows({"first": on, "second": late}), s, SPACING_M)
    pair = next(r for r in got["pairs"] if r["profile"] == "all" and r["config"] == "trace" and r["rule"] == "first")
    assert pair["bias_mps"] == pytest.approx(SPACING_M / 600.0)
    assert pair["within_threshold_of_all"] == 0.0
    missed = w.summarise(_rows({"first": on, "second": [False] * 7}), s, SPACING_M)
    pair = next(r for r in missed["pairs"] if r["profile"] == "all" and r["config"] == "trace" and r["rule"] == "first")
    assert pair["both_found"] == 0.0 and pair["within_threshold_of_all"] == 0.0


def test_the_shift_check_compares_the_moved_pass_with_the_second():
    on = [False] * 3 + [True] * 4
    other = [False] * 2 + [True] * 5
    got = w.shift_check(_rows({"first": on, "second": on, "shifted": other}), SPACING_M)
    assert got[0]["same_flag"] == pytest.approx(6.0 / 7.0)
    assert got[0]["same_edge"] == 0.0


def test_the_geometry_figure_draws(tmp_path):
    from tss.figures import figures

    paths = figures.FIGURES["wp5_route_two_walls_geometry"].draw(tmp_path)
    assert {q.suffix for q in paths} == {".pdf", ".png"} and all(q.stat().st_size > 1000 for q in paths)


def test_the_equatorial_evening_has_more_cases_and_the_pool_takes_an_equal_number_of_each():
    s = w.Settings(seeds=1, headline_seeds=3, shift_cases=0, evolve_share=0.0)
    got = [(case["profile"], case["seed"]) for case, pas, k in w.jobs(s) if pas["pass"] == "first" and k == 0]
    assert sum(p == "eq_evening_max" for p, _ in got) == 3 and len(got) == 8
    on = [False] * 3 + [True] * 4
    rows = [{**r, "seed": seed} for seed in (0, 1) for r in _rows({"first": on, "second": on})]
    out = w.summarise(rows, w.Settings(seeds=1, dts_min=(10.0,)), SPACING_M)
    counts = {r["profile"]: r["n"] for r in out["passes"] if r["config"] == "trace" and r["rule"] == w.VERDICT_RULE}
    assert counts == {"p": 4, "all": 2}


def test_the_pinned_run_and_its_figure(tmp_path):
    from tss.config import repo_root
    from tss.figures import figures

    record = figures.FIGURES["wp5_route_two_walls"]
    pairs = figures.read_table(repo_root() / record.inputs[1])
    got = {r["dt_min"]: r for r in pairs if r["profile"] == "eq_evening_max" and r["config"] == "trace"
           and r["rule"] == w.VERDICT_RULE and r["kind"] == "rigid"}
    assert [float(got[dt]["std_mps"]) for dt in ("4.4", "8.7", "10")] == pytest.approx([122.3, 61.9, 53.8], abs=0.1)  # wp6_startdefaults_walls; wp6_p6c_walls had 127.2, 64.4, 56.0
    assert int(got["8.7"]["n"]) == 120 and float(got["8.7"]["both_found"]) == pytest.approx(105 / 120, abs=1.0e-4)
    paths = record.draw(tmp_path)
    assert {q.suffix for q in paths} == {".pdf", ".png"} and all(q.stat().st_size > 1000 for q in paths)


@pytest.mark.slow
def test_a_sweep_each_side_of_the_edge_runs_the_chain():
    from tss.studies import base_config

    s = w.Settings()
    case = w.draw_case("mid_day_max", 0, s)
    pas = {"pass": "second", "evolve": 0.0, "phase": 0.5}
    outside, inside = (w.run_sweep(case, pas, k, s, base_config([])) for k in (0, 8))
    assert outside["share"] < 0.01 and inside["share"] > 0.99
    assert outside["n_trace"] > 0 and inside["flag_trace"]


# -- the checkpoint ------------------------------------------------------------------------


def _stub_worker(args):
    """A row that depends only on its arguments, as a real ionogram's does, with a float JSON must keep exactly."""
    i = args[0]
    if i in _stub_worker.fail_on:
        raise RuntimeError("stopped")
    return {"i": i, "x": 0.1 * i / 3.0, "flag": bool(i % 2), "name": f"r{i}"}, 0.5 + i


_stub_worker.fail_on = set()


def test_checkpoint_resume_gives_the_rows_of_an_uninterrupted_run(tmp_path):
    work = [(i,) for i in range(12)]
    s0 = w.settings({})
    plain, cpu0 = w.run_jobs(work, _stub_worker, 1, "t", s0, {})
    s = w.settings({"wp5_route_two_walls": {"checkpoint": str(tmp_path / "ck.jsonl")}})
    _stub_worker.fail_on = {7}
    with pytest.raises(RuntimeError):
        w.run_jobs(work, _stub_worker, 1, "t", s, {})
    assert 0 < len((tmp_path / "ck.jsonl").read_text().splitlines()) < 13
    _stub_worker.fail_on = set()
    with (tmp_path / "ck.jsonl").open("a") as fh:
        fh.write('{"i": 11, "row": {"i": 1')     # a line cut short by the stop
    ran = []
    inner = _stub_worker

    def counting(args):
        ran.append(args[0])
        return inner(args)

    resumed, cpu1 = w.run_jobs(work, counting, 1, "t", s, {})
    assert resumed == plain and cpu1 == cpu0
    assert sorted(ran) == list(range(7, 12))       # the first seven came from the file
    again, _ = w.run_jobs(work, counting, 1, "t", s, {})
    assert again == plain and len(ran) == 5        # nothing is run twice


def test_checkpoint_from_other_settings_is_refused(tmp_path):
    work = [(i,) for i in range(3)]
    path = str(tmp_path / "ck.jsonl")
    s = w.settings({"wp5_route_two_walls": {"checkpoint": path}})
    w.run_jobs(work, _stub_worker, 1, "t", s, {})
    other = w.settings({"wp5_route_two_walls": {"checkpoint": path, "sweeps": 7}})
    with pytest.raises(ValueError, match="different run"):
        w.run_jobs(work, _stub_worker, 1, "t", other, {})
    with pytest.raises(ValueError, match="different run"):
        w.run_jobs(work, _stub_worker, 1, "t", s, {"other": 1})


def test_checkpoint_from_another_commit_is_refused_and_its_path_is_not_in_the_key(tmp_path, monkeypatch):
    """Code review C-M04: the key holds the commit, and not where the file is kept."""
    work = [(i,) for i in range(3)]
    path = str(tmp_path / "ck.jsonl")
    s = w.settings({"wp5_route_two_walls": {"checkpoint": path}})
    monkeypatch.setattr(w, "_code_state", lambda: {"commit": "aaaa", "dirty": False, "dirty_files": []})
    w.run_jobs(work, _stub_worker, 1, "t", s, {})
    monkeypatch.setattr(w, "_code_state", lambda: {"commit": "bbbb", "dirty": False, "dirty_files": []})
    with pytest.raises(ValueError, match="different run"):
        w.run_jobs(work, _stub_worker, 1, "t", s, {})
    monkeypatch.setattr(w, "_code_state", lambda: {"commit": "aaaa", "dirty": False, "dirty_files": []})
    here = {"wp5_route_two_walls": {"checkpoint": path, "sweeps": 5}}
    moved = {"wp5_route_two_walls": {"checkpoint": str(tmp_path / "elsewhere.jsonl"), "sweeps": 5}}
    assert w.checkpoint_key(s, here, 3) == w.checkpoint_key(s, moved, 3)


def test_the_spread_is_the_sample_standard_deviation():
    e = np.array([1.0, 2.0, 4.0, 8.0, np.nan])
    assert w._spread(e)["std"] == pytest.approx(np.std([1.0, 2.0, 4.0, 8.0], ddof=1))
    assert math.isnan(w._spread(np.array([3.0]))["std"])


def test_configuration_and_profiles_default_to_the_pinned_runs_and_can_move_the_check_to_900_km():
    default = w.settings({})
    assert default.configuration == "leo_500km_single" and default.profiles is None
    s = w.settings({"wp5_route_two_walls": {"configuration": "wp7_a1_900km_5m", "profiles": ["eq_evening_max"],
                                             "seeds": 2, "headline_seeds": 2}})
    assert s.configuration == "wp7_a1_900km_5m" and s.profiles == ("eq_evening_max",)
    assert {c["profile"] for c, _, _ in w.jobs(s)} == {"eq_evening_max"}
    assert len(w.jobs(w.settings({"wp5_route_two_walls": {"seeds": 1, "headline_seeds": 1}}))) == len(
        w.jobs(w.settings({"wp5_route_two_walls": {"seeds": 1, "headline_seeds": 1, "profiles": None}})))
    with pytest.raises(ValueError, match="profiles"):
        w.settings({"wp5_route_two_walls": {"profiles": ["nowhere"]}})



# -- the diagnostic options of WP7 (27 December 2026) ----------------------------------------


def test_the_defaults_are_the_pinned_runs_noise_on_and_the_tracker_trace():
    s = w.settings({})
    assert s.noise is True and s.reading == "trace"
    assert w.settings({"wp5_route_two_walls": {"noise": False, "reading": "truth"}}).reading == "truth"
    with pytest.raises(ValueError, match="reading"):
        w.settings({"wp5_route_two_walls": {"reading": "perfect"}})


def test_a_diagnostic_run_has_its_own_checkpoint_key():
    base = w.settings({})
    key = w.checkpoint_key(base, {}, 10)
    assert key != w.checkpoint_key(w.settings({"wp5_route_two_walls": {"noise": False}}), {}, 10)
    assert key != w.checkpoint_key(w.settings({"wp5_route_two_walls": {"reading": "truth"}}), {}, 10)


def test_the_trace_check_counts_what_the_tracker_read_of_the_true_echoes():
    truth = np.array([1.0e5, 1.1e5, 1.2e5, np.nan, 1.4e5, 1.5e5])
    own = np.array([1.0e5 + 100.0, np.nan, 1.2e5 + 5.0e4, 9.9e4, np.nan, 1.5e5 - 200.0])
    got = w.trace_check(own, truth)
    assert got["n_truth"] == 5 and got["n_read"] == 3
    assert got["read_share"] == pytest.approx(3 / 5)
    assert got["far_share"] == pytest.approx(1 / 3)                  # one of the three is more than 20 km off
    assert got["median_abs_err_m"] == pytest.approx(200.0)
    empty = w.trace_check(np.full(3, np.nan), np.full(3, np.nan))
    assert empty["n_truth"] == 0 and np.isnan(empty["read_share"]) and np.isnan(empty["median_abs_err_m"])


@pytest.mark.slow
def test_a_noise_free_sweep_with_the_true_trace_is_flagged_like_the_depletion():
    from tss.studies import base_config

    s = w.settings({"wp5_route_two_walls": {"noise": False, "reading": "truth"}})
    case = w.draw_case("mid_day_max", 0, s)
    pas = {"pass": "second", "evolve": 0.0, "phase": 0.5}
    outside, inside = (w.run_sweep(case, pas, k, s, base_config([])) for k in (0, 8))
    for row in (outside, inside):
        assert row["n_truth"] > 0 and 0.0 <= row["read_share"] <= 1.0
        assert "flag_second" in row and row["sig_second"] is not None
    assert inside["flag_second"]                       # the true trace shows the crossing inside the depletion
    assert not outside["flag_second"]
