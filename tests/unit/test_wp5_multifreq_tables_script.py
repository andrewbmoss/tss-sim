"""The derived tables of the ``wp5_multifreq`` reference run (``scripts/wp5_multifreq_tables.py``)."""

from __future__ import annotations

import csv
import importlib.util
import math
from pathlib import Path

import numpy as np
import pytest

from tss.l3_signal.novel.multifreq_lever import lever_g
from tss.studies import wp5_multifreq as M

ROOT = Path(__file__).resolve().parents[2]
REFERENCE = ROOT / "data" / "reference" / "wp5_multifreq"


@pytest.fixture(scope="module")
def script():
    path = ROOT / "scripts" / "wp5_multifreq_tables.py"
    spec = importlib.util.spec_from_file_location("wp5_multifreq_tables", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _sets(n, sigma, correlated=False, seed=0):
    """Synthetic bands: truth 25 m/s, tilt term -132 m/s, equal independent errors of ``sigma`` per band."""
    rng = np.random.default_rng(seed)
    s = M.settings({})
    f_nf, d = 2.5, 0.4
    f = np.array(M.band_ratios(d, s)) * f_nf
    g = lever_g(f * 1e6, f_nf * 1e6, 1.5e6)
    bands, fits = [], []
    for k in range(n):
        common = rng.normal(0.0, sigma)
        e = np.full(3, common) if correlated else rng.normal(0.0, sigma, 3)
        v = 25.0 - 132.0 * g + e
        for b in range(3):
            bands.append({"estimator": "pinned", "f_nf_mhz": f_nf, "enhancement": d, "tilt_deg": 1.0, "fading": "none",
                          "level_db": "link", "seed": k, "band": b, "facet_echo": True, "formed": True,
                          "drift_mps": v[b], "err_mps": v[b] - (25.0 - 132.0 * g[b]), "f_mhz": f[b],
                          "truth_mps": 25.0, "mu_sat": 1.0})
        fits.extend(M.fit_sets([r for r in bands if r["seed"] == k]))
    return bands, fits


def test_independent_errors_are_multiplied_by_the_lever_s_factor(script):
    bands, fits = _sets(4000, 2.0)
    row = script.lever_factors(bands, fits, M.settings({}))[0]
    assert row["factor_w_measured"] == pytest.approx(row["factor_w_predicted"], rel=0.06)
    assert row["sigma_one_band_mps"] == pytest.approx(2.0, rel=0.05)
    assert row["sets"] == 4000


def test_fully_correlated_errors_are_not_amplified(script):
    """A common error moves ``w`` by itself and leaves the tilt term alone: the factor is 1."""
    bands, fits = _sets(2000, 2.0, correlated=True)
    row = script.lever_factors(bands, fits, M.settings({}))[0]
    assert row["factor_w_measured"] == pytest.approx(1.0, rel=0.08)


def test_a_group_with_too_few_complete_sets_is_left_out(script):
    bands, fits = _sets(5, 2.0)
    assert script.lever_factors(bands, fits, M.settings({}), min_sets=10) == []


def test_the_script_makes_the_committed_tables(script, tmp_path):
    if not (REFERENCE / "wp5_multifreq_bands.csv.gz").exists():
        pytest.skip("no reference run on this checkout")
    script.main([str(tmp_path), "--reference", str(REFERENCE)])
    made = tmp_path / "lever_factors.csv"
    assert made.exists()
    committed = REFERENCE / "analysis" / "lever_factors.csv"
    if committed.exists():
        with open(made, newline="", encoding="utf-8") as a, open(committed, newline="", encoding="utf-8") as b:
            ra, rb = list(csv.DictReader(a)), list(csv.DictReader(b))
        assert len(ra) == len(rb) > 5
        for x, y in zip(ra, rb, strict=True):
            for name in ("sets", "factor_w_measured"):
                assert (math.isnan(float(x[name])) and math.isnan(float(y[name]))) or \
                    float(x[name]) == pytest.approx(float(y[name]), rel=1e-6)
