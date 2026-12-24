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
those apart from a profile that simply does not fit (``verdict``).

THE PROFILE FAMILIES
--------------------
``chebyshev`` (the default, the form of the TOPIST profile)
    ``R(f_N) = Rm + sqrt(g) sum_i A_i T_i*(g)`` with ``g = ln(f_N / fm) / ln(fs / fm)`` and ``T_i*(g) = T_i(2g - 1)`` the shifted
    Chebyshev polynomials, ``R`` the distance below the spacecraft, ``fs`` the plasma frequency at the spacecraft and ``fm`` foF2.  The
    profile starts at the spacecraft (``R = 0`` at ``g = 1``, which fixes ``A_0``) and ends at the peak, ``R = Rm`` at
    ``f_N = fm``.  The free parameters are ``ln fm`` (with the foF2 prior), ``hmF2`` and ``n_coef - 1`` coefficients.
``chapman`` (the alternative)
    The alpha-Chapman layer of :mod:`tss.l4_retrieval.peak` with a scale height that grows linearly with height, so ``a = 0`` is
    the constant-scale-height layer: ``Ne = NmF2 exp(0.5 (1 - z - exp(-z)))``, ``z = ln(1 + a u) / a``, ``u = (h - hmF2) / H0``, forced
    through the plasma frequency at the spacecraft (``H0`` is solved from it).  Free: ``ln NmF2``, ``hmF2``, ``a``.

The two forms are the same where the traces reach and differ where they do not: the last few per cent of foF2 below the peak.  There
the height of the peak is set by the form and not by the data, so the spread of ``hmF2`` between the two is reported as the model error
and enters ``hmf2_sigma_m`` in quadrature (``spread_weight``), as the Chapman and parabolic fits do in :mod:`tss.l4_retrieval.peak`.

THE FORWARD MODEL
-----------------
The virtual range of each sample is computed from the profile for its own mode: the reflection height of the O wave is
where ``f_N = f``, of the X wave where ``f_N^2 = f (f - f_H)`` (the cut-off of Budden 1961, section 12.17), and the range is the
integral of the group index of that mode (:func:`tss.l1_propagation.magnetoionic.group_index`) from the reflection to
the spacecraft, with ``h = h_r + s^2`` taking out the square-root singularity, as :func:`tss.l3_signal.tracker.predict_x_range_m`
does.  The field is the one the layered retrieval uses.  Vertical incidence and a horizontally layered ionosphere are assumed, as in the
layered retrieval.

THE FIT
-------
Weighted least squares over every O and X sample, with a soft L1 loss so that a sample on the wrong trace (an O sample that is on
X, clutter) does not drag the profile, several starts (``hm_starts_km``), and the best two distinct minima kept: the runner-up is
reported with its cost, and ``ambiguous`` is set when it is within ``runner_up_ratio`` of the best and its peak is more than
``runner_up_hm_km`` away.  A sample whose frequency is above the cut-off of the model's peak has no echo in the model and is not
a range residual; it adds a penalty that pulls the cut-off above it.  foF2 is a prior on ``ln fm`` (``fo_prior``); with no prior
(``fo_prior=False``) the run does not use the starting model, and the study reports what that costs.

LIMITS
------
Where the topside has a second scale height, a ledge or a gradient change that the form cannot take, the residual says so and the peak
follows the traces nearest it.  The errors of the parameters are linked across all heights.  The uncertainty is the fit's own (the
Jacobian at the solution, inflated by the square root of the reduced chi-squared when it is above one) and the model spread, and
it is not the budget of the layered retrieval.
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

__all__ = ["DEFAULTS", "FAMILIES", "WholeFit", "compare_with_layered", "fit_whole_ionogram", "forward_range_profile_m"]

_KM = 1.0e3
_C_FP2 = float(plasma_frequency(1.0)) ** 2        # f_N^2 = _C_FP2 * Ne
FAMILIES = ("chebyshev", "chapman")

#: Settings of the fit.  ``range_floor_m`` is the model error in quadrature with each sample's sigma.
DEFAULTS: dict[str, Any] = {
    "modes": ("O", "X"),
    "families": ("chebyshev", "chapman"),     # the first is the estimate, the others give the model spread
    "n_coef": 4,                              # Chebyshev terms (A_0 is fixed by the start at the spacecraft)
    "fo_prior": True,
    "fo_sigma_frac": 0.02,                    # 1-sigma on foF2 as a fraction, when it is a prior
    "default_sigma_m": 15.0e3 / math.sqrt(12.0),
    "range_floor_m": 10.0e3,
    "loss_scale": 3.0,                        # soft-L1 scale, in sigmas
    "hm_starts_km": (250.0, 350.0, 450.0, 550.0),
    "a_starts": (0.0, 0.5),                   # chapman only
    "a_max": 2.0,
    "hm_min_km": 120.0,
    "n_quad": 48,
    "n_grid": 300,
    "runner_up_ratio": 1.5,
    "runner_up_hm_km": 30.0,
    "spread_weight": 1.0,
    "min_samples": 8,
    "cutoff_penalty_ln": 0.01,
    "max_nfev": 80,
}


# -- the forward model ----------------------------------------------------------------------------------------------------------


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


def _x_cutoff_hz(fm_hz: float, hm_m: float, fld: Callable[..., Any]) -> float:
    fh = float(np.asarray(fld(np.array([hm_m]))[0])[0])
    return 0.5 * (fh + math.sqrt(fh * fh + 4.0 * fm_hz * fm_hz))


# -- the profile families -----------------------------------------------------------------------------------------------------------


@dataclass(frozen=True)
class _Layer:
    """A profile: density against height from the peak to the spacecraft, and the inverse."""

    nmf2: float
    hm_m: float
    ne_of_h: Callable[[np.ndarray], np.ndarray]
    height_of_ne: Callable[[np.ndarray], np.ndarray]
    valid: bool
    penalty: float
    scale_height_m: float
    detail: Mapping[str, Any]


def _chapman_layer(x: np.ndarray, ne_sat: float, h_sat: float) -> _Layer:
    nm, hm, a = math.exp(x[0]), x[1] * _KM, float(x[2])
    z_s = max(float(_z_topside(np.array([math.log(ne_sat / nm)]))[0]), 1e-6)
    u_s = z_s if a < 1e-9 else math.expm1(a * z_s) / a
    h0 = (h_sat - hm) / u_s

    def ne_of_h(alt: np.ndarray) -> np.ndarray:
        u = np.maximum((np.asarray(alt, dtype=float) - hm) / h0, 0.0)
        z = u if a < 1e-9 else np.log1p(a * u) / a
        return nm * np.exp(0.5 * (1.0 - z - np.exp(-z)))

    def height_of_ne(ne: np.ndarray) -> np.ndarray:
        ne = np.asarray(ne, dtype=float)
        lr = np.log(np.where(ne > 0.0, ne, np.nan) / nm)
        z = _z_topside(lr)
        u = z if a < 1e-9 else np.expm1(a * z) / a
        return np.where(lr <= 0.0, hm + h0 * u, np.nan)

    return _Layer(nm, hm, ne_of_h, height_of_ne, True, 0.0, 2.0 * h0, {"a": a})


def _chebyshev_layer(x: np.ndarray, fs_hz: float, h_sat: float, n_grid: int) -> _Layer:
    fm = math.exp(x[0])
    hm = x[1] * _KM
    rm = h_sat - hm
    coef = np.asarray(x[2:], dtype=float)                       # A_1 ... A_{n-1}, in km
    a0 = -rm / _KM - float(np.sum(coef))                        # R(g = 1) = 0: the profile starts at the spacecraft
    allc = np.concatenate(([a0], coef))
    if not fm > fs_hz * 1.001:
        nan_fn = lambda v: np.full(np.shape(v), np.nan)  # noqa: E731
        return _Layer(float("nan"), hm, nan_fn, nan_fn, False, 1e3, float("nan"), {})
    f = fs_hz * (fm / fs_hz) ** np.linspace(1e-6, 1.0 - 1e-6, n_grid)              # ascending in f_N
    g = np.log(f / fm) / math.log(fs_hz / fm)
    xx = np.clip(2.0 * g - 1.0, -1.0, 1.0)
    tot = np.zeros_like(g)
    for i, c in enumerate(allc):
        tot = tot + c * np.cos(i * np.arccos(xx))
    h = h_sat - (rm + np.sqrt(np.maximum(g, 0.0)) * tot * _KM)    # falls as f_N rises when the profile is monotone
    dh = np.diff(h)
    penalty = float(np.sum(np.maximum(dh, 0.0)) / (10.0 * _KM))
    valid = bool(np.all(dh <= 0.0))
    h_asc, f_asc = h[::-1], f[::-1]
    order = np.argsort(h_asc)
    h_asc, f_asc = h_asc[order], f_asc[order]

    def ne_of_h(alt: np.ndarray) -> np.ndarray:
        return density_from_plasma_frequency(np.interp(np.asarray(alt, dtype=float), h_asc, f_asc, left=fm, right=fs_hz))

    def height_of_ne(ne: np.ndarray) -> np.ndarray:
        fn = np.asarray(plasma_frequency(np.asarray(ne, dtype=float)))
        return np.where((fn <= fm) & (fn >= fs_hz), np.interp(fn, f, h), np.nan)

    nm = float(density_from_plasma_frequency(fm))
    return _Layer(nm, float(hm), ne_of_h, height_of_ne, valid, penalty, float("nan"), {"coef_km": allc.tolist(), "fm_hz": fm})


def _family_setup(family: str, cfg: Mapping[str, Any], ln_lo: float, ln_hi: float, hm_hi_km: float, nm_start: float):
    """Bounds, starts and scales of the parameters of a family (the first parameter is ``ln NmF2``, or ``ln fm`` for the Chebyshev form)."""
    hm_lo = float(cfg["hm_min_km"])
    if family == "chapman":
        lo = np.array([ln_lo, hm_lo, 0.0])
        hi = np.array([ln_hi, hm_hi_km, float(cfg["a_max"])])
        starts = [np.array([nm_start, float(h), float(a)]) for h in cfg["hm_starts_km"] for a in cfg["a_starts"]]
        scale = np.array([0.1, 50.0, 0.3])
    else:
        n = int(cfg["n_coef"]) - 1
        lo = np.concatenate(([ln_lo, hm_lo], np.full(n, -3000.0)))
        hi = np.concatenate(([ln_hi, hm_hi_km], np.full(n, 3000.0)))
        starts = [np.concatenate(([nm_start, float(h)], [-300.0] + [0.0] * (n - 1))) for h in cfg["hm_starts_km"]]
        scale = np.concatenate(([0.05, 50.0], np.full(n, 100.0)))
    return lo, hi, starts, scale


# -- the result -----------------------------------------------------------------------------------------------------------------


@dataclass(frozen=True)
class WholeFit:
    """The whole-ionogram fit: the profile, its parameters and uncertainties, and how well it explains the traces.

    ``nmf2`` (m^-3), ``hmf2_m`` with their 1-sigma values (the fit's and the model spread in quadrature); ``scale_height_m`` is the
    Chapman layer's ``Hp`` and NaN for the Chebyshev form.  ``status`` is ``"fitted"`` or ``"no_fit"`` (with ``flags["reason"]``).
    ``flags["runner_up"]`` is the other minimum of the estimate's family, when there is one, and ``flags["families"]`` the
    estimate of each family.
    """

    nmf2: float
    nmf2_sigma: float
    hmf2_m: float
    hmf2_sigma_m: float
    scale_height_m: float
    ne_sat: float
    h_sat_m: float
    status: str
    flags: Mapping[str, Any] = field(default_factory=dict)
    layer: Any = None

    def height_m(self, ne: np.ndarray) -> np.ndarray:
        """Height (m) of the fitted profile at density ``ne`` (NaN above the peak density or below the spacecraft's)."""
        return self.layer.height_of_ne(ne)

    def density(self, alt_m: np.ndarray) -> np.ndarray:
        return self.layer.ne_of_h(alt_m)

    def profile(self, n: int = 200) -> DensityProfile:
        """The fitted profile as a density profile from the peak to the spacecraft."""
        alt = np.linspace(self.hmf2_m, self.h_sat_m, n)
        return DensityProfile(alt_m=alt, ne=self.density(alt), flags={"whole_fit": True}, source="tss.l4_retrieval.whole_fit")


def _no_fit(h_sat_m: float, reason: str, **extra: Any) -> WholeFit:
    nan = float("nan")
    return WholeFit(nmf2=nan, nmf2_sigma=nan, hmf2_m=nan, hmf2_sigma_m=nan, scale_height_m=nan, ne_sat=nan, h_sat_m=h_sat_m,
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


def _fit_family(family: str, data: dict[str, Any], fld: Callable[..., Any], cfg: Mapping[str, Any], h_sat: float, f_start_hz: float,
                ne_sat: float, prior: tuple[float, float] | None, ln_lo: float, ln_hi: float):
    modes = list(data)
    pen = float(cfg["cutoff_penalty_ln"])
    n_quad = int(cfg["n_quad"])
    hm_hi = (h_sat - 30.0e3) / _KM
    nm_start = float(np.clip(prior[0] if prior else ln_lo + 0.3, ln_lo + 1e-6, ln_hi - 1e-6))
    lo, hi, starts, scale = _family_setup(family, cfg, ln_lo, ln_hi, hm_hi, nm_start)
    if family == "chebyshev":
        # the first parameter is ln fm, the plasma frequency of the peak: ln fm = 0.5 ln(NmF2 * C) with f_N^2 = C Ne
        c0 = 0.5 * math.log(_C_FP2)
        lo[0], hi[0] = 0.5 * lo[0] + c0, 0.5 * hi[0] + c0
        for s in starts:
            s[0] = 0.5 * s[0] + c0
        prior_x = None if prior is None else (0.5 * prior[0] + c0, 0.5 * prior[1])
        scale[0] = 0.05
    else:
        prior_x = prior

    def build(x: np.ndarray) -> _Layer:
        if family == "chapman":
            return _chapman_layer(x, ne_sat, h_sat)
        return _chebyshev_layer(x, f_start_hz, h_sat, int(cfg["n_grid"]))

    n_res = sum(v[0].size for v in data.values()) + (1 if prior_x is not None else 0)

    def resid(x: np.ndarray) -> np.ndarray:
        lay = build(x)
        if not (math.isfinite(lay.nmf2) and lay.valid):
            # a non-monotone or degenerate profile: a large penalty that grows with the violation, so the search is pushed back
            return np.full(n_res, 30.0 * (1.0 + (lay.penalty if math.isfinite(lay.penalty) else 10.0)))
        out = []
        fm_hz = math.sqrt(lay.nmf2 * _C_FP2)
        for m in modes:
            f, r, s = data[m]
            rng = forward_range_profile_m(f, m, lay.ne_of_h, lay.hm_m, h_sat, fld, n_quad=n_quad)
            bad = ~np.isfinite(rng)
            res = np.where(bad, 0.0, (rng - r) / s)
            if bad.any():                                  # above the model's cut-off: no echo, a penalty on the excess
                fc = fm_hz if m == "O" else _x_cutoff_hz(fm_hz, lay.hm_m, fld)
                res = np.where(bad, np.log(np.maximum(f / fc, 1.0 + 1e-6)) / pen, res)
            out.append(res)
        if prior_x is not None:
            out.append(np.array([(x[0] - prior_x[0]) / prior_x[1]]))
        return np.concatenate(out)

    sols = []
    for x0 in starts:
        x0 = np.clip(x0, lo + 1e-6, hi - 1e-6)
        try:
            sol = least_squares(resid, x0, bounds=(lo, hi), method="trf", loss="soft_l1", f_scale=float(cfg["loss_scale"]), x_scale=scale,
                                xtol=1e-9, ftol=1e-9, gtol=1e-9, max_nfev=int(cfg["max_nfev"]))
        except (ValueError, FloatingPointError, np.linalg.LinAlgError):
            continue
        if np.isfinite(sol.cost) and build(sol.x).valid:
            sols.append(sol)
    sols.sort(key=lambda s: s.cost)
    return sols, build, lo, hi, prior_x


def fit_whole_ionogram(ionogram: Ionogram, platform: PlatformState, field_model: Callable[..., Any], *, f_start_hz: float | None = None,
                       fo_hz: float | None = None, **settings: Any) -> WholeFit:
    """Fit the profile to the O and X traces of ``ionogram`` together.

    ``field_model`` is the field callable of the layered retrieval (``alt_m -> (f_H_hz, theta_rad)``).  ``f_start_hz`` is the
    plasma frequency at the spacecraft (default the tracker's onboard prior in ``flags["tracker"]["priors"]["f_n_hz"]``).
    ``fo_hz`` is foF2 for the prior (default the tracker's cusp, ``flags["tracker"]["cusp"]["fo_hz"]``); with
    ``fo_prior=False`` it is not used.  ``settings`` are :data:`DEFAULTS`.
    """
    unknown = set(settings) - set(DEFAULTS)
    if unknown:
        raise ValueError(f"unknown settings {sorted(unknown)}; expected {sorted(DEFAULTS)}")
    cfg = {**DEFAULTS, **settings}
    families = tuple(cfg["families"])
    if not families or any(f not in FAMILIES for f in families):
        raise ValueError(f"families must be a non-empty subset of {FAMILIES}; got {families}")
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

    f_top_o = float(data["O"][0].max()) if "O" in data and data["O"][0].size else f_start_hz
    f_max = max(float(v[0].max()) for v in data.values() if v[0].size)
    nm_lo = float(density_from_plasma_frequency(f_top_o)) * 1.0005
    ln_lo = math.log(max(nm_lo, ne_sat * 1.01))
    ln_hi = ln_lo + math.log(60.0)
    prior = None if fo_hz is None else (math.log(float(density_from_plasma_frequency(fo_hz))), 2.0 * float(cfg["fo_sigma_frac"]))

    est: dict[str, Any] = {}
    results: dict[str, Any] = {}
    for fam in families:
        sols, build, lo, hi, prior_x = _fit_family(fam, data, field_model, cfg, h_sat, f_start_hz, ne_sat, prior, ln_lo, ln_hi)
        if not sols:
            est[fam] = {"status": "no_fit"}
            continue
        best = sols[0]
        lay = build(best.x)
        runner = next((s for s in sols[1:] if abs(s.x[1] - best.x[1]) > float(cfg["runner_up_hm_km"])), None)
        est[fam] = {"status": "fitted", "hmf2_m": lay.hm_m, "nmf2": lay.nmf2, "cost": float(best.cost)}
        results[fam] = (best, lay, runner, lo, hi, prior_x)
    if not results:
        return _no_fit(h_sat, "every start failed", n_samples=n_samples, families=est)

    first = next(f for f in families if f in results)
    best, lay, runner, lo, hi, prior_x = results[first]
    hm, nm = lay.hm_m, lay.nmf2
    fm_hz = math.sqrt(nm * _C_FP2)
    per_mode: dict[str, Any] = {}
    chi2 = 0.0
    n_used = 0
    for m in data:
        f, r, s = data[m]
        rng = forward_range_profile_m(f, m, lay.ne_of_h, hm, h_sat, field_model, n_quad=int(cfg["n_quad"]))
        z = (rng - r) / s
        fin = np.isfinite(z)
        chi2 += float(np.sum(z[fin] ** 2))
        n_used += int(fin.sum())
        per_mode[m] = {"n": int(f.size), "n_no_echo": int((~fin).sum()),
                       "median_abs_resid_km": float(np.median(np.abs((rng - r)[fin])) / _KM) if fin.any() else float("nan"),
                       "median_resid_km": float(np.median((rng - r)[fin]) / _KM) if fin.any() else float("nan"),
                       "frac_within_3sigma": float(np.mean(np.abs(z[fin]) <= 3.0)) if fin.any() else float("nan")}
    n_par = best.x.size
    dof = max(n_used - n_par + (1 if prior_x is not None else 0), 1)
    chi2_red = chi2 / dof
    try:
        j = best.jac
        cov = np.linalg.pinv(j.T @ j) * max(1.0, chi2_red)
        sig_hm_km = float(math.sqrt(cov[1, 1]))
        sig_ln0 = float(math.sqrt(cov[0, 0]))
        sig_ln_nm = sig_ln0 if first == "chapman" else 2.0 * sig_ln0
    except (np.linalg.LinAlgError, ValueError):
        sig_hm_km = sig_ln_nm = float("nan")
    sigma_failed = not (math.isfinite(sig_hm_km) and math.isfinite(sig_ln_nm))     # the sigmas are then NaN, and say so
    spread_hm = 0.0
    spread_nm = 0.0
    for f in (f for f in results if f != first):
        spread_hm = max(spread_hm, abs(results[f][1].hm_m - hm))
        spread_nm = max(spread_nm, abs(results[f][1].nmf2 - nm))
    w_spread = float(cfg["spread_weight"])
    sig_hm = math.hypot(sig_hm_km * _KM, w_spread * spread_hm)
    sig_nm = math.hypot(nm * sig_ln_nm, w_spread * spread_nm)
    at_bound = bool(np.any(np.abs(best.x - lo) < 1e-6 * np.maximum(1.0, np.abs(lo))) or np.any(np.abs(best.x - hi) < 1e-6 * np.maximum(1.0, np.abs(hi))))
    ambiguous = bool(runner is not None and runner.cost <= float(cfg["runner_up_ratio"]) * best.cost)
    flags: dict[str, Any] = {
        "family": first, "n_samples": n_samples, "per_mode": per_mode, "chi2": chi2, "chi2_per_dof": chi2_red, "dof": dof,
        "cost": float(best.cost), "at_bound": at_bound, "converged": bool(best.success), "fo_prior": prior is not None,
        "fo_hz_used": fo_hz, "f_start_hz": float(f_start_hz), "f_max_hz": f_max, "ambiguous": ambiguous,
        "fit_sigma_hmf2_m": sig_hm_km * _KM, "fit_sigma_failed": sigma_failed, "model_spread_hmf2_m": spread_hm, "model_spread_nmf2": spread_nm,
        "x_cutoff_hz": _x_cutoff_hz(fm_hz, hm, field_model), "families": est, "detail": dict(lay.detail),
        "settings": {k: (list(v) if isinstance(v, tuple) else v) for k, v in cfg.items()},
    }
    if runner is not None:
        flags["runner_up"] = {"hmf2_m": float(runner.x[1] * _KM), "cost": float(runner.cost),
                              "cost_ratio": float(runner.cost / best.cost) if best.cost > 0 else float("inf")}
    return WholeFit(nmf2=nm, nmf2_sigma=sig_nm, hmf2_m=hm, hmf2_sigma_m=sig_hm, scale_height_m=lay.scale_height_m, ne_sat=ne_sat,
                    h_sat_m=h_sat, status="fitted", flags=flags, layer=lay)


# -- the comparison -------------------------------------------------------------------------------------------------------------------


def compare_with_layered(whole: WholeFit, layered: DensityProfile, estimate: Any | None = None, *, k_sigma: float = 3.0,
                         min_diff_m: float = 20.0e3, fit_chi2_max: float = 4.0, peak_tol_m: float = 40.0e3) -> dict[str, Any]:
    """Where the layered result and the whole-ionogram fit disagree, and whether the fit can be believed there.

    Over the levels of ``layered`` (the measured part; model points are not in it) the height of the fitted profile at the same density
    is compared with the retrieved height.  A level is *flagged* when the difference is over ``k_sigma`` of the combined sigma
    (the level's ``alt_sigma_total_m`` or ``alt_sigma_m``, and the fit's) and over ``min_diff_m``.  ``verdict`` is ``"agree"``,
    ``"differ"`` (flagged levels or a peak disagreement, and the fit explains the traces), ``"fit_poor"`` (the smooth profile does not
    explain the traces, ``chi2_per_dof`` over ``fit_chi2_max``: a structure, an oblique echo or a mis-scaled trace, so the disagreement is
    not a finding about the layered result) or ``"no_fit"``.  The peak comparison is against ``estimate`` (the layered
    :class:`~tss.l4_retrieval.peak.PeakEstimate`) when given.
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
    ok = ok & np.isfinite(d)
    s_fit = whole.flags.get("fit_sigma_hmf2_m", float("nan"))
    s_tot = np.sqrt(np.where(np.isfinite(sig), sig, 0.0) ** 2 + (s_fit if math.isfinite(s_fit) else 0.0) ** 2)
    with np.errstate(invalid="ignore", divide="ignore"):
        z = np.abs(d) / np.where(s_tot > 0.0, s_tot, np.nan)
    flagged = ok & (np.abs(d) > min_diff_m) & ((~np.isfinite(z)) | (z > k_sigma))
    rep: dict[str, Any] = {
        "n_levels": int(ok.sum()), "n_flagged": int(flagged.sum()),
        "median_dh_km": float(np.median(d[ok]) / _KM) if ok.any() else float("nan"),
        "max_abs_dh_km": float(np.max(np.abs(d[ok])) / _KM) if ok.any() else float("nan"),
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
