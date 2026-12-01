"""Layer: L3
WP: WP5
Claims: C3
Status: implemented
Requirements: SCI-15

The field-aligned branch of the drift tier (WP5 P4 step B3, decision D2, Andrew, 2026-12-01).

Route one declines a field-aligned sheet: the sheet is long along track, so its echo's Doppler sweeps at 0.05 to
0.58 of the ephemeris rate and the compact-facet test refuses it (``docs/drift-tier.md`` section 19).  A sheet
that lies along the field has a slope that the field model predicts, though, and a normal that it fixes up to a
rotation about B (TV Section ``c3fieldaligned``).  This branch

1. **accepts** an echo that route one declined as extended when its Doppler slope ratio matches the closed form

       r = sin^2(psi) + cos^2(psi) h / (h + R_c),

   from the track's heading ``psi`` off the magnetic meridian, the height ``h`` of the platform above the sheet and
   the radius of curvature ``R_c`` of the field line (the motion across the sheet sweeps like a point, the motion
   along it slides the specular point round the curve; checked against the forward model to 0.01 to 0.03 in
   section 19), and
2. **estimates** the line-of-sight drift with the plane form of the field-aligned estimator
   (:mod:`tss.l3_signal.novel.field_aligned_estimator`): the platform's phase path is predicted from the field
   model's sheet and removed before the Doppler is read, the rotation ``phi`` about B taken as given or as zero.

What it is given, from the field model and the measured range: the dip, the heading from magnetic north, the
platform's height above the sheet, and where on the track the sheet's normal is met (``start_rotation_deg`` is the
rotation that places the platform at time zero on the reference normal; the TV's trial takes the scene's own, an
ideal the range history stands in for).  It is **off by default** and changes no number of the compact-facet tier.

Not decided here: at a heading near 90 degrees the ratio goes to 1, as a compact facet's does, so a rough patch
there is not told from a sheet by the slope alone; the false-accept study of ``wp5_sheet`` measures it.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np

from tss.l1_propagation import sheet_echo as se
from tss.l1_propagation.plate_echo import ExponentialTopside
from tss.l3_signal.novel import field_aligned_estimator as fe

__all__ = ["SheetBranch", "SheetEstimate", "sheet_slope_ratio", "accepts", "estimate_sheet_drift",
           "phi_error_mps", "phi_max_deg", "phi_accuracy_deg"]


def sheet_slope_ratio(heading_deg: float, height_m: float, curvature_radius_m: float) -> float:
    """The Doppler slope of a field-aligned sheet's echo over the ephemeris slope (module docstring)."""
    psi = math.radians(float(heading_deg))
    return math.sin(psi) ** 2 + math.cos(psi) ** 2 * float(height_m) / (float(height_m) + float(curvature_radius_m))


@dataclass(frozen=True)
class SheetBranch:
    """What the field model gives the branch, and how it treats the rotation about B."""

    dip_deg: float
    heading_deg: float
    phi_deg: float = 0.0  # the rotation about B the estimator assumes
    start_rotation_deg: float | None = None  # places the platform at t = 0; None is ``phi_deg``
    slope_tolerance: float = 0.25  # of the predicted ratio, with a floor of ``slope_floor``
    slope_floor: float = 0.04
    sheet_alt_m: float = 350e3  # the sheet's height above the Earth, for the field line's radius of curvature
    profile: ExponentialTopside | None = None  # the plasma, when the sheet is inside it
    height_m: float | None = None  # platform to sheet; None takes the echo's group path (free space)

    def __post_init__(self) -> None:
        if not (self.slope_tolerance > 0.0 and self.slope_floor >= 0.0):
            raise ValueError("SheetBranch slope_tolerance must be positive and slope_floor not negative")

    def curvature_radius_m(self) -> float:
        return float(se.dipole_curvature_radius_m(math.radians(self.dip_deg), se.EARTH_RADIUS_M + self.sheet_alt_m))

    def sheet(self, rotation_deg: float | None = None) -> se.FieldAlignedSheet:
        rot = self.phi_deg if rotation_deg is None else rotation_deg
        return se.FieldAlignedSheet(dip_rad=math.radians(self.dip_deg), rotation_rad=math.radians(rot),
                                    curvature_radius_m=self.curvature_radius_m(), length_m=1.0e6)

    def predicted_ratio(self, height_m: float) -> float:
        return sheet_slope_ratio(self.heading_deg, height_m, self.curvature_radius_m())


def accepts(branch: SheetBranch, slope_ratio: float, height_m: float) -> bool:
    """True when a declined echo's slope ratio is the sheet's, within the branch's tolerance."""
    if not math.isfinite(slope_ratio):
        return False
    r = branch.predicted_ratio(height_m)
    return abs(slope_ratio - r) <= max(branch.slope_tolerance * r, branch.slope_floor)


@dataclass(frozen=True)
class SheetEstimate:
    los_mps: float
    rotation_deg: float
    height_m: float
    predicted_ratio: float
    max_abs_residual_doppler_hz: float


def estimate_sheet_drift(branch: SheetBranch, times_s: np.ndarray, field: np.ndarray, *, f_hz: float,
                         mu_sat: float, height_m: float, v_s_mps: float) -> SheetEstimate:
    """The line-of-sight drift of the sheet from the echo's complex values (one per sweep) at ``times_s``."""
    start = branch.sheet(branch.start_rotation_deg if branch.start_rotation_deg is not None else branch.phi_deg)
    th = se.heading_vector(math.radians(branch.heading_deg))
    if branch.profile is None:
        p0 = se.platform_start(start, height_m)
    else:
        p0 = se.platform_start_stratified(start, height_m, branch.profile, f_hz)
    t = np.asarray(times_s, dtype=float)
    pos = p0 + v_s_mps * t[:, None] * th
    out = fe.estimate_field_aligned(
        t, np.asarray(field, dtype=complex), pos, branch.sheet(), f_hz=f_hz, mu_sat=mu_sat,
        method="given", rotation_rad=math.radians(branch.phi_deg), profile=branch.profile,
        height_m=height_m if branch.profile is not None else None)
    return SheetEstimate(out.los_mps, math.degrees(out.rotation_rad), float(height_m),
                         branch.predicted_ratio(height_m), out.max_abs_residual_doppler_hz)


# ---------------------------------------------------------------------------
# The error from the rotation about B, in closed form (TV Table c3sheet)
# ---------------------------------------------------------------------------

V_S_MPS = 7600.0


def _normal(dip_deg: float, rotation_deg: float) -> np.ndarray:
    sheet = se.FieldAlignedSheet(dip_rad=math.radians(dip_deg), rotation_rad=math.radians(rotation_deg))
    return se.sheet_frame(sheet)["n"]


def phi_error_mps(dip_deg: float, heading_deg: float, phi_deg: float, phi_assumed_deg: float = 0.0,
                  v_s_mps: float = V_S_MPS) -> float:
    """The line-of-sight drift error of a sheet rotated ``phi`` about B when ``phi_assumed`` is taken, m/s.

    The platform's term is ``-v_s t.n`` (receding when ``t.n > 0``), so a wrong normal leaves
    ``-v_s (t.n(phi) - t.n(phi_assumed))``: second order in ``phi`` on a meridional track (``v_s sin(I)(1 -
    cos(phi))``), first order off it (``v_s sin(psi) sin(phi)``).  Flat sheet, free space, no aliasing.
    """
    t = se.heading_vector(math.radians(heading_deg))
    return float(-v_s_mps * (np.dot(t, _normal(dip_deg, phi_deg)) - np.dot(t, _normal(dip_deg, phi_assumed_deg))))


def phi_max_deg(dip_deg: float, heading_deg: float, limit_mps: float, v_s_mps: float = V_S_MPS) -> float:
    """The smallest ``|phi|`` at which assuming ``phi = 0`` costs ``limit`` for either sign; ``inf`` if never (to 90).

    The first-order term has the sign of ``phi`` and the second-order term does not, so on a track a few degrees
    off the meridian one sign of ``phi`` cancels part of the other's error; the limit is met when both are within it.
    """
    grid = np.linspace(0.0, 90.0, 9001)
    err = np.array([max(abs(phi_error_mps(dip_deg, heading_deg, p, v_s_mps=v_s_mps)),
                        abs(phi_error_mps(dip_deg, heading_deg, -p, v_s_mps=v_s_mps))) for p in grid])
    over = np.nonzero(err > limit_mps)[0]
    if not over.size:
        return math.inf
    i = int(over[0])
    if i == 0:
        return 0.0
    lo, hi = grid[i - 1], grid[i]  # linear between the two grid points
    return float(lo + (limit_mps - err[i - 1]) / (err[i] - err[i - 1]) * (hi - lo))


def phi_accuracy_deg(dip_deg: float, heading_deg: float, phi_deg: float, limit_mps: float,
                     v_s_mps: float = V_S_MPS) -> float:
    """The accuracy to which ``phi`` must be known for the error to stay within ``limit``, degrees.

    The limit over the sensitivity ``|d error / d phi|`` at the true rotation: what an arrival-angle
    measurement (WP11) must supply off the meridian.
    """
    h = 1e-3
    slope = (phi_error_mps(dip_deg, heading_deg, phi_deg + h, phi_deg, v_s_mps)
             - phi_error_mps(dip_deg, heading_deg, phi_deg - h, phi_deg, v_s_mps)) / (2.0 * h)
    return math.inf if abs(slope) < 1e-12 else float(limit_mps / abs(slope))
