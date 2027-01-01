"""Layer: support
WP: WP8
Claims: C3
Status: implemented
Requirements: SCI-15, SCI-22

Route one: one spacecraft passes one compact scatterer.  A three-dimensional picture of the geometry beside the two traces it makes.

The closed forms are those of the Technical Volume (section ``sec:c3sep``, equations ``eq:antisym`` and ``eq:driftterm``) in the free-space
limit, with the numbers of the TV figure ``c3sep``: apparent range 500 km, 5 MHz, 7.6 km/s, a 2 km facet.  The Doppler line has a known slope,
``v_s^2 / P' = 115.5 m/s per s``; the echo power peaks when the spacecraft crosses the facet's normal; drift lifts the Doppler line by a constant.
A facet tilted by 0.19 degrees and a drift of 25 m/s both put the power peak 0.22 s from the zero crossing, which is the limit of the method.

What is schematic: the along-track distances are stretched (the pass of +/-1.6 s is only +/-12 km), the plate is drawn far larger than 2 km and
its tilt is the one that the stretched picture implies, and the plasma between the spacecraft and the facet is not drawn.  The error figures in
the closing card are the pinned simulation (``wp5_route_one_follow``), measured at 500 km only.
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
    ease,
    foot_note,
    pub,
    panel,
    title_block,
    txt,
)
from tss.figures.scene3d import Camera, Frame, Scene, Theme

H_SAT_KM = 500.0  # apparent range of the TV figure c3sep
V_S_KMS = 7.6
F_MHZ = 5.0
SLOPE_MPS_PER_S = (V_S_KMS * 1e3) ** 2 / (H_SAT_KM * 1e3)  # v_s^2 / P', 115.5 m/s per s
LOBE_S = 1.0  # half width of the echo-power lobe of a 2 km facet (TV c3sep; G2 concept figures)
TILT_DEG = 0.19
DRIFT_MPS = 25.0
XS = 6.0  # along-track stretch of the drawing
FACET_ALT_KM = 300.0
DURATION_S = 44.0

SCEN = {
    "A": dict(tilt=0.0, drift=0.0, name="A. A flat facet, nothing moving", read="power peak and zero crossing coincide: drift 0 m/s"),
    "B": dict(tilt=0.0, drift=DRIFT_MPS, name="B. A flat facet, plasma drifting at 25 m/s", read="zero crossing 0.22 s after the power peak: drift 25 m/s"),
    "C": dict(tilt=TILT_DEG, drift=0.0, name="C. A facet tilted by 0.19°, nothing moving", read="zero crossing 0.22 s after the power peak: drift 25 m/s that is not there"),
}


def times(sc: str) -> tuple[float, float, float]:
    """(power peak, zero crossing, gap) in seconds of one scenario; the overflight is at t = 0."""
    s = SCEN[sc]
    x_pk_km = H_SAT_KM * math.tan(math.radians(s["tilt"]))
    t_pk = -x_pk_km / V_S_KMS
    t_zc = s["drift"] / SLOPE_MPS_PER_S
    return t_pk, t_zc, t_zc - t_pk


def curves(sc: str, t: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    t_pk, t_zc, _ = times(sc)
    p = np.sinc((t - t_pk) / LOBE_S) ** 2
    v = -SLOPE_MPS_PER_S * (t - t_zc)
    return p, v


@dataclass
class R1State:
    scen: str = "A"
    t: float = 0.0  # seconds from overflight
    headline: str = ""
    sub: str = ""
    card: bool = False
    t_max_shown: float = 99.0


def state_at(tm: float) -> R1State:
    """The movie timeline (DURATION_S seconds)."""
    def sweep(a, b, tt):
        return -1.6 + 3.2 * ease(clamp01((tt - a) / (b - a)))

    if tm < 3.5:
        return R1State("A", -1.6, "Route one: one spacecraft, one pass", "The spacecraft flies over a small, mirror-like patch of plasma (a compact facet) and watches how its echo changes.")
    if tm < 14.0:
        return R1State("A", sweep(3.5, 12.0, tm), "A. A flat facet, nothing moving",
                       "The echo is strongest when the spacecraft looks straight along the facet's normal. For a flat facet that is overhead, where the Doppler shift is zero.")
    if tm < 25.0:
        return R1State("B", sweep(14.0, 22.5, tm), "B. The plasma drifts at 25 m/s",
                       "Drift lifts the whole Doppler line. The power peak stays overhead, but the zero crossing arrives 0.22 s later: that gap measures the drift.")
    if tm < 36.0:
        return R1State("C", sweep(25.0, 33.5, tm), "C. The facet is tilted by only 0.19°",
                       "A tilted facet turns the power peak earlier and leaves the same 0.22 s gap. The method cannot tell the two apart: tilt becomes false drift.")
    return R1State("C", 1.6, "What route one gives, and where it stops", "", card=True)


def draw_route_one(theme: Theme, st: R1State, *, size_in: tuple[float, float] = (12.8, 7.2), dpi: int = 100, still: bool = False):

    W, H = size_in
    fig = canvas(theme, W, H, dpi)
    fr = Frame()
    sc_id = st.scen
    spec = SCEN[sc_id]
    t_pk, t_zc, gap = times(sc_id)
    tt = np.linspace(-1.6, 1.6, 400)
    p_all, v_all = curves(sc_id, tt)

    if st.card:
        _card(fig, theme, W, H)
        title_block(fig, theme, st.headline, "")
        return fig

    # --- 3-D scene
    cam = Camera(eye=(-120.0, -880.0, 640.0), target=(0.0, 0.0, 385.0), fov_deg=24.0)
    sc = Scene(cam, theme)
    # the F region as a pale sheet
    s = np.linspace(-130, 130, 14)
    c = np.linspace(-110, 110, 10)
    S, C = np.meshgrid(s, c)
    P = fr.xyz(S, C, CASE_LAYER.hm_km)
    sc.surface(P[..., 0], P[..., 1], P[..., 2], color=np.append(np.array([0.30, 0.45, 0.75]) if theme.name == "dark" else np.array([0.55, 0.70, 0.92]), 0.35),
               shade=0.0, alpha=1.0)
    # the orbit track
    xs = np.linspace(-130, 130, 40)
    sc.line(fr.xyz(xs, 0 * xs, H_SAT_KM), color=theme.ink2, lw=1.0, alpha=0.8, dash=(8, 6), glow=False)
    sc.label(fr.xyz(125, 0, H_SAT_KM), "orbit track  →", dx=0, dy=12, ha="right", color=theme.ink2, size=9)
    # the facet: a small plate whose normal points at the spacecraft position of the power peak
    x_pk = V_S_KMS * t_pk * XS
    fpos = fr.xyz(0.0, 0.0, FACET_ALT_KM)
    nrm = fr.xyz(x_pk, 0.0, H_SAT_KM) - fpos
    nrm = nrm / np.linalg.norm(nrm)
    u = np.cross(nrm, [0, 1, 0])
    u /= np.linalg.norm(u)
    w = np.cross(nrm, u)
    a = 22.0
    quad = np.array([fpos + a * (-u - 0.6 * w), fpos + a * (u - 0.6 * w), fpos + a * (u + 0.6 * w), fpos + a * (-u + 0.6 * w)])
    sc.polygon(quad, color=theme.accent2, alpha=1.0, shade=0.5, edge=theme.ink, lw=0.8, bias=-5)
    sc.line(np.array([fpos, fpos + nrm * 95]), color=theme.accent2, lw=1.2, alpha=0.9, dash=(6, 4), bias=20)
    sc.label(fpos + nrm * 98, "facet's normal", dx=4, dy=4, color=theme.accent2, size=9)
    sc.label(fpos, "compact facet", dx=-22, dy=-18, ha="right", color=theme.ink, size=9.5, weight="bold")
    if spec["drift"] != 0.0:
        sc.line(np.array([fr.xyz(-34, 0, FACET_ALT_KM - 40), fr.xyz(34, 0, FACET_ALT_KM - 40)]), color=theme.good, lw=2.0, bias=20)
        sc.label(fr.xyz(34, 0, FACET_ALT_KM - 40), "drifting plasma\n(vertical, 25 m/s)", dx=8, dy=-8, color=theme.good, size=8.5)
        a1 = fr.xyz(-8, 0, FACET_ALT_KM - 70)
        a2 = fr.xyz(-8, 0, FACET_ALT_KM - 20)
        sc.line(np.array([a1, a2]), color=theme.good, lw=2.4, bias=20)
    # ghost positions and the lines of sight
    x_now = V_S_KMS * st.t * XS
    for tg in np.arange(-1.5, 1.51, 0.5):
        if tg <= st.t + 1e-6:
            sc.dots(fr.xyz(V_S_KMS * tg * XS, 0, H_SAT_KM), color=theme.muted, size_km=5.0, alpha=0.7)
    pk_pos = fr.xyz(x_pk, 0.0, H_SAT_KM)
    p_now, v_now = curves(sc_id, np.array([st.t]))
    pw = float(p_now[0])
    sat = fr.xyz(x_now, 0, H_SAT_KM)
    sc.line(np.array([sat, fpos]), color=theme.accent, lw=1.0 + 4.2 * pw, alpha=0.35 + 0.65 * pw, bias=30)
    if st.t >= t_pk - 1e-6:
        sc.dots(pk_pos, color=theme.accent, size_km=7.5, bias=40)
        sc.label(pk_pos, "power peak", dx=8, dy=-14, color=theme.accent, size=8.5, weight="bold")
    if st.t >= 0.0:
        sc.dots(fr.xyz(0, 0, H_SAT_KM), color=theme.ink, size_km=5.0, bias=40)
        sc.label(fr.xyz(0, 0, H_SAT_KM), "overhead", dx=-8, dy=-14, ha="right", color=theme.ink2, size=8.5)
    craft(sc, sat, size=0.9, dipole_km=44.0)
    ax3 = fig.add_axes([0.0, 0.07, 0.56, 0.80], facecolor=theme.bg)
    sc.render(ax3, aspect=0.56 * W / (0.80 * H))

    # --- traces
    a1 = panel(fig, (0.625, 0.545, 0.345, 0.30), theme, title="Echo power")
    a2 = panel(fig, (0.625, 0.115, 0.345, 0.35), theme, title="Doppler shift, as a line-of-sight speed")
    m = tt <= st.t
    a1.plot(tt, p_all, color=theme.muted, lw=1.0, alpha=0.5)
    a1.plot(tt[m], p_all[m], color=theme.accent, lw=2.4)
    a2.plot(tt, v_all, color=theme.muted, lw=1.0, alpha=0.5)
    a2.plot(tt[m], v_all[m], color=theme.ink, lw=2.4)
    for a in (a1, a2):
        a.set_xlim(-1.6, 1.6)
        a.axvline(0.0, color=theme.muted, lw=0.8, ls=":")
        a.axvline(st.t, color=theme.ink2, lw=0.8)
    a1.set_ylim(0, 1.2)
    a1.set_yticks([])
    a1.set_xticks([])
    a2.set_ylim(-200, 200)
    a2.axhline(0, color=theme.muted, lw=0.8)
    a2.set_xlabel("time from overflight (s)", fontsize=9)
    a2.set_ylabel("m/s", fontsize=9)
    if st.t >= t_pk:
        a1.axvline(t_pk, color=theme.accent, lw=1.0, ls="--")
        a1.text(t_pk - 0.04, 1.1, "t$_{peak}$", color=theme.accent, fontsize=9, ha="right", va="center")
        a2.axvline(t_pk, color=theme.accent, lw=1.0, ls="--")
    if st.t >= t_zc:
        a2.plot([t_zc], [0], "o", color=theme.ink, ms=7, zorder=5)
        a2.text(t_zc + 0.05, 14, "t$_{zero}$", color=theme.ink, fontsize=9, ha="left")
    if st.t >= max(t_pk, t_zc) and gap > 0.01:
        a2.annotate("", xy=(t_pk, -150), xytext=(t_zc, -150), arrowprops=dict(arrowstyle="<->", color=theme.warn, lw=1.6))
        a2.text(0.5 * (t_pk + t_zc), -185, f"{gap * 1e3:.0f} ms", color=theme.warn, fontsize=11, ha="center", fontweight="bold")
    # words
    title_block(fig, theme, pub(st.headline or spec["name"], "A tilt of 0.19° reads as a drift of 25 m/s") if still else (st.headline or spec["name"]),
                pub(st.sub, "A tilted patch of plasma turns the power peak earlier and leaves the same 0.22 s gap as a drift does, so one pass cannot tell them apart.") if still else st.sub, size=17)
    if st.t >= 1.2 or still:
        txt(fig, 0.03, 0.165, "\n".join(textwrap.wrap(pub("route one reads: ", "A single pass reads: ") + spec["read"], 62)), theme, size=11,
            color=theme.warn if sc_id == "C" else theme.good, weight="bold", linespacing=1.25)
    if still:
        pr = pins.route_one()
        txt(fig, 0.03, 0.098, "\n".join(textwrap.wrap(pub(f"Pinned simulation at 500 km (wp5_route_one_follow): worst RMS drift error {pr['worst_rms']:.1f} m/s against the SCI-15 goal of "
            f"{pins.SCI15_GOAL_MPS:.0f} m/s; an extended layer's tilt still cannot be separated from drift, which is what route two is for.",
            f"Simulated at 500 km: worst RMS drift error {pr['worst_rms']:.1f} m/s against a goal of {pins.SCI15_GOAL_MPS:.0f} m/s.  The tilt of an extended layer still cannot be "
            f"separated from drift by one pass, which a second look from a following spacecraft does."), 92)),
            theme, size=8.8, color=theme.ink2, va="center")
    else:
        txt(fig, 0.03, 0.095, f"t = {st.t:+.1f} s", theme, size=14, weight="bold", color=theme.ink2)
    chip(fig, theme, 0.02, 0.043, pub("SCHEMATIC GEOMETRY · CLOSED FORMS OF TV FIG. c3sep", "SCHEMATIC GEOMETRY"), color=theme.muted, size=7.6)
    foot_note(fig, theme, "Apparent range 500 km, 5 MHz, 7.6 km/s, a 2 km facet (the free-space limit of TV section 8.8). Along-track distances stretched ×6; the plate and its "
              "tilt are drawn larger than real. Doppler slope 115.5 m/s per second.", y=0.006, size=7.4)
    return fig


def _card(fig, theme: Theme, W: float, H: float) -> None:
    r1 = pins.route_one()
    rows = [(p["f_mhz"], p["tau"], p["rms"]) for p in r1["points"]]
    ax = panel(fig, (0.08, 0.20, 0.42, 0.55), theme, title="Pinned simulation of route one, 500 km")
    labels = [f"{f:g} MHz\n" + ("no fading" if tau == "none" else f"fading {tau} s") for f, tau, _ in rows]
    ax.bar(range(len(rows)), [r[2] for r in rows], color=theme.accent, width=0.55)
    for i, r in enumerate(rows):
        ax.text(i, r[2] + 1.0, f"{r[2]:.1f}", ha="center", color=theme.ink, fontsize=10, fontweight="bold")
    ax.axhline(pins.SCI15_GOAL_MPS, color=theme.warn, lw=1.2, ls="--")
    ax.text(len(rows) - 0.5, pins.SCI15_GOAL_MPS + 1.5, "SCI-15 goal 50 m/s", color=theme.warn, ha="right", fontsize=9)
    ax.set_xticks(range(len(rows)), labels, fontsize=8.5)
    ax.set_ylim(0, 62)
    ax.set_ylabel("drift error, RMS (m/s)")
    lines = [
        ("Works for", "compact facets whose tilt is small: each 0.19° of tilt reads as 25 m/s of false drift."),
        ("Cannot do", "an extended tilted layer: one pass cannot separate its tilt from drift (route two does)."),
        ("Measured", f"at 500 km only; worst RMS {r1['worst_rms']:.0f} m/s against the 50 m/s goal of SCI-15."),
    ]
    y = 0.72
    for head, body in lines:
        txt(fig, 0.56, y, head, theme, size=11.5, weight="bold", color=theme.accent)
        txt(fig, 0.56, y - 0.075, "\n".join(textwrap.wrap(body, 62)), theme, size=10.5, color=theme.ink, va="center")
        y -= 0.17
    foot_note(fig, theme, "Pin: " + "; ".join(p.split("/")[2] for p in r1["pins"]) + ". The drift error is the jointly fitted line-of-sight Doppler error with and without fading.",
              y=0.006, size=7.4)
