"""The following gate's reruns beside the reference (``scripts/wp5_gate_compare.py``)."""

from __future__ import annotations

import csv
import importlib.util
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
RERUN = ROOT / "data" / "reference" / "wp5_gate_follow"


@pytest.fixture(scope="module")
def script():
    path = ROOT / "scripts" / "wp5_gate_compare.py"
    spec = importlib.util.spec_from_file_location("wp5_gate_compare", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _row(script, seed, **kw):
    base = {name: "x" for name in (*script.KEY, *script.DECIDED)}
    return {**base, "seed": seed, **kw}


def test_two_runs_are_paired_echo_by_echo_and_changed_decisions_counted(script):
    old = [_row(script, "0", formed="True"), _row(script, "1", formed="False")]
    new = [_row(script, "1", formed="True"), _row(script, "0", formed="True")]
    got = script.paired("b", old, new)
    assert got["rows"] == 2 and got["differ_formed"] == 1 and got["differ_echo_class"] == 0
    with pytest.raises(ValueError, match="same echoes"):
        script.paired("b", old, new[:1])


@pytest.fixture(scope="module")
def regenerated(script, tmp_path_factory):
    out = tmp_path_factory.mktemp("gate")
    script.main([str(out)])
    return out


def _table(folder, name):
    with open(folder / f"{name}.csv", newline="", encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


def test_the_committed_comparison_is_what_the_script_makes(regenerated):
    committed = RERUN / "comparison"
    names = sorted(p.name for p in regenerated.iterdir())
    assert names == sorted(p.name for p in committed.iterdir())
    for name in names:
        assert (regenerated / name).read_bytes() == (committed / name).read_bytes().replace(b"\r\n", b"\n"), name


def test_the_following_gate_decides_the_same_echoes(regenerated):
    for row in _table(regenerated, "paired"):
        assert all(row[k] == "0" for k in row if k.startswith("differ_")), row
    tilt = [r for r in _table(regenerated, "noise_free") if r["group"] == "B_tilted" and r["gate"] == "follow"]
    assert [r["tilt_within_1pct"] for r in tilt] == ["32", "32", "32"]
