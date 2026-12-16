"""The WP6 follow-on measurement (study wp6_low_start): the preset in the configuration and the totals."""

from __future__ import annotations

import math

from tss.studies import wp6_low_start as lo


def _row(sci05, *, ratio=1.0, flag=False, n=10, wrong=1):
    return {"sci05": sci05, "sci07_m": 5e3, "ratio_true": ratio, "flag": flag, "coverage_gap_m": 10e3,
            "completeness_o": 0.5, "n_samples": n, "n_wrong": wrong}


def test_the_preset_goes_into_the_l3_tier_and_keeps_its_name():
    cfg = {"tiers": {"l3": "baseline", "l4": "baseline"}, "seed": 0}
    out = lo.with_preset(cfg, "low_start")
    assert out["tiers"]["l3"] == {"name": "baseline", "tracker": {"preset": "low_start"}}
    assert out["tiers"]["l4"] == "baseline" and cfg["tiers"]["l3"] == "baseline"


def test_the_runs_are_made_with_the_start_reading_of_the_pinned_campaign():
    """``uh_start`` is on by default since 2026-12-12; this study's runs must be those of ``trk_both_campaign``."""
    cfg = {"tiers": {"l3": "baseline"}, "seed": 0}
    off = lo.start_off(cfg)
    assert off["tiers"]["l3"] == {"name": "baseline", "tracker": {"preset": "pre_freeze", "uh_start": False}} and cfg["tiers"]["l3"] == "baseline"
    on = lo.with_preset(off, "low_start")
    assert on["tiers"]["l3"]["tracker"] == {"uh_start": False, "preset": "low_start"}


def test_the_totals_count_failures_and_wrong_samples():
    t = lo.totals([_row(0.02), _row(0.4, ratio=1.5, flag=True), _row(math.nan, n=0, wrong=0), {"error": "x"}])
    assert t["runs"] == 3 and t["late"] == 1 and t["flagged"] == 1
    assert t["sci05_fail"] == 2  # a run with no score counts as a failure
    assert t["samples"] == 20 and t["wrong_share"] == 0.1


def test_the_changed_runs_are_listed_by_direction():
    results = {"off": {"a": {"row": _row(0.4)}, "b": {"row": _row(0.01)}, "c": {"row": _row(0.05)}},
               "on": {"a": {"row": _row(0.05)}, "b": {"row": _row(0.20)}, "c": {"row": _row(0.06)}}}
    moved = lo.changed(results, ["a", "b", "c"])
    assert moved == {"better": ["a"], "worse": ["b"], "pass_to_fail": ["b"], "fail_to_pass": ["a"]}


def test_the_study_is_registered():
    from tss.studies import STUDIES

    assert "wp6_low_start" in STUDIES
