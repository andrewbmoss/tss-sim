"""Layer: support
WP: WP8
Claims: C1, C2, C3
Status: implemented
Requirements: SCI-01, SCI-02, SCI-15, SCI-22, SCI-23

Shared pieces of the illustrative figures: the page, the text blocks, the ionosphere of the drawings and the scene furniture.

Everything here is for drawing.  The ionosphere is the alpha-Chapman layer of the "at a glance" case (NmF2 5.24e11 m^-3, hmF2 260 km, plasma scale
height 80 km: ``data/reference/glance_case``), moved, tilted or depleted where a drawing needs it.  Those movements are schematic and every
drawing that uses one says so; the numbers that a drawing prints come from pinned results through the readers of ``glance_perf`` and
``glance_limits``.  matplotlib is imported inside functions.
"""

from __future__ import annotations

import math
import os
from dataclasses import dataclass
from typing import Any

import numpy as np

from tss.figures.scene3d import DARK, LIGHT, Frame, Scene, Theme, ne_colormap

__all__ = [
    "DARK",
    "LIGHT",
    "Layer",
    "CASE_LAYER",
    "fp_mhz",
    "canvas",
    "panel",
    "txt",
    "title_block",
    "foot_note",
    "chip",
    "earth_patch",
    "curtain",
    "craft",
    "beam_lines",
    "pulse_points",
    "ease",
    "clamp01",
    "theme_for",
    "NE_LO",
    "NE_HI",
    "C_KM_S",
]

C_KM_S = 299792.458
NE_LO, NE_HI = 9.0, 12.0  # log10 of the density that the colour ramps span (SCI-03 asks for 1e9 to 5e12 m^-3)


def fp_mhz(ne_m3: Any) -> Any:
    """Plasma frequency in MHz of a density in m^-3."""
    return 8.98e-6 * np.sqrt(np.maximum(np.asarray(ne_m3, dtype=float), 0.0))


def clamp01(x: float) -> float:
    return min(max(float(x), 0.0), 1.0)


def ease(x: float) -> float:
    """Smooth step from 0 to 1."""
    x = clamp01(x)
    return x * x * (3.0 - 2.0 * x)


def theme_for(name: str) -> Theme:
    return DARK if name == "dark" else LIGHT


# -- the ionosphere of the drawings ---------------------------------------------------------------------------------------------------


@dataclass(frozen=True)
class Layer:
    """An alpha-Chapman layer: ``Ne(h) = NmF2 exp(0.5 (1 - z - exp(-z)))``, ``z = (h - hmF2) / (Hp / 2)``."""

    nm_m3: float = 5.24e11
    hm_km: float = 260.0
    hp_km: float = 80.0

    def ne(self, h_km: Any) -> np.ndarray:
        z = (np.asarray(h_km, dtype=float) - self.hm_km) / (self.hp_km / 2.0)
        return self.nm_m3 * np.exp(0.5 * (1.0 - z - np.exp(-z)))

    @property
    def fo_mhz(self) -> float:
        return float(fp_mhz(self.nm_m3))

    def reflection_km(self, f_mhz: float) -> float:
        """Height above the peak where the plasma frequency equals ``f_mhz`` (NaN at or above foF2)."""
        if f_mhz >= self.fo_mhz:
            return float("nan")
        h = np.linspace(self.hm_km, 2000.0, 8000)
        fp = fp_mhz(self.ne(h))
        return float(np.interp(f_mhz, fp[::-1], h[::-1]))


CASE_LAYER = Layer()

# Public mode (environment variable TSS_FIGURE_PUBLIC=1): the stills drop the internal source footers, pin names and requirement identifiers, so that they can
# go into a paper for readers outside the project.  The numbers are unchanged.
PUBLIC = os.environ.get("TSS_FIGURE_PUBLIC", "") == "1"


def pub(internal: str, public: str) -> str:
    """The on-figure wording: ``internal`` normally, ``public`` in public mode."""
    return public if PUBLIC else internal


# -- the page -------------------------------------------------------------------------------------------------------------------------


def canvas(theme: Theme, w_in: float, h_in: float, dpi: int = 100):
    """An empty figure of ``w_in`` by ``h_in`` inches in the theme's colours (matplotlib, Agg)."""
    from tss.figures import style

    style.use()
    import matplotlib.pyplot as plt

    fig = plt.figure(figsize=(w_in, h_in), dpi=dpi, facecolor=theme.bg)
    return fig


def panel(fig, rect: tuple[float, float, float, float], theme: Theme, *, title: str | None = None):
    """A framed 2-D axes in the theme, ``rect`` in figure fractions."""
    ax = fig.add_axes(rect, facecolor=theme.panel)
    for s in ax.spines.values():
        s.set_color(theme.muted)
        s.set_linewidth(0.7)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.tick_params(colors=theme.ink2, labelsize=8.5, length=3)
    ax.xaxis.label.set_color(theme.ink2)
    ax.yaxis.label.set_color(theme.ink2)
    if title:
        ax.set_title(title, loc="left", fontsize=10, color=theme.ink, fontweight="semibold", pad=6)
    return ax


def txt(fig, x: float, y: float, s: str, theme: Theme, *, size: float = 10.0, color: str | None = None, weight: str = "normal",
        ha: str = "left", va: str = "center", **kw: Any):
    return fig.text(x, y, s, fontsize=size, color=color or theme.ink, fontweight=weight, ha=ha, va=va, **kw)


def title_block(fig, theme: Theme, title: str, subtitle: str = "", *, y: float = 0.955, size: float = 17.0) -> None:
    txt(fig, 0.02, y, title, theme, size=size, weight="bold")
    if subtitle:
        txt(fig, 0.02, y - 0.047, subtitle, theme, size=size * 0.62, color=theme.ink2)


def foot_note(fig, theme: Theme, text: str, *, y: float = 0.018, size: float = 8.2) -> None:
    if PUBLIC:
        return
    txt(fig, 0.02, y, text, theme, size=size, color=theme.muted, va="bottom", wrap=True)


def chip(fig, theme: Theme, x: float, y: float, text: str, *, color: str | None = None, size: float = 9.0, ha: str = "left"):
    """A small rounded tag, used for 'schematic', 'pinned result' and 'expected, not demonstrated'."""
    return fig.text(x, y, text, fontsize=size, color=theme.bg, fontweight="bold", ha=ha, va="center",
                    bbox=dict(boxstyle="round,pad=0.32", fc=color or theme.accent, ec="none"))


# -- scene furniture ------------------------------------------------------------------------------------------------------------------


def earth_patch(sc: Scene, fr: Frame, s_rng: tuple[float, float], c_rng: tuple[float, float], *, n: int = 34, grid_km: float = 100.0,
                colour: Any = None, grid: bool = True) -> None:
    """The Earth's surface as a shaded patch with a kilometre grid."""
    t = sc.theme
    s = np.linspace(*s_rng, n)
    c = np.linspace(*c_rng, max(int(n * abs(c_rng[1] - c_rng[0]) / max(abs(s_rng[1] - s_rng[0]), 1.0)), 6))
    S, C = np.meshgrid(s, c)
    P = fr.xyz(S, C, 0.0)
    sc.surface(P[..., 0], P[..., 1], P[..., 2], color=colour if colour is not None else t.earth, shade=0.45)
    if grid:
        ss = np.arange(math.ceil(s_rng[0] / grid_km) * grid_km, s_rng[1] + 1e-6, grid_km)
        cc = np.arange(math.ceil(c_rng[0] / grid_km) * grid_km, c_rng[1] + 1e-6, grid_km)
        for v in ss:
            sc.line(fr.xyz(np.full_like(c, v), c, 0.4), color=t.earth_grid, lw=0.55, alpha=0.85, glow=False, bias=4)
        for v in cc:
            sc.line(fr.xyz(s, np.full_like(s, v), 0.4), color=t.earth_grid, lw=0.55, alpha=0.85, glow=False, bias=4)


def ne_rgba(theme: Theme, ne: np.ndarray, *, alpha: float = 0.75) -> np.ndarray:
    """Cell colours for a density array of shape (ny, nx) (cell values are the means of the four corners)."""
    cm = ne_colormap(theme)
    v = np.clip((np.log10(np.maximum(ne, 1.0)) - NE_LO) / (NE_HI - NE_LO), 0.0, 1.0)
    cell = 0.25 * (v[:-1, :-1] + v[1:, :-1] + v[:-1, 1:] + v[1:, 1:])
    rgba = cm(cell)
    rgba[..., 3] = alpha * np.clip(0.25 + 1.2 * cell, 0.0, 1.0)
    return rgba


def curtain(sc: Scene, fr: Frame, ne_fn, s_rng: tuple[float, float], h_rng: tuple[float, float], *, c: float = 0.0, ns: int = 60,
            nh: int = 46, alpha: float = 0.85) -> None:
    """A vertical sheet of density under the ground track: ``ne_fn(s, c, h)`` in m^-3, coloured on the theme's ramp."""
    s = np.linspace(*s_rng, ns)
    h = np.linspace(*h_rng, nh)
    S, H = np.meshgrid(s, h)
    ne = ne_fn(S, np.full_like(S, c), H)
    P = fr.xyz(S, np.full_like(S, c), H)
    sc.surface(P[..., 0], P[..., 1], P[..., 2], color=ne_rgba(sc.theme, ne, alpha=alpha), shade=0.0)


def craft(sc: Scene, pos: np.ndarray, *, size: float = 1.0, heading: tuple[float, float, float] = (1.0, 0.0, 0.0), body: Any = None,
          tx_color: Any = None, rx_color: Any = None, dipole_km: float = 52.0, label: str | None = None, alpha: float = 1.0) -> None:
    """The spacecraft icon: a box for the 6U body and two crossed dipoles (the transmit one along track, the receive one across).

    The sizes are for the eye and not to scale: a 6U body is 0.3 m long and a 10 m dipole is 10 m.
    """
    t = sc.theme
    pos = np.asarray(pos, dtype=float)
    body = t.craft if body is None else body
    zf = 1.0 / sc.zex  # keeps the icon's proportions when the scene's vertical axis is stretched
    sc.box(pos, (18 * size, 12 * size, 22 * size * zf), color=body, shade=0.8, edge=t.bg)
    # two little solar wings on the cross-track sides
    for sgn in (-1, 1):
        sc.box(pos + np.array([0, sgn * 22 * size, 0]), (14 * size, 22 * size, 1.6 * size * zf), color=(0.20, 0.30, 0.55), shade=0.6, edge=t.bg)
    d = dipole_km * size
    sc.line(np.array([pos - [d, 0, 0], pos + [d, 0, 0]]), color=tx_color or t.accent2, lw=2.3, bias=30)
    sc.line(np.array([pos - [0, d, 0], pos + [0, d, 0]]), color=rx_color or t.accent, lw=2.3, bias=30)
    if label:
        sc.label(pos + [0, 0, 26 * size * zf], label, dx=0, dy=14, ha="center", color=t.ink, size=9.5, weight="bold")


def beam_lines(sc: Scene, fr: Frame, s0: float, c0: float, h0: float, h1: float, half_deg: float = 28.0, *, n: int = 10,
               color: Any = None, alpha: float = 0.35) -> None:
    """Generator lines of a downward cone, the schematic of the broad HF beam of a dipole."""
    t = sc.theme
    r = (h0 - h1) * math.tan(math.radians(half_deg))
    for a in np.linspace(0, 2 * np.pi, n, endpoint=False):
        p0 = fr.xyz(s0, c0, h0)
        p1 = fr.xyz(s0 + r * math.cos(a), c0 + r * math.sin(a), h1)
        sc.line(np.array([p0, p1]), color=color or t.ink2, lw=0.8, alpha=alpha, dash=(14, 10), glow=False)


def pulse_points(path: np.ndarray, u: float, width: float = 0.06, n: int = 24) -> np.ndarray:
    """Points of a short stretch of a polyline, centred at fraction ``u`` of its length: a pulse travelling along it."""
    d = np.concatenate([[0.0], np.cumsum(np.linalg.norm(np.diff(path, axis=0), axis=1))])
    L = d[-1]
    a = max(u - width / 2, 0.0) * L
    b = min(u + width / 2, 1.0) * L
    if b <= a:
        b = min(a + 1e-3, L)
    q = np.linspace(a, b, n)
    return np.stack([np.interp(q, d, path[:, k]) for k in range(3)], axis=1)
