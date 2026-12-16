"""The scoring script's rule for choosing a tracker, first and second round (WP5 re-baseline plan, sections 3.1, 8.1).

Layer: tests
WP: WP5
Claims: C2
Requirements: SCI-05, SCI-07
"""

from __future__ import annotations

import importlib.util
from pathlib import Path

import pytest

from tss.l3_signal.tracker import TrackerSettings

SCRIPT = Path(__file__).resolve().parents[2] / "scripts" / "score_tracker_candidates.py"


@pytest.fixture(scope="module")
def S():
    spec = importlib.util.spec_from_file_location("score_tracker_candidates", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _score(passes, lost_km=0.0, violations=()):
    return {"runs": 400, "missing": 0, "passes": passes, "errors": 0, "lost_km": lost_km,
            "violations": list(violations)}


def test_first_round_is_the_sixteen_candidates(S):
    assert len(S.FIRST_ROUND) == 16
    assert not set(S.ROUND_TWO) & set(S.FIRST_ROUND)
    assert set(S.ROUND_TWO) <= set(S.CANDIDATES)


def test_every_candidate_is_a_valid_tracker(S):
    for fields in S.CANDIDATES.values():
        TrackerSettings(**fields)
    assert S.CANDIDATES["unbounded_low"]["up_cap_m"] >= TrackerSettings().max_range_m


def test_first_round_survivors_are_unchanged_by_the_second_round(S):
    scores = {"unchanged": _score(329), "a": _score(358), "b": _score(357, 18), "c": _score(357, 20),
              "d": _score(357, 48), "e": _score(357, 309), "f": _score(328), "g": _score(400, violations=["x"])}
    assert S.survivors(scores) == ["a", "b", "c", "d"]


def test_second_round_survivors(S):
    scores = {"unchanged": _score(329), "unchanged_low": _score(355), "relaxed060_low": _score(358),
              "relaxed070_low": _score(357, 40), "relaxed080_low": _score(357, 30), "unbounded_low": _score(380)}
    # the best two of the new candidates, ties by the smaller loss, and relaxed060_low never goes on again
    assert S.survivors(scores, second=True) == ["unbounded_low", "relaxed080_low"]
    scores["unbounded_low"]["violations"] = ["a Chapman run lost"]
    assert S.survivors(scores, second=True) == ["relaxed080_low", "relaxed070_low"]
    scores["relaxed070_low"]["passes"] = scores["relaxed080_low"]["passes"] = 354
    assert S.survivors(scores, second=True) == []


def test_second_round_report_names_an_edge(S, tmp_path):
    """The report says so plainly when the best new candidate is at the edge of the new range."""
    import json

    def rows(passing, reach=1.0):
        out = {}
        for i in range(3):
            for clutter in ("on", "off"):
                verdict = "goal" if i < passing else "fail"
                out[("isis", i, clutter)] = {"sci05_span_verdict": verdict, "sci07_span_verdict": verdict,
                                              "span_reached": reach, "sat_alt_km": 1000.0, "h_low_km": 500.0}
        return out

    def write(folder, name, data):
        folder.mkdir(parents=True, exist_ok=True)
        with open(folder / f"{name}.jsonl", "w", encoding="utf-8") as fh:
            for key, row in data.items():
                fh.write(json.dumps({"job": [name, *key], "row": row}) + "\n")

    S.simulator_moves = lambda unchanged: []
    for stage in ("screen", "full"):
        folder = tmp_path / stage
        for name, passing in (("unchanged", 1), ("unchanged_low", 2), ("relaxed060_low", 2),
                              ("relaxed070_low", 2), ("relaxed080_low", 3), ("unbounded_low", 2)):
            write(folder, name, rows(passing))
    text = S.report(tmp_path, second=True)
    assert "Go on to all of ISIS-1: relaxed080_low" in text
    assert "relaxed060_low" in text and "By the rule, among the new candidates and relaxed060_low: relaxed080_low" in text
    assert "edge of the new range" in text
