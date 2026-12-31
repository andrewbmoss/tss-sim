"""Layer: support
WP: WP8
Claims: C1, C2, C3
Status: implemented
Requirements: SCI-01, SCI-10, SCI-11, SCI-12, SCI-15, SCI-22, SCI-23, SCI-24, SCI-26, MIS-02, MIS-03, MIS-07, MIS-10

Registered illustrative figures and movies: ``tss figure ill_<name>``.

Eight stills (light page, PDF and PNG, for the Technical Volume) and four movies (dark page, H.264 MP4, for talks).  All of them are
drawings for readers who are not specialists.  Where a drawing prints a number it comes from a pinned result (``illustrate.pins``) or from a
calculation that the figure itself labels; every drawing says what is schematic.  Movies need an encoder: ffmpeg when there is one, else
MATLAB's ``VideoWriter``, else an animated GIF (see ``scene3d.encode_movie``).  Frames are drawn in worker processes.
"""

from __future__ import annotations

import os
import tempfile
from collections.abc import Callable
from pathlib import Path

from tss.figures.figures import register_figure
from tss.figures.glance_limits import _R1_BUDGET, _WALLS_500, _WALLS_900, _WALLS_EXIT_500
from tss.figures.glance_perf import _SD_ROUTE_TWO

STILLS = ("ill_sounding", "ill_route_one", "ill_route_two", "ill_route_two_walls", "ill_orbits", "ill_app_hf", "ill_app_oth", "ill_app_geoloc")
MOVIES = {
    "ill_movie_sounding": ("sounding", 34.0),
    "ill_movie_route_one": ("route_one", 44.0),
    "ill_movie_route_two": ("route_two", 56.0),
    "ill_movie_orbits": ("orbits", 40.0),
}
FPS = 20
SIZE_IN = (12.8, 7.2)
DPI = 100

_CASE = None
_CON = None


def _case():
    global _CASE
    if _CASE is None:
        from tss.figures.illustrate.sounding import CaseData

        _CASE = CaseData()
    return _CASE


def _con():
    global _CON
    if _CON is None:
        from tss.figures.illustrate.orbits import Constellation

        _CON = Constellation()
    return _CON


def _fig_for(kind: str, t: float, theme, *, still: bool):
    if kind == "sounding":
        from tss.figures.illustrate import sounding as m

        return m.draw_sounding(theme, _case(), m.state_at(t, _case()), size_in=SIZE_IN, dpi=DPI, still=still)
    if kind == "route_one":
        from tss.figures.illustrate import route_one as m

        return m.draw_route_one(theme, m.state_at(t), size_in=SIZE_IN, dpi=DPI, still=still)
    if kind == "route_two":
        from tss.figures.illustrate import route_two as m

        return m.draw_route_two(theme, m.state_at(t), size_in=SIZE_IN, dpi=DPI, still=still)
    if kind == "orbits":
        from tss.figures.illustrate import orbits as m

        return m.draw_orbits(theme, m.state_at(t), _con(), size_in=SIZE_IN, dpi=DPI, still=still)
    raise KeyError(kind)


def _save(fig, out: Path, name: str, theme) -> list[Path]:
    from tss.figures import style

    return style.savefig(fig, Path(out) / name, formats=("pdf", "png"))


def _still(name: str, kind: str, t: float, out: Path) -> list[Path]:
    import matplotlib.pyplot as plt

    from tss.figures.scene3d import LIGHT

    fig = _fig_for(kind, t, LIGHT, still=True)
    paths = _save(fig, out, name, LIGHT)
    plt.close(fig)
    return paths


# -- stills ---------------------------------------------------------------------------------------------------------------------------


def _still_state(name: str, kind: str, st, out: Path) -> list[Path]:
    import matplotlib.pyplot as plt

    from tss.figures.illustrate import route_two as m
    from tss.figures.scene3d import LIGHT

    assert kind == "route_two"
    fig = m.draw_route_two(LIGHT, st, size_in=SIZE_IN, dpi=DPI, still=True)
    paths = _save(fig, out, name, LIGHT)
    plt.close(fig)
    return paths


@register_figure(
    "ill_sounding",
    description="Illustration: how the topside sounder works. A pulse leaves the satellite, reflects where the plasma frequency equals the sweep frequency and returns; the sweep builds an ionogram and the processing turns it into a density profile (the at-a-glance case at 500 km).",
    inputs=("data/reference/glance_case",),
    status="implemented",
    produced_by="stored simulation glance_case",
)
def _fig_sounding(out: Path, *, source=None) -> list[Path]:
    return _still("ill_sounding", "sounding", 30.0, out)


@register_figure(
    "ill_route_one",
    description="Illustration: route one. A single satellite passing a facet reads a tilt as a drift (the facet's echo peaks 0.218 s early, the same as 25 m/s of drift); the closing panel shows the pinned worst-case RMS of 16.9 m/s at 500 km.",
    inputs=(_R1_BUDGET,),
    status="implemented",
    produced_by="closed forms of TV sec:c3sep and the pinned run wp5_route_one_follow",
)
def _fig_route_one(out: Path, *, source=None) -> list[Path]:
    return _still("ill_route_one", "route_one", 29.5, out)


@register_figure(
    "ill_route_two",
    description="Illustration: route two on an extended layer. A follower on the same ground track, 4.4 minutes behind, sees the layer height change by w times dt; the change is the drift (pinned scatter 11.7 to 1.1 m/s for 1 to 8.7 minutes at 500 km).",
    inputs=(_SD_ROUTE_TWO,),
    status="implemented",
    produced_by="closed form of TV sec:c3second and the pinned run wp6_startdefaults_route_two",
)
def _fig_route_two(out: Path, *, source=None) -> list[Path]:
    from tss.figures.illustrate import route_two as m

    st = m.R2State(lead_x=1400.0, headline="The same place, looked at twice",
                   sub="Tilt belongs to the place and is the same in both looks. Drift belongs to the moment, so it shows as a change of height between the looks.",
                   cam_az_deg=0.0)
    return _still_state("ill_route_two", "route_two", st, out)


@register_figure(
    "ill_route_two_walls",
    description="Illustration: route two on the walls of a depletion. The same wall seen 10 minutes later has moved; the shift is the drift (pinned entry-edge scatter 122, 62 and 54 m/s for 4.4, 8.7 and 10 minutes at 500 km against SCI-23).",
    inputs=(_WALLS_500, _WALLS_EXIT_500, *(p for _, p in _WALLS_900)),
    status="implemented",
    produced_by="pinned depletion-wall study (WP5 P6c)",
)
def _fig_route_two_walls(out: Path, *, source=None) -> list[Path]:
    from tss.figures.illustrate import route_two as m

    st = m.R2State(part="walls", lead_x=1000.0, follow=False, pass_no=2, clock_s=m.DT2_MIN * 60.0, headline="Depletions: how fast do they drift?",
                   sub=f"{m.DT2_MIN:.0f} minutes after the first look, the second spacecraft finds the same walls shifted. The shift divided by the time is the depletion's drift.",
                   cam_az_deg=0.0, inset="walls", both_done=True)
    return _still_state("ill_route_two_walls", "route_two", st, out)


@register_figure(
    "ill_orbits",
    description="Illustration: the two orbit classes. O1 (80 degrees) covers every latitude, O2 (30 degrees) stays on the belt where depletions form; the evening sector 18 to 03 h local time and the weeks O2 needs to sample every local time.",
    inputs=(),
    status="implemented",
    produced_by="tss.platform.orbits (circular orbit with J2 precession)",
)
def _fig_orbits(out: Path, *, source=None) -> list[Path]:
    import matplotlib.pyplot as plt

    from tss.figures.illustrate.orbits import OrbitState, draw_orbits
    from tss.figures.scene3d import LIGHT

    st = OrbitState(t_h=9.0, headline="Two orbits, two jobs",
                    sub="O1 is nearly polar and sees every latitude. O2 stays within 30° of the equator, where the evening depletions form.")
    fig = draw_orbits(LIGHT, st, _con(), size_in=SIZE_IN, dpi=DPI, still=True)
    paths = _save(fig, out, "ill_orbits", LIGHT)
    plt.close(fig)
    return paths


def _app_still(name: str, fn_name: str, out: Path) -> list[Path]:
    import matplotlib.pyplot as plt

    from tss.figures.illustrate import apps
    from tss.figures.scene3d import LIGHT

    fig = getattr(apps, fn_name)(LIGHT, size_in=SIZE_IN, dpi=DPI)
    paths = _save(fig, out, name, LIGHT)
    plt.close(fig)
    return paths


@register_figure(
    "ill_app_hf",
    description="Illustration, expected benefit not demonstrated: HF communications. Three topside shapes with one TEC give foF2 of 6.5, 5.4 and 4.6 MHz and highest usable frequencies of 20.2, 16.8 and 14.3 MHz on a 2000 km path (a calculation, not a result).",
    inputs=(),
    status="implemented",
    produced_by="illustrate.apps.draw_app_hf (calculation for illustration)",
)
def _fig_app_hf(out: Path, *, source=None) -> list[Path]:
    return _app_still("ill_app_hf", "draw_app_hf", out)


@register_figure(
    "ill_app_oth",
    description="Illustration, expected benefit not demonstrated: over-the-horizon radar. A layer height 20 km off moves a target about 110 km in ground range at an 8 degree take-off (a calculation, not a result).",
    inputs=(),
    status="implemented",
    produced_by="illustrate.apps.draw_app_oth (calculation for illustration)",
)
def _fig_app_oth(out: Path, *, source=None) -> list[Path]:
    return _app_still("ill_app_oth", "draw_app_oth", out)


@register_figure(
    "ill_app_geoloc",
    description="Illustration, expected benefit not demonstrated: RF geolocation. The excess group range through the ionosphere is 40.3 TEC / f^2, tens of kilometres at 10 MHz and about 1.4 m at GNSS L1 for 8.5 TECU, and most of the TEC lies above the F2 peak (a calculation, not a result).",
    inputs=(),
    status="implemented",
    produced_by="illustrate.apps.draw_app_geoloc (calculation for illustration)",
)
def _fig_app_geoloc(out: Path, *, source=None) -> list[Path]:
    return _app_still("ill_app_geoloc", "draw_app_geoloc", out)


# -- movies ---------------------------------------------------------------------------------------------------------------------------


def _render_chunk(args: tuple[str, list[int], float, str]) -> int:
    """Worker: draw the frames ``idx`` of movie ``kind`` at ``fps`` into ``frame_dir``."""
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    from tss.figures.scene3d import DARK

    kind, idx, fps, frame_dir = args
    for i in idx:
        fig = _fig_for(kind, i / fps, DARK, still=False)
        with matplotlib.rc_context({"savefig.bbox": "standard"}):  # a tight box would change the frame size
            fig.savefig(Path(frame_dir) / f"f{i:05d}.png", facecolor=DARK.bg, dpi=DPI)
        plt.close(fig)
    return len(idx)


def render_movie(name: str, out: Path, *, fps: int = FPS, workers: int | None = None, keep_frames: str | None = None) -> Path:
    """Draw every frame of one movie in worker processes and encode it; returns the path written."""
    from concurrent.futures import ProcessPoolExecutor

    from tss.figures.scene3d import encode_movie

    kind, dur = MOVIES[name]
    n = int(round(dur * fps))
    workers = workers or max(1, min(8, (os.cpu_count() or 2) - 1))
    with tempfile.TemporaryDirectory() as td:
        fdir = keep_frames or td
        Path(fdir).mkdir(parents=True, exist_ok=True)
        blocks = [list(range(i, min(i + 8, n))) for i in range(0, n, 8)]
        jobs = [(kind, b, float(fps), str(fdir)) for b in blocks]
        if workers == 1:
            for j in jobs:
                _render_chunk(j)
        else:
            with ProcessPoolExecutor(max_workers=workers) as ex:
                list(ex.map(_render_chunk, jobs))
        target = Path(out) / f"{name}.mp4"
        how = encode_movie(str(fdir), str(target), fps=fps)
    print(f"{name}: {n} frames at {fps} fps, encoded with {how}")
    return target if target.exists() else target.with_suffix(".gif")


def _movie_fn(name: str) -> Callable[..., list[Path]]:
    def _draw(out: Path, *, source=None) -> list[Path]:
        return [render_movie(name, Path(out))]

    return _draw


_MOVIE_TEXT = {
    "ill_movie_sounding": "Illustration movie (34 s): a pulse, a sweep, an ionogram and the retrieved profile for the at-a-glance case at 500 km.",
    "ill_movie_route_one": "Illustration movie (44 s): route one, a single pass over a facet; drift and tilt look alike; the pinned result at 500 km.",
    "ill_movie_route_two": "Illustration movie (56 s): route two, a follower on the same track; layer drift from the height change and depletion walls from their shift; pinned results at 500 km.",
    "ill_movie_orbits": "Illustration movie (40 s): one day of O1 and O2 on the globe with the evening 18 to 03 h belt and the local-time drift of O2.",
}
for _name in MOVIES:
    register_figure(
        _name,
        description=_MOVIE_TEXT[_name],
        inputs=(),
        status="implemented",
        produced_by="illustrate.figs.render_movie (frames drawn here, encoded by ffmpeg, MATLAB or Pillow)",
    )(_movie_fn(_name))
