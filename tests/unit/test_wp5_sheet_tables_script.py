"""The derived tables of the ``wp5_sheet`` reference run (``scripts/wp5_sheet_tables.py``)."""

from __future__ import annotations

import csv
import importlib.util
import math
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
REFERENCES = tuple(ROOT / "data" / "reference" / name for name in ("wp5_sheet", "wp5_rebaseline_sheet_constants"))


@pytest.fixture(scope="module")
def script():
    path = ROOT / "scripts" / "wp5_sheet_tables.py"
    spec = importlib.util.spec_from_file_location("wp5_sheet_tables", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _row(**kw):
    base = {"block": "robust", "key": "d10_h0_p5", "seed": 0, "dip_deg": 10.0, "heading_deg": 0.0, "phi_deg": 5.0,
            "treatment": "given", "level_db": "link", "tau_c_s": math.nan, "igrf_heading_err_deg": 0.0,
            "igrf_dip_err_deg": 0.0, "echo_class": "field_aligned_sheet", "accepted": True, "accepted_wide": True,
            "slope_ratio": 0.18, "predicted_ratio": 0.18, "truth_mps": 25.0, "drift_mps": 25.0, "err_mps": 0.0,
            "predicted_err_mps": 0.0}
    base.update(kw)
    return base


def test_the_igrf_change_is_taken_against_the_given_read_of_the_same_sequence(script):
    rows = [_row(err_mps=10.0), _row(treatment="igrf", igrf_dip_err_deg=1.0, err_mps=140.0),
            _row(seed=1, err_mps=-5.0), _row(seed=1, treatment="igrf", igrf_dip_err_deg=1.0, err_mps=124.0)]
    got = script.igrf(rows)
    assert len(got) == 1 and got[0]["pairs"] == 2
    assert got[0]["mean_change_mps"] == pytest.approx(129.5) and got[0]["change_per_deg_mps"] == pytest.approx(129.5)


def test_a_sequence_the_branch_did_not_accept_is_left_out_of_the_igrf_pairs(script):
    rows = [_row(err_mps=10.0, accepted=False), _row(treatment="igrf", igrf_heading_err_deg=1.0, err_mps=22.0)]
    assert script.igrf(rows) == []


def test_availability_counts_the_accepted_and_the_wide_band(script):
    rows = [_row(accepted=a, accepted_wide=w) for a, w in ((True, True), (False, True), (False, False))]
    got = script.availability(rows)
    row = [g for g in got if g["treatment"] == "given" and g["level_db"] == "link"][0]
    assert (row["sequences"], row["accepted"], row["accepted_wide"]) == (3, 1, 2)


@pytest.mark.parametrize("REFERENCE", REFERENCES, ids=lambda p: p.name)
def test_the_script_makes_the_committed_tables(script, tmp_path, REFERENCE):
    if not (REFERENCE / "wp5_sheet_rows.csv.gz").exists():
        pytest.skip("no reference run on this checkout")
    script.main([str(tmp_path), "--reference", str(REFERENCE)])
    committed = REFERENCE / "analysis"
    if not committed.exists():
        pytest.skip("no committed analysis yet")
    for name in ("grid_by_heading", "phi_sweep", "availability", "igrf"):
        with open(tmp_path / f"{name}.csv", newline="", encoding="utf-8") as a, \
                open(committed / f"{name}.csv", newline="", encoding="utf-8") as b:
            ra, rb = list(csv.DictReader(a)), list(csv.DictReader(b))
        assert len(ra) == len(rb) > 3, name
        assert ra == rb, name
