"""The derived tables of the ``wp5_route_one`` reference run (``scripts/wp5_route_one_tables.py``)."""

from __future__ import annotations

import csv
import importlib.util
import math
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[2]
REFERENCE = ROOT / "data" / "reference" / "wp5_route_one"


@pytest.fixture(scope="module")
def script():
    path = ROOT / "scripts" / "wp5_route_one_tables.py"
    spec = importlib.util.spec_from_file_location("wp5_route_one_tables", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _echo(**kw):
    return {"block": "monte_carlo", "scene_id": "a", "level_db": "10.0", "tau_c_s": "nan", "estimator": "pinned",
            "facet_echo": "True", "detected": "True", "formed": "True", "err_mps": "0.0", **kw}


def _group(scene, bound, formed, n, rms):
    return {"block": "monte_carlo", "scene_id": scene, "level_db": "10.0", "tau_c_s": "none", "estimator": "pinned",
            "n": str(n), "formed": str(formed), "bound_mps": str(bound), "rms_mps": str(rms),
            "robust_mps": str(rms), "sigma_median_mps": "nan"}


def test_the_pooled_ratio_divides_each_error_by_its_own_scenes_bound(script):
    echoes = [_echo(err_mps="1.0"), _echo(err_mps="-1.0"), _echo(formed="False", err_mps="nan"),
              _echo(scene_id="b", err_mps="8.0"), _echo(scene_id="b", err_mps="-2.0"),
              _echo(facet_echo="False", err_mps="900.0")]
    summary = [_group("a", 1.0, 2, 3, 1.0), _group("b", 2.0, 2, 2, math.sqrt(34.0))]
    (row,) = script.pooled(echoes, summary, min_formed=2)
    # Normalised errors 1, -1, 4, -1.
    assert row["rms_over_bound"] == pytest.approx(math.sqrt((1 + 1 + 16 + 1) / 4))
    assert row["formed_pct"] == pytest.approx(80.0) and row["detected_pct"] == pytest.approx(100.0)
    assert row["outlier_pct"] == pytest.approx(25.0)
    assert row["rms_over_bound_inliers"] == pytest.approx(1.0)
    # The robust spread is taken about each scene's own median: 1, 1, 2.5, 2.5.
    assert row["robust_over_bound"] == pytest.approx(1.4826 * 1.75)
    assert row["scenes_ranged"] == 2 and row["scenes_rms_within"] == 1
    assert (row["rms_min_mps"], row["rms_max_mps"]) == pytest.approx((1.0, math.sqrt(34.0)))


def test_a_scene_with_few_drifts_is_left_out_of_the_ranges_only(script):
    echoes = [_echo(err_mps="1.0"), _echo(err_mps="-1.0"), _echo(scene_id="b", err_mps="6.0")]
    summary = [_group("a", 1.0, 2, 2, 1.0), _group("b", 2.0, 1, 1, 6.0)]
    (row,) = script.pooled(echoes, summary, min_formed=2)
    assert row["scenes"] == 2 and row["scenes_ranged"] == 1
    assert row["rms_max_mps"] == pytest.approx(1.0)
    assert row["rms_over_bound"] == pytest.approx(math.sqrt((1 + 1 + 9) / 3))


def test_a_cut_rejects_the_low_contrast_and_the_high_power_side(script):
    reference = np.arange(1.0, 101.0)
    values = np.array([0.0, 50.0, 200.0, math.nan])
    low = script.cut_share(reference, values, low_is_bad=True)
    high = script.cut_share(reference, values, low_is_bad=False)
    assert low[0] == pytest.approx(np.percentile(reference, 5)) and low[1] == pytest.approx(100 / 3)
    assert high[0] == pytest.approx(np.percentile(reference, 95)) and high[1] == pytest.approx(100 / 3)


def test_the_m3_table_scores_the_fading_fit_and_lists_the_others_beside_it(script):
    rows = [{"tau_c_s": "none", "level_db": level, "estimator": est, "echoes": 9, "formed_pct": 50.0,
             "detected_pct": 100.0, "rms_over_bound": 1.5, "outlier_pct": 4.0, "rms_over_bound_inliers": 1.1,
             "robust_over_bound": 1.0}
            for level in ("10.0", "20.0") for est in ("pinned", "joint", "joint_fading")]
    got = script.m3(rows)
    assert [(r["level_db"], r["estimator"], r["role"]) for r in got[:3]] == [
        ("10.0", "joint_fading", "scored"), ("10.0", "pinned", "comparator"), ("10.0", "joint", "comparator")]
    assert list(got[0]) == ["tau_c_s", "level_db", "estimator", "role", "echoes", "formed_pct", "rms_over_bound",
                            "outlier_pct", "rms_over_bound_inliers"]
    assert len(got) == 6


@pytest.fixture(scope="module")
def regenerated(script, tmp_path_factory):
    out = tmp_path_factory.mktemp("tables")
    # The committed analysis was made against the budget with no cancellation.
    script.main([str(out), "--budget", str(ROOT / "data" / "reference" / "wp5_baseline" / "wp5_campaign_budget.csv")])
    return out


def _table(folder, name):
    with open(folder / f"{name}.csv", newline="", encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


def test_the_committed_tables_are_what_the_script_makes_from_the_reference(script, regenerated):
    committed = REFERENCE / "analysis"
    names = sorted(p.name for p in regenerated.iterdir())
    assert names == sorted(p.name for p in committed.iterdir())
    for name in names:
        made = (regenerated / name).read_bytes()
        assert made == (committed / name).read_bytes().replace(b"\r\n", b"\n"), name


def test_the_reference_numbers_quoted_in_resume(regenerated):
    def one(name, **kw):
        (row,) = [r for r in _table(regenerated, name) if all(r[k] == v for k, v in kw.items())]
        return row

    pooled = one("pooled", tau_c_s="none", level_db="10.0", estimator="joint")
    assert float(pooled["rms_over_bound"]) == pytest.approx(1.07, abs=0.005)
    assert float(pooled["formed_pct"]) == pytest.approx(36.4, abs=0.05)
    pooled = one("pooled", tau_c_s="0.5", level_db="20.0", estimator="joint_fading")
    assert float(pooled["rms_over_bound"]) == pytest.approx(1.44, abs=0.005)
    scored = one("m3", tau_c_s="1.0", level_db="20.0", estimator="joint_fading")
    assert scored["role"] == "scored"
    assert float(scored["rms_over_bound"]) == pytest.approx(2.20, abs=0.005)
    assert float(scored["outlier_pct"]) == pytest.approx(8.2, abs=0.05)
    assert float(scored["rms_over_bound_inliers"]) == pytest.approx(1.22, abs=0.005)
    free = one("noise_free", group="A_untilted", estimator="joint")
    assert (free["scenes"], free["within_1mps"]) == ("56", "54")
    halo = one("halo", level_db="20.0", halo="K3", halo_ratio="2.0", estimator="joint")
    assert halo["formed"] == "80" and float(halo["median_abs_err_mps"]) == pytest.approx(20.9, abs=0.05)
    cut = one("halo_cuts", level_db="20.0", rule="keeps_95_of_K10", measure="edge_power_over_noise",
              halo="K0")
    assert float(cut["rejected_pct"]) == pytest.approx(100.0)
    snr = [float(r["snr_db_per_sweep"]) for r in _table(regenerated, "link_snr")]
    assert (min(snr), max(snr)) == pytest.approx((23.77, 35.84), abs=0.005)
    checks = {r["check"]: r["value"] for r in _table(regenerated, "checks")}
    assert checks["rows"] == "79950" and checks["cases"] == "792"
    assert checks["trials_per_case_min"] == checks["trials_per_case_max"] == "100"


def test_by_default_the_budget_table_compares_against_the_shared_reference_total(script, tmp_path):
    script.main([str(tmp_path)])
    rows = _table(tmp_path, "budget")
    assert {"tv_total_shared_mps", "tv_oscillator_shared_mps", "rms_over_tv_total_shared"} <= set(rows[0])
    assert "tv_total_mps" not in rows[0]
    (first,) = [r for r in rows if r["f_mhz"] == "5" and r["tau_c_s"] == "none" and r["estimator"] == "pinned"]
    assert float(first["tv_total_shared_mps"]) == pytest.approx(5.872, abs=0.001)
    assert float(first["rms_over_tv_total_shared"]) == pytest.approx(float(first["rms_mps"]) / 5.872342, rel=1e-4)

