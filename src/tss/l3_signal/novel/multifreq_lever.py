"""Layer: L3
WP: WP5
Claims: C3
Status: implemented
Requirements: SCI-15

The several-frequency lever of route one: the drift and the tilt term from one facet sounded in several bands.

Route one at frequency ``f_i`` returns, for a compact facet whose normal leans along track (TV equation
``c3multifreq``),

    v_i = w + B g(f_i),    g(f) = mu_f / mu_sat,    B = -v_s sin(alpha),

where ``w`` is the facet's drift, ``mu_f`` and ``mu_sat`` the refractive indices of the background at the facet and
at the spacecraft, and the sign is that of ``c3_verify.predicted_tilt_bias_mps`` (the bias is negative for a facet
leaning toward ``+x``).  The model is linear in ``w`` and ``B``; the lever is the spread of ``g`` across the bands.

``f_Nf``, the background's plasma frequency at the facet, is an input: the frequency at which the facet's echo
first appears, read from the trace (the TV's option); fitting it as a third unknown is not done here.  The fit is
the ordinary or the weighted least squares of ``v`` on ``(1, g)``; the covariance is the textbook one for the
errors given (``sigma`` of 1 m/s gives the error factors of ``route_one_multifreq``).
"""

from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np

__all__ = ["LeverFit", "lever_g", "fit_lever", "tilt_deg"]

PLATFORM_SPEED_MPS = 7600.0


def lever_g(f_hz: np.ndarray | float, f_nf_hz: float, f_nsat_hz: float) -> np.ndarray:
    """``mu_f / mu_sat`` at ``f_hz``; NaN where the wave does not reach the facet or the spacecraft."""
    f = np.asarray(f_hz, dtype=float)
    with np.errstate(invalid="ignore", divide="ignore"):
        mu_f = np.sqrt(1.0 - (float(f_nf_hz) / f) ** 2)
        mu_s = np.sqrt(1.0 - (float(f_nsat_hz) / f) ** 2)
        return mu_f / mu_s


@dataclass(frozen=True)
class LeverFit:
    """The drift ``w`` and the tilt term ``B`` of one facet, with their covariance (m/s, m/s), from ``n`` bands."""

    w_mps: float
    b_mps: float
    cov: np.ndarray
    n: int

    @property
    def w_sigma_mps(self) -> float:
        return math.sqrt(self.cov[0, 0])

    @property
    def b_sigma_mps(self) -> float:
        return math.sqrt(self.cov[1, 1])


def fit_lever(v_mps: np.ndarray, g: np.ndarray, *, sigma_mps: np.ndarray | None = None) -> LeverFit:
    """Least squares of ``v = w + B g``.  Bands whose ``v``, ``g`` or ``sigma`` is not finite are left out.

    Without ``sigma_mps`` the errors are taken as equal (and the covariance is for a unit error).
    """
    v = np.asarray(v_mps, dtype=float)
    gg = np.asarray(g, dtype=float)
    sig = np.ones_like(v) if sigma_mps is None else np.asarray(sigma_mps, dtype=float)
    keep = np.isfinite(v) & np.isfinite(gg) & np.isfinite(sig) & (sig > 0.0)
    if int(keep.sum()) < 2:
        raise ValueError("the lever needs at least two bands with a drift")
    v, gg, sig = v[keep], gg[keep], sig[keep]
    if float(np.ptp(gg)) <= 1e-9:
        raise ValueError("the lever needs bands whose g differ")
    design = np.column_stack([np.ones(v.size), gg]) / sig[:, None]
    cov = np.linalg.inv(design.T @ design)
    w, b = cov @ design.T @ (v / sig)
    return LeverFit(float(w), float(b), cov, int(v.size))


def tilt_deg(b_mps: float, v_s_mps: float = PLATFORM_SPEED_MPS) -> float:
    """The along-track tilt of the facet, degrees, from the tilt term ``B = -v_s sin(alpha)``."""
    x = -float(b_mps) / float(v_s_mps)
    return math.degrees(math.asin(x)) if abs(x) <= 1.0 else math.nan
