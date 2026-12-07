"""The peak step of the pipeline (WP6 Phase 2): off by default, and changes no measured number when on."""

from __future__ import annotations

import numpy as np
import pytest

from tss.pipeline import Pipeline


def test_the_switch_is_off_by_default_and_absent_from_the_manifest():
    pipe = Pipeline({})
    assert pipe.peak_enabled is False
    assert "peak" not in pipe.describe()


def test_the_switch_and_its_settings_are_in_the_manifest_when_on():
    pipe = Pipeline({}, peak={"enabled": True, "n_fit": 10, "cusp_rms_max_m": 5.0e3})
    assert pipe.peak_enabled is True and pipe.peak == {"n_fit": 10, "cusp_rms_max_m": 5.0e3}
    assert pipe.describe()["peak"] == {"enabled": True, "n_fit": 10, "cusp_rms_max_m": 5.0e3}


@pytest.mark.slow
def test_a_chain_run_with_the_peak_on_changes_no_measured_number_and_reports_the_peak():
    from tss.studies import base_config
    from tss.studies import wp6_campaign as wc

    config = base_config([])
    wc._init(config, {**wc.DEFAULTS})
    plain = wc.run_job(("chapman", "mid_day_max", 1, "on"))
    wc._S["opts"] = {**wc._S["opts"], "peak": {"enabled": True}}
    withpeak = wc.run_job(("chapman", "mid_day_max", 1, "on"))
    assert not plain["run"]["error"] and not withpeak["run"]["error"]
    for key in ("sci05", "sci07_m", "f0_hz", "n_levels"):
        assert plain["run"][key] == withpeak["run"][key]
    np.testing.assert_array_equal(plain["levels"]["alt_m"], withpeak["levels"]["alt_m"])
    r = withpeak["run"]
    assert r["peak_status"] == "estimated" and np.isfinite(r["hmf2_error_m"]) and np.isfinite(r["nmf2_error_fractional"])
    assert abs(r["nmf2_error_fractional"]) < 0.2 and abs(r["hmf2_error_m"]) < 40.0e3
