"""The Franklin and MacLean (1969) comparison study (WP8, V3)."""

from __future__ import annotations

import json

from tss.studies.franklin_maclean_check import run


def test_the_study_reads_the_paper_points_and_flags_what_differs(tmp_path):
    result = run(tmp_path, config={}, manifest=None)
    rows = json.loads((tmp_path / "franklin_maclean_check.json").read_text(encoding="utf-8"))["rows"]
    by_item = {r["item"]: r for r in rows}
    # The model is a power law through the two end points, so they agree exactly.
    assert abs(by_item["end point, 0.6 MHz"]["difference_db"]) < 1e-9
    assert abs(by_item["end point, 12 MHz"]["difference_db"]) < 1e-9     # round-off only
    # Table I's 45 dB over kTB at 290 K and 2 MHz is 3.4 dB above the model.
    assert abs(by_item["Table I, 2 MHz"]["difference_db"] + 3.44) < 0.05
    assert by_item["Table I, 2 MHz"]["outcome"] == "differs"
    # Below 0.6 MHz the power law keeps rising: 1.6 dB over the paper's 3e7 K at 0.33 MHz, 8.4 dB at 0.1 MHz.
    assert by_item["extrapolation, 0.33 MHz"]["outcome"] == "reproduced"
    assert by_item["extrapolation, 0.1 MHz"]["outcome"] == "differs"
    assert result.metrics["reproduced"] == 3
    assert result.metrics["independent_reproduced"] == 1
