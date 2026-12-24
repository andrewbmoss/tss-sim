"""The tracker's defaults are the tracker frozen on 15 December 2026 (``low_start`` with the rise limit at 0.60) with the
``trace_end`` cut added on 22 December 2026.  The runs pinned before then are reproduced with ``trace_end`` off.

Layer: tests
WP: WP5
Claims: C2
Requirements: SCI-05, SCI-07
"""

from __future__ import annotations

import gzip
import importlib.util
import json
import math
from pathlib import Path

import pytest

from tss.l3_signal import tracker as tr

REPO = Path(__file__).resolve().parents[2]


def test_the_defaults_are_the_chosen_candidate():
    chosen = tr.TrackerSettings(preset="low_start", rise_relaxed=True, up_frac_relaxed=0.60, trace_end=True)
    default = tr.TrackerSettings()
    assert {**tr.settings_record(default), "preset": None} == {**tr.settings_record(chosen), "preset": None}


def test_pre_freeze_is_the_default_of_12_to_15_december():
    s = tr.TrackerSettings(preset="pre_freeze")
    assert (s.ledge_down_m, s.extend_low, s.rise_relaxed, s.uh_start) == (0.0, False, False, True)
    assert {**tr.settings_record(s), "preset": "start_fix"} == tr.settings_record(tr.TrackerSettings(preset="start_fix"))


@pytest.mark.slow
@pytest.mark.parametrize(("profile", "seed", "clutter"), [("eq_evening_max", 2, "off"), ("mid_day_max", 1, "on")])
def test_the_defaults_reproduce_the_scored_runs_of_the_chosen_candidate(profile, seed, clutter):
    from tss.pipeline import build_tiers
    from tss.studies import wp4_campaign as w

    spec = importlib.util.spec_from_file_location("score_tracker_candidates", REPO / "scripts" / "score_tracker_candidates.py")
    script = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(script)
    config = script.candidate_config(f"wp6_default_m2_chapman_{clutter}", "relaxed060_low")
    config["tiers"]["l3"]["tracker"] = {"trace_end": False}   # the defaults, less the cut added after this pin
    config["tiers"]["l4"] = {"name": "lamination_magnetoionic", "lamina_law": "linear_f"}   # and the linear law, Jackson's being the default since 25 December 2026
    pinned = REPO / "data" / "reference" / "wp5_rebaseline_tracker_choice_slice_relaxed060_low" / "relaxed060_low.jsonl.gz"
    with gzip.open(pinned, "rt", encoding="utf-8") as fh:
        want = next(rec["row"] for rec in map(json.loads, fh)
                    if rec["job"] == ["relaxed060_low", "chapman", profile, seed, clutter])
    shared = build_tiers({k: v for k, v in config["tiers"].items() if k not in ("l0", "l2")})
    got = w.run_one(profile, seed, config=config, configuration="leo_500km_single",
                    clutter=w._clutter_for(config, clutter), shared=shared)
    for key in ("sci05", "sci07_m", "sci05_verdict", "sci07_verdict"):
        a, b = got[key], want[key]
        if isinstance(b, float):
            assert (math.isnan(a) and math.isnan(b)) or a == pytest.approx(b, rel=1e-9), key
        else:
            assert a == b, key
