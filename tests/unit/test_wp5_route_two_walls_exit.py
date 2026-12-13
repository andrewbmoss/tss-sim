"""WP5 P6d: both edges of a depletion, the drift from their mean and the width change from their difference."""

from __future__ import annotations

import math

import numpy as np
import pytest

from tss.studies import wp5_route_two_walls as walls
from tss.studies import wp5_route_two_walls_exit as x

SPACING_M = 32.0e3
WIDTH_M = 300.0e3


def test_the_settings_are_p6cs_and_a_window_that_reaches_the_other_edge_is_refused():
    assert x.settings({}) == walls.Settings()
    assert x.settings({"wp5_route_two_walls_exit": {"seeds": 2}}).seeds == 2
    with pytest.raises(ValueError, match="other edge"):
        x.settings({"wp5_route_two_walls_exit": {"sweeps": 15, "jitter": 3}})


def test_perfect_flags_place_the_exit_edge_within_half_a_spacing():
    for phase in (0.0, 0.25, 0.75):
        c = walls.sweep_centres_m(phase, SPACING_M, 9, offset=10)
        for rule in ("first", "two", "change"):
            got = x.exit_estimate(c < WIDTH_M, c, SPACING_M, rule)
            assert abs(got - WIDTH_M) <= 0.5 * SPACING_M + 1.0e-6, (phase, rule)


def test_the_exit_rule_is_the_entry_rule_read_backwards():
    c = walls.sweep_centres_m(0.5, SPACING_M, 7)
    flags = [False, False, True, True, False, True, True]        # one missed sweep inside, at the entry
    mirrored = x.exit_estimate(flags[::-1], c, SPACING_M, "change")
    assert mirrored == pytest.approx(-walls.edge_estimate(flags, c, SPACING_M, "change"))
    assert math.isnan(x.exit_estimate([False] * 7, c, SPACING_M, "change"))
    assert x.exit_estimate([True] * 7, c, SPACING_M, "blind") == pytest.approx(c[3])


def test_the_entry_window_is_p6cs_and_a_shared_sweep_is_run_once():
    s = walls.Settings()
    for n in range(20):
        case = walls.draw_case("eq_evening_max", n, s)
        for pas in walls.passes_of(case, n, s):
            got = x.pass_sweeps(case, pas, SPACING_M * 1.0, s)
            g = [a["g"] for a in got]
            assert len(set(g)) == len(g)
            entry = [a for a in got if a["entry"]]
            assert [a["k"] for a in entry] == list(range(9))
            assert all(a["seed"] == s.seed and a["offset"] == pas["offset"] for a in entry)
            out = [a for a in got if a["exit"]]
            assert len(out) == 9 and np.all(np.diff([a["g"] for a in out]) == 1)
            assert all(a["seed"] != s.seed for a in got if not a["entry"])
            # the exit edge lies inside the exit window
            centre = [(a["g"] + pas["phase"] - 0.5) * SPACING_M for a in out]
            assert centre[0] < s.width_m < centre[-1]


def test_the_exit_window_varies_and_the_evolved_and_moved_passes_keep_the_seconds_sweeps():
    s = walls.Settings()
    offsets = set()
    for n in range(40):
        case = walls.draw_case("mid_day_max", n, s)
        passes = {p["pass"]: p for p in walls.passes_of(case, n, s)}
        second = [a["g"] for a in x.pass_sweeps(case, passes["second"], SPACING_M, s)]
        for name in ("evolved", "shifted"):
            if name in passes:
                assert [a["g"] for a in x.pass_sweeps(case, passes[name], SPACING_M, s)] == second
        offsets.add(x.exit_offset(case, passes["second"], SPACING_M, s)
                    - math.ceil(s.width_m / SPACING_M - passes["second"]["phase"]))
    assert offsets == {-2, -1, 0, 1, 2}


def _rows(passes: dict[str, tuple[float, float]], evolve: float = 0.0) -> list[dict]:
    """Perfect flags on a 32 km grid for passes whose flagged region is ``(entry, exit)``, in m."""
    rows = []
    for name, (entry, leave) in passes.items():
        for g in range(-4, 14):
            at = (g + 0.5) * SPACING_M
            flag = entry < at < leave
            rows.append({"profile": "p", "seed": 0, "pass": name, "evolve": evolve if name == "evolved" else 0.0,
                         "rel": g, "x_m": at, "flag_trace": flag, "flag_second": flag,
                         "entry": g <= 4, "exit": g >= 5})
    return rows


def _pick(table: list[dict], **want) -> dict:
    return next(r for r in table if all(r[k] == v for k, v in want.items()))


def test_a_move_of_both_edges_is_drift_and_a_change_of_width_is_not():
    s = walls.Settings(width_m=10 * SPACING_M, dts_min=(10.0,))
    moved = x.summarise(_rows({"first": (0.0, 10 * SPACING_M), "second": (SPACING_M, 11 * SPACING_M)}), s, SPACING_M)
    for estimator in ("mean", "entry", "exit", "entry_same"):
        got = _pick(moved["pairs"], profile="p", config="trace", estimator=estimator, kind="rigid")
        assert got["bias_mps"] == pytest.approx(SPACING_M / 600.0), estimator
    assert _pick(moved["width"], profile="p", config="trace", kind="rigid")["bias_m"] == pytest.approx(0.0)

    wider = x.summarise(_rows({"first": (0.0, 10 * SPACING_M), "evolved": (-SPACING_M, 11 * SPACING_M)}, evolve=0.2),
                        s, SPACING_M)
    pick = dict(profile="p", config="trace", kind="evolved")
    assert _pick(wider["pairs"], estimator="mean", **pick)["bias_mps"] == pytest.approx(0.0)
    assert _pick(wider["pairs"], estimator="entry", **pick)["bias_mps"] == pytest.approx(-SPACING_M / 600.0)
    assert _pick(wider["pairs"], estimator="exit", **pick)["bias_mps"] == pytest.approx(SPACING_M / 600.0)
    # the true change is 0.2 of 320 km, two spacings, and it is read without error
    assert _pick(wider["width"], profile="p", config="trace", kind="evolved")["bias_m"] == pytest.approx(0.0)


def test_a_missed_exit_counts_against_the_mean_and_not_against_the_entry():
    s = walls.Settings(width_m=10 * SPACING_M, dts_min=(10.0,))
    rows = _rows({"first": (0.0, 10 * SPACING_M), "second": (0.0, 10 * SPACING_M)})
    for r in rows:
        if r["pass"] == "second" and r["exit"]:
            r["flag_trace"] = r["flag_second"] = False
    got = x.summarise(rows, s, SPACING_M)
    pick = dict(profile="p", config="trace", kind="rigid")
    assert _pick(got["pairs"], estimator="mean", **pick)["within_threshold_of_all"] == 0.0
    assert _pick(got["pairs"], estimator="entry", **pick)["within_threshold_of_all"] == 1.0
    assert math.isnan(_pick(got["pairs"], estimator="entry_same", **pick)["std_mps"])


def test_the_study_is_registered_and_its_job_count_is_near_twice_p6cs():
    from tss.studies import available_studies

    assert x.NAME in available_studies()
    s = walls.Settings(seeds=2, headline_seeds=2)
    ratio = len(x.jobs(s, SPACING_M)) / len(walls.jobs(s))
    assert 1.7 < ratio < 2.0


def test_the_geometry_figure_draws(tmp_path):
    from tss.figures import figures

    paths = figures.FIGURES["wp5_route_two_walls_exit_geometry"].draw(tmp_path)
    assert {q.suffix for q in paths} == {".pdf", ".png"} and all(q.stat().st_size > 1000 for q in paths)


@pytest.mark.slow
def test_the_chain_runs_one_sweep_each_side_of_the_exit():
    from tss.studies import base_config

    s = walls.Settings()
    case = walls.draw_case("mid_day_max", 0, s)
    pas = {"pass": "second", "evolve": 0.0, "phase": 0.5, "offset": 0}
    out = [a for a in x.pass_sweeps(case, pas, s.speed_mps * 4.2612, s) if a["exit"]]
    inside, outside = (x.run_sweep(case, pas, at, s, base_config([])) for at in (out[0], out[-1]))
    assert inside["share"] > 0.99 and outside["share"] < 0.01
    assert inside["flag_trace"] and inside["exit"] and outside["exit"] and not outside["entry"]
    # an entry sweep is P6c's ionogram, value for value
    at = x.pass_sweeps(case, pas, s.speed_mps * 4.2612, s)[0]
    mine, theirs = x.run_sweep(case, pas, at, s, base_config([])), walls.run_sweep(case, pas, 0, s, base_config([]))
    assert {k: mine[k] for k in theirs if k != "k"} == {k: v for k, v in theirs.items() if k != "k"}
