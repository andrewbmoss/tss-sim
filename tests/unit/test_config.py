

def test_unmatched_overrides_names_misspelt_keys():
    from tss.config import unmatched_overrides

    base = {"a": {"b": 1}, "seed": 3}
    assert unmatched_overrides(base, ["a.b=2", "seed=4"]) == []
    assert unmatched_overrides(base, ["a.c=2"]) == ["a.c (no key 'c')"]
    assert unmatched_overrides(base, ["x.y.z=1"]) == ["x.y.z (no key 'x')"]
