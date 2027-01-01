"""Layer: support
WP: WP8
Claims: C1, C2
Status: implemented
Requirements: SCI-01, SCI-02, SCI-08, SCI-18, INS-01a, INS-02

How the instrument sounds the topside: one sweep from orbit, drawn in three dimensions beside the ionogram it makes.

The scene is the "at a glance" case (``data/reference/glance_case``: one Chapman layer, peak at 260 km and 6.5 MHz, seen from 500 km, the live
defaults, seed 1).  The ionogram, the truth profile and the retrieved profile are that run's stored arrays, so the picture shows the numbers
the chain produced and no others.  What is schematic: the spacecraft and its dipoles are drawn far larger than they are, the beam is a sketch,
the downgoing and returning paths are drawn apart so that both can be seen, and the layer is the same in every kilometre of the track (the
spacecraft covers 32 km during the 4.26 s of one sweep).
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from pathlib import Path

import numpy as np

from tss.figures.illustrate.common import (
    NE_HI,
    NE_LO,
    beam_lines,
    canvas,
    chip,
    clamp01,
    craft,
    curtain,
    earth_patch,
    ease,
    foot_note,
    fp_mhz,
    panel,
    pulse_points,
    title_block,
    txt,
)
from tss.figures.scene3d import Camera, Frame, Scene, Theme, ne_colormap

SAT_KM = 500.0
TRACK_HALF_KM = 420.0
DURATION_S = 34.0

CASE_NOTE = ("Real simulation: the ionogram and both profiles are the stored run of data/reference/glance_case (one Chapman case, seed 1, the live "
             "defaults); the 3-D scene is schematic.")


class CaseData:
    """The arrays of the stored case, with the few derived ones the drawing needs."""

    def __init__(self, root: Path | None = None) -> None:
        from tss.figures.glance_train import load_case

        a, meta = load_case(root)
        self.a = a
        self.meta = meta
        self.row = meta["run_row"]
        self.f_mhz = a["image_freq_hz"] / 1e6
        self.r_km = a["image_r_m"] / 1e3
        self.img = np.where(np.isfinite(a["image_db"]), a["image_db"], np.nan)
        self.alt_km = a["truth_alt_m"] / 1e3
        self.ne = a["truth_ne_m3"]
        self.fo_mhz = float(self.row["fo_true_hz"]) / 1e6
        self.hm_km = float(self.row["hmf2_true_m"]) / 1e3
        o = a["echo_mode"] == "O"
        self.echo_f = a["echo_freq_hz"][o] / 1e6
        self.echo_r = a["echo_range_m"][o] / 1e3
        # the reflection height of every sweep frequency, from the truth profile above the peak
        k = self.alt_km >= self.hm_km
        h, f = self.alt_km[k], fp_mhz(self.ne[k])
        order = np.argsort(f)
        self.fn_sat_mhz = float(self.row["fn_sat_true_hz"]) / 1e6
        ok = (self.f_mhz < self.fo_mhz) & (self.f_mhz >= self.fn_sat_mhz)
        self.refl_km = np.where(ok, np.interp(self.f_mhz, f[order], h[order]), np.nan)

    def ne_at(self, s, c, h):
        return np.interp(h, self.alt_km, self.ne)


def _ionogram_cmap(theme: Theme):
    from matplotlib.colors import LinearSegmentedColormap

    if theme.name == "dark":
        return LinearSegmentedColormap.from_list("iono_d", ["#0a1424", "#14325e", "#2a78d6", "#35c0c9", "#f4d35e", "#ffffff"])
    return LinearSegmentedColormap.from_list("iono_l", ["#f4f3ef", "#cfe0f5", "#6aa2e6", "#2a78d6", "#eb6834", "#7a1d0c"])


@dataclass
class SoundingState:
    """What to draw: the sweep step reached, a travelling pulse, how much of the retrieval shows and the words."""

    i: int = -1  # last sweep step that has returned (−1: none)
    pulse_f_mhz: float | None = None
    pulse_u: float = 0.0
    ret: float = 0.0  # fraction of the retrieved levels shown by the retrieval (0 to 1); during the sweep the levels appear by frequency
    ret_by_freq: bool = True
    headline: str = ""
    sub: str = ""
    cam_az_deg: float = 0.0
    show_beam: bool = True
    show_all_rays: tuple[float, ...] = ()  # still frame: rays at these frequencies (MHz), all at once
    chips: tuple[str, ...] = ()
    done: bool = False  # the sweep is over: no ray, no readout, the retrieved levels shown on the layer


def state_at(t: float, case: CaseData) -> SoundingState:
    """The movie's timeline (DURATION_S seconds)."""
    n = len(case.f_mhz)
    az = -18.0 + 36.0 * (t / DURATION_S)
    if t < 4.0:
        return SoundingState(headline="A radar that looks down from orbit",
                             sub="A 6U spacecraft at 500 km sends radio waves down at the ionosphere and listens for the echo.", cam_az_deg=az)
    if t < 10.0:
        u = clamp01((t - 4.6) / 4.6)
        return SoundingState(pulse_f_mhz=4.0, pulse_u=u, headline="One frequency, one echo",
                             sub="A wave of 4 MHz travels down until the plasma is dense enough to turn it back. The delay of the echo gives the range.",
                             cam_az_deg=az)
    if t < 26.0:
        p = (t - 10.0) / 16.0
        i = int(round(ease(p * 0.0 + p) * (n - 1)))
        i = min(max(i, 0), n - 1)
        f = case.f_mhz[i]
        if f < case.fn_sat_mhz:
            sub = f"{f:.2f} MHz is below the plasma frequency at the spacecraft: the wave cannot leave, so there is no echo."
        elif f < case.fo_mhz:
            sub = f"{f:.2f} MHz is turned back where the plasma frequency is {f:.2f} MHz: higher frequencies go deeper."
        else:
            sub = f"{f:.2f} MHz is above the layer's critical frequency ({case.fo_mhz:.1f} MHz): it goes through and returns from the ground."
        return SoundingState(i=i, headline="The sweep: 0.33 to 20 MHz in 4.26 s", sub=sub, cam_az_deg=az)
    return SoundingState(i=n - 1, ret=1.0, ret_by_freq=False, done=True, headline="From delays to a density profile",
                         sub="Every echo delay becomes a height. The result is the electron density at every height from the spacecraft down to the layer's peak.",
                         cam_az_deg=az, show_beam=False)


def _ray_path(fr: Frame, case: CaseData, f_mhz: float, x0: float = 0.0) -> tuple[np.ndarray, float | None]:
    """Down path from the spacecraft to the turning height (or the ground) and the height used."""
    h_r = float(np.interp(f_mhz, case.f_mhz, np.nan_to_num(case.refl_km, nan=-1.0)))
    ok = f_mhz >= case.fn_sat_mhz and f_mhz < case.fo_mhz
    if ok:
        h_end = h_r
    elif f_mhz >= case.fo_mhz:
        h_end = 0.0
    else:
        return np.array([fr.xyz(x0, 0, SAT_KM)] * 2), None
    n = 30
    h = np.linspace(SAT_KM, h_end, n)
    return fr.xyz(np.full(n, x0), np.zeros(n), h), (h_end if ok else None)


def draw_sounding(theme: Theme, case: CaseData, st: SoundingState, *, size_in: tuple[float, float] = (12.8, 7.2), dpi: int = 100, still: bool = False):
    """One frame as a matplotlib figure."""
    import matplotlib.pyplot as plt

    W, H = size_in
    fig = canvas(theme, W, H, dpi)
    fr = Frame()
    az = math.radians(st.cam_az_deg)
    eye = np.array([-1750.0 * math.sin(az) - 140.0, -1750.0 * math.cos(az), 760.0])
    cam = Camera(eye=eye, target=(20, 0, 215.0), fov_deg=30.0)
    sc = Scene(cam, theme)
    earth_patch(sc, fr, (-TRACK_HALF_KM - 40, TRACK_HALF_KM + 40), (-250, 250), n=36)
    curtain(sc, fr, case.ne_at, (-TRACK_HALF_KM, TRACK_HALF_KM), (95.0, 575.0), ns=44, nh=40, alpha=0.9)
    cm_f = plt.get_cmap("turbo")
    def f_norm(f):
        return 0.12 + 0.76 * clamp01((math.log10(f) - math.log10(0.33)) / (math.log10(20.0) - math.log10(0.33)))

    pos = fr.xyz(0.0, 0.0, SAT_KM)
    # rays
    rays: list[tuple[float, float]] = []
    if st.show_all_rays:
        rays = [(f, 0.0) for f in st.show_all_rays]
    elif st.i >= 0 and not st.done:
        rays = [(float(case.f_mhz[st.i]), 0.0)]
    for f, x0 in rays:
        path, h_end = _ray_path(fr, case, f, x0)
        if len(path) < 3:
            continue
        col = cm_f(f_norm(f))[:3]
        up = path.copy()
        up[:, 0] += 7.0
        sc.line(path, color=col, lw=2.4, bias=40)
        sc.line(up[::-1], color=col, lw=1.6, alpha=0.65, bias=40, dash=(10, 6))
        if h_end is not None:
            sc.dots(fr.xyz(x0, 0, h_end), color=col, size_km=11, bias=60)
            sc.label(fr.xyz(x0 + 12, 0, h_end), f"{f:.1f} MHz", dx=10, dy=0, color=col, size=9, weight="bold")
        else:
            sc.dots(fr.xyz(x0, 0, 0.5), color=col, size_km=11, bias=60)
            sc.label(fr.xyz(x0 + 12, 0, 0.5), f"{f:.1f} MHz  (through the layer)", dx=10, dy=0, color=col, size=9, weight="bold")
    # reflection levels left behind by the sweep
    if st.done:
        lh = case.a["lev_alt_m"] / 1e3
        sc.dots(fr.xyz(np.zeros(len(lh)), np.zeros(len(lh)), lh), color=theme.accent, size_km=8.0, bias=55)
        sc.label(fr.xyz(0, 0, 330), "retrieved levels", dx=18, dy=0, color=theme.accent, size=9.5, weight="bold")
    elif st.i >= 0 and not st.show_all_rays:
        idx = [k for k in range(st.i) if np.isfinite(case.refl_km[k])]
        if idx:
            cols = np.array([np.append(cm_f(f_norm(case.f_mhz[k]))[:3], 0.9) for k in idx])
            sc.dots(fr.xyz(np.zeros(len(idx)), np.zeros(len(idx)), case.refl_km[idx]), color=cols, size_km=7.0, bias=55)
    # travelling pulse
    if st.pulse_f_mhz is not None:
        f = st.pulse_f_mhz
        path, h_end = _ray_path(fr, case, f)
        full = np.concatenate([path, np.array([p + [7, 0, 0] for p in path[::-1]])])
        col = cm_f(f_norm(f))[:3]
        sc.line(full, color=col, lw=1.3, alpha=0.45, bias=40)
        pp = pulse_points(full, st.pulse_u, width=0.09)
        sc.line(pp, color=(1, 1, 1) if theme.name == "dark" else col, lw=5.0, bias=70, glow=True)
    craft(sc, pos, size=1.6, label=f"spacecraft, {SAT_KM:.0f} km")
    if st.show_beam:
        beam_lines(sc, fr, 0.0, 0.0, SAT_KM - 8, 90.0, 26.0)
    sc.label(fr.xyz(TRACK_HALF_KM, 0, case.hm_km), "F2 peak, 260 km", dx=10, dy=0, color=theme.ink, size=9)
    sc.label(fr.xyz(TRACK_HALF_KM, -150, 1), "Earth's surface", dx=8, dy=0, color=theme.ink2, size=9)
    sc.label(fr.xyz(TRACK_HALF_KM - 60, -200, 0), "ground track  →", dx=0, dy=-10, color=theme.ink2, size=8.5, ha="center")
    ax3 = fig.add_axes([0.0, 0.08, 0.62, 0.78], facecolor=theme.bg)
    sc.render(ax3, aspect=0.62 * W / (0.78 * H))
    # density colour bar
    cb = fig.add_axes([0.03, 0.30, 0.010, 0.30], facecolor=theme.bg)
    grad = np.linspace(0, 1, 128)[:, None]
    cb.imshow(grad, aspect="auto", origin="lower", cmap=ne_colormap(theme), extent=(0, 1, NE_LO, NE_HI))
    cb.set_xticks([])
    cb.yaxis.tick_right()
    cb.set_yticks([9, 10, 11, 12], ["10$^9$", "10$^{10}$", "10$^{11}$", "10$^{12}$"])
    cb.tick_params(colors=theme.ink2, labelsize=8, length=2)
    for s in cb.spines.values():
        s.set_visible(False)
    txt(fig, 0.03, 0.635, "electron density, m$^{-3}$", theme, size=8.5, color=theme.ink2)
    # ionogram
    a1 = panel(fig, (0.675, 0.505, 0.30, 0.355), theme, title="Ionogram: echo delay against frequency")
    n = len(case.f_mhz)
    fe = np.concatenate([[case.f_mhz[0] ** 2 / np.sqrt(case.f_mhz[0] * case.f_mhz[1])], np.sqrt(case.f_mhz[:-1] * case.f_mhz[1:]),
                         [case.f_mhz[-1] ** 2 / np.sqrt(case.f_mhz[-1] * case.f_mhz[-2])]])
    re_ = np.concatenate([case.r_km - 1.0, [case.r_km[-1] + 1.0]])
    k = st.i + 1 if not st.show_all_rays else n
    if k > 0:
        z = case.img[:k]
        a1.pcolormesh(fe[: k + 1], re_, np.ma.masked_invalid(z.T), cmap=_ionogram_cmap(theme), vmin=5, vmax=45, shading="flat", rasterized=True)
    a1.set_xscale("log")
    a1.set_xlim(0.33, 20)
    a1.set_ylim(0, 1050)
    a1.set_xticks([0.5, 1, 2, 5, 10, 20], ["0.5", "1", "2", "5", "10", "20"])
    a1.minorticks_off()
    a1.set_xlabel("sounding frequency (MHz)", fontsize=9)
    a1.set_ylabel("apparent range (km)", fontsize=9)
    a1.axhline(SAT_KM, color=theme.muted, lw=0.8, ls=":")
    a1.text(0.34, SAT_KM + 14, "ground echo returns at 500 km", color=theme.ink2, fontsize=7.5)
    if st.i > 70 or st.show_all_rays:
        a1.text(0.34, 1030, "vertical stripes: the spacecraft's own plasma resonances (simulated)", color=theme.ink2, fontsize=7.0, va="top")
    if st.pulse_f_mhz is not None and st.pulse_u > 0.5:
        r = float(np.interp(st.pulse_f_mhz, case.echo_f, case.echo_r))
        a1.plot([st.pulse_f_mhz], [r], "o", color="white" if theme.name == "dark" else theme.accent2, ms=7, zorder=5)
        a1.annotate("this echo", (st.pulse_f_mhz, r), xytext=(10, 14), textcoords="offset points", color=theme.ink, fontsize=8.5)
    if st.i >= 0 and not st.show_all_rays and not st.done:
        f = case.f_mhz[st.i]
        a1.axvline(f, color=cm_f(f_norm(f)), lw=1.0, alpha=0.8)
    # profile
    a2 = panel(fig, (0.675, 0.115, 0.30, 0.31), theme, title="Density profile that the chain retrieves")
    a2.plot(case.ne, case.alt_km, color=theme.accent2, lw=1.8, label="truth", zorder=3)
    a2.set_xscale("log")
    a2.set_xlim(2e9, 2e12)
    a2.set_ylim(200, 540)
    a2.axhline(SAT_KM, color=theme.muted, lw=0.8, ls=":")
    a2.text(2.4e9, SAT_KM + 6, "spacecraft", color=theme.ink2, fontsize=8)
    a2.set_xlabel("electron density (m$^{-3}$)", fontsize=9)
    a2.set_ylabel("altitude (km)", fontsize=9)
    lev_f = case.a["lev_plasma_freq_hz"] / 1e6
    lev_h = case.a["lev_alt_m"] / 1e3
    lev_n = case.a["lev_ne"]
    if st.ret_by_freq:
        reached = float(case.f_mhz[st.i]) if st.i >= 0 else 0.0
        m = lev_f <= reached
    else:
        m = np.ones_like(lev_f, dtype=bool)
    if m.any():
        a2.plot(lev_n[m], lev_h[m], "o", color=theme.accent, ms=4.6, zorder=4, label="retrieved")
    a2.legend(loc="lower right", fontsize=8, labelcolor=theme.ink2, facecolor=theme.panel, edgecolor="none")
    if st.ret >= 1.0:
        a2.annotate(f"peak: {abs(float(case.row['hmf2_error_m']))/1e3:.1f} km from the truth,\ndensity within "
                    f"{abs(float(case.row['nmf2_error_fractional']))*100:.1f} %", (case.ne.max() * 0.98, case.hm_km), xytext=(0.04, 0.30),
                    textcoords="axes fraction", ha="left", color=theme.ink, fontsize=8.2,
                    arrowprops=dict(arrowstyle="-", color=theme.muted, lw=0.8))
    # words
    title_block(fig, theme, st.headline or "The topside sounder", st.sub)
    if not still:
        f_now = case.f_mhz[st.i] if st.i >= 0 else None
        if f_now is not None and not st.done:
            txt(fig, 0.03, 0.115, f"{f_now:5.2f} MHz", theme, size=24, weight="bold", color=cm_f(f_norm(f_now)))
            txt(fig, 0.03, 0.075, f"sweep step {st.i + 1} of {n}", theme, size=9, color=theme.ink2)
    chip(fig, theme, 0.02, 0.043, "SCHEMATIC SCENE · REAL SIMULATED IONOGRAM", color=theme.muted, size=7.6)
    foot_note(fig, theme, CASE_NOTE, y=0.006, size=7.4)
    return fig
