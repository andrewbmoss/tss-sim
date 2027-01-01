"""Layer: support
WP: WP8
Claims: C1, C2
Status: implemented
Requirements: SCI-01, SCI-02, SCI-03, SCI-07, SCI-09

What topside profiles are for: three drawings of HF communications, over-the-horizon radar and RF geolocation, with the arithmetic that links an
ionosphere error to an error in each application.

These drawings show an *expected* benefit and nothing that has been demonstrated.  The project has no result that topside data improve a
communications link, a radar registration or a geolocation; the literature search found none either.  What is shown is (a) how large the error
that the ionosphere puts into each application is, from textbook geometry and dispersion, and (b) the two routes by which a topside profile
could reach the application: it constrains the shape that TEC-constrained assimilation has to assume above the F2 peak, and it describes the
medium of a transionospheric path such as a satellite HF receiver.  Skywave HF paths reflect at or below the F2 peak, so they do not enter the
topside directly.  Every number here is a calculation done in this module and is marked as a calculation for illustration.
"""

from __future__ import annotations

import math
import textwrap

import numpy as np

from tss.figures.illustrate.common import (
    CASE_LAYER,
    Layer,
    canvas,
    chip,
    craft,
    curtain,
    earth_patch,
    foot_note,
    pub,
    fp_mhz,
    panel,
    title_block,
    txt,
)
from tss.figures.scene3d import Camera, Frame, Scene, Theme

R_E = 6371.0
TOPSIDE_HP_KM = (78.0, 130.0, 194.0)  # the spread of retrieved topside scale heights for one TEC (Stankov 2003, as quoted in the proposal deck)
TEC_TOP_KM = 2000.0


# -- the arithmetic -------------------------------------------------------------------------------------------------------------------


def two_scale_ne(h_km, nm_m3: float, hm_km: float, hp_bot_km: float, hp_top_km: float):
    """Alpha-Chapman with one plasma scale height below the peak and another above it."""
    h = np.asarray(h_km, dtype=float)
    hp = np.where(h < hm_km, hp_bot_km, hp_top_km)
    z = (h - hm_km) / (hp / 2.0)
    return nm_m3 * np.exp(0.5 * (1.0 - z - np.exp(-z)))


def tec_tecu(h_km, ne_m3) -> float:
    """Vertical TEC in TECU of a profile sampled at ``h_km``."""
    h = np.asarray(h_km, dtype=float) * 1e3
    return float(np.trapezoid(ne_m3, h) / 1e16)


def equal_tec_profiles(layer: Layer = CASE_LAYER, hp_top=TOPSIDE_HP_KM, ref_index: int = 0):
    """Profiles that share one TEC (to ``TEC_TOP_KM``) and differ only in the topside scale height.

    The reference is the case layer (the first topside scale height is close to its 80 km).  The others get the NmF2 that keeps the TEC.
    Returns a list of dicts with ``hp_top_km``, ``nm_m3``, ``fo_mhz``, ``tec_top_share`` (the part of the TEC above hmF2).
    """
    h = np.linspace(100.0, TEC_TOP_KM, 3000)
    ref = tec_tecu(h, two_scale_ne(h, layer.nm_m3, layer.hm_km, layer.hp_km, hp_top[ref_index]))
    out = []
    for hp in hp_top:
        unit = tec_tecu(h, two_scale_ne(h, 1.0, layer.hm_km, layer.hp_km, hp))
        nm = ref / unit
        ne = two_scale_ne(h, nm, layer.hm_km, layer.hp_km, hp)
        up = h >= layer.hm_km
        out.append(dict(hp_top_km=hp, nm_m3=nm, fo_mhz=float(fp_mhz(nm)), tec_tecu=tec_tecu(h, ne), top_tecu=tec_tecu(h[up], ne[up]),
                        share=tec_tecu(h[up], ne[up]) / tec_tecu(h, ne), hm_km=layer.hm_km, hp_bot_km=layer.hp_km))
    return out


def cos_incidence(ground_range_km: float, h_km: float) -> float:
    """Cosine of the angle of incidence on a mirror at height ``h_km`` for a path of one hop and spherical Earth."""
    d = ground_range_km / 2.0 / R_E
    ab = math.sqrt(R_E**2 + (R_E + h_km) ** 2 - 2 * R_E * (R_E + h_km) * math.cos(d))
    s = R_E * math.sin(d) / ab
    return math.sqrt(max(1.0 - s * s, 0.0))


def muf_mhz(fo_mhz: float, ground_range_km: float, h_km: float) -> float:
    """Maximum usable frequency of one hop: foF2 / cos(incidence).  Mirror at the F2 peak height, no bottomside delay: a first estimate."""
    return fo_mhz / cos_incidence(ground_range_km, h_km)


def ground_range_km(elev_deg: float, h_virtual_km: float) -> float:
    """One-hop ground range for a mirror at virtual height ``h_virtual_km`` and a take-off elevation ``elev_deg``."""
    b = math.radians(elev_deg)
    return 2.0 * R_E * (math.acos(R_E * math.cos(b) / (R_E + h_virtual_km)) - b)


def delay_range_m(tec_tecu_v: float, f_mhz):
    """Excess group range of a transionospheric path: 40.3 TEC / f^2 metres (TEC in electrons/m^2, f in Hz)."""
    return 40.3 * tec_tecu_v * 1e16 / (np.asarray(f_mhz, dtype=float) * 1e6) ** 2


# -- common drawing pieces ------------------------------------------------------------------------------------------------------------


def _scene(theme: Theme, *, eye, target, fov: float = 26.0, zex: float = 2.2) -> tuple[Scene, Frame]:
    sc = Scene(Camera(eye=eye, target=target, fov_deg=fov), theme, zex=zex)
    return sc, Frame()


def _ionosphere(sc: Scene, fr: Frame, s_rng=(-1700.0, 1700.0), layer: Layer = CASE_LAYER) -> None:
    earth_patch(sc, fr, s_rng, (-420.0, 420.0), n=40, grid_km=500.0)
    curtain(sc, fr, lambda s, c, h: layer.ne(h), s_rng, (90.0, 760.0), c=0.0, ns=48, nh=40, alpha=0.8)


def _tower(sc: Scene, fr: Frame, s: float, label: str, color) -> None:
    p0, p1 = fr.xyz(s, 0.0, 0.0), fr.xyz(s, 0.0, 70.0)
    sc.line(np.array([p0, p1]), color=color, lw=2.6, bias=20)
    sc.dots(p1, color=color, size_km=95.0, bias=40)
    sc.label(p1, label, dy=12, ha="center", color=sc.theme.ink, size=9.5, weight="bold")


def _hop(fr: Frame, s0: float, s1: float, h: float, n: int = 40) -> np.ndarray:
    sm = 0.5 * (s0 + s1)
    up = np.stack([np.linspace(s0, sm, n), np.zeros(n), np.linspace(0, h, n)], axis=1)
    dn = np.stack([np.linspace(sm, s1, n), np.zeros(n), np.linspace(h, 0, n)], axis=1)
    pts = np.vstack([up, dn[1:]])
    return fr.xyz(pts[:, 0], pts[:, 1], pts[:, 2])


def _colorbar_note(fig, theme: Theme, x: float, y: float) -> None:
    from matplotlib.colors import LinearSegmentedColormap  # noqa: F401  (kept lazy)

    txt(fig, x, y, "colour: electron density, 10⁹ to 10¹² m⁻³ (blue to yellow)", theme, size=7.8, color=theme.muted)


def _frame_text(fig, theme: Theme, title: str, sub: str, src: str, calc: str) -> None:
    title_block(fig, theme, title, sub, size=16.5)
    chip(fig, theme, 0.02, 0.075, "EXPECTED BENEFIT · NOT DEMONSTRATED", color=theme.warn, size=7.8)
    chip(fig, theme, 0.255, 0.075, "SCHEMATIC SCENE · STRETCHED HEIGHT", color=theme.muted, size=7.8)
    foot_note(fig, theme, "\n".join(textwrap.wrap(calc + "  " + src, 215)), y=0.004, size=7.1)


def _route(fig, theme: Theme, text: str) -> None:
    txt(fig, 0.02, 0.118, "\n".join(textwrap.wrap(text, 105)), theme, size=9.0, color=theme.ink2)


def _profile_panel(fig, theme: Theme, rect, rows) -> None:
    ax = panel(fig, rect, theme, title="Same total electron content, different topside shape")
    h = np.linspace(100, 700, 300)
    cols = [theme.accent, theme.warn, theme.accent2]
    for r, c in zip(rows, cols, strict=True):
        ne = two_scale_ne(h, r["nm_m3"], r["hm_km"], r["hp_bot_km"], r["hp_top_km"])
        ax.plot(ne / 1e11, h, color=c, lw=2.0, label=f"topside scale height {r['hp_top_km']:.0f} km:  foF2 {r['fo_mhz']:.1f} MHz")
    ax.axhline(700, color=theme.muted, lw=0.8, ls=":")
    ax.text(6.1, 694, "orbit, 700 km", color=theme.muted, fontsize=7.8, va="top", ha="right")
    ax.set_xlabel("electron density (10¹¹ m⁻³)", fontsize=8.5)
    ax.set_ylabel("altitude (km)", fontsize=8.5)
    ax.set_ylim(100, 760)
    ax.set_xlim(0, 6.2)
    leg = ax.legend(loc="upper right", bbox_to_anchor=(1.0, 0.9), fontsize=7.6, frameon=False, labelcolor=theme.ink2)
    for t in leg.get_texts():
        t.set_color(theme.ink2)


# -- HF communications ---------------------------------------------------------------------------------------------------------------


def draw_app_hf(theme: Theme, *, size_in=(12.8, 7.2), dpi: int = 100):
    W, H = size_in
    fig = canvas(theme, W, H, dpi)
    rows = equal_tec_profiles()
    d_km = 2000.0
    sc, fr = _scene(theme, eye=(-300.0, -5600.0, 2600.0), target=(0.0, 0.0, 300.0 * 2.2), fov=27.0)
    _ionosphere(sc, fr)
    _tower(sc, fr, -d_km / 2, "transmitter", theme.accent2)
    _tower(sc, fr, d_km / 2, "receiver", theme.accent)
    sc.line(_hop(fr, -d_km / 2, d_km / 2, 262.0), color=theme.good, lw=2.6, bias=50)
    hi = np.stack([np.linspace(-d_km / 2, 600, 40), np.zeros(40), np.linspace(0, 640, 40)], axis=1)
    sc.line(fr.xyz(hi[:, 0], hi[:, 1], hi[:, 2]), color=theme.warn, lw=2.0, dash=(30, 20), bias=50)
    sc.label(fr.xyz(600, 0, 640), "too high: leaves the ionosphere", dx=6, dy=4, color=theme.warn, size=8.8)
    sc.label(fr.xyz(0, 0, 262), "reflects at or below the F2 peak", dx=-4, dy=-22, ha="center", color=theme.good, size=8.8, weight="bold")
    craft(sc, fr.xyz(0, 0, 700.0), size=2.0, label="topside sounder")
    for a in np.linspace(0, 2 * np.pi, 8, endpoint=False):
        p1 = fr.xyz(260 * math.cos(a), 260 * math.sin(a), 262.0)
        sc.line(np.array([fr.xyz(0, 0, 700.0), p1]), color=theme.ink2, lw=0.7, alpha=0.4, dash=(14, 10), glow=False)
    ax = fig.add_axes([0.0, 0.15, 0.64, 0.75], facecolor=theme.bg)
    sc.render(ax, aspect=0.64 * W / (0.75 * H))
    _profile_panel(fig, theme, (0.695, 0.52, 0.28, 0.34), rows)
    # maximum usable frequency of each case
    ax2 = panel(fig, (0.695, 0.115, 0.28, 0.22), theme, title=f"Highest usable frequency, {d_km:.0f} km path")
    mufs = [muf_mhz(r["fo_mhz"], d_km, r["hm_km"]) for r in rows]
    cols = [theme.accent, theme.warn, theme.accent2]
    ax2.barh([2, 1, 0], mufs, color=cols, height=0.62)
    for y, m in zip([2, 1, 0], mufs, strict=True):
        ax2.text(m + 0.3, y, f"{m:.1f} MHz", va="center", fontsize=8.6, color=theme.ink)
    ax2.set_yticks([2, 1, 0], [f"{r['hp_top_km']:.0f} km" for r in rows], fontsize=8.5)
    ax2.set_xlim(0, max(mufs) * 1.3)
    ax2.set_xlabel("MHz", fontsize=8.5)
    spread = (max(mufs) - min(mufs))
    txt(fig, 0.695, 0.44, f"The three profiles carry the same TEC, yet the usable window\nends {spread:.1f} MHz apart ({100 * spread / max(mufs):.0f}% of the highest).",
        theme, size=8.9, color=theme.ink2, va="center")
    _frame_text(fig, theme, "HF communications: knowing the layer sets the usable frequencies",
                "A sky-wave link works between an absorption limit and the maximum usable frequency; the maximum follows foF2.",
                "Sources: usable window (Zawdie 2017); range of retrieved topside scale heights for one TEC (Stankov 2003); skywave paths reflect at or below the F2 peak. "
                "Not shown: the lower (absorption) limit.",
                "Calculation for illustration: alpha-Chapman layer of the at-a-glance case, hmF2 260 km, bottomside 80 km; topside shape varied at fixed TEC to 2,000 km; "
                "MUF = foF2 / cos(incidence), mirror at hmF2, spherical Earth, no bottomside delay.")
    _route(fig, theme, "Route to the benefit: the sounder measures which topside is right, so that TEC-constrained models need not assume one.")
    return fig


# -- over-the-horizon radar ----------------------------------------------------------------------------------------------------------


def draw_app_oth(theme: Theme, *, size_in=(12.8, 7.2), dpi: int = 100):
    W, H = size_in
    fig = canvas(theme, W, H, dpi)
    elev = 8.0
    h_true, dh = 300.0, 20.0
    d_true = ground_range_km(elev, h_true)
    d_hi = ground_range_km(elev, h_true + dh)
    d_lo = ground_range_km(elev, h_true - dh)
    s0 = -d_true / 2
    sc, fr = _scene(theme, eye=(-300.0, -6500.0, 2900.0), target=(0.0, 0.0, 300.0 * 2.2), fov=27.0)
    _ionosphere(sc, fr, s_rng=(-2000.0, 2000.0))
    _tower(sc, fr, s0, "radar", theme.accent2)
    sc.line(_hop(fr, s0, s0 + d_true, h_true), color=theme.good, lw=2.6, bias=50)
    sc.line(_hop(fr, s0, s0 + d_hi, h_true + dh), color=theme.warn, lw=1.8, dash=(30, 18), bias=50)
    sc.line(_hop(fr, s0, s0 + d_lo, h_true - dh), color=theme.accent, lw=1.8, dash=(30, 18), bias=50)
    sc.dots(fr.xyz(s0 + d_true, 0, 6.0), color=theme.good, size_km=90.0, bias=60)
    sc.label(fr.xyz(s0 + d_true, 0, 6.0), "target", dy=-14, ha="center", color=theme.ink, size=9.5, weight="bold")
    sc.dots(fr.xyz(s0 + d_hi, 0, 6.0), color=theme.warn, size_km=60.0, bias=60)
    sc.dots(fr.xyz(s0 + d_lo, 0, 6.0), color=theme.accent, size_km=60.0, bias=60)
    sc.label(fr.xyz(s0 + d_hi, 0, 6.0), f"+{d_hi - d_true:.0f} km", dx=4, dy=-14, ha="left", color=theme.warn, size=8.8, weight="bold")
    sc.label(fr.xyz(s0 + d_lo, 0, 6.0), f"{d_lo - d_true:.0f} km", dx=-4, dy=-14, ha="right", color=theme.accent, size=8.8, weight="bold")
    sc.label(fr.xyz(s0 + d_true / 2, 0, h_true + dh), f"layer taken {dh:.0f} km too high", dx=6, dy=18, color=theme.warn, size=8.6)
    sc.label(fr.xyz(s0 + d_true / 2, 0, h_true - dh), f"{dh:.0f} km too low", dx=6, dy=-20, color=theme.accent, size=8.6)
    craft(sc, fr.xyz(s0 + d_true / 2, 0, 700.0), size=2.0, label="topside sounder")
    ax = fig.add_axes([0.0, 0.15, 0.64, 0.75], facecolor=theme.bg)
    sc.render(ax, aspect=0.64 * W / (0.75 * H))
    # error against elevation
    ax1 = panel(fig, (0.695, 0.52, 0.28, 0.33), theme, title="Range error from a layer-height error")
    el = np.linspace(4.0, 20.0, 60)
    for dh_k, c, lab in ((20.0, theme.accent2, pub("20 km (SCI-07: ±20 km)", "20 km")), (50.0, theme.warn, "50 km")):
        err = [ground_range_km(e, h_true + dh_k) - ground_range_km(e, h_true) for e in el]
        ax1.plot(el, err, color=c, lw=2.0, label=lab)
    ax1.axvline(elev, color=theme.muted, lw=0.8, ls=":")
    ax1.text(elev + 0.2, 0.93, f"drawn: {elev:.0f}°", color=theme.muted, fontsize=7.8, transform=ax1.get_xaxis_transform(), va="top")
    ax1.set_xlabel("take-off elevation (°)", fontsize=8.5)
    ax1.set_ylabel("range error (km)", fontsize=8.5)
    ax1.set_xlim(4, 20)
    leg = ax1.legend(loc="upper right", fontsize=7.8, frameon=False, title="layer height error", title_fontsize=7.8)
    for t in leg.get_texts():
        t.set_color(theme.ink2)
    leg.get_title().set_color(theme.ink2)
    # coverage: error at the drawn geometry across ranges
    ax2 = panel(fig, (0.695, 0.115, 0.28, 0.22), theme, title="Same error against ground range")
    rngs = np.linspace(1000, 3400, 60)
    for dh_k, c in ((20.0, theme.accent2), (50.0, theme.warn)):
        errs = []
        for dr in rngs:
            # elevation that gives this range for the true layer, then the range the radar would assign for the shifted layer
            lo, hi = 0.5, 40.0
            for _ in range(40):
                mid = 0.5 * (lo + hi)
                if ground_range_km(mid, h_true) > dr:
                    lo = mid
                else:
                    hi = mid
            errs.append(ground_range_km(0.5 * (lo + hi), h_true + dh_k) - dr)
        ax2.plot(rngs, errs, color=c, lw=2.0)
    ax2.set_xlabel("ground range (km)", fontsize=8.5)
    ax2.set_ylabel("range error (km)", fontsize=8.5)
    txt(fig, 0.695, 0.44, f"At {d_true:.0f} km, a layer height {dh:.0f} km off puts the target\n{abs(d_hi - d_true):.0f} km away: a track that is easy to mis-register.",
        theme, size=8.9, color=theme.ink2)
    _frame_text(fig, theme, "Over-the-horizon radar: a layer-height error is a position error",
                "The radar converts delay to ground range through an assumed layer; the conversion is only as good as the ionosphere it assumes.",
                "Sources: size of the ionospheric error in OTHR registration (Ruck 2024; Fridman 2012); coordinate registration with real-time ionospheres (Harris 2016; Reinisch 1997). "
                "Radars already use real-time soundings; no study shows topside data improving OTHR.",
                "Calculation for illustration: one-hop mirror model, spherical Earth, equal take-off elevation, layer 300 km.")
    _route(fig, theme, "Route to the benefit: better density profiles and layer heights for TEC-constrained models that feed the radar's ionospheric model.")
    return fig


# -- RF geolocation ------------------------------------------------------------------------------------------------------------------


def draw_app_geoloc(theme: Theme, *, size_in=(12.8, 7.2), dpi: int = 100):
    W, H = size_in
    fig = canvas(theme, W, H, dpi)
    rows = equal_tec_profiles()
    tec = rows[0]["tec_tecu"]
    sc, fr = _scene(theme, eye=(-300.0, -5600.0, 2600.0), target=(0.0, 0.0, 330.0 * 2.2), fov=27.0)
    _ionosphere(sc, fr)
    _tower(sc, fr, -900.0, "HF emitter", theme.accent2)
    sat = fr.xyz(900.0, 0.0, 700.0)
    craft(sc, sat, size=2.0, label="satellite HF receiver")
    # the bent path and the straight path the receiver assumes
    n = 50
    s = np.linspace(-900, 900, n)
    hh = np.linspace(70, 700, n)
    bend = 55.0 * np.sin(np.linspace(0, np.pi, n))
    sc.line(fr.xyz(s, np.zeros(n), hh + bend), color=theme.good, lw=2.4, bias=50)
    sc.line(fr.xyz(s, np.zeros(n), hh), color=theme.warn, lw=1.6, dash=(26, 16), bias=50)
    sc.label(fr.xyz(250, 0, 420), "path the receiver assumes (vacuum)", dx=14, dy=-12, ha="left", color=theme.warn, size=8.6)
    sc.label(fr.xyz(-250, 0, 470), "path through the plasma: slower, longer", dx=-14, dy=14, ha="right", color=theme.good, size=8.6)
    ax = fig.add_axes([0.0, 0.15, 0.64, 0.75], facecolor=theme.bg)
    sc.render(ax, aspect=0.64 * W / (0.75 * H))
    # delay against frequency
    ax1 = panel(fig, (0.695, 0.52, 0.28, 0.33), theme, title=f"Excess range, vertical path through {tec:.1f} TECU")
    f = np.logspace(math.log10(5.0), math.log10(2000.0), 200)
    ax1.loglog(f, delay_range_m(tec, f), color=theme.accent2, lw=2.2)
    marks = (("HF 10 MHz", 10.0), ("VHF 150 MHz", 150.0), ("GNSS L1 1,575 MHz", 1575.42))
    for lab, fm in marks:
        v = float(delay_range_m(tec, fm))
        ax1.plot([fm], [v], "o", color=theme.ink, ms=5)
        txt_v = f"{v / 1e3:.0f} km" if v >= 1e3 else (f"{v:.0f} m" if v >= 10 else f"{v:.1f} m")
        ax1.annotate(f"{lab}: {txt_v}", (fm, v), textcoords="offset points", xytext=(-8 if fm > 1000 else 8, 8), ha="right" if fm > 1000 else "left", fontsize=8.2, color=theme.ink)
    ax1.set_xlabel("frequency (MHz)", fontsize=8.5)
    ax1.set_ylabel("excess group range (m)", fontsize=8.5)
    ax1.set_ylim(1, 3e5)
    ax1.set_xlim(5, 4000)
    # where the electrons are
    ax2 = panel(fig, (0.695, 0.115, 0.28, 0.22), theme, title="Share of the TEC above the F2 peak")
    shares = [100 * r["share"] for r in rows]
    cols = [theme.accent, theme.warn, theme.accent2]
    ax2.bar(range(3), shares, color=cols, width=0.62)
    for i, v in enumerate(shares):
        ax2.text(i, v + 1.2, f"{v:.0f}%", ha="center", fontsize=9, color=theme.ink)
    ax2.set_xticks(range(3), [f"{r['hp_top_km']:.0f} km" for r in rows], fontsize=8.5)
    ax2.set_xlabel("topside scale height", fontsize=8.5)
    ax2.set_ylabel("% of TEC (to 2,000 km)", fontsize=8.5)
    ax2.set_ylim(0, 100)
    txt(fig, 0.695, 0.44, "A path that crosses the topside carries a large part of its delay there,\nand its size depends on the topside shape.",
        theme, size=8.9, color=theme.ink2)
    _frame_text(fig, theme, "RF geolocation: the ionosphere delays the signal, and the delay depends on the whole profile",
                "A delay measured through the plasma is longer than the vacuum path; at HF it is tens of kilometres, so the ionosphere has to be modelled, topside included.",
                "Sources: dispersive delay 40.3·TEC/f² and the broadcast GNSS correction (Klobuchar 1987; Feess & Stephens 1987); the mirror-model error in HF geolocation "
                "(Dao 2016, which comes from neglecting the geomagnetic field and not from the density profile); HF geolocation (Nickisch 2016; Jain 2018); "
                "topside scale-height spread (Stankov 2003).",
                "Calculation for illustration: TEC of the at-a-glance case layer, to 2,000 km, plasmasphere neglected; skywave geolocation reflects at or below the F2 peak.")
    _route(fig, theme, "Route to the benefit: TEC-constrained models that no longer assume the topside shape, and transionospheric paths whose medium is known.")
    return fig
