"""Layer: L1
WP: WP2, WP5
Claims: C3, C5
Status: implemented (closure in a spherically stratified ionosphere, no field)
Requirements: MIS-06, SCI-28

Whether an oblique link between two spacecraft closes, for a whole constellation at once.

Two spacecraft at the same radius in a spherically stratified ionosphere are joined by a reflected ray at a frequency ``f``
only when their central angle ``Theta`` lies on the reflected branch of the ``Theta(K)`` curve of that frequency
(:func:`tss.l1_propagation.link_table._branch`).  The branch depends on the profile, the radius and the frequency and not on
the pair, so it is computed once per frequency and every pair of a constellation is then a comparison of its central angle
with ``[theta_lo, theta_hi]``.  That is exact in a spherically symmetric ionosphere and replaces the flat-mirror prefilter
and the homing search of a ray tracer for that case.  It does not hold for a horizontal gradient, the magnetic field, a
bubble wall or a pair at different radii, and ``oblique_b2`` checks it against PHaRLAP with IRI where the gradient is real.

A vertical link of one spacecraft to itself is the case ``Theta = 0`` and closes for ``f_N(spacecraft) < f < f_peak``.
"""

from __future__ import annotations

import math

import numpy as np
from scipy.interpolate import PchipInterpolator

from tss.l1_propagation.link_table import _branch
from tss.l1_propagation.stratified_link import ChapmanProfile
from tss.platform.orbits import CircularOrbit

__all__ = ["TabulatedProfile", "chapman_class", "closure_ranges", "vertical_closes", "central_angles", "walker_orbits",
           "unit_vectors", "plasma_frequency_hz"]

K806 = 80.6164


class TabulatedProfile:
    """An electron density profile from a table (``alt_m``, ``ne_m3``), with the two methods the link code calls.

    The density is interpolated with a monotone cubic in ``log N`` and held at the end values outside the table, so a
    profile that starts at 60 km or higher is zero-ish below it and flat above its top.
    """

    def __init__(self, alt_m: np.ndarray, ne_m3: np.ndarray) -> None:
        a = np.asarray(alt_m, dtype=float)
        n = np.maximum(np.asarray(ne_m3, dtype=float), 1.0)
        order = np.argsort(a)
        self.alt_m, self.ne_m3 = a[order], n[order]
        self._ln = PchipInterpolator(self.alt_m, np.log(self.ne_m3), extrapolate=False)

    def density(self, alt_m) -> np.ndarray:
        h = np.clip(np.asarray(alt_m, dtype=float), self.alt_m[0], self.alt_m[-1])
        return np.exp(self._ln(h))

    def d_density(self, alt_m) -> np.ndarray:
        h = np.asarray(alt_m, dtype=float)
        inside = (h >= self.alt_m[0]) & (h <= self.alt_m[-1])
        hc = np.clip(h, self.alt_m[0], self.alt_m[-1])
        return np.where(inside, self.density(hc) * self._ln.derivative()(hc), 0.0)


def chapman_class(fo_hz: float, hm_m: float, scale_height_m: float, c: float = 0.5) -> ChapmanProfile:
    """One Chapman layer from foF2 (the ionosonde convention ``f_N^2 = 80.6 N``), its height and scale height."""
    return ChapmanProfile(layers=((float(fo_hz) ** 2 / 80.6, float(hm_m), float(scale_height_m), float(scale_height_m), float(c)),))


def plasma_frequency_hz(profile, alt_m) -> np.ndarray:
    return np.sqrt(K806 * np.asarray(profile.density(alt_m), dtype=float))


def closure_ranges(profile, r_sat_m: float, freqs_hz: np.ndarray, *, n_scan: int = 240, n_fine: int = 160) -> np.ndarray:
    """``(n_freq, 2)`` array of ``theta_lo, theta_hi`` (radians) of the reflected branch, NaN where no branch exists."""
    out = np.full((len(freqs_hz), 2), np.nan)
    for i, f in enumerate(np.asarray(freqs_hz, dtype=float)):
        b = _branch(profile, float(f), float(r_sat_m), n_scan, n_fine)
        if b is not None:
            th = b[1]
            out[i] = (float(np.min(th)), float(np.max(th)))
    return out


def vertical_closes(profile, alt_m: float, freqs_hz: np.ndarray) -> np.ndarray:
    """A vertical echo returns when ``f`` is above the plasma frequency at the spacecraft and below the layer's peak."""
    h = np.arange(60e3, float(alt_m) + 1.0, 2e3)
    f_peak = float(np.max(plasma_frequency_hz(profile, h)))
    f_sat = float(plasma_frequency_hz(profile, float(alt_m)))
    f = np.asarray(freqs_hz, dtype=float)
    return (f > f_sat) & (f < f_peak)


def unit_vectors(orbits: list[CircularOrbit], t_s: float) -> np.ndarray:
    """Unit position vectors (n, 3) of the spacecraft at ``t_s`` seconds, in the Earth-fixed frame."""
    r = np.array([o.ecef_state(float(t_s))[0] for o in orbits], dtype=float)
    return r / np.linalg.norm(r, axis=1, keepdims=True)


def central_angles(u: np.ndarray) -> np.ndarray:
    """The (n, n) central angles in radians between unit vectors."""
    return np.arccos(np.clip(u @ u.T, -1.0, 1.0))


def walker_orbits(altitude_m: float, inclination_deg: float, n_sat: int, n_planes: int, phasing: int = 1) -> list[CircularOrbit]:
    """A Walker delta pattern ``i: T/P/F``: ``n_sat`` spacecraft on ``n_planes`` planes, relative phasing ``phasing``."""
    if n_sat % n_planes:
        raise ValueError("n_sat must be a multiple of n_planes")
    per = n_sat // n_planes
    out = []
    for p in range(n_planes):
        for j in range(per):
            u0 = 360.0 * j / per + 360.0 * phasing * p / n_sat
            out.append(CircularOrbit(float(altitude_m), float(inclination_deg), raan0_deg=360.0 * p / n_planes, u0_deg=u0,
                                     name=f"W{p}.{j}"))
    return out


def central_angle_deg(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Central angle in degrees between two sub-points (spherical)."""
    p1, p2 = math.radians(lat1), math.radians(lat2)
    c = math.sin(p1) * math.sin(p2) + math.cos(p1) * math.cos(p2) * math.cos(math.radians(lon2 - lon1))
    return math.degrees(math.acos(max(-1.0, min(1.0, c))))


__all__.append("central_angle_deg")

