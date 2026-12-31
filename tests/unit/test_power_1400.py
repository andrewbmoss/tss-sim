"""Layer: tests
WP: WP7
Claims: C2
Status: implemented
Requirements: INS-14, SCI-05, SCI-07

The 1400 km power survey of 31 December 2026: ``trade_space.full.power_w`` runs the cells of ``full.only`` at each listed power as slice cells
on the scene set of the crossed cell (paired with the 1 W rows of an existing sweep), and the stage ``power_1400`` of
``scripts/wp7_p3_run.py`` runs 9 of them.
"""

from __future__ import annotations

import importlib.util
import json
from pathlib import Path

import pytest

from tss.studies import trade_space as ts

REPO = Path(__file__).resolve().parents[2]


@pytest.fixture(scope="module")
def run():
    spec = importlib.util.spec_from_file_location("wp7_p3_run", REPO / "scripts" / "wp7_p3_run.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _setting(cmd, key):
    return next(c.split("=", 1)[1] for c in cmd if c.startswith(key + "="))


def _block(**full):
    return {**ts.load_grid({}), "full": full}


def test_the_plan_has_one_slice_cell_per_cell_and_power_and_no_crossed_cell():
    only = ["wp7_a1_1400km_5m_o1_min", "wp7_a1_1400km_20m_o1_min"]
    plan = ts.sweep_plan(_block(only=only, power_w=[2, 5, 10]))
    assert plan.crossed == [] and len(plan.slices) == 6 and plan.chapman == []
    names = [c["cell"] for c in plan.slices]
    assert names == [f"{o}_p{p}w" for o in only for p in (2, 5, 10)]
    assert {c["power_w"] for c in plan.slices} == {2.0, 5.0, 10.0} and all(c["slice"] for c in plan.slices)
    assert plan.sets == [(1400, "O1", "min")]
    assert all(c["configuration"] == o.rsplit("_o1", 1)[0] + "_o1" for c, o in zip(plan.slices, [o for o in only for _ in (2, 5, 10)], strict=True))
    assert plan.run_counts(100)["total"] == 600


def test_a_power_cell_runs_the_chain_at_its_power_and_without_the_option_nothing_changes():
    plan = ts.sweep_plan(_block(only=["wp7_a1_1400km_10m_o1_min"], power_w=[5]))
    cfg = ts.cell_config({"tiers": {"l2": "baseline"}}, plan.slices[0])
    assert cfg["instrument_overrides"]["transmit"]["power_w"] == 5.0
    plain = ts.sweep_plan(_block(only=["wp7_a1_1400km_10m_o1_min"]))
    assert [c["cell"] for c in plain.crossed] == ["wp7_a1_1400km_10m_o1_min"] and plain.slices == []


@pytest.mark.parametrize("bad", [[1], [0.0], [-2], [float("nan")], [float("inf")]])
def test_powers_must_be_finite_above_zero_and_not_1_w(bad):
    with pytest.raises(ValueError):
        ts.sweep_plan(_block(only=["wp7_a1_1400km_10m_o1_min"], power_w=bad))


def test_the_powers_need_only_and_only_names_crossed_cells():
    with pytest.raises(ValueError):
        ts.sweep_plan(_block(power_w=[2]))
    with pytest.raises(ValueError):
        ts.sweep_plan(_block(only=["wp7_a1_1400km_10m_o1_min_p0.5w"], power_w=[2]))


def test_the_stage_runs_the_three_antennas_at_three_powers_on_the_stored_scenes(run):
    cells = run.cells_power_1400()
    assert cells == [f"wp7_a1_1400km_{m}m_o1_min" for m in (5, 10, 20)]
    out, cmd = run.stage_command("power_1400", 18)
    assert out == "wp7_p3_power_1400km" and "--strict" in cmd
    assert json.loads(_setting(cmd, "trade_space.full.only")) == cells
    assert json.loads(_setting(cmd, "trade_space.full.power_w")) == [2.0, 5.0, 10.0]
    assert _setting(cmd, "trade_space.full.scene_dir") == '"data/reference/wp7_p3_sweep/scene_sets"'
    assert not any("full.total" in c or "full.tracker" in c or "sky_offset" in c for c in cmd)
