"""Layer: tests
WP: WP6
Claims: C2
Status: implemented
Requirements: SCI-05, SCI-07

The F4 Stage B study: the scoring of a tracked trace against TOPIST's, the exit lines, and the rows (every F4 switch off
in the as-built row, each switch alone in its own).
"""

from __future__ import annotations

import numpy as np

from tss.studies import wp6_f4_stage_b as st

FREQ_HZ = np.linspace(0.5e6, 6.0e6, 56)


def _tracked(first: int, last: int, offset_m: float = 0.0) -> np.ndarray:
    tr = np.full((FREQ_HZ.size, 2), np.nan)
    tr[first : last + 1, 0] = 1.0e6 + offset_m
    return tr


def _topist(first: int, last: int, range_km: float = 1000.0) -> tuple[np.ndarray, np.ndarray]:
    f = FREQ_HZ[first : last + 1] / 1e6
    return f, np.full(f.size, range_km)


def test_found_share_counts_topist_samples_with_a_tracked_o_within_a_cell():
    f_t, r_t = _topist(10, 29)                       # 20 samples
    tr = _tracked(20, 29)                            # the tracker has the upper 10
    s = st.score_traces(FREQ_HZ, tr, f_t, r_t)
    assert s["n_topist_o"] == 20 and s["n_tracked_o"] == 10
    assert s["found_o"] == 0.5
    far = st.score_traces(FREQ_HZ, _tracked(10, 29, offset_m=40.0e3), f_t, r_t)
    assert far["found_o"] == 0.0 and far["found_none"]       # 40 km is outside one 15 km cell


def test_above_top_is_the_share_of_tracked_samples_beyond_topists_highest():
    f_t, r_t = _topist(10, 29)
    s = st.score_traces(FREQ_HZ, _tracked(10, 39), f_t, r_t)   # 30 tracked, 10 above TOPIST's top line
    assert abs(s["above_top"] - 10 / 30) < 1e-12
    assert st.score_traces(FREQ_HZ, _tracked(10, 29), f_t, r_t)["above_top"] == 0.0


def test_the_start_line_compares_the_trackers_first_o_with_topists_first_o():
    f_t, r_t = _topist(20, 40)
    near = st.score_traces(FREQ_HZ, _tracked(20, 40), f_t, r_t)
    assert near["first_o_ratio"] == 1.0 and near["first_o_within_10pct"]
    early = st.score_traces(FREQ_HZ, _tracked(0, 40), f_t, r_t)          # starts at the first column, 0.5 MHz
    assert early["first_o_ratio"] < 0.9 and not early["first_o_within_10pct"]
    none = st.score_traces(FREQ_HZ, np.full((FREQ_HZ.size, 2), np.nan), f_t, r_t)
    assert not none["first_o_within_10pct"] and none["found_o"] == 0.0


def _row(found: float, above: float, start: bool, ratio: float, fn: bool = False) -> dict:
    return {"error": "", "found_o": found, "found_none": found == 0.0, "above_top": above, "first_o_within_10pct": start,
            "fof2_cusp_ratio": ratio, "f_n_within_10pct": fn}


def test_exit_lines_take_median_quartile_and_shares_and_say_which_are_met():
    rows = [_row(0.8, 0.1, True, 1.0), _row(0.6, 0.1, True, 1.1), _row(0.5, 0.2, True, 0.9), _row(0.3, 0.3, False, 1.4),
            _row(0.0, 0.5, False, float("nan"))]
    s = st.exit_lines(rows)
    L = s["lines"]
    assert L["found_median"]["value"] == 0.5 and L["found_median"]["met"]
    assert abs(L["found_q25"]["value"] - 0.3) < 1e-12 and L["found_q25"]["met"]
    assert L["above_top"]["value"] == 0.2 and L["above_top"]["met"]
    assert L["start"]["value"] == 0.6 and L["start"]["met"]
    assert s["n_with_fit"] == 4 and abs(L["fof2"]["value"] - 0.75) < 1e-12 and L["fof2"]["met"]     # 1.0, 1.1, 0.9 within 15 %
    assert s["n_found_none"] == 1 and s["n_lines_met"] == 5


def test_a_failed_pass_is_dropped_from_the_lines_and_counted():
    rows = [_row(0.4, 0.5, False, 2.0), {"error": "ValueError: x"}]
    s = st.exit_lines(rows)
    assert s["n_passes"] == 2 and s["n_failed"] == 1
    assert not s["lines"]["found_median"]["met"] and not s["lines"]["above_top"]["met"] and not s["lines"]["start"]["met"]


def test_the_rows_start_with_every_f4_switch_off_and_each_switch_alone():
    from tss.l3_signal.isis_tracking import ISIS_SETTINGS
    from tss.l3_signal.tracker import TrackerSettings

    assert st.ROWS["as_built"] == {}
    d = TrackerSettings()
    assert d.xo_order == "o_beyond" and d.streak_bridge is False and d.fn_prior == "trace_floor"
    assert ISIS_SETTINGS["trace_end"] is False                                   # the adapter keeps the cut off
    assert st.ROWS["xo_order"] == {"xo_order": "predicted"}
    assert st.ROWS["streak_bridge"] == {"streak_bridge": True}
    assert st.ROWS["moving_trace"] == {"fn_prior": "moving_trace"}
    assert st.ROWS["trace_end"] == {"trace_end": True, "trace_end_max_cut": 0.15}
    combo = st.ROWS["xo_bridge_moving"]
    assert combo == {"xo_order": "predicted", "streak_bridge": True, "fn_prior": "moving_trace"}
    assert st.ROWS["xo_bridge_moving_trace_end"] == {**combo, **st.TRACE_END}
    for row in st.ROWS.values():       # every setting is a field of the tracker
        assert set(row) <= set(TrackerSettings.__dataclass_fields__)


def test_the_study_is_registered():
    from tss.studies import STUDIES

    assert STUDIES["wp6_f4_stage_b"].status == "implemented"


def test_the_figure_is_registered_against_the_pin_and_found_shares_sort_down():
    from tss.figures import figures

    record = figures.FIGURES["wp6_f4_stage_b"]
    assert record.status == "implemented"
    assert record.inputs == (figures._F4_PASSES, figures._F4_JSON)
    rows = [{"row": "a", "error": "", "found_o": v} for v in ("0.2", "0.9", "0.5")] + [{"row": "b", "error": "", "found_o": "1.0"},
                                                                                       {"row": "a", "error": "x", "found_o": "0.99"}]
    assert figures.f4_found_by_pass(rows, "a") == [90.0, 50.0, 20.0]


def test_the_pinned_passes_give_the_pinned_scores_and_no_row_meets_a_line():
    import csv
    import json

    import pytest

    from tss.config import repo_root

    pin = repo_root() / "data" / "reference" / "wp6_f4_stage_b"
    if not (pin / "wp6_f4_passes.csv").exists():
        pytest.skip("data/reference/wp6_f4_stage_b is not pinned")
    with (pin / "wp6_f4_passes.csv").open(newline="", encoding="utf-8") as fh:
        raw = list(csv.DictReader(fh))
    scores = json.loads((pin / "wp6_f4_stage_b.json").read_text(encoding="utf-8"))["scores"]
    assert set(scores) == set(st.ROWS)
    for name, rec in scores.items():
        rows = [{"error": r["error"], "found_o": float(r["found_o"] or "nan"), "found_none": r["found_none"] == "True",
                 "above_top": float(r["above_top"] or "nan"), "first_o_within_10pct": r["first_o_within_10pct"] == "True",
                 "fof2_cusp_ratio": float(r["fof2_cusp_ratio"] or "nan"), "f_n_within_10pct": r["f_n_within_10pct"] == "True"}
                for r in raw if r["row"] == name]
        again = st.exit_lines(rows)
        for k, line in rec["lines"].items():
            assert abs(again["lines"][k]["value"] - line["value"]) < 1e-12, (name, k)
        assert rec["n_lines_met"] == 0            # F4 closes as a documented limit; a rerun that meets a line is news
