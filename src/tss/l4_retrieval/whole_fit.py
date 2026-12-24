"""Layer: L4
WP: WP6
Claims: C2
Status: partial
Requirements: SCI-01, SCI-05, SCI-07

The whole-ionogram fit: one smooth profile that must explain the O trace and the X trace together, as a checker on the
layered retrieval (``whole_fit``, off by default, never the product).

WHY IT EXISTS
-------------
The layered retrieval (:mod:`tss.l4_retrieval.lamination`, then :mod:`tss.l4_retrieval.peak`) builds the profile level by
level from the O trace alone and completes it to the peak by a Chapman layer through the lowest points.  It is the
default because it keeps fine structure, and because a constellation of sounders will see oblique echoes that a layered
fit would treat as error.  On ISIS-2 the O trace the TOPIST group scaled stops at a median 0.53 of foF2 (28 radar-coincident
ionograms), so the peak is an extrapolation over a gap of several hundred kilometres.  The X trace of the same ionograms
reaches a median 0.94 of foF2 when it is converted to plasma frequency.  The layered retrieval does not use it.  This module
does, and it chooses the O trace, the X trace and the peak together.

WHAT THIS IS NOT
----------------
It is a check, not a correction.  It does not replace or edit the layered profile.  It reports where the two disagree
(:func:`compare_with_layered`) and how well one smooth horizontally layered profile can explain the traces at all
(``chi2_per_dof``, the residual of each trace).  A disagreement is not a tracker error until it has been looked at: a ledge, a
depletion, a steep gradient or an oblique echo is expected to disagree with a smooth layered profile, and the report keeps
those apart from a profile that simply does not fit.

THE MODEL
---------
The density against height is an alpha-Chapman layer whose scale height may change linearly with height above the peak,

``Ne(h) = NmF2 exp(0.5 (1 - z - exp(-z)))``,   ``z = ln(1 + a u) / a``,   ``u = (h - hmF2) / H0``,

so that ``a = 0`` is the constant-scale-height layer of :mod:`tss.l4_retrieval.peak` (``H0`` is half of its ``Hp``) and ``a > 0``
widens the topside upward.  The layer is forced through the plasma frequency at the spacecraft (the start of the profile, the
onboard value the tracker supplies): ``H0`` is solved from it, so the free parameters are ``NmF2``, ``hmF2`` and ``a``.  foF2 enters as a
prior on ``ln NmF2`` as in the peak step, or not at all (``fo_prior=False``), which is the run without the starting model.

THE FORWARD MODEL
-----------------
The virtual range of each sample is computed from the profile for its own mode: the reflection height of the O wave is
where ``f_N = f``, of the X wave where ``f_N^2 = f (f - f_H)`` (the cut-off of Budden 1961, section 12.17), and the range is the
integral of the group index of that mode (:func:`tss.l1_propagation.magnetoionic.group_index`) from the reflection to
the spacecraft, with ``h = h_r + s^2`` taking out the square-root singularity, as :func:`tss.l3_signal.tracker.predict_x_range_m`
does.  The field is the one the layered retrieval uses.  The vertical incidence of the layered retrieval is assumed here too.

THE FIT
-------
Weighted least squares over every O and X sample, with a soft L1 loss so that a sample on the wrong trace (an O sample
that is on X, clutter) does not drag the profile, several starts (``hm_starts_km``), and the best two distinct minima
kept: the runner-up is reported with its cost, and ``ambiguous`` is set when it is within ``runner_up_ratio`` of the best and
its peak is more than ``runner_up_hm_km`` away.  A sample whose frequency is above the cut-off of the model's peak has no
echo in the model and is not a range residual; it adds a penalty that pulls the cut-off above it.

LIMITS
------
The fit is a smooth, horizontally layered profile with three free parameters.  Where the topside has a second scale height, a
ledge or a gradient change that this layer cannot take, the residual says so and the peak follows the traces nearest it.  The
errors of the parameters are linked across all heights.  The uncertainty is the fit's own (the Jacobian at the solution,
inflated by the square root of the reduced chi-squared when it is above one), and it is not the budget of the layered retrieval.
"""

from __future__ import annotations

import math
from collections.abc import Callable, Mapping
from dataclasses import dataclass, field
from typing import Any

import numpy as np
from scipy.optimize import least_squares

from tss.constants import density_from_plasma_frequency, plasma_frequency
from tss.interfaces import DensityProfile, Ionogram, PlatformState
from tss.l4_retrieval.peak import _z_topside

__all__ = ["DEFAULTS", "WholeFit", "compare_with_layered", "fit_whole_ionogram", "forward_range_m", "forward_range_profile_m",
           "profile_height_m", "profile_density"]

_KM = 1.0e3
_C_FP2 = float(plasma_frequency(1.0)) ** 2        # f_N^2 = _C_FP2 * Ne

#: Settings of the fit.  ``range_floor_m`` is the model error in quadrature with each sample's sigma.
DEFAULTS: dict[str, Any] = {
    "modes": ("O", "X"),
    "fo_prior": True,
    "fo_sigma_frac": 0.02,           # 1-sigma on foF2 as a fraction, when it is a prior
    "default_sigma_m": 15.0e3 / math.sqrt(12.0),
    "range_floor_m": 10.0e3,
    "loss_scale": 3.0,               # soft-L1 scale, in sigmas
    "hm_starts_km": (200.0, 300.0, 400.0, 500.0),
    "a_starts": (0.0, 0.5),
    "a_max": 2.0,
    "hm_min_km": 120.0,
    "n_quad": 48,
    "runner_up_ratio": 1.5,
    "runner_up_hm_km": 30.0,
    "min_samples": 8,
    "cutoff_penalty_ln": 0.01,
}


# -- the profile ------------------------------------------------------------------------------------------------------------


def _h0_m(ne_sat: float, nm: float, hm_m: float, a: float, h_sat_m: float) -> float:
    """The scale height ``H0`` that takes the layer through ``ne_sat`` at the spacecraft."""
    z_s = float(_z_topside(np.array([math.log(ne_sat / nm)]))[0])
    z_s = max(z_s, 1e-6)
    u_s = z_s if a < 1e-9 else math.expm1(a * z_s) / a
    return (h_sat_m - hm_m) / u_s


def profile_density(alt_m: np.ndarray, nm: float, hm_m: float, h0_m: float, a: float) -> np.ndarray:
    """Density of the layer at ``alt_m`` (m^-3); at and below the peak it is the peak density."""
    u = np.maximum((np.asarray(alt_m, dtype=float) - hm_m) / h0_m, 0.0)
    z = u if a < 1e-9 else np.log1p(a * u) / a
    return nm * np.exp(0.5 * (1.0 - z - np.exp(-z)))


def profile_height_m(ne: np.ndarray, nm: float, hm_m: float, h0_m: float, a: float) -> np.ndarray:
    """Height of the topside at density ``ne`` (NaN above the peak density)."""
    ne = np.asarray(ne, dtype=float)
    lr = np.log(np.where(ne > 0.0, ne, np.nan) / nm)
    z = _z_topside(lr)
    u = z if a < 1e-9 else np.expm1(a * z) / a
    return np.where(lr <= 0.0, hm_m + h0_m * u, np.nan)


# -- the forward model --------------------------------------------------------------------------------------------------------


def forward_range_profile_m(f_hz: np.ndarray, mode: str, ne_of_h: Callable[[np.ndarray], np.ndarray], h_peak_m: float, h_sat_m: float,
                            fld: Callable[..., Any], *, n_quad: int = 48) -> np.ndarray:
    """Virtual range (m) of each frequency in ``mode`` for any profile ``ne_of_h`` that falls from ``h_peak_m`` up to ``h_sat_m``.

    The reflection is found by bisection on ``f_N^2 - f^2`` (O) or ``f_N^2 - f (f - f_H)`` (X) between the peak and the spacecraft.  NaN
    where the wave does not reflect (its frequency is above the cut-off of the peak, or at or below the plasma frequency at the spacecraft).
    """
    from tss.l1_propagation.magnetoionic import group_index

    f = np.atleast_1d(np.asarray(f_hz, dtype=float))
    ox = mode.upper() == "O"

    def g(h: np.ndarray) -> np.ndarray:
        fh = 0.0 if ox else np.asarray(fld(np.atleast_1d(h).ravel())[0], dtype=float).reshape(h.shape)
        return _C_FP2 * ne_of_h(h) - f * (f - fh)

    lo = np.full(f.shape, float(h_peak_m))
    hi = np.full(f.shape, float(h_sat_m))
    ok = (g(lo) >= 0.0) & (g(hi) < 0.0)
    for _ in range(48):
        mid = 0.5 * (lo + hi)
        up = g(mid) >= 0.0
        lo = np.where(up, mid, lo)
        hi = np.where(up, hi, mid)
    h_r = np.where(ok, 0.5 * (lo + hi), np.nan)
    out = np.full(f.shape, np.nan)
    if not ok.any():
        return out
    xg, wg = np.polynomial.legendre.leggauss(int(n_quad))
    hr = h_r[ok]
    smax = np.sqrt(np.maximum(h_sat_m - hr, 0.0))
    sv = 0.5 * smax[:, None] * (xg[None, :] + 1.0)
    hv = hr[:, None] + sv**2
    fp2 = _C_FP2 * ne_of_h(hv)
    fh, th = fld(hv.ravel())
    fh = np.broadcast_to(np.asarray(fh, dtype=float).reshape(-1), (hv.size,)).reshape(hv.shape)
    th = np.broadcast_to(np.asarray(th, dtype=float).reshape(-1), (hv.size,)).reshape(hv.shape)
    fg = f[ok][:, None]
    mu = group_index(fp2 / fg**2, fh / fg, th, mode=mode.upper())
    val = np.where(np.isfinite(mu), mu, 0.0) * 2.0 * sv
    out[ok] = 0.5 * smax * np.sum(wg[None, :] * val, axis=1)
    return out


def forward_range_m(f_hz: np.ndarray, mode: str, nm: float, hm_m: float, h_sat_m: float, a: float, ne_sat: float,
                    fld: Callable[..., Any], *, n_quad: int = 48) -> np.ndarray:
    """Virtual range (m) of each sounding frequency in ``mode`` for the layer; NaN where the wave does not reflect."""
    h0 = _h0_m(ne_sat, nm, hm_m, a, h_sat_m)
    return forward_range_profile_m(f_hz, mode, lambda h: profile_density(h, nm, hm_m, h0, a), hm_m, h_sat_m, fld, n_quad=n_quad)


def _x_cutoff_hz(nm: float, hm_m: float, fld: Callable[..., Any]) -> float:
    fh = float(np.asarray(fld(np.array([hm_m]))[0])[0])
    fm = float(plasma_frequency(nm))
    return 0.5 * (fh + math.sqrt(fh * fh + 4.0 * fm * fm))


# -- the result -----------------------------------------------------------------------------------------------------------------


@dataclass(frozen=True)
class WholeFit:
    """The whole-ionogram fit: the layer, its parameters and uncertainties, and how well it explains the traces.

    ``nmf2`` (m^-3), ``hmf2_m`` and ``scale_height_m`` (``Hp = 2 H0``, the scale height at the peak) with their 1-sigma values;
    ``a`` is the growth of the scale height with height.  ``status`` is ``"fitted"`` or ``"no_fit"`` (with ``reason``).
    ``runner_up`` is the other minimum, when there is one.
    """

    nmf2: float
    nmf2_sigma: float
    hmf2_m: float
    hmf2_sigma_m: float
    scale_height_m: float
    a: float
    ne_sat: float
    h_sat_m: float
    status: str
    flags: Mapping[str, Any] = field(default_factory=dict)

    def h0_m(self) -> float:
        return 0.5 * self.scale_height_m

    def height_m(self, ne: np.ndarray) -> np.ndarray:
        return profile_height_m(ne, self.nmf2, self.hmf2_m, self.h0_m(), self.a)

    def density(self, alt_m: np.ndarray) -> np.ndarray:
        return profile_density(alt_m, self.nmf2, self.hmf2_m, self.h0_m(), self.a)

    def profile(self, n: int = 200) -> DensityProfile:
        """The fitted layer as a density profile from the peak to the spacecraft."""
        alt = np.linspace(self.hmf2_m, self.h_sat_m, n)
        return DensityProfile(alt_m=alt, ne=self.density(alt), flags={"whole_fit": True}, source="tss.l4_retrieval.whole_fit")


def _no_fit(h_sat_m: float, reason: str, **extra: Any) -> WholeFit:
    nan = float("nan")
    return WholeFit(nmf2=nan, nmf2_sigma=nan, hmf2_m=nan, hmf2_sigma_m=nan, scale_height_m=nan, a=nan, ne_sat=nan, h_sat_m=h_sat_m,
                    status="no_fit", flags={"reason": reason, **extra})


# -- the fit ------------------------------------------------------------------------------------------------------------------------


def _samples(ionogram: Ionogram, modes: tuple[str, ...], default_sigma_m: float, floor_m: float):
    f_all = np.asarray(ionogram.freq_hz, dtype=float)
    vr = np.asarray(ionogram.virtual_range_m, dtype=float)
    labels = [str(m).upper() for m in ionogram.modes]
    sig = (ionogram.flags or {}).get("range_sigma_m")
    sig = np.asarray(sig, dtype=float) if sig is not None and np.asarray(sig).shape == f_all.shape else np.full(f_all.shape, np.nan)
    sig = np.where(np.isfinite(sig) & (sig > 0.0), sig, default_sigma_m)
    out: dict[str, tuple[np.ndarray, np.ndarray, np.ndarray]] = {}
    for m in modes:
        if m.upper() not in labels:
            continue
        col = vr[:, labels.index(m.upper())]
        k = np.isfinite(f_all) & np.isfinite(col) & (f_all > 0.0)
        o = np.argsort(f_all[k])
        out[m.upper()] = (f_all[k][o], col[k][o], np.sqrt(sig[k][o] ** 2 + floor_m**2))
    return out


def fit_whole_ionogram(ionogram: Ionogram, platform: PlatformState, field_model: Callable[..., Any], *, f_start_hz: float | None = None,
                       fo_hz: float | None = None, **settings: Any) -> WholeFit:
    """Fit the layer to the O and X traces of ``ionogram`` together.

    ``field_model`` is the field callable of the layered retrieval (``alt_m -> (f_H_hz, theta_rad)``).  ``f_start_hz`` is the
    plasma frequency at the spacecraft (default the tracker's onboard prior in ``flags["tracker"]["priors"]["f_n_hz"]``).
    ``fo_hz`` is foF2 for the prior (default the tracker's cusp, ``flags["tracker"]["cusp"]["fo_hz"]``); with
    ``fo_prior=False`` it is not used.  ``settings`` are :data:`DEFAULTS`.
    """
    unknown = set(settings) - set(DEFAULTS)
    if unknown:
        raise ValueError(f"unknown settings {sorted(unknown)}; expected {sorted(DEFAULTS)}")
    cfg = {**DEFAULTS, **settings}
    h_sat = float(platform.alt_m)
    tr = dict((ionogram.flags or {}).get("tracker") or {})
    if f_start_hz is None:
        v = (tr.get("priors") or {}).get("f_n_hz")
        f_start_hz = float(v) if isinstance(v, (int, float)) else None
    if f_start_hz is None or not f_start_hz > 0.0:
        return _no_fit(h_sat, "no plasma frequency at the spacecraft")
    if fo_hz is None and cfg["fo_prior"]:
        v = (tr.get("cusp") or {}).get("fo_hz")
        fo_hz = float(v) if isinstance(v, (int, float)) and v > 0.0 else None
    if not cfg["fo_prior"]:
        fo_hz = None
    ne_sat = float(density_from_plasma_frequency(f_start_hz))

    data = _samples(ionogram, tuple(cfg["modes"]), float(cfg["default_sigma_m"]), float(cfg["range_floor_m"]))
    for m in list(data):
        f, r, s = data[m]
        k = f > f_start_hz
        data[m] = (f[k], r[k], s[k])
    n_samples = {m: int(v[0].size) for m, v in data.items()}
    if sum(n_samples.values()) < int(cfg["min_samples"]):
        return _no_fit(h_sat, f"{sum(n_samples.values())} samples, {cfg['min_samples']} needed", n_samples=n_samples)

    f_max = max(float(v[0].max()) for v in data.values() if v[0].size)
    f_top_o = float(data["O"][0].max()) if "O" in data and data["O"][0].size else f_start_hz
    nm_lo = float(density_from_plasma_frequency(f_top_o)) * 1.0005
    ln_lo = math.log(max(nm_lo, ne_sat * 1.01))
    ln_hi = ln_lo + math.log(60.0)
    hm_lo, hm_hi = float(cfg["hm_min_km"]), (h_sat - 30.0e3) / _KM
    a_max = float(cfg["a_max"])
    pen = float(cfg["cutoff_penalty_ln"])
    prior = None if fo_hz is None else (math.log(float(density_from_plasma_frequency(fo_hz))), 2.0 * float(cfg["fo_sigma_frac"]))
    n_quad = int(cfg["n_quad"])
    modes = list(data)

    def resid(x: np.ndarray) -> np.ndarray:
        nm, hm, a = math.exp(x[0]), x[1] * _KM, x[2]
        out = []
        for m in modes:
            f, r, s = data[m]
            rng = forward_range_m(f, m, nm, hm, h_sat, a, ne_sat, field_model, n_quad=n_quad)
            bad = ~np.isfinite(rng)
            res = np.where(bad, 0.0, (rng - r) / s)
            if bad.any():                                  # above the model's cut-off: no echo, a penalty on the excess
                fc = math.sqrt(nm * _C_FP2) if m == "O" else _x_cutoff_hz(nm, hm, field_model)
                res = np.where(bad, np.log(np.maximum(f / fc, 1.0 + 1e-6)) / pen, res)
            out.append(res)
        if prior is not None:
            out.append(np.array([(x[0] - prior[0]) / prior[1]]))
        return np.concatenate(out)

    lo = np.array([ln_lo, hm_lo, 0.0])
    hi = np.array([ln_hi, hm_hi, a_max])
    nm_start = float(np.clip(prior[0] if prior else ln_lo + 0.3, ln_lo + 1e-6, ln_hi - 1e-6))
    sols: list[Any] = []
    for hm0 in cfg["hm_starts_km"]:
        for a0 in cfg["a_starts"]:
            x0 = np.clip(np.array([nm_start, min(float(hm0), hm_hi - 1.0), float(a0)]), lo + 1e-6, hi - 1e-6)
            try:
                sol = least_squares(resid, x0, bounds=(lo, hi), method="trf", loss="soft_l1", f_scale=float(cfg["loss_scale"]),
                                    x_scale=np.array([0.1, 50.0, 0.3]), xtol=1e-10, ftol=1e-10, gtol=1e-10, max_nfev=60)
            except (ValueError, FloatingPointError, np.linalg.LinAlgError):
                continue
            if np.isfinite(sol.cost):
                sols.append(sol)
    if not sols:
        return _no_fit(h_sat, "every start failed", n_samples=n_samples)
    sols.sort(key=lambda s: s.cost)
    best = sols[0]
    runner = None
    for s in sols[1:]:
        if abs(s.x[1] - best.x[1]) > float(cfg["runner_up_hm_km"]):
            runner = s
            break

    nm, hm_km, a = math.exp(best.x[0]), float(best.x[1]), float(best.x[2])
    hm = hm_km * _KM
    h0 = _h0_m(ne_sat, nm, hm, a, h_sat)
    # the residual of each trace, unweighted by the loss, and the reduced chi-squared of the samples
    per_mode: dict[str, Any] = {}
    chi2 = 0.0
    n_used = 0
    for m in modes:
        f, r, s = data[m]
        rng = forward_range_m(f, m, nm, hm, h_sat, a, ne_sat, field_model, n_quad=n_quad)
        z = (rng - r) / s
        fin = np.isfinite(z)
        chi2 += float(np.sum(z[fin] ** 2))
        n_used += int(fin.sum())
        per_mode[m] = {"n": int(f.size), "n_no_echo": int((~fin).sum()),
                       "median_abs_resid_km": float(np.median(np.abs((rng - r)[fin])) / _KM) if fin.any() else float("nan"),
                       "median_resid_km": float(np.median((rng - r)[fin]) / _KM) if fin.any() else float("nan"),
                       "frac_within_3sigma": float(np.mean(np.abs(z[fin]) <= 3.0)) if fin.any() else float("nan")}
    dof = max(n_used - 3 + (1 if prior is not None else 0), 1)
    chi2_red = chi2 / dof
    # the sigma of the parameters: the Jacobian of the residuals at the solution (unrobust), inflated when the fit is poor
    try:
        j = best.jac
        cov = np.linalg.pinv(j.T @ j) * max(1.0, chi2_red)
        sig_ln_nm, sig_hm_km = float(math.sqrt(cov[0, 0])), float(math.sqrt(cov[1, 1]))
    except (np.linalg.LinAlgError, ValueError):
        sig_ln_nm = sig_hm_km = float("nan")
    at_bound = bool(np.any(np.abs(best.x - lo) < 1e-6 * np.maximum(1.0, np.abs(lo))) or np.any(np.abs(best.x - hi) < 1e-6 * np.maximum(1.0, np.abs(hi))))
    ambiguous = bool(runner is not None and runner.cost <= float(cfg["runner_up_ratio"]) * best.cost)
    flags: dict[str, Any] = {
        "n_samples": n_samples, "per_mode": per_mode, "chi2": chi2, "chi2_per_dof": chi2_red, "dof": dof, "cost": float(best.cost),
        "at_bound": at_bound, "converged": bool(best.success), "fo_prior": prior is not None,
        "fo_hz_used": fo_hz, "f_start_hz": float(f_start_hz), "f_max_hz": f_max, "ambiguous": ambiguous,
        "x_cutoff_hz": _x_cutoff_hz(nm, hm, field_model), "settings": {k: (list(v) if isinstance(v, tuple) else v) for k, v in cfg.items()},
    }
    if runner is not None:
        flags["runner_up"] = {"hmf2_m": float(runner.x[1] * _KM), "nmf2": math.exp(float(runner.x[0])), "a": float(runner.x[2]),
                              "cost": float(runner.cost), "cost_ratio": float(runner.cost / best.cost) if best.cost > 0 else float("inf")}
    return WholeFit(nmf2=nm, nmf2_sigma=nm * sig_ln_nm, hmf2_m=hm, hmf2_sigma_m=sig_hm_km * _KM, scale_height_m=2.0 * h0, a=a,
                    ne_sat=ne_sat, h_sat_m=h_sat, status="fitted", flags=flags)


# -- the comparison -------------------------------------------------------------------------------------------------------------------


def compare_with_layered(whole: WholeFit, layered: DensityProfile, estimate: Any | None = None, *, k_sigma: float = 3.0,
                         min_diff_m: float = 20.0e3, fit_chi2_max: float = 4.0, peak_tol_m: float = 40.0e3) -> dict[str, Any]:
    """Where the layered result and the whole-ionogram fit disagree, and whether the fit can be believed there.

    Over the levels of ``layered`` (the measured part; model points are not in it) the height of the fitted layer at the same density
    is compared with the retrieved height.  A level is *flagged* when the difference is over ``k_sigma`` of the combined sigma
    (the level's ``alt_sigma_total_m`` or ``alt_sigma_m`` and the fit's) and over ``min_diff_m``.  ``verdict`` is ``"agree"``,
    ``"differ"`` (flagged levels or a peak disagreement, and the fit explains the traces) or ``"fit_poor"`` (the smooth layer does not explain the
    traces, ``chi2_per_dof`` over ``fit_chi2_max``: a structure, an oblique echo or a mis-scaled trace, so the disagreement is not a finding
    about the layered result), or ``"no_fit"``.  The peak comparison is against ``estimate`` (the layered :class:`~tss.l4_retrieval.peak.PeakEstimate`)
    when given.
    """
    if whole.status != "fitted":
        return {"verdict": "no_fit", "reason": whole.flags.get("reason")}
    alt = np.asarray(layered.alt_m, dtype=float)
    ne = np.asarray(layered.ne, dtype=float)
    ok = np.isfinite(alt) & np.isfinite(ne) & (ne > 0.0) & (ne < whole.nmf2)
    sig = (layered.flags or {}).get("alt_sigma_total_m")
    sig = np.asarray(sig, dtype=float) if sig is not None and np.asarray(sig).shape == alt.shape else (
        np.asarray(layered.alt_sigma_m, dtype=float) if layered.alt_sigma_m is not None else np.full(alt.shape, np.nan))
    h_fit = np.full(alt.shape, np.nan)
    h_fit[ok] = whole.height_m(ne[ok])
    d = h_fit - alt
    s_tot = np.sqrt(np.where(np.isfinite(sig), sig, 0.0) ** 2 + whole.hmf2_sigma_m**2) if np.isfinite(whole.hmf2_sigma_m) else np.where(np.isfinite(sig), sig, np.nan)
    with np.errstate(invalid="ignore", divide="ignore"):
        z = np.abs(d) / s_tot
    flagged = np.isfinite(d) & (np.abs(d) > min_diff_m) & ((~np.isfinite(z)) | (z > k_sigma))
    rep: dict[str, Any] = {
        "n_levels": int(ok.sum()), "n_flagged": int(flagged.sum()),
        "median_dh_km": float(np.nanmedian(d[ok]) / _KM) if ok.any() else float("nan"),
        "max_abs_dh_km": float(np.nanmax(np.abs(d[ok])) / _KM) if ok.any() else float("nan"),
        "flagged_alt_km": [float(v / _KM) for v in alt[flagged]],
        "whole_hmf2_km": whole.hmf2_m / _KM, "whole_nmf2": whole.nmf2, "chi2_per_dof": whole.flags.get("chi2_per_dof"),
        "ambiguous": whole.flags.get("ambiguous"),
    }
    peak_differs = False
    if estimate is not None and math.isfinite(getattr(estimate, "hmf2_m", float("nan"))):
        dpk = whole.hmf2_m - float(estimate.hmf2_m)
        s_pk = math.hypot(float(getattr(estimate, "hmf2_sigma_m", 0.0) or 0.0), whole.hmf2_sigma_m if math.isfinite(whole.hmf2_sigma_m) else 0.0)
        rep.update(layered_hmf2_km=float(estimate.hmf2_m) / _KM, peak_dh_km=dpk / _KM,
                   peak_dnmf2_frac=whole.nmf2 / float(estimate.nmf2) - 1.0 if estimate.nmf2 else float("nan"))
        peak_differs = abs(dpk) > peak_tol_m and (s_pk == 0.0 or abs(dpk) > k_sigma * s_pk)
    rep["peak_differs"] = bool(peak_differs)
    fit_ok = float(whole.flags.get("chi2_per_dof", float("inf"))) <= fit_chi2_max
    if not fit_ok:
        rep["verdict"] = "fit_poor"
    elif flagged.any() or peak_differs:
        rep["verdict"] = "differ"
    else:
        rep["verdict"] = "agree"
    return rep
