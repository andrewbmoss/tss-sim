"""The range-sigma calibration study (WP6 Phase 1b, plan 4.4), on synthetic samples.

The study reads the samples the harness keeps, forms each residual (the tracker's
range less the truth virtual range at its frequency) and finds, per class, the
median residual and the scale of the tracker's sigma that makes the standardised
residuals unit-normal, with robust estimators because the tails (cusps, wrong
labels) are not Gaussian.  Here the samples are generated with a known bias,
scale and lag-1 correlation, and the study must find them.
"""

from __future__ import annotations

import numpy as np
import pytest

from tss.l4_retrieval import range_sigma as rs
from tss.studies import STUDIES
from tss.studies import wp6_sigma_calibration as sc


def _samples(rho: float = 0.0, seed: int = 4):
    """Runs of 60 consecutive samples: group A (clean) and group B (spread) with known bias and scale."""
    rng = np.random.default_rng(seed)
    rows = {k: [] for k in ("run", "k", "set", "clutter", "quality", "snr", "sigma", "resid")}
    for run in range(120):
        e = rng.standard_normal(60)
        z = np.empty(60)
        z[0] = e[0]
        for i in range(1, 60):
            z[i] = rho * z[i - 1] + np.sqrt(1.0 - rho**2) * e[i]
        spread = (np.arange(60) % 5 == 0)
        scale = np.where(spread, 9.0, 6.0)
        bias = np.where(spread, -4000.0, -2500.0)
        sigma = 400.0 + 20.0 * rng.random(60)
        rows["run"] += [run] * 60
        rows["k"] += list(range(60))
        rows["set"] += ["chapman" if run % 2 else "isis1"] * 60
        rows["clutter"] += ["on" if run % 4 < 2 else "off"] * 60
        rows["quality"] += list(np.where(spread, 4, 0))
        rows["snr"] += list(28.0 + 0.0 * z)
        rows["sigma"] += list(sigma)
        rows["resid"] += list(bias + scale * sigma * z)
    return {k: np.asarray(v) for k, v in rows.items()}


def test_the_study_is_registered_for_wp6():
    assert "wp6_sigma_calibration" in STUDIES


def test_the_fit_recovers_the_bias_and_scale_of_each_group():
    cal, tables = sc.fit(_samples(), min_n=50)
    assert cal.scale_by_group["clean"] == pytest.approx(6.0, rel=0.05)
    assert cal.scale_by_group["spread"] == pytest.approx(9.0, rel=0.06)
    assert cal.bias_by_group["clean"] == pytest.approx(-2500.0, abs=150.0)
    assert cal.bias_by_group["spread"] == pytest.approx(-4000.0, abs=300.0)
    assert cal.scale_global == pytest.approx(6.0, rel=0.2)
    assert "clean|25-35" in cal.scale_by_class and abs(cal.scale_by_class["clean|25-35"] - 6.0) < 0.4
    assert tables["by_group"]["clean"]["n"] == 120 * 48


def test_a_class_with_too_few_samples_gets_no_entry_of_its_own():
    s = _samples()
    cal, _ = sc.fit(s, min_n=10_000)
    assert cal.scale_by_class == {} and cal.scale_by_group == {}
    assert cal.scale_global > 0.0


def test_no_correlation_is_modelled_when_there_is_none():
    cal, tables = sc.fit(_samples(rho=0.0), min_n=50)
    assert abs(tables["lag1"]["all"]) < 0.08 and cal.rho == 0.0 and not tables["rho_needed"]


def test_a_strong_lag_one_correlation_is_found_and_modelled():
    cal, tables = sc.fit(_samples(rho=0.55), min_n=50)
    assert tables["lag1"]["all"] == pytest.approx(0.55, abs=0.08)
    assert tables["rho_needed"] and cal.rho == pytest.approx(tables["lag1"]["all"], abs=1e-12)


def test_lag_pairs_are_consecutive_samples_of_one_run_only():
    s = {"run": np.array([0, 0, 0, 1, 1]), "k": np.array([0, 1, 3, 0, 1])}
    z = np.array([1.0, 2.0, 3.0, 4.0, 5.0])
    a, b = sc.lag_pairs(s, z, lag=1)
    assert sorted(zip(a.tolist(), b.tolist(), strict=True)) == [(1.0, 2.0), (4.0, 5.0)]


def test_the_coverage_after_calibration_is_the_normal_one_by_construction():
    s = _samples()
    cal, _ = sc.fit(s, min_n=50)
    cov = sc.coverage(s, cal)
    assert cov["within_1_sigma"] == pytest.approx(0.683, abs=0.03)
    assert cov["within_2_sigma"] == pytest.approx(0.954, abs=0.03)


def test_the_table_written_by_the_study_loads_back(tmp_path):
    cal, _ = sc.fit(_samples(), min_n=50)
    rs.write_calibration(cal, tmp_path / "t.yaml")
    assert rs.load_calibration(tmp_path / "t.yaml").scale_by_group == pytest.approx(cal.scale_by_group)


def test_the_cross_matrix_fits_on_each_variant_and_applies_it_to_each_cell():
    s = _samples()
    m = sc.cross_matrix(s, min_n=50)
    assert set(m["cells"]) == {"chapman/on", "chapman/off", "isis1/on", "isis1/off"}
    assert {"pooled", "chapman", "isis1", "clutter_on", "clutter_off"} <= set(m["variants"])
    # the synthetic scales do not depend on the cell, so every variant covers every cell alike
    for v in m["variants"].values():
        for c in v.values():
            assert c["within_1_sigma"] == pytest.approx(0.683, abs=0.06)
