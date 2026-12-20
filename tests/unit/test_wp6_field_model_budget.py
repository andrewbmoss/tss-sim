"""The coverage with the field-model term off and on (WP6 Phase 3), from the pinned coverage runs."""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pytest

from tss.studies import wp6_field_model_budget as fmb

REPO = Path(__file__).resolve().parents[2]


def test_the_angle_is_small_near_the_dip_pole_and_large_near_the_dip_equator():
    assert fmb.theta_at_deg(80.0, 0.0, 5.0e5, "2026-01-01T12:00:00Z") < 10.0
    assert fmb.theta_at_deg(10.0, 0.0, 5.0e5, "2026-01-01T12:00:00Z") > 80.0
    # the study's own Chapman case at 40 deg (wp6_field_error) has 35.5 deg at 500 km
    assert fmb.theta_at_deg(40.0, 0.0, 5.0e5, "2026-01-01T12:00:00Z") == pytest.approx(35.5, abs=0.1)


def test_the_term_is_laid_below_the_spacecraft_point_only():
    f0 = 2.0e6
    lv = {"plasma_freq_hz": np.array([f0, 2.5e6, 3.0e6, np.nan])}
    out = fmb.with_term(lv, f0, 80.0)
    assert out["bias_field_model_m"].tolist() == [0.0, 80.0, 80.0, 0.0]
    assert "bias_field_model_m" not in lv


@pytest.mark.slow
def test_off_reproduces_the_pinned_coverage_and_on_moves_no_share_by_more_than_a_hundredth():
    from tss.l4_retrieval.field_model_error import load_field_model_table
    from tss.studies.wp6_first_lamina_budget import load_runs

    runs = load_runs(REPO / "data" / "reference" / fmb.PINNED)
    res = fmb.evaluate(runs, {"on": load_field_model_table()})
    # the coverage of ``wp5_rebaseline_coverage_terms_off`` (the study's input since the re-baseline), which is also
    # what ``wp5_rebaseline_field_model_budget`` pins; the earlier ``wp6_default_coverage`` gave 0.8355, 0.6272, 0.5865, 0.4515
    pinned = {"chapman/off": 0.9132, "chapman/on": 0.6503, "isis1/off": 0.6036, "isis1/on": 0.4547}
    for cell, w1 in pinned.items():
        assert res["cases"]["off"][cell]["within_1"] == pytest.approx(w1, abs=5e-5)
        for k in ("within_1", "within_2", "beyond_3"):
            assert abs(res["cases"]["on"][cell][k] - res["cases"]["off"][cell][k]) < 0.01
        assert res["cases"]["on"][cell]["mean_predicted_bias_m"] == res["cases"]["off"][cell]["mean_predicted_bias_m"]
