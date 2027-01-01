"""Layer: support
WP: WP8
Claims: C3
Status: implemented
Requirements: SCI-15, SCI-22, SCI-23, SCI-24, MIS-10

Route two: a second spacecraft follows on the same ground track and looks at the same place again.  Two drawings in three dimensions.

Part one, the extended layer (``part="layer"``).  Node 1 sounds the layer under the track; node 2 comes 4.4 minutes later (the earliest phasing that MIS-10
allows, 2,006 km behind at 7.6 km/s) and sounds it again.  The tilt belongs to the place and is the same in both looks; the drift belongs to the
moment and shows as the change of height, ``z(x, t2) - z(x, t1) = w dt`` (TV equation ``eq:secondlook``).  Part two, the depletion walls
(``part="walls"``): the same pair of looks finds a plasma depletion twice, and the shift of its walls is its zonal drift, ``u = dx / dt``
(SCI-23), here 10 minutes apart, the long end of MIS-10.

What is schematic: the vertical axis is stretched (``ZEX``), the drift of the layer is drawn ``EXAG_DRIFT`` times larger and the depletion's
shift ``EXAG_X`` times larger than real, the depletion is a drawn shape, and the second node is drawn on the first one's track although the
Earth turns under it (28 km per minute at the equator; MIS-10 allows 140 km across track).  The numbers in the panels and the closing card are
the pinned simulation at 500 km (``wp6_startdefaults_route_two``, ``wp6_startdefaults_walls``, ``wp6_startdefaults_walls_exit``); at 900 km the
depletion-wall requirement is open (``wp7_p3_c3_walls_900km_*``).
"""

from __future__ import annotations

import math
import textwrap
from dataclasses import dataclass

import numpy as np

from tss.figures.illustrate import pins
from tss.figures.illustrate.common import (
    CASE_LAYER,
    canvas,
    chip,
    clamp01,
    craft,
    curtain,
    earth_patch,
    ease,
    foot_note,
    pub,
    panel,
    title_block,
    txt,
)
from tss.figures.scene3d import Camera, Frame, Scene, Theme

V_S_KMS = 7.6
DT1_MIN = 4.4
DT2_MIN = 10.0
SAT_KM = 500.0
ZEX = 2.3
EXAG_DRIFT = 6.0
EXAG_X = 5.0
W_MPS = 25.0  # the drift of the layer in the pinned route-two main case
TILT_DEG = 0.35
U_MPS = 100.0  # zonal drift of the drawn depletion (illustrative)
BUBBLE_W_KM = 420.0
XL, XR = -1500.0, 1500.0
DURATION_S = 56.0


def layer_shift_km(x: np.ndarray, t_s: float, *, exag: float = EXAG_DRIFT) -> np.ndarray:
    """Height of the layer above its first-look height: the tilt (the same in both looks) and the drift (drawn ``exag`` times larger)."""
    return np.asarray(x) * math.tan(math.radians(TILT_DEG)) + exag * W_MPS * t_s / 1e3


def bubble_factor(x: np.ndarray, h: np.ndarray, t_s: float) -> np.ndarray:
    """A density factor that is 0.1 inside a depletion and 1 outside, with steep walls and a base 40 km below the peak."""
    xc = 150.0 + EXAG_X * U_MPS * t_s / 1e3
    inside = 1.0 / (1.0 + np.exp((np.abs(np.asarray(x) - xc) - BUBBLE_W_KM / 2.0) / 14.0))
    up = 1.0 / (1.0 + np.exp(-(np.asarray(h) - 225.0) / 12.0))
    return 1.0 - 0.9 * inside * up


@dataclass
class R2State:
    part: str = "layer"  # layer | walls | card
    lead_x: float = XL  # along-track position of the leading node (km); the follower is d km behind
    follow: bool = True
    pass_no: int = 1  # walls: which of the two looks
    clock_s: float = 0.0
    headline: str = ""
    sub: str = ""
    cam_az_deg: float = 0.0
    inset: str = "height"  # which inset to show
    both_done: bool = False


def _timeline_layer(p: float) -> float:
    """Leading node position (km) for progress 0..1; it runs on until the follower has crossed the view."""
    d = V_S_KMS * DT1_MIN * 60.0
    return XL + (XR + d - XL) * p


def state_at(t: float) -> R2State:
    """The movie timeline (DURATION_S seconds)."""
    az = -10.0 + 18.0 * (t / DURATION_S)
    if t < 4.0:
        return R2State(lead_x=XL + 100.0, headline="Route two: a second look", sub="A second spacecraft follows the first along the same ground track, a few minutes behind.", cam_az_deg=az)
    if t < 24.0:
        p = clamp01((t - 4.0) / 19.0)
        return R2State(lead_x=_timeline_layer(p), headline="The same place, looked at twice",
                       sub="Tilt belongs to the place and is the same in both looks. Drift belongs to the moment, so it shows as a change of height between the looks.", cam_az_deg=az)
    if t < 44.0:
        q = (t - 24.0) / 20.0
        pass_no = 1 if q < 0.5 else 2
        p = clamp01((q if pass_no == 1 else q - 0.5) / 0.46)
        x = XL + (XR - XL) * ease(p)
        clock = 0.0 if pass_no == 1 else DT2_MIN * 60.0
        sub = ("First look: the spacecraft maps the walls of a plasma depletion, a region where the density is a tenth or less of its surroundings."
               if pass_no == 1 else
               f"{DT2_MIN:.0f} minutes later: the second spacecraft finds the same walls shifted. The shift divided by the time is the depletion's drift.")
        return R2State(part="walls", lead_x=x, follow=False, pass_no=pass_no, clock_s=clock, headline="Depletions: how fast do they drift?", sub=sub, cam_az_deg=az,
                       inset="walls", both_done=(pass_no == 2 and p > 0.98))
    return R2State(part="card", headline="What route two gives, and where it stops")


def _cam(az_deg: float, W: float, H: float, frame: Frame) -> Camera:
    az = math.radians(az_deg)
    eye = np.array([-1200.0 * math.sin(az), -4500.0 * math.cos(az), 2500.0])
    tgt = np.array([0.0, 0.0, 255.0 * ZEX])
    return Camera(eye=eye, target=tgt, fov_deg=27.0)


def draw_route_two(theme: Theme, st: R2State, *, size_in: tuple[float, float] = (12.8, 7.2), dpi: int = 100, still: bool = False):
    W, H = size_in
    fig = canvas(theme, W, H, dpi)
    if st.part == "card":
        _card(fig, theme)
        title_block(fig, theme, st.headline, "Pinned simulation results at 500 km; the same pairs of passes drawn in the figures before.")
        return fig
    fr = Frame()
    sc = Scene(_cam(st.cam_az_deg, W, H, fr), theme, zex=ZEX)
    earth_patch(sc, fr, (XL - 60, XR + 60), (-420, 420), n=60, grid_km=250.0)
    d_km = V_S_KMS * DT1_MIN * 60.0
    xs = np.linspace(XL, XR, 80)

    def ridge(x, t_s, exag=EXAG_DRIFT):
        return CASE_LAYER.hm_km + layer_shift_km(x, t_s, exag=exag)

    if st.part == "layer":
        t1, t2 = 0.0, DT1_MIN * 60.0
        x1, x2 = st.lead_x, st.lead_x - d_km
        # the curtain built by node 1 (first-look layer), up to its position
        xe = min(x1, XR)
        if xe > XL + 20:
            curtain(sc, fr, lambda S, C, Hh: CASE_LAYER.ne(Hh - layer_shift_km(S, t1)), (XL, xe), (95.0, 560.0), ns=max(int((xe - XL) / 40), 3), nh=36, alpha=0.9)
            m = xs <= xe
            sc.line(fr.xyz(xs[m], 0 * xs[m], ridge(xs[m], t1)), color=theme.accent, lw=2.4, bias=45)
        xe2 = min(x2, XR)
        if xe2 > XL + 20:
            m = xs <= xe2
            sc.line(fr.xyz(xs[m], 0 * xs[m], ridge(xs[m], t2)), color=theme.ink, lw=5.0, glow=False, bias=47)
            sc.line(fr.xyz(xs[m], 0 * xs[m], ridge(xs[m], t2)), color=theme.accent2, lw=2.6, bias=48)
            # the change of height at one place, once both looks have passed it
            xg = -700.0 if xe2 > -680 else None
            if xg is not None:
                a = fr.xyz(xg, 0, ridge(xg, t1))
                b = fr.xyz(xg, 0, ridge(xg, t2))
                sc.line(np.array([a, b]), color=theme.warn, lw=3.0, bias=60)
                sc.dots(np.array([a, b]), color=theme.warn, size_km=14, bias=70)
                sc.label(b, "the layer has risen: w × Δt\n(6.6 km for 25 m/s; drawn ×6)", dx=12, dy=18, color=theme.warn, size=9.5, weight="bold")
        for k, (xn, _col, lab) in enumerate(((x1, theme.accent, "node 1"), (x2, theme.accent2, "node 2"))):
            if XL - 80 <= xn <= XR + 80:
                craft(sc, fr.xyz(xn, 0, SAT_KM), size=4.5, dipole_km=0.0, body=theme.craft if k == 0 else theme.craft2, label=f"{lab}" + ("" if k == 0 else f", {DT1_MIN:.1f} min behind"))
        sc.label(fr.xyz(XL, -380, 0), "Earth's surface (to scale along the track; heights stretched ×2.3)", dx=0, dy=-8, color=theme.ink2, size=8.5)
        sc.label(fr.xyz(XL + 30, 0, ridge(XL + 30, t1)), "layer peak", dx=-6, dy=10, ha="right", color=theme.ink2, size=8.5)
    else:  # walls
        t_s = st.clock_s
        x = st.lead_x
        curtain(sc, fr, lambda S, C, Hh: CASE_LAYER.ne(Hh - layer_shift_km(S, 0.0, exag=0.0)) * bubble_factor(S, Hh, t_s), (XL, XR), (95.0, 560.0), ns=96, nh=36, alpha=0.9)
        # wall positions of this look, and the first look's as ghosts on the second
        xc1 = 150.0
        xc = 150.0 + EXAG_X * U_MPS * t_s / 1e3
        for xcx, c, a, tag in ((xc1, theme.muted, 0.9, "first look"), (xc, theme.accent if st.pass_no == 1 else theme.accent2, 1.0, "this look")):
            if st.pass_no == 1 and tag == "first look":
                continue
            for sgn in (-1, 1):
                xw = xcx + sgn * BUBBLE_W_KM / 2
                sc.line(fr.xyz(np.full(2, xw), np.zeros(2), np.array([225.0, 560.0])), color=c, lw=2.4, alpha=a, dash=(18, 10) if tag == "first look" else None, bias=45)
        sc.line(fr.xyz(np.array([xc1 + BUBBLE_W_KM / 2, xc + BUBBLE_W_KM / 2]), np.zeros(2), np.full(2, 575.0)), color=theme.warn, lw=3.0, bias=60) if st.both_done or st.pass_no == 2 else None
        if st.pass_no == 2:
            sc.label(fr.xyz(0.5 * (xc1 + xc) + BUBBLE_W_KM / 2, 0, 578.0), "wall shift = u × Δt\n(drawn ×5)", dx=0, dy=16, ha="center", color=theme.warn, size=9.5, weight="bold")
        sc.label(fr.xyz(xc, 0, 520.0), "plasma depletion", dx=0, dy=4, ha="center", color=theme.ink, size=9.5, weight="bold")
        craft(sc, fr.xyz(x, 0, SAT_KM), size=4.5, dipole_km=0.0, body=theme.craft if st.pass_no == 1 else theme.craft2,
              label="node 1" if st.pass_no == 1 else f"node 2, {DT2_MIN:.0f} min later")
        sc.label(fr.xyz(XL, -380, 0), "ground track  →", dx=0, dy=-8, color=theme.ink2, size=8.5)
    ax3 = fig.add_axes([0.0, 0.10, 0.64, 0.78], facecolor=theme.bg)
    sc.render(ax3, aspect=0.64 * W / (0.78 * H))

    # --- insets
    if st.inset == "walls" or st.part == "walls":
        _inset_walls(fig, theme, st)
    else:
        _inset_height(fig, theme, st)
    title_block(fig, theme, st.headline or "Route two", st.sub)
    chip(fig, theme, 0.02, 0.058, "SCHEMATIC GEOMETRY · DRIFT AND SHIFT DRAWN LARGER THAN REAL", color=theme.muted, size=7.6)
    pn = ", ".join(p.split("/")[2] for p in (pins.route_two()["pins"] + pins.walls()["pins"][:2]))
    foot_note(fig, theme, f"Layer: alpha-Chapman of the glance case, peak 260 km. Heights stretched ×{ZEX}, along-track to scale; 7.6 km/s, 500 km. Numbers in the panels: pins {pn} (500 km).",
              y=0.008, size=7.4)
    if st.part == "walls":
        if not still:
            txt(fig, 0.03, 0.115, f"t = {st.clock_s / 60:.0f} min", theme, size=14, weight="bold", color=theme.ink2)
    return fig


def _inset_height(fig, theme: Theme, st: R2State) -> None:
    r2 = pins.route_two()["shift"]
    a = panel(fig, (0.70, 0.56, 0.275, 0.29), theme, title="The height of the layer above one place")
    tt = np.array([0.0, DT1_MIN])
    z = np.array([260.0, 260.0 + W_MPS * DT1_MIN * 60.0 / 1e3])
    a.plot([0, 10], [260.0, 260.0 + W_MPS * 600.0 / 1e3], color=theme.muted, lw=1.0, ls="--")
    a.plot(tt, z, "o", color=theme.accent2, ms=8, zorder=5)
    a.plot(tt[:1], z[:1], "o", color=theme.accent, ms=8, zorder=6)
    a.text(0.15, 260.5, "look 1", color=theme.accent, fontsize=9)
    a.text(DT1_MIN + 0.15, z[1] - 0.9, "look 2", color=theme.accent2, fontsize=9)
    a.annotate("", xy=(DT1_MIN + 0.7, z[1]), xytext=(DT1_MIN + 0.7, z[0]), arrowprops=dict(arrowstyle="<->", color=theme.warn, lw=1.5))
    a.text(DT1_MIN + 0.95, 0.5 * (z[0] + z[1]), f"{z[1] - z[0]:.1f} km", color=theme.warn, fontsize=9.5, va="center", fontweight="bold")
    a.set_xlim(0, 10)
    a.set_ylim(258, 272)
    a.set_xlabel("time since the first look (min)", fontsize=9)
    a.set_ylabel("km", fontsize=9)
    a.text(0.2, 270.8, "slope = drift w  (25 m/s here)", color=theme.ink2, fontsize=8.5, va="top")
    b = panel(fig, (0.70, 0.13, 0.275, 0.30), theme, title=pub("How well route two measures the drift", "How well a second look measures the drift"))
    b.plot([p[0] for p in r2], [p[1] for p in r2], "-o", color=theme.accent2, lw=2.0, ms=5)
    for p in r2:
        b.text(p[0], p[1] * 1.28, f"{p[1]:.1f}", ha="center", fontsize=8.2, color=theme.ink)
    b.axhline(pins.SCI15_GOAL_MPS, color=theme.warn, lw=1.1, ls="--")
    b.text(8.8, pins.SCI15_GOAL_MPS * 1.1, pub("SCI-15 goal 50 m/s", "goal 50 m/s"), color=theme.warn, fontsize=8, ha="right")
    b.set_xscale("log")
    b.set_yscale("log")
    b.set_xticks([1, 2, 4.4, 8.7], ["1", "2", "4.4", "8.7"])
    b.minorticks_off()
    b.set_ylim(0.6, 120)
    b.set_xlabel("interval between the looks (min)", fontsize=9)
    b.set_ylabel("drift scatter (m/s)", fontsize=9)


def _inset_walls(fig, theme: Theme, st: R2State) -> None:
    w = pins.walls()
    a = panel(fig, (0.70, 0.56, 0.275, 0.29), theme, title="Where the entry wall is found (true scale)")
    shift_km = U_MPS * DT2_MIN * 60.0 / 1e3
    x = np.linspace(-80, 140, 300)
    def prof(x0):
        return 1.0 / (1.0 + np.exp(-(x - x0) / 6.0))

    a.plot(x, 1 - 0.9 * prof(0.0), color=theme.accent, lw=2.2, label="first look")
    if st.pass_no == 2:
        a.plot(x, 1 - 0.9 * prof(shift_km), color=theme.accent2, lw=2.2, label="10 min later")
        a.annotate("", xy=(shift_km, 0.5), xytext=(0, 0.5), arrowprops=dict(arrowstyle="<->", color=theme.warn, lw=1.6))
        a.text(shift_km / 2, 0.58, f"{shift_km:.0f} km", color=theme.warn, ha="center", fontsize=10, fontweight="bold")
    a.set_ylim(-0.05, 1.15)
    a.set_yticks([])
    a.set_xlabel("along-track position of the wall (km)", fontsize=9)
    a.set_ylabel("density", fontsize=9)
    a.legend(loc="center right", fontsize=8, labelcolor=theme.ink2, facecolor=theme.panel, edgecolor="none")
    a.text(-78, 1.1, f"a drift of {U_MPS:.0f} m/s moves it {shift_km:.0f} km in {DT2_MIN:.0f} min", color=theme.ink2, fontsize=8, va="top")
    b = panel(fig, (0.70, 0.13, 0.275, 0.30), theme, title="How well the walls give the drift (500 km)")
    dts = [4.4, 8.7, 10.0]
    b.plot(dts, [w["entry_500"][d] for d in dts], "-o", color=theme.muted, lw=1.8, ms=5, label="entry wall alone")
    b.plot(dts, [w["both_500"][d] for d in dts], "-o", color=theme.accent2, lw=2.2, ms=5, label="mean of both walls")
    for d in dts:
        b.text(d, w["both_500"][d] * 0.72, f"{w['both_500'][d]:.0f}", ha="center", fontsize=8, color=theme.accent2)
        b.text(d, w["entry_500"][d] * 1.12, f"{w['entry_500'][d]:.0f}", ha="center", fontsize=8, color=theme.ink2)
    b.axhline(pins.SCI23_THRESHOLD_MPS, color=theme.warn, lw=1.1, ls="--")
    b.text(6.2, pins.SCI23_THRESHOLD_MPS * 0.93, "SCI-23 threshold 50 m/s", color=theme.warn, fontsize=8, ha="center", va="top")
    b.set_yscale("log")
    b.set_xticks(dts, ["4.4", "8.7", "10"])
    b.set_xlim(4.0, 10.8)
    b.set_ylim(18, 220)
    b.set_xlabel("interval between the looks (min)", fontsize=9)
    b.set_ylabel("drift scatter (m/s)", fontsize=9)
    b.legend(loc="upper right", fontsize=8, labelcolor=theme.ink2, facecolor=theme.panel, edgecolor="none")


def _card(fig, theme: Theme) -> None:
    r2 = pins.route_two()["shift"]
    w = pins.walls()
    items = [
        ("Drift of an extended layer", f"Scatter of {r2[0][1]:.0f} m/s at 1 min, {r2[2][1]:.1f} m/s at 4.4 min, against the 50 m/s goal of SCI-15 (500 km, full simulated chain)."),
        ("Drift of a depletion", f"At 500 km the mean of both walls gives {w['both_500'][4.4]:.0f}, {w['both_500'][8.7]:.0f} and {w['both_500'][10.0]:.0f} m/s at 4.4, 8.7 and 10 min: the 50 m/s of SCI-23 is met from 8.7 min on smooth, rigid depletions."),
        ("Where it stops", f"At 900 km the entry-wall scatter is {min(v[10.0] for v in w['entry_900'].values()):.0f} to {max(v[4.4] for v in w['entry_900'].values()):.0f} m/s: SCI-23 and SCI-15 stay open. Measured profile shapes have not been tested."),
        ("What it asks of the mission", "A follower on the same ground track, 1 to 2 min behind for layers and 6.6 to 10 min (MIS-10) for depletion walls. The plane change costs about 110 to 170 m/s at 30° inclination."),
    ]
    y = 0.80
    for head, body in items:
        txt(fig, 0.06, y, head, theme, size=12, weight="bold", color=theme.accent2)
        txt(fig, 0.06, y - 0.07, "\n".join(textwrap.wrap(body, 120)), theme, size=10.5, va="center")
        y -= 0.175
    foot_note(fig, theme, "Pins: wp6_startdefaults_route_two, wp6_startdefaults_walls, wp6_startdefaults_walls_exit, wp7_p3_c3_walls_900km_{5,10,20}m_defaults; MIS-10 and the phasing cost from TV Chapter 8.", y=0.008, size=7.4)
