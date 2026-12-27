"""WP7 feasibility (``tss.l5_assessment.feasibility``): the subset, the shares, the grid and the cell label."""

from __future__ import annotations

import math

import numpy as np
import pytest

from tss.interfaces import Assessment
from tss.l5_assessment import feasibility as fe
from tss.requirements import load_requirements

GRID = {
    "sweep": "A1", "altitudes_km": [500, 700, 900, 1400], "antenna_lengths_m": [5, 10, 20, 40],
    "orbit_classes": ["O1", "O2"], "solar": ["min", "max"],
    "governing": {"altitude_km": 900, "orbit_class": "O1", "solar": "min"},
    "slices": {"antenna_lengths_m": [5, 20], "power_w": [0.1, 0.25, 0.5, 1.0], "dwell_s": [0.0134, 0.0268, 0.0402],
               "sky_k": [1.0e7, 4.0e7]},
    "runs": {"iri_scenes_per_set": 100, "chapman_runs_per_cell": 60},
}


def test_the_subset_is_the_27_scored_requirements_of_rev_h():
    scored = set(load_requirements())
    assert set(fe.SUBSET) == scored
    assert len(fe.SUBSET) == 27
    assert sum(len(v) for v in fe.GROUPS.values()) == 27


def test_the_groups_have_the_sizes_of_the_design_note():
    assert [len(fe.GROUPS[g]) for g in "ACDE"] == [14, 5, 6, 2]
    assert fe.source_of("SCI-05") == "run" and fe.source_of("SCI-23") == "carried" and fe.source_of("INS-08") == "out"


def test_the_subset_hash_is_stable_and_changes_with_the_subset():
    assert fe.subset_hash() == fe.subset_hash() and len(fe.subset_hash()) == 64
    import hashlib

    other = hashlib.sha256("\n".join(fe.SUBSET[:-1]).encode()).hexdigest()
    assert fe.subset_hash() != other


def test_an_id_outside_the_subset_is_refused():
    with pytest.raises(KeyError, match="not in the WP7 subset"):
        fe.group_of("SCI-20")


def test_scope_sci23_is_out_in_o1_and_in_in_o2_and_the_c5_pair_is_always_out():
    assert fe.scope_of("SCI-23", orbit_class="O1")[0] == "out"
    assert fe.scope_of("SCI-23", orbit_class="O2") == ("in", "")
    assert fe.scope_of("SCI-23", orbit_class="none") == ("in", "")
    assert fe.scope_of("INS-08", orbit_class="O2")[0] == "out"


def test_the_a2_sweep_has_closed_form_values_for_five_requirements_only():
    ok = [r for r in fe.SUBSET if fe.evaluable_in_sweep(r, "A2")]
    assert sorted(ok) == ["INS-02", "INS-03", "INS-07", "INS-14", "SCI-09"]
    assert all(fe.evaluable_in_sweep(r, "A1") for r in fe.SUBSET)


def test_wilson_interval_known_values_and_limits():
    lo, hi = fe.wilson_interval(95, 100)
    assert lo == pytest.approx(0.8882, abs=2e-4) and hi == pytest.approx(0.9785, abs=2e-4)
    assert fe.wilson_interval(0, 10)[0] == 0.0 and fe.wilson_interval(10, 10)[1] == 1.0
    assert all(math.isnan(v) for v in fe.wilson_interval(0, 0))


def test_share_verdict_follows_the_bars_and_flags_what_it_cannot_decide():
    v = fe.share_verdict(990, 990, 1000)
    assert v["verdict"] == "goal"
    v = fe.share_verdict(970, 400, 1000)
    assert v["verdict"] == "threshold" and not v["marginal"]
    v = fe.share_verdict(94, 20, 100)
    assert v["verdict"] == "fail" and v["marginal"], "94 of 100 against a 95 per cent bar cannot be told from the bar"
    v = fe.share_verdict(95, 40, 100)
    assert v["verdict"] == "threshold" and v["marginal"]
    assert fe.share_verdict(0, 0, 0)["verdict"] == "not_evaluated"
    with pytest.raises(ValueError):
        fe.share_verdict(5, 6, 10)


def test_the_bars_are_those_of_ins01a():
    assert (fe.BAR_THRESHOLD, fe.BAR_GOAL) == (0.95, 0.99)


def test_two_step_verdict_is_not_evaluated_without_the_coverage_and_shows_step_two():
    out = fe.two_step_verdict(None, (990, 900, 1000))
    assert out["verdict"] == "not_evaluated" and out["step2"]["verdict"] == "threshold" and out["step1"] is None


def test_two_step_verdict_takes_the_lower_of_the_two_steps():
    covered_95 = (9500, 10000)
    out = fe.two_step_verdict(covered_95, (9990, 9990, 10000))
    assert out["verdict"] == "threshold", "95 per cent coverage reaches the threshold bar and not the goal bar"
    out = fe.two_step_verdict((9990, 10000), (800, 100, 1000))
    assert out["verdict"] == "fail"
    out = fe.two_step_verdict((9990, 10000), (9990, 9990, 10000))
    assert out["verdict"] == "goal" and out["product"] == pytest.approx(0.999 * 0.999)


def test_the_crossed_grid_has_64_cells_each_with_its_own_name():
    cells = fe.grid_cells(GRID)
    assert len(cells) == 64
    assert len({c.name for c in cells}) == 64
    assert "wp7_a1_900km_20m_o1_min" in {c.name for c in cells}


def test_the_slices_are_the_14_cells_off_the_governing_values_and_none_repeats_a_crossed_cell():
    sl = fe.grid_slices(GRID)
    assert len(sl) == 14
    names = {c.name for c in sl}
    assert len(names) == 14
    assert not names & {c.name for c in fe.grid_cells(GRID)}
    assert all(c.altitude_km == 900 and c.orbit_class == "O1" and c.solar == "min" for c in sl)
    assert "wp7_a1_900km_5m_o1_min_p0.1w" in names and "wp7_a1_900km_20m_o1_min_d13.4ms" in names


def test_the_run_arithmetic_is_the_design_notes():
    n = fe.count_runs(GRID)
    assert n["crossed_cells"] == 64 and n["crossed_iri"] == 6400 and n["chapman"] == 960 and n["slices"] == 1400
    assert n["total"] == 8760
    assert n["total"] * 23.6 / 3600 / 18 == pytest.approx(3.19, abs=0.01)


def _rec(verdict, *, margin=1.0, threshold=10.0, scope="in", marginal=False):
    return {"verdict": verdict, "margin": margin, "threshold": threshold, "scope": scope, "marginal": marginal}


def test_a_cell_closes_only_when_everything_in_scope_is_evaluated():
    recs = {"A": _rec("goal"), "B": _rec("threshold")}
    assert fe.cell_label(recs)["label"] == "closes at threshold"
    assert fe.cell_label({"A": _rec("goal"), "B": _rec("goal")})["label"] == "closes at goal"
    lab = fe.cell_label({"A": _rec("goal"), "B": _rec("not_evaluated", margin=None), "C": _rec("goal")})
    assert lab["label"] == "closes at goal where evaluated (2 of 3)" and lab["not_evaluated"] == ["B"]


def test_a_failing_cell_lists_its_failures_worst_margin_first_and_ignores_what_is_out_of_scope():
    recs = {"A": _rec("fail", margin=-1.0, threshold=10.0), "B": _rec("fail", margin=-5.0, threshold=10.0),
            "C": _rec("goal"), "D": _rec("fail", scope="out"), "E": _rec("not_evaluated", margin=None)}
    lab = fe.cell_label(recs)
    assert lab["label"] == "does not close" and lab["failing"] == ["B", "A"] and lab["binding"] == "B"
    assert lab["n_in_scope"] == 4 and lab["n_evaluated"] == 3


def test_a_boolean_failure_with_no_margin_is_the_worst_and_the_marginal_ones_are_listed():
    recs = {"A": _rec("fail", margin=-0.2), "B": _rec("fail", margin=None, threshold=True),
            "C": _rec("threshold", marginal=True)}
    lab = fe.cell_label(recs)
    assert lab["binding"] == "B" and lab["marginal"] == ["C"]
    assert fe.relative_margin({"margin": None}) == float("-inf")
    assert fe.relative_margin({"margin": 2.0, "threshold": 10.0}) == pytest.approx(0.2)
    assert fe.cell_label({})["label"] == "nothing in scope"


def _assessment(**verdicts):
    return Assessment(configuration="c", requirements={r: {"verdict": v[0], "margin": v[1], "threshold": 10.0}
                                                       for r, v in verdicts.items()})


def test_feasible_mask_and_binding_requirement_use_only_the_stated_subset():
    a = [_assessment(X=("goal", 1.0), Y=("threshold", 1.0)), _assessment(X=("goal", 1.0), Y=("fail", -2.0)),
         _assessment(X=("fail", -1.0), Y=("fail", -5.0)), _assessment(X=("goal", 1.0))]
    assert fe.feasible_mask(a, required_ids=["X", "Y"]).tolist() == [True, False, False, False]
    assert fe.feasible_mask(a, required_ids=["X"]).tolist() == [True, True, False, True]
    assert fe.feasible_mask(a, level="goal", required_ids=["X", "Y"]).tolist() == [False, False, False, False]
    assert list(fe.binding_requirement(a, required_ids=["X", "Y"])) == ["", "Y", "Y", ""]
    with pytest.raises(ValueError, match="level"):
        fe.feasible_mask(a, level="best", required_ids=["X"])


def test_a_surface_is_one_panel_and_refuses_two_cells_at_one_point():
    rows = [{"altitude_km": h, "antenna_length_m": a, "orbit_class": o, "label": f"{o}{h}{a}", "binding": ""}
            for o in ("O1", "O2") for h in (500, 900) for a in (5, 20)]
    s = fe.feasibility_surface(rows, panel={"orbit_class": "O2"})
    assert s["x_values"] == [5, 20] and s["y_values"] == [500, 900]
    assert s["label"].shape == (2, 2) and s["label"][1, 0] == "O2900" + "5"
    assert np.all(s["label"] != "")
    with pytest.raises(ValueError, match="two cells"):
        fe.feasibility_surface(rows)


def test_logged_statistics_count_the_scenes_at_each_value_and_form_no_verdict():
    out = fe.logged_statistics(["goal"] * 3 + ["threshold"] * 5 + ["fail"] * 2, achieved=list(range(10)), margins=[1.0] * 10)
    assert (out["n"], out["n_goal"], out["n_threshold"], out["n_fail"]) == (10, 3, 5, 2)
    assert out["share_threshold"] == 0.8 and out["share_goal"] == 0.3
    assert out["ci_threshold"][0] < 0.8 < out["ci_threshold"][1]
    assert out["achieved_min"] == 0 and out["achieved_median"] == 4.5 and out["achieved_max"] == 9
    assert "verdict" not in out
    assert fe.logged_statistics([])["n"] == 0 and "share_threshold" not in fe.logged_statistics([])


def test_a_logged_record_is_left_out_of_the_label_and_listed_beside_it():
    recs = {"A": {"verdict": "threshold", "margin": 1.0, "threshold": 2.0},
            "B": {"verdict": "fail", "margin": -1.0, "threshold": 2.0, "scored": False},
            "C": {"verdict": "logged", "scored": False}}
    lab = fe.cell_label(recs)
    assert lab["label"] == "closes at threshold" and lab["failing"] == [] and lab["n_in_scope"] == 1
    assert lab["logged"] == ["B", "C"]
    assert fe.is_scored("SCI-05") and not fe.is_scored("INS-10")


def test_a_label_says_when_sci05_and_sci07_could_not_be_scored_for_want_of_a_coverage_step():
    """The Chapman cells of the P3 sweep read "closes at threshold where evaluated (9 of 21)" with SCI-05 and SCI-07 unscored."""
    no_cov = {"verdict": "not_evaluated", "margin": None, "threshold": 0.1, "scope": "in",
              "reason": "coverage of the orbit class's samples by the sweep comes from the IRI scene sets, P2"}
    recs = {"INS-05": _rec("goal"), "SCI-05": dict(no_cov), "SCI-07": dict(no_cov)}
    lab = fe.cell_label(recs, altitude_km=900)
    assert lab["label"] == "closes at goal where evaluated (1 of 3); not scored for SCI-05/SCI-07: no coverage step"
    assert lab["not_evaluated"] == ["SCI-05", "SCI-07"]
    # a cell that does score them is labelled as before, and a failure still reads as a failure
    assert fe.cell_label({"SCI-05": _rec("goal"), "SCI-07": _rec("goal")})["label"] == "closes at goal"
    failing = fe.cell_label({"INS-05": _rec("fail", margin=-1.0), "SCI-05": dict(no_cov)})
    assert failing["label"] == "does not close"
    # an unevaluated SCI-05 for another reason is not called a coverage problem
    other = {"verdict": "not_evaluated", "margin": None, "scope": "in", "reason": "no chapman value without a chain result"}
    assert "coverage" not in fe.cell_label({"INS-05": _rec("goal"), "SCI-05": other})["label"]
