"""WP5 P6b: the pieces of the compact-facet second look."""

from __future__ import annotations

import math

import numpy as np
import pytest

from tss.studies import wp5_route_two_facets as s

V = 7600.0


def _measure(*, t_start_s, x0_m, u, w, p0_m, mu=0.95):
    """An exact measurement of a level facet drifting at (u, w): the pass starting at ``t_start_s``."""
    t_pk = (x0_m + u * t_start_s) / (V - u)
    return {"t_pk_s": t_pk, "range_m": p0_m - w * (t_start_s + t_pk) / mu, "los_rate_mps": w,
            "drift_mps": w, "mu_sat": mu}


def test_pair_recovers_both_drifts_from_exact_measurements():
    first = _measure(t_start_s=0.0, x0_m=0.0, u=100.0, w=25.0, p0_m=500e3)
    second = _measure(t_start_s=264.0, x0_m=0.0, u=100.0, w=25.0, p0_m=500e3)
    got = s.pair_estimate(first, second, dt_s=264.0, v_mps=V)
    assert got["u_mps"] == pytest.approx(100.0, abs=0.01)
    assert got["w_mps"] == pytest.approx(25.0, abs=0.01)
    assert abs(got["slope_along"]) < 1e-6


def test_the_time_between_the_peaks_is_used_not_the_interval():
    first = _measure(t_start_s=0.0, x0_m=0.0, u=100.0, w=0.0, p0_m=500e3)
    second = _measure(t_start_s=60.0, x0_m=0.0, u=100.0, w=0.0, p0_m=500e3)
    dx = V * (second["t_pk_s"] - first["t_pk_s"])
    assert dx / 60.0 > 101.0      # over the nominal interval the drift would read high
    assert s.pair_estimate(first, second, dt_s=60.0, v_mps=V)["u_mps"] == pytest.approx(100.0, abs=0.01)


def test_match_needs_exactly_one_candidate_inside_both_windows():
    first = {"t_pk_s": 0.0, "range_m": 500e3, "drift_mps": 25.0, "mu_sat": 1.0}
    opts = {"u_max_mps": 250.0, "w_max_mps": 100.0, "x_margin_m": 1e3, "range_margin_m": 1e3}
    inside = {"t_pk_s": 0.5, "range_m": 498.5e3, "drift_mps": 25.0, "mu_sat": 1.0}
    far_range = {**inside, "range_m": 500e3 - 8e3}      # over 100 m/s x 60 s + 1 km
    far_along = {**inside, "t_pk_s": 2.2}                # 16.7 km, over 250 m/s x 62 s + 1 km
    unformed = {**inside, "t_pk_s": math.nan}
    assert s.match(first, [inside, far_range, far_along, unformed], dt_s=60.0, v_mps=V, **opts) == 0
    assert s.match(first, [far_range, far_along], dt_s=60.0, v_mps=V, **opts) is None
    assert s.match(first, [inside, {**inside, "range_m": 499e3}], dt_s=60.0, v_mps=V, **opts) is None


def test_false_matches_need_a_neighbour_and_every_outcome_is_counted():
    opts = {"dt_s": 264.0, "w_max_mps": 100.0, "sigma_w1_mps": 10.0, "p_detect": 1.0, "draws": 4000}
    for rule in s.MATCH_RULES:
        alone = s.false_match_rates(rule, neighbours=0, partner=True, seed=1, **opts)
        assert alone["false"] == 0.0 and alone["correct"] > 0.99
        gone = s.false_match_rates(rule, neighbours=0, partner=False, seed=1, **opts)
        assert gone["correct"] == 0.0 and gone["false"] == 0.0 and gone["declined"] == 1.0
        crowd = s.false_match_rates(rule, neighbours=4, partner=True, seed=1, **opts)
        assert crowd["correct"] + crowd["false"] + crowd["declined"] == pytest.approx(1.0)
    # with a second facet in the window the plain rule can never choose
    assert s.false_match_rates("window", neighbours=1, partner=True, seed=1, **opts)["declined"] == 1.0
    gate = s.false_match_rates("drift_gate", neighbours=4, partner=True, seed=1, **opts)
    assert 0.0 < gate["correct"] < 1.0
    near = s.false_match_rates("nearest", neighbours=4, partner=False, seed=1, **opts)
    assert near["false"] > 0.9


def test_second_pass_facet_is_carried_by_both_drifts():
    facet = {"id": "f", "depth_m": 424e3, "x_m": 0.0, "length_m": 2e3, "drift_mps": 25.0}
    moved = s.moved_facet(facet, dt_s=264.0, u_mps=100.0, w_mps=25.0)
    assert moved["x_m"] == pytest.approx(26_400.0)
    assert moved["depth_m"] == pytest.approx(424e3 - 6_600.0)
    assert moved["drift_x_mps"] == 100.0 and moved["drift_mps"] == 25.0
    assert facet["x_m"] == 0.0


def test_second_pass_medium_is_the_first_one_risen():
    alt = np.linspace(0.0, 700e3, 1401)
    here = s.truth_tier(0.0).state_at(0.0, 0.0, "2026-01-01T12:00:00Z", alt)
    risen = s.truth_tier(6_600.0).state_at(0.0, 0.0, "2026-01-01T12:00:00Z", alt)
    assert np.allclose(risen.ne, here.ne * math.exp(6_600.0 / 200e3), rtol=1e-9)
    assert s.f_n_sat_hz(6_600.0) == pytest.approx(math.sqrt(80.6163 * np.interp(600e3, alt, risen.ne)), rel=1e-4)


def test_one_first_pass_serves_every_interval():
    opts = s.settings({"wp5_route_two_facets": {"seeds": 2}})
    work = s.jobs(opts)
    noisy = [j for j in work if j.noise]
    assert len(noisy) == 3 * 4 * 2
    assert len([j for j in work if not j.noise]) == 3 * 2      # level and tilted, per frequency
    assert s.passes_per_job(opts) == 1 + 3
    with pytest.raises(ValueError, match="unknown"):
        s.settings({"wp5_route_two_facets": {"seedz": 2}})


@pytest.mark.slow
def test_noise_free_pair_at_10_mhz():
    opts = s.settings({"wp5_route_two_facets": {"f_mhz": [10.0], "dts_s": [60.0], "estimators": ["pinned"]}})
    job = next(j for j in s.jobs(opts) if not j.noise and j.tilt_deg == 0.0)
    scenes = {k: s.prepare(k, opts) for k in s.needed_scenes(job, opts)}
    rows = s.run_job(job, opts, scenes)
    pair = s.pairs(rows, opts)[0]
    assert pair["matched"] == "correct"
    assert pair["u_mps"] == pytest.approx(opts.u_mps, abs=3.0)
    assert pair["w_mps"] == pytest.approx(opts.w_mps, abs=1.0)


def test_the_figure_reads_the_pinned_run(tmp_path):
    pytest.importorskip("matplotlib")
    from tss.config import repo_root
    from tss.figures import figures

    folder = repo_root() / "data" / "reference" / "wp5_route_two_facets"
    pairs = figures.read_table(folder / "wp5_route_two_facets_pairs.csv")
    dts, u = figures.facet_drift_series(pairs, "joint_fading", "0.5", "u_robust_mps")
    assert dts == [60.0, 120.0, 264.0] and u[0] > u[1] > u[2]
    # at 0.1 s only the cells with enough pairs are drawn: none of 10 MHz
    few = [round(float(r["matched_correct"]) * int(r["n"])) for r in pairs
           if r["f_mhz"] == "10" and r["tau_c_s"] == "0.1" and r["estimator"] == "pinned"]
    assert max(few) < figures.FACET_MIN_PAIRS
    written = figures._fig_wp5_route_two_facets(tmp_path)
    assert all(p.is_file() for p in written)


def test_the_snr_setting_defaults_to_the_link_budget():
    assert s.Settings().snr_db is None
    assert s.settings({"wp5_route_two_facets": {"snr_db": 10.0}}).snr_db == 10.0


@pytest.mark.slow
def test_a_pass_at_a_set_level_measures_that_snr():
    opts = s.settings({"wp5_route_two_facets": {"f_mhz": [10.0], "estimators": ["pinned"], "snr_db": 10.0}})
    scene = s.prepare((10.0, 0.0, 0.0), opts)
    rows = s.run_pass(s.Job(10.0), opts, scene, 0.0)
    assert rows[0]["snr_db"] == pytest.approx(10.0, abs=0.5)


def test_the_two_level_figure_pools_the_pinned_pairs(tmp_path):
    pytest.importorskip("matplotlib")
    from tss.config import repo_root
    from tss.figures import figures

    rows = figures.read_table(repo_root() / "data" / "reference" / "wp5_route_two_facets_10db"
                              / "wp5_route_two_facets_pair_rows.csv")
    n, joint = figures.facet_pooled_drift(rows, "joint_fading", "0.5", 120.0)
    assert n == 16 and joint < figures.facet_pooled_drift(rows, "pinned", "0.5", 120.0)[1]
    assert math.isnan(figures.facet_pooled_drift(rows[:3], "pinned", "none", 60.0)[1])
    written = figures._fig_wp5_route_two_levels(tmp_path)
    assert all(p.is_file() for p in written)
