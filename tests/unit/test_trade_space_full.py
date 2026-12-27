"""WP7 P3 preparation: the full sweep's plan (64 crossed cells, 14 slices, 16 scene sets, the Chapman set) and its pieces.

No test here needs MATLAB; the slow end-to-end test uses the analytic stand-in for IRI.
"""

from __future__ import annotations

import csv

import pytest

from tss.config import config_dir
from tss.l5_assessment import feasibility as fe
from tss.studies import trade_space as ts


@pytest.fixture(scope="module")
def plan():
    return ts.sweep_plan(ts.load_grid({}))


def test_the_plan_is_64_crossed_cells_14_slices_and_16_scene_sets(plan):
    assert len(plan.crossed) == 64 and len(plan.slices) == 14 and len(plan.sets) == 16
    names = [c["cell"] for c in plan.cells]
    assert len(names) == len(set(names)) == 78
    assert len(plan.chapman) == 16


def test_the_run_arithmetic_is_the_design_notes_8760(plan):
    n = plan.run_counts(100)
    assert n == {"crossed_iri": 6400, "slices": 1400, "chapman": 960, "total": 8760}


def test_every_cell_names_an_existing_configuration_file_and_a_scene_set_of_the_plan(plan):
    for c in [*plan.cells, *plan.chapman]:
        assert (config_dir() / "configurations" / f"{c['configuration']}.yaml").exists(), c["configuration"]
    for c in plan.cells:
        assert c["set"] in plan.sets
    assert {k[2] for k in plan.sets} == {"min", "max"} and {k[1] for k in plan.sets} == {"O1", "O2"}
    assert {k[0] for k in plan.sets} == {500, 700, 900, 1400}


def test_the_slices_are_about_the_governing_cell_at_5_and_20_m(plan):
    for c in plan.slices:
        assert c["set"] == (900, "O1", "min") and c["antenna_length_m"] in (5, 20)
        off = [c["power_w"] != 1.0, abs(c["dwell_s"] - 0.0268) > 1e-9, c["sky_k"] is not None]
        assert sum(off) == 1, "a slice moves one factor"
    assert sum(c["power_w"] != 1.0 for c in plan.slices) == 6      # 3 values off 1 W at two antennas
    assert sum(abs(c["dwell_s"] - 0.0268) > 1e-9 for c in plan.slices) == 4
    assert sum(c["sky_k"] is not None for c in plan.slices) == 4
    assert not any(c["slice"] for c in plan.crossed) and all(c["slice"] for c in plan.slices)


def test_the_chapman_set_is_one_cell_per_altitude_and_antenna_in_the_first_orbit_class(plan):
    assert {(c["altitude_km"], c["antenna_length_m"]) for c in plan.chapman} == {
        (h, a) for h in (500, 700, 900, 1400) for a in (5, 10, 20, 40)}
    assert all(c["configuration"].endswith("_o1") for c in plan.chapman)


BASE = {"tiers": {"l2": "baseline"}, "sweep": {"step_dwell_s": 0.0268}, "instrument": "instrument/baseline_6u"}


def test_a_crossed_cell_runs_the_campaign_as_it_is(plan):
    assert ts.cell_config(BASE, plan.crossed[0]) is BASE


def test_a_power_slice_sets_the_transmit_power_through_the_instrument_overrides(plan):
    c = next(c for c in plan.slices if c["power_w"] == 0.25)
    cfg = ts.cell_config(BASE, c)
    assert cfg["instrument_overrides"]["transmit"]["power_w"] == 0.25 and cfg["sweep"] == BASE["sweep"]
    assert "instrument_overrides" not in BASE, "the campaign is not modified"
    from tss.studies import instrument_config

    assert instrument_config(cfg)["transmit"]["power_w"] == 0.25


def test_a_dwell_slice_sets_the_step_dwell_and_a_sky_slice_the_sky_level(plan):
    c = next(c for c in plan.slices if abs(c["dwell_s"] - 0.0402) < 1e-9)
    assert ts.cell_config(BASE, c)["sweep"]["step_dwell_s"] == pytest.approx(0.0402)
    c = next(c for c in plan.slices if c["sky_k"] == 1.0e7)
    assert ts.cell_config(BASE, c)["tiers"]["l2"] == {"name": "baseline", "sky_edge_k": 1.0e7}
    assert BASE["tiers"]["l2"] == "baseline"


def test_the_1400_km_cells_carry_the_goal_altitude_note_and_no_other_cell_does():
    rec = {"INS-02": {"scope": "in", "scored": True, "verdict": "threshold", "margin": 1.0, "threshold": 1.0},
           "SCI-05": {"scope": "in", "scored": True, "verdict": "fail", "margin": -0.1, "threshold": 0.95}}
    at = fe.cell_label(rec, altitude_km=1400)
    assert at["note"] == "goal altitude, expected exceedance" and at["label"].endswith("goal altitude, expected exceedance")
    assert at["label"].startswith("does not close") and at["failing"] == ["SCI-05"]
    assert "note" not in fe.cell_label(rec, altitude_km=900) or not fe.cell_label(rec, altitude_km=900)["note"]
    assert fe.cell_label(rec)["label"] == "does not close"


def test_sci23_is_in_scope_in_o2_cells_and_out_in_o1_cells():
    assert fe.scope_of("SCI-23", orbit_class="O1")[0] == "out"
    assert fe.scope_of("SCI-23", orbit_class="O2")[0] == "in"
    assert fe.scope_of("SCI-15", orbit_class="O1")[0] == "in"


def test_o3_is_reported_as_the_pair_of_its_two_cells():
    rows = [{"altitude_km": 900, "antenna_length_m": 20, "solar": "min", "orbit_class": "O1", "label": "closes at threshold",
             "failing": "", "binding": ""},
            {"altitude_km": 900, "antenna_length_m": 20, "solar": "min", "orbit_class": "O2", "label": "does not close",
             "failing": "SCI-07", "binding": "SCI-07"},
            {"altitude_km": 500, "antenna_length_m": 5, "solar": "min", "orbit_class": "O1", "label": "closes at threshold",
             "failing": "", "binding": ""}]
    out = ts.o3_pairs(rows)
    assert len(out) == 1, "a cell without its partner is not a pair"
    assert out[0]["label_o1"] == "closes at threshold" and out[0]["label_o2"] == "does not close"
    assert out[0]["closes"] is False and out[0]["binding"] == "SCI-07"


def test_the_full_block_defaults_to_the_p3_choices():
    blk = ts.load_grid({})["full"]
    assert blk["allocation"] == "proportional" and blk["total"] == 100 and blk["floor"] == 5
    assert blk["peak"]["enabled"] is True and blk["workers"] == 18
    assert blk["chapman"]["seeds"] == [1, 2, 3, 4, 5] and blk["chapman"]["clutter"] == ["on", "off"]
    assert ts.load_grid({})["mode"] == "smoke", "the sweep is chosen by --set, so the default stays the smoke grid"


@pytest.mark.slow
def test_a_reduced_sweep_runs_every_kind_of_cell_through_the_chain(tmp_path):
    """Analytic stand-in, two scenes per band: a crossed cell of each orbit class, a power, a dwell and a sky slice, one Chapman cell."""
    from tss.studies import run_study

    out = tmp_path / "full"
    sets = [
        'trade_space.mode="full"', 'trade_space.full.backend="analytic"', "trade_space.full.n_draw=300",
        "trade_space.full.total=5", "trade_space.full.floor=1", "trade_space.full.workers=4",
        "trade_space.grid.altitudes_km=[900,1400]", "trade_space.grid.antenna_lengths_m=[20]",
        'trade_space.grid.solar=["min"]', 'trade_space.grid.slices.antenna_lengths_m=[20]',
        "trade_space.grid.slices.power_w=[0.5,1.0]", "trade_space.grid.slices.dwell_s=[0.0134,0.0268]",
        "trade_space.grid.slices.sky_k=[1.0e7]",
        'trade_space.full.chapman.profiles=["mid_day_max"]', "trade_space.full.chapman.seeds=[1]",
        'trade_space.full.chapman.clutter=["on"]', 'trade_space.full.chapman.altitudes_km=[900]',
        "trade_space.full.chapman.antenna_lengths_m=[20]"]
    assert run_study("trade_space", out=out, overrides=sets) == 0
    cells = list(csv.DictReader((out / "trade_space_cells.csv").open(encoding="utf-8")))
    names = [c["cell"] for c in cells]
    assert "wp7_a1_900km_20m_o1_min" in names and "wp7_a1_1400km_20m_o2_min" in names
    assert any(n.endswith("_p0.5w") for n in names) and any("_d13.4ms" in n for n in names) and any("_sky1e07k" in n for n in names)
    by = {c["cell"]: c for c in cells}
    assert "goal altitude, expected exceedance" in by["wp7_a1_1400km_20m_o1_min"]["label"]
    assert "goal altitude" not in by["wp7_a1_900km_20m_o1_min"]["label"]
    rec = list(csv.DictReader((out / "trade_space_records.csv").open(encoding="utf-8")))
    scope = {(r["cell"], r["requirement"]): r["scope"] for r in rec}
    assert scope[("wp7_a1_900km_20m_o1_min", "SCI-23")] == "out" and scope[("wp7_a1_900km_20m_o2_min", "SCI-23")] == "in"
    assert (out / "trade_space_chapman.csv").exists() and (out / "trade_space_o3.csv").exists()
    assert all(c["scenes_failed"] == "0" for c in cells)


def test_only_keeps_the_named_cells_and_the_scene_sets_they_need():
    names = ["wp7_a1_1400km_20m_o1_min", "wp7_a1_900km_20m_o1_min_p0.25w"]
    plan = ts.sweep_plan(ts.load_grid({"trade_space": {"full": {"only": names}}}))
    assert [c["cell"] for c in plan.cells] == names and plan.chapman == []
    assert plan.sets == [(900, "O1", "min"), (1400, "O1", "min")]
    assert plan.run_counts(10) == {"crossed_iri": 10, "slices": 10, "chapman": 0, "total": 20}
