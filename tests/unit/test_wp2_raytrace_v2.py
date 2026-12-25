"""The V2 study and its pinned reference (WP2 P1).

The study needs MATLAB and PHaRLAP to trace new rays, but the pin carries the ray files, so these tests run it
from the pin with no MATLAB and compare against the checked-in numbers.
"""

from __future__ import annotations

import json
import math

import pytest

from tss.config import repo_root
from tss.studies import wp2_raytrace_v2 as study

PIN = repo_root() / "data" / "reference" / "wp2_raytrace_v2_rule"


def test_the_range_cell_is_one_km_from_3_mhz_up_and_scales_below():
    assert study.cell_km(5.0) == 1.0 and study.cell_km(3.0) == 1.0
    assert study.cell_km(0.33) == pytest.approx(9.09, abs=0.01)


def test_the_case_list_has_the_field_cases_and_one_no_field_control_per_profile():
    cases = study.case_list(["a", "b"], [(0.0, 500.0), (45.0, 900.0)])
    assert len(cases) == 2 * 2 + 2
    assert [c["field"] for c in cases[-2:]] == [False, False]
    assert all(c["platform_alt_km"] == 500.0 for c in cases[-2:])


@pytest.mark.skipif(not PIN.is_dir(), reason="the pinned V2 reference is not in this checkout")
def test_the_pin_says_what_the_summary_cites():
    data = json.loads((PIN / "wp2_raytrace_v2.json").read_text(encoding="utf-8"))
    by = {(r["case"], r["mode"]): r for r in data["summary"]}
    o, x, ctl = by[("all", "O")], by[("all", "X")], by[("nofield", "O")]
    assert o["n_flag_disagreements"] == 0 and x["n_flag_disagreements"] == 0
    assert ctl["median_absorption_ratio"] == pytest.approx(1.0, abs=0.01)          # no field: the two absorptions agree
    assert o["median_absorption_ratio"] > 1.3 and x["median_absorption_ratio"] > 2.0   # with the field PHaRLAP's is larger
    assert o["bulk_share_within_cell"] > 0.9 and x["bulk_share_within_cell"] > 0.9
    assert o["n_disagree"] == 0 and x["n_disagree"] == 0 and ctl["n_disagree"] == 0        # the single rule: a cell or an A1 step
    assert o["share_agree"] == 1.0 and o["share_within_cell"] < 1.0                           # the frequency step is what adds the rest
    assert math.isfinite(o["beyond_cell_max_equivalent_freq_shift_khz"])
    manifest = json.loads((PIN / "manifest.json").read_text(encoding="utf-8"))
    assert manifest["git"]["dirty"] is False                                       # run with --strict on a clean tree


def test_the_a1_step_follows_ins_02():
    assert study.step_khz(2.0) == pytest.approx(100.0)                   # 0.05 f below the cap
    assert study.step_khz(10.0) == 150.0                                  # the 150 kHz cap
    assert study.step_khz(2.0, goal=True) == pytest.approx(50.0)
    assert study.step_khz(10.0, goal=True) == 150.0                       # 0.025 f is 250 kHz, capped at 150 kHz
