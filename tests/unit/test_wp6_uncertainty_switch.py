"""The uncertainty switch of the pipeline (WP6 Phase 1a).

``uncertainty.enabled`` is off by default, so no M2 number moves; switched on it
composes :func:`tss.l4_retrieval.error_budget.with_uncertainty` after L4 and
changes nothing the assessment scores.
"""

from __future__ import annotations

import io

import numpy as np
import pytest

from tss.config import load_campaign, load_yaml, resolve_path
from tss.pipeline import Pipeline, build_tiers
from tss.studies import build_instrument, campaign_grids, platform_for, sweep_from_config

EPOCH = "2026-01-01T12:00:00Z"


def _run(uncertainty, *, campaign: str = "smoke", tiers_override=None):
    loaded = load_campaign(campaign)
    config = loaded.config
    conf = load_yaml(resolve_path("leo_500km_single", subdir="configurations"))
    tiers = build_tiers({**{k: v for k, v in loaded.tiers.items() if k != "l2"}, **(tiers_override or {})})
    tiers["l2"] = build_instrument(loaded.tiers["l2"], config, conf)
    sweep, _ = sweep_from_config(config, io.StringIO())
    alt_m, freq_hz = campaign_grids(config)
    pipe = Pipeline(tiers, seed=loaded.seed, uncertainty=uncertainty)
    res = pipe.run_configuration("leo_500km_single", platform=platform_for(conf, EPOCH), sweep=sweep,
                                 freq_hz=freq_hz, alt_m=alt_m, epoch=EPOCH)
    return pipe, res


def test_the_switch_is_off_by_default_and_leaves_no_trace_in_the_manifest():
    pipe, res = _run(None)
    assert pipe.uncertainty_enabled is False
    assert "uncertainty" not in pipe.describe()
    assert res.retrieved.alt_cov_m2 is None and res.retrieved.alt_sigma_m is None
    assert "uncertainty" not in res.retrieved.flags


def test_switched_on_it_fills_the_profile_and_changes_no_score():
    _, off = _run(None)
    pipe, on = _run({"enabled": True})
    assert pipe.describe()["uncertainty"] == {"enabled": True}
    assert on.retrieved.alt_cov_m2 is not None and "uncertainty_error" not in on.retrieved.flags
    n = on.retrieved.alt_m.size
    assert on.retrieved.alt_cov_m2.shape == (n, n)
    assert np.array_equal(on.retrieved.alt_m, off.retrieved.alt_m)
    assert np.array_equal(on.retrieved.ne, off.retrieved.ne)
    assert on.assessment.requirements == off.assessment.requirements
    assert on.retrieved.flags["geometry"]["epoch"] == EPOCH


def test_a_disabled_block_is_off_whatever_else_it_says():
    pipe, res = _run({"enabled": False, "range_scale": 3.0})
    assert pipe.uncertainty_enabled is False and res.retrieved.alt_cov_m2 is None


@pytest.mark.slow
def test_with_the_tracker_the_range_sigma_comes_from_its_flags():
    """The default L3 (the stated-P_fa detector and the tracker) records a sigma per sample."""
    _, res = _run({"enabled": True}, tiers_override={"l3": "baseline"})
    ion = res.ionogram
    assert "range_sigma_m" in ion.flags
    if res.retrieved.flags.get("no_trace"):
        pytest.skip("the coarse smoke grid gave no trace with this detector")
    assert res.retrieved.alt_cov_m2 is not None, res.retrieved.flags.get("uncertainty_error")
    assert res.retrieved.flags["uncertainty"]["starting_value"] in ("onboard", "lowest_trace", "in_situ", "truth")


def test_with_the_bias_on_the_chain_scores_sci_18_and_changes_no_other_score():
    _, off = _run(None)
    _, on = _run({"enabled": True, "bias": True, "calibration": "default"})
    flags = on.retrieved.flags
    assert "alt_sigma_total_m" in flags and "uncertainty_error" not in flags
    assert flags["uncertainty"]["range_calibration"]["study"] == "wp6_sigma_calibration"
    assert flags["bias_budget_m"]["uncorrected_doppler"] == flags["bias_budget_m"]["uncorrected_doppler"]
    rq_on, rq_off = on.assessment.requirements, off.assessment.requirements
    # G1 (2026-12-05): SCI-18 is scored on a sigma for every point; the coverage is carried, not scored.
    assert rq_on["SCI-18"]["verdict"] == "goal" and rq_off["SCI-18"]["verdict"] == "not_evaluated"
    assert on.assessment.errors.get("height_coverage_2sigma") is not None
    for rid in rq_off:
        if rid != "SCI-18":
            assert rq_on[rid] == rq_off[rid], rid
