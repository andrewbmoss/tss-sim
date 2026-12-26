"""Layer: L4
WP: WP6
Claims: C2, C3
Status: partial
Requirements: INS-02, INS-05, INS-09, SCI-18

Propagated uncertainty through the lamination inversion.  The random part is
implemented (WP6 Phase 1a), and so is the bias budget (Phase 1b), kept apart from it.

What this delivers
------------------
:func:`with_uncertainty` takes a profile from any lamination tier and returns
it with three fields filled: ``alt_cov_m2`` (the covariance of the retrieved
heights, dense, in m^2, in the order of ``alt_m``), ``alt_sigma_m`` (the square
root of its diagonal) and ``ne_sigma`` (``|dNe/dh|`` times that, the density
error at matched height).  Nothing is computed unless it is called, and the
pipeline calls it only when the campaign sets ``uncertainty.enabled``, which is
off by default, so no M2 number moves.

The interface is ``Plans/WP5P6_WP6_interface.md`` items I1 to I3 and I6 to I8.
:func:`height_at_plasma_frequency_m` is I6, :func:`covariance_terms` is I7 and
the ``flags["geometry"]`` tags are I8.  :func:`bias_budget_m` gives the terms (I4),
``with_uncertainty(bias=True)`` the total sigma ``alt_sigma_total_m`` (I2b) and the
common-mode list (I5).  The first-lamina term and flag (WP6 first-lamina plan, step 2) are in
:mod:`tss.l4_retrieval.first_lamina`; the term enters the budget only with ``first_lamina=True``.  The
field-model term and flag (WP6 Phase 3) are in :mod:`tss.l4_retrieval.field_model_error`; the term enters the
budget only with ``field_model=True``.  The reflection offset of each level and the height error a tilted layer
could hide there (WP6 Phase 4) are in :mod:`tss.l4_retrieval.lateral_offset`; both are written, and the term enters
the budget, only with ``lateral_offset=True``.

What goes in, and what does not
-------------------------------
The retrieved height of level ``k`` is ``z_k = h_s - sum_{j<=k} t_j`` with the
lamina thicknesses ``t`` the solution of ``G t = R'`` (field-free) or of its
magnetoionic form.  Two random sources enter, to first order:

1.  **Virtual range error.**  The tracker's per-sample sigma
    (``Ionogram.flags["range_sigma_m"]``), times a scale per class that is 1 until
    the calibration of Phase 1b.  It enters the right-hand side, independent from
    sample to sample (a banded covariance if the calibration finds correlated
    residuals).
2.  **Starting-value error.**  ``f_0`` is the upper edge of the first lamina and
    displaces every height below it.  Its sigma is half a frequency step when the
    tracker's trace start or trace floor set it, which is the bound the tracker
    claims (``l4_retrieval.base``: unbiased to within half a step), or the
    uniform-distribution sigma, a step over root twelve, as an option; zero for a
    value given from in-situ data or the truth, unless one is stated.  The
    resonance, where one rings, is located to a column, so the same rule is
    used; the tracker does not report a resonance width.

Not in the covariance, by design:

* **The sounding frequencies.**  They are synthesised and known to far better
  than any other term here, and the density at each reflection, ``Ne = (f /
  8.98)^2``, is exact given the frequency.  The INS-02 step is a sampling
  resolution, not an error, so it is not propagated.  (The old stub listed a
  frequency term in the matrix; it is not needed.)  Phase 1b checks this by
  perturbing the frequencies by the INS-02 accuracy.
* **The field.**  The Jacobian carries the gyrofrequency scale and the term is
  built, but its sigma is zero until WP6 Phase 3 supplies a field uncertainty.
* **Biases.**  The leading edge, the dispersion smear, the lamina law, the
  starting value of the ``lowest_trace`` fallback, an uncorrected Doppler and a
  mislabelled trace are biases, not variances.  They go in ``bias_budget_m`` and
  are kept apart, because a bias added to a variance in quadrature understates
  it when small and swamps the random part when large.  Only ``alt_sigma_total_m``,
  which SCI-18 scores, adds them, term by term.

Why the covariance is dense
---------------------------
The inversion is forward substitution down a lower-triangular system, so an
error in an early lamina displaces everything beneath it and never washes out.
The covariance of the heights is therefore strongly correlated down the
profile, and the diagonal alone would understate the uncertainty of any
quantity that integrates down the profile or differences two levels.  Route two
(WP5 P6) differences the height of one plasma frequency between two passes and
reads this matrix for that reason.

Linearisation
-------------
First order, ``C_z = J_R C_R J_R^T + sigma_f0^2 j_f0 j_f0^T``, with the Jacobians
of :func:`tss.l1_propagation.lamination.lamination_jacobian`.  It fails where
the inversion is nonlinear in the errors: a first lamina whose width is of the
order of ``sigma_f0`` (low plasma frequency at the spacecraft, the cusp).  The
Monte Carlo of :mod:`tss.studies.wp6_uncertainty` is the check, and the points
where the two disagree are listed there.

Raises
------
``ValueError`` where the inputs cannot give a sigma (no range sigma and no cell
size, a profile that does not belong to the ionogram).
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import replace
from typing import Any

import numpy as np

from tss.constants import plasma_frequency
from tss.interfaces import DensityProfile, Ionogram, PlatformState
from tss.l1_propagation.lamination import (
    FieldModel,
    geomagnetic_field_model,
    lamina_thicknesses_m,
    lamina_thicknesses_magnetoionic_law_m,
    lamina_thicknesses_magnetoionic_m,
    lamination_jacobian,
)
from tss.l4_retrieval.bias_table import BiasTable
from tss.l4_retrieval.range_sigma import RangeCalibration, quality_group

__all__ = [
    "range_covariance_m2",
    "propagate_covariance",
    "height_covariance_m2",
    "covariance_terms",
    "starting_value_sigma_hz",
    "density_sigma_m3",
    "height_at_plasma_frequency_m",
    "height_covariance_at_plasma_frequencies_m",
    "bias_budget_m",
    "first_lamina_of",
    "field_model_of",
    "with_uncertainty",
    "budget_table",
    "BIAS_TERMS",
    "UNSIGNED_BIAS_TERMS",
]

F0_SIGMA_RULES: tuple[str, ...] = ("half_step", "uniform")
"""The starting-value sigma rules: half a step (the tracker's bound, taken as one
sigma, conservative) or a step over root twelve (uniform over that bound)."""

BIAS_TERMS: tuple[str, ...] = (
    "leading_edge", "dispersion_smear", "mislabelling", "trace_quality", "lamina_law", "starting_value",
    "uncorrected_doppler", "first_lamina", "field_model", "lateral_gradient",
)
"""The terms of the bias budget (:func:`bias_budget_m`), each a height shift of every profile point.

``first_lamina`` is last so that, while it is zero (its switch off, or ``f1 / f0`` at or below 1.1), every
sum over the terms is the same number, bit for bit, as without it.  ``field_model`` (WP6 Phase 3) and
``lateral_gradient`` (WP6 Phase 4) follow it for the same reason."""
UNSIGNED_BIAS_TERMS: tuple[str, ...] = ("lamina_law", "field_model", "lateral_gradient")
"""The terms that are magnitudes for the quadrature sum, with no sign: they never enter a predicted shift."""
BIAS_COMMON_MODE: tuple[str, ...] = ("leading_edge", "dispersion_smear", "lamina_law", "field_model")
"""The terms WP6 expects to be the same on two passes of one ground track (interface item I5)."""
_MISLABEL_GROUPS = ("low_confidence", "blended")


# -- the inputs ----------------------------------------------------------------------


def _mode_index(profile_flags: Mapping[str, Any], ionogram: Ionogram, l4: Any) -> int:
    modes = [str(m) for m in tuple(ionogram.modes)]
    label = profile_flags.get("mode")
    if label is not None and str(label) in modes:
        return modes.index(str(label))
    return int(getattr(l4, "mode_index", 0))


def _trace_with_sigma(ionogram: Ionogram, mode_index: int) -> tuple[np.ndarray, np.ndarray, np.ndarray | None]:
    """The traced points of one mode column, sorted by frequency, with the tracker's sigma.

    The selection and the order are those of :func:`tss.l4_retrieval.base.trace_points`,
    so index ``i`` here is lamina ``i`` of the inversion before the points at or
    below the starting frequency are dropped.  The sigma is ``None`` when the
    L3 tier did not record one, and ``NaN`` where it recorded none for a point.
    """
    freq = np.asarray(ionogram.freq_hz, dtype=float)
    vr = np.asarray(ionogram.virtual_range_m, dtype=float)
    column = vr[:, int(mode_index)]
    keep = np.isfinite(freq) & np.isfinite(column)
    order = np.argsort(freq[keep])
    f, r = freq[keep][order], column[keep][order]
    raw = (ionogram.flags or {}).get("range_sigma_m")
    if raw is None:
        return f, r, None
    sig = np.asarray(raw, dtype=float)
    sig = sig[:, int(mode_index)] if sig.ndim == 2 else sig
    if sig.shape != freq.shape:
        return f, r, None
    sig = np.where(sig > 0.0, sig, np.nan)   # the tracker writes -1 where it has none
    return f, r, sig[keep][order]


def resolve_calibration(calibration: Any) -> RangeCalibration | None:
    """A calibration object, a path to its table, ``"default"`` for the packaged table, or ``None``."""
    if calibration is None or isinstance(calibration, RangeCalibration):
        return calibration
    from tss.l4_retrieval.range_sigma import load_calibration

    return load_calibration(None if str(calibration) == "default" else calibration)


def _trace_class_inputs(ionogram: Ionogram, mode_index: int) -> tuple[np.ndarray, np.ndarray]:
    """Quality bits and SNR of the traced points, in the order of :func:`_trace_with_sigma`."""
    freq = np.asarray(ionogram.freq_hz, dtype=float)
    column = np.asarray(ionogram.virtual_range_m, dtype=float)[:, int(mode_index)]
    keep = np.isfinite(freq) & np.isfinite(column)
    order = np.argsort(freq[keep])

    def col(raw: Any) -> np.ndarray:
        if raw is None:
            return np.full(freq.shape, np.nan)
        a = np.asarray(raw, dtype=float)
        a = a[:, int(mode_index)] if a.ndim == 2 else a
        return a if a.shape == freq.shape else np.full(freq.shape, np.nan)

    quality = col((ionogram.flags or {}).get("sample_quality"))
    snr = col(ionogram.snr_db)
    return quality[keep][order], snr[keep][order]


def range_covariance_m2(
    ionogram: Ionogram,
    *,
    mode_index: int = 0,
    scale: float = 1.0,
    calibration: RangeCalibration | None = None,
    rho: float | None = None,
    range_resolution_m: float | None = None,
) -> np.ndarray:
    """Covariance of the measured virtual ranges of the traced points, m^2.

    The tracker's per-sample sigma (``flags["range_sigma_m"]``,
    ``sqrt((cell / (2 sqrt(SNR)))^2 + cell^2 / 12)``) times a scale, squared, on
    the diagonal.  The scale is ``scale`` (1 by default: the tracker's own
    sigma), or, given a ``calibration`` (:mod:`tss.l4_retrieval.range_sigma`),
    that table's scale for the class of each sample (its quality bits and SNR)
    times ``scale``.  A point with no sigma of its own, or an ionogram from a
    tier that records none, takes ``range_resolution_m / sqrt(12)`` (a uniform
    error over one cell; the ionogram's own ``range_resolution_m`` when it is not
    given), and failing that the median of the sigmas it has.

    ``rho`` (default the calibration's, else 0) is the lag-1 correlation of the
    errors of neighbouring traced samples: the matrix is then
    ``sigma_i sigma_j rho^|i-j|``, which is positive definite.  The covariance is
    over the points ``trace_points`` returns for this column, in frequency
    order, whether or not the inversion later drops them.

    Biases are not here (``bias_budget_m``): the leading edge, the median
    residual of the calibration, and the Doppler bias, which is the full
    first-order one while ``residual_range_bias_m`` is ``None``.
    """
    f, _, sig = _trace_with_sigma(ionogram, mode_index)
    cell = range_resolution_m
    if cell is None:
        cell = (ionogram.flags or {}).get("range_resolution_m")
    cell_sigma = float(cell) / np.sqrt(12.0) if cell else float("nan")
    if sig is None:
        sig = np.full(f.size, np.nan)
    if not np.all(np.isfinite(sig)):
        fill = cell_sigma if np.isfinite(cell_sigma) else (
            float(np.nanmedian(sig)) if np.any(np.isfinite(sig)) else float("nan")
        )
        if not np.isfinite(fill):
            raise ValueError(
                "no range sigma available: the ionogram has no flags['range_sigma_m'] and no "
                "range cell was given, so the range error cannot be propagated"
            )
        sig = np.where(np.isfinite(sig), sig, fill)
    factor = np.ones(f.size)
    r = 0.0 if rho is None else float(rho)
    if calibration is not None:
        factor = calibration.scales(*_trace_class_inputs(ionogram, mode_index))
        if rho is None:
            r = float(calibration.rho)
    if not 0.0 <= r < 1.0:
        raise ValueError(f"rho must be in [0, 1); got {r}")
    s = float(scale) * factor * sig
    if r == 0.0:
        return np.diag(s**2)
    lag = np.abs(np.subtract.outer(np.arange(s.size), np.arange(s.size)))
    return np.outer(s, s) * r**lag


def starting_value_sigma_hz(
    ionogram: Ionogram,
    f0_hz: float,
    source: str,
    *,
    rule: str = "half_step",
    f_sigma_hz: float | None = None,
    f_sigma_frac: float | None = None,
) -> float:
    """Sigma of the starting plasma frequency, Hz.

    ``f_sigma_hz`` or ``f_sigma_frac`` (a fraction of ``f0_hz``) set it outright.
    Otherwise a value given from in-situ data or the truth (``source`` of
    ``in_situ`` or ``truth``) has none, and one the tracker found (``onboard``,
    or the ``lowest_trace`` fallback, which is also biased) has half the local
    frequency step (``rule="half_step"``) or that step over root twelve
    (``rule="uniform"``), the step being that of the ionogram's frequency axis
    at ``f0_hz``.
    """
    if rule not in F0_SIGMA_RULES:
        raise ValueError(f"unknown starting-value rule {rule!r}, expected one of {F0_SIGMA_RULES}")
    if f_sigma_hz is not None:
        return float(f_sigma_hz)
    if f_sigma_frac is not None:
        return float(f_sigma_frac) * float(f0_hz)
    if source in ("in_situ", "truth"):
        return 0.0
    grid = np.unique(np.asarray(ionogram.freq_hz, dtype=float))
    grid = grid[np.isfinite(grid)]
    if grid.size < 2:
        return 0.0
    i = int(np.searchsorted(grid, float(f0_hz)))
    lo, hi = max(i - 1, 0), min(i, grid.size - 1)
    if hi == lo:
        hi = min(lo + 1, grid.size - 1)
    step = float(grid[hi] - grid[lo])
    return 0.5 * step if rule == "half_step" else step / float(np.sqrt(12.0))


# -- the propagation -----------------------------------------------------------------


def propagate_covariance(
    range_covariance: np.ndarray,
    freq_hz: np.ndarray,
    f_start_hz: float,
    *,
    f_start_sigma_hz: float = 0.0,
    virtual_range_m: np.ndarray | None = None,
    h_sat_m: float | None = None,
    field: FieldModel | None = None,
    jacobian_method: str = "auto",
) -> np.ndarray:
    """Covariance of the lamina thicknesses, m^2.

    ``C_t = J_R C_R J_R^T + sigma_f0^2 j_f0 j_f0^T`` with the Jacobians of
    :func:`~tss.l1_propagation.lamination.lamination_jacobian`; for the
    field-free inversion ``J_R = G^-1``, so this is ``G^-1 C_R G^-T`` exactly.
    The starting-value term needs ``virtual_range_m`` (its derivative depends on
    the first lamina's thickness) and, for the magnetoionic form, ``h_sat_m``
    and ``field``.  The full matrix is returned, not its diagonal.
    """
    c_r = np.asarray(range_covariance, dtype=float)
    f = np.asarray(freq_hz, dtype=float)
    if c_r.shape != (f.size, f.size):
        raise ValueError(f"range_covariance must be {f.size} x {f.size}; got {c_r.shape}")
    sigma0 = float(f_start_sigma_hz)
    if sigma0 != 0.0 and virtual_range_m is None:
        raise ValueError("the starting-value term needs virtual_range_m, since its derivative depends on it")
    if virtual_range_m is None:
        # the range block alone: in the field-free form it does not depend on the ranges
        r = np.zeros(f.size)
        wrt: tuple[str, ...] = ("range",)
    else:
        r = np.asarray(virtual_range_m, dtype=float)
        wrt = ("range", "f0") if sigma0 != 0.0 else ("range",)
    jac = lamination_jacobian(r, f, f_start_hz, h_sat_m, field, wrt=wrt, method=jacobian_method)
    c_t = jac["range"] @ c_r @ jac["range"].T
    if "f0" in jac:
        c_t = c_t + sigma0**2 * np.outer(jac["f0"], jac["f0"])
    return 0.5 * (c_t + c_t.T)


def height_covariance_m2(
    range_covariance: np.ndarray,
    freq_hz: np.ndarray,
    f_start_hz: float,
    *,
    f_start_sigma_hz: float = 0.0,
    virtual_range_m: np.ndarray | None = None,
    h_sat_m: float | None = None,
    field: FieldModel | None = None,
    jacobian_method: str = "auto",
) -> np.ndarray:
    """Covariance of the retrieved heights of the soundings, m^2, in frequency order.

    ``z_k = h_s - sum_{j<=k} t_j``, so ``C_z = S C_t S^T`` with ``S`` the
    lower-triangular matrix of ones.  The spacecraft point and the reordering to
    ascending altitude are done by :func:`with_uncertainty`.
    """
    c_t = propagate_covariance(
        range_covariance, freq_hz, f_start_hz, f_start_sigma_hz=f_start_sigma_hz,
        virtual_range_m=virtual_range_m, h_sat_m=h_sat_m, field=field, jacobian_method=jacobian_method,
    )
    s = np.tril(np.ones_like(c_t))
    c_z = s @ c_t @ s.T
    return 0.5 * (c_z + c_z.T)


class _Linearisation:
    """What an uncertainty needs, recovered from a profile, its ionogram and its tier."""

    def __init__(self, profile: DensityProfile, ionogram: Ionogram, platform: PlatformState | None,
                 l4: Any) -> None:
        flags = dict(profile.flags or {})
        self.mode_index = _mode_index(flags, ionogram, l4)
        f_all, r_all, _ = _trace_with_sigma(ionogram, self.mode_index)
        self.f0 = float(flags["start_plasma_hz"])
        self.h_s = float(flags["spacecraft_alt_m"])
        self.source = str(flags.get("starting_value", ""))
        self.magnetoionic = bool(flags.get("magnetoionic", False))
        self.law = str(flags.get("lamina_law_name", "linear_f"))
        if flags.get("x_trace_used"):
            raise ValueError("the propagated uncertainty is defined for the O trace only; this profile was inverted with the X trace (use_x)")
        if self.law != "linear_f" and not self.magnetoionic:
            raise ValueError(f"the lamina law {self.law!r} is magnetoionic; this profile is not")
        self.usable = f_all > self.f0
        self.f, self.r = f_all[self.usable], r_all[self.usable]
        self.n = self.f.size
        n_prof = int(np.asarray(profile.alt_m).size)
        if n_prof == self.n + 1:
            self.include_spacecraft_point = True
        elif n_prof == self.n:
            self.include_spacecraft_point = False
        else:
            raise ValueError(
                f"the profile has {n_prof} points but the ionogram gives {self.n} laminae; "
                "it was not produced from this ionogram and starting value"
            )
        self.field: FieldModel | None = None
        if self.magnetoionic:
            self.field = getattr(l4, "field", None)
            if self.field is None:
                if platform is None:
                    raise ValueError("a magnetoionic profile needs the platform (or the tier's field) to rebuild its field")
                self.field, _ = geomagnetic_field_model(
                    platform.lat_deg, platform.lon_deg, platform.epoch, self.h_s,
                    prefer=str(getattr(l4, "geomagnetic_model", "auto")),
                )
        self.t = self._thicknesses(self.f0)
        alt = self.h_s - np.cumsum(self.t)
        if self.include_spacecraft_point:
            alt = np.concatenate(([self.h_s], alt))
        # the tier sorts its profile by altitude with ``np.argsort``; so do we
        self.order = np.argsort(alt)
        if not np.allclose(alt[self.order], np.asarray(profile.alt_m, dtype=float), rtol=0.0, atol=1.0e-3):
            raise ValueError("the profile does not match the inversion of this ionogram and starting value")

    def _thicknesses(self, f0_hz: float) -> np.ndarray:
        if self.law != "linear_f":
            return lamina_thicknesses_magnetoionic_law_m(self.r, self.f, f0_hz, self.h_s, self.field, self.law)[0]
        if self.magnetoionic:
            return lamina_thicknesses_magnetoionic_m(self.r, self.f, f0_hz, self.h_s, self.field)
        return lamina_thicknesses_m(self.r, self.f, f0_hz)

    def jacobian_method(self, requested: str) -> str:
        """The method the Jacobian is taken by: as requested for the default law, finite differences otherwise
        (the exact and frozen forms are written for the default law)."""
        return requested if self.law == "linear_f" else "fd"

    def embed(self, c_z: np.ndarray) -> np.ndarray:
        """Covariance of the laminae's heights to the profile: spacecraft point added, ascending."""
        if self.include_spacecraft_point:
            full = np.zeros((self.n + 1, self.n + 1))
            full[1:, 1:] = c_z
        else:
            full = c_z
        return full[np.ix_(self.order, self.order)]

    def embed_vector(self, v: np.ndarray) -> np.ndarray:
        """A per-lamina vector in the profile's order (zero at the spacecraft point)."""
        full = np.concatenate(([0.0], v)) if self.include_spacecraft_point else np.asarray(v, dtype=float)
        return full[self.order]

    def heights(self, f0_hz: float) -> np.ndarray:
        """The heights of the laminae's reflection levels for a starting plasma frequency, metres."""
        return self.h_s - np.cumsum(self._thicknesses(f0_hz))


F0_METHODS: tuple[str, ...] = ("linear", "uniform_quadrature", "normal_quadrature")
"""How the starting-value error is propagated: the derivative (first order, the rule's
sigma) or Gauss-Legendre quadrature over the uniform interval of half width the bound."""
N_QUADRATURE = 24

F0_TRUNCATION_EPS = 1.0e-3
"""The starting frequency is cut off at ``(1 - F0_TRUNCATION_EPS)`` times the first sounding, in the quadrature of the
starting-value term and in the Monte Carlo that checks it.  With Jackson's lamina law the heights below the first lamina
grow as ``(f1 - f0)**-0.5`` when the start ``f0`` approaches the first sounding ``f1``, so the variance of a start that
reaches ``f1`` has no finite limit and the quadrature and the Monte Carlo cannot agree.  Between 1e-2 and 1e-4 the sigma is
within 20 % of its value at 1e-3 and the two methods agree to 1 to 2 %; 1e-3 is a tenth of a per cent of ``f1``."""


def _f0_quadrature(lin: _Linearisation, half_width_hz: float,
                   sigma_hz: float | None = None, center_hz: float | None = None) -> tuple[np.ndarray, float, np.ndarray, list[float]]:
    """The starting-value term by quadrature over a uniform interval about ``f0``.

    The true plasma frequency at the spacecraft lies in the step below the first
    sounding, so the error of the tracker's start is bounded; for such an error the
    inversion is not linear (the group path per metre of the first lamina goes as
    the inverse root of its width) and the derivative misstates the sigma.  The
    heights are formed at Gauss-Legendre nodes of the interval ``[f0 - h, f0 + h]``,
    clipped to stay below the first sounding, and the covariance is that of the
    heights over the uniform distribution.  Returns that covariance (laminae
    order), the standard deviation of the starting frequency over the interval,
    the shift of the mean height from the height at ``f0`` and the interval.

    With ``sigma_hz`` the distribution is instead a normal of that sigma about
    ``f0``, truncated to the same limits (below the first sounding, above 5 % of
    ``f0``) and taken to plus or minus six sigma: the weights are the
    Gauss-Legendre ones times the density, renormalised.
    """
    top = float(lin.f[0]) * (1.0 - F0_TRUNCATION_EPS)
    floor = 0.05 * lin.f0
    c = lin.f0 if center_hz is None else float(center_hz)
    if sigma_hz is None:
        lo = max(c - float(half_width_hz), floor)
        hi = min(c + float(half_width_hz), top)
        x, w = np.polynomial.legendre.leggauss(N_QUADRATURE)
        wts = 0.5 * w
    else:
        lo = max(c - 6.0 * float(sigma_hz), floor)
        hi = min(c + 6.0 * float(sigma_hz), top)
        x, w = np.polynomial.legendre.leggauss(8 * N_QUADRATURE // 3)
        nodes_ = 0.5 * (hi - lo) * x + 0.5 * (hi + lo)
        wts = w * np.exp(-0.5 * ((nodes_ - c) / float(sigma_hz)) ** 2)
        wts = wts / np.sum(wts)
    nodes = 0.5 * (hi - lo) * x + 0.5 * (hi + lo)
    z = np.array([lin.heights(float(f)) for f in nodes])
    mean = wts @ z
    d = z - mean
    cov = d.T @ (wts[:, None] * d)
    f_mean = float(wts @ nodes)
    sigma = float(np.sqrt(wts @ (nodes - f_mean) ** 2))
    return cov, sigma, mean - lin.heights(lin.f0), [float(lo), float(hi)]


def _terms(
    profile: DensityProfile, ionogram: Ionogram, platform: PlatformState | None, l4: Any, *,
    range_scale: float, f0_rule: str, f0_sigma_hz: float | None, f0_sigma_frac: float | None,
    field_sigma_frac: float, jacobian_method: str, calibration: Any = None,
    f0_method: str = "linear", f0_half_width_hz: float | None = None,
) -> tuple[dict[str, np.ndarray], float, _Linearisation, dict[str, Any]]:
    if f0_method not in F0_METHODS:
        raise ValueError(f"unknown f0_method {f0_method!r}, expected one of {F0_METHODS}")
    lin = _Linearisation(profile, ionogram, platform, l4)
    c_r_all = range_covariance_m2(ionogram, mode_index=lin.mode_index, scale=range_scale,
                                  calibration=resolve_calibration(calibration))
    c_r = c_r_all[np.ix_(lin.usable, lin.usable)]
    sigma0 = starting_value_sigma_hz(ionogram, lin.f0, lin.source, rule=f0_rule,
                                     f_sigma_hz=f0_sigma_hz, f_sigma_frac=f0_sigma_frac)
    jac = lamination_jacobian(lin.r, lin.f, lin.f0, lin.h_s, lin.field,
                              wrt=("range", "f0", "field"), method=lin.jacobian_method(jacobian_method), law=lin.law)
    s = np.tril(np.ones((lin.n, lin.n)))
    d_r, d_0, d_e = s @ jac["range"], s @ jac["f0"], s @ jac["field"]
    raw = {
        "range": d_r @ c_r @ d_r.T,
        "f0": sigma0**2 * np.outer(d_0, d_0),
        "field": float(field_sigma_frac) ** 2 * np.outer(d_e, d_e),
    }
    extras: dict[str, Any] = {"f0_method": f0_method}
    if f0_method in ("uniform_quadrature", "normal_quadrature"):
        # uniform: the bound, half the local step (zero for an in-situ or truth start) unless given;
        # normal: the sigma of the rule, truncated at the first sounding
        half = float(f0_half_width_hz) if f0_half_width_hz is not None else starting_value_sigma_hz(
            ionogram, lin.f0, lin.source, rule="half_step")
        if f0_method == "normal_quadrature":
            half = float(sigma0)
        if half > 0.0:
            c_f0, sigma0, shift, interval = _f0_quadrature(
                lin, half, sigma_hz=float(sigma0) if f0_method == "normal_quadrature" else None)
            raw["f0"] = c_f0
            extras.update(f0_interval_hz=interval, f0_mean_shift_m=lin.embed_vector(shift).tolist())
        else:
            sigma0 = 0.0
            extras.update(f0_interval_hz=[lin.f0, lin.f0], f0_mean_shift_m=np.zeros(lin.embed_vector(np.zeros(lin.n)).shape).tolist())
    return {k: lin.embed(0.5 * (v + v.T)) for k, v in raw.items()}, float(sigma0), lin, extras


def covariance_terms(
    profile: DensityProfile,
    ionogram: Ionogram,
    platform: PlatformState | None = None,
    *,
    l4: Any = None,
    range_scale: float = 1.0,
    f0_rule: str = "half_step",
    f0_sigma_hz: float | None = None,
    f0_sigma_frac: float | None = None,
    field_sigma_frac: float = 0.0,
    jacobian_method: str = "auto",
    calibration: Any = None,
    f0_method: str = "linear",
    f0_half_width_hz: float | None = None,
) -> dict[str, np.ndarray]:
    """The terms of ``alt_cov_m2`` separately, each ``n x n`` in the profile's order (I7).

    ``"range"`` (the tracker's range errors), ``"f0"`` (the starting value) and
    ``"field"`` (a relative gyrofrequency error ``field_sigma_frac``, zero until
    WP6 Phase 3).  They sum to ``alt_cov_m2``.  For attribution: route two reads
    which one dominates.
    """
    terms, _, _, _ = _terms(
        profile, ionogram, platform, l4, range_scale=range_scale, f0_rule=f0_rule,
        f0_sigma_hz=f0_sigma_hz, f0_sigma_frac=f0_sigma_frac, field_sigma_frac=field_sigma_frac,
        jacobian_method=jacobian_method, calibration=calibration,
        f0_method=f0_method, f0_half_width_hz=f0_half_width_hz,
    )
    return terms


def density_sigma_m3(alt_m: np.ndarray, ne: np.ndarray, alt_sigma_m: np.ndarray) -> np.ndarray:
    """``|dNe/dh| sigma_h``, the density error at matched height, m^-3 (I3).

    The derivative is the central difference of the profile itself (one-sided
    at the ends), which is the lamina law's slope to the order of the lamina
    curvature.
    """
    alt = np.asarray(alt_m, dtype=float)
    n = np.asarray(ne, dtype=float)
    if alt.size < 2:
        return np.full(alt.shape, np.nan)
    return np.abs(np.gradient(n, alt)) * np.asarray(alt_sigma_m, dtype=float)


# -- the query -----------------------------------------------------------------------


def _weights(profile: DensityProfile, f_hz: np.ndarray) -> np.ndarray:
    """Interpolation weights of each requested plasma frequency on the profile's points.

    Linear in plasma frequency between neighbouring points, which is the lamina
    law the inversion used.  A row is NaN outside the span of the profile.
    """
    ne = np.asarray(profile.ne, dtype=float)
    with np.errstate(invalid="ignore"):
        pf = plasma_frequency(np.where(ne > 0.0, ne, np.nan))
    ok = np.flatnonzero(np.isfinite(pf))
    order = ok[np.argsort(pf[ok])]
    pfs = pf[order]
    f = np.atleast_1d(np.asarray(f_hz, dtype=float))
    w = np.full((f.size, ne.size), np.nan)
    if order.size < 2:
        return w
    for row, v in enumerate(f):
        if not np.isfinite(v) or v < pfs[0] or v > pfs[-1]:
            continue
        i = min(int(np.searchsorted(pfs, v, side="right")) - 1, order.size - 2)
        span = pfs[i + 1] - pfs[i]
        a = 0.0 if span <= 0.0 else (v - pfs[i]) / span
        w[row] = 0.0
        w[row, order[i]] = 1.0 - a
        w[row, order[i + 1]] = a
    return w


def height_covariance_at_plasma_frequencies_m(
    profile: DensityProfile, f_hz: Any
) -> tuple[np.ndarray, np.ndarray]:
    """Heights at several plasma frequencies and their covariance matrix, m and m^2 (I6).

    ``C = W C_profile W^T`` with the interpolation weights of
    :func:`height_at_plasma_frequency_m`.  NaN rows and columns for a frequency
    outside the retrieved span; an all-NaN matrix when the profile carries no
    covariance.
    """
    w = _weights(profile, f_hz)
    bad = np.isnan(w).any(axis=1)
    wz = np.where(np.isnan(w), 0.0, w)
    z = wz @ np.asarray(profile.alt_m, dtype=float)
    z[bad] = np.nan
    if profile.alt_cov_m2 is None:
        return z, np.full((z.size, z.size), np.nan)
    c = wz @ np.asarray(profile.alt_cov_m2, dtype=float) @ wz.T
    c[bad, :] = np.nan
    c[:, bad] = np.nan
    return z, c


def height_at_plasma_frequency_m(profile: DensityProfile, f_hz: Any) -> tuple[Any, Any]:
    """The true height of a plasma frequency and its sigma, m (I6).

    Interpolates ``alt_m`` linearly in plasma frequency between the profile's
    points (the lamina law) and returns the sigma of the interpolated height
    from ``alt_cov_m2`` with the same weights, so a request between two points
    carries their covariance.  NaN outside the retrieved span, and a NaN sigma
    when the profile carries no covariance.  A scalar in gives scalars out.
    """
    z, c = height_covariance_at_plasma_frequencies_m(profile, f_hz)
    with np.errstate(invalid="ignore"):
        s = np.sqrt(np.diag(c))
    if np.ndim(f_hz) == 0:
        return float(z[0]), float(s[0])
    return z, s


# -- composing -----------------------------------------------------------------------


def _start_interval(lin: _Linearisation, ionogram: Ionogram, source: str) -> tuple[float, float]:
    """Centre and half width of the interval the true starting plasma frequency lies in, Hz.

    A start the tracker found from the trace floor or a resonance (``onboard``) is half a
    step below the first sounding, so the truth lies within half a step of it.  The
    ``lowest_trace`` fallback is the first sounding itself, and the truth lies in the
    step below it.  An in-situ or truth start has no interval (half width 0).
    """
    if source in ("in_situ", "truth"):
        return lin.f0, 0.0
    half = starting_value_sigma_hz(ionogram, lin.f0, source, rule="half_step")
    if source == "lowest_trace":
        return lin.f0 - half, half
    return lin.f0, half


def resolve_bias_table(table: Any) -> BiasTable:
    """A bias table, a path to one, ``"default"`` or ``None`` (the packaged table if it exists, else the defaults)."""
    from tss.l4_retrieval.bias_table import default_bias_table_path, load_bias_table

    if isinstance(table, BiasTable):
        return table
    if table is None or str(table) == "default":
        p = default_bias_table_path()
        return load_bias_table(p) if p.exists() else BiasTable()
    return load_bias_table(table)


def first_lamina_of(profile: DensityProfile, f0_hz: float, *, table: Any = None, in_budget: bool = False,
                    law: str = "linear_f") -> dict[str, Any]:
    """The first-lamina flag of a profile (:func:`tss.l4_retrieval.first_lamina.first_lamina_flag`).

    ``f1`` is the lowest plasma frequency of the profile's levels below the spacecraft point.  ``table`` of ``None`` is
    the table of the profile's lamina ``law`` (``first_lamina.yaml`` for the default law, the entry of
    ``first_lamina_laws.yaml`` for another); a law with no entry has no term here (``term_m`` 0 and
    ``not_evaluated_for_law`` set, ``in_budget`` false).  A table given explicitly is used as it is, for any law.
    """
    from tss.l4_retrieval.first_lamina import (
        first_lamina_flag,
        first_lamina_table_for_law,
        first_level_plasma_hz,
        resolve_first_lamina_table,
    )

    f1 = first_level_plasma_hz(plasma_frequency(np.asarray(profile.ne, dtype=float)), float(f0_hz))
    if table is None and law != "linear_f":
        tab = first_lamina_table_for_law(law)
        if tab is None:
            # no table measured for this law: the default law's linear first lamina is not this law's, so there is no term
            flag = first_lamina_flag(float(f0_hz), f1, resolve_first_lamina_table(None), in_budget=False)
            return {**flag, "term_m": 0.0, "in_budget": False, "not_evaluated_for_law": law}
        flag = first_lamina_flag(float(f0_hz), f1, tab, in_budget=in_budget)
        return {**flag, "lamina_law": law}
    return first_lamina_flag(float(f0_hz), f1, resolve_first_lamina_table(table), in_budget=in_budget)


def field_model_of(lin: _Linearisation, *, table: Any = None, in_budget: bool = False) -> dict[str, Any]:
    """The field-model flag of a profile (:func:`tss.l4_retrieval.field_model_error.field_model_flag`): the angle
    between the field and the vertical at the spacecraft, from the retrieval's own field, and the term there."""
    from tss.l4_retrieval.field_model_error import (
        field_model_flag,
        field_model_table_for_law,
        resolve_field_model_table,
    )

    # no table given: the one measured for the profile's lamina law (the default law's where the law has none)
    tab = field_model_table_for_law(lin.law) if table is None else resolve_field_model_table(table)
    if not lin.magnetoionic or lin.field is None:
        return field_model_flag(float("nan"), tab, in_budget=in_budget, magnetoionic=False)
    _, theta = lin.field(np.array([lin.h_s]))
    return field_model_flag(float(np.degrees(np.asarray(theta, dtype=float).ravel()[0])), tab, in_budget=in_budget)


def _residual_at(ionogram: Ionogram, freq_hz: np.ndarray) -> np.ndarray:
    """``Ionogram.residual_range_bias_m`` at the traced frequencies, m.

    The field has one value per column of the ionogram.  A traced frequency with no
    value of its own (none in that column) takes its neighbours' by interpolation.
    """
    f = np.asarray(ionogram.freq_hz, dtype=float)
    r = np.asarray(ionogram.residual_range_bias_m, dtype=float)
    if r.ndim == 2:
        r = np.max(np.abs(np.where(np.isfinite(r), r, 0.0)), axis=1)
    ok = np.isfinite(f) & np.isfinite(r)
    if not np.any(ok):
        return np.zeros(np.shape(freq_hz))
    order = np.argsort(f[ok])
    return np.interp(np.asarray(freq_hz, dtype=float), f[ok][order], r[ok][order])


def bias_budget_m(
    ionogram: Ionogram,
    profile: DensityProfile,
    platform: PlatformState | None = None,
    *,
    l4: Any = None,
    calibration: Any = None,
    bias_table: Any = None,
    k_f_hz_per_s: float | None = None,
    direction: int = 1,
    jacobian_method: str = "auto",
    first_lamina: bool = False,
    first_lamina_table: Any = None,
    field_model: bool = False,
    field_model_table: Any = None,
    lateral_offset: bool = False,
    lateral_tilt_deg: float | None = None,
) -> dict[str, np.ndarray]:
    """The systematic part of the height error, term by term: retrieved less true, metres (I4).

    One array per term of :data:`BIAS_TERMS`, each over the profile's points in its
    order, zero at the spacecraft point.  The terms are kept apart from the covariance
    because a bias added to a variance in quadrature understates it when small and
    swamps the random part when large.

    * ``leading_edge`` and ``dispersion_smear``: the median range residual of a clean
      sample (the calibration's ``bias_by_group["clean"]``; the tracker reads short)
      carried to heights by the same Jacobian as the range errors, and split by the
      bias table's ``leading_edge_fraction``.
    * ``mislabelling``: the difference of the residual of the low-confidence and blended
      groups from the clean one, for the samples in those groups;
      ``trace_quality``: the same for the spread, cusp, over-span and track-only groups.
    * ``lamina_law``: the bias table's magnitude at every sounding level.  It is unsigned (a
      magnitude for the quadrature sum, positive by convention): the lamina approximation's
      error is set by the first lamina and its sign by the curvature of the profile.
    * ``starting_value``: the height at the tracker's value less the mean height over the
      interval the true value lies in (:func:`_start_interval`).
    * ``uncorrected_doppler``: while ``Ionogram.residual_range_bias_m`` is ``None`` the
      full first-order bias ``v f / K_f`` of the vertical closing speed, given a
      sweep rate ``k_f_hz_per_s``; zero without one.  The refractive index at the spacecraft
      is taken as 1 (the default of :func:`tss.l1_propagation.doppler.apparent_range_bias_m`),
      which is the upper bound: the true bias is smaller by ``mu_sat``, which is below 1 near
      the plasma frequency at the spacecraft.  The closing speed is zero on a circular orbit,
      so a budget run on one is unaffected.  Once L3 fills that field
      (``ionogram_doppler``, WP5 Phase 5) the term is the residual stated there, which
      with a tilt bound is a magnitude and not a mean.
    * ``first_lamina``: with ``first_lamina=True``, the bias of a wide first lamina at the profile's
      ``f1 / f0`` (:mod:`tss.l4_retrieval.first_lamina`, table ``first_lamina_table``, default
      ``config/uncertainty/first_lamina.yaml``) at every point below the spacecraft, signed (positive: the
      levels are too high).  Zero with the switch off, and zero at ``f1 / f0`` of 1.1 or less.
    * ``field_model``: with ``field_model=True``, the height shift of a one-sigma error in the reference field
      (:mod:`tss.l4_retrieval.field_model_error`, table ``field_model_table``, default
      ``config/uncertainty/field_model.yaml``) at the angle between the field and the vertical at the spacecraft,
      at every point below the spacecraft.  Unsigned, like ``lamina_law``.  Zero with the switch off and for a
      field-free retrieval.
    * ``lateral_gradient``: with ``lateral_offset=True``, the first-order height error of a reflection point beside
      the spacecraft's vertical under isodensity surfaces tilted by ``lateral_tilt_deg`` (default 10 deg), the
      ordinary wave's offset at each point times the tangent of the tilt
      (:mod:`tss.l4_retrieval.lateral_offset`).  Unsigned.  Zero with the switch off.  Needs the platform.

    With no calibration the four range terms are zero (not evaluated); with no bias table
    the packaged one is used, else a leading-edge fraction of one half and no lamina law.
    """
    lin = _Linearisation(profile, ionogram, platform, l4)
    cal = resolve_calibration(calibration)
    table = resolve_bias_table(bias_table)
    n = lin.n
    s_mat = np.tril(np.ones((n, n)))
    jac_r = s_mat @ lamination_jacobian(lin.r, lin.f, lin.f0, lin.h_s, lin.field, wrt=("range",),
                                        method=lin.jacobian_method(jacobian_method), law=lin.law)["range"]

    def to_profile(range_bias: np.ndarray) -> np.ndarray:
        # a height is the spacecraft's less the depth, so a range that reads long lowers the levels
        return -lin.embed_vector(jac_r @ range_bias)

    zero = lin.embed_vector(np.zeros(n))
    out: dict[str, np.ndarray] = {k: zero.copy() for k in BIAS_TERMS}
    if cal is not None:
        quality, _ = _trace_class_inputs(ionogram, lin.mode_index)
        groups = [quality_group(q) for q in quality[lin.usable]]
        b_clean = float(cal.bias_by_group.get("clean", 0.0))
        b_group = np.array([cal.bias_by_group.get(g, b_clean) for g in groups])
        delta = b_group - b_clean
        mislabel = np.isin(groups, _MISLABEL_GROUPS)
        phi = float(table.leading_edge_fraction)
        out["leading_edge"] = to_profile(np.full(n, phi * b_clean))
        out["dispersion_smear"] = to_profile(np.full(n, (1.0 - phi) * b_clean))
        out["mislabelling"] = to_profile(np.where(mislabel, delta, 0.0))
        out["trace_quality"] = to_profile(np.where(mislabel, 0.0, delta))
    out["lamina_law"] = float(table.magnitude_for(lin.law)) * lin.embed_vector(np.ones(n))
    centre, half = _start_interval(lin, ionogram, lin.source)
    if half > 0.0:
        _, _, shift, _ = _f0_quadrature(lin, half, center_hz=centre)
        out["starting_value"] = -lin.embed_vector(shift)
    if ionogram.residual_range_bias_m is not None:
        # WP5 Phase 5: L3 states the bias it left, per sounding frequency, and that takes this term's place.
        out["uncorrected_doppler"] = to_profile(_residual_at(ionogram, lin.f))
    elif k_f_hz_per_s and platform is not None and platform.velocity_ned_mps is not None:
        from tss.l1_propagation.doppler import (
            apparent_range_bias_m,
            closing_velocity_mps,
            vertical_line_of_sight,
        )

        v = closing_velocity_mps(np.asarray(platform.velocity_ned_mps, dtype=float), vertical_line_of_sight())
        out["uncorrected_doppler"] = to_profile(np.asarray(
            apparent_range_bias_m(v, lin.f, float(k_f_hz_per_s), direction=int(direction)), dtype=float))
    if first_lamina:   # the table of the profile's law; a law with none has no term (first_lamina_of)
        term = float(first_lamina_of(profile, lin.f0, table=first_lamina_table, in_budget=True, law=lin.law)["term_m"])
        if np.isfinite(term) and term != 0.0:
            out["first_lamina"] = term * lin.embed_vector(np.ones(n))
    if field_model:
        term = float(field_model_of(lin, table=field_model_table, in_budget=True)["term_m"])
        if np.isfinite(term) and term != 0.0:
            out["field_model"] = term * lin.embed_vector(np.ones(n))
    if lateral_offset:
        from tss.l4_retrieval import lateral_offset as lat

        if platform is None:
            raise ValueError("the lateral-gradient term needs the platform, for the field at the spacecraft")
        off = lat.reflection_offset(profile, platform, geomagnetic_model=str(getattr(l4, "geomagnetic_model", "auto")))
        tilt = lat.DEFAULT_TILT_DEG if lateral_tilt_deg is None else float(lateral_tilt_deg)
        out["lateral_gradient"] = lat.gradient_bias_m(off["along_m"], tilt)
    return out


def with_uncertainty(
    profile: DensityProfile,
    ionogram: Ionogram,
    platform: PlatformState,
    *,
    l4: Any = None,
    range_scale: float = 1.0,
    f0_rule: str = "half_step",
    f0_sigma_hz: float | None = None,
    f0_sigma_frac: float | None = None,
    field_sigma_frac: float = 0.0,
    jacobian_method: str = "auto",
    calibration: Any = None,
    f0_method: str = "linear",
    f0_half_width_hz: float | None = None,
    bias: bool = False,
    bias_table: Any = None,
    k_f_hz_per_s: float | None = None,
    direction: int = 1,
    first_lamina: bool = False,      # off by default and kept off (Andrew, 2026-12-07): tss.l4_retrieval.first_lamina
    first_lamina_table: Any = None,
    field_model: bool = False,       # off by default (WP6 Phase 3): tss.l4_retrieval.field_model_error
    field_model_table: Any = None,
    lateral_offset: bool = False,    # off by default (WP6 Phase 4): tss.l4_retrieval.lateral_offset
    lateral_tilt_deg: float | None = None,
) -> DensityProfile:
    """The profile with ``alt_cov_m2``, ``alt_sigma_m`` and ``ne_sigma`` filled.

    ``calibration`` is a :class:`~tss.l4_retrieval.range_sigma.RangeCalibration`,
    a path to its table, ``"default"`` (``config/uncertainty/range_sigma.yaml``)
    or ``None`` (the tracker's own sigma, uncalibrated).

    ``bias=True`` also computes the bias budget (:func:`bias_budget_m`): the mean of each term in
    ``flags["bias_budget_m"]`` (I4), the terms by point in ``flags["bias_budget_levels_m"]``, the
    terms expected common to two passes of one ground track in ``flags["bias_common_mode"]`` (I5),
    and ``flags["alt_sigma_total_m"]`` (I2b), the random sigma and the terms added in quadrature, term
    by term, which is what SCI-18 scores.  ``alt_sigma_m`` stays the random part.

    ``flags["first_lamina"]`` is always written (:func:`first_lamina_of`): ``f1 / f0``, whether it is wide
    (1.2 or more), and the term of a wide first lamina, so that a user can discount the profile.  The
    term enters ``bias_budget_m`` and ``alt_sigma_total_m`` only with ``first_lamina=True`` (the campaign's
    ``uncertainty.first_lamina``), off by default.  The profile is never corrected.

    ``flags["field_model"]`` is always written (:func:`field_model_of`): the angle between the field and the vertical
    at the spacecraft and the term of a one-sigma error in the reference field there.  The term enters
    ``bias_budget_m`` and ``alt_sigma_total_m`` only with ``field_model=True`` (the campaign's
    ``uncertainty.field_model``), off by default.

    ``flags["reflection_offset_m"]`` (:func:`tss.l4_retrieval.lateral_offset.reflection_offset_flag`) is written only
    with ``lateral_offset=True`` (the campaign's ``uncertainty.lateral_offset``), off by default: the north and east
    offset of each level's ordinary reflection point from the point beneath the spacecraft (Budden 1961, section
    13.13).  With ``bias=True`` the first-order height error of a tilted layer, the offset times the tangent of
    ``lateral_tilt_deg`` (default 10 deg), joins ``bias_budget_m`` and ``alt_sigma_total_m`` as the unsigned term
    ``lateral_gradient``.  The profile is never corrected: whether to apply the offset is open (WP6 gate G3).

    ``f0_method`` is ``"linear"`` (the derivative and the sigma of ``f0_rule``),
    ``"normal_quadrature"`` (a normal of that sigma, truncated at the first
    sounding, by quadrature) or ``"uniform_quadrature"``: the starting value uniform over plus or minus
    ``f0_half_width_hz`` (default half the local step) about the tracker's value,
    clipped below the first sounding, propagated by quadrature rather than by the
    derivative, which the bounded interval makes unreliable.  Then
    ``flags["uncertainty"]["f0_mean_shift_m"]`` is the shift of the mean height
    from the height at the tracker's value, a bias for Phase 1b's table.

    Composed after any lamination tier, so the budget is the same whichever
    inversion produced the profile; ``l4`` is the tier (for its field and mode).
    The input is not modified.  A profile with ``no_trace`` set is returned
    as it is: no sigma and no covariance.

    ``ne_sigma`` is ``|dNe/dh| alt_sigma_m`` at every point but the spacecraft's,
    where the height is exact and the density error is the starting value's,
    ``2 Ne sigma_f0 / f0``.  ``flags["uncertainty"]`` records the model and its
    settings, ``flags["geometry"]`` the tags route two pairs passes by (I8).
    """
    if (profile.flags or {}).get("no_trace"):
        return profile
    terms, sigma0, lin, extras = _terms(
        profile, ionogram, platform, l4, range_scale=range_scale, f0_rule=f0_rule,
        f0_sigma_hz=f0_sigma_hz, f0_sigma_frac=f0_sigma_frac, field_sigma_frac=field_sigma_frac,
        jacobian_method=jacobian_method, calibration=calibration,
        f0_method=f0_method, f0_half_width_hz=f0_half_width_hz,
    )
    cal = resolve_calibration(calibration)
    cov = terms["range"] + terms["f0"] + terms["field"]
    cov = 0.5 * (cov + cov.T)
    alt_sigma = np.sqrt(np.clip(np.diag(cov), 0.0, None))
    alt = np.asarray(profile.alt_m, dtype=float)
    ne = np.asarray(profile.ne, dtype=float)
    ne_sigma = density_sigma_m3(alt, ne, alt_sigma)
    if lin.include_spacecraft_point:
        top = int(np.flatnonzero(lin.order == 0)[0])
        ne_sigma[top] = 2.0 * ne[top] * sigma0 / lin.f0 if lin.f0 > 0.0 else 0.0
    flags = dict(profile.flags or {})
    method = lin.jacobian_method(jacobian_method) if jacobian_method != "auto" else ("fd" if lin.magnetoionic else "exact")
    flags["uncertainty"] = {
        "model": "first-order propagation of the tracker's range sigma and the starting value",
        "random_only": True,
        "sounding_frequencies": "exact",
        "range_scale": float(range_scale),
        "range_calibration": dict(cal.provenance) if cal is not None else None,
        "range_rho": float(cal.rho) if cal is not None else 0.0,
        "f0_rule": f0_rule,
        "f0_sigma_hz": sigma0,
        "starting_value": lin.source,
        "field_sigma_frac": float(field_sigma_frac),
        "jacobian": method,
        "lamina_law": lin.law,
        "monotonic": bool(np.all(lin.t > 0.0)),
        "ne_sigma": "abs(dNe/dh) alt_sigma_m; at the spacecraft point 2 Ne sigma_f0 / f0",
        # the sigma of each term, in the profile's order, so that the budget can be
        # split without forming the Jacobian again
        "sigma_terms_m": {k: np.sqrt(np.clip(np.diag(v), 0.0, None)).tolist() for k, v in terms.items()},
        **extras,
    }
    flags["geometry"] = {
        "epoch": platform.epoch,
        "lat_deg": float(platform.lat_deg),
        "lon_deg": float(platform.lon_deg),
        "spacecraft_alt_m": float(platform.alt_m),
        "height_reference": "the sphere L0's alt_m is measured from",
    }
    flag0 = first_lamina_of(profile, lin.f0, table=first_lamina_table, in_budget=False, law=lin.law)
    flags["first_lamina"] = first_lamina_of(profile, lin.f0, table=first_lamina_table,
                                            in_budget=bool(first_lamina and bias and "not_evaluated_for_law" not in flag0),
                                            law=lin.law)
    # Merged into the inversion's own record (model, gyrofrequency, field angle from the vertical), not written
    # over it, so a profile with uncertainty on still says which field was used (code review B-M03).
    prior_record = flags.get("field_model")
    flags["field_model"] = {
        **(prior_record if isinstance(prior_record, dict) else {}),
        **field_model_of(lin, table=field_model_table, in_budget=bool(field_model and bias)),
    }
    if lateral_offset:
        from tss.l4_retrieval.lateral_offset import DEFAULT_TILT_DEG, reflection_offset_flag

        flags["reflection_offset_m"] = reflection_offset_flag(
            profile, platform, tilt_deg=DEFAULT_TILT_DEG if lateral_tilt_deg is None else float(lateral_tilt_deg),
            in_budget=bool(bias), geomagnetic_model=str(getattr(l4, "geomagnetic_model", "auto")))
    if bias:
        terms_b = bias_budget_m(ionogram, profile, platform, l4=l4, calibration=cal, bias_table=bias_table,
                                k_f_hz_per_s=k_f_hz_per_s, direction=direction, jacobian_method=jacobian_method,
                                first_lamina=first_lamina, first_lamina_table=first_lamina_table,
                                field_model=field_model, field_model_table=field_model_table,
                                lateral_offset=lateral_offset, lateral_tilt_deg=lateral_tilt_deg)
        flags["bias_budget_m"] = {k: float(np.mean(v)) for k, v in terms_b.items()}
        flags["bias_budget_levels_m"] = {k: v.tolist() for k, v in terms_b.items()}
        flags["bias_common_mode"] = list(BIAS_COMMON_MODE)
        flags["alt_sigma_total_m"] = np.sqrt(alt_sigma**2 + sum(v**2 for v in terms_b.values())).tolist()
        if cal is None:
            flags["uncertainty"]["range_bias"] = "not evaluated (no range calibration)"
    return replace(profile, ne_sigma=ne_sigma, alt_sigma_m=alt_sigma, alt_cov_m2=cov, flags=flags)


def budget_table(config: Any, **kwargs: Any) -> Any:
    """The two budget tables of one configuration for WP7, as a :class:`pandas.DataFrame`.

    A thin entry point to :func:`tss.l4_retrieval.budget_tables.budget_table`, which reads the pinned
    ``data/reference/wp6_budget`` (study ``wp6_budget``) and refuses a configuration it has not tabulated.
    """
    from tss.l4_retrieval.budget_tables import budget_table as _budget_table

    return _budget_table(config, **kwargs)
