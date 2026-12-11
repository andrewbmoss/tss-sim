"""The ``wp6_start_fix`` comparison: campaign folders in, movement of the clutter-on results out."""

from __future__ import annotations

import math

from tss.studies import wp6_start_fix as sf


def _row(run_id, *, f0=1.0e6, truth=1.0e6, sci05=0.1, sci07=5.0e3, clutter="on", set_="isis1", method="resonance"):
    key = "sci05_span" if set_ == "isis1" else "sci05"
    key7 = "sci07_span_m" if set_ == "isis1" else "sci07_m"
    return {"run_id": run_id, "set": set_, "clutter": clutter, "index": run_id.split(":")[1], "f0_method": method,
            "f0_hz": str(f0), "fn_sat_true_hz": str(truth), key: str(sci05), key7: str(sci07)}


def test_measures_counts_high_starts_and_passes():
    rows = [_row("isis:1:on", f0=1.5e6, sci05=0.5, sci07=90e3), _row("isis:2:on", f0=1.1e6),
            _row("isis:3:on", sci05=float("nan"), sci07=float("nan"))]
    m = sf.measures(rows)
    assert m["runs"] == 3 and m["high_108"] == 2 and m["high_12"] == 1
    assert m["sci05_pass"] == 1 and m["sci07_pass"] == 1
    assert math.isclose(m["sci05_median"], 0.3)


def test_moved_counts_runs_that_cross_the_limit():
    off = {r["run_id"]: r for r in [_row("isis:1:on", sci05=0.5), _row("isis:2:on", sci05=0.1)]}
    on = {r["run_id"]: r for r in [_row("isis:1:on", sci05=0.1), _row("isis:2:on", sci05=0.2)]}
    m = sf.moved(off, on, ["isis:1:on", "isis:2:on"])
    assert (m["better"], m["worse"], m["fail_to_pass"], m["pass_to_fail"]) == (1, 1, 1, 1)


def test_the_development_runs_are_left_out_of_the_held_out_group():
    rows = [_row("isis:1:on"), _row("isis:2:on", f0=1.3e6), _row("isis:3:on")]
    groups = sf.groups({r["run_id"]: r for r in rows}, looked_at={1})
    assert groups["isis1, development"] == ["isis:1:on", "isis:2:on"]  # 2 for its start above 1.1
    assert groups["isis1, held out"] == ["isis:3:on"]
    assert groups["isis1, all"] == ["isis:1:on", "isis:2:on", "isis:3:on"]


def test_clutter_off_rows_are_compared_exactly_but_for_run_time():
    a = {"isis:1:off": {**_row("isis:1:off", clutter="off"), "run_s": "1.0"}}
    b = {"isis:1:off": {**_row("isis:1:off", clutter="off"), "run_s": "2.0"}}
    assert sf.same_rows(a, b, ["isis:1:off"]) == (1, 1)
    b["isis:1:off"]["sci05_span"] = "0.2"
    assert sf.same_rows(a, b, ["isis:1:off"]) == (0, 1)
