"""Layer: L1
WP: WP2, WP7
Claims: C2
Status: implemented
Requirements: SCI-01

One-hop ground-to-ground HF rays through a spherically stratified ionosphere: ground range, group path, skip distance and MUF.

Why it exists
-------------
The topside sounder reaches the F2 peak and everything above it.  Skywave HF (over-the-horizon radar, geolocation) turns at or
below the peak.  To say how the one bears on the other, the study ``topside_bottomside_link`` needs the oblique observables of a
profile (ground range of a ray, its group delay, the skip distance of a frequency, the MUF of a ground range) for thousands of
profiles, and the existing stratified code (:mod:`tss.l1_propagation.stratified_link`) joins two satellites, not two points on
the ground.  This module is that missing piece, and it is checked against PHaRLAP's ``raytrace_3d`` through the same profile
(``matlab/tss/tss_oblique_ground.m``, the study's check).

The ray
-------
Field-free, collision-free (the ordinary wave of a cold plasma), a spherical Earth of radius ``R_EARTH_KM``.  Bouguer's
invariant ``K = mu r cos(beta)`` is fixed by the launch elevation, ``K = R cos(beta_0)``, and a ray turns where
``g(r) = mu(r)^2 r^2 - K^2`` first reaches zero on the way up.  With ``mu^2 = 1 - (f_N / f)^2``:

    ground range  D  = 2 R  int_R^{r_t}  K dr / (r sqrt(g))          (one hop, both legs)
    group path    P' = 2    int_R^{r_t}  r  dr / sqrt(g)

``r = r_t - tau^2`` removes the square-root singularity at the turning point, so a fixed Gauss-Legendre rule is accurate.
A ray whose ``g`` stays positive up to the top of the table has penetrated: no echo, no landing.

Where it is not PHaRLAP
-----------------------
No magnetic field (so no X mode, and the O-mode cutoff is at ``f_N = f cos(beta_0)`` exactly), no horizontal gradient, no
absorption, no D region (the table starts at ``alt_km[0]``, with zero density below it).  Those omissions are identical for the
truth, the reference and the updated profile of a study, so they cancel in a difference; they do not cancel in an absolute
number, which is why the study reports differences only.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

__all__ = ["R_EARTH_KM", "F_REGION_MIN_KM", "GroundProfile", "trace", "skip_curve_km", "skip_distance_km", "muf_mhz", "low_branch", "low_ray_for"]

R_EARTH_KM = 6371.0
#: Plasma frequency squared per electron density: f_N [MHz]^2 = 80.61e-12 * Ne [m^-3]  (f_N = 8.98 sqrt(Ne) Hz).
_FN2_PER_M3 = 80.6e-12  # f_N^2 = 80.6 Ne in Hz^2, which is 80.6e-12 Ne in MHz^2
_N_GL = 96
_N_PANEL = 4
_GL_X, _GL_W = np.polynomial.legendre.leggauss(_N_GL)


@dataclass
class GroundProfile:
    """A tabulated electron density profile, density against height, evaluated at 0.5 km on a spherical Earth.

    ``alt_km`` and ``ne_m3`` are the table; below ``alt_km[0]`` the density is zero and above ``alt_km[-1]`` it is held at the
    last value (a ray that gets there has penetrated, and the study keeps the table well above the peak).
    """

    alt_km: np.ndarray
    ne_m3: np.ndarray
    label: str = ""
    dh_km: float = 0.5
    earth_radius_km: float = R_EARTH_KM
    # filled in __post_init__
    h_grid_km: np.ndarray | None = None
    fn2_mhz2: np.ndarray | None = None
    fo_mhz: float = float("nan")
    hm_km: float = float("nan")

    def __post_init__(self) -> None:
        alt = np.asarray(self.alt_km, dtype=float)
        ne = np.clip(np.asarray(self.ne_m3, dtype=float), 0.0, None)
        ne = np.where(np.isfinite(ne), ne, 0.0)
        if alt.ndim != 1 or alt.shape != ne.shape or alt.size < 3 or np.any(np.diff(alt) <= 0):
            raise ValueError("GroundProfile needs strictly increasing alt_km and ne_m3 of the same length")
        top = float(alt[-1])
        h = np.arange(0.0, top + 0.5 * self.dh_km, self.dh_km)
        n = np.interp(h, alt, ne, left=0.0)
        n[h < alt[0]] = 0.0
        self.h_grid_km = h
        self.fn2_mhz2 = _FN2_PER_M3 * n
        k = int(np.argmax(n))
        self.fo_mhz = float(np.sqrt(self.fn2_mhz2[k]))
        self.hm_km = float(h[k])

    # ------------------------------------------------------------------ helpers
    def x_at(self, r_km: np.ndarray, f_mhz: np.ndarray) -> np.ndarray:
        """``(f_N / f)^2`` at radius ``r_km`` for frequency ``f_mhz`` (arrays broadcast)."""
        h = np.asarray(r_km) - self.earth_radius_km
        fn2 = np.interp(h, self.h_grid_km, self.fn2_mhz2)
        return fn2 / np.asarray(f_mhz) ** 2


def _g(profile: GroundProfile, r: np.ndarray, f: np.ndarray, k: np.ndarray) -> np.ndarray:
    return (1.0 - profile.x_at(r, f)) * r * r - k * k


def trace(profile: GroundProfile, f_mhz, elev_deg) -> dict[str, np.ndarray]:
    """One hop from the ground at each (frequency, elevation) pair (broadcast to one array).

    Returns arrays ``reflects`` (bool), ``ground_km`` and ``group_km`` (NaN where no ray returns), ``h_turn_km``.
    """
    f, beta = np.broadcast_arrays(np.asarray(f_mhz, dtype=float), np.asarray(elev_deg, dtype=float))
    shape = f.shape
    f = f.ravel()
    beta = np.deg2rad(beta.ravel())
    n = f.size
    r0 = profile.earth_radius_km
    k = r0 * np.cos(beta)
    rg = r0 + profile.h_grid_km                                   # radial grid
    fn2 = profile.fn2_mhz2
    ground = np.full(n, np.nan)
    group = np.full(n, np.nan)
    h_turn = np.full(n, np.nan)
    reflects = np.zeros(n, dtype=bool)
    # first grid index where g <= 0 for each ray, in blocks to bound memory
    block = max(1, int(4e6 // rg.size))
    for s in range(0, n, block):
        e = min(n, s + block)
        gg = (1.0 - fn2[None, :] / f[s:e, None] ** 2) * rg[None, :] ** 2 - k[s:e, None] ** 2
        neg = gg <= 0.0
        has = neg.any(axis=1) & (np.cos(beta[s:e]) < 1.0)
        first = np.argmax(neg, axis=1)
        js = np.flatnonzero(has & (first > 0))
        if js.size:
            ii = s + js
            a = rg[first[js] - 1].copy()
            b = rg[first[js]].copy()
            fi, ki = f[ii], k[ii]
            for _ in range(40):
                m = 0.5 * (a + b)
                pos = _g(profile, m, fi, ki) > 0.0
                a = np.where(pos, m, a)
                b = np.where(pos, b, m)
            h_turn[ii] = 0.5 * (a + b) - r0
            reflects[ii] = True
    idx = np.flatnonzero(reflects)
    if idx.size:
        rt = r0 + h_turn[idx]
        ki, fi = k[idx], f[idx]
        t_max = np.sqrt(np.maximum(rt - r0, 1e-9))
        edges = np.linspace(0.0, 1.0, _N_PANEL + 1)
        d_acc = np.zeros(idx.size)
        p_acc = np.zeros(idx.size)
        for p in range(_N_PANEL):
            a, b = edges[p], edges[p + 1]
            xs = 0.5 * (b - a) * _GL_X + 0.5 * (a + b)                   # 0..1 fraction of t_max
            ws = 0.5 * (b - a) * _GL_W
            tau = t_max[:, None] * xs[None, :]                            # (m, nodes)
            r = rt[:, None] - tau * tau
            x = profile.x_at(r, fi[:, None])
            gq = np.maximum((1.0 - x) * r * r - ki[:, None] ** 2, 1e-30)
            jac = 2.0 * tau * t_max[:, None] * ws[None, :]                # dr = 2 tau dtau, dtau = t_max dx
            inv = jac / np.sqrt(gq)
            d_acc += (ki[:, None] / r * inv).sum(axis=1)
            p_acc += (r * inv).sum(axis=1)
        ground[idx] = 2.0 * r0 * d_acc
        group[idx] = 2.0 * p_acc
    return {"reflects": reflects.reshape(shape), "ground_km": ground.reshape(shape), "group_km": group.reshape(shape),
            "h_turn_km": h_turn.reshape(shape)}


#: A ray counts as an F-region (F1 or F2) echo only if it turns at or above this height; E-layer echoes, sporadic or regular, are left out of the
#: skip distance, the MUF and the low-ray searches, because the study is about the F2 peak and the E mode is not.
F_REGION_MIN_KM = 150.0

_BETA_SCAN = np.concatenate([np.arange(1.0, 10.0, 0.5), np.arange(10.0, 40.0, 1.0), np.arange(40.0, 89.5, 2.0)])


def skip_curve_km(profile: GroundProfile, f_mhz) -> np.ndarray:
    """Skip distance of each frequency: the shortest ground range any ray reaches; 0 if a near-vertical ray reflects, inf if none does.

    Two passes, both vectorised over frequency: a scan of elevations, then a fine grid around the shortest range found.
    """
    f = np.atleast_1d(np.asarray(f_mhz, dtype=float))
    b = _BETA_SCAN
    t = trace(profile, f[:, None], b[None, :])
    refl = t["reflects"] & (t["h_turn_km"] >= F_REGION_MIN_KM)
    d = np.where(refl, t["ground_km"], np.inf)
    out = d.min(axis=1)
    i = d.argmin(axis=1)
    out = np.where(refl[:, -1], 0.0, out)
    live = np.isfinite(out) & (out > 0.0)
    if live.any():
        lo = b[np.maximum(i - 1, 0)]
        hi = b[np.minimum(i + 1, b.size - 1)]
        fine = lo[:, None] + (hi - lo)[:, None] * np.linspace(0.0, 1.0, 33)[None, :]
        tf = trace(profile, f[:, None], fine)
        d2 = np.where(tf["reflects"] & (tf["h_turn_km"] >= F_REGION_MIN_KM), tf["ground_km"], np.inf).min(axis=1)
        out = np.where(live, np.minimum(out, d2), out)
    return out


def skip_distance_km(profile: GroundProfile, f_mhz: float) -> float:
    return float(skip_curve_km(profile, [f_mhz])[0])


def muf_mhz(profile: GroundProfile, ground_km, *, f_max_mhz: float = 60.0, n_bisect: int = 10) -> np.ndarray:
    """The highest frequency whose skip distance is within each ``ground_km`` (one-hop MUF); NaN if none works.

    The skip distance of a frequency rises with frequency, so the MUF of a range is the crossing of that curve with the range:
    found on a 0.5 MHz scan from 0.8 foF2 and then by bisection, all ranges at once.
    """
    d_arr = np.atleast_1d(np.asarray(ground_km, dtype=float))
    f0 = max(1.0, 0.8 * profile.fo_mhz)
    coarse = np.arange(f0, f_max_mhz + 1e-9, 0.5)
    s = skip_curve_km(profile, coarse)
    out = np.full(d_arr.shape, np.nan)
    a = np.full(d_arr.shape, np.nan)
    b = np.full(d_arr.shape, np.nan)
    for j, d in enumerate(d_arr):
        ok = np.flatnonzero(s <= d)
        if ok.size == 0:
            continue
        i = int(ok[-1])
        if i + 1 >= coarse.size:
            out[j] = coarse[i]
            continue
        a[j], b[j] = coarse[i], coarse[i + 1]
    live = np.isfinite(a)
    for _ in range(n_bisect):
        if not live.any():
            break
        m = 0.5 * (a[live] + b[live])
        ok = skip_curve_km(profile, m) <= d_arr[live]
        idx = np.flatnonzero(live)
        a[idx[ok]] = m[ok]
        b[idx[~ok]] = m[~ok]
    out[live] = 0.5 * (a[live] + b[live])
    return out


def low_branch(profile: GroundProfile, f_mhz: float) -> dict[str, np.ndarray]:
    """Ground range and group path of the low-ray branch of one frequency: elevations from 1 degree up to the shortest range.

    Empty arrays if no ray reflects.  ``ground_km`` falls and ``group_km`` falls (to near the skip ray) along it.
    """
    t = trace(profile, f_mhz, _BETA_SCAN)
    refl = t["reflects"] & (t["h_turn_km"] >= F_REGION_MIN_KM)
    if not refl.any():
        e = np.array([])
        return {"elev_deg": e, "ground_km": e, "group_km": e}
    d = np.where(refl, t["ground_km"], np.inf)
    i_min = int(np.argmin(d))
    sel = np.flatnonzero(refl[: i_min + 1])
    return {"elev_deg": _BETA_SCAN[sel], "ground_km": t["ground_km"][sel], "group_km": t["group_km"][sel]}


def low_ray_for(profile: GroundProfile, f_mhz: float, value_km: float, *, by: str = "ground") -> dict[str, float] | None:
    """The low ray of ``f_mhz`` whose ground range (``by='ground'``) or group path (``by='group'``) is ``value_km``, or None.

    The crossing nearest the low-elevation end of the branch is refined by three passes of a 17-point grid.
    """
    br = low_branch(profile, f_mhz)
    key = "ground_km" if by == "ground" else "group_km"
    v = br[key]
    if v.size < 2:
        return None
    s = np.sign(v - value_km)
    cross = np.flatnonzero(s[:-1] * s[1:] <= 0)
    if cross.size == 0:
        return None
    a, b = br["elev_deg"][cross[0]], br["elev_deg"][cross[0] + 1]
    for _ in range(3):
        grid = np.linspace(a, b, 17)
        t = trace(profile, f_mhz, grid)
        ok = t["reflects"] & (t["h_turn_km"] >= F_REGION_MIN_KM)
        val = np.where(ok, t[key], np.nan)
        # a ray that no longer reflects lies past the shortest range: treat it as below the target
        sg = np.where(ok, np.sign(val - value_km), -1.0)
        c = np.flatnonzero(sg[:-1] * sg[1:] <= 0)
        if c.size == 0:
            return None
        a, b = grid[c[0]], grid[c[0] + 1]
    m = 0.5 * (a + b)
    t = trace(profile, f_mhz, m)
    if not bool(t["reflects"]) or float(t["h_turn_km"]) < F_REGION_MIN_KM:
        return None
    return {"elev_deg": float(m), "ground_km": float(t["ground_km"]), "group_km": float(t["group_km"]), "h_turn_km": float(t["h_turn_km"])}
