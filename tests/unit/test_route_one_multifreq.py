"""The several-frequency lever: the ported screening calculation and its inputs."""

from __future__ import annotations

import numpy as np
import pytest

from tss.provenance import Manifest
from tss.studies import route_one_multifreq as mf


def _span(rows, enhancement, key, digits=0):
    values = [r[key] for r in rows if r["enhancement"] == enhancement and r["n_freq"] == 3]
    return round(min(values), digits), round(max(values), digits)


def test_with_12_and_30_the_former_table_comes_back():
    # TV Table c3multifreq as printed from the screening of 2026-11-14.
    rows = mf.lever_rows(12.0, 30.0)
    printed = {
        0.1: ((1.02, 1.04), (3.9, 4.0), (47, 48), (118, 121)),
        0.2: ((1.02, 1.09), (2.2, 2.3), (27, 28), (67, 69)),
        0.4: ((1.02, 1.18), (1.7, 1.8), (21, 21), (52, 54)),
        0.7: ((1.02, 1.30), (1.5, 1.6), (18, 19), (46, 48)),
    }
    for d, (band, factor, clear, faded) in printed.items():
        chosen = [r for r in rows if r["enhancement"] == d and r["n_freq"] == 3]
        assert (round(chosen[0]["band_lo"], 2), round(chosen[0]["band_hi"], 2)) == band
        assert _span(rows, d, "amp_w", 1) == factor
        assert _span(rows, d, "drift_err_none_mps") == clear
        assert _span(rows, d, "drift_err_fading_mps") == faded
    assert len(rows) == 2 * 4 * 3


def test_the_lever_separates_drift_from_tilt_exactly():
    ratio, g, amp_w, amp_b = mf.lever(1.5e6, 2.5e6, 0.4, 3)
    w, b = 25.0, 100.0
    got = np.linalg.lstsq(np.column_stack([np.ones(3), g]), w + b * g, rcond=None)[0]
    assert got == pytest.approx((w, b))
    assert ratio[0] == pytest.approx(1.02) and amp_w > 1.0 and amp_b > amp_w


def test_the_study_takes_the_largest_shared_totals_and_records_the_budget(tmp_path):
    manifest = Manifest(study="route_one_multifreq")
    result = mf.run(tmp_path, config={}, manifest=manifest)
    assert (result.metrics["sigma_none_mps"], result.metrics["sigma_fading_mps"]) == (7.0, 32.1)
    assert [p.name for p in result.outputs] == ["route_one_multifreq.csv"]
    assert len(manifest.inputs) == 1 and manifest.inputs[0]["path"].endswith("route_one_budget.csv")
    assert "decision (hh)" in result.summary


def test_given_errors_replace_the_budget(tmp_path):
    manifest = Manifest(study="route_one_multifreq")
    cfg = {"route_one_multifreq": {"sigma_none_mps": 12.0, "sigma_fading_mps": 30.0}}
    result = mf.run(tmp_path, config=cfg, manifest=manifest)
    assert result.metrics["sigma_none_mps"] == 12.0 and not manifest.inputs
    assert result.metrics["enhancement_0.1"]["drift_err_none_mps"][0] == pytest.approx(47.3, abs=0.1)
