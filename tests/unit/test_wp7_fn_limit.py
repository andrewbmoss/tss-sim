"""Layer: tests
WP: WP7
Claims: C2
Status: implemented
Requirements: SCI-07, INS-10, INS-14, INS-01a

The density limit of the 1400 km cells (``tss.figures.wp7_fn_limit``): the definitions on small fixtures (the lowest ``f_N`` that passes at a rate,
the plasma density, seasons, weighted quantiles, the interpolated altitude, the share below the band edge, the failure by ``f_N`` bin), and the
main numbers of the pins ``wp7_p3_sweep_defaults2`` and ``wp7_p3_power_1400km`` as stored.
"""

from __future__ import annotations

import math

import numpy as np
import pandas as pd
import pytest

from tss.figures import wp7_fn_limit as fl


def test_the_plasma_density_is_f_squared_over_80_6_and_seasons_follow_the_month():
    assert fl.ne_m3(1.0e6) == pytest.approx(1.24e10, rel=2e-3)
    assert [fl.season_of(m) for m in (12, 1, 2, 3, 5, 6, 8, 9, 11)] == ["DJF", "DJF", "DJF", "MAM", "MAM", "JJA", "JJA", "SON", "SON"]


def test_f_limit_is_the_lowest_f_whose_scenes_at_or_above_pass_at_the_rate():
    f = np.arange(1.0, 11.0) * 1e5
    ok = np.array([0, 0, 0, 1, 1, 1, 1, 1, 1, 1], bool)       # the three lowest fail
    w = np.ones(10)
    lim = fl.f_limit(f, w, ok, 0.90)
    assert lim["f_lim_hz"] == pytest.approx(4e5) and lim["n"] == 7 and lim["rate_at"] == 1.0       # 7 of 8 at 3e5 is 0.875, below 0.90
    assert fl.f_limit(f, w, ok, 0.70)["f_lim_hz"] == pytest.approx(1e5)       # 7 of 10 over the whole range
    assert fl.f_limit(f, w, np.zeros(10, bool), 0.9)["f_lim_hz"] != fl.f_limit(f, w, np.zeros(10, bool), 0.9)["f_lim_hz"]   # NaN: nothing passes
    # weights count: a heavy failing scene at the top keeps the limit from forming below it
    w2 = np.ones(10)
    w2[9] = 50.0
    ok2 = ok.copy()
    ok2[9] = False
    assert math.isnan(fl.f_limit(f, w2, ok2, 0.90)["f_lim_hz"])


def test_weighted_quantiles_interpolated_altitudes_and_their_notes():
    assert fl.wquantile([1, 2, 3, 4], [1, 1, 1, 1], 0.5) == 2.0
    assert fl.wquantile([1, 2, 3, 4], [1, 1, 1, 7], 0.5) == 4.0
    alt, note = fl.interpolate_altitude([500, 700, 900, 1400], [4.0, 2.0, 1.0, 0.25], 1.5)
    assert note == "interpolated" and 700 < alt < 900 and alt == pytest.approx(700 + 200 * math.log(2 / 1.5) / math.log(2))
    alt, note = fl.interpolate_altitude([500, 700, 900, 1400], [4.0, 2.0, 1.0, 0.5], 0.4)
    assert note == "extrapolated above the highest altitude" and alt > 1400
    alt, note = fl.interpolate_altitude([500, 700], [4.0, 2.0], 8.0)
    assert note == "extrapolated below the lowest altitude" and alt < 500
    assert fl.interpolate_altitude([500, 700], [4.0, 2.0], float("nan"))[1] == "no limit"


def _runs():
    rows = []
    for h, f_hz, band, sci, seas in ((1400, 3.0e5, 0, None, "2015-01-05T00:00:00Z"), (1400, 5.0e5, 1, 9000.0, "2015-04-05T00:00:00Z"),
                                      (1400, 8.0e5, 1, 30000.0, "2015-07-05T00:00:00Z"), (1400, 9.0e5, 1, None, "2015-10-05T00:00:00Z")):
        rows.append({"configuration": f"wp7_a1_{h}km_10m_o1_min", "scene_band": band, "scene_fn_sat_hz": f_hz, "scene_weight": 0.25, "sci07_m": sci, "epoch": seas})
    rows.append({"configuration": "wp7_a1_1400km_10m_o1_min_p2w", "scene_band": 1, "scene_fn_sat_hz": 5.0e5, "scene_weight": 0.25, "sci07_m": 1000.0, "epoch": "2015-04-05T00:00:00Z"})
    rows.append({"configuration": "wp7_a1_1400km_chapman", "scene_band": np.nan, "scene_fn_sat_hz": np.nan, "scene_weight": np.nan, "sci07_m": 1.0, "epoch": "2015-04-05T00:00:00Z"})
    return pd.DataFrame(rows)


def test_prepare_reads_cells_powers_seasons_and_counts_no_estimate_as_failure():
    df = fl.prepare(_runs())
    assert len(df) == 5 and set(df["power_w"]) == {1.0, 2.0} and set(df["antenna_m"]) == {10}
    one = df[df["power_w"] == 1.0]
    assert one["ok"].tolist() == [False, True, False, False] and one["noest"].tolist() == [True, False, False, True]
    assert one["season"].tolist() == ["DJF", "MAM", "JJA", "SON"]
    shares = fl.below_edge_shares(one)
    row = next(r for r in shares if r["season"] == "all")
    assert row["share_below_edge"] == pytest.approx(0.25) and row["n_below"] == 1
    bins = fl.failure_by_bin(one)
    b = {r["bin"]: r for r in bins}
    assert b["0.4-0.6"]["failure_rate"] == 0.0 and b["0.6-0.9"]["failure_rate"] == 1.0 and b[">1.3"]["n"] == 0
    assert b["0.6-0.9"]["no_estimate_rate"] == pytest.approx(0.5) and b["0.6-0.9"]["n"] == 2


def test_the_pinned_density_limits_and_shares_below_the_band_edge():
    t = fl.build()
    lim = {(r["set"], r["antenna_m"], r["power_w"]): r for r in t["limits"]}
    four = "1400 km, four cases, 1 W"
    o1 = "1400 km, O1 solar minimum, 1 W"
    assert [round(lim[(four, a, 1.0)]["f_lim_0.90_mhz"], 3) for a in (5, 10, 20, 40)] == [0.797, 0.435, 0.358, 0.414]
    assert [lim[(four, a, 1.0)]["n_scored"] for a in (5, 10, 20, 40)] == [342] * 4
    assert [round(lim[(o1, a, 1.0)]["f_lim_0.90_mhz"], 3) for a in (5, 10, 20, 40)] == [0.942, 0.489, 0.432, 0.387]
    assert lim[(o1, 10, 1.0)]["n_scored"] == 71 and t["n_scored_o1min"] == 71
    assert lim[(four, 5, 1.0)]["ne_0.90_m3"] == pytest.approx(7.886e9, rel=1e-3)
    surv = "1400 km, O1 solar minimum, survey"
    assert [round(lim[(surv, 5, p)]["f_lim_0.90_mhz"], 3) for p in (2.0, 5.0, 10.0)] == [0.586, 0.545, 0.529]
    share = {(r["altitude_km"], r["cls"], r["solar"], r["season"]): r["share_below_edge"] for r in t["below_edge"]}
    assert share[(1400, "O1", "min", "all")] == pytest.approx(0.294, abs=5e-4) and share[(1400, "O2", "min", "all")] == pytest.approx(0.189, abs=5e-4)
    assert share[(500, "O1", "min", "all")] == 0.0 and share[(1400, "O1", "max", "all")] < 0.01
    assert share[(1400, "O1", "min", "SON")] > share[(1400, "O1", "min", "JJA")]
    med = {(r["altitude_km"], r["solar"]): r["p50_mhz"] for r in t["percentiles"] if r["season"] == "all"}
    assert med[(1400, "min")] == pytest.approx(0.474, abs=1e-3) and med[(500, "max")] == pytest.approx(5.364, abs=1e-3)
    alt = {(r["antenna_m"], r["solar"]): r for r in t["altitudes"] if r["season"] == "all"}
    assert alt[(5, "min")]["note"] == "interpolated" and alt[(5, "min")]["altitude_km"] == pytest.approx(960, abs=2)
    assert alt[(10, "min")]["note"].startswith("extrapolated above") and alt[(10, "min")]["altitude_km"] > 1400


def test_the_figure_is_registered_and_draws(tmp_path):
    from tss.figures import figures

    rec = figures.FIGURES["wp7_1400km_fn_limit"]
    assert rec.status == "implemented" and rec.inputs
    written = rec.draw(tmp_path)
    assert {p.suffix for p in written} == {".pdf", ".png"} and all(p.stat().st_size > 5000 for p in written)


def test_the_share_of_samples_below_each_limit_against_altitude_is_the_panel_d_data():
    t = fl.build()
    share = {(r["solar"], r["antenna_m"], r["altitude_km"]): r["share_below"] for r in t["below_limit"]}
    ants = (5, 10, 20, 40)
    assert [round(share[("min", a, 1400)], 2) for a in ants] == [0.82, 0.43, 0.28, 0.37]
    assert [round(share[("max", a, 1400)], 2) for a in ants] == [0.24, 0.02, 0.02, 0.02]
    assert [round(share[("min", a, 900)], 2) for a in ants] == [0.41, 0.07, 0.03, 0.07]
    assert share[("min", 0, 1400)] == pytest.approx(0.242, abs=1e-3) and share[("min", 0, 500)] == 0.0       # the band edge (antenna 0)
    assert all(share[("min", a, 500)] <= share[("min", a, 700)] <= share[("min", a, 900)] <= share[("min", a, 1400)] for a in ants)
    lims = {r["antenna_m"]: r["f_lim_mhz"] for r in t["below_limit"] if r["solar"] == "min" and r["altitude_km"] == 1400 and r["antenna_m"]}
    assert [round(lims[a], 3) for a in ants] == [0.797, 0.435, 0.358, 0.414]


def test_the_share_below_a_limit_counts_every_scene_weighted_and_pools_the_classes():
    rows = []
    for cls, f_hz in (("o1", (0.2e6, 0.5e6)), ("o2", (0.6e6, 0.9e6))):
        for f in f_hz:
            rows.append({"configuration": f"wp7_a1_1400km_10m_{cls}_min", "scene_band": 1 if f > 0.33e6 else 0, "scene_fn_sat_hz": f,
                         "scene_weight": 0.5, "sci07_m": 1000.0, "epoch": "2015-01-05T00:00:00Z"})
    df = fl.prepare(pd.DataFrame(rows))
    out = fl.share_below_limits(df, {10: 0.55})
    d = {r["antenna_m"]: r["share_below"] for r in out}
    assert d[0] == pytest.approx(0.25) and d[10] == pytest.approx(0.5)        # 0.2 below the edge; 0.2 and 0.5 below 0.55
