"""Counting and the equivalence of ``scripts/score_depletion_isis.py`` with the pipeline's own screen.

Layer: tests
WP: WP5
Claims: C2
Requirements: SCI-09
"""

from __future__ import annotations

import importlib.util
import os
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[2]


@pytest.fixture(scope="module")
def script():
    spec = importlib.util.spec_from_file_location("score_depletion_isis", REPO / "scripts" / "score_depletion_isis.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _row(index, clutter, flagged, stratum="mid/day/low_sun"):
    return {"index": index, "clutter": clutter, "second_flagged": flagged, "stratum": stratum, "fn_band": "1-2 MHz"}


def test_the_rate_counts_runs_and_resamples_records(script):
    rows = [_row(i, c, i < 5) for i in range(100) for c in ("on", "off")]
    got = script.rate(rows, lambda r: r["second_flagged"])
    assert (got["k"], got["n"], got["records"]) == (10, 200, 100)
    assert got["rate"] == pytest.approx(0.05) and 0.0 < got["lo"] < 0.05 < got["hi"] < 0.12


def test_no_runs_give_no_rate(script):
    assert script.rate([], lambda r: True)["n"] == 0


def test_the_groups_split_on_clutter_and_the_parts_of_the_stratum(script):
    rows = [_row(1, "on", True, "high/night/high_sun"), _row(1, "off", False, "high/night/high_sun"), _row(2, "on", False)]
    got = {name: len(rs) for name, rs in script.groups(rows)}
    assert got["all"] == 3 and got["clutter on"] == 2 and got["high latitude"] == 2 and got["mid latitude"] == 1
    assert got["night"] == 2 and got["low solar activity"] == 1 and got["f_N 1-2 MHz"] == 3


def test_a_run_passes_only_with_both_requirements(script):
    row = {"second_sci05_span_verdict": "goal", "second_sci07_span_verdict": "fail",
           "sci05_span_verdict": "threshold", "sci07_span_verdict": "goal"}
    assert script.passes(row) and not script.passes(row, "second")


@pytest.mark.slow
@pytest.mark.parametrize("job", [(100, "off"), (2914, "on")])
def test_the_screen_applied_afterwards_is_the_pipelines_own(script, job, monkeypatch):
    if not os.environ.get("TSS_ISIS_NE"):
        pytest.skip("needs the ISIS-1 records")
    from tss.pipeline import Pipeline

    got = script.run_job(job)["row"]
    assert not got.get("error"), got.get("error")
    plain = Pipeline.__init__

    def with_screen(self, *args, **kwargs):
        plain(self, *args, **{**kwargs, "depletion": {"enabled": True, "reader": "second"}})

    monkeypatch.setattr(Pipeline, "__init__", with_screen)
    from tss.studies import isis1_retrieval as s

    piped = s.run_record(*job)
    for key in ("sci05_span_verdict", "sci07_span_verdict", "span_reached", "sci05_span", "sci07_span_m"):
        want, have = piped[key], got[f"second_{key}" if key != "span_reached" else "second_span_reached"]
        assert have == want or (want != want and have != have), key
