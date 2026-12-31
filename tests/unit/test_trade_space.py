"""WP7 trade study (``tss.studies.trade_space``): the grid, its configuration files and the cell records."""

from __future__ import annotations

import csv
import json

import numpy as np
import pytest
import yaml

from tss.config import config_dir
from tss.l5_assessment import feasibility as fe
from tss.studies import STUDIES
from tss.studies import trade_space as ts


def _grid() -> dict:
    return ts.load_grid({})["grid"]


def test_the_study_is_registered_as_partial_and_names_wp7():
    s = STUDIES["trade_space"]
    assert s.status == "partial" and s.work_packages == ("WP7",) and s.claims == ("C2",)


def test_the_campaign_file_holds_the_approved_grid():
    g = _grid()
    assert g["altitudes_km"] == [500, 700, 900, 1400] and g["antenna_lengths_m"] == [5, 10, 20, 40]
    assert g["orbit_classes"] == ["O1", "O2"] and g["solar"] == ["min", "max"] and g["sweep"] == "A1"
    assert g["inclination_deg"] == {"O1": 80.0, "O2": 30.0}
    assert len(fe.grid_cells(g)) == 64 and len(fe.grid_slices(g)) == 14
    assert fe.count_runs(g)["total"] == 8760


def test_the_campaign_file_quotes_clutter_on_so_that_yaml_does_not_read_it_as_true():
    smoke = ts.load_grid({})["smoke"]
    assert smoke["clutter"] == ["on"]


def test_a_settings_override_is_laid_over_the_file_by_key():
    out = ts.load_grid({"trade_space": {"smoke": {"seeds": [7]}}})
    assert out["smoke"]["seeds"] == [7] and out["smoke"]["cells"] == ts.load_grid({})["smoke"]["cells"]


def test_the_32_configuration_files_are_those_the_grid_writes():
    files = ts.configuration_files(_grid())
    assert len(files) == 32
    for name, text in files.items():
        assert (config_dir() / "configurations" / name).read_text(encoding="utf-8") == text, name


def test_a_configuration_file_carries_the_orbit_class_inclination_and_antenna():
    conf = yaml.safe_load((config_dir() / "configurations" / "wp7_a1_700km_10m_o2.yaml").read_text(encoding="utf-8"))
    assert conf["orbit"] == {"altitude_m": 700000.0, "inclination_deg": 30, "eccentricity": 0.0}
    assert conf["antenna_length_m"] == 10.0 and conf["antenna_count"] == 1 and conf["name"] == "wp7_a1_700km_10m_o2"
    o1 = yaml.safe_load((config_dir() / "configurations" / "wp7_a1_900km_40m_o1.yaml").read_text(encoding="utf-8"))
    assert o1["orbit"]["inclination_deg"] == 80


def test_the_cell_of_a_configuration_file_and_of_an_older_one():
    new = ts.cell_from_configuration("wp7_a1_900km_20m_o1", {"orbit": {"altitude_m": 9e5}, "antenna_length_m": 20.0})
    assert (new.altitude_km, new.antenna_length_m, new.orbit_class) == (900, 20, "O1")
    old = ts.cell_from_configuration("wp7_a1_1400km_5m", {"orbit": {"altitude_m": 1.4e6}, "antenna_length_m": 5.0})
    assert (old.altitude_km, old.antenna_length_m, old.orbit_class) == (1400, 5, "none")


def _assessment(**kw):
    base = {r: {"verdict": "threshold", "achieved": 1.0, "margin": 0.5, "threshold": 2.0} for r in fe.GROUPS["A"]}
    base.update(kw)
    return base


def _runs(n, *, sci05="threshold", ins10="threshold", sci09="threshold"):
    return [{"assessment": _assessment(**{
        "SCI-05": {"verdict": sci05, "achieved": 0.1, "margin": 0.05, "threshold": 0.15},
        "INS-10": {"verdict": ins10, "achieved": 12.0, "margin": 2.0, "threshold": 10.0},
        "SCI-09": {"verdict": sci09, "achieved": 3e4, "margin": 2e4, "threshold": 5e4}})} for _ in range(n)]


BARS = {"bar_threshold": 0.95, "bar_goal": 0.99}
CELL = fe.CellSpec(900, 20, "O1", "min")


def test_every_requirement_of_the_subset_has_a_record_with_its_group_source_and_scope():
    recs = ts.requirement_records(_runs(4), CELL, **BARS)
    assert set(recs) == set(fe.SUBSET)
    assert recs["INS-08"]["scope"] == "out" and recs["SCI-23"]["scope"] == "out"
    assert recs["SCI-23"]["verdict"] == "not_evaluated"
    assert recs["INS-31"]["source"] == "carried" and recs["INS-31"]["verdict"] == "not_evaluated"
    assert "P2" in recs["INS-31"]["reason"]


def test_a_distribution_requirement_is_not_evaluated_without_coverage_and_carries_its_share():
    recs = ts.requirement_records(_runs(40), CELL, **BARS)
    r = recs["SCI-05"]
    assert r["verdict"] == "not_evaluated" and r["step2_verdict"] == "threshold"
    assert r["share_threshold"] == 1.0 and "P2" in r["reason"]
    assert recs["INS-10"]["verdict"] == "logged" and not recs["INS-10"]["scored"], "INS-10 is logged, not scored"


def test_with_the_coverage_supplied_the_lower_of_the_two_steps_is_the_verdict():
    recs = ts.requirement_records(_runs(1000), CELL, covered=(9500, 10000), **BARS)
    assert recs["SCI-05"]["verdict"] == "threshold"
    recs = ts.requirement_records(_runs(1000), CELL, covered=(9000, 10000), **BARS)
    assert recs["SCI-05"]["verdict"] == "fail"


def test_an_exact_requirement_takes_the_worst_run_and_a_logged_one_forms_no_verdict():
    runs = _runs(30)
    runs[0]["assessment"]["INS-10"]["verdict"] = "fail"
    runs[1]["assessment"]["SCI-09"]["verdict"] = "fail"
    recs = ts.requirement_records(runs, CELL, **BARS)
    assert recs["SCI-09"]["verdict"] == "fail" and recs["SCI-09"]["scene_dependent"]
    ins10 = recs["INS-10"]
    assert ins10["verdict"] == "logged" and ins10["scored"] is False and not ins10["marginal"]
    assert (ins10["n"], ins10["n_fail"], ins10["n_threshold"], ins10["n_goal"]) == (30, 1, 29, 0)
    assert ins10["share_threshold"] == pytest.approx(29 / 30) and ins10["achieved_median"] == 12.0


def test_the_logged_requirements_are_ins10_sci01_and_sci18_and_a_share_is_scored_for_sci05_and_sci07_only():
    assert set(ts.LOGGED_REQUIREMENTS) == {"INS-10", "SCI-01", "SCI-18"}
    assert set(ts.SHARE_REQUIREMENTS) == {"SCI-05", "SCI-07"} == set(ts.COVERAGE_REQUIREMENTS)
    recs = ts.requirement_records(_runs(40), CELL, covered=(9900, 10000), **BARS)
    assert {r for r, v in recs.items() if not v["scored"]} == {"INS-10", "SCI-01", "SCI-18"}


def test_a_failing_logged_requirement_does_not_fail_the_cell_and_is_listed_beside_the_label():
    runs = _runs(40, ins10="fail")
    recs = ts.requirement_records(runs, CELL, covered=(9900, 10000), **BARS)
    assert recs["INS-10"]["share_threshold"] == 0.0 and recs["INS-10"]["verdict"] == "logged"
    lab = fe.cell_label(recs)
    assert "INS-10" not in lab["failing"] and "INS-10" in lab["logged"]
    assert lab["n_in_scope"] == 27 - 2 - 1 - 3, "27, less the two of group E, SCI-23 in O1 and the three logged"


def test_a2_cells_have_values_for_five_requirements_only():
    recs = ts.requirement_records(_runs(4), fe.CellSpec(900, 20, "O1", "min", "A2"), **BARS)
    got = {r for r, v in recs.items() if v["scope"] == "in" and v["verdict"] != "not_evaluated"}
    assert got <= {"INS-02", "INS-03", "INS-07", "INS-14", "SCI-09"}
    assert "A2" in recs["SCI-05"]["reason"]


def test_a_smoke_cell_never_reads_as_closed_while_a_source_is_missing():
    recs = ts.requirement_records(_runs(4), CELL, **BARS)
    lab = fe.cell_label(recs)
    assert lab["label"].startswith("closes at threshold where evaluated")
    assert lab["n_evaluated"] < lab["n_in_scope"]


def test_the_reference_check_compares_runs_with_the_pinned_rows(tmp_path):
    ref = tmp_path / "wp6_budget"
    ref.mkdir()
    with (ref / "wp6_budget_runs.csv").open("w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=["configuration", "run_id", "sci05", "sci07_m", "ins10_db"])
        w.writeheader()
        w.writerow({"configuration": "c", "run_id": "r1", "sci05": "0.01", "sci07_m": "1000.0", "ins10_db": "20.0"})
    runs = [{"configuration": "c", "run_id": "r1", "sci05": 0.0101, "sci07_m": 1000.0, "ins10_db": 20.0},
            {"configuration": "c", "run_id": "r2", "sci05": 1.0, "sci07_m": 1.0, "ins10_db": 1.0},
            {"configuration": "c", "run_id": "r1x", "error": "boom"}]
    out = ts.reference_check(runs, ref)
    assert out["runs_compared"] == 1 and len(out["runs_not_found"]) == 2
    assert out["largest_relative_difference"]["sci05"] == pytest.approx(0.01)
    assert out["largest_relative_difference"]["sci07_m"] == 0.0
    assert ts.reference_check(runs, tmp_path / "none")["available"] is False


@pytest.mark.slow
def test_the_smoke_grid_runs_one_cell_and_stays_near_the_pinned_run(tmp_path):
    """A single control run through the study: files written, no failure, and the pinned row reproduced.

    The pinned ``wp6_budget`` run of this case is exact at its own commit (e28852d).  Since then the trace-end
    default of 22 December moved one control run by 1.5 per cent in SCI-05 and 5.4 per cent in SCI-07, so the bound
    here is 10 per cent: it catches a broken harness, and the summary states the difference.
    """
    from tss.studies import run_study

    out = tmp_path / "smoke"
    status = run_study("trade_space", out=out, overrides=[
        'trade_space.smoke.cells=["leo_500km_single"]', 'trade_space.smoke.profiles=["eq_evening_max"]',
        "trade_space.smoke.seeds=[1]"])
    assert status == 0
    data = json.loads((out / "trade_space.json").read_text(encoding="utf-8"))
    assert data["subset_sha256"] == fe.subset_hash() and data["run_arithmetic"]["total"] == 8760
    ref = data["reference_check"]
    assert ref["runs_compared"] == 1 and max(ref["largest_relative_difference"].values()) < 0.10
    cells = list(csv.DictReader((out / "trade_space_cells.csv").open(encoding="utf-8")))
    assert cells[0]["cell"] == "leo_500km_single" and cells[0]["runs_failed"] == "0"


# -- P2: IRI scenes, the tilt axis and the pilot block --------------------------------------------


def _scene_runs(verdicts, fn_hz, weights, sci07="threshold"):
    out = []
    for v, fn, w in zip(verdicts, fn_hz, weights, strict=True):
        out.append({"scene_weight": w, "scene_fn_sat_hz": fn, "assessment": _assessment(**{
            "SCI-05": {"verdict": v, "achieved": 0.1, "margin": 0.05, "threshold": 0.15},
            "SCI-07": {"verdict": sci07, "achieved": 1e3, "margin": 1e4, "threshold": 2e4}})})
    return out


def test_scene_shares_are_over_the_scenes_that_start_and_weighted():
    # three scenes below the band edge fail whatever they are (the retrieval does not start); they stay out of the share
    runs = _scene_runs(["fail"] * 3 + ["goal"] * 3 + ["fail"], [0.1e6] * 3 + [1e6] * 4, [0.05] * 3 + [0.3, 0.3, 0.3, 0.1])
    r = ts.requirement_records(runs, CELL, covered=(95, 100), **BARS)["SCI-05"]
    assert r["n_scenes"] == 7 and r["n_scenes_started"] == 4
    assert r["share_threshold"] == pytest.approx(0.9 / 1.0)
    assert r["coverage"] == pytest.approx(0.95)


def test_scene_runs_with_equal_weights_give_the_plain_share():
    runs = _scene_runs(["goal"] * 19 + ["fail"], [1e6] * 20, [0.05] * 20)
    r = ts.requirement_records(runs, CELL, covered=(99, 100), **BARS)["SCI-05"]
    assert r["share_threshold"] == pytest.approx(0.95) and r["n_effective"] == pytest.approx(20.0)


def test_runs_that_are_not_scenes_are_scored_as_before():
    r = ts.requirement_records(_runs(10), CELL, covered=(99, 100), **BARS)["SCI-05"]
    assert r["share_threshold"] == 1.0 and "n_effective" in r


def _levels(n=40, seed=3):
    g = np.random.default_rng(seed)
    lat10 = np.abs(g.normal(2000.0, 800.0, n))
    others = {f"bias_{t}_m": g.normal(0.0, 150.0, n) for t in ("lamina_law", "field_model", "leading_edge")}
    return {"alt_m": np.linspace(4e5, 8e5, n), "plasma_freq_hz": np.linspace(0.4e6, 4e6, n),
            "sigma_range_m": np.full(n, 100.0), "sigma_f0_m": np.full(n, 50.0), "ne": np.full(n, 1e10),
            "ne_sigma": np.full(n, 1e9),
            "alt_sigma_m": np.abs(g.normal(300.0, 50.0, n)), "height_error_m": g.normal(0.0, 400.0, n),
            "bias_lateral_gradient_m": lat10, **others}


def test_the_total_sigma_at_the_reference_tilt_is_the_budget_total():
    from tss.l4_retrieval import budget_tables as bt
    from tss.l4_retrieval.lateral_offset import DEFAULT_TILT_DEG

    lv = [_levels(40, 1), _levels(30, 2)]
    pts = ts.level_arrays(lv)
    rows = {r["tilt_deg"]: r for r in ts.tilt_axis(pts, (0.0, DEFAULT_TILT_DEG))}
    cell = bt.cell_row([{"sci05": 0.1, "sci07_m": 1e3}] * 2, lv, [None, None])
    assert rows[DEFAULT_TILT_DEG]["total_median_m"] == pytest.approx(cell["sigma_h_total_m"], rel=1e-9)
    assert rows[0.0]["total_median_m"] == pytest.approx(cell["sigma_h_total_no_lateral_m"], rel=1e-9)
    assert rows[0.0]["lateral_median_m"] == 0.0 and rows[0.0]["total_over_no_lateral"] == pytest.approx(1.0)


def test_the_lateral_term_is_proportional_to_the_tangent_of_the_tilt():
    import math

    pts = ts.level_arrays([_levels()])
    rows = {r["tilt_deg"]: r for r in ts.tilt_axis(pts, (1.0, 5.0, 10.0))}
    assert rows[5.0]["lateral_median_m"] / rows[10.0]["lateral_median_m"] == pytest.approx(
        math.tan(math.radians(5.0)) / math.tan(math.radians(10.0)))
    assert rows[1.0]["total_median_m"] < rows[5.0]["total_median_m"] < rows[10.0]["total_median_m"]


def test_the_coverage_by_the_total_sigma_does_not_fall_as_the_tilt_grows():
    pts = ts.level_arrays([_levels(400)])
    rows = ts.tilt_axis(pts, ts.TILTS_DEG)
    w = [r["within_1sigma"] for r in rows]
    assert all(b >= a - 1e-12 for a, b in zip(w, w[1:], strict=False)), "a larger sigma never holds fewer points"
    assert [r["tilt_deg"] for r in rows] == list(ts.TILTS_DEG)


def test_levels_file_header_and_gzip_round_trip(tmp_path):
    import gzip

    ts.write_gz_rows(tmp_path / "a.csv.gz", ["x", "y"], [[1, 2], [3, 4]])
    ts.write_gz_rows(tmp_path / "b.csv.gz", ["x", "y"], [[1, 2], [3, 4]])
    assert (tmp_path / "a.csv.gz").read_bytes() == (tmp_path / "b.csv.gz").read_bytes()
    assert gzip.open(tmp_path / "a.csv.gz", "rt").read().split() == ["x,y", "1,2", "3,4"]


def test_the_pilot_block_names_one_orbit_class_two_altitudes_and_two_antennas():
    blk = ts.load_grid({})
    assert blk["mode"] == "smoke", "the pilot is chosen by --set, so the default stays the smoke grid"
    cells = ts.pilot_cells(blk)
    assert [(c["altitude_km"], c["antenna_length_m"]) for c in cells] == [(500, 5), (500, 20), (900, 5), (900, 20)]
    assert {c["orbit_class"] for c in cells} == {"O1"} and {c["solar"] for c in cells} == {"min"}
    assert blk["pilot"]["n_draw"] == 20000 and blk["pilot"]["per_band"] == 20
    for c in cells:
        assert (config_dir() / "configurations" / f"{c['configuration']}.yaml").exists()


@pytest.mark.slow
def test_the_pilot_runs_scenes_through_the_chain_and_writes_the_levels_for_the_tilt_axis(tmp_path):
    """Two scenes of the analytic stand-in (no MATLAB) through the whole pilot path: files, weights and the levels file."""
    import gzip

    from tss.studies import run_study

    out = tmp_path / "pilot"
    status = run_study("trade_space", out=out, overrides=[
        'trade_space.mode="pilot"', 'trade_space.pilot.backend="analytic"', "trade_space.pilot.n_draw=300",
        "trade_space.pilot.per_band=1", "trade_space.pilot.altitudes_km=[900]", "trade_space.pilot.antenna_lengths_m=[20]",
        "trade_space.pilot.workers=2"])
    assert status == 0
    cells = list(csv.DictReader((out / "trade_space_cells.csv").open(encoding="utf-8")))
    assert len(cells) == 1 and cells[0]["scenes_failed"] == "0" and float(cells[0]["cpu_s_mean"]) > 0.0
    assert (out / "scene_sets" / "o1_900km_min.npz").exists()
    tilt = list(csv.DictReader((out / "trade_space_tilt.csv").open(encoding="utf-8")))
    assert [float(r["tilt_deg"]) for r in tilt] == list(ts.TILTS_DEG)
    head = gzip.open(out / "trade_space_levels.csv.gz", "rt").readline().strip().split(",")
    assert {"cell", "run_id", "alt_sigma_m", "bias_lateral_gradient_m", "height_error_m", "plasma_freq_hz"} <= set(head)
    runs = list(csv.DictReader((out / "trade_space_runs.csv").open(encoding="utf-8")))
    assert all(r["scene_weight"] for r in runs) and abs(sum(float(r["scene_weight"]) for r in runs) - 1.0) < 1e-9


def test_the_tilt_axis_reproduces_the_pinned_budget_totals_at_0_and_10_degrees():
    """On the pinned levels (p6d or the startdefaults rerun, both at 10 deg) the axis gives the table's ``sigma_h_total_no_lateral_m`` at 0 deg and ``sigma_h_total_m`` at 10."""
    import gzip

    import pandas as pd

    from tss.l4_retrieval import budget_tables as bt

    folder = bt.default_folder()
    if folder.name not in ("wp6_p6d_budget", "wp6_startdefaults_budget"):
        pytest.skip("the newest budget pin is not the 10 degree one")
    lv = pd.read_csv(gzip.open(folder / "wp6_budget_levels.csv.gz", "rt"))
    tab = pd.read_csv(folder / "wp6_budget_table.csv")
    for cfg in ("wp7_a1_900km_5m", "wp7_a1_1400km_20m"):
        g = lv[(lv["configuration"] == cfg) & lv["run_id"].str.endswith(":on")]
        levels = [{k: r[k].to_numpy(float) for k in r.columns if k not in ("configuration", "run_id")} for _, r in g.groupby("run_id")]
        rows = {r["tilt_deg"]: r for r in ts.tilt_axis(ts.level_arrays(levels), (0.0, 10.0))}
        pin = tab[(tab["configuration"] == cfg) & (tab["basis"] == "case") & (tab["cell"] == "all") & (tab["clutter"] == "on")].iloc[0]
        assert rows[0.0]["total_median_m"] == pytest.approx(pin["sigma_h_total_no_lateral_m"], rel=1e-9)
        assert rows[10.0]["total_median_m"] == pytest.approx(pin["sigma_h_total_m"], rel=1e-9)


def test_the_pilot_crosses_its_cells_with_sky_levels_only_when_asked():
    blk = ts.load_grid({"trade_space": {"pilot": {"sky_k": [None, 1.0e7, 4.0e7]}}})
    cells = ts.pilot_cells(blk)
    assert len(cells) == 12
    names = [c["cell"] for c in cells if c["altitude_km"] == 900 and c["antenna_length_m"] == 5]
    assert names == ["wp7_a1_900km_5m_o1", "wp7_a1_900km_5m_o1_sky1e07k", "wp7_a1_900km_5m_o1_sky4e07k"]
    assert {c["configuration"] for c in cells} == {c["configuration"] for c in ts.pilot_cells(ts.load_grid({}))}
    assert all(c["cell"] == c["configuration"] and c["sky_k"] is None for c in ts.pilot_cells(ts.load_grid({})))
    # the name is the one the feasibility module gives the slice cell
    sl = fe.CellSpec(900, 5, "O1", "min", sky_k=1.0e7).name
    assert sl.endswith("_sky1e07k")


def test_the_peak_step_is_off_in_the_pilot_unless_the_block_enables_it():
    blk = ts.load_grid({})
    assert not (blk["pilot"].get("peak") or {}).get("enabled", False)
    blk = ts.load_grid({"trade_space": {"pilot": {"peak": {"enabled": True}}}})
    assert blk["pilot"]["peak"]["enabled"] is True


def test_the_peak_columns_are_the_weighted_delivered_share_and_the_median_errors():
    rows = [{"scene_weight": 0.5, "peak_estimate_delivered": True, "nmf2_error_fractional": -0.1, "hmf2_error_m": 5e3},
            {"scene_weight": 0.25, "peak_estimate_delivered": False, "nmf2_error_fractional": float("nan"), "hmf2_error_m": float("nan")},
            {"scene_weight": 0.25, "peak_estimate_delivered": True, "nmf2_error_fractional": 0.3, "hmf2_error_m": -15e3}]
    out = ts._peak_columns(rows)
    assert out["sci01_delivered_share"] == pytest.approx(0.75)
    assert out["nmf2_error_median_abs_frac"] == pytest.approx(0.2)
    assert out["hmf2_error_median_abs_m"] == pytest.approx(10e3)


def test_a_smoke_run_may_keep_a_few_evenly_spaced_scenes_of_a_stored_set():
    assert ts._scene_indices(80, None) == list(range(80)) and ts._scene_indices(5, 10) == list(range(5))
    pick = ts._scene_indices(80, 10)
    assert len(pick) == 10 and pick[0] == 0 and pick[-1] == 79 and pick == sorted(set(pick))
