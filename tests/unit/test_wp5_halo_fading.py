"""WP5 P4 step B1: the study ``wp5_halo_fading``, the rough patch and the halo with fading.

The layout is the plan's (``Plans/WP5_P4_plan.md`` step B1 and decision D4).  These tests run single small jobs and
small tables; the study itself takes hours.
"""

from __future__ import annotations

import math
from pathlib import Path

import numpy as np
import pytest

from tss.studies import STUDIES
from tss.studies import wp5_halo_fading as H
from tss.studies import wp5_route_one as W


def test_the_study_is_registered():
    assert STUDIES["wp5_halo_fading"].status == "implemented"


def test_the_default_layout_is_the_planned_one():
    s = H.settings({})
    work = H.jobs(s)
    assert s.seeds == 100 and s.rough_seeds == 50 and s.calibration_seeds == 50
    assert s.cases == ("none", "K10", "K3", "K0", "K10f", "K3f", "K0f")
    assert s.tau_c_s == (None, 0.1, 0.5, 1.0) and s.levels == (10.0, "link") and s.halo_ratios == (2.0,)
    assert s.halo_tau_c_s == (None, 0.5)
    # One L1 run per case, ratio and seed; the fading times and levels are taken from it.
    assert len(work) == 100 + 6 * 50
    assert len({j.job_id for j in work}) == len(work)
    assert {j.block for j in work} == {"halo"} and all(j.scene_id == W.HALO_SCENE for j in work)
    assert sum(j.halo_ratio is None for j in work) == 100  # only "none" has no halo length


def test_the_fading_times_of_a_job_are_those_of_a_facet_that_is_there():
    s = H.settings({})
    assert H.fading_times(s, "K3") == (None, 0.5)
    assert H.fading_times(s, "none") == (None, 0.1, 0.5, 1.0)
    assert H.fading_times(s, "K0") == (None,) and H.fading_times(s, "K0f") == (None,)


def test_the_cases_are_the_m3_halos_and_the_ones_that_follow_the_pass():
    assert H.CASES["K3"] == (3.0, False) and H.CASES["K3f"] == (3.0, True)
    assert H.CASES["K0f"] == (0.0, True) and H.CASES["none"] == (None, False)


def test_unknown_keys_and_cases_are_refused():
    with pytest.raises(ValueError, match="unknown wp5_halo_fading keys"):
        H.settings({"wp5_halo_fading": {"bogus": 1}})
    with pytest.raises(ValueError, match="unknown cases"):
        H.settings({"wp5_halo_fading": {"cases": ["K7"]}})


def test_the_default_wp5_route_one_layout_is_untouched():
    """P4 changes nothing that moves the M3 set: the study's own layout is the approved one."""
    work = W.jobs(W.Settings())
    assert len(work) == 117 + 3600 + 900 + 600 + 300
    assert W.ROW_FIELDS[-1] == "flags" and "rough_far_fraction" not in W.ROW_FIELDS


def _row(case, tau, level, seed, far, edge, formed=True, err=0.0, estimator="joint_fading"):
    return {"halo": case, "tau_c_s": tau, "level_db": level, "seed": seed, "facet_echo": True, "formed": formed,
            "estimator": estimator, "rough_far_fraction": far, "rough_edge_fraction": edge, "err_mps": err,
            "halo_ratio": math.nan if case == "none" else 2.0}


def _rows():
    rng = np.random.default_rng(1)
    rows = []
    for seed in range(100):
        rows.append(_row("none", 0.5, 10.0, seed, abs(rng.normal(0.02, 0.01)), abs(rng.normal(0.02, 0.01))))
        rows.append(_row("K3", math.nan, 10.0, seed, abs(rng.normal(0.25, 0.05)), abs(rng.normal(0.2, 0.05)),
                         err=50.0))
    return rows


def test_thresholds_are_set_on_the_calibration_seeds_of_true_reflectors_only():
    rows = _rows()
    rule = H.calibrate(rows, calibration_seeds=50, false_flag_share=0.05)
    clean = [r for r in rows if r["halo"] == "none" and r["seed"] < 50]
    far = np.array([r["rough_far_fraction"] for r in clean])
    assert rule.far_max == pytest.approx(float(np.quantile(far, 1 - 0.05 / 2)))
    assert 0.0 < rule.edge_max < 0.1
    # Changing the held-out seeds, or the rough cases, does not move them.
    moved = [{**r, "rough_far_fraction": 9.0} if r["seed"] >= 50 or r["halo"] != "none" else r for r in rows]
    assert H.calibrate(moved, calibration_seeds=50, false_flag_share=0.05) == rule


def test_the_table_reports_the_held_out_seeds_beside_the_calibration_ones():
    rows = _rows()
    rule = H.calibrate(rows, calibration_seeds=50, false_flag_share=0.05)
    table = H.flag_table(rows, rule, calibration_seeds=50)
    by = {(t["halo"], t["set"]): t for t in table}
    assert by[("none", "calibration")]["formed"] == 50 and by[("none", "held_out")]["formed"] == 50
    assert ("K3", "calibration") not in by  # every halo case is held out
    assert by[("none", "held_out")]["flag_share"] < 0.15  # a false-flag rate of about 5 % either side
    assert by[("K3", "held_out")]["flag_share"] > 0.95
    assert by[("K3", "held_out")]["median_abs_err_unflagged_mps"] != by[("K3", "held_out")]["median_abs_err_unflagged_mps"] \
        or by[("K3", "held_out")]["n_unflagged"] <= 5


def test_a_group_with_no_formed_drift_reports_nothing_to_flag():
    rows = [_row("K3", 0.5, "link", n, math.nan, math.nan, formed=False) for n in range(10)]
    table = H.flag_table(rows, H.RoughPatchRule(0.1, 0.1), calibration_seeds=5)
    assert all(t["formed"] == 0 and math.isnan(t["flag_share"]) for t in table)


def test_only_the_facet_echo_of_one_estimator_counts():
    rows = _rows() + [_row("none", 0.5, 10.0, n, 5.0, 5.0, estimator="pinned") for n in range(100)]
    rule = H.calibrate(rows, calibration_seeds=50, false_flag_share=0.05)
    assert rule.far_max < 1.0


@pytest.mark.slow
def test_a_halo_job_carries_its_case_fading_levels_and_the_measures():
    """One tiny job through the chain: a K = 3 halo of 20 points, two levels, two fading times."""
    s = H.settings({"wp5_halo_fading": {"seeds": 1, "tau_c_s": [None, 0.5], "levels": [10.0],
                                        "estimators": ["pinned", "joint"], "halo_points": 20}})
    ws = H._w_settings(s)
    cache = {f"straight:{W.HALO_SCENE}": W.prepare(f"straight:{W.HALO_SCENE}", ws)}
    job = [j for j in H.jobs(s) if j.halo == "K3f"][0]
    rows = H.run_job(job, s, cache)
    assert {r["halo"] for r in rows} == {"K3f"} and {r["block"] for r in rows} == {"halo"}
    assert {r["tau_c_s"] for r in rows if not math.isnan(r["tau_c_s"])} == {0.5}
    assert any(math.isnan(r["tau_c_s"]) for r in rows)
    assert all("rough_far_fraction" in r and "rough_edge_fraction" in r for r in rows)
    assert set(rows[0]) == set(H.ROW_FIELDS)
    again = H.run_job(job, s, cache)
    assert [r["drift_mps"] for r in rows if r["formed"]] == [r["drift_mps"] for r in again if r["formed"]]


@pytest.mark.slow
def test_a_slice_of_the_m3_set_is_unchanged():
    """One Monte Carlo job of the M3 settings, run again, gives the reference rows (the study's seed, the job's own noise).

    The reference is that job's slice of the study made again on the keyed fading stream (A-H01), step
    ``lam_route_one_halo_slice`` of ``scripts/pin_rebaseline.py``.  ``wp5_route_one_follow`` is the cited M3 set and was
    drawn before the stream was keyed, so it matches this job in distribution only."""
    import csv
    import gzip

    path = Path(__file__).resolve().parents[2] / "data" / "reference" / "wp5_rebaseline_lam_route_one_halo_slice" / "wp5_route_one_echoes.csv.gz"
    scene = "A_free_5MHz_500km_x0_v25"
    job = W.Job("monte_carlo", scene, 0, tau_c_s=0.5)
    s = W.Settings(levels=(10.0, "link"))
    got = W.run_job(job, s, {f"straight:{scene}": W.prepare(f"straight:{scene}", s)})
    with gzip.open(path, "rt", newline="", encoding="utf-8") as fh:
        ref = [r for r in csv.DictReader(fh) if r["block"] == "monte_carlo" and r["scene_id"] == scene
               and r["seed"] == "0" and r["tau_c_s"] == "0.5" and r["level_db"] in ("10.0", "link")]
    assert len(got) == len(ref) > 0
    assert all("rough_far_fraction" not in r for r in got)
    for a, b in zip(sorted(got, key=lambda r: (str(r["level_db"]), r["estimator"], r["echo_id"])),
                    sorted(ref, key=lambda r: (r["level_db"], r["estimator"], r["echo_id"])), strict=True):
        for name in ("drift_mps", "peak_contrast", "far_power_over_noise", "snr_db"):
            x, y = float(a[name]), float(b[name])
            assert (math.isnan(x) and math.isnan(y)) or x == pytest.approx(y, rel=1e-6, abs=1e-9)


def _reference_rows():
    import csv
    import gzip

    path = Path(__file__).resolve().parents[2] / "data" / "reference" / "wp5_halo_fading" / "wp5_halo_fading_echoes.csv.gz"
    with gzip.open(path, "rt", newline="", encoding="utf-8") as fh:
        rows = list(csv.DictReader(fh))
    for r in rows:
        r["seed"] = int(r["seed"])
        r["facet_echo"] = r["facet_echo"] == "True"
        r["formed"] = r["formed"] == "True"
        for name in ("tau_c_s", "halo_ratio", "err_mps", "rough_far_fraction", "rough_edge_fraction"):
            r[name] = float(r[name])
    return rows


def test_the_reference_run_gives_the_published_thresholds_and_the_flag_table():
    """The thresholds of ``drift.ROUGH_PATCH_RULE`` are the reference run's calibration; its table is reproduced."""
    import csv

    from tss.l3_signal.drift import ROUGH_PATCH_RULE

    rows = _reference_rows()
    rule = H.calibrate(rows, calibration_seeds=50, false_flag_share=0.05)
    assert rule.far_max == pytest.approx(ROUGH_PATCH_RULE.far_max, abs=5e-5)
    assert rule.edge_max == pytest.approx(ROUGH_PATCH_RULE.edge_max, abs=5e-5)
    table = H.flag_table(rows, ROUGH_PATCH_RULE, calibration_seeds=50)
    ref = Path(__file__).resolve().parents[2] / "data" / "reference" / "wp5_halo_fading" / "flag_table.csv"
    with open(ref, newline="", encoding="utf-8") as fh:
        want = list(csv.DictReader(fh))
    assert len(table) == len(want) > 20
    for a, b in zip(table, want, strict=True):
        assert (a["halo"], a["set"], a["formed"], a["flagged"]) == (b["halo"], b["set"], int(b["formed"]), int(b["flagged"]))
