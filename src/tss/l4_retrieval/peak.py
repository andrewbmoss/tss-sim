"""Layer: L4
WP: WP6
Claims: C2
Status: implemented
Requirements: SCI-01, SCI-02, SCI-05, SCI-07

Coverage to the peak: NmF2, hmF2 and the topside scale height, with their uncertainties.

The retrieved profile of an L4 tier stops where the tracker's O trace stops, which is above the
F2 peak: at mid-latitude night by 59 km at the P4 reference.  This module completes it, behind
the retrieval and in L4, so that the L3 tracker, every L3 sample and the M2 reference runs are
untouched (decision D3 B, Andrew, 6 December 2026).

THE ESTIMATE
------------
* **NmF2** is the density of the foF2 of the tracker's cusp fit
  (``ionogram.flags["tracker"]["cusp"]["fo_hz"]``).  The ground echo's foF2
  (``["ground"]["fo_from_ground_hz"]``) is the cross-check and the fall-back when the cusp fit is
  missing or its rms is over ``cusp_rms_max_m``.  A disagreement of more than ``fo_disagree_frac``
  is flagged, and half of it is added to the sigma of foF2.  The foF2 is a **prior** on ``ln NmF2``
  (a Gaussian of the sigma below) in the fit of the heights, and the NmF2 delivered is the posterior,
  which is the foF2's own density (``flags["nmf2_fo"]``) where the profile stops far above the peak
  and the profile's where it reaches it: near the peak the heights move 30 km for a 5 per cent change of
  NmF2, so a foF2 that is a few per cent wrong cannot drag hmF2 down to a density the profile does not
  have.  With no foF2 the density is fitted with no prior (``source`` is ``"none"``).
* **hmF2 and the topside scale height** are fitted to the lowest ``n_fit`` retrieved points by
  generalised least squares on the heights.  The densities of the profile are exact (they are the
  sounding frequencies) and the heights carry the error, so the residual is the retrieved height
  less the model's height at the same density, weighted by the sigma each point carries
  (``flags["alt_sigma_total_m"]``, independent from point to point, with the starting-frequency term
  common to all of them, which is how it moves hmF2; see :func:`_window_covariance`).  The layer is the alpha-Chapman one with a free
  topside scale height (``model="chapman"``): ``Ne = NmF2 exp(0.5 (1 - z - exp(-z)))`` with
  ``z = (h - hmF2) / (Hp / 2)``, so that ``Hp`` is the density scale height far above the peak, the
  ``plasma_scale_height_m`` of the Chapman tier.  ``model="parabolic"`` fits the layer of the
  tracker's cusp, ``Ne = NmF2 (1 - ((h - hmF2) / ym)^2)``, whose ``ym`` plays the part of ``Hp``
  (the two curvatures at the peak are equal when they are equal).

THE SIGMA
---------
``hmf2_sigma_m`` is two terms in quadrature: the fit's (the covariance of the heights and the foF2 prior
carried through the model, nonlinear and so growing with the distance to the peak) and the spread between
the alpha-Chapman and the parabolic fit of the lowest ``spread_n_fit`` points, which is the model error
(``spread_weight`` scales it; the parabola cannot follow an exponential topside, so the spread is large
where the gap is, and the study reports what it does to the coverage).  ``sigma_fo`` is the quadrature of
the frequency step at foF2, a floor, a term in the rms of the cusp fit and half the disagreement of the
two sources; the prior's sigma on ``ln NmF2`` is ``2 sigma_fo / fo``.  The covariance between hmF2 and the retrieved heights, which
the shared starting-frequency error gives, is not delivered (D3, decision 4; ``docs/error-budget.md``
states it as a limit).

A fit the heights contradict (reduced chi-squared above one) has its fit sigma scaled by the square root of it,
and ``flags["poor_fit"]`` is set above ``poor_fit_chi2``.  That is what a retrieved trace that runs above foF2
looks like (spread-F echoes beyond penetration under the clutter model, or the cusp samples of the tracker).

THE GAP
-------
The estimate is always made, however far the lowest retrieved point is above the peak.  The gap is
reported in metres and in scale heights (``flags["gap_m"]``, ``["gap_scale_heights"]``),
``large_gap`` is set above ``large_gap_hp`` scale heights, and the sigma grows with the gap.  Nothing is
withheld (decision 5).

THE COMPLETED PROFILE
---------------------
:func:`complete_to_peak` returns the measured profile with model points added from the
estimated peak up to the lowest measured point, ``flags["model_derived"]`` marking them, and the
estimate in ``flags["peak"]``.  The model points are not measurements: L5 cuts them off
(:func:`tss.l5_assessment.scoring.measured_part`) before it scores SCI-05, SCI-07 and SCI-18, so the span
scores of the measured part do not move.  :func:`attach_peak` is what the pipeline uses: the measured
profile, unchanged, with the estimate and the model points in its flags.
"""

from __future__ import annotations

import math
from collections.abc import Mapping
from dataclasses import dataclass, field, replace
from typing import Any

import numpy as np
from scipy.linalg import solve_triangular
from scipy.optimize import least_squares

from tss.constants import density_from_plasma_frequency
from tss.interfaces import DensityProfile, Ionogram
from tss.l0_ionosphere.chapman import chapman_density

__all__ = ["MODELS", "FO_SOURCES", "PeakEstimate", "attach_peak", "complete_to_peak"]

MODELS = ("chapman", "parabolic")
FO_SOURCES = ("cusp", "ground")

#: Settings the study reports; ``fo_step_factor`` and ``fo_floor_frac`` are set from the
#: Chapman campaign (``docs/error-budget.md``, "To the peak").
DEFAULTS: dict[str, Any] = {
    "n_fit": 8,  # 12 until 22 December 2026 (Andrew); the pinned peak results were made with 12
    "min_points": 4,
    "cusp_rms_max_m": None,
    "fo_disagree_frac": 0.05,
    "fo_step_factor": 0.5,
    "fo_floor_frac": 0.005,
    "fo_rms_frac_per_km": 0.0,
    "spread_n_fit": 6,
    "spread_weight": 1.0,
    "poor_fit_chi2": 4.0,
    "reach_tol_m": 2000.0,
    "large_gap_hp": 1.0,
    "completion_step_m": 5000.0,
    "default_sigma_m": 500.0,
    "nm_max_factor": 4.0,  # NmF2 is bounded above by this times the highest level of the window; larger only for the foF2 ceiling test
}

_KM = 1.0e3


@dataclass(frozen=True)
class PeakEstimate:
    """The F2 peak and the topside scale height, each with a 1-sigma uncertainty.

    ``nmf2`` is in m^-3 and ``scale_height_m`` is the density scale height of the topside (``Hp``
    of the alpha-Chapman layer).  ``source`` says where foF2 came from: ``"cusp"``, ``"ground"``
    or ``"none"`` (the density was fitted).  A quantity that could not be estimated is NaN and
    ``flags["status"]`` is ``"no_estimate"`` with a ``reason``.
    """

    nmf2: float
    nmf2_sigma: float
    hmf2_m: float
    hmf2_sigma_m: float
    scale_height_m: float
    scale_height_sigma_m: float
    source: str
    flags: Mapping[str, Any] = field(default_factory=dict)

    def as_dict(self) -> dict[str, Any]:
        """The estimate as plain Python values, for ``DensityProfile.flags`` and the manifests."""
        return {
            "nmf2": float(self.nmf2), "nmf2_sigma": float(self.nmf2_sigma),
            "hmf2_m": float(self.hmf2_m), "hmf2_sigma_m": float(self.hmf2_sigma_m),
            "scale_height_m": float(self.scale_height_m), "scale_height_sigma_m": float(self.scale_height_sigma_m),
            "source": str(self.source), "flags": _plain(dict(self.flags)),
        }


def _plain(v: Any) -> Any:
    if isinstance(v, Mapping):
        return {str(k): _plain(x) for k, x in v.items()}
    if isinstance(v, (list, tuple)):
        return [_plain(x) for x in v]
    if isinstance(v, np.ndarray):
        return [_plain(x) for x in v.tolist()]
    if isinstance(v, (bool, np.bool_)):
        return bool(v)
    if isinstance(v, (int, np.integer)):
        return int(v)
    if isinstance(v, (float, np.floating)):
        return float(v)
    return v


# -- the layer models ------------------------------------------------------------------------


def _z_topside(ln_ratio: np.ndarray) -> np.ndarray:
    """The ``z >= 0`` with ``0.5 (1 - z - exp(-z)) = ln_ratio`` (``ln_ratio <= 0``), by bisection."""
    lr = np.minimum(np.asarray(ln_ratio, dtype=float), 0.0)
    lo = np.zeros_like(lr)
    hi = 2.0 - 2.0 * np.where(np.isfinite(lr), lr, 0.0)
    for _ in range(64):
        mid = 0.5 * (lo + hi)
        g = 0.5 * (1.0 - mid - np.exp(-mid))
        high = g < lr
        hi = np.where(high, mid, hi)
        lo = np.where(high, lo, mid)
    return np.where(np.isfinite(ln_ratio), 0.5 * (lo + hi), np.nan)


def _height_chapman(ne: np.ndarray, nm: float, hm: float, hp: float) -> np.ndarray:
    return hm + 0.5 * hp * _z_topside(np.log(np.asarray(ne, dtype=float) / nm))


def _height_parabolic(ne: np.ndarray, nm: float, hm: float, ym: float) -> np.ndarray:
    return hm + ym * np.sqrt(np.clip(1.0 - np.asarray(ne, dtype=float) / nm, 0.0, None))


def _density_chapman(alt: np.ndarray, nm: float, hm: float, hp: float) -> np.ndarray:
    return chapman_density(alt, nm, hm, hp)


def _density_parabolic(alt: np.ndarray, nm: float, hm: float, ym: float) -> np.ndarray:
    return nm * np.clip(1.0 - ((np.asarray(alt, dtype=float) - hm) / ym) ** 2, 0.0, None)


_HEIGHT = {"chapman": _height_chapman, "parabolic": _height_parabolic}
_DENSITY = {"chapman": _density_chapman, "parabolic": _density_parabolic}


# -- the fit -----------------------------------------------------------------------------------


def _initial(model: str, alt: np.ndarray, ne: np.ndarray, nm: float) -> tuple[float, float]:
    """Starting ``(hm, s)`` in metres from the slope of ``ln Ne`` against height over the window."""
    a = np.polyfit(alt, np.log(ne), 1)
    hp0 = float(np.clip(-1.0 / a[0], 20.0e3, 600.0e3)) if a[0] < 0.0 else 150.0e3
    hm0 = float(max(alt.min() - 0.3 * hp0, 100.0e3))
    if model == "parabolic":
        return hm0, float(max(hp0, 30.0e3))
    return hm0, hp0


def _fit(model: str, alt: np.ndarray, ne: np.ndarray, chol: np.ndarray, *, prior: tuple[float, float] | None,
         start: tuple[float, float] | None = None, nm_max_factor: float = 4.0) -> dict[str, Any]:
    """Generalised least squares of the layer to the heights of the window, with a prior on ``ln nm``.

    ``prior`` is ``(ln nm0, sigma)``: the log density of the foF2 and its sigma, entered as one more
    residual, so that NmF2 is the posterior of the foF2 and the profile.  Near the peak the heights
    move 30 km for a 5 per cent change of ``nm``, so the profile overrules a foF2 that is a few per
    cent wrong; far above it the foF2 decides.  ``None`` fits ``nm`` with no prior.  Returns the
    parameters in metres (and ``ln nm``), their 3 x 3 covariance over ``hm``, ``s`` and ``ln nm``,
    and the chi-squared and its degrees of freedom: the points (one more with a prior) less the three parameters.
    """
    fn = _HEIGHT[model]
    nm_floor = float(np.max(ne))
    nm_start = float(np.exp(prior[0])) if prior is not None else nm_floor * 1.05
    nm_start = float(np.clip(nm_start, nm_floor * 1.0001, nm_floor * 0.975 * nm_max_factor))
    hm0, s0 = start if start is not None else _initial(model, alt, ne, nm_start)
    x0 = np.array([math.log(nm_start), hm0 / _KM, s0 / _KM])
    lo = np.array([math.log(nm_floor), 100.0, 5.0])
    hi = np.array([math.log(nm_floor * nm_max_factor), float(alt.min()) / _KM, 3000.0])
    x0 = np.clip(x0, lo + 1e-9, hi - 1e-9)

    def resid(x: np.ndarray) -> np.ndarray:
        r = solve_triangular(chol, alt - fn(ne, math.exp(x[0]), x[1] * _KM, x[2] * _KM), lower=True)
        if prior is None:
            return r
        return np.append(r, (x[0] - prior[0]) / prior[1])

    sol = least_squares(resid, x0, bounds=(lo, hi), method="trf", x_scale="jac", xtol=1e-13, ftol=1e-13, gtol=1e-13)
    cov_x = np.linalg.pinv(sol.jac.T @ sol.jac)
    order = [1, 2, 0]                                  # (ln nm, hm_km, s_km) -> (hm_m, s_m, ln nm)
    scale = np.array([_KM, _KM, 1.0])
    cov = cov_x[np.ix_(order, order)] * np.outer(scale, scale)
    theta = np.array([sol.x[1] * _KM, sol.x[2] * _KM, sol.x[0]])
    at_bound = bool(np.any(np.abs(sol.x - lo) < 1e-6 * np.maximum(1.0, np.abs(lo)))
                    or np.any(np.abs(sol.x - hi) < 1e-6 * np.maximum(1.0, np.abs(hi))))
    return {"theta": theta, "cov": cov, "chi2": float(2.0 * sol.cost), "dof": int(max(alt.size + (0 if prior is None else 1) - 3, 1)),
            "at_bound": at_bound, "success": bool(sol.success)}


# -- foF2 --------------------------------------------------------------------------------------


def _grid_step_hz(freq_hz: np.ndarray, f_hz: float) -> float:
    g = np.unique(np.asarray(freq_hz, dtype=float))
    g = g[np.isfinite(g)]
    if g.size < 2 or not np.isfinite(f_hz):
        return float("nan")
    i = int(np.clip(np.searchsorted(g, f_hz), 1, g.size - 1))
    return float(g[i] - g[i - 1])


def _choose_fo(ionogram: Ionogram, fo_source: str, cusp_rms_max_m: float | None) -> dict[str, Any]:
    tr = dict((ionogram.flags or {}).get("tracker") or {})
    cusp = tr.get("cusp") or None
    ground = dict(tr.get("ground") or {})

    def _num(v: Any) -> float | None:
        try:
            x = float(v)
        except (TypeError, ValueError):
            return None
        return x if math.isfinite(x) and x > 0.0 else None

    fo_c = _num(cusp.get("fo_hz")) if cusp else None
    rms = _num(cusp.get("rms_m")) if cusp else None
    fo_g = _num(ground.get("fo_from_ground_hz"))
    cusp_ok = fo_c is not None
    reason_cusp = None if cusp_ok else "cusp_missing"
    if cusp_ok and cusp_rms_max_m is not None and rms is not None and rms > float(cusp_rms_max_m):
        cusp_ok, reason_cusp = False, "cusp_rms"
    out: dict[str, Any] = {"fo_cusp_hz": fo_c, "fo_ground_hz": fo_g, "cusp_rms_m": rms, "fallback": None}
    if fo_source == "cusp":
        if cusp_ok:
            out.update(source="cusp", fo_hz=fo_c)
        elif fo_g is not None:
            out.update(source="ground", fo_hz=fo_g, fallback=reason_cusp)
        else:
            out.update(source="none", fo_hz=None, fallback=reason_cusp)
    else:
        if fo_g is not None:
            out.update(source="ground", fo_hz=fo_g)
        elif cusp_ok:
            out.update(source="cusp", fo_hz=fo_c, fallback="ground_missing")
        else:
            out.update(source="none", fo_hz=None, fallback="ground_missing")
    other = fo_g if out["source"] == "cusp" else (fo_c if out["source"] == "ground" else None)
    out["other_hz"] = other
    return out


# -- the covariance of the window ----------------------------------------------------------------


def _window_covariance(profile: DensityProfile, idx: np.ndarray, default_sigma_m: float) -> np.ndarray:
    """Covariance of the heights of the points ``idx``.

    With the total sigma of the uncertainty switch (``flags["alt_sigma_total_m"]``: the random terms and
    every bias term in quadrature) each point has that sigma, independently, except for the
    starting-frequency term (``flags["uncertainty"]["sigma_terms_m"]["f0"]``), which moves every height
    together and so stays one common error.  A ``f0`` array whose length is not the profile's raises
    (it used to be skipped, which dropped the common term without a word).  The dense covariance of the random part
    (``alt_cov_m2``) is not used there: it makes the heights a random walk (each is the sum of the
    laminae above it), which the model misfit and the tracker's biases, a few kilometres from point to
    point, are not, and the fit then reads a good profile as a bad one.  Without a total sigma the
    covariance of the random part is used as it is, and failing that the random sigma, and failing
    that ``default_sigma_m``.
    """
    n = int(np.asarray(profile.alt_m).size)
    flags = profile.flags or {}
    total = flags.get("alt_sigma_total_m")
    if total is not None and np.asarray(total).shape == (n,):
        t = np.asarray(total, dtype=float)[idx]
        t = np.where(np.isfinite(t) & (t > 0.0), t, float(default_sigma_m))
        rnd = np.zeros(idx.size)
        if profile.alt_sigma_m is not None and np.asarray(profile.alt_sigma_m).shape == (n,):
            r = np.asarray(profile.alt_sigma_m, dtype=float)[idx]
            rnd = np.where(np.isfinite(r), r, 0.0)
        t = np.maximum(t, rnd)
        f0 = np.zeros(idx.size)
        terms = (flags.get("uncertainty") or {}).get("sigma_terms_m") or {}
        if terms.get("f0") is not None:
            if np.asarray(terms["f0"]).shape != (n,):
                raise ValueError(
                    f"flags['uncertainty']['sigma_terms_m']['f0'] has shape {np.asarray(terms['f0']).shape}, "
                    f"the profile has {n} points: a profile cut after the sigmas were made must cut them too "
                    "(scoring.measured_part does)")
            f = np.asarray(terms["f0"], dtype=float)[idx]
            f0 = np.where(np.isfinite(f), np.minimum(f, t), 0.0)
        return np.diag(t**2 - f0**2) + np.outer(f0, f0) + np.eye(idx.size) * 1.0
    cov_full = None
    if profile.alt_cov_m2 is not None:
        c = np.asarray(profile.alt_cov_m2, dtype=float)
        if c.shape == (n, n):
            cov_full = c
    if cov_full is not None:
        c = cov_full[np.ix_(idx, idx)].copy()
    else:
        sig = np.full(idx.size, float(default_sigma_m))
        if profile.alt_sigma_m is not None and np.asarray(profile.alt_sigma_m).shape == (n,):
            s_ = np.asarray(profile.alt_sigma_m, dtype=float)[idx]
            sig = np.where(np.isfinite(s_) & (s_ > 0.0), s_, sig)
        c = np.diag(sig**2)
    if not np.all(np.isfinite(c)):
        d = np.diag(c)
        c = np.diag(np.where(np.isfinite(d), d, float(default_sigma_m) ** 2))
    return c + np.eye(idx.size) * 1.0           # a 1 m^2 floor keeps an exact point (the spacecraft's) invertible


# -- the estimate -----------------------------------------------------------------------------


def _no_estimate(profile: DensityProfile, reason: str, fo: dict[str, Any] | None = None, **extra: Any) -> tuple[DensityProfile, PeakEstimate]:
    nan = float("nan")
    flags = {"status": "no_estimate", "reason": reason, "fo_available": bool(fo and fo.get("fo_hz")), **extra}
    est = PeakEstimate(nan, nan, nan, nan, nan, nan, str((fo or {}).get("source", "none")), flags)
    return profile, est


def complete_to_peak(
    profile: DensityProfile,
    ionogram: Ionogram,
    *,
    model: str = "chapman",
    fo_source: str = "cusp",
    **settings: Any,
) -> tuple[DensityProfile, PeakEstimate]:
    """The profile completed down to the F2 peak by a layer model, and the estimate of the peak.

    ``model`` is the layer that is the estimate (``"chapman"`` or ``"parabolic"``); the other is fitted
    as well, for the model error.  ``fo_source`` is the foF2 tried first (``"cusp"`` or ``"ground"``).
    ``settings`` are :data:`DEFAULTS`.  The input is not modified.  A profile with no trace, or with too
    few points, is returned as it is with an estimate flagged ``no_estimate``.
    """
    if model not in MODELS:
        raise ValueError(f"unknown model {model!r}, expected one of {MODELS}")
    if fo_source not in FO_SOURCES:
        raise ValueError(f"unknown fo_source {fo_source!r}, expected one of {FO_SOURCES}")
    unknown = set(settings) - set(DEFAULTS)
    if unknown:
        raise ValueError(f"unknown settings {sorted(unknown)}; expected {sorted(DEFAULTS)}")
    cfg = {**DEFAULTS, **settings}
    other_model = "parabolic" if model == "chapman" else "chapman"

    alt = np.asarray(profile.alt_m, dtype=float)
    ne = np.asarray(profile.ne, dtype=float)
    if (profile.flags or {}).get("no_trace") or alt.size == 0:
        return _no_estimate(profile, "the profile carries no trace")
    usable = np.flatnonzero(np.isfinite(alt) & np.isfinite(ne) & (ne > 0.0))
    usable = usable[np.argsort(alt[usable])]
    fo = _choose_fo(ionogram, fo_source, cfg["cusp_rms_max_m"])
    if usable.size < int(cfg["min_points"]):
        return _no_estimate(profile, f"{usable.size} usable profile points, {cfg['min_points']} needed", fo)
    win = usable[: int(cfg["n_fit"])]
    a_w, n_w = alt[win], ne[win]
    chol = np.linalg.cholesky(_window_covariance(profile, win, float(cfg["default_sigma_m"])))

    # foF2 and its sigma: the prior on NmF2
    fo_hz = fo["fo_hz"]
    if fo_hz is not None:
        step = _grid_step_hz(ionogram.freq_hz, fo_hz)
        sig_step = float(cfg["fo_step_factor"]) * step if math.isfinite(step) else 0.0
        sig_floor = float(cfg["fo_floor_frac"]) * fo_hz
        sig_rms = float(cfg["fo_rms_frac_per_km"]) * fo_hz * (fo["cusp_rms_m"] / _KM if fo["source"] == "cusp" and fo["cusp_rms_m"] else 0.0)
        disagree_frac = float("nan")
        sig_dis = 0.0
        if fo["other_hz"] is not None:
            disagree_frac = abs(fo["other_hz"] - fo_hz) / fo_hz
            sig_dis = 0.5 * abs(fo["other_hz"] - fo_hz)
        sig_fo = float(math.sqrt(sig_step**2 + sig_floor**2 + sig_rms**2 + sig_dis**2))
        nm_fo = float(density_from_plasma_frequency(fo_hz))
        prior: tuple[float, float] | None = (math.log(nm_fo), 2.0 * sig_fo / fo_hz)
    else:
        nm_fo = float("nan")
        disagree_frac, sig_fo, prior = float("nan"), float("nan"), None

    nmf = float(cfg["nm_max_factor"])
    try:
        fit = _fit(model, a_w, n_w, chol, prior=prior, nm_max_factor=nmf)
        # the model error: the two layers fitted alike to the lowest ``spread_n_fit`` points (the parabola cannot follow
        # an exponential topside much further than that)
        n_s = int(min(max(int(cfg["spread_n_fit"]), int(cfg["min_points"])), win.size))
        if n_s == win.size:
            fit_s, chol_s = fit, chol
        else:
            chol_s = np.linalg.cholesky(_window_covariance(profile, win[:n_s], float(cfg["default_sigma_m"])))
            fit_s = _fit(model, a_w[:n_s], n_w[:n_s], chol_s, prior=prior, nm_max_factor=nmf)
        alt_fit = _fit(other_model, a_w[:n_s], n_w[:n_s], chol_s, prior=prior, nm_max_factor=nmf)
    except (ValueError, np.linalg.LinAlgError) as exc:    # not hidden: the estimate says it failed
        return _no_estimate(profile, f"the layer fit failed: {exc}", fo)
    hm, s, ln_nm_hat = (float(v) for v in fit["theta"])
    hm_s, s_s, ln_nm_s = (float(v) for v in fit_s["theta"])
    hm_o, s_o, ln_nm_o = (float(v) for v in alt_fit["theta"])
    nm_hat, nm_s, nm_o = math.exp(ln_nm_hat), math.exp(ln_nm_s), math.exp(ln_nm_o)
    w_spread = float(cfg["spread_weight"])

    chi2_red = fit["chi2"] / fit["dof"]
    inflation = float(max(1.0, math.sqrt(chi2_red)))     # a fit the heights contradict has a wider sigma (the Birge ratio)
    var_fit = np.diag(fit["cov"]) * inflation**2
    spread_hm = w_spread * abs(hm_s - hm_o)
    spread_nm = w_spread * abs(nm_s - nm_o)
    spread_s = w_spread * abs(s_s - s_o)
    sigma_hm = float(math.sqrt(var_fit[0] + spread_hm**2))
    sigma_s = float(math.sqrt(var_fit[1] + spread_s**2))
    sigma_nm = float(math.sqrt(var_fit[2] * nm_hat**2 + spread_nm**2))

    h_low = float(alt[usable[0]])
    gap = max(h_low - hm, 0.0)
    hp_eff = s                  # for the parabolic layer ym stands in for Hp: the curvatures at the peak are equal
    flags: dict[str, Any] = {
        "status": "estimated", "model": model, "n_fit": int(win.size), "window_top_alt_m": float(a_w.max()),
        "fo_available": fo_hz is not None, "fo_cusp_hz": fo["fo_cusp_hz"], "fo_ground_hz": fo["fo_ground_hz"],
        "fo_used_hz": fo_hz, "fo_sigma_hz": None if fo_hz is None else sig_fo, "fallback": fo["fallback"],
        "cusp_rms_m": fo["cusp_rms_m"],
        "fo_disagree": bool(math.isfinite(disagree_frac) and disagree_frac > float(cfg["fo_disagree_frac"])),
        "fo_disagreement_fraction": disagree_frac if math.isfinite(disagree_frac) else None,
        "nmf2_fo": None if prior is None else nm_fo, "fo_prior_sigma_ln": None if prior is None else prior[1],
        "fit_sigma_hmf2_m": float(math.sqrt(var_fit[0])), "fit_sigma_nmf2": float(math.sqrt(var_fit[2]) * nm_hat),
        "model_spread_hmf2_m": float(spread_hm), "model_spread_nmf2": float(spread_nm), "model_spread_scale_height_m": float(spread_s),
        "hmf2_other_model_m": hm_o, "hmf2_same_window_m": hm_s, "chi2": fit["chi2"], "chi2_per_dof": chi2_red, "sigma_inflation": inflation,
        "poor_fit": bool(chi2_red > float(cfg["poor_fit_chi2"])),
        "fit_at_bound": bool(fit["at_bound"]), "fit_converged": bool(fit["success"]),
        "lowest_retrieved_alt_m": h_low, "gap_m": float(gap), "gap_scale_heights": float(gap / hp_eff),
        "reaches_peak": bool(gap <= float(cfg["reach_tol_m"])),
        "large_gap": bool(gap / hp_eff > float(cfg["large_gap_hp"])),
        "settings": {k: cfg[k] for k in sorted(cfg)},
    }
    est = PeakEstimate(nmf2=nm_hat, nmf2_sigma=sigma_nm, hmf2_m=hm, hmf2_sigma_m=sigma_hm, scale_height_m=s,
                       scale_height_sigma_m=sigma_s, source=str(fo["source"]), flags=flags)

    comp = _completion(profile, usable, est, fit, fit_s, alt_fit, model, other_model, float(cfg["completion_step_m"]), w_spread)
    return comp, est


def _completion(profile: DensityProfile, usable: np.ndarray, est: PeakEstimate, fit: dict[str, Any],
                fit_s: dict[str, Any], alt_fit: dict[str, Any], model: str, other_model: str, step_m: float,
                w_spread: float) -> DensityProfile:
    """The measured profile with model points from the peak up to the lowest measured one."""
    n = int(np.asarray(profile.alt_m).size)
    pts = model_points(fit, fit_s, alt_fit, model, other_model, float(np.min(np.asarray(profile.alt_m)[usable])), step_m, w_spread,
                       float(est.flags.get("sigma_inflation", 1.0)))
    alt_m = np.asarray(profile.alt_m, dtype=float)
    ne = np.asarray(profile.ne, dtype=float)
    k = pts["alt_m"].size
    alt_c = np.concatenate([pts["alt_m"], alt_m])
    ne_c = np.concatenate([pts["ne"], ne])
    mask = np.concatenate([np.ones(k, dtype=bool), np.zeros(n, dtype=bool)])
    order = np.argsort(alt_c, kind="stable")

    def _ext(v: Any) -> Any:
        a = np.asarray(v, dtype=float)
        if a.shape != (n,):
            return v
        out = np.concatenate([np.full(k, np.nan), a])[order]
        return out.tolist() if isinstance(v, list) else out

    flags: dict[str, Any] = {}
    for key, val in dict(profile.flags or {}).items():
        if key in ("model_derived", "peak"):
            continue
        flags[key] = _ext(val) if isinstance(val, (list, np.ndarray)) and np.ndim(val) == 1 and np.size(val) == n else val
    flags["model_derived"] = mask[order].tolist()
    flags["peak"] = est.as_dict()

    def _sig(v: Any, model_vals: np.ndarray) -> np.ndarray:
        base = np.full(n, np.nan) if v is None else np.asarray(v, dtype=float)
        return np.concatenate([model_vals, base])[order]

    return DensityProfile(
        alt_m=alt_c[order], ne=ne_c[order], ne_sigma=_sig(profile.ne_sigma, pts["ne_sigma"]),
        alt_sigma_m=_sig(profile.alt_sigma_m, pts["alt_sigma_m"]), alt_cov_m2=None, flags=flags,
        source=f"{profile.source}+tss.l4_retrieval.peak" if profile.source else "tss.l4_retrieval.peak",
    )


def model_points(fit: dict[str, Any], fit_s: dict[str, Any], alt_fit: dict[str, Any], model: str, other_model: str,
                 h_low_m: float, step_m: float, w_spread: float = 1.0, infl: float = 1.0) -> dict[str, np.ndarray]:
    """Model points from the estimated peak to just under ``h_low_m``, with the sigma of the model's height at each density."""
    hm, s, ln_nm = (float(v) for v in fit["theta"])
    gap = h_low_m - hm
    empty = np.empty(0)
    if not math.isfinite(gap) or gap <= 0.0:
        return {"alt_m": empty, "ne": empty, "alt_sigma_m": empty, "ne_sigma": empty}
    k = int(max(math.ceil(gap / step_m), 1))
    alt = hm + gap * np.arange(k) / k
    nm = math.exp(ln_nm)
    ne = np.asarray(_DENSITY[model](alt, nm, hm, s), dtype=float)
    ne[0] = nm
    sig = np.empty(k)
    other = alt_fit["theta"]
    for i in range(k):
        # at the density of this point, the model's height and how it moves with the parameters
        n_i = float(ne[i]) if i > 0 else nm * (1.0 - 1e-9)

        def hfun(theta: np.ndarray, m: str = model, n_i: float = n_i) -> float:
            return float(_HEIGHT[m](np.array([n_i]), math.exp(theta[2]), theta[0], theta[1])[0])

        th = fit["theta"]
        grad = np.zeros(3)
        for j, d in enumerate((100.0, 100.0, 1e-3)):
            up, dn = th.copy(), th.copy()
            up[j] += d
            dn[j] -= d
            grad[j] = (hfun(up) - hfun(dn)) / (2.0 * d)
        var = float(grad @ fit["cov"] @ grad) * infl**2
        sm = fit_s["theta"]
        spread = w_spread * abs(float(_HEIGHT[model](np.array([n_i]), math.exp(sm[2]), sm[0], sm[1])[0])
                                - float(_HEIGHT[other_model](np.array([n_i]), math.exp(other[2]), other[0], other[1])[0]))
        sig[i] = math.sqrt(max(var, 0.0) + spread**2)
    d_ne = np.abs(np.gradient(ne, alt)) if k > 1 else np.zeros(k)
    if k > 1:
        d_ne[0] = d_ne[1]
    return {"alt_m": alt, "ne": ne, "alt_sigma_m": sig, "ne_sigma": d_ne * sig}


def attach_peak(profile: DensityProfile, ionogram: Ionogram, **kwargs: Any) -> DensityProfile:
    """The measured profile, unchanged, with the estimate and the model points in its flags (what the pipeline stores).

    ``flags["peak"]`` is :meth:`PeakEstimate.as_dict` and ``flags["peak_completion"]`` the model points
    (``alt_m``, ``ne``, ``alt_sigma_m``, ``ne_sigma``).  ``DensityProfile`` and every number scored from
    the measured points are as they were.  ``flags["peak_flag"]`` is the reliability label of :mod:`tss.l4_retrieval.peak_flag`
    (reporting only).
    """
    comp, est = complete_to_peak(profile, ionogram, **kwargs)
    flags = dict(profile.flags or {})
    flags["peak"] = est.as_dict()
    mask = np.asarray(comp.flags.get("model_derived", []), dtype=bool) if comp is not profile else np.zeros(0, dtype=bool)
    if mask.any():
        flags["peak_completion"] = {
            "alt_m": comp.alt_m[mask].tolist(), "ne": comp.ne[mask].tolist(),
            "alt_sigma_m": np.asarray(comp.alt_sigma_m)[mask].tolist(), "ne_sigma": np.asarray(comp.ne_sigma)[mask].tolist(),
        }
    out = replace(profile, flags=flags)
    # the reliability label (1 January 2027): reporting only, nothing above reads it
    from tss.l4_retrieval import peak_flag

    try:
        flags["peak_flag"] = peak_flag.evaluate(out, ionogram)
    except Exception as exc:  # noqa: BLE001  (a label must never stop the estimate; the error is in the record)
        flags["peak_flag"] = {"version": peak_flag.VERSION, "unreliable": True, "score": float("nan"), "reason": f"flag failed: {type(exc).__name__}: {exc}"}
    return replace(profile, flags=flags)
