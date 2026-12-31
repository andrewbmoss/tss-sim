"""Layer: tests
WP: WP7
Claims: C2
Status: implemented
Requirements: INS-01a, SCI-05, SCI-07

The sky-noise sensitivity option `sky_offset_db` of the baseline L2 (31 December 2026, the second sky of Hartz 1969 against the L2
default): off by default and then bit-identical, scales the sky temperature at every frequency by ``10**(offset / 10)`` when set, must be
finite, reaches the instrument from the ``trade_space`` sweep block, and has its two stages in ``scripts/wp7_p3_run.py``.
"""

from __future__ import annotations

import importlib.util
import json
import math
from pathlib import Path

import numpy as np
import pytest

from tss.l2_instrument.baseline import BaselineInstrument
from tss.studies import build_instrument
from tss.studies import trade_space as ts

F_MHZ = np.array([0.33, 0.5, 1.0, 2.4, 5.0, 12.0])
REPO = Path(__file__).resolve().parents[2]


def _t_sky(inst: BaselineInstrument) -> np.ndarray:
    """The sky part of the antenna temperature, recovered from ``T_a = eta T_sky + (1 - eta) T_phys``."""
    eta = 10.0 ** (np.asarray(inst.efficiency_db(F_MHZ), dtype=float) / 10.0)
    t_phys = inst.antenna.physical_temperature
    return (inst.antenna_temperature_k(F_MHZ) - (1.0 - eta) * t_phys) / eta


def test_without_an_offset_nothing_changes_and_the_record_does_not_carry_it():
    base = BaselineInstrument()
    assert base.sky_offset_db is None
    assert np.array_equal(base.antenna_temperature_k(F_MHZ), BaselineInstrument(sky_offset_db=None).antenna_temperature_k(F_MHZ))
    assert "sky_offset_db" not in base.describe()


def test_an_offset_multiplies_the_sky_temperature_at_every_frequency_by_the_same_factor():
    base, plus = BaselineInstrument(), BaselineInstrument(sky_offset_db=2.4)
    assert plus.sky_offset_db == 2.4 and plus.describe()["sky_offset_db"] == 2.4
    assert np.allclose(_t_sky(plus) / _t_sky(base), 10.0 ** 0.24, rtol=1e-9)
    zero = BaselineInstrument(sky_offset_db=0.0)
    assert np.array_equal(zero.antenna_temperature_k(F_MHZ), base.antenna_temperature_k(F_MHZ))


def test_the_offset_comes_on_top_of_a_sky_level_and_is_refused_when_not_finite():
    low = BaselineInstrument(sky_edge_k=1.0e7)
    both = BaselineInstrument(sky_edge_k=1.0e7, sky_offset_db=-3.0)
    assert np.allclose(_t_sky(both) / _t_sky(low), 10.0 ** -0.3, rtol=1e-9)
    for bad in (float("nan"), float("inf"), -float("inf")):
        with pytest.raises(ValueError):
            BaselineInstrument(sky_offset_db=bad)


def test_the_sweep_block_sets_the_offset_for_every_cell_and_the_instrument_gets_it():
    from tss.config import load_campaign

    config = dict(load_campaign("trade_space").config)
    assert ts.with_sky_offset(config, None) is config
    shifted = ts.with_sky_offset(config, 2.4)
    assert shifted["tiers"]["l2"] == {"name": "baseline", "sky_offset_db": 2.4} and config["tiers"]["l2"] == "baseline"
    cell = {"cell": "x", "sky_k": 1.0e7}
    assert ts.cell_config(shifted, cell)["tiers"]["l2"] == {"name": "baseline", "sky_offset_db": 2.4, "sky_edge_k": 1.0e7}
    inst = build_instrument(ts.cell_config(shifted, {"cell": "y"})["tiers"]["l2"], shifted, None)
    assert isinstance(inst, BaselineInstrument) and inst.sky_offset_db == 2.4
    assert build_instrument(config["tiers"]["l2"], config, None).sky_offset_db is None
    with pytest.raises(ValueError):
        ts.with_sky_offset(config, math.nan)
    assert load_campaign("trade_space").config["trade_space"]["full"]["sky_offset_db"] is None


@pytest.fixture(scope="module")
def run():
    spec = importlib.util.spec_from_file_location("wp7_p3_run", REPO / "scripts" / "wp7_p3_run.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _setting(cmd, key):
    return next(c.split("=", 1)[1] for c in cmd if c.startswith(key + "="))


def test_the_sky_stages_run_the_32_crossed_cells_and_the_17_borderline_cells_with_2_4_db_more_sky(run):
    cells = run.cells_sky()
    assert len(cells) == len(set(cells)) == 32 and {c.split("_")[2] for c in cells} == {"700km", "900km"}
    out, cmd = run.stage_command("sky_offset", 18)
    assert out == "wp7_p3_sky_plus2p4db" and "--strict" in cmd
    assert json.loads(_setting(cmd, "trade_space.full.only")) == cells
    assert _setting(cmd, "trade_space.full.sky_offset_db") == "2.4"
    assert _setting(cmd, "trade_space.full.scene_dir") == '"data/reference/wp7_p3_sweep/scene_sets"'
    assert not any("full.total" in c or "full.tracker" in c for c in cmd)
    out, cmd = run.stage_command("sky_offset_400", 18)
    assert out == "wp7_p3_sky_plus2p4db_400" and "--strict" in cmd
    assert json.loads(_setting(cmd, "trade_space.full.only")) == run.cells_borderline()
    assert _setting(cmd, "trade_space.full.total") == "400" and _setting(cmd, "trade_space.full.extend_total") == "100"
    assert _setting(cmd, "trade_space.full.sky_offset_db") == "2.4"
