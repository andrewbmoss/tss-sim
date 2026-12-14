"""The records of ``wp6_start_unseen``: outside the development sample, chosen by the archive's f_N alone."""

from __future__ import annotations

from tss.studies import wp6_start_unseen as su


def test_the_records_are_outside_the_sample_and_below_the_frequency():
    fn = [0.5, 0.9, 2.0, 1.1, 0.4, 3.0, 1.0, 0.7]
    got = su.unseen_indices(fn, sample={0, 4}, below_mhz=1.2, n=10, seed=1)
    assert got == [1, 3, 6, 7]


def test_the_draw_is_the_same_for_the_same_seed_and_has_the_size_asked_for():
    fn = [0.5] * 100
    a = su.unseen_indices(fn, sample=set(range(10)), below_mhz=1.2, n=20, seed=5)
    assert a == su.unseen_indices(fn, sample=set(range(10)), below_mhz=1.2, n=20, seed=5)
    assert len(a) == 20 and not set(a) & set(range(10)) and a == sorted(a)
    assert a != su.unseen_indices(fn, sample=set(range(10)), below_mhz=1.2, n=20, seed=6)


def test_a_later_draw_leaves_out_the_records_of_the_earlier_ones():
    fn = [0.5] * 100
    first = su.unseen_indices(fn, sample=set(), below_mhz=1.2, n=30, seed=1)
    taken = su.taken_records(fn, sample=set(), below_mhz=1.2, n=30, earlier_seeds=[1])
    assert taken == set(first)
    second = su.unseen_indices(fn, sample=taken, below_mhz=1.2, n=30, seed=2)
    assert not set(second) & set(first) and len(second) == 30
    assert su.taken_records(fn, sample={0}, below_mhz=1.2, n=30, earlier_seeds=[]) == {0}


def test_each_variant_changes_only_its_own_switch():
    config = {"tiers": {"l3": "baseline"}, "clutter": {"enabled": True, "plasma_resonances": {"row_spacing_km": 3.0}}}
    v = {name: su.variant_config(config, name) for name in ("off", "start_fix", "jitter", "both")}
    def start(name):
        return v[name]["tiers"]["l3"]["tracker"]["uh_start"]

    assert [start(n) for n in ("off", "start_fix", "jitter", "both")] == [False, True, False, True]
    # the variants without jitter name it off, and every variant names the echo Doppler off, as the pinned runs had them
    assert v["off"]["clutter"]["plasma_resonances"] == {"row_spacing_km": 3.0, "row_jitter": 0.0}
    assert v["start_fix"]["clutter"] == v["off"]["clutter"]
    assert all(c["instrument_overrides"]["transmit_impairments"]["doppler"] is False for c in v.values())
    assert v["jitter"]["clutter"]["plasma_resonances"] == {"row_spacing_km": 3.0, "row_jitter": 1.0}
    assert v["jitter"]["tiers"] == v["off"]["tiers"]
    assert v["both"]["tiers"] == v["start_fix"]["tiers"] and v["both"]["clutter"] == v["jitter"]["clutter"]
    assert config["clutter"]["plasma_resonances"] == {"row_spacing_km": 3.0}  # inputs not modified
