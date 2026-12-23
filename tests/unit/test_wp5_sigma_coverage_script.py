"""Coverage of the stated drift sigma, read from a pinned study (``scripts/wp5_sigma_coverage.py``)."""

from __future__ import annotations

import importlib.util
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]


@pytest.fixture(scope="module")
def script():
    path = ROOT / "scripts" / "wp5_sigma_coverage.py"
    spec = importlib.util.spec_from_file_location("wp5_sigma_coverage", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _row(err, sig, **kw):
    base = {"estimator": "joint_fading", "block": "monte_carlo", "formed": "True", "tau_c_s": "0.5",
            "level_db": "10.0", "group": "A_untilted", "err_mps": str(err), "drift_sigma_mps": str(sig)}
    return {**base, **kw}


def test_shares_within_one_and_two_sigma_and_the_other_rows_are_left_out(script):
    rows = [_row(1.0, 2.0), _row(-3.0, 2.0), _row(5.0, 2.0), _row(0.5, 2.0),            # 2 inside 1 sigma, 3 inside 2 sigma
            _row(0.0, 2.0, estimator="pinned"), _row(0.0, 2.0, formed="False"),
            _row(0.0, 2.0, tau_c_s="nan"), _row(0.0, 2.0, group="B_tilted"),
            _row(0.0, 2.0, block="scenes"), _row(0.0, 2.0, level_db="15.0"), _row(0.0, float("nan"))]
    (cell,) = script.coverage(rows)
    assert cell["n"] == 4 and cell["within_1"] == 0.5 and cell["within_2"] == 0.75
    assert cell["se_1"] == pytest.approx(0.25) and cell["sigma_median_mps"] == 2.0


def test_the_pin_is_read_and_the_two_levels_come_out(script):
    table = script.coverage(script.read_rows(script.DEFAULT_PIN))
    got = {(r["level_db"], r["group"]): r for r in table}
    assert {k[0] for k in got} == {"10.0", "20.0"}
    a10, a20 = got[("10.0", "A_untilted")], got[("20.0", "A_untilted")]
    assert a10["n"] > 500 and a20["n"] > 1000
    assert 0.5 < a10["within_1"] < a20["within_1"] < 0.7
