"""The ground-to-ground tracer, the profile shape measures and the readers of the link figures."""

from __future__ import annotations

import math

import numpy as np

from tss.figures import link_figures as lf
from tss.l1_propagation import oblique_ground as og
from tss.studies import topside_bottomside_link as tbl


def _chapman(fo_mhz: float = 8.0, hm_km: float = 300.0, scale_km: float = 60.0) -> og.GroundProfile:
    alt = np.arange(60.0, 1200.0, 1.0)
    z = (alt - hm_km) / scale_km
    ne = (fo_mhz * 1e6) ** 2 / 80.6 * np.exp(0.5 * (1.0 - z - np.exp(-z)))
    return og.GroundProfile(alt, ne)


def test_profile_peak():
    p = _chapman()
    assert abs(p.fo_mhz - 8.0) < 0.02
    assert abs(p.hm_km - 300.0) <= 1.0


def test_muf_scales_with_the_critical_frequency():
    """Scaling the density by s^2 scales every plasma frequency by s, so the geometry at s times the frequency is the same: MUF is proportional to foF2."""
    a, b = _chapman(6.0), _chapman(9.0)
    ma = float(og.muf_mhz(a, 2000.0)[0])
    mb = float(og.muf_mhz(b, 2000.0)[0])
    assert math.isclose(mb / ma, 1.5, rel_tol=0.01)


def test_muf_grows_with_range_and_beats_the_critical_frequency():
    p = _chapman()
    m = og.muf_mhz(p, np.array([1000.0, 2000.0, 3000.0]))
    assert m[0] > p.fo_mhz and np.all(np.diff(m) > 0)
    # the reference values of this profile, checked against PHaRLAP raytrace_3d to within 0.13 per cent in range
    assert abs(m[1] - 19.84) < 0.4


def test_low_ray_lands_where_asked_and_reflects_in_the_f_region():
    p = _chapman()
    f = 0.85 * float(og.muf_mhz(p, 2000.0)[0])
    ray = og.low_ray_for(p, f, 2000.0)
    assert ray is not None
    assert abs(ray["ground_km"] - 2000.0) < 5.0
    assert ray["h_turn_km"] >= og.F_REGION_MIN_KM
    assert ray["group_km"] > ray["ground_km"]


def test_shape_metrics_of_a_chapman_layer():
    alt = np.arange(100.0, 1000.0, 1.0)
    z = (alt - 300.0) / 60.0
    ne = 1e12 * np.exp(0.5 * (1.0 - z - np.exp(-z)))
    s = tbl.shape_metrics(alt, ne)
    assert abs(s["hmf2_km"] - 300.0) <= 1.0
    assert s["bot_half_km"] > 0 and s["top_half_km"] > s["bot_half_km"]  # a Chapman layer is thicker above its peak than below


def test_correlation_needs_five_pairs_and_finds_a_line():
    x = np.arange(20.0)
    c = tbl.correlation(x, 2 * x + 1)
    assert c["n"] == 20 and math.isclose(c["pearson"], 1.0, abs_tol=1e-9)
    assert math.isnan(tbl.correlation(x[:4], x[:4])["pearson"])
    y = x.copy()
    y[3] = np.nan
    assert tbl.correlation(x, y)["n"] == 19


def _fixture() -> dict:
    def block(rms: float) -> dict:
        return {o: {"n": 10, "rms": rms, "median_abs": rms, "p90_abs": rms, "bias": 0.0} for o, _, _ in lf.OBSERVABLES}

    by = {"reference": {r: block(10.0) for r in lf.RANGES}}
    for f in lf.DOSE_F:
        for h in lf.DOSE_H:
            by[f"upd_f{f}_h{h}"] = {r: block(2.0 + 0.2 * f + 0.1 * h) for r in lf.RANGES}
    return {
        "by_scenario": by,
        "peak_removal": {r: {o: {"removed_share_of_variance": 0.9} for o, _, _ in lf.OBSERVABLES} for r in lf.RANGES},
        "sensitivity": {k: {r: block(1.0) for r in lf.RANGES} for k, _ in lf.PERTURBATIONS},
    }


def test_figure_readers():
    s = _fixture()
    assert lf.peak_share(s)["2000"]["muf_pct"] == 0.9
    g = lf.dose_grid(s, "muf_pct")
    assert g[(0, 0)] == 2.0 and math.isclose(g[(20, 40)], 10.0)
    assert lf.reference_rms(s, "reg_el_km") == 10.0
    assert set(lf.response_medians(s, "muf_pct")) == {k for k, _ in lf.PERTURBATIONS}


def test_figures_are_registered():
    from tss.figures.figures import FIGURES

    for name in ("link_peak_share", "link_update_dose", "link_isr_check"):
        assert FIGURES[name].status == "implemented"
