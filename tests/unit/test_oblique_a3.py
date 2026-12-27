"""Phase A3 and A4 of the oblique-echo plan: the case list and the rate statistics of the oblique_a3 study."""

from __future__ import annotations

import collections
import math

import numpy as np

from tss.studies import oblique_a3 as o


def test_the_default_case_list_is_126_cases():
    c = collections.Counter(x["kind"] for x in o.draw_cases(dict(o.DEFAULTS)))
    assert c == {"level": 18, "wall": 90, "tilt": 18}


def test_pair_all_runs_every_wall_on_every_seed_and_extra_level_seeds_add_clean_cases():
    opts = {**o.DEFAULTS, "seeds": [1, 2, 3, 4], "pair_all": True, "extra_level_seeds": [5, 6]}
    cases = o.draw_cases(opts)
    c = collections.Counter(x["kind"] for x in cases)
    assert c["wall"] == 6 * 15 * 4 and c["level"] == 6 * 6 and c["tilt"] == 18
    walls = [x for x in cases if x["kind"] == "wall" and x["profile"] == "smoke"]
    assert {x["seed"] for x in walls} == {1, 2, 3, 4}


def test_wilson_interval_matches_known_values_and_the_edges():
    lo, hi = o.wilson(10, 18)
    assert math.isclose(lo, 0.3372, abs_tol=2e-4) and math.isclose(hi, 0.7544, abs_tol=2e-4)
    lo0, hi0 = o.wilson(0, 10)
    assert lo0 == 0.0 and math.isclose(hi0, 0.2775, abs_tol=2e-4)
    assert math.isnan(o.wilson(0, 0)[0])
    lo, hi = o.wilson(500, 1000)
    assert lo < 0.5 < hi and hi - lo < 0.07


def test_bootstrap_median_interval_brackets_the_median_and_reproduces():
    v = list(np.linspace(0.0, 100.0, 41))
    lo, hi = o.bootstrap_median_ci(v)
    assert lo < float(np.median(v)) < hi
    assert (lo, hi) == o.bootstrap_median_ci(v)
    assert math.isnan(o.bootstrap_median_ci([float("nan")])[0])


def test_summarise_pairs_a_wall_with_the_clean_case_of_the_same_profile_and_seed():
    def row(kind, seed, err, **kw):
        return {"kind": kind, "profile": "p", "seed": seed, "seed_index": 0, "error_m": err, "flag": False,
                "contaminated": False, "visible": True, "on_wall": 0, "signatures": "", **kw}

    rows = [row("level", 1, 100.0), row("level", 2, 500.0),
            row("wall", 2, 800.0, distance_km=50.0, ratio=10.0, contaminated=True, flag=True, signatures="jump")]
    s = o.summarise(rows)
    assert math.isclose(rows[2]["error_change_m"], 300.0)
    assert s["rates"]["detected_contaminated"]["k"] == 1 and s["rates"]["false_alarm_clean"]["n"] == 2


def test_rates_by_distance_splits_the_walls_and_groups_the_near_ones():
    def w(d, con, flag, err):
        return {"kind": "wall", "distance_km": d, "contaminated": con, "flag": flag, "error_change_m": err}

    rows = [w(20.0, True, True, 60e3), w(20.0, False, False, 0.0), w(50.0, True, False, 40e3),
            w(200.0, True, True, 1e3), w(200.0, True, True, 1e3), w(200.0, False, False, 0.0)]
    r = o.rates_by_distance(rows)
    assert set(r) == {"20 km", "50 km", "200 km", "near 20 and 50 km", "all"}
    near = r["near 20 and 50 km"]
    assert near["contaminated"]["k"] == 2 and near["contaminated"]["n"] == 3
    assert near["median_error_change_contaminated_m"]["median"] == 50e3
    assert r["all"]["contaminated"]["n"] == 6 and r["200 km"]["detected_contaminated"]["rate"] == 1.0


def test_confirmed_mask_keeps_a1_rows_where_the_nearest_traced_frequency_returned(tmp_path):
    f = tmp_path / "oblique_a2_rows.csv"
    f.write_text("structure_id,freq_mhz,pharlap_status\n"
                 "smoke_d50_r10,2.0,0\nsmoke_d50_r10,3.0,2\nsmoke_d50_r10,4.0,0\nsmoke_d20_r10,2.0,2\n", encoding="utf-8")
    case = {"profile": "smoke", "distance_km": 50.0, "ratio": 10.0}
    keep = o.confirmed_mask(f, case)
    assert list(keep(np.array([2.1e6, 2.9e6, 3.1e6, 4.5e6]))) == [True, False, False, True]
    try:
        o.confirmed_mask(f, {**case, "distance_km": 100.0})
    except KeyError:
        pass
    else:
        raise AssertionError("an uncovered structure must not pass silently")
