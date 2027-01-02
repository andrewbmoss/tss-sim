"""The stage list of ``scripts/wp7_p3_run.py``: which study, which folder, which settings."""

from __future__ import annotations

import importlib.util
import json
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[2]


@pytest.fixture(scope="module")
def run():
    spec = importlib.util.spec_from_file_location("wp7_p3_run", REPO / "scripts" / "wp7_p3_run.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _setting(cmd, key):
    return next(c.split("=", 1)[1] for c in cmd if c.startswith(key + "="))


def test_the_five_metre_checks_with_the_start_rule_have_new_folders(run):
    for stage, study in (("walls5_rule", "wp5_route_two_walls"), ("route5_rule", "wp5_route_two")):
        out, cmd = run.stage_command(stage, 18)
        assert cmd[:2] == ["study", study] and "--strict" in cmd
        assert out.endswith("_5m_rule") and out not in ("wp7_p3_c3_walls_900km", "wp7_p3_c3_route_two_900km")
        assert _setting(cmd, f"{study}.configuration") == '"wp7_a1_900km_5m"'


def test_the_default_start_rule_stages_set_no_tracker_option(run):
    """After 29 December 2026 the start rules are the defaults, so these stages differ from the earlier ones only in the folder."""
    out, cmd = run.stage_command("s40_defaults", 18)
    assert out == "wp7_p3_sweep_40m_startdefaults" and "--strict" in cmd
    assert not any("full.tracker" in c for c in cmd)
    assert json.loads(_setting(cmd, "trade_space.full.only")) == run.cells_40m()
    out, cmd = run.stage_command("route5_defaults", 18)
    assert out == "wp7_p3_c3_route_two_900km_5m_defaults" and cmd[:2] == ["study", "wp5_route_two"] and "--strict" in cmd
    assert _setting(cmd, "wp5_route_two.configuration") == '"wp7_a1_900km_5m"'
    assert json.loads(_setting(cmd, "wp5_route_two.seeds")) == run.ROUTE_SEEDS


def test_the_pinned_stages_keep_their_folders_and_settings(run):
    assert run.stage_command("walls", 18)[0] == "wp7_p3_c3_walls_900km"
    assert run.stage_command("route10", 18)[0] == "wp7_p3_c3_route_two_900km_10m"


def test_the_true_trace_walls_run_is_noise_free_and_reads_the_truth(run):
    out, cmd = run.stage_command("walls10_truth", 4)
    assert out == "wp7_p3_diag_walls_900km_10m_truth"
    assert _setting(cmd, "wp5_route_two_walls.noise") == "false"
    assert _setting(cmd, "wp5_route_two_walls.reading") == '"truth"'
    assert _setting(cmd, "wp5_route_two_walls.configuration") == '"wp7_a1_900km_10m"'
    assert _setting(cmd, "wp5_route_two_walls.seeds") == "40" and _setting(cmd, "wp5_route_two_walls.processes") == "4"


def test_the_whole_sweep_on_the_defaults_reads_the_stored_scene_sets_and_covers_every_cell(run):
    out, cmd = run.stage_command("sweep_defaults", 18)
    assert out == "wp7_p3_sweep_defaults" and out != run.stage_command("sweep", 18)[0] and "--strict" in cmd
    assert _setting(cmd, "trade_space.full.scene_dir") == '"data/reference/wp7_p3_sweep/scene_sets"'
    assert not any("full.only" in c or "full.tracker" in c for c in cmd)      # every cell, the defaults of the tracker


def test_the_true_trace_route_two_runs_are_noise_free_only_and_cover_each_antenna(run):
    seen = {}
    for stage in ("route5_truth", "route10_truth", "route20_truth", "route500_truth"):
        out, cmd = run.stage_command(stage, 18)
        assert out.startswith("wp7_p3_diag_route_two_") and out.endswith("_truth")
        assert _setting(cmd, "wp5_route_two.truth_trace") == "true"
        assert json.loads(_setting(cmd, "wp5_route_two.seeds")) == [1]        # one noisy seed: the study needs one
        seen[stage] = _setting(cmd, "wp5_route_two.configuration")
    assert seen["route500_truth"] == '"leo_500km_single"'
    assert seen["route10_truth"] == '"wp7_a1_900km_10m"'


def test_an_unknown_stage_is_refused(run):
    with pytest.raises(ValueError, match="unknown stage"):
        run.stage_command("walls99", 18)


def test_the_defaults_stages_cover_the_c3_checks_at_every_antenna(run):
    """The C3 numbers of WP7 are rerun with the defaults of 29 December 2026, one folder each, nothing pinned replaced."""
    pinned = {run.stage_command(s, 18)[0] for s in ("walls", "route", "walls10", "route10", "walls20", "route20")}
    for stage, study, folder, config in (
            ("walls5_defaults", "wp5_route_two_walls", "wp7_p3_c3_walls_900km_5m_defaults", "wp7_a1_900km_5m"),
            ("walls10_defaults", "wp5_route_two_walls", "wp7_p3_c3_walls_900km_10m_defaults", "wp7_a1_900km_10m"),
            ("walls20_defaults", "wp5_route_two_walls", "wp7_p3_c3_walls_900km_20m_defaults", "wp7_a1_900km_20m"),
            ("route10_defaults", "wp5_route_two", "wp7_p3_c3_route_two_900km_10m_defaults", "wp7_a1_900km_10m"),
            ("route20_defaults", "wp5_route_two", "wp7_p3_c3_route_two_900km_20m_defaults", "wp7_a1_900km_20m")):
        out, cmd = run.stage_command(stage, 18)
        assert out == folder and out not in pinned and cmd[:2] == ["study", study] and "--strict" in cmd
        assert _setting(cmd, f"{study}.configuration") == f'"{config}"'
        assert not any("tracker" in c for c in cmd)


def test_the_stages_after_ring_partner_go_to_new_folders(run):
    out, cmd = run.stage_command("sweep_defaults2", 18)
    assert out == "wp7_p3_sweep_defaults2" and "--strict" in cmd
    assert _setting(cmd, "trade_space.full.scene_dir") == '"data/reference/wp7_p3_sweep/scene_sets"'
    assert not any("full.only" in c or "full.tracker" in c for c in cmd)
    for m in (5, 10, 20):
        out, cmd = run.stage_command(f"route{m}_defaults2", 18)
        assert out == f"wp7_p3_c3_route_two_900km_{m}m_defaults2" and "--strict" in cmd
        assert _setting(cmd, "wp5_route_two.configuration") == f'"wp7_a1_900km_{m}m"'


def test_the_borderline_refinement_is_the_17_cells_of_the_rule_on_400_scenes_extending_the_stored_100(run):
    cells = run.cells_borderline()
    assert len(cells) == 17 and len(set(cells)) == 17 and all(int(c.split("km")[0].rsplit("_", 1)[1]) <= 900 for c in cells)
    out, cmd = run.stage_command("refine_borderline", 18)
    assert out == "wp7_p3_refine_borderline" and "--strict" in cmd
    assert json.loads(_setting(cmd, "trade_space.full.only")) == cells
    assert _setting(cmd, "trade_space.full.total") == "400" and _setting(cmd, "trade_space.full.extend_total") == "100"
    assert _setting(cmd, "trade_space.full.extends_dir") == '"data/reference/wp7_p3_sweep/scene_sets"'
    assert not any("full.tracker" in c for c in cmd)


def test_the_design_point_stages_run_the_c3_checks_and_the_isis_retrieval_at_the_10_m_antenna(run):
    """2 January 2027: each check at 500, 700 and 900 km with the 10 m antenna goes to its own folder, strict, on the current defaults."""
    seen = set()
    for km in (500, 700, 900):
        for stage, study, folder in ((f"dp_walls{km}", "wp5_route_two_walls", f"dp_c3_walls_{km}km_10m"),
                                     (f"dp_route{km}", "wp5_route_two", f"dp_c3_route_two_{km}km_10m")):
            out, cmd = run.stage_command(stage, 18)
            assert out == folder and cmd[:2] == ["study", study] and "--strict" in cmd and not any("tracker" in c for c in cmd)
            assert _setting(cmd, f"{study}.configuration") == f'"wp7_a1_{km}km_10m"'
            seen.add(out)
    assert len(seen) == 6
    _, walls = run.stage_command("dp_walls700", 18)
    assert _setting(walls, "wp5_route_two_walls.seeds") == "40" and _setting(walls, "wp5_route_two_walls.profiles") == '["eq_evening_max"]'
    _, route = run.stage_command("dp_route700", 18)
    assert json.loads(_setting(route, "wp5_route_two.seeds")) == run.ROUTE_SEEDS
    out, cmd = run.stage_command("dp_isis1", 18)
    assert out == "dp_isis1_10m" and cmd[:2] == ["study", "isis1_retrieval"] and "--strict" in cmd
    assert _setting(cmd, "isis1_retrieval.clutter") == '["on"]' and _setting(cmd, "isis1_retrieval.configuration") == '"wp7_a1_700km_10m"'


def test_the_design_point_configurations_are_the_10_m_antenna_at_the_stated_altitude():
    from tss.config import load_yaml

    for km in (500, 700, 900):
        conf = load_yaml(REPO / "config" / "configurations" / f"wp7_a1_{km}km_10m.yaml")
        assert conf["name"] == f"wp7_a1_{km}km_10m" and conf["antenna_length_m"] == 10.0
        assert conf["orbit"]["altitude_m"] == km * 1e3 and conf["antenna_count"] == 1


def test_the_alignment_plan_stages_use_the_10_m_antenna_and_the_eight_design_point_cells(run):
    """2 January 2027: the both-edge drift, the peak step, the power margin and the topside check of the plan."""
    for km in (500, 700, 900):
        out, cmd = run.stage_command(f"dp_exit{km}", 18)
        assert out == f"dp_c3_walls_exit_{km}km_10m" and cmd[:2] == ["study", "wp5_route_two_walls_exit"] and "--strict" in cmd
        assert _setting(cmd, "wp5_route_two_walls_exit.configuration") == f'"wp7_a1_{km}km_10m"'
        # the study reads its own block: a key of the walls block would leave the default configuration, and no checkpoint
        assert not any(c.startswith("wp5_route_two_walls.") for c in cmd)
        assert _setting(cmd, "wp5_route_two_walls_exit.checkpoint") == f'"results/{out}/checkpoint.jsonl"'
    cells = run.cells_design_point()
    assert len(cells) == 8 and all("_10m_" in c and ("500km" in c or "700km" in c) for c in cells)
    out, cmd = run.stage_command("dp_power", 18)
    assert out == "dp_power_10m" and json.loads(_setting(cmd, "trade_space.full.power_w")) == [0.25, 0.5]
    assert json.loads(_setting(cmd, "trade_space.full.only")) == cells and "scene_dir" in " ".join(cmd)
    for key, topside in (("iri2001", "IRI-2001"), ("iri2001c", "IRI-2001 corrected")):
        out, cmd = run.stage_command(f"dp_topside_{key}", 18)
        assert out == f"dp_topside_{key}_10m" and _setting(cmd, "trade_space.full.topside") == f'"{topside}"'
        assert "scene_dir" not in " ".join(cmd)
    out, cmd = run.stage_command("dp_peak", 18)
    assert out == "dp_peak_10m" and cmd[:2] == ["study", "wp6_peak"] and _setting(cmd, "wp6_campaign.configuration") == '"wp7_a1_700km_10m"'


def test_the_fixed_tracker_stages_have_their_own_folders_and_switch_the_trace_end_on(run):
    """2 January 2027: ``fx_<dp stage>`` is the dp stage with ``cusp_end`` on, into a ``_fix`` folder, checkpoint and all."""
    for stage in ("dp_walls700", "dp_route500", "dp_exit700", "dp_isis1", "dp_peak"):
        base_out, base = run.stage_command(stage, 14)
        out, cmd = run.stage_command(f"fx_{stage}", 14)
        assert out == base_out + "_fix" and "--strict" in cmd
        assert json.loads(_setting(cmd, "tiers.l3")) == {"name": "baseline", "tracker": {"cusp_end": True}}
        joined = " ".join(cmd)
        assert f"results/{out}" in joined and f"results/{base_out}/" not in joined and f"results/{base_out} " not in joined
        assert cmd[:-2] == [a.replace(f"results/{base_out}", f"results/{out}") for a in base] and cmd[-2] == "--set"
    out, cmd = run.stage_command("fx_dp_closure", 14)
    assert out == "dp_closure_10m_fix" and json.loads(_setting(cmd, "trade_space.full.tracker")) == {"cusp_end": True}
    assert json.loads(_setting(cmd, "trade_space.full.only")) == run.cells_design_point() and "scene_dir" in " ".join(cmd)
    assert "tiers.l3" not in " ".join(cmd)
    # the frozen tracker's stages are untouched
    assert "cusp_end" not in " ".join(run.stage_command("dp_walls700", 14)[1])
    with pytest.raises(SystemExit):
        run.stage_command("fx_sweep", 14)


def test_a_failed_stage_is_retried_and_then_skipped_only_when_asked(run, monkeypatch, tmp_path):
    calls: list[list[str]] = []

    def fake_call(cmd, **kw):
        calls.append(cmd)
        return 3

    monkeypatch.setattr(run.subprocess, "call", fake_call)
    monkeypatch.setattr(run, "RESULTS", tmp_path)
    monkeypatch.setattr(run, "keep_awake", lambda on: None)
    assert run.main(["--stages", "dp_walls700,dp_route700", "--workers", "14", "--retries", "2"]) == 3
    assert len(calls) == 3                                  # the first stage, three attempts, then the queue stops
    calls.clear()
    assert run.main(["--stages", "dp_walls700,dp_route700", "--workers", "14", "--retries", "1", "--keep-going"]) == 1
    assert len(calls) == 4                                  # both stages, two attempts each
