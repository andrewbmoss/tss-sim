"""Layer: support
WP: WP8
Claims: C1, C2, C3
Status: implemented
Requirements: -

A small three-dimensional drawing engine for the illustrative figures and movies.

The illustrative set (``tss figure ill_*``) shows the instrument and the two mission routes to readers who are not specialists.  It needs
translucent layers, rays that pass through them, a curved Earth and a spacecraft, all drawn in a fixed order from every camera position,
frame after frame.  matplotlib's own ``mplot3d`` sorts whole artists and not faces, so a ray that lies in front of one half of a
translucent sheet and behind the other is drawn wrongly.  This module projects every face, segment and point itself, sorts them together
by distance from the camera (the painter's algorithm) and hands the batches to ordinary two-dimensional matplotlib axes.  It adds no
dependency: numpy and matplotlib only, both imported inside the functions that use them (``CONTRIBUTING.md``).

Geometry lives in kilometres in a local frame whose x axis runs east (along the ground track), y north and z up, with the origin on the
Earth's surface under the point of interest.  :class:`Frame` turns (east arc, north arc, altitude) into that frame on a sphere, so
shells of constant altitude stay concentric.  A figure may stretch the vertical axis (``zex``); every drawing says so when it does.

Nothing here knows any physics.  The illustrative figures say in their captions what is schematic and what is read from a pinned result.
"""

from __future__ import annotations

import math
from collections.abc import Sequence
from dataclasses import dataclass, field
from typing import Any

import numpy as np

__all__ = [
    "R_EARTH_KM",
    "Theme",
    "LIGHT",
    "DARK",
    "Camera",
    "Frame",
    "Scene",
    "ne_colormap",
    "encode_movie",
    "render_rgba",
]

R_EARTH_KM = 6371.0


# -- themes ---------------------------------------------------------------------------------------------------------------------------


@dataclass(frozen=True)
class Theme:
    """Colours for one look.  ``LIGHT`` is for the Technical Volume page, ``DARK`` for the movies."""

    name: str
    bg: str
    ink: str
    ink2: str
    muted: str
    earth: tuple[float, float, float]
    earth_grid: tuple[float, float, float]
    sea: tuple[float, float, float]
    panel: str
    accent: str  # route-one colour
    accent2: str  # route-two colour
    warn: str
    good: str
    halo: str
    glow: bool
    cmap_stops: tuple[str, ...]
    craft: tuple[float, float, float]
    craft2: tuple[float, float, float]


LIGHT = Theme(
    name="light", bg="#fcfcfb", ink="#0b0b0b", ink2="#52514e", muted="#8a8983",
    earth=(0.80, 0.84, 0.80), earth_grid=(0.55, 0.62, 0.58), sea=(0.72, 0.82, 0.90), panel="#f1f0ec",
    accent="#2a78d6", accent2="#eb6834", warn="#e34948", good="#1baf7a", halo="#fcfcfb", glow=False,
    cmap_stops=("#eef4fc", "#b7d3f2", "#6aa2e6", "#2a78d6", "#f0b13c", "#eb6834", "#b8311b"),
    craft=(0.20, 0.22, 0.26), craft2=(0.92, 0.45, 0.20),
)

DARK = Theme(
    name="dark", bg="#070d18", ink="#f1f3f7", ink2="#b8c0cf", muted="#7c8799",
    earth=(0.10, 0.17, 0.22), earth_grid=(0.22, 0.34, 0.42), sea=(0.06, 0.13, 0.22), panel="#0f1828",
    accent="#5aa9ff", accent2="#ff9a52", warn="#ff6a5c", good="#4fd8a0", halo="#070d18", glow=True,
    cmap_stops=("#0b1a33", "#173a73", "#2a78d6", "#35c0c9", "#9be37a", "#f4d35e", "#ff8a4c"),
    craft=(0.86, 0.88, 0.92), craft2=(1.00, 0.70, 0.30),
)


def ne_colormap(theme: Theme):
    """The electron-density colour ramp of a theme, as a matplotlib colormap (dark to bright with density)."""
    from matplotlib.colors import LinearSegmentedColormap

    return LinearSegmentedColormap.from_list(f"ne_{theme.name}", list(theme.cmap_stops))


def _rgb(c: Any) -> np.ndarray:
    from matplotlib.colors import to_rgb

    return np.array(to_rgb(c), dtype=float) if isinstance(c, str) else np.asarray(c, dtype=float)[:3]


# -- camera and frame -----------------------------------------------------------------------------------------------------------------


@dataclass
class Camera:
    """A perspective camera looking from ``eye`` at ``target``; ``fov_deg`` is the vertical field of view."""

    eye: Sequence[float]
    target: Sequence[float]
    up: Sequence[float] = (0.0, 0.0, 1.0)
    fov_deg: float = 32.0
    _basis: tuple[np.ndarray, np.ndarray, np.ndarray] = field(init=False, repr=False, default=None)  # type: ignore[assignment]

    def __post_init__(self) -> None:
        self.eye = np.asarray(self.eye, dtype=float)
        self.target = np.asarray(self.target, dtype=float)
        f = self.target - self.eye
        f = f / np.linalg.norm(f)
        r = np.cross(f, np.asarray(self.up, dtype=float))
        r = r / np.linalg.norm(r)
        u = np.cross(r, f)
        self._basis = (r, u, f)
        self.focal = 1.0 / math.tan(math.radians(self.fov_deg) / 2.0)

    def cam(self, p: np.ndarray) -> np.ndarray:
        """Camera coordinates (right, up, forward) of world points ``p`` of shape (..., 3)."""
        d = np.asarray(p, dtype=float) - self.eye
        r, u, f = self._basis
        return np.stack([d @ r, d @ u, d @ f], axis=-1)

    def project(self, p: np.ndarray) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
        """Screen x, screen y (vertical half-height 1) and depth of world points."""
        c = self.cam(p)
        z = np.maximum(c[..., 2], 1e-6)
        return c[..., 0] / z * self.focal, c[..., 1] / z * self.focal, c[..., 2]


@dataclass(frozen=True)
class Frame:
    """The local frame under a point of the Earth's surface: x east, y north, z up, all in km.

    ``xyz(s, c, h)`` takes the arc east ``s`` and north ``c`` along the surface and the altitude ``h`` and returns the point on the
    sphere of radius ``R + h``, referred to the tangent plane at the origin.  For arcs of a few hundred kilometres it is the plane; for
    a few thousand kilometres it shows the curvature of the Earth and of every shell above it.
    """

    radius_km: float = R_EARTH_KM

    def xyz(self, s: Any, c: Any, h: Any) -> np.ndarray:
        s, c, h = np.broadcast_arrays(np.asarray(s, dtype=float), np.asarray(c, dtype=float), np.asarray(h, dtype=float))
        r = self.radius_km + h
        a, b = s / self.radius_km, c / self.radius_km
        x = r * np.sin(a) * np.cos(b)
        y = r * np.sin(b)
        z = r * np.cos(a) * np.cos(b) - self.radius_km
        return np.stack([x, y, z], axis=-1)


# -- the scene ------------------------------------------------------------------------------------------------------------------------


@dataclass
class _Faces:
    verts: np.ndarray  # (n, 4, 3) world, already stretched
    fc: np.ndarray  # (n, 4) RGBA
    ec: np.ndarray  # (n, 4) RGBA
    lw: float
    bias: float


@dataclass
class _Segs:
    p: np.ndarray  # (n, 2, 3)
    rgba: np.ndarray  # (n, 4)
    lw: np.ndarray  # (n,)
    bias: float


@dataclass
class _Dots:
    p: np.ndarray  # (n, 3)
    rgba: np.ndarray  # (n, 4)
    size: np.ndarray  # (n,) diameter in km (perspective) or points when ``pts`` is True
    pts: bool
    bias: float


@dataclass
class _Label:
    p: np.ndarray
    text: str
    kw: dict[str, Any]


class Scene:
    """A list of faces, segments, dots and labels drawn together, far to near.

    ``zex`` stretches every z coordinate (and so the curvature too) for a figure that would otherwise be a thin ribbon; the lighting is
    worked out after the stretch so it stays consistent.
    """

    def __init__(self, camera: Camera, theme: Theme = LIGHT, *, zex: float = 1.0, light: Sequence[float] = (-0.35, -0.45, 0.82)) -> None:
        self.camera = camera
        self.theme = theme
        self.zex = float(zex)
        lv = np.asarray(light, dtype=float)
        self.light = lv / np.linalg.norm(lv)
        self.faces: list[_Faces] = []
        self.segs: list[_Segs] = []
        self.dotlist: list[_Dots] = []
        self.labels: list[_Label] = []

    # -- helpers --
    def W(self, p: np.ndarray) -> np.ndarray:
        """World coordinates after the vertical stretch."""
        p = np.asarray(p, dtype=float)
        if self.zex == 1.0:
            return p
        q = p.copy()
        q[..., 2] = q[..., 2] * self.zex
        return q

    def _shade(self, v: np.ndarray, base: np.ndarray, ambient: float, strength: float) -> np.ndarray:
        n = np.cross(v[:, 2] - v[:, 0], v[:, 3] - v[:, 1])
        nn = np.linalg.norm(n, axis=1, keepdims=True)
        n = n / np.maximum(nn, 1e-12)
        to_cam = self.camera.eye - v.mean(axis=1)
        flip = np.sign(np.sum(n * to_cam, axis=1, keepdims=True))
        flip[flip == 0] = 1.0
        d = np.clip(np.sum(n * flip * self.light, axis=1), 0.0, 1.0)
        k = (1.0 - strength) + strength * (ambient + (1.0 - ambient) * d)
        return np.clip(base[..., :3] * k[:, None], 0.0, 1.0)

    # -- primitives --
    def surface(self, x: np.ndarray, y: np.ndarray, z: np.ndarray, *, color: Any = (0.6, 0.6, 0.6), alpha: float = 1.0,
                shade: float = 0.55, ambient: float = 0.45, edge: Any = None, edge_alpha: float | None = None, lw: float = 0.0,
                bias: float = 0.0, blend: bool = True) -> None:
        """A gridded surface of ``(ny, nx)`` nodes.  ``color`` is one colour, or an array of per-cell RGB or RGBA of shape (ny-1, nx-1, 3 or 4)."""
        p = self.W(np.stack([np.asarray(x, float), np.asarray(y, float), np.asarray(z, float)], axis=-1))
        v = np.stack([p[:-1, :-1], p[:-1, 1:], p[1:, 1:], p[1:, :-1]], axis=2).reshape(-1, 4, 3)
        ny, nx = p.shape[0] - 1, p.shape[1] - 1
        col = np.asarray(color, dtype=object) if isinstance(color, str) else np.asarray(color, dtype=float)
        if isinstance(color, str):
            base = np.tile(_rgb(color), (ny * nx, 1))
            a = np.full(ny * nx, alpha)
        elif col.ndim == 1:
            base = np.tile(col[:3], (ny * nx, 1))
            a = np.full(ny * nx, alpha)
        else:
            base = col.reshape(-1, col.shape[-1])[:, :3]
            a = col.reshape(-1, col.shape[-1])[:, 3] * alpha if col.shape[-1] == 4 else np.full(ny * nx, alpha)
        rgb = self._shade(v, base, ambient, shade)
        if blend and float(a.min()) < 0.99:
            # translucent cells seam badly when drawn one by one, so they are mixed with the background and drawn opaque
            rgb = a[:, None] * rgb + (1.0 - a[:, None]) * _rgb(self.theme.bg)
            a = np.ones_like(a)
        fc = np.concatenate([rgb, a[:, None]], axis=1)
        if edge is None:
            ec = fc.copy()
            opaque = bool(fc[:, 3].min() >= 0.99)
            ew = lw if lw > 0 else (0.9 if opaque else 0.0)
            ec[:, 3] = fc[:, 3] if ew > 0 else 0.0
        else:
            ec = np.tile(np.append(_rgb(edge), edge_alpha if edge_alpha is not None else alpha), (len(v), 1))
            ew = lw if lw > 0 else 0.4
        self.faces.append(_Faces(v, fc, ec, ew, bias))

    def polygon(self, pts: np.ndarray, *, color: Any, alpha: float = 1.0, shade: float = 0.4, ambient: float = 0.55, edge: Any = None,
                lw: float = 0.0, bias: float = 0.0) -> None:
        """A planar polygon of three to six vertices (drawn as a fan of quads)."""
        pts = self.W(np.asarray(pts, dtype=float))
        n = len(pts)
        c = pts.mean(axis=0)
        quads = []
        for i in range(n):
            quads.append(np.stack([c, pts[i], pts[(i + 1) % n], pts[(i + 1) % n]]))
        v = np.asarray(quads)
        rgb = self._shade(v, np.tile(_rgb(color), (n, 1)), ambient, shade)
        # the fan shares one normal, so shade it as one
        rgb[:] = rgb.mean(axis=0)
        fc = np.concatenate([rgb, np.full((n, 1), alpha)], axis=1)
        ec = fc.copy()
        ew = lw if lw > 0 else 0.8
        if edge is not None:
            ec = np.tile(np.append(_rgb(edge), alpha), (n, 1))
        self.faces.append(_Faces(v, fc, ec, ew, bias))

    def box(self, center: Sequence[float], size: Sequence[float], *, color: Any, alpha: float = 1.0, shade: float = 0.7, edge: Any = None,
            bias: float = 0.0, axes: np.ndarray | None = None) -> None:
        """A cuboid centred on ``center`` with side lengths ``size`` (km), optionally turned by the 3x3 ``axes``."""
        cx = np.asarray(center, dtype=float)
        sx, sy, sz = (np.asarray(size, dtype=float) / 2.0)
        corners = np.array([[a * sx, b * sy, c * sz] for a in (-1, 1) for b in (-1, 1) for c in (-1, 1)], dtype=float)
        if axes is not None:
            corners = corners @ np.asarray(axes, dtype=float).T
        corners = corners + cx
        idx = [(0, 1, 3, 2), (4, 5, 7, 6), (0, 1, 5, 4), (2, 3, 7, 6), (0, 2, 6, 4), (1, 3, 7, 5)]
        for q in idx:
            self.polygon(corners[list(q)], color=color, alpha=alpha, shade=shade, edge=edge, lw=0.5, bias=bias)

    def tube(self, a: Sequence[float], b: Sequence[float], radius: float, *, color: Any, alpha: float = 1.0, shade: float = 0.6, n: int = 14,
             radius_b: float | None = None, cap: bool = False, bias: float = 0.0) -> None:
        """A cylinder or cone from ``a`` (radius ``radius``) to ``b`` (radius ``radius_b``)."""
        a = np.asarray(a, dtype=float)
        b = np.asarray(b, dtype=float)
        rb = radius if radius_b is None else radius_b
        ax = b - a
        L = np.linalg.norm(ax)
        if L == 0:
            return
        ax = ax / L
        t = np.array([1.0, 0.0, 0.0]) if abs(ax[0]) < 0.9 else np.array([0.0, 1.0, 0.0])
        u = np.cross(ax, t)
        u /= np.linalg.norm(u)
        w = np.cross(ax, u)
        th = np.linspace(0, 2 * np.pi, n + 1)
        ring = np.cos(th)[:, None] * u + np.sin(th)[:, None] * w
        top = np.stack([a + radius * ring, b + rb * ring])  # (2, n+1, 3)
        self.surface(top[..., 0], top[..., 1], top[..., 2], color=color, alpha=alpha, shade=shade, bias=bias)

    def line(self, pts: np.ndarray, *, color: Any, lw: float = 1.6, alpha: float = 1.0, dash: tuple[float, float] | None = None,
             bias: float = 0.0, glow: bool | None = None, rgba: np.ndarray | None = None) -> None:
        """A polyline.  ``dash`` is (on, off) in km of arc; ``rgba`` gives a colour per segment instead of ``color``."""
        p = self.W(np.asarray(pts, dtype=float))
        if len(p) < 2:
            return
        if dash is not None:
            p, keep = _dashed(p, dash)
            seg = np.stack([p[:-1], p[1:]], axis=1)[keep]
            if rgba is not None:
                rgba = np.asarray(rgba)[: len(seg)]
        else:
            seg = np.stack([p[:-1], p[1:]], axis=1)
        if rgba is None:
            c = np.append(_rgb(color), alpha)
            col = np.tile(c, (len(seg), 1))
        else:
            col = np.asarray(rgba, dtype=float)
        use_glow = self.theme.glow if glow is None else glow
        if use_glow and lw >= 1.2:
            g = col.copy()
            g[:, 3] *= 0.16
            self.segs.append(_Segs(seg, g, np.full(len(seg), lw * 3.4), bias))
        self.segs.append(_Segs(seg, col, np.full(len(seg), lw), bias))

    def dots(self, pts: np.ndarray, *, color: Any, size_km: float = 8.0, alpha: float = 1.0, bias: float = 0.0, points: bool = False) -> None:
        """Round markers.  ``size_km`` is a diameter that shrinks with distance; with ``points`` it is a size in points."""
        p = self.W(np.atleast_2d(np.asarray(pts, dtype=float)))
        col = np.tile(np.append(_rgb(color), alpha), (len(p), 1)) if not (isinstance(color, np.ndarray) and color.ndim == 2) else color
        self.dotlist.append(_Dots(p, col, np.full(len(p), size_km, dtype=float), points, bias))

    def label(self, p: Sequence[float], text: str, **kw: Any) -> None:
        """A text label tied to a world point; drawn on top of everything.  See :meth:`render` for the keywords."""
        self.labels.append(_Label(self.W(np.asarray(p, dtype=float)), text, kw))

    def project(self, p: Sequence[float]) -> tuple[float, float]:
        x, y, _ = self.camera.project(self.W(np.asarray(p, dtype=float)))
        return float(x), float(y)

    # -- drawing --
    def render(self, ax, *, aspect: float | None = None) -> None:
        """Draw every item on ``ax`` (a two-dimensional axes) in painter's order, then the labels."""
        import matplotlib.patheffects as pe
        from matplotlib.collections import LineCollection, PolyCollection

        cam = self.camera
        # gather flat arrays of every item: kind, depth, index into its block
        blocks: list[tuple[str, int]] = []
        depths: list[np.ndarray] = []
        for i, f in enumerate(self.faces):
            c = cam.cam(f.verts)
            d = c[..., 2].mean(axis=1) - f.bias
            blocks.append(("f", i))
            depths.append(d)
        for i, s in enumerate(self.segs):
            c = cam.cam(s.p)
            d = c[..., 2].mean(axis=1) - s.bias
            blocks.append(("s", i))
            depths.append(d)
        for i, dd in enumerate(self.dotlist):
            c = cam.cam(dd.p)
            blocks.append(("d", i))
            depths.append(c[..., 2] - dd.bias)
        if depths:
            kind = np.concatenate([np.full(len(d), {"f": 0, "s": 1, "d": 2}[k]) for (k, _), d in zip(blocks, depths, strict=True)])
            bid = np.concatenate([np.full(len(d), j) for j, d in enumerate(depths)])
            loc = np.concatenate([np.arange(len(d)) for d in depths])
            dep = np.concatenate(depths)
            order = np.argsort(-dep, kind="stable")
            kind, bid, loc = kind[order], bid[order], loc[order]
            # cut the sorted list into runs of one kind and one block
            key = kind * 100000 + bid
            cuts = np.flatnonzero(np.diff(key)) + 1
            starts = np.concatenate([[0], cuts])
            ends = np.concatenate([cuts, [len(key)]])
            z = 1.0
            for a, b in zip(starts, ends, strict=True):
                k = kind[a]
                j = bid[a]
                idx = loc[a:b]
                _, bi = blocks[j]
                if k == 0:
                    f = self.faces[bi]
                    x, y, _d = cam.project(f.verts[idx])
                    polys = np.stack([x, y], axis=-1)
                    soft = bool(f.fc[idx, 3].min() < 0.99) and f.lw == 0.0
                    ax.add_collection(PolyCollection(polys, facecolors=f.fc[idx], edgecolors=f.ec[idx], linewidths=f.lw, zorder=z,
                                                     antialiaseds=not soft, joinstyle="round"))
                elif k == 1:
                    s = self.segs[bi]
                    x, y, _d = cam.project(s.p[idx])
                    segs = np.stack([x, y], axis=-1)
                    ax.add_collection(LineCollection(segs, colors=s.rgba[idx], linewidths=s.lw[idx], zorder=z, capstyle="round"))
                else:
                    dd = self.dotlist[bi]
                    x, y, dz = cam.project(dd.p[idx])
                    if dd.pts:
                        sz = dd.size[idx] ** 2
                    else:
                        # diameter in km -> points: screen units are half-heights; 1 screen unit = ax height / 2 in points
                        h_pts = ax.get_window_extent().height * 72.0 / ax.figure.dpi
                        sz = (dd.size[idx] / np.maximum(dz, 1e-6) * cam.focal * h_pts / 2.0) ** 2
                    ax.scatter(x, y, s=sz, c=dd.rgba[idx], linewidths=0, zorder=z)
                z += 1e-3
        # labels last
        t = self.theme
        for lb in self.labels:
            x, y, dz = cam.project(lb.p)
            kw = dict(lb.kw)
            dx, dy = kw.pop("dx", 0.0), kw.pop("dy", 0.0)
            color = kw.pop("color", t.ink)
            size = kw.pop("size", 9.5)
            weight = kw.pop("weight", "normal")
            ha = kw.pop("ha", "left")
            va = kw.pop("va", "center")
            arrow = kw.pop("arrow", False)
            box = kw.pop("box", False)
            ann_kw: dict[str, Any] = dict(textcoords="offset points", xytext=(dx, dy), fontsize=size, color=color, ha=ha, va=va,
                                          fontweight=weight, zorder=5000, annotation_clip=False)
            if arrow:
                ann_kw["arrowprops"] = dict(arrowstyle="-", color=kw.pop("arrow_color", t.ink2), lw=0.8, shrinkA=0, shrinkB=0)
            if box:
                ann_kw["bbox"] = dict(boxstyle="round,pad=0.25", fc=t.panel, ec=t.muted, lw=0.6, alpha=0.92)
            a = ax.annotate(lb.text, (float(x), float(y)), **ann_kw, **kw)
            if not box:
                a.set_path_effects([pe.withStroke(linewidth=2.6, foreground=t.halo, alpha=0.8)])
        # the axes: screen units, equal, no frame
        if aspect is None:
            bb = ax.get_window_extent()
            aspect = bb.width / max(bb.height, 1.0)
        ax.set_xlim(-aspect, aspect)
        ax.set_ylim(-1.0, 1.0)
        ax.set_aspect("equal")
        ax.axis("off")


def _dashed(p: np.ndarray, dash: tuple[float, float]) -> tuple[np.ndarray, np.ndarray]:
    """Resample a polyline so that segments alternate on and off along its arc length."""
    d = np.linalg.norm(np.diff(p, axis=0), axis=1)
    s = np.concatenate([[0.0], np.cumsum(d)])
    on, off = dash
    period = on + off
    n = max(int(math.ceil(s[-1] / (min(on, off) / 2.0))) + 1, 2)
    t = np.linspace(0.0, s[-1], n)
    q = np.stack([np.interp(t, s, p[:, k]) for k in range(3)], axis=1)
    mid = 0.5 * (t[:-1] + t[1:])
    keep = (mid % period) < on
    return q, keep


# -- helpers for the drawings ---------------------------------------------------------------------------------------------------------


def render_rgba(fig) -> np.ndarray:
    """The figure as an (h, w, 4) uint8 array, with the Agg canvas."""
    fig.canvas.draw()
    return np.asarray(fig.canvas.buffer_rgba()).copy()


def _find_ffmpeg() -> str | None:
    import os
    import shutil

    exe = os.environ.get("TSS_FFMPEG") or shutil.which("ffmpeg")
    if exe:
        return exe
    try:  # an optional package that bundles a binary
        import imageio_ffmpeg  # type: ignore[import-not-found]

        return imageio_ffmpeg.get_ffmpeg_exe()
    except Exception:
        return None


def _find_matlab() -> str | None:
    import os
    import shutil

    exe = os.environ.get("TSS_MATLAB") or shutil.which("matlab")
    if exe:
        return exe
    for root in ("C:/Program Files/MATLAB",):
        try:
            for name in sorted(os.listdir(root), reverse=True):
                cand = os.path.join(root, name, "bin", "matlab.exe")
                if os.path.exists(cand):
                    return cand
        except OSError:
            pass
    return None


def encode_movie(frame_dir: str, out_path: str, *, fps: int = 24, pattern: str = "f%05d.png") -> str:
    """Join numbered PNG frames into ``out_path`` and return how it was done.

    In order: ``ffmpeg`` (on the PATH, in ``TSS_FFMPEG`` or in ``imageio_ffmpeg``) writing H.264; MATLAB's ``VideoWriter`` (MPEG-4,
    H.264) started in batch mode; an animated GIF through Pillow (the extension is changed to ``.gif``).  None of the three is a
    dependency of the package.
    """
    import subprocess
    from pathlib import Path

    fdir = Path(frame_dir)
    out = Path(out_path)
    out.parent.mkdir(parents=True, exist_ok=True)
    ff = _find_ffmpeg()
    if ff:
        cmd = [ff, "-y", "-loglevel", "error", "-framerate", str(fps), "-i", str(fdir / pattern), "-c:v", "libx264", "-pix_fmt", "yuv420p",
               "-crf", "20", "-preset", "slow", "-movflags", "+faststart", str(out)]
        subprocess.run(cmd, check=True)
        return "ffmpeg"
    ml = _find_matlab()
    if ml:
        files = sorted(fdir.glob("f*.png"))
        script = (
            f"d = '{fdir.as_posix()}'; fl = dir(fullfile(d,'f*.png')); "
            f"v = VideoWriter('{out.as_posix()}','MPEG-4'); v.FrameRate = {fps}; v.Quality = 95; open(v); "
            "for k = 1:numel(fl), writeVideo(v, imread(fullfile(d, fl(k).name))); end; close(v);"
        )
        subprocess.run([ml, "-batch", script], check=True)
        if files:
            return "matlab"
    from PIL import Image

    gif = out.with_suffix(".gif")
    frames = [Image.open(p).convert("P", palette=Image.ADAPTIVE) for p in sorted(fdir.glob("f*.png"))]
    frames[0].save(gif, save_all=True, append_images=frames[1:], duration=int(1000 / fps), loop=0, optimize=True)
    return "pillow"
