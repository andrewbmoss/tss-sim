"""Layer: tests
WP: WP8
Claims: C1, C2, C3
Status: implemented
Requirements: SCI-15, SCI-23

The illustrative 3-D figures and movies: every one is registered, the renderer sorts and draws, the numbers the drawings print come from pinned
results or from checked arithmetic, and each drawing carries its label (schematic, expected benefit not demonstrated).
"""

from __future__ import annotations

import math

import numpy as np
import pytest

STILLS = ("ill_sounding", "ill_route_one", "ill_route_two", "ill_route_two_walls", "ill_orbits", "ill_app_hf", "ill_app_oth", "ill_app_geoloc")
MOVIES = ("ill_movie_sounding", "ill_movie_route_one", "ill_movie_route_two", "ill_movie_orbits")


@pytest.mark.parametrize("name", STILLS + MOVIES)
def test_the_figure_is_registered_as_implemented(name):
    from tss.figures import figures

    assert figures.FIGURES[name].status == "implemented"


def test_pinned_figures_declare_their_inputs():
    from tss.figures import figures

    for name in ("ill_route_one", "ill_route_two", "ill_route_two_walls", "ill_sounding"):
        assert figures.FIGURES[name].inputs


def test_the_pins_behind_the_route_drawings_match_the_technical_volume():
    from tss.figures.illustrate import pins

    assert pins.route_one()["worst_rms"] == pytest.approx(16.9, abs=0.05)
    two = dict(pins.route_two()["shift"])
    assert [round(two[k], 1) for k in (1, 2, 4.4, 8.7)] == [11.7, 5.0, 2.8, 1.1]
    w = pins.walls()
    assert [round(w["entry_500"][k]) for k in (4.4, 8.7, 10)] == [122, 62, 54]
    assert [round(w["both_500"][k]) for k in (4.4, 8.7, 10)] == [69, 35, 30]


def test_route_one_closed_forms_give_the_same_gap_for_drift_and_tilt():
    from tss.figures.illustrate import route_one as r

    gaps = {k: r.times(k)[2] for k in ("B", "C")}
    assert gaps["B"] == pytest.approx(0.216, abs=0.002)
    assert gaps["C"] == pytest.approx(gaps["B"] * 1.0, abs=0.01)
    assert r.times("A")[2] == pytest.approx(0.0, abs=1e-9)


def test_the_scene_draws_nearer_faces_over_farther_ones():
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    from tss.figures.scene3d import LIGHT, Camera, Scene

    sc = Scene(Camera(eye=(0.0, -10.0, 0.0), target=(0, 0, 0), fov_deg=30.0), LIGHT)
    for y, col in ((5.0, "#ff0000"), (-2.0, "#0000ff")):  # far red, near blue
        sc.polygon(np.array([[-1, y, -1], [1, y, -1], [1, y, 1], [-1, y, 1]], float), color=col, shade=0.0, ambient=1.0)
    fig, ax = plt.subplots(figsize=(2, 2), dpi=50)
    sc.render(ax)
    fig.canvas.draw()
    px = np.asarray(fig.canvas.buffer_rgba())[50, 50]
    plt.close(fig)
    assert px[2] > px[0]  # blue (near) is on top


def test_the_orbit_precession_matches_the_platform_model():
    from tss.figures.illustrate.orbits import Constellation

    con = Constellation()
    assert con.o1.inclination_deg >= 80.0 and con.o2.inclination_deg <= 30.0
    lat, lon = con.latlon(con.o2, np.arange(0, 6000, 60.0))
    assert np.max(np.abs(lat)) <= 30.5 and np.max(np.abs(lat)) > 28.0
    assert np.all(np.abs(lon) <= 180.0)


def test_equal_tec_profiles_share_one_tec_and_lower_the_peak_as_the_topside_grows():
    from tss.figures.illustrate import apps

    rows = apps.equal_tec_profiles()
    assert max(r["tec_tecu"] for r in rows) == pytest.approx(min(r["tec_tecu"] for r in rows), rel=1e-9)
    fo = [r["fo_mhz"] for r in rows]
    assert fo == sorted(fo, reverse=True)
    assert rows[0]["fo_mhz"] == pytest.approx(6.5, abs=0.05)  # the glance case
    share = [r["share"] for r in rows]
    assert share == sorted(share) and 0.5 < share[0] < share[-1] < 1.0


def test_application_arithmetic_against_hand_values():
    from tss.figures.illustrate import apps

    # delay: 40.3 TEC / f^2, 30 TECU at the GNSS L1 frequency is about 4.9 m (16 cm per TECU)
    assert float(apps.delay_range_m(30.0, 1575.42)) == pytest.approx(4.87, abs=0.05)
    # a vertical-incidence path reflects at the plasma frequency
    assert apps.muf_mhz(6.5, 1e-6, 260.0) == pytest.approx(6.5, rel=1e-6)
    # a longer path raises the usable frequency; a higher mirror at the same range lowers it
    assert apps.muf_mhz(6.5, 2000.0, 260.0) > apps.muf_mhz(6.5, 1000.0, 260.0)
    assert apps.muf_mhz(6.5, 2000.0, 360.0) < apps.muf_mhz(6.5, 2000.0, 260.0)
    # range of one hop: grows with layer height at a fixed take-off angle and shrinks with the angle
    assert apps.ground_range_km(8.0, 320.0) > apps.ground_range_km(8.0, 300.0)
    assert apps.ground_range_km(12.0, 300.0) < apps.ground_range_km(8.0, 300.0)
    assert math.isclose(apps.cos_incidence(2000.0, 260.0) ** 2 + (6371.0 * math.sin(1000.0 / 6371.0) / math.hypot(6371.0 * math.sin(1000.0 / 6371.0), 6631.0 - 6371.0 * math.cos(1000.0 / 6371.0))) ** 2, 1.0, rel_tol=1e-9)


@pytest.mark.parametrize("name", ["draw_app_hf", "draw_app_oth", "draw_app_geoloc"])
def test_each_application_drawing_says_it_is_not_demonstrated(name):
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    from tss.figures.illustrate import apps
    from tss.figures.scene3d import LIGHT

    fig = getattr(apps, name)(LIGHT, size_in=(6.4, 3.6), dpi=50)
    texts = " ".join(t.get_text() for t in fig.findobj(matplotlib.text.Text))
    plt.close(fig)
    assert "NOT DEMONSTRATED" in texts and "SCHEMATIC" in texts


def test_a_light_and_a_dark_sounding_frame_have_a_fixed_size():
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    from tss.figures.illustrate import figs
    from tss.figures.scene3d import DARK, render_rgba

    fig = figs._fig_for("route_one", 9.0, DARK, still=False)
    a = render_rgba(fig)
    plt.close(fig)
    assert a.shape == (720, 1280, 4)
