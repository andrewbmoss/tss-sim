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


# -- the allocation of scenes to bands (WP7 P3 preparation; Andrew's choice of 26 December 2026) -----


def test_equal_allocation_is_the_pilot_rule():
    got = sc.allocate_counts([0, 800, 500, 200, 100], [0.0, 0.5, 0.3, 0.15, 0.05], rule="equal", per_band=20)
    assert got.tolist() == [0, 20, 20, 20, 20]
    assert sc.allocate_counts([0, 8, 5, 200, 100], [0, .5, .3, .15, .05], rule="equal", per_band=20).tolist() == [0, 8, 5, 20, 20]


def test_proportional_allocation_sums_to_the_total_and_keeps_the_floor():
    prob = np.array([0.047, 0.50, 0.30, 0.13, 0.023])
    avail = (prob * 20000).astype(int)
    got = sc.allocate_counts(avail, prob, rule="proportional", total=100, floor=5)
    assert got.sum() == 100 and (got >= 5).all() and (got <= avail).all()
    # the band of 2.3 per cent is lifted to the floor, the rest follow their probability
    assert got[4] == 5 and got[1] > got[2] > got[3]


def test_proportional_allocation_takes_nothing_from_an_empty_band_and_all_of_a_short_one():
    prob = np.array([0.0, 0.7, 0.28, 0.019, 0.001])
    avail = np.array([0, 14000, 5600, 380, 3])
    got = sc.allocate_counts(avail, prob, rule="proportional", total=100, floor=5)
    assert got[0] == 0 and got[4] == 3 and got[3] >= 5 and got.sum() == 100


def test_proportional_allocation_gives_every_scene_a_weight_of_one_over_the_total_outside_the_floor_bands():
    prob = np.array([0.047, 0.50, 0.30, 0.13, 0.023])
    avail = (prob * 20000).astype(int)
    n = sc.allocate_counts(avail, prob, rule="proportional", total=100, floor=5)
    w = prob / n
    free = [k for k in range(5) if n[k] > 5]
    assert np.allclose(w[free], 1.0 / 100, atol=0.006)
    assert (w[[k for k in range(5) if n[k] == 5]] < 1.0 / 100).all()


def test_proportional_allocation_when_the_floors_alone_exceed_the_total_takes_the_floors():
    got = sc.allocate_counts([100, 100, 100], [0.5, 0.3, 0.2], rule="proportional", total=10, floor=5)
    assert got.tolist() == [5, 5, 5]


def test_an_unknown_rule_is_refused():
    with pytest.raises(ValueError):
        sc.allocate_counts([10], [1.0], rule="random")


def test_the_effective_size_of_a_set_is_kish_over_the_scenes_that_start():
    prob = np.array([0.05, 0.5, 0.3, 0.1, 0.05])
    n = np.array([5, 20, 20, 20, 20])
    eq = sc.effective_size(prob, n)           # bands 1 to 4 start
    pr = sc.effective_size(prob, sc.allocate_counts((prob * 20000).astype(int), prob, rule="proportional", total=100, floor=5))
    assert 0 < eq < n[1:].sum() and pr > eq


def test_a_proportional_scene_set_is_drawn_with_the_total_the_floor_and_weights_that_sum_to_one():
    backend = build("l0", "analytic", f107=70.0)
    s = sc.draw_scene_set(backend, altitude_km=900.0, orbit_class="O1", solar="min", alt_grid_m=ALT, n_draw=2000,
                          allocation="proportional", total=60, floor=5, seed=17)
    counts = np.array([int(np.sum(s.band == k)) for k in range(5)])
    assert s.allocation == "proportional" and counts.sum() == 60 and s.n_scenes == 60
    assert all(c >= min(5, a) for c, a in zip(counts, s.band_available, strict=True))
    assert s.weight.sum() == pytest.approx(1.0)
    assert s.describe()["allocation"] == "proportional" and s.describe()["total"] == 60


def test_a_scene_set_saved_before_the_option_loads_as_equal(tmp_path, scene_set):
    p = tmp_path / "s.npz"
    scene_set.save(p)
    z = dict(np.load(p, allow_pickle=False))
    for k in ("allocation", "total", "floor"):
        z.pop(k, None)
    np.savez_compressed(tmp_path / "old.npz", **z)
    assert sc.SceneSet.load(tmp_path / "old.npz").allocation == "equal"
    assert "allocation" not in scene_set.describe(), "the equal rule's record is the pilot's"


def test_an_extended_set_holds_the_scenes_of_the_smaller_set_and_adds_to_each_band():
    backend = build("l0", "analytic", f107=70.0)
    kw = {"altitude_km": 900.0, "orbit_class": "O1", "solar": "min", "alt_grid_m": ALT, "n_draw": 2000, "allocation": "proportional",
          "floor": 5, "seed": 17}
    small = sc.draw_scene_set(backend, total=40, **kw)
    big = sc.draw_scene_set(backend, total=160, extend_total=40, **kw)
    plain = sc.draw_scene_set(backend, total=160, **kw)
    assert big.n_scenes == plain.n_scenes == 160 and big.total == 160
    key = lambda s: {(float(a), float(b), e) for a, b, e in zip(s.lat_deg, s.lon_deg, s.epoch, strict=True)}  # noqa: E731
    assert key(small) <= key(big)
    for k in range(5):
        n = int(np.sum(big.band == k))
        assert n == int(np.sum(plain.band == k)) and n >= int(np.sum(small.band == k))
        assert big.weight[big.band == k].sum() == pytest.approx(big.band_prob[k]) or n == 0
    assert big.weight.sum() == pytest.approx(1.0)
    assert len(key(big)) == big.n_scenes


def test_an_extension_that_would_take_fewer_scenes_in_a_band_is_refused():
    backend = build("l0", "analytic", f107=70.0)
    with pytest.raises(ValueError):
        sc.draw_scene_set(backend, altitude_km=900.0, orbit_class="O1", solar="min", alt_grid_m=ALT, n_draw=2000,
                          allocation="proportional", total=40, extend_total=160, floor=5, seed=17)
