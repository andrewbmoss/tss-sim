"""WP7 P2: the IRI scene sets, the replay tier and the weighted shares (``tss.studies.trade_scenes``).

The scene drawer is exercised with the analytic stand-in for the IRI backend, so no test needs MATLAB.
"""

from __future__ import annotations

import numpy as np
import pytest

from tss.l5_assessment import feasibility as fe
from tss.registry import build
from tss.studies import trade_scenes as sc

ALT = np.arange(9.0e4, 2.0e6 + 1.0, 5.0e3)


@pytest.fixture(scope="module")
def scene_set():
    backend = build("l0", "analytic", f107=70.0)
    return sc.draw_scene_set(backend, altitude_km=900.0, orbit_class="O1", solar="min", alt_grid_m=ALT, n_draw=600,
                             per_band=5, seed=17)


def test_the_bands_are_the_five_of_the_budget_tables():
    assert sc.bands_mhz() == ((0.0, 0.33), (0.33, 1.5), (1.5, 2.5), (2.5, 4.0), (4.0, 99.0))
    got = sc.band_index(np.array([0.1e6, 0.33e6, 1.0e6, 2.0e6, 3.0e6, 9.0e6, np.nan]))
    assert got.tolist() == [0, 1, 1, 2, 3, 4, -1]


def test_solar_levels_are_r12_10_and_120():
    assert sc.solar_r12("min") == 10.0 and sc.solar_r12("max") == 120.0
    with pytest.raises(ValueError):
        sc.solar_r12("mean")


def test_a_scene_set_takes_at_most_per_band_scenes_in_each_band(scene_set):
    for k in range(5):
        n = int(np.sum(scene_set.band == k))
        assert n == min(5, int(scene_set.band_available[k]))
    assert scene_set.n_scenes == int(np.sum([min(5, a) for a in scene_set.band_available]))
    assert scene_set.ne.shape == (scene_set.n_scenes, ALT.size)


def test_the_weights_are_the_band_probability_split_over_its_scenes(scene_set):
    assert scene_set.band_prob.sum() == pytest.approx(1.0)
    for k in range(5):
        w = scene_set.weight[scene_set.band == k]
        if w.size:
            assert w.sum() == pytest.approx(scene_set.band_prob[k]) and np.allclose(w, w[0])
    assert scene_set.weight.sum() == pytest.approx(1.0)


def test_the_scene_bands_agree_with_their_plasma_frequency(scene_set):
    assert np.array_equal(sc.band_index(scene_set.fn_sat_hz), scene_set.band)
    i_sat = int(np.argmin(np.abs(ALT - 900e3)))
    from tss.constants import plasma_frequency

    assert np.allclose(plasma_frequency(scene_set.ne[:, i_sat]), scene_set.fn_sat_hz)


def test_coverage_is_the_share_of_the_draw_at_or_above_the_band_edge(scene_set):
    from tss.studies.min_frequency import coverage_fraction

    backend = build("l0", "analytic", f107=70.0)
    again = sc.draw_scene_set(backend, altitude_km=900.0, orbit_class="O1", solar="min", alt_grid_m=ALT, n_draw=600,
                              per_band=600, seed=17)
    assert again.n_scenes == again.n_finite
    assert scene_set.coverage == pytest.approx(coverage_fraction(again.fn_sat_hz, sc.BAND_EDGE_HZ))
    assert scene_set.covered == int(round(scene_set.coverage * scene_set.n_finite))
    assert 0.0 <= scene_set.coverage <= 1.0


def test_the_same_seed_gives_the_same_scenes(scene_set):
    backend = build("l0", "analytic", f107=70.0)
    b = sc.draw_scene_set(backend, altitude_km=900.0, orbit_class="O1", solar="min", alt_grid_m=ALT, n_draw=600,
                          per_band=5, seed=17)
    assert np.array_equal(b.ne, scene_set.ne) and b.epoch == scene_set.epoch
    c = sc.draw_scene_set(backend, altitude_km=900.0, orbit_class="O1", solar="min", alt_grid_m=ALT, n_draw=600,
                          per_band=5, seed=18)
    assert not np.array_equal(c.lat_deg, scene_set.lat_deg)


def test_a_scene_set_survives_a_save_and_load(scene_set, tmp_path):
    scene_set.save(tmp_path / "s.npz")
    back = sc.SceneSet.load(tmp_path / "s.npz")
    assert back.name() == scene_set.name() == "o1_900km_min"
    assert np.array_equal(back.ne, scene_set.ne) and back.epoch == scene_set.epoch
    assert back.describe() == scene_set.describe()


def test_started_means_at_or_above_the_band_edge(scene_set):
    assert np.array_equal(scene_set.started, scene_set.fn_sat_hz >= 0.33e6)


def test_the_replay_tier_returns_the_stored_profile_on_its_own_grid(scene_set):
    i = 3
    tier = sc.replay_tier(scene_set, i)
    st = tier.state_at(scene_set.lat_deg[i], scene_set.lon_deg[i], scene_set.epoch[i], ALT)
    assert np.array_equal(st.ne, scene_set.ne[i])
    assert st.lat_deg == pytest.approx(scene_set.lat_deg[i]) and st.epoch == scene_set.epoch[i]
    assert st.te.shape == ALT.shape and st.nu.shape == ALT.shape
    with pytest.raises(ValueError, match="grid it was drawn on"):
        tier.state_at(scene_set.lat_deg[i], scene_set.lon_deg[i], scene_set.epoch[i], ALT[:-1])


def test_the_replay_tier_matches_the_live_backend_state(scene_set):
    backend = build("l0", "analytic", f107=70.0)
    i = 2
    tier = sc.replay_tier(scene_set, i)
    a = tier.state_at(scene_set.lat_deg[i], scene_set.lon_deg[i], scene_set.epoch[i], ALT)
    import datetime as dt

    when = dt.datetime.fromisoformat(scene_set.epoch[i].replace("Z", ""))
    ne = backend.profiles([scene_set.lat_deg[i]], [scene_set.lon_deg[i]], [when], ALT)[0]
    assert np.allclose(a.ne, ne)


# -- weighted shares ------------------------------------------------------------------------------


def test_equal_weights_give_the_plain_counts():
    v = ["goal", "goal", "threshold", "fail"]
    k_t, k_g, n = fe.weighted_counts(v, [1.0] * 4)
    assert (k_t, k_g, n) == pytest.approx((3.0, 2.0, 4.0))


def test_weights_move_the_share_and_shrink_the_effective_size():
    v = ["goal", "fail"]
    k_t, k_g, n = fe.weighted_counts(v, [3.0, 1.0])
    assert k_t / n == pytest.approx(0.75) and k_g / n == pytest.approx(0.75)
    assert n == pytest.approx(16.0 / 10.0)


def test_not_evaluated_scenes_are_left_out_of_a_weighted_share():
    k_t, k_g, n = fe.weighted_counts(["goal", "not_evaluated", "fail"], [1.0, 5.0, 1.0])
    assert (k_t, k_g, n) == pytest.approx((1.0, 1.0, 2.0))
    assert fe.weighted_counts([], []) == (0.0, 0.0, 0.0)
    with pytest.raises(ValueError):
        fe.weighted_counts(["goal"], [1.0, 2.0])


def test_share_verdict_takes_a_fractional_effective_size():
    out = fe.share_verdict(*fe.weighted_counts(["goal"] * 99 + ["fail"], [1.0] * 100))
    assert out["verdict"] == "goal" or out["verdict"] == "threshold"
    k_t, k_g, n = fe.weighted_counts(["goal"] * 3 + ["fail"], [3.0, 1.0, 1.0, 2.0])
    out = fe.share_verdict(k_t, k_g, n)
    assert out["n"] == pytest.approx(n) and 0.0 < out["share_threshold"] < 1.0
