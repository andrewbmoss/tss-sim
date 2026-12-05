"""The start check's threshold study (WP6): its pieces and a whole run on a small fixture.

The study measures, on the pinned campaign outputs, the gap between a refused or
kept starting value and the lowest traced O sample, in steps of the sweep.  These
tests build a campaign folder of a few runs with a fixed step, so every gap and
error is known exactly, and check the window, the split sample, the sweep and the
offset table against it.  No chain is run and nothing touches the network.
"""

from __future__ import annotations

import csv
import json
import math

import numpy as np
import pytest

from tss.studies import STUDIES
from tss.studies import wp6_f0_threshold as wt
from tss.studies.wp6_campaign import _write_gz

STEP_HZ = 100.0e3
TRUTH_HZ = 3.0e6


def test_the_study_is_registered_for_wp6():
    assert "wp6_f0_threshold" in STUDIES


# -- the pieces ------------------------------------------------------------------------


def test_classify_splits_good_gross_and_late_by_the_tolerance():
    assert wt.classify(0.0, 2.0) == "good"
    assert wt.classify(-2.0, 2.0) == "good"
    assert wt.classify(-2.1, 2.0) == "gross"
    assert wt.classify(2.1, 2.0) == "late"
    assert wt.classify(float("nan"), 2.0) == "unknown"


def _row(gap: float, err: float, set_: str = "isis1", method: str = "resonance") -> dict:
    return {"run_id": f"{set_}:{gap}:{err}", "set": set_, "f0_method": method, "gap_steps": gap, "error_steps": err}


def test_only_resonance_and_trace_starts_below_the_lowest_sample_are_checked():
    rows = wt.checked_runs([_row(3.0, 0.0), _row(3.0, 0.0, method="pair"), _row(-0.5, 0.0),
                            _row(5.0, 0.0, method="trace_start")], 2.0)
    assert [r["gap_steps"] for r in rows] == [3.0, 5.0]
    assert all(r["class"] == "good" for r in rows)


def test_the_window_runs_from_the_largest_good_gap_to_the_smallest_gross_gap():
    rows = wt.checked_runs([_row(2.0, 0.0), _row(9.0, 1.0), _row(18.0, -17.0), _row(20.0, -19.0), _row(1.0, 5.0)], 2.0)
    w = wt.window(rows)
    assert (w["n_good"], w["n_gross"], w["n_late"]) == (2, 2, 1)
    assert w["largest_good_gap"] == 9.0 and w["smallest_gross_gap"] == 18.0
    assert w["gross_gaps"] == [18.0, 20.0] and w["separates"]
    assert wt.choose_threshold(w, 1.0) == pytest.approx(13.5)


def test_with_no_gross_start_the_threshold_is_the_largest_good_gap_plus_the_margin():
    w = wt.window(wt.checked_runs([_row(2.0, 0.0), _row(5.0, 0.0)], 2.0))
    assert not w["separates"] and math.isnan(w["smallest_gross_gap"])
    assert wt.choose_threshold(w, 1.0) == pytest.approx(6.0)


def test_the_outcome_counts_good_refused_and_gross_missed():
    rows = wt.checked_runs([_row(2.0, 0.0), _row(9.0, 0.0), _row(18.0, -17.0), _row(20.0, -19.0)], 2.0)
    assert wt.outcome(rows, 12.0) == {"good_refused": 0, "gross_caught": 2, "gross_missed": 0, "n_good": 2, "n_gross": 2}
    assert wt.outcome(rows, 8.0)["good_refused"] == 1
    assert wt.outcome(rows, 19.0)["gross_missed"] == 1


def test_the_median_bounds_let_the_unknown_values_be_anything():
    lo, hi = wt.median_bounds(np.array([1.0, 2.0, 3.0, 4.0]), 1)
    assert (lo, hi) == (2.0, 3.0)
    assert wt.median_bounds(np.array([1.0, 2.0, 3.0]), 0) == (2.0, 2.0)
    assert all(math.isnan(x) for x in wt.median_bounds(np.array([]), 0))


def test_assembled_scores_swap_only_the_named_runs():
    base = {"a": {"v": 1}, "b": {"v": 2}}
    other = {"a": {"v": 10}, "b": {"v": 20}}
    out = wt.assembled_scores(base, other, {"b", "missing"})
    assert out == {"a": {"v": 1}, "b": {"v": 20}}


def test_the_lowest_o_sample_skips_untraced_samples(monkeypatch):
    monkeypatch.setattr(wt, "step_halfwidths", lambda f: np.full(np.shape(f), 0.5 * STEP_HZ))
    f_lo, step, r_lo = wt.lowest_o_sample(np.array([3.2e6, 3.0e6, 3.1e6]), np.array([300e3, np.nan, 250e3]))
    assert (f_lo, step, r_lo) == (3.1e6, STEP_HZ, 250e3)
    assert all(math.isnan(x) for x in wt.lowest_o_sample(np.array([3.0e6]), np.array([np.nan])))


def test_the_offset_table_scores_each_offset_on_the_fallback_runs():
    fallback = [{"lo_above_truth_steps": x, "r_lo_m": 300e3} for x in (0.5, 0.7, 0.9, 1.1)]
    rows = {r["offset_steps"]: r for r in wt.offset_table(fallback, [0.0, 0.8])}
    assert rows[0.0]["within_half_step"] == pytest.approx(0.25)
    assert rows[0.8]["within_half_step"] == pytest.approx(1.0)
    assert rows[0.8]["median_steps"] == pytest.approx(0.0)
    near = wt.near_range_rule([{"lo_above_truth_steps": 0.1, "r_lo_m": 120e3}, {"lo_above_truth_steps": 0.8, "r_lo_m": 300e3}],
                              0.8, 150e3)
    assert near["n_no_offset"] == 1 and near["within_half_step"] == pytest.approx(1.0)


# -- a whole run on a small campaign folder ---------------------------------------------

# (run id, set, clutter, method, source, gap in steps, prior less truth in steps)
_RUNS = [
    ("chapman:a:1:off", "chapman", "off", "resonance", "resonance", 1.0, 0.0),
    ("chapman:a:2:off", "chapman", "off", "trace_start", "trace_start", 3.0, 0.5),
    ("chapman:a:3:on", "chapman", "on", "resonance", "resonance", 5.0, -1.0),
    ("chapman:high_night:4:off", "chapman", "off", "resonance", "lowest_trace", -0.5, 0.4),
    ("isis1:1:2:off", "isis1", "off", "resonance", "resonance", 2.0, 0.0),
    ("isis1:3:4:on", "isis1", "on", "trace_start", "trace_start", 9.0, 1.0),
    ("isis1:5:6:off", "isis1", "off", "resonance", "resonance", 18.0, -17.0),
    ("isis1:7:8:on", "isis1", "on", "trace_start", "trace_start", 20.0, -19.0),
    ("isis1:9:10:off", "isis1", "off", "resonance", "resonance", 1.0, 5.0),
    ("isis1:11:12:on", "isis1", "on", "pair", "lowest_trace", -1.0, 1.1),
]


def _campaign(folder, refused=()):
    """A campaign folder; the runs in ``refused`` start from the lowest sample less 0.65 step, as the check does."""
    folder.mkdir()
    header = ["run_id", "set", "clutter", "f0_method", "f0_source", "f0_prior_hz", "f0_hz", "fn_sat_true_hz",
              "sci05", "sci07_m", "error"]
    samples = []
    with (folder / "wp6_campaign_runs.csv").open("w", encoding="utf-8", newline="") as fh:
        wr = csv.writer(fh)
        wr.writerow(header)
        for i, (rid, set_, clutter, method, source, gap, err) in enumerate(_RUNS):
            prior = TRUTH_HZ + err * STEP_HZ
            f_lo = prior + gap * STEP_HZ
            if rid in refused:
                prior = f_lo - 0.65 * STEP_HZ
            wr.writerow([rid, set_, clutter, method, source, prior, f_lo, TRUTH_HZ, 0.01 * (i + 1), 1000.0 * (i + 1), ""])
            for k in range(3):
                samples.append([rid, k, f_lo + k * STEP_HZ, 400e3 + 10e3 * k, 400e3 + 10e3 * k])
    _write_gz(folder / "wp6_campaign_samples.csv.gz", ["run_id", "k", "freq_hz", "truth_range_m", "track_range_m"], samples)
    return folder


def test_a_whole_run_finds_the_window_and_the_split_sample(tmp_path, monkeypatch):
    monkeypatch.setattr(wt, "step_halfwidths", lambda f: np.full(np.shape(f), 0.5 * STEP_HZ))
    folder = _campaign(tmp_path / "campaign")
    scored = _campaign(tmp_path / "scored", refused=("isis1:5:6:off", "isis1:7:8:on"))
    out = tmp_path / "out"
    out.mkdir()
    cfg = {"wp6_f0_threshold": {"input": str(folder), "check_input": str(folder), "scored_input": str(scored)}}
    res = wt.run(out, config=cfg, manifest=None)

    m = res.metrics
    assert m["largest_good_gap"] == pytest.approx(9.0)
    assert m["gross_gaps"] == pytest.approx([18.0, 20.0])
    assert m["threshold_in_window"] and m["split_sample_12_ok"] and m["verdict_threshold_stands"]
    assert not m["same_as_tv"]
    assert m["fallback_offset_median"] == pytest.approx(0.0)  # lo above truth: -0.1 and +0.1

    full = json.loads((out / "wp6_f0_threshold.json").read_text(encoding="utf-8"))
    # Chapman has no gross start: fitted on it alone the threshold is 5 + 1 = 6, which refuses the good ISIS start at 9.
    c2i = full["split_sample"]["chapman->isis1"]
    assert c2i["chosen"] == pytest.approx(6.0) and c2i["test_chosen"]["good_refused"] == 1
    assert full["split_sample"]["isis1->chapman"]["chosen"] == pytest.approx(13.5)
    assert full["refused_at_12_in_scored"] == ["isis1:5:6:off", "isis1:7:8:on"]
    sweep = {s["threshold_steps"]: s for s in full["sweep"]}
    assert sweep[8.0]["good_refused"] == 1 and sweep[8.0]["no_output_runs"] == ["isis1:3:4:on"]
    assert sweep[12.0]["good_refused"] == 0 and sweep[12.0]["gross_caught"] == 2
    assert full["regression"]["error_with_offset_steps"] == pytest.approx(-0.1 - 0.65)
    assert (out / "wp6_f0_threshold_sweep.csv").exists() and (out / "wp6_f0_threshold_gaps.csv").exists()
    assert "inside the window" in res.summary
