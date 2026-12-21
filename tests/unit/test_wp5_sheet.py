"""WP5 P4 step B3: the study ``wp5_sheet``, the field-aligned branch at signal level.

The layout is the plan's (``Plans/WP5_P4_plan.md`` step B3, decisions D2 and D3).  These tests run single small jobs;
the study itself takes hours.
"""

from __future__ import annotations

import math

import pytest

from tss.l3_signal.novel.sheet_branch import phi_error_mps
from tss.studies import STUDIES
from tss.studies import wp5_sheet as S


def test_the_study_is_registered():
    assert STUDIES["wp5_sheet"].status == "implemented"


def test_the_default_layout_is_the_planned_one():
    s = S.settings({})
    work = S.jobs(s)
    count = {b: sum(j.block == b for j in work) for b in S.BLOCKS}
    # TV grid (dip 0, 10, 30; 6 headings; 5 rotations) plus the sweep of phi to 50 degrees and headings to 10.
    assert count["grid"] == 3 * 7 * 7
    assert count["false_accept"] == 12 + 3 * s.halo_draws
    assert count["robust"] == len(s.robust_scenes) * s.seeds
    assert count["plasma"] == 2
    assert len({j.job_id for j in work}) == len(work)


def test_unknown_keys_are_refused():
    with pytest.raises(ValueError, match="unknown wp5_sheet keys"):
        S.settings({"wp5_sheet": {"bogus": 1}})


def test_every_sheet_scene_builds_a_setup_the_tier_can_run():
    from tss.registry import build
    from tss.studies import wp5_route_one as W

    for dip, heading, phi in ((0.0, 0.0, 0.0), (30.0, 90.0, 50.0)):
        setup = W.scene_setup(S.sheet_scene(dip, heading, phi))
        tier = build("l1", "facet", facets=[setup.facet], **setup.l1_kwargs)
        assert tier.facets and setup.t_s.size > 20


def test_the_headline_exit_is_computed_from_the_closed_form():
    table = S.window_table(S.settings({}))
    row = [t for t in table if t["dip_deg"] == 10.0 and t["limit"] == "goal"][0]
    assert row["phi_max_meridian_deg"] == pytest.approx(15.8, abs=0.3)
    assert row["window_deg"][50.0] < row["window_deg"][10.0] < 90.0 or row["window_deg"][10.0] == math.inf
    # An arrival angle off the meridian: the accuracy needed falls with heading.
    assert row["aoa_deg"][5.0] > row["aoa_deg"][15.0]


@pytest.mark.slow
def test_a_grid_job_reads_the_sheet_as_the_forward_model_and_the_closed_form_say():
    s = S.settings({})
    job = S.SJob("grid", "d10_h0_p5", 0)
    rows = S.run_job(job, s, {})
    by = {r["treatment"]: r for r in rows}
    assert by["given"]["accepted"] and abs(by["given"]["err_mps"]) < 0.5
    assert by["assume"]["accepted"]
    assert abs(by["assume"]["err_mps"] - by["assume"]["predicted_err_mps"]) < 0.6
    assert by["assume"]["predicted_err_mps"] == pytest.approx(phi_error_mps(10.0, 0.0, 5.0))


@pytest.mark.slow
def test_a_false_accept_job_counts_the_sheet_branch_acceptances_of_an_extended_plate():
    s = S.settings({"wp5_sheet": {"levels": ["none"]}})
    job = S.SJob("false_accept", "plate:C_free_5MHz_500km_t0_v25", 0)
    rows = S.run_job(job, s, {})
    assert {r["dip_deg"] for r in rows} == {0.0, 10.0, 30.0}
    assert not any(r["accepted"] for r in rows if r["heading_deg"] <= 45.0)


@pytest.mark.slow
def test_a_robust_job_carries_level_fading_and_the_field_model_error():
    s = S.settings({"wp5_sheet": {"robust_levels": ["link"], "fading": [None], "igrf_heading_err_deg": [1.0],
                                  "igrf_dip_err_deg": [1.0]}})
    job = S.SJob("robust", "d10_h0_p5", 0)
    rows = S.run_job(job, s, {})
    assert {"given", "assume", "igrf"} <= {r["treatment"] for r in rows}
    assert all(r["level_db"] == "link" for r in rows)
    igrf = [r for r in rows if r["treatment"] == "igrf"]
    assert {(r["igrf_heading_err_deg"], r["igrf_dip_err_deg"]) for r in igrf} == {(1.0, 0.0), (0.0, 1.0)}


def test_the_sheet_study_uses_the_platform_orbit_and_the_shared_earth_radius():
    from tss.constants import R_EARTH_M
    from tss.l1_propagation import sheet_echo as se
    from tss.platform import orbits

    assert se.EARTH_RADIUS_M == R_EARTH_M
    # the 500 km circular orbit's period is the platform's, 5,677 s to the second
    a = orbits.RE + 500.0e3
    assert 2.0 * math.pi * math.sqrt(a**3 / orbits.MU) == pytest.approx(5676.9, abs=0.5)
