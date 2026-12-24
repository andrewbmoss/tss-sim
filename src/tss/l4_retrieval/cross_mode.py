"""Layer: L4
WP: WP6
Claims: C2
Status: partial
Requirements: SCI-01

The cross-mode test: does the O-only layered profile predict the X trace?

The first test of the whole-ionogram checker (``docs/whole-fit.md``), off by default, never the product.  It needs no smooth fit.  The layered
retrieval builds its profile level by level from the O trace alone.  That profile fixes the density at every height between the spacecraft and
its lowest level, so the virtual range of the X wave at any frequency whose reflection level is inside that part follows from it, through the
same magnetoionic forward model and field as the retrieval (:func:`tss.l4_retrieval.whole_fit.forward_range_profile_m`).  If the observed X
trace is there, the O trace was right.  Structure in the profile (a ledge, a depletion) is in both modes and does not matter.  A stray echo or the
tracker on the wrong mode is in one mode only, and shows as a run of X samples that the profile does not predict.

WHAT IT NEEDS, AND WHEN IT SAYS IT CANNOT CHECK
-----------------------------------------------
* **An O-only profile.**  A profile inverted with the X trace (``use_x``, ``flags["x_trace_used"]``) was built from the X samples, so predicting X from it
  is no test.  The check then returns ``cannot_check`` and says why.
* **Enough X samples inside the measured part.**  The X samples whose plasma-frequency level (``f_N^2 = f (f - f_H)``) is between the first
  measured level and the lowest one are compared (those above the first level are in the first lamina, which the O trace does not measure).  Fewer than ``min_samples`` is ``cannot_check``.
* **An X trace that can be read.**  A trace that is scattered (more than ``max_scatter_frac`` of its samples more than ``scatter_km`` from the
  median of their neighbours) is a poor X trace, not a fault in the O trace, and the check does not report it as one: ``cannot_check``.
  A trace that is smooth and does not match is the case this test reports.

Otherwise the result is ``consistent`` or ``inconsistent``.  ``inconsistent`` needs a run of ``min_run`` consecutive compared samples that are all
off by more than ``diff_km`` (the bands are returned, so the stray part of the O trace can be looked at), or a median difference over ``diff_km``.
The test does not see a tilt or any other effect that is in both modes, and it assumes the O trace and the X trace are labelled the right way round.

``cross_mode_check(ionogram, profile, platform, field_model, **settings)`` returns a :class:`CrossModeCheck`.
"""

from __future__ import annotations

import math
from collections.abc import Callable, Mapping
from dataclasses import dataclass, field
from typing import Any

import numpy as np

from tss.constants import density_from_plasma_frequency
from tss.interfaces import DensityProfile, Ionogram, PlatformState
from tss.l4_retrieval.whole_fit import forward_range_profile_m

__all__ = ["CrossModeCheck", "DEFAULTS", "cross_mode_check"]

_KM = 1.0e3

DEFAULTS: dict[str, Any] = {
    "diff_km": 15.0,          # an X sample is off when the prediction differs by more than this
    "min_run": 4,             # consecutive off samples that make a fault
    "min_samples": 12,        # X samples inside the measured profile needed to check at all
    "scatter_km": 30.0,       # a sample this far from the median of its neighbours is scatter
    "scatter_window": 7,
    "max_scatter_frac": 0.25,  # more scatter than this and the X trace cannot be read
    "level_margin": 0.98,     # use X samples whose level is under this share of the top measured density
    "n_quad": 48,
}


@dataclass(frozen=True)
class CrossModeCheck:
    """The outcome.  ``verdict`` is ``consistent``, ``inconsistent`` or ``cannot_check`` (see ``reason``)."""

    verdict: str
    reason: str
    n_x: int = 0
    n_compared: int = 0
    median_abs_km: float = float("nan")
    p90_abs_km: float = float("nan")
    scatter_frac: float = float("nan")
    bands: list[dict[str, float]] = field(default_factory=list)


def _cannot(reason: str, **kw: Any) -> CrossModeCheck:
    return CrossModeCheck("cannot_check", reason, **kw)


def _scatter_fraction(r_km: np.ndarray, window: int, limit_km: float) -> float:
    if r_km.size < window:
        return float("nan")
    half = window // 2
    bad = 0
    for i in range(r_km.size):
        lo, hi = max(0, i - half), min(r_km.size, i + half + 1)
        nb = np.delete(r_km[lo:hi], i - lo)
        bad += int(abs(r_km[i] - float(np.median(nb))) > limit_km)
    return bad / r_km.size


def _profile_ne_of_h(profile: DensityProfile, h_sat_m: float) -> tuple[Callable[[np.ndarray], np.ndarray], float, float] | None:
    """Density against height from the measured levels, plasma frequency linear in height between them (the lamination law).

    Returns the function, the height of the lowest level and the density of the first measured level (the highest one below the spacecraft).
    X samples that reflect above that density lie in the first lamina, which the retrieval fills by its lamina law and the O trace does not
    measure, so they are not compared.
    """
    alt = np.asarray(profile.alt_m, dtype=float)
    ne = np.asarray(profile.ne, dtype=float)
    ok = np.isfinite(alt) & np.isfinite(ne) & (ne > 0.0)
    if ok.sum() < 4:
        return None
    o = np.argsort(alt[ok])
    a, n = alt[ok][o], np.minimum.accumulate(ne[ok][o])  # density does not rise with height (a level that does is noise)
    fn = np.sqrt(n)  # plasma frequency up to a constant
    below = a < h_sat_m - 1.0
    if below.sum() < 3:
        return None
    first = n[below][-1]
    return (lambda h: np.interp(h, a, fn) ** 2), float(a[0]), float(first)


def cross_mode_check(ionogram: Ionogram, profile: DensityProfile, platform: PlatformState, field_model: Callable[..., Any],
                     **settings: Any) -> CrossModeCheck:
    """Compare the observed X trace with the X trace the O-only ``profile`` predicts.

    ``profile`` is the measured part of the layered retrieval (``MagnetoionicLaminationRetrieval.invert``), not the one completed to the peak, so
    the prediction depends on no model.  ``field_model`` is the field callable of the retrieval (``alt_m -> (f_H_hz, theta_rad)``).
    """
    unknown = set(settings) - set(DEFAULTS)
    if unknown:
        raise ValueError(f"unknown settings {sorted(unknown)}; expected {sorted(DEFAULTS)}")
    cfg: Mapping[str, Any] = {**DEFAULTS, **settings}
    if (profile.flags or {}).get("x_trace_used"):
        return _cannot("the profile was inverted with the X trace, so it cannot test it")
    labels = [str(m).upper() for m in ionogram.modes]
    if "X" not in labels:
        return _cannot("the ionogram has no X trace")
    f_all = np.asarray(ionogram.freq_hz, dtype=float)
    r_all = np.asarray(ionogram.virtual_range_m, dtype=float)[:, labels.index("X")]
    k = np.isfinite(f_all) & np.isfinite(r_all) & (f_all > 0.0)
    o = np.argsort(f_all[k])
    f, r = f_all[k][o], r_all[k][o]
    if f.size < int(cfg["min_samples"]):
        return _cannot(f"{f.size} X samples, {cfg['min_samples']} needed", n_x=int(f.size))
    built = _profile_ne_of_h(profile, float(platform.alt_m))
    if built is None:
        return _cannot("the profile has too few levels", n_x=int(f.size))
    ne_of_h, h_low, ne_first = built
    h_sat = float(platform.alt_m)
    scatter = _scatter_fraction(r / _KM, int(cfg["scatter_window"]), float(cfg["scatter_km"]))
    if math.isfinite(scatter) and scatter > float(cfg["max_scatter_frac"]):
        return _cannot(f"the X trace is scattered ({scatter:.0%} of samples over {cfg['scatter_km']:.0f} km from their neighbours)",
                       n_x=int(f.size), scatter_frac=scatter)
    pred = forward_range_profile_m(f, "X", ne_of_h, h_low, h_sat, field_model, n_quad=int(cfg["n_quad"]))
    # keep samples whose reflection level lies inside the measured profile
    fh = np.asarray(field_model(np.full(f.shape, h_low))[0], dtype=float).reshape(f.shape)
    level = density_from_plasma_frequency(np.sqrt(np.maximum(f * (f - fh), 0.0)))
    ne_low = float(ne_of_h(np.array([h_low]))[0])
    use = np.isfinite(pred) & (level < float(cfg["level_margin"]) * ne_low) & (level > ne_first)
    n_cmp = int(use.sum())
    if n_cmp < int(cfg["min_samples"]):
        return _cannot(f"{n_cmp} X samples reflect inside the measured profile, {cfg['min_samples']} needed", n_x=int(f.size),
                       n_compared=n_cmp, scatter_frac=scatter)
    d = (pred[use] - r[use]) / _KM
    fu = f[use]
    off = np.abs(d) > float(cfg["diff_km"])
    bands: list[dict[str, float]] = []
    i = 0
    while i < off.size:
        if off[i]:
            j = i
            while j + 1 < off.size and off[j + 1]:
                j += 1
            if j - i + 1 >= int(cfg["min_run"]):
                bands.append({"f_lo_hz": float(fu[i]), "f_hi_hz": float(fu[j]), "n": float(j - i + 1), "median_diff_km": float(np.median(d[i:j + 1]))})
            i = j + 1
        else:
            i += 1
    med = float(np.median(np.abs(d)))
    bad = bool(bands) or med > float(cfg["diff_km"])
    return CrossModeCheck("inconsistent" if bad else "consistent", "the X trace is not the one the O-only profile predicts" if bad else "",
                          n_x=int(f.size), n_compared=n_cmp, median_abs_km=med, p90_abs_km=float(np.percentile(np.abs(d), 90)),
                          scatter_frac=scatter, bands=bands)
