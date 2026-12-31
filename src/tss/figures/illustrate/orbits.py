"""Layer: support
WP: WP8
Claims: C2, C3
Status: implemented
Requirements: SCI-10, SCI-11, SCI-12, SCI-22, SCI-24, SCI-26, MIS-02, MIS-03, MIS-07, MIS-10

How the two orbit classes gather the data: one day of ground tracks on the globe, with the post-sunset sector where depletions form.

The orbits are the project's own (``tss.platform.orbits.CircularOrbit``, classes O1 at 80 degrees for global morphology and O2 at 30 degrees for
bubble tracking, MIS-02), with its J2 nodal precession, so the tracks and the drift of the local time are the ones of the platform tests.  The
sector of 18:00 to 03:00 local time (MIS-07, SCI-26) is shaded along the magnetic equator.  What is schematic: the magnetic equator is the one of a
centred dipole (pole at 80.7 N, 72.7 W), the depletion patches are drawn by hand to show where such structures sit and are not data, and the Earth
carries no coastlines.  Route two's follower is drawn 10 minutes behind the leader on O2.
"""

from __future__ import annotations

import math
import textwrap
from dataclasses import dataclass

import numpy as np

from tss.figures.illustrate.common import (
    canvas,
    chip,
    clamp01,
    foot_note,
    panel,
    title_block,
    txt,
)
from tss.figures.scene3d import Camera, Scene, Theme

ALT_KM = 700.0  # the design altitude of the M4 gate
R_DRAW = 6371.0
SUN_DEC_DEG = -23.1  # 31 December
DURATION_S = 40.0
POLE_LAT, POLE_LON = 80.7, -72.7


def _xyz(lat_deg, lon_deg, r) -> np.ndarray:
    la, lo = np.radians(lat_deg), np.radians(lon_deg)
    return np.stack([r * np.cos(la) * np.cos(lo), r * np.cos(la) * np.sin(lo), r * np.sin(la)], axis=-1)


def mag_lat_deg(lat_deg, lon_deg):
    la, lo = np.radians(lat_deg), np.radians(lon_deg)
    pl, pn = math.radians(POLE_LAT), math.radians(POLE_LON)
    s = np.sin(la) * math.sin(pl) + np.cos(la) * math.cos(pl) * np.cos(lo - pn)
    return np.degrees(np.arcsin(np.clip(s, -1, 1)))


class Constellation:
    """The orbits of the picture: O1 (one node), O2 (a leader and a follower 10 minutes behind), the sun and the Earth's turn."""

    def __init__(self) -> None:
        from tss.platform.orbits import EARTH_ROTATION_RAD_PER_S, orbit_classes

        oc = orbit_classes(ALT_KM * 1e3)
        self.o1 = oc["O1"]
        self.o2 = oc["O2"]
        self.o1.raan0_deg, self.o1.u0_deg = 40.0, 0.0
        self.o2.raan0_deg, self.o2.u0_deg = 60.0, 100.0
        self.we = EARTH_ROTATION_RAD_PER_S
        self.gmst0 = math.radians(260.0)  # sub-solar longitude +100 deg at t = 0, so the dusk side crosses the view at about 4 to 10 h
        self.sun_eci = np.array([math.cos(math.radians(SUN_DEC_DEG)), 0.0, math.sin(math.radians(SUN_DEC_DEG))])

    def sun_ecef(self, t_s: float) -> np.ndarray:
        g = self.gmst0 + self.we * t_s
        c, s = math.cos(-g), math.sin(-g)
        R = np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]])
        return R @ self.sun_eci

    def latlon(self, orbit, t_s, lag_s: float = 0.0):
        t = np.atleast_1d(np.asarray(t_s, dtype=float)) - lag_s
        out = np.array([orbit.ecef_state(float(x), self.gmst0)[0] for x in t]) / 1e3
        lat = np.degrees(np.arcsin(out[:, 2] / np.linalg.norm(out, axis=1)))
        lon = np.degrees(np.arctan2(out[:, 1], out[:, 0]))
        return lat, lon

    def sub_solar_lon(self, t_s: float) -> float:
        s = self.sun_ecef(t_s)
        return math.degrees(math.atan2(s[1], s[0]))


def local_time_h(lon_deg, sub_solar_lon_deg):
    return (12.0 + (np.asarray(lon_deg) - sub_solar_lon_deg) / 15.0) % 24.0


@dataclass
class OrbitState:
    t_h: float = 0.0  # hours since the start of the day
    headline: str = ""
    sub: str = ""
    lon0: float = -40.0
    card: bool = False


def state_at(t: float) -> OrbitState:
    """The movie timeline: one day in DURATION_S seconds."""
    if t < 3.0:
        return OrbitState(0.0, "Two orbits, two jobs", "O1 is nearly polar and sees every latitude. O2 stays within 30° of the equator, where plasma depletions form.", lon0=-40.0)
    p = clamp01((t - 3.0) / (DURATION_S - 3.0 - 1.0))
    th = 24.0 * p
    if th < 8.0:
        sub = "O1, nearly polar: in one day it crosses every latitude and every longitude (SCI-11)."
    elif th < 16.0:
        sub = "O2, within 30° of the equator, stays on the belt where depletions form, and a follower 10 minutes behind looks at the same ground track again (MIS-10)."
    else:
        sub = "The shaded sector is 18:00 to 03:00 local time, after sunset, when depletions form. O2's orbit precesses, so it samples every local time over weeks (MIS-03, SCI-26)."
    return OrbitState(th, "One day of data collection", sub, lon0=-40.0 + 30.0 * p)


def draw_orbits(theme: Theme, st: OrbitState, con: Constellation, *, size_in: tuple[float, float] = (12.8, 7.2), dpi: int = 100, still: bool = False):
    W, H = size_in
    fig = canvas(theme, W, H, dpi)
    t_s = st.t_h * 3600.0
    # ---- globe
    lon0 = con.sub_solar_lon(t_s) + 75.0  # the view follows the sun, so the evening belt stays in front and the Earth turns beneath
    lat0 = 22.0
    eye = _xyz(lat0, lon0, 36000.0)
    sc = Scene(Camera(eye=eye, target=(0, 0, 0), up=(0, 0, 1), fov_deg=26.0), theme)
    sc.light = con.sun_ecef(t_s)
    nlat, nlon = 46, 92
    la = np.linspace(-90, 90, nlat)
    lo = np.linspace(-180, 180, nlon)
    LO, LA = np.meshgrid(lo, la)
    P = _xyz(LA, LO, R_DRAW)
    # cell colours: sea, shaded by the sun; the evening sector along the magnetic equator tinted
    cl = 0.25 * (LA[:-1, :-1] + LA[1:, :-1] + LA[:-1, 1:] + LA[1:, 1:])
    co = 0.25 * (LO[:-1, :-1] + LO[1:, :-1] + LO[:-1, 1:] + LO[1:, 1:])
    lt = local_time_h(co, con.sub_solar_lon(t_s))
    ml = mag_lat_deg(cl, co)
    sector = ((lt >= 18.0) | (lt < 3.0)) & (np.abs(ml) < 18.0)
    base = np.tile(np.array(theme.sea) * (2.0 if theme.name == "dark" else 1.0), cl.shape + (1,))
    base = np.clip(base, 0, 1)
    tint = np.array([0.95, 0.55, 0.15]) if theme.name == "dark" else np.array([0.97, 0.72, 0.45])
    base[sector] = 0.45 * base[sector] + 0.55 * tint
    rgba = np.concatenate([base, np.ones(cl.shape + (1,))], axis=-1)
    sc.surface(P[..., 0], P[..., 1], P[..., 2], color=rgba, shade=0.85, ambient=0.30 if theme.name == "dark" else 0.40)
    # graticule and equators
    for lat in (-60, -30, 0, 30, 60):
        ll = np.linspace(-180, 180, 120)
        sc.line(_xyz(np.full_like(ll, lat), ll, R_DRAW + 8), color=theme.earth_grid, lw=0.6, alpha=0.7, glow=False, bias=30)
    for lon in range(-180, 180, 30):
        ll = np.linspace(-90, 90, 60)
        sc.line(_xyz(ll, np.full_like(ll, lon), R_DRAW + 8), color=theme.earth_grid, lw=0.5, alpha=0.5, glow=False, bias=30)
    # magnetic equator (centred dipole)
    lons = np.linspace(-180, 180, 361)
    pl, pn = math.radians(POLE_LAT), math.radians(POLE_LON)
    mlat = np.degrees(np.arctan(-np.cos(np.radians(lons) - pn) * math.cos(pl) / math.sin(pl)))
    sc.line(_xyz(mlat, lons, R_DRAW + 12), color=theme.warn, lw=1.3, alpha=0.9, bias=35, glow=False)
    # hand-drawn depletion patches along the evening magnetic equator (schematic)
    rng = np.random.default_rng(7)
    sub = con.sub_solar_lon(t_s)
    for k in range(9):
        lt_k = 19.0 + k * 0.9 + rng.uniform(-0.2, 0.2)
        if lt_k >= 27.0:
            continue
        lon_k = ((sub + 15.0 * (lt_k - 12.0) + 180.0) % 360.0) - 180.0
        ml_k = float(np.degrees(np.arctan(-np.cos(np.radians(lon_k) - pn) * math.cos(pl) / math.sin(pl))))
        sc.dots(_xyz(ml_k + rng.uniform(-4, 4), lon_k, R_DRAW + 20), color=theme.accent, size_km=190.0, alpha=0.9, bias=40)
    # tracks and craft
    n_trail = 300
    dt_trail = 60.0
    tt = t_s - np.arange(n_trail)[::-1] * dt_trail
    keep = np.arange(n_trail)[::-1] * dt_trail <= max(t_s, 4 * 60.0)
    tt = tt[keep]
    for orb, col, lag, _lab in ((con.o1, theme.accent, 0.0, "O1"), (con.o2, theme.accent2, 0.0, "O2"), (con.o2, theme.accent2, 600.0, "O2")):
        lat, lon = con.latlon(orb, tt, lag_s=lag)
        pts = _xyz(lat, lon, R_DRAW + 25)
        a = np.linspace(0.22, 1.0, len(pts) - 1)
        rg = np.tile(np.append(np.array(__import__("matplotlib.colors", fromlist=["to_rgb"]).to_rgb(col)), 1.0), (len(pts) - 1, 1))
        rg[:, 3] = a
        # break the line where the track crosses the date line
        jump = np.abs(np.diff(lon)) > 180
        rg[jump, 3] = 0.0
        sc.line(pts, color=col, lw=2.0, rgba=rg, bias=60, glow=False)
        la1, lo1 = con.latlon(orb, np.array([t_s]), lag_s=lag)
        sc.dots(_xyz(la1, lo1, R_DRAW + ALT_KM), color=col, size_km=330.0 if lag == 0 else 250.0, bias=80)
    ax = fig.add_axes([0.0, 0.05, 0.62, 0.86], facecolor=theme.bg)
    sc.render(ax, aspect=0.62 * W / (0.86 * H))
    # ---- right panels
    a1 = panel(fig, (0.675, 0.12, 0.30, 0.34), theme, title="O2: local time of its equator crossings")
    o2 = con.o2
    days = np.linspace(0, 60, 400)
    raan = math.radians(o2.raan0_deg) + o2.raan_rate * days * 86400.0
    alpha_s = math.radians(0.98565) * days
    lt_a = (12.0 + np.degrees(raan - alpha_s) / 15.0) % 24.0
    lt_d = (lt_a + 12.0) % 24.0
    a1.axhspan(18, 24, color=theme.accent2, alpha=0.18, lw=0)
    a1.axhspan(0, 3, color=theme.accent2, alpha=0.18, lw=0)
    for arr in (lt_a, lt_d):
        d = np.where(np.abs(np.diff(arr, prepend=arr[0])) > 12, np.nan, arr)
        a1.plot(days, d, color=theme.ink2, lw=1.4)
    a1.set_ylim(0, 24)
    a1.set_xlim(0, 60)
    a1.set_yticks([0, 6, 12, 18, 24])
    a1.set_xlabel("days", fontsize=9)
    a1.set_ylabel("local time (h)", fontsize=9)
    a1.text(59, 21, "18–03 h", color=theme.accent2, ha="right", fontsize=8.5, fontweight="bold")
    full = o2.days_for_full_lt_coverage
    a1.text(1.0, 6.4, f"one node goes round the clock in {full:.0f} days;\nascending and descending\ntogether: every local time in {full/2:.0f} days", color=theme.ink2, fontsize=8.5)
    # words
    y0 = 0.835
    rows = [("O1", theme.accent, "inclination ≥80°, global morphology (SCI-11: all latitudes, longitudes, local times)"),
            ("O2", theme.accent2, "inclination ≤30°, bubble tracking; pair 6.6–10 min apart (MIS-10, SCI-23, SCI-24)")]
    for lab, col, s in rows:
        txt(fig, 0.675, y0, lab, theme, size=12, weight="bold", color=col)
        txt(fig, 0.715, y0, "\n".join(textwrap.wrap(s, 46)), theme, size=9.2, va="center")
        y0 -= 0.095
    txt(fig, 0.675, y0 - 0.015, "Orange belt: 18:00–03:00 local time along the\nmagnetic equator (MIS-07). Blue dots: depletions,\nhand-drawn to show where they sit.", theme, size=8.5, color=theme.ink2, va="top")
    title_block(fig, theme, st.headline or "The orbits", st.sub)
    if not still:
        txt(fig, 0.03, 0.115, f"{int(st.t_h):02d}:{int((st.t_h % 1) * 60):02d} h", theme, size=20, weight="bold", color=theme.ink2)
    chip(fig, theme, 0.02, 0.043, "SCHEMATIC EARTH · ORBITS FROM THE PLATFORM MODEL", color=theme.muted, size=7.6)
    foot_note(fig, theme, f"{ALT_KM:.0f} km, circular, with J2 precession (tss.platform.orbits). Centred-dipole magnetic equator; depletion patches hand-drawn; no coastlines. "
              f"Sub-solar latitude {SUN_DEC_DEG}° (31 December).", y=0.006, size=7.4)
    return fig
