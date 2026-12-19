"""Layer: L0
WP: WP5
Claims: C3
Status: implemented
Requirements: SCI-23

``l0/translated``: the state of any L0 tier, displaced.  Route two sounds one
place twice and differences the height of a level, so its truth has to move
between the passes (WP5 P6.1).  WP6 P5 and the wall study P6c carry a depletion
with the same wrapper.

The displacement
----------------
The plasma of the inner tier is moved up by

    dz = offset_m + x tan(tilt_deg) + vertical_mps t

where ``x`` is the distance from the reference point along ``tilt_azimuth_deg``
(clockwise from north, the direction in which the layer rises) and ``t`` the time
since ``ref_epoch``.  ``x`` is taken in the plane tangent at the reference point,
which is good for the tens to hundreds of kilometres a pair of passes covers.

``thickness_factor`` stretches the layer in height about its own F2 peak, which
stays at its place (moved by ``dz``).  ``drift_north_mps`` and
``drift_east_mps`` carry the inner tier's horizontal pattern: the plasma at a
place at time ``t`` is what the inner tier has at that place less ``u t``, and
``x`` of the ramp is measured there too, so the ramp travels with the pattern.

What moves
----------
``ne``, ``te`` and ``nu`` are the plasma and move with it.  The geomagnetic field
stays where it is: ``b_field_t`` is the inner tier's at the requested place and
altitude.  With no displacement, stretch or drift the inner state is returned as
it is, bit for bit.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import replace
from typing import Any

import numpy as np

from tss.constants import R_EARTH_M
from tss.interfaces import IonosphereState
from tss.l0_ionosphere.base import parse_epoch, validate_alt_grid
from tss.registry import build, register

__all__ = ["TranslatedTruth"]

#: Where the F2 peak of the inner tier is looked for when the layer is stretched.
_PEAK_GRID_M = np.arange(1.0e5, 1.0e6 + 1.0, 1.0e3)


def _inner_tier(spec: Any) -> Any:
    if isinstance(spec, str):
        return build("l0", spec)
    if isinstance(spec, Mapping):
        kwargs = dict(spec)
        return build("l0", kwargs.pop("name"), **kwargs)
    return spec


@register("l0", "translated")
class TranslatedTruth:
    """An L0 tier that returns another tier's state displaced in height.

    Parameters
    ----------
    inner
        The tier displaced: a built tier, a registered name, or a mapping with
        ``name`` and its arguments.  The default is ``chapman``.
    offset_m, vertical_mps
        A rigid shift and a vertical drift, up positive.
    tilt_deg, tilt_azimuth_deg
        A ramp: the angle and the direction, clockwise from north, in which the
        layer rises.
    thickness_factor
        Stretch of the layer about its peak; 1.1 is 10 % thicker.
    drift_north_mps, drift_east_mps
        Horizontal motion of the inner tier's pattern.
    ref_lat_deg, ref_lon_deg
        The point the ramp is measured from.  Needed with a tilt.
    ref_epoch
        ISO 8601 time of zero displacement by drift.  Needed with any velocity.
    """

    name: str = "translated"
    layer: str = "l0"

    def __init__(
        self,
        inner: Any = "chapman",
        *,
        offset_m: float = 0.0,
        vertical_mps: float = 0.0,
        tilt_deg: float = 0.0,
        tilt_azimuth_deg: float = 0.0,
        thickness_factor: float = 1.0,
        drift_north_mps: float = 0.0,
        drift_east_mps: float = 0.0,
        ref_lat_deg: float | None = None,
        ref_lon_deg: float | None = None,
        ref_epoch: str | None = None,
    ) -> None:
        if not thickness_factor > 0.0:
            raise ValueError("thickness_factor must be positive")
        if not abs(float(tilt_deg)) < 90.0:
            raise ValueError("tilt_deg must be within 90 degrees of level")
        if tilt_deg and (ref_lat_deg is None or ref_lon_deg is None):
            raise ValueError("a tilt needs ref_lat_deg and ref_lon_deg")
        if (vertical_mps or drift_north_mps or drift_east_mps) and ref_epoch is None:
            raise ValueError("a velocity needs ref_epoch")
        self.inner = _inner_tier(inner)
        self.offset_m = float(offset_m)
        self.vertical_mps = float(vertical_mps)
        self.tilt_deg = float(tilt_deg)
        self.tilt_azimuth_deg = float(tilt_azimuth_deg)
        self.thickness_factor = float(thickness_factor)
        self.drift_north_mps = float(drift_north_mps)
        self.drift_east_mps = float(drift_east_mps)
        self.ref_lat_deg = None if ref_lat_deg is None else float(ref_lat_deg)
        self.ref_lon_deg = None if ref_lon_deg is None else float(ref_lon_deg)
        self.ref_epoch = ref_epoch

    # -- geometry ------------------------------------------------------------

    def _elapsed_s(self, epoch: str) -> float:
        if self.ref_epoch is None:
            return 0.0
        return (parse_epoch(epoch) - parse_epoch(self.ref_epoch)).total_seconds()

    def source_point(self, lat_deg: float, lon_deg: float, epoch: str) -> tuple[float, float]:
        """Where the plasma now over ``(lat, lon)`` is in the inner tier: the place less ``u t``."""
        t = self._elapsed_s(epoch)
        lat = float(lat_deg) - float(np.degrees(self.drift_north_mps * t / R_EARTH_M))
        lon = float(lon_deg)
        if self.drift_east_mps and t:
            lon -= float(np.degrees(self.drift_east_mps * t / (R_EARTH_M * np.cos(np.radians(lat_deg)))))
        return lat, lon

    def displacement_m(self, lat_deg: float, lon_deg: float, epoch: str) -> float:
        """``dz``: how far above the inner tier's plasma the plasma over this place is, metres."""
        dz = self.offset_m + self.vertical_mps * self._elapsed_s(epoch)
        if self.tilt_deg:
            lat, lon = self.source_point(lat_deg, lon_deg, epoch)
            north = np.radians(lat - self.ref_lat_deg) * R_EARTH_M
            dlon = (lon - self.ref_lon_deg + 180.0) % 360.0 - 180.0
            east = np.radians(dlon) * R_EARTH_M * np.cos(np.radians(self.ref_lat_deg))
            az = np.radians(self.tilt_azimuth_deg)
            dz += float((north * np.cos(az) + east * np.sin(az)) * np.tan(np.radians(self.tilt_deg)))
        return float(dz)

    # -- the contract ----------------------------------------------------------

    def state_at(self, lat_deg: float, lon_deg: float, epoch: str, alt_m: np.ndarray) -> IonosphereState:
        dz = self.displacement_m(lat_deg, lon_deg, epoch)
        lat, lon = self.source_point(lat_deg, lon_deg, epoch)
        stretch = self.thickness_factor
        here = self.inner.state_at(lat_deg, lon_deg, epoch, alt_m)
        if dz == 0.0 and stretch == 1.0 and (lat, lon) == (float(lat_deg), float(lon_deg)):
            return here
        alt = validate_alt_grid(alt_m)
        if stretch == 1.0:
            alt_from = alt - dz
        else:
            peak_state = self.inner.state_at(lat, lon, epoch, _PEAK_GRID_M)
            peak = float(_PEAK_GRID_M[int(np.nanargmax(peak_state.ne))])
            alt_from = peak + (alt - dz - peak) / stretch
        there = self.inner.state_at(lat, lon, epoch, alt_from)
        extra = dict(there.extra)
        extra.update(displacement_m=dz, thickness_factor=stretch)
        if "hmf2_km" in extra:
            extra["hmf2_km"] = float(extra["hmf2_km"]) + dz / 1.0e3
        if "plasma_scale_height_km" in extra:
            # the layer is stretched about its peak, so its scale height is too (code review B-M04)
            extra["plasma_scale_height_km"] = float(extra["plasma_scale_height_km"]) * stretch
        return replace(
            there, alt_m=alt, b_field_t=here.b_field_t, lat_deg=here.lat_deg, lon_deg=here.lon_deg,
            epoch=here.epoch, source=f"{there.source} + translated(dz={dz:.1f} m, x{stretch:g})", extra=extra,
        )

    def describe(self) -> Mapping[str, Any]:
        return {
            "layer": "l0",
            "name": self.name,
            "class": type(self).__name__,
            "module": type(self).__module__,
            "offset_m": self.offset_m,
            "vertical_mps": self.vertical_mps,
            "tilt_deg": self.tilt_deg,
            "tilt_azimuth_deg": self.tilt_azimuth_deg,
            "thickness_factor": self.thickness_factor,
            "drift_north_mps": self.drift_north_mps,
            "drift_east_mps": self.drift_east_mps,
            "ref_lat_deg": self.ref_lat_deg,
            "ref_lon_deg": self.ref_lon_deg,
            "ref_epoch": self.ref_epoch,
            "inner": dict(self.inner.describe()),
        }
