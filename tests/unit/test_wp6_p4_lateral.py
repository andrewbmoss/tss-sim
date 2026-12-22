"""The lateral-deviation study (WP6 P4): its tables, the PHaRLAP comparison and one Chapman case."""

from __future__ import annotations

import csv
import math
from pathlib import Path

import numpy as np
import pytest

from tss.studies import wp6_p4_lateral as st

REPO = Path(__file__).resolve().parents[2]
PIN = REPO / "data" / "reference" / "wp6_p4_lateral"


def test_list_options_from_the_command_line():
    assert st.as_list(None) == []
    assert st.as_list("[smoke, mid_day_max]") == ["smoke", "mid_day_max"]


def _row(profile, lat, mode, along, inc):
    return {"profile": profile, "lat_deg": lat, "mode": mode, "along_m": along, "inclination_deg": inc}


def test_the_table_takes_the_median_over_levels_then_over_profiles_and_the_deepest_largest():
    rows = []
    for prof, scale in (("a", 1.0), ("b", 3.0)):
        for _k, v in enumerate((-10.0e3, -20.0e3, -30.0e3)):
            rows.append(_row(prof, 40.0, "O", v * scale, 55.0))
    t = [r for r in st.by_latitude(rows) if r["mode"] == "O"][0]
    assert t["median_over_levels_median_km"] == pytest.approx(40.0)         # medians 20 and 60 km
    assert t["median_over_levels_max_km"] == pytest.approx(60.0)
    assert t["deepest_max_km"] == pytest.approx(90.0) and t["deepest_median_km"] == pytest.approx(60.0)
    assert t["direction"] == "equatorward"
    south = st.by_latitude([_row("a", -40.0, "O", +20.0e3, -55.0)])[0]
    assert south["direction"] == "equatorward"
    assert st.by_latitude([_row("a", 40.0, "X", +5.0e3, 55.0)])[0]["direction"] == "poleward"


def test_the_gradient_table_is_the_ordinary_offset_times_the_tangent():
    tab = [{"lat_deg": 40.0, "mode": "O", "inclination_deg": 55.0, "median_over_levels_median_km": 20.0, "deepest_max_km": 50.0},
           {"lat_deg": 40.0, "mode": "X", "inclination_deg": 55.0, "median_over_levels_median_km": 9.0, "deepest_max_km": 20.0}]
    g = st.gradient_table(tab)
    assert len(g) == 1                                              # the extraordinary rows have no row
    assert g[0]["median_m_3deg"] == pytest.approx(20.0e3 * math.tan(math.radians(3.0)))
    assert g[0]["deepest_max_m_0.5deg"] == pytest.approx(50.0e3 * math.tan(math.radians(0.5)))


@pytest.mark.slow
def test_one_chapman_truth_gives_signed_offsets_of_the_stated_sizes():
    rows = st.chapman_case(next(iter(__import__("tss.studies.wp4_campaign", fromlist=["x"]).PROFILES)), 40.0, 4)
    ok = [r for r in rows if r.get("status") == "ok"]
    assert ok, rows
    o = [r["along_m"] for r in ok if r["mode"] == "O"]
    x = [r["along_m"] for r in ok if r["mode"] == "X"]
    assert all(v < 0.0 for v in o) and all(v > 0.0 for v in x)       # a spacecraft in the northern hemisphere
    assert max(abs(v) for v in o) < 80.0e3 and max(abs(v) for v in x) < 40.0e3


def _pinned_or_skip():
    if not (PIN / "wp6p4_lateral_rays_iri2020_r12-105.csv").is_file():
        pytest.skip("the pinned PHaRLAP files are not in data/reference/wp6_p4_lateral")


def test_the_pinned_rays_agree_with_the_analytic_offset_where_the_ionosphere_is_uniform():
    """The deviation of the ray, with IRI's horizontal gradients taken out, within 10 % of PHaRLAP at all three cases."""
    _pinned_or_skip()
    rows = st.pharlap_check(PIN, st.PHARLAP_TAG)
    hom = [r for r in rows if r["variant"] == "homogeneous"]
    assert len(hom) == 24 and {r["case"] for r in hom} == {1, 2, 3}
    for r in hom:
        assert abs(r["ratio"] - 1.0) <= st.TOLERANCE, r
        assert r["return_error_m"] < 2.0e3                            # the traced ray comes back to where it started
    # the same sign as the trace: equatorward for the ordinary wave, poleward for the extraordinary
    for r in hom:
        assert (r["pharlap_north_m"] < 0.0) == (r["mode"] == "O") and (r["analytic_north_m"] < 0.0) == (r["mode"] == "O")
    # without the curvature of the shells the sum is 6 to 11 % long: the reason for the weighting
    assert all(1.05 < r["flat_ratio"] < 1.12 for r in hom)


def test_the_pinned_gradient_shift_is_reported_and_is_the_size_of_the_offset():
    _pinned_or_skip()
    rows = st.pharlap_check(PIN, st.PHARLAP_TAG)
    iri = [r for r in rows if r["variant"] == "iri3d"]
    assert iri and all(math.isfinite(r["gradient_shift_north_m"]) for r in iri)
    summary = st.pharlap_summary(rows)
    assert {s["variant"] for s in summary} == {"homogeneous", "iri3d"}
    # IRI's own gradients move the reflection point by kilometres: comparable with the magnetic offset itself
    assert max(s["gradient_shift_max_km"] for s in summary if s["variant"] == "iri3d") > 1.0


def test_the_pinned_table_has_the_sizes_the_budden_review_gave():
    _pinned_or_skip()
    with (PIN / "wp6_p4_lateral_by_latitude.csv").open(encoding="utf-8", newline="") as fh:
        rows = list(csv.DictReader(fh))
    o = [float(r["deepest_max_km"]) for r in rows if r["mode"] == "O"]
    x = [float(r["deepest_max_km"]) for r in rows if r["mode"] == "X"]
    assert 30.0 < max(o) < 60.0 and 15.0 < max(x) < 30.0
    assert all(r["direction"] == "equatorward" for r in rows if r["mode"] == "O")
    assert all(r["direction"] == "poleward" for r in rows if r["mode"] == "X")
    assert np.isfinite(o).all()
