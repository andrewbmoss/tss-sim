"""Layer: L1
WP: WP4
Claims: C1, C2
Status: implemented
Requirements: SCI-05, SCI-07

The stratified group-path model: the virtual range a laminated profile
returns, field-free and with the magnetoionic ordinary-wave group index
(Budden 1961, section 12.13), and the forward substitution that inverts it
for the lamina thicknesses; and the field model along the vertical below a
spacecraft.  The theory is set out in :mod:`tss.l4_retrieval.lamination`.

These are propagation physics, used by L4 (the retrieval tiers, which add
the policy: the starting value, the monotonicity record, the flags) and by
L3 (the trace tracker, which labels O and X by the self-consistency of an
inversion, and the field model it uses).  They lived in
:mod:`tss.l4_retrieval.lamination` until 2026-11-08, which made the two
L3 uses imports from L3 into L4 (code review F4); that module re-exports
them.
"""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

import numpy as np

__all__ = [
    "FieldModel",
    "constant_field",
    "perturbed_field",
    "geomagnetic_field_model",
    "lamination_matrix",
    "lamina_thicknesses_m",
    "virtual_range_from_laminae_m",
    "magnetoionic_lamination_row",
    "lamina_thicknesses_magnetoionic_m",
    "virtual_range_from_laminae_magnetoionic_m",
    "lamination_jacobian",
    "LAMINA_LAWS",
    "magnetoionic_log_rows",
    "lamina_thicknesses_magnetoionic_law_m",
    "virtual_range_from_laminae_law_m",
]

#: Gyrofrequency in Hz and the angle between the field and the vertical in
#: radians, as functions of altitude in metres.
FieldModel = Callable[[np.ndarray], tuple[np.ndarray, np.ndarray]]

_GL_CACHE: dict[int, tuple[np.ndarray, np.ndarray]] = {}


def _gauss_legendre(n: int) -> tuple[np.ndarray, np.ndarray]:
    if n not in _GL_CACHE:
        _GL_CACHE[n] = np.polynomial.legendre.leggauss(n)
    return _GL_CACHE[n]


def constant_field(f_h_hz: float, theta_rad: float) -> FieldModel:
    """A field model with the same gyrofrequency and angle at every height."""

    def model(alt_m: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
        alt = np.asarray(alt_m, dtype=float)
        return np.full(alt.shape, float(f_h_hz)), np.full(alt.shape, float(theta_rad))

    return model


def perturbed_field(
    field: FieldModel,
    *,
    magnitude_frac: float = 0.0,
    direction_deg: float = 0.0,
    azimuth_deg: float = 0.0,
) -> FieldModel:
    """The field a retrieval uses when its field model is wrong by a stated amount (WP6 P3).

    The gyrofrequency is scaled by ``1 + magnitude_frac`` (the gyrofrequency is proportional to
    the field's magnitude).  The direction is tilted by ``direction_deg`` about a horizontal axis
    whose orientation ``azimuth_deg`` gives, measured in the plane of the field and the vertical:
    at 0 the tilt is toward the vertical, so the angle between the field and the vertical falls by
    ``direction_deg``; at 180 it is away from it; at 90 the tilt is across that plane and changes
    the angle at second order only.  So ``cos theta' = cos theta cos d + sin theta sin d cos a``,
    and the angle is folded back into ``[0, pi/2]`` (the angle to the vertical, either way up).
    For a vertical sounding the inclination error is a tilt at azimuth 0 or 180 and the
    declination error is one at 90.

    With no perturbation the input model itself is returned, so a retrieval given it is the
    unperturbed retrieval exactly.
    """
    m, d, a = float(magnitude_frac), np.radians(float(direction_deg)), np.radians(float(azimuth_deg))
    if m == 0.0 and d == 0.0:
        return field

    def model(alt_m: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
        f_h, theta = field(alt_m)
        theta = np.asarray(theta, dtype=float)
        cos_t = np.cos(theta) * np.cos(d) + np.sin(theta) * np.sin(d) * np.cos(a)
        return np.asarray(f_h, dtype=float) * (1.0 + m), np.arccos(np.clip(np.abs(cos_t), 0.0, 1.0))

    return model


def geomagnetic_field_model(
    lat_deg: float,
    lon_deg: float,
    epoch: str,
    alt_max_m: float,
    *,
    prefer: str = "auto",
    alt_step_m: float = 1.0e4,
) -> tuple[FieldModel, dict[str, Any]]:
    """Field model along the vertical below a spacecraft, with its provenance.

    Evaluates :func:`tss.l0_ionosphere.geomag.field_ned_t` on a grid from 80 km
    to ``alt_max_m`` and interpolates the gyrofrequency and the cosine of the
    angle between the field and the vertical.  ``prefer`` is passed through:
    ``"auto"`` tries IGRF and falls back to the centred dipole, and the
    provenance says which answered.
    """
    from tss.constants import gyrofrequency
    from tss.l0_ionosphere import geomag

    top = max(float(alt_max_m), 9.0e4)
    grid = np.arange(8.0e4, top + float(alt_step_m), float(alt_step_m))
    b, provenance = geomag.field_ned_t(lat_deg, lon_deg, grid, epoch, prefer=prefer)
    magnitude = np.sqrt(np.sum(b**2, axis=0))
    f_h_grid = gyrofrequency(magnitude)
    cos_grid = np.abs(b[2]) / magnitude

    def model(alt_m: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
        alt = np.asarray(alt_m, dtype=float)
        f_h = np.interp(alt, grid, f_h_grid)
        theta = np.arccos(np.clip(np.interp(alt, grid, cos_grid), 0.0, 1.0))
        return f_h, theta

    return model, dict(provenance)


def magnetoionic_lamination_row(
    f_k_hz: float,
    lower_hz: np.ndarray,
    upper_hz: np.ndarray,
    f_h_hz: np.ndarray,
    theta_rad: np.ndarray,
    *,
    n_nodes: int = 24,
    n_nodes_reflection: int = 64,
) -> np.ndarray:
    """Group-path coefficients of the laminae a sounding at ``f_k_hz`` crosses.

    ``lower_hz`` and ``upper_hz`` are the plasma frequencies at the top and the
    bottom of each lamina, with the last ``upper_hz`` equal to ``f_k_hz``, the
    reflection level.  ``f_h_hz`` and ``theta_rad`` are the gyrofrequency and
    the angle between the field and the vertical in each lamina.  Returns one
    coefficient per lamina, dimensionless: the group path a lamina of unit
    thickness contributes.

    The last lamina holds the reflection level, where the integrand has its
    structure, and gets ``n_nodes_reflection`` quadrature nodes.  The others
    get ``n_nodes``.
    """
    from tss.l1_propagation.magnetoionic import group_index

    f_k = float(f_k_hz)
    lower = np.asarray(lower_hz, dtype=float)
    upper = np.asarray(upper_hz, dtype=float)
    f_h = np.asarray(f_h_hz, dtype=float)
    theta = np.asarray(theta_rad, dtype=float)
    out = np.empty(lower.size, dtype=float)

    def integrate(sel: slice, n: int) -> None:
        lo, hi = lower[sel], upper[sel]
        if lo.size == 0:
            return
        phi_lo = np.arcsin(np.clip(lo / f_k, -1.0, 1.0))
        phi_hi = np.arcsin(np.clip(hi / f_k, -1.0, 1.0))
        nodes, weights = _gauss_legendre(n)
        half = 0.5 * (phi_hi - phi_lo)[:, None]
        phi = 0.5 * (phi_hi + phi_lo)[:, None] + half * nodes[None, :]
        x = np.sin(phi) ** 2
        mu_g = group_index(x, (f_h[sel] / f_k)[:, None], theta[sel][:, None], "O")
        integrand = mu_g * f_k * np.cos(phi)
        out[sel] = np.sum(integrand * weights[None, :], axis=1) * half[:, 0] / (hi - lo)

    integrate(slice(0, lower.size - 1), int(n_nodes))
    integrate(slice(lower.size - 1, lower.size), int(n_nodes_reflection))
    return out


def _checked_grid(freq_hz: np.ndarray, f_start_hz: float) -> tuple[np.ndarray, np.ndarray]:
    f = np.asarray(freq_hz, dtype=float)
    f0 = float(f_start_hz)
    if f.ndim != 1 or f.size == 0:
        raise ValueError(f"freq_hz must be a non-empty 1-D array; got shape {f.shape}")
    if not np.all(np.diff(f) > 0.0):
        raise ValueError("freq_hz must be strictly increasing")
    if f[0] <= f0:
        raise ValueError(
            f"lowest sounding frequency {f[0]:.6g} Hz is at or below the plasma "
            f"frequency at the spacecraft {f0:.6g} Hz; that wave is evanescent and "
            "cannot have produced an echo"
        )
    return f, np.concatenate(([f0], f))


#: The field of a lamina is taken at its mid height, which depends on its thickness, which
#: depends on the field.  The pair is iterated until the thickness moves by less than this
#: fraction of itself (or 1 m), so the stored field is the one that fixed the thickness.
_FIELD_TOLERANCE = 1.0e-12
_FIELD_ITERATIONS = 20


def lamina_thicknesses_magnetoionic_m(
    virtual_range_m: np.ndarray,
    freq_hz: np.ndarray,
    f_start_hz: float,
    h_sat_m: float,
    field: FieldModel,
) -> np.ndarray:
    """Lamina thicknesses from an ordinary-mode trace, with the field, metres.

    Forward substitution as in :func:`lamina_thicknesses_m`, with the
    coefficients of :func:`magnetoionic_lamination_row`.  The field of each
    lamina is taken at its mid height.  For the lamina being solved that height
    is not yet known, so its coefficient is formed with the field at its top
    and the pair (thickness, field at the mid height) is iterated to a relative
    tolerance of ``1e-12`` (about three passes), so the stored field is the one
    that fixed the thickness.  Earlier versions stopped after one correction.

    No clamping, for the reason given in :func:`lamina_thicknesses_m`.
    """
    r = np.asarray(virtual_range_m, dtype=float)
    f, edges = _checked_grid(freq_hz, f_start_hz)
    n = f.size
    if r.shape != (n,):
        raise ValueError(f"virtual_range_m must have {n} entries; got {r.shape}")
    lower, upper = edges[:-1], edges[1:]
    h_s = float(h_sat_m)

    t = np.zeros(n, dtype=float)
    f_h = np.zeros(n, dtype=float)
    theta = np.zeros(n, dtype=float)
    top = h_s
    for k in range(n):
        f_h[k], theta[k] = (float(np.ravel(v)[0]) for v in field(np.array([top])))
        for _iteration in range(_FIELD_ITERATIONS):
            row = magnetoionic_lamination_row(
                f[k], lower[: k + 1], upper[: k + 1], f_h[: k + 1], theta[: k + 1]
            )
            diagonal = float(row[k])
            if not np.isfinite(diagonal) or diagonal <= 0.0:
                raise ValueError(
                    f"lamina {k} has a non-positive or undefined diagonal coefficient "
                    f"{diagonal!r}; the frequency grid or the field model is degenerate"
                )
            accumulated = float(row[:k] @ t[:k]) if k else 0.0
            t_new = (float(r[k]) - accumulated) / diagonal
            moved = abs(t_new - t[k])
            t[k] = t_new
            f_h[k], theta[k] = (
                float(np.ravel(v)[0]) for v in field(np.array([top - 0.5 * t[k]]))
            )
            if moved <= _FIELD_TOLERANCE * max(abs(t_new), 1.0):
                break
        top -= t[k]
    return t


def virtual_range_from_laminae_magnetoionic_m(
    thickness_m: np.ndarray,
    freq_hz: np.ndarray,
    f_start_hz: float,
    h_sat_m: float,
    field: FieldModel,
) -> np.ndarray:
    """Forward operator of the magnetoionic lamination.

    The group range each sounding frequency would show for a profile made of
    these laminae, with the field of each lamina taken at its mid height.  A
    round trip through this and :func:`lamina_thicknesses_magnetoionic_m`
    returns the thicknesses to the tolerance of the field iteration.
    """
    t = np.asarray(thickness_m, dtype=float)
    f, edges = _checked_grid(freq_hz, f_start_hz)
    if t.shape != (f.size,):
        raise ValueError(f"thickness_m must have {f.size} entries; got {t.shape}")
    lower, upper = edges[:-1], edges[1:]
    mid = float(h_sat_m) - (np.cumsum(t) - 0.5 * t)
    f_h, theta = field(mid)
    out = np.empty(f.size, dtype=float)
    for k in range(f.size):
        row = magnetoionic_lamination_row(
            f[k], lower[: k + 1], upper[: k + 1], f_h[: k + 1], theta[: k + 1]
        )
        out[k] = float(row @ t[: k + 1])
    return out


def lamination_matrix(freq_hz: np.ndarray, f_start_hz: float) -> np.ndarray:
    """Lower-triangular group-path coefficients ``G[k, j]``, dimensionless.

    ``G[k, j]`` is the group path a unit-thickness lamina ``j`` contributes to
    the sounding at ``f_k``, for ``j <= k``:

        ``G[k, j] = f_k (asin(f_j / f_k) - asin(f_{j-1} / f_k)) / (f_j - f_{j-1})``

    with ``f_0 = f_start_hz`` the plasma frequency at the spacecraft.  Entries
    with ``j > k`` are zero: a lamina deeper than the reflection level does not
    contribute, because the wave never reaches it.

    ``freq_hz`` must be strictly increasing and every entry must exceed
    ``f_start_hz``.  A frequency at or below the local plasma frequency at the
    spacecraft is evanescent and cannot have produced an echo, so its presence
    means the trace or the starting value is wrong, and this raises rather than
    quietly producing a coefficient from a complex arcsine.
    """
    f = np.asarray(freq_hz, dtype=float)
    f0 = float(f_start_hz)
    if f.ndim != 1 or f.size == 0:
        raise ValueError(f"freq_hz must be a non-empty 1-D array; got shape {f.shape}")
    if not np.all(np.diff(f) > 0.0):
        raise ValueError("freq_hz must be strictly increasing")
    if f[0] <= f0:
        raise ValueError(
            f"lowest sounding frequency {f[0]:.6g} Hz is at or below the plasma "
            f"frequency at the spacecraft {f0:.6g} Hz; that wave is evanescent and "
            "cannot have produced an echo"
        )

    edges = np.concatenate(([f0], f))          # f_0 .. f_n
    lower = edges[:-1]                         # f_{j-1}, j = 1..n
    upper = edges[1:]                          # f_j
    width = upper - lower
    if np.any(width <= 0.0):
        raise ValueError("lamina boundaries must be strictly increasing in frequency")

    # ratios[k, j] = f_j / f_k, clipped at 1 for the j == k diagonal where the
    # ratio is exactly 1 and floating point can land a few ulp above it.
    with np.errstate(invalid="ignore"):
        upper_ratio = np.clip(upper[None, :] / f[:, None], -1.0, 1.0)
        lower_ratio = np.clip(lower[None, :] / f[:, None], -1.0, 1.0)

    g = f[:, None] * (np.arcsin(upper_ratio) - np.arcsin(lower_ratio)) / width[None, :]
    return np.tril(g)


def virtual_range_from_laminae_m(
    thickness_m: np.ndarray,
    freq_hz: np.ndarray,
    f_start_hz: float,
) -> np.ndarray:
    """Forward operator: group range from a set of lamina thicknesses.

    ``R' = G t``.  This is the exact forward model of the lamination inversion,
    so a round trip through it and :func:`lamina_thicknesses_m` is exact to
    machine precision, and that round trip is what the unit test checks.  It is
    not the exact forward model of the ionosphere, which is a different claim
    and is what the comparison against a closed-form profile tests instead.
    """
    t = np.asarray(thickness_m, dtype=float)
    g = lamination_matrix(freq_hz, f_start_hz)
    if t.shape != (g.shape[0],):
        raise ValueError(f"thickness_m must have {g.shape[0]} entries; got {t.shape}")
    return g @ t


def lamina_thicknesses_m(
    virtual_range_m: np.ndarray,
    freq_hz: np.ndarray,
    f_start_hz: float,
) -> np.ndarray:
    """Solve the lower-triangular system for the lamina thicknesses, metres.

    Forward substitution, one lamina at a time.  No clamping: a non-positive
    thickness means the measured trace is not consistent with a monotonic
    profile, and that is information the caller needs rather than something to
    be tidied away.  :class:`LaminationRetrieval` counts them and flags the
    result.
    """
    r = np.asarray(virtual_range_m, dtype=float)
    g = lamination_matrix(freq_hz, f_start_hz)
    n = g.shape[0]
    if r.shape != (n,):
        raise ValueError(f"virtual_range_m must have {n} entries; got {r.shape}")

    t = np.zeros(n, dtype=float)
    for k in range(n):
        accumulated = float(g[k, :k] @ t[:k]) if k else 0.0
        diagonal = float(g[k, k])
        if diagonal <= 0.0:
            raise ValueError(
                f"lamina {k} has a non-positive diagonal coefficient {diagonal:.6g}; "
                "the frequency grid is degenerate"
            )
        t[k] = (float(r[k]) - accumulated) / diagonal
    return t


def _frozen_matrix(
    f: np.ndarray, edges: np.ndarray, f_h: np.ndarray, theta: np.ndarray
) -> np.ndarray:
    """The magnetoionic lamination matrix with the field of each lamina held fixed."""
    n = f.size
    lower, upper = edges[:-1], edges[1:]
    g = np.zeros((n, n), dtype=float)
    for k in range(n):
        g[k, : k + 1] = magnetoionic_lamination_row(
            f[k], lower[: k + 1], upper[: k + 1], f_h[: k + 1], theta[: k + 1]
        )
    return g


def lamination_jacobian(
    virtual_range_m: np.ndarray,
    freq_hz: np.ndarray,
    f_start_hz: float,
    h_sat_m: float | None = None,
    field: FieldModel | None = None,
    *,
    wrt: tuple[str, ...] = ("range", "f0"),
    method: str = "auto",
    range_step_m: float = 50.0,
    f0_rel_step: float = 1.0e-6,
    field_rel_step: float = 1.0e-3,
    law: str = "linear_f",
) -> dict[str, np.ndarray]:
    """Jacobian of the lamina thicknesses, for propagating errors (WP6 Phase 1a).

    Returns, for each name in ``wrt``, the derivative of the lamina thicknesses
    ``t`` (metres) with respect to

    ``"range"``
        the measured virtual ranges, an ``n x n`` lower-triangular array
        ``dt_k / dR'_j`` in metres per metre;
    ``"f0"``
        the plasma frequency at the spacecraft, an ``(n,)`` array in metres per
        hertz.  It moves the upper edge of the first lamina, and with it every
        thickness below;
    ``"field"``
        a relative error of the gyrofrequency, ``f_H -> f_H (1 + e)`` along the
        whole vertical, an ``(n,)`` array in metres per unit ``e``.  It is zero
        for the field-free inversion.  The angle of the field is not perturbed.

    The sounding frequencies are taken as exact: they are the lamina boundaries
    and the density at each reflection is exact given the frequency, so they
    carry no error term (``docs/error-budget.md``).

    ``method``:

    ``"exact"`` (and ``"auto"`` without a ``field``)
        The field-free system ``G t = R'`` is linear, so ``dt/dR' = G^-1`` and
        ``dt/df_0 = -G^-1 (dG[:, 0]/df_0) t_0``, in closed form.
    ``"fd"`` (and ``"auto"`` with a ``field``)
        Central differences through :func:`lamina_thicknesses_magnetoionic_m`.
        The true derivative of the solve, including the dependence of the field
        on the heights, at the cost of ``2 n`` solves for the range block.
    ``"frozen"``
        The magnetoionic matrix at the converged field of each lamina, inverted:
        the same derivative with the dependence of the field on the heights
        left out, which is of second order (the field varies about one per cent
        in 20 km).  A direct linear solve, much cheaper than ``"fd"``.

    ``law`` is the lamina law of the inversion (:data:`LAMINA_LAWS`).  For ``"log"`` and ``"jackson"`` the
    derivative is by central differences through :func:`lamina_thicknesses_magnetoionic_law_m` (``"auto"`` and
    ``"fd"`` only; the other methods are written for the default law), with a field model.

    Raises ``ValueError`` where the solve does (a frequency at or below the
    starting plasma frequency), and for a method that needs a field model that
    was not given.
    """
    if law not in LAMINA_LAWS:
        raise ValueError(f"unknown lamina law {law!r}, expected one of {LAMINA_LAWS}")
    if law != "linear_f":
        if field is None or h_sat_m is None:
            raise ValueError(f"the {law!r} lamina law is magnetoionic: a field model and h_sat_m are required")
        if method not in ("auto", "fd"):
            raise ValueError(f"method {method!r} is written for the default lamina law; use 'auto' or 'fd' with {law!r}")
        method = "fd"
    known = {"range", "f0", "field"}
    wrt = tuple(wrt)
    if not wrt or not set(wrt) <= known:
        raise ValueError(f"wrt must be a non-empty subset of {sorted(known)}; got {wrt!r}")
    if method not in ("auto", "exact", "fd", "frozen"):
        raise ValueError(f"unknown method {method!r}, expected auto, exact, fd or frozen")
    r = np.asarray(virtual_range_m, dtype=float)
    f, edges = _checked_grid(freq_hz, f_start_hz)
    f0 = float(f_start_hz)
    n = f.size
    if r.shape != (n,):
        raise ValueError(f"virtual_range_m must have {n} entries; got {r.shape}")
    if field is None:
        if method in ("fd", "frozen"):
            raise ValueError(f"method {method!r} requires a field model and h_sat_m")
        method = "exact"
    else:
        if h_sat_m is None:
            raise ValueError("a magnetoionic Jacobian requires h_sat_m")
        if method == "exact":
            raise ValueError("method 'exact' is the field-free form; it requires field=None")
        if method == "auto":
            method = "fd"
    out: dict[str, np.ndarray] = {}

    if method == "exact":
        g = lamination_matrix(f, f0)
        g_inv = np.linalg.solve(g, np.eye(n))
        if "range" in wrt:
            out["range"] = np.tril(g_inv)
        if "f0" in wrt:
            t = lamina_thicknesses_m(r, f, f0)
            w = f[0] - f0
            ratio = np.clip(f0 / f, -1.0, 1.0)
            with np.errstate(divide="ignore"):
                dg0 = -1.0 / (w * np.sqrt(1.0 - ratio**2)) + g[:, 0] / w
            # f_k = f_1 at k = 0 puts f0 / f_1 < 1, so the root is finite; guard anyway
            dg0 = np.where(np.isfinite(dg0), dg0, 0.0)
            out["f0"] = -g_inv @ (dg0 * t[0])
        if "field" in wrt:
            out["field"] = np.zeros(n, dtype=float)
        return out

    h_s = float(h_sat_m)  # type: ignore[arg-type]
    assert field is not None

    def solve(rr: np.ndarray, f0v: float = f0, fld: FieldModel = field) -> np.ndarray:
        if law != "linear_f":
            return lamina_thicknesses_magnetoionic_law_m(rr, f, f0v, h_s, fld, law)[0]
        return lamina_thicknesses_magnetoionic_m(rr, f, f0v, h_s, fld)

    def scaled(scale: float) -> FieldModel:
        def model(alt_m: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
            f_h, theta = field(alt_m)
            return np.asarray(f_h, dtype=float) * scale, theta

        return model

    if method == "fd":
        if "range" in wrt:
            jac = np.zeros((n, n), dtype=float)
            for j in range(n):
                rp, rm = r.copy(), r.copy()
                rp[j] += range_step_m
                rm[j] -= range_step_m
                jac[:, j] = (solve(rp) - solve(rm)) / (2.0 * range_step_m)
            out["range"] = jac
        if "f0" in wrt:
            step = min(f0 * f0_rel_step, 0.25 * (f[0] - f0))
            out["f0"] = (solve(r, f0 + step) - solve(r, f0 - step)) / (2.0 * step)
        if "field" in wrt:
            e = float(field_rel_step)
            out["field"] = (solve(r, fld=scaled(1.0 + e)) - solve(r, fld=scaled(1.0 - e))) / (2.0 * e)
        return out

    # "frozen": the matrix at the converged field, inverted
    t0 = solve(r)
    mid = h_s - (np.cumsum(t0) - 0.5 * t0)
    f_h, theta = (np.asarray(v, dtype=float) for v in field(mid))
    g = _frozen_matrix(f, edges, f_h, theta)
    g_inv = np.linalg.solve(g, np.eye(n))
    if "range" in wrt:
        out["range"] = np.tril(g_inv)
    if "f0" in wrt:
        step = min(f0 * f0_rel_step, 0.25 * (f[0] - f0))
        cols = []
        for sign in (+1.0, -1.0):
            e2 = edges.copy()
            e2[0] = f0 + sign * step
            cols.append(_frozen_matrix(f, e2, f_h, theta)[:, 0])
        out["f0"] = -g_inv @ ((cols[0] - cols[1]) / (2.0 * step) * t0[0])
    if "field" in wrt:
        e = float(field_rel_step)
        gp = _frozen_matrix(f, edges, f_h * (1.0 + e), theta)
        gm = _frozen_matrix(f, edges, f_h * (1.0 - e), theta)
        out["field"] = -g_inv @ (((gp - gm) / (2.0 * e)) @ t0)
    return out


# -- Jackson's lamina laws (optional; the default stays plasma frequency linear in height) ------------

#: ``"linear_f"``: the plasma frequency linear in height inside a lamina (the default and the
#: law of everything above).  ``"log"``: height linear in ``ln f_N`` in every lamina, which is
#: an exponential density.  ``"jackson"``: Jackson's law (J. E. Jackson, NASA GSFC X-615-67-452,
#: 1967, Section III and Appendix D): ``"log"`` in the first lamina, then height parabolic in
#: ``ln f_N`` with continuous slope at each boundary.
LAMINA_LAWS: tuple[str, ...] = ("linear_f", "log", "jackson")


def magnetoionic_log_rows(
    f_k_hz: float,
    lower_hz: np.ndarray,
    upper_hz: np.ndarray,
    f_h_hz: np.ndarray,
    theta_rad: np.ndarray,
    *,
    n_nodes: int = 24,
    n_nodes_reflection: int = 64,
) -> tuple[np.ndarray, np.ndarray]:
    """Group-path coefficients of the laminae for the log and Jackson laws, ``(I1, I2)``.

    Inside lamina ``j`` the height below its top is ``s = a_j L + b_j L^2`` with
    ``L = ln(f_N / f_{j-1})``, so ``dh = (a_j + 2 b_j L) d f_N / f_N`` and the ordinary-wave group
    path a sounding at ``f_k`` gets from the lamina is ``a_j I1 + b_j I2`` with

        ``I1 = integral of mu' d f_N / f_N``,  ``I2 = integral of 2 L mu' d f_N / f_N``

    over the lamina.  The substitution ``f_N = f_k sin(phi)`` removes the singularity at the
    reflection level exactly as in :func:`magnetoionic_lamination_row` (``mu' cos(phi)`` is
    finite), and the integrals are Gauss-Legendre in ``phi``.  Arguments as in that function.
    """
    from tss.l1_propagation.magnetoionic import group_index

    f_k = float(f_k_hz)
    lower = np.asarray(lower_hz, dtype=float)
    upper = np.asarray(upper_hz, dtype=float)
    f_h = np.asarray(f_h_hz, dtype=float)
    theta = np.asarray(theta_rad, dtype=float)
    i1 = np.empty(lower.size, dtype=float)
    i2 = np.empty(lower.size, dtype=float)

    def integrate(sel: slice, n: int) -> None:
        lo, hi = lower[sel], upper[sel]
        if lo.size == 0:
            return
        phi_lo = np.arcsin(np.clip(lo / f_k, -1.0, 1.0))
        phi_hi = np.arcsin(np.clip(hi / f_k, -1.0, 1.0))
        nodes, weights = _gauss_legendre(n)
        half = 0.5 * (phi_hi - phi_lo)[:, None]
        phi = 0.5 * (phi_hi + phi_lo)[:, None] + half * nodes[None, :]
        mu_g = group_index(np.sin(phi) ** 2, (f_h[sel] / f_k)[:, None], theta[sel][:, None], "O")
        base = mu_g * np.cos(phi) / np.sin(phi)
        big_l = np.log(f_k * np.sin(phi) / lo[:, None])
        i1[sel] = np.sum(base * weights[None, :], axis=1) * half[:, 0]
        i2[sel] = np.sum(2.0 * big_l * base * weights[None, :], axis=1) * half[:, 0]

    integrate(slice(0, lower.size - 1), int(n_nodes))
    integrate(slice(lower.size - 1, lower.size), int(n_nodes_reflection))
    return i1, i2


def lamina_thicknesses_magnetoionic_law_m(
    virtual_range_m: np.ndarray,
    freq_hz: np.ndarray,
    f_start_hz: float,
    h_sat_m: float,
    field: FieldModel,
    law: str = "jackson",
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Lamina thicknesses from an ordinary-mode trace under the ``"log"`` or ``"jackson"`` law.

    Returns ``(t, a, b)``: the thickness of each lamina in metres and its coefficients, so that
    ``t_j = a_j L_j + b_j L_j^2`` with ``L_j = ln(f_j / f_{j-1})`` (``b = 0`` for ``"log"`` and in
    the first lamina).  Forward substitution as in :func:`lamina_thicknesses_magnetoionic_m`, with
    the same field of each lamina at its mid height, iterated to the same tolerance.  For
    ``"jackson"`` the slope at the top of lamina ``k`` is fixed by lamina ``k - 1``,
    ``a_k = a_{k-1} + 2 b_{k-1} L_{k-1}``, and the one new unknown, ``b_k``, comes from the
    measurement at ``f_k``.  No clamping: a lamina whose thickness or slope comes out non-positive
    is the symptom of a profile that is not monotonic (Jackson, Appendix D, section 4), and the
    caller counts it.
    """
    if law not in ("log", "jackson"):
        raise ValueError(f"law must be 'log' or 'jackson'; got {law!r} (the default law has its own solver)")
    r = np.asarray(virtual_range_m, dtype=float)
    f, edges = _checked_grid(freq_hz, f_start_hz)
    n = f.size
    if r.shape != (n,):
        raise ValueError(f"virtual_range_m must have {n} entries; got {r.shape}")
    lower, upper = edges[:-1], edges[1:]
    span = np.log(upper / lower)
    t = np.zeros(n, dtype=float)
    a = np.zeros(n, dtype=float)
    b = np.zeros(n, dtype=float)
    f_h = np.zeros(n, dtype=float)
    theta = np.zeros(n, dtype=float)
    top = float(h_sat_m)
    for k in range(n):
        f_h[k], theta[k] = (float(np.ravel(v)[0]) for v in field(np.array([top])))
        for _iteration in range(_FIELD_ITERATIONS):
            i1, i2 = magnetoionic_log_rows(f[k], lower[: k + 1], upper[: k + 1], f_h[: k + 1], theta[: k + 1])
            if not (np.isfinite(i1[k]) and i1[k] > 0.0 and np.isfinite(i2[k]) and i2[k] > 0.0):
                raise ValueError(f"lamina {k} has a non-positive or undefined diagonal coefficient")
            known = float(i1[:k] @ a[:k] + i2[:k] @ b[:k]) if k else 0.0
            if law == "log" or k == 0:
                a[k] = (float(r[k]) - known) / i1[k]
                b[k] = 0.0
            else:
                a[k] = a[k - 1] + 2.0 * b[k - 1] * span[k - 1]
                b[k] = (float(r[k]) - known - a[k] * i1[k]) / i2[k]
            t_new = a[k] * span[k] + b[k] * span[k] ** 2
            moved = abs(t_new - t[k])
            t[k] = t_new
            f_h[k], theta[k] = (float(np.ravel(v)[0]) for v in field(np.array([top - 0.5 * t[k]])))
            if moved <= _FIELD_TOLERANCE * max(abs(t_new), 1.0):
                break
        top -= t[k]
    return t, a, b


def virtual_range_from_laminae_law_m(
    a: np.ndarray,
    b: np.ndarray,
    freq_hz: np.ndarray,
    f_start_hz: float,
    h_sat_m: float,
    field: FieldModel,
) -> np.ndarray:
    """Forward operator of the log and Jackson laws: the group range of a laminated profile.

    ``a`` and ``b`` are the lamina coefficients of
    :func:`lamina_thicknesses_magnetoionic_law_m`.  The field of each lamina is taken at its mid
    height.  A round trip through this and the solver returns ``a`` and ``b``.
    """
    a_arr, b_arr = np.asarray(a, dtype=float), np.asarray(b, dtype=float)
    f, edges = _checked_grid(freq_hz, f_start_hz)
    if a_arr.shape != (f.size,) or b_arr.shape != (f.size,):
        raise ValueError(f"a and b must have {f.size} entries")
    lower, upper = edges[:-1], edges[1:]
    span = np.log(upper / lower)
    t = a_arr * span + b_arr * span**2
    mid = float(h_sat_m) - (np.cumsum(t) - 0.5 * t)
    f_h, theta = field(mid)
    out = np.empty(f.size, dtype=float)
    for k in range(f.size):
        i1, i2 = magnetoionic_log_rows(f[k], lower[: k + 1], upper[: k + 1], f_h[: k + 1], theta[: k + 1])
        out[k] = float(i1 @ a_arr[: k + 1] + i2 @ b_arr[: k + 1])
    return out
