"""Layer: L4
WP: WP6
Claims: C2
Status: implemented
Requirements: SCI-07, SCI-09, SCI-18

Where each retrieved level reflected, and the height error a tilted layer could hide there (WP6 Phase 4,
``Plans/WP6_plan.md`` P4).

A vertical sounding has a vertical wave normal, but its ray is deviated in the magnetic meridian (Budden 1961,
section 13.13; :func:`tss.l1_propagation.magnetoionic.lateral_offset_m`).  The retrieval puts every level on the
vertical through the spacecraft.  The ordinary wave actually reflected 1 to 50 km to the side of it, toward the
equator for a spacecraft above the ionosphere (the extraordinary wave toward the pole).  Two things follow.

**The geolocation of each level.**  :func:`reflection_offset` gives, for each point of a retrieved profile, the
displacement of the ordinary reflection point from the point beneath the spacecraft, along the horizontal field and
as geographic north and east.  It is computed from the retrieved profile and the reference field (IGRF) at the
spacecraft, as the ordinary ray's level at each point is where the sounding frequency equals that point's plasma
frequency.  SCI-09 asks for one profile per 50 km along track, so the offset is the same size as the sampling.

**The height error under a horizontal gradient.**  If the isodensity surfaces are tilted by an angle tau (a
medium-scale travelling disturbance tilts them by 0.5 to 3 deg, up to 5 deg at the extreme: Reinisch et al. 2018,
as read in ``Plans/project-notes/WP5/C3-research/route-one-tilt-map-and-irregularity-orientation.md``), the density
at the reflection point beside the spacecraft's vertical differs from the density at the same height under the
spacecraft, and the retrieval puts the level at the height under the spacecraft.  To first order the height is wrong
by ``offset * tan(tau)``.  :func:`gradient_bias_m` is that bound.  It is an upper bound for a tilt along the
meridian, since a tilt across it moves the height by nothing at first order, and it has no sign that can be known.
So it is unsigned, like ``lamina_law`` and ``field_model``: it widens the total sigma and never shifts the
predicted bias.

The default, and the decision
-----------------------------
Both are **off by default** (the campaign key ``uncertainty.lateral_offset``).  The flag
``flags["reflection_offset_m"]`` is written, and the term ``lateral_gradient`` enters ``bias_budget_m`` and
``alt_sigma_total_m``, only with the switch on.  **Whether the offset is applied to the product (each point
moved) or only reported as an uncertainty is open: it is Andrew's decision at WP6 gate G3.**  This module reports.
The profile is never corrected (``corrects_profile`` is false), and a level's height, density and sigma are what
they were without the switch.

Assumptions: the reference field is IGRF at the spacecraft, the same at every point of the vertical; the path is
Budden's, in the magnetic meridian, with the wave normal vertical (no horizontal gradient in the ray path itself);
the isodensity tilt is a single number for the whole profile (``tilt_deg``, default 10 deg; the tilts tabulated are
:data:`TILTS_DEG`).  The default was 1 deg until 26 December 2026 (Andrew), when it was raised to 10 deg: the
PHaRLAP check against the IRI 3-D grid (``wp2_p1_iri3d_lateral``) found isodensity tilts of 1.7 to 9.5 deg at 15, 45 and
70 deg N, beyond the 0.5 to 3 deg of the medium-scale travelling disturbances the first default was taken from.  The bound
is first order in the tilt, so at 10 deg it is about ten times the value at 1 deg, and it is an upper bound.
"""

from __future__ import annotations

import math
from typing import Any

import numpy as np

__all__ = [
    "TILTS_DEG",
    "DEFAULT_TILT_DEG",
    "reflection_offset",
    "reflection_offset_flag",
    "gradient_bias_m",
]

TILTS_DEG: tuple[float, ...] = (0.5, 1.0, 2.0, 3.0, 5.0, 10.0)
"""The isodensity tilts tabulated, degrees: the medium-scale travelling-disturbance range of the WP6 plan (0.5 to 3, 5 at the
extreme), and 10 deg, the default, which covers the 1.7 to 9.5 deg of IRI's gradients at the three latitudes checked."""

DEFAULT_TILT_DEG = 10.0
"""The tilt of the budget term when the switch is on and none is given, degrees (1 deg until 26 December 2026)."""


def reflection_offset(
    profile: Any,
    platform: Any,
    *,
    geomagnetic_model: str = "auto",
    field_ned_t: np.ndarray | None = None,
) -> dict[str, np.ndarray]:
    """Offset of the ordinary reflection point of each retrieved level from the point beneath the spacecraft, metres on the ground.

    Arrays over the profile's points, in its order: ``along_m`` (along the horizontal field, positive toward
    magnetic north), ``north_m`` and ``east_m`` (geographic).  The spacecraft point is zero; a point whose
    reflection level is not found inside the profile is NaN.  The field is IGRF (``geomagnetic_model="auto"``
    falls back to the centred dipole, as everywhere) at the platform's latitude, longitude and epoch on the
    profile's own altitudes, or ``field_ned_t`` (``(3, N)`` north, east, down in tesla) when given.
    """
    from tss.constants import plasma_frequency
    from tss.l0_ionosphere import geomag
    from tss.l1_propagation import magnetoionic as mi

    alt = np.asarray(profile.alt_m, dtype=float)
    ne = np.asarray(profile.ne, dtype=float)
    if field_ned_t is None:
        b, _ = geomag.field_ned_t(float(platform.lat_deg), float(platform.lon_deg), alt, platform.epoch,
                                  prefer=geomagnetic_model)
    else:
        b = np.asarray(field_ned_t, dtype=float)
        if b.shape != (3, alt.size):
            raise ValueError(f"field_ned_t must be (3, {alt.size}); got {b.shape}")
    order = np.argsort(alt)
    a, d, bb = alt[order], ne[order], np.asarray(b, dtype=float)[:, order]
    top = a.size - 1
    # a level's ordinary wave reflects where the sounding frequency is the level's plasma frequency; a hair below, so
    # that the level itself counts as reflecting
    f_level = plasma_frequency(np.clip(d, 0.0, None)) * (1.0 - 1.0e-9)
    vec = np.zeros((a.size, 3))
    live = np.flatnonzero((np.arange(a.size) < top) & (f_level > 0.0))
    if live.size:
        vec[live] = mi.lateral_offset_vector_m(f_level[live], a, d, bb, mode="O")
    vec[np.setdiff1d(np.arange(a.size), live)] = 0.0
    vec[top] = 0.0
    out = {k: np.empty(a.size) for k in ("along_m", "north_m", "east_m")}
    for j, k in enumerate(("along_m", "north_m", "east_m")):
        out[k][order] = vec[:, j]
    return out


def gradient_bias_m(along_m: np.ndarray | float, tilt_deg: float) -> np.ndarray:
    """First-order height error of a reflection point displaced by ``along_m`` under isodensity surfaces tilted by
    ``tilt_deg``: ``|offset| * tan(tilt)``, metres.  A magnitude; a missing (NaN) offset adds nothing."""
    tilt = float(tilt_deg)
    if not math.isfinite(tilt) or tilt < 0.0:
        raise ValueError(f"the tilt must be a non-negative angle in degrees; got {tilt_deg!r}")
    off = np.abs(np.asarray(along_m, dtype=float))
    return np.where(np.isfinite(off), off * math.tan(math.radians(tilt)), 0.0)


def reflection_offset_flag(
    profile: Any,
    platform: Any,
    *,
    tilt_deg: float = DEFAULT_TILT_DEG,
    in_budget: bool = False,
    geomagnetic_model: str = "auto",
) -> dict[str, Any]:
    """The flag a profile carries when the switch is on (``flags["reflection_offset_m"]``).

    Per point (profile order): ``north_m``, ``east_m``, ``along_m``; the mode (ordinary), the convention, the tilt the
    budget term uses and whether it is in the budget.  Never applied to the profile.
    """
    off = reflection_offset(profile, platform, geomagnetic_model=geomagnetic_model)
    finite = off["along_m"][np.isfinite(off["along_m"])]
    return {
        "north_m": off["north_m"].tolist(), "east_m": off["east_m"].tolist(), "along_m": off["along_m"].tolist(),
        "mode": "O",
        "convention": ("displacement of the reflection point from the point beneath the spacecraft, metres on the "
                       "ground; along_m is along the horizontal field, positive toward magnetic north; Budden 1961 "
                       "eq. 13.44 integrated through the retrieved profile"),
        "max_abs_m": float(np.max(np.abs(finite))) if finite.size else 0.0,
        "tilt_deg": float(tilt_deg), "in_budget": bool(in_budget),
        "applied": False, "corrects_profile": False, "signed": False,
    }
