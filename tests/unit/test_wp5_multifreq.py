"""WP5 P4 step B2: the study ``wp5_multifreq``, the two-frequency lever through the forward model.

The layout is the plan's (``Plans/WP5_P4_plan.md`` step B2 and decision D5): three drift-mode sub-bands inside one
facet's reflection band as three sequences at 15 Hz, offset by one sweep period; a joint fit of the drift and the tilt
term; noise free first with a go/no-go on the exit (1 m/s and 0.01 degrees), then noise and fading, independent and
fully correlated across the bands.  These tests run single small jobs.
"""

from __future__ import annotations

import math

import numpy as np
import pytest

from tss.l3_signal.novel.multifreq_lever import lever_g
from tss.studies import STUDIES
from tss.studies import wp5_multifreq as M
from tss.studies import wp5_route_one as W
from tss.studies.route_one_multifreq import lever


def test_the_study_is_registered():
    assert STUDIES["wp5_multifreq"].status == "implemented"


def test_the_default_layout_is_the_planned_one():
    s = M.settings({})
    work = M.jobs(s)
    count = {b: sum(j.block == b for j in work) for b in M.BLOCKS}
    assert count == {"free": 2 * 4 * 4, "noise": 2 * 3 * 30}
    assert len({j.job_id for j in work}) == len(work)
    assert s.f_nf_mhz == (2.5, 4.0) and s.enhancements == (0.1, 0.2, 0.4, 0.7) and s.n_bands == 3
    assert s.fading == ("none", "ind0.5", "corr0.5")
    assert M.FADING_MODES == ("none", "ind0.1", "corr0.1", "ind0.5", "corr0.5", "ind1.0", "corr1.0")
    assert s.rep_hz == 15.0 and s.levels == (10.0, "link")


def test_unknown_keys_and_fading_modes_are_refused():
    with pytest.raises(ValueError, match="unknown wp5_multifreq keys"):
        M.settings({"wp5_multifreq": {"bogus": 1}})
    with pytest.raises(ValueError, match="fading"):
        M.settings({"wp5_multifreq": {"fading": ["ind"]}})


def test_the_bands_are_spread_from_just_above_the_guard_to_the_top_of_the_facets_band():
    s = M.settings({})
    r = M.band_ratios(0.4, s)
    assert len(r) == 3 and r[0] == pytest.approx(s.ratio_lo) and r[-1] == pytest.approx(0.995 * math.sqrt(1.4))
    # The plate model refuses mu_f below 0.224 (plate_echo); the lowest band keeps clear of it.
    assert math.sqrt(1 - 1 / r[0] ** 2) > 0.25
    assert M.band_ratios(0.1, s)[-1] > s.ratio_lo  # even the 10 % facet has a band


def test_a_band_scene_puts_every_band_on_one_facet():
    """One depth for the three bands: the facet is one irregularity, whatever the sounding frequency."""
    from tss.studies import c3_verify as cv

    s = M.settings({})
    scenes = M.band_scenes(2.5, 0.4, 1.0, s)
    depths = [cv.PROFILE.depth_for_mu(sc.f_mhz * 1e6, sc.mu_facet) for sc in scenes]
    assert len(scenes) == 3 and np.ptp(depths) < 1.0
    assert all(sc.tilt_deg == 1.0 and sc.drift_mps == 25.0 for sc in scenes)


def test_the_bands_share_one_time_base_at_15_hz_offset_by_one_sweep():
    s = M.settings({})
    t = M.band_times(2.5, 0.4, 1.0, s)
    assert len(t) == 3 and len({a.size for a in t}) == 1
    for i, a in enumerate(t):
        np.testing.assert_allclose(np.diff(a), 1 / 15.0)
        assert a[0] - t[0][0] == pytest.approx(i / 45.0)


def test_the_error_factors_of_the_screen_are_those_of_the_band_actually_simulated():
    s = M.settings({})
    ratio = np.array(M.band_ratios(0.4, s))
    g = lever_g(ratio * 2.5e6, 2.5e6, 1.5e6)
    _, _, amp_w, amp_b = lever(1.5e6, 2.5e6, 0.4, 3)
    got = M.predicted_factors(g)
    assert got["amp_w"] > amp_w  # the simulated band starts at 1.034, not 1.02 (a shorter lever)
    assert got["amp_b"] > amp_b


def _band_row(est, level, tau, seed, band, v, mu_sat=0.95):
    return {"estimator": est, "level_db": level, "tau_c_s": tau, "seed": seed, "band": band, "facet_echo": True,
            "formed": math.isfinite(v), "drift_mps": v, "mu_sat": mu_sat, "fading": "none",
            "f_nf_mhz": 2.5, "enhancement": 0.4, "tilt_deg": 1.0, "f_mhz": [2.6, 2.77, 2.94][band], "truth_mps": 25.0}


def test_the_fit_rows_recover_the_truth_from_exact_bands():
    alpha = 1.0
    f = np.array([2.6e6, 2.77e6, 2.94e6])
    g = lever_g(f, 2.5e6, 1.5e6)
    b = -7600.0 * math.sin(math.radians(alpha))
    rows = [_band_row("pinned", "none", math.nan, 0, i, 25.0 + b * g[i], mu_sat=1.0) for i in range(3)]
    fits = M.fit_sets(rows, f_nsat_hz=1.5e6)
    assert len(fits) == 1
    f0 = fits[0]
    assert f0["bands"] == 3 and f0["w_err_mps"] == pytest.approx(0.0, abs=1e-9)
    assert f0["tilt_err_deg"] == pytest.approx(0.0, abs=1e-9)


def test_a_set_with_one_band_formed_makes_no_fit_and_two_make_a_fit_of_two():
    rows = [_band_row("pinned", "none", math.nan, 0, 0, 20.0), _band_row("pinned", "none", math.nan, 0, 1, math.nan),
            _band_row("pinned", "none", math.nan, 0, 2, math.nan)]
    assert M.fit_sets(rows, f_nsat_hz=1.5e6)[0]["bands"] == 1
    assert math.isnan(M.fit_sets(rows, f_nsat_hz=1.5e6)[0]["w_hat_mps"])
    rows[1]["drift_mps"], rows[1]["formed"] = 10.0, True
    assert M.fit_sets(rows, f_nsat_hz=1.5e6)[0]["bands"] == 2


@pytest.mark.slow
def test_a_noise_free_job_recovers_the_drift_and_the_tilt_to_the_exit():
    """The exit of TV Section c3verify for this step: 1 m/s and 0.01 degrees (checked here at one facet, 1 degree)."""
    s = M.settings({"wp5_multifreq": {"estimators": ["pinned"]}})
    job = M.MJob("free", 2.5, 0.4, 1.0, 0)
    cache = {k: M.prepare(k, s) for k in M.needed_caches([job], s)}
    rows = M.run_job(job, s, cache)
    fits = M.fit_sets(M.band_rows(rows), f_nsat_hz=1.5e6)
    assert len(fits) == 1
    assert abs(fits[0]["w_err_mps"]) < 1.0 and abs(fits[0]["tilt_err_deg"]) < 0.01
    assert fits[0]["bands"] == 3
    assert {r["block"] for r in rows if "block" in r} <= {"free"}
    assert W.ROW_FIELDS[0] == "block"
