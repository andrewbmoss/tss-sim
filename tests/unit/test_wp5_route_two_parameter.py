"""WP5 P6b: the parameter level of route two, beside the signal-level run."""

from __future__ import annotations

import pytest

from tss.studies import wp5_route_two_parameter as p


def test_settings_refuse_an_unknown_key():
    with pytest.raises(ValueError, match="unknown"):
        p.settings({"wp5_route_two_parameter": {"snr": 3}})


def test_drift_sigma_is_two_peak_times_over_the_interval():
    # sqrt(2) * 7600 m/s * 33 ms / 264 s
    assert p.drift_sigma_mps(0.033, 264.0) == pytest.approx(1.343, abs=0.001)


def test_the_tv_case_scales_with_snr_only_without_fading():
    opts = p.Settings(trials=400)

    def sigma(snr_db, tau):
        return p.sigma_t0_s(p.TV_F_MHZ, p.TV_P_GROUP_M, snr_db, tau, opts)

    assert sigma(10.0, None) == pytest.approx(0.033, rel=0.15)
    assert sigma(30.0, None) == pytest.approx(sigma(10.0, None) / 10.0, rel=0.3)
    assert sigma(30.0, 0.5) == pytest.approx(sigma(10.0, 0.5), rel=0.2)


def test_the_geometry_comes_from_the_pinned_run():
    from tss.config import repo_root

    geo = p.run_geometry(p.run_tables(repo_root() / p.Settings().run))
    assert sorted(geo) == [3.0, 5.0, 10.0]
    assert geo[5.0]["p_group_m"] == pytest.approx(530e3, rel=0.01)
    assert 30.0 < geo[5.0]["snr_db"] < 35.0
