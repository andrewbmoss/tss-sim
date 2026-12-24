"""Layer: L1
WP: WP6
Claims: C2
Status: partial
Requirements: SCI-05, SCI-07

Lamination of an ordinary and an extraordinary trace together (the inverse for ``LaminationRetrieval(use_x=True)``, off by default).

THE IDEA
--------
The magnetoionic lamination of :mod:`tss.l1_propagation.lamination` turns each O sample (sounding frequency ``f_k``, group range
``R'_k``) into one lamina.  The O wave reflects where the plasma frequency ``f_N`` equals ``f_k``.  The X wave reflects lower
down the density scale, where ``f_N^2 = f_k (f_k - f_H)`` (Budden 1961, section 12.8: the cut-off ``X = 1 - Y``), so an X
sample at ``f_k`` reaches the plasma frequency

    F_k = sqrt(f_k (f_k - f_H))        (O: F_k = f_k)

which is below ``f_k`` by about half the gyrofrequency.  Near the F2 peak the X trace therefore runs on to a plasma frequency
that the O trace has already stopped short of (on the TOPIST scaling of ISIS-2, a median 0.94 of foF2 against 0.53 for O; the
analysis is in the thread "Build whole-ionogram fit as a checker", exploratory, 28 ionograms on 7 passes).

Here every sample, of either mode, is one reflection level ``F_k``.  The levels are sorted, ``f_start < F_1 < F_2 < ...``, they
cut the profile into laminae with ``f_N`` linear in height inside each (the default law, ``linear_f``), and the group range of
sample ``k`` is

    R'_k = sum over j <= k of G_mode(k)[k, j] t_j

with the group index of that sample's own mode in ``G``.  This is the same lower-triangular system, solved by the same forward
substitution.  Only the coefficient row and the reflection level depend on the mode.

THE X COEFFICIENT
-----------------
For a lamina between plasma frequencies ``lo`` and ``hi`` (gyrofrequency and field angle held at the lamina's mid height),
``G = (1 / (hi - lo)) * integral of mu'_X(f_k, f_N, f_H, theta) d f_N``.  The X group index goes as ``1 / sqrt(F_k - f_N)`` at
the reflection level, so the integral is taken in ``u = sqrt(F_k - f_N)``, where ``mu' d f_N = 2 u mu' du`` is smooth, with
Gauss-Legendre nodes.  This regularises the lamina that holds the reflection level and the ones next to it alike.

CHOICES AND LIMITS
------------------
* The X wave reflects where ``f_N^2 = f (f - f_H)`` with ``f_H`` **at the reflection height**, the bottom of the lamina,
  and ``f_H`` is not constant over a lamina: it rises by about 0.4 Hz per metre downward at ISIS-2 altitudes, which is
  a fifth of the slope of ``f_N^2`` near the start of the trace, and the group range near the reflection depends on that
  slope.  So an X row takes ``f_H`` linear in ``f_N`` between the values at the top and the bottom of each lamina,
  and an X level takes the value at the bottom.  Taking ``f_H`` constant at the mid height, as the O laminae do,
  leaves a height error of 5 to 14 km on a synthetic ISIS-2 profile.  The O rows are as in
  :mod:`tss.l1_propagation.lamination` (mid height), so an O-only set reproduces that module.  The thickness and the three
  gyrofrequencies (top, mid, bottom) are iterated together to a relative tolerance of ``1e-12``.
* The order of the levels is found as the profile is built: at each step the next sample is the one with the lowest level,
  the level of an X sample taken with the gyrofrequency at the height reached so far.  A sample whose level is not above the
  one before it (an O and an X sample at the same plasma frequency) is not used and is counted.  A sample at or below
  ``f_H`` (X), or at or below the starting plasma frequency, is likewise not used.
* The samples are taken as correctly labelled.  An O sample read as X, or the reverse, gives a wrong level and a wrong group
  index, and a profile that is biased and not monotonic.  Nothing here detects it (that is the tracker's ``ox_pair`` and the
  whole-ionogram checker).
* No clamping: a non-positive thickness is returned and counted, as in the O-only inversion.
* Vertical incidence and the field model are assumed as in :mod:`tss.l1_propagation.lamination`.  Only the default lamina law.
"""

from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np

from tss.l1_propagation.lamination import (
    _FIELD_ITERATIONS,
    _FIELD_TOLERANCE,
    FieldModel,
    _gauss_legendre,
    magnetoionic_lamination_row,
)

__all__ = [
    "OXLamination",
    "x_level_hz",
    "x_frequency_hz",
    "lamination_row_mode",
    "lamina_thicknesses_ox_m",
    "virtual_range_from_laminae_ox_m",
]

MIN_STEP_REL = 1.0e-4
"""A level must exceed the one above it by this fraction to be a lamina of its own."""


def x_level_hz(freq_hz: np.ndarray | float, f_h_hz: np.ndarray | float) -> np.ndarray:
    """Plasma frequency at which the X wave of ``freq_hz`` reflects, ``sqrt(f (f - f_H))``, Hz.  NaN for ``f <= f_H``."""
    f = np.asarray(freq_hz, dtype=float)
    fh = np.asarray(f_h_hz, dtype=float)
    with np.errstate(invalid="ignore"):
        return np.where(f > fh, np.sqrt(np.maximum(f * (f - fh), 0.0)), np.nan)


def x_frequency_hz(level_hz: np.ndarray | float, f_h_hz: np.ndarray | float) -> np.ndarray:
    """Sounding frequency at which the X wave reflects at plasma frequency ``level_hz``: the inverse of :func:`x_level_hz`."""
    lv = np.asarray(level_hz, dtype=float)
    fh = np.asarray(f_h_hz, dtype=float)
    return 0.5 * (fh + np.sqrt(fh**2 + 4.0 * lv**2))


def lamination_row_mode(f_k_hz: float, mode: str, lower_hz: np.ndarray, upper_hz: np.ndarray, f_h_hz: np.ndarray,
                        theta_rad: np.ndarray, *, f_h_top_hz: np.ndarray | None = None, f_h_bottom_hz: np.ndarray | None = None,
                        n_nodes: int = 24, n_nodes_reflection: int = 64) -> np.ndarray:
    """Group-path coefficients of the laminae a sounding of ``mode`` ("O" or "X") at ``f_k_hz`` crosses.

    As :func:`tss.l1_propagation.lamination.magnetoionic_lamination_row`, which this returns for O (with ``f_h_hz`` the
    gyrofrequency at the mid height of each lamina).  For X the last ``upper_hz`` is the reflection level
    ``sqrt(f_k (f_k - f_H))`` with the gyrofrequency at the bottom of the last lamina, and the gyrofrequency is linear in
    ``f_N`` between ``f_h_top_hz`` and ``f_h_bottom_hz`` of each lamina (``f_h_hz`` for both where they are not given).  NaN
    where the wave is evanescent in a lamina.
    """
    m = str(mode).upper()
    if m == "O":
        return magnetoionic_lamination_row(f_k_hz, lower_hz, upper_hz, f_h_hz, theta_rad, n_nodes=n_nodes,
                                           n_nodes_reflection=n_nodes_reflection)
    if m != "X":
        raise ValueError(f"mode must be 'O' or 'X'; got {mode!r}")
    from tss.l1_propagation.magnetoionic import group_index

    f_k = float(f_k_hz)
    lower = np.asarray(lower_hz, dtype=float)
    upper = np.asarray(upper_hz, dtype=float)
    f_mid = np.asarray(f_h_hz, dtype=float)
    fh_top = f_mid if f_h_top_hz is None else np.asarray(f_h_top_hz, dtype=float)
    fh_bot = f_mid if f_h_bottom_hz is None else np.asarray(f_h_bottom_hz, dtype=float)
    theta = np.asarray(theta_rad, dtype=float)
    top = float(upper[-1])
    out = np.empty(lower.size, dtype=float)

    def integrate(sel: slice, n: int) -> None:
        lo, hi = lower[sel], upper[sel]
        if lo.size == 0:
            return
        u_lo = np.sqrt(np.maximum(top - hi, 0.0))
        u_hi = np.sqrt(np.maximum(top - lo, 0.0))
        nodes, weights = _gauss_legendre(n)
        half = 0.5 * (u_hi - u_lo)[:, None]
        u = 0.5 * (u_hi + u_lo)[:, None] + half * nodes[None, :]
        fn = top - u**2
        frac = (fn - lo[:, None]) / (hi - lo)[:, None]
        f_h = fh_top[sel][:, None] + (fh_bot[sel] - fh_top[sel])[:, None] * frac
        mu_g = group_index((fn / f_k) ** 2, f_h / f_k, theta[sel][:, None], "X")
        out[sel] = np.sum(mu_g * 2.0 * u * weights[None, :], axis=1) * half[:, 0] / (hi - lo)

    integrate(slice(0, lower.size - 1), int(n_nodes))
    integrate(slice(lower.size - 1, lower.size), int(n_nodes_reflection))
    return out


@dataclass(frozen=True)
class OXLamination:
    """The laminae of a joint O and X inversion, in order of reflection level (deepest last).

    ``index`` gives, for each lamina, the position of its sample in the arrays passed in.  ``f_h_hz`` is the gyrofrequency at
    the mid height of the lamina, ``f_h_top_hz`` and ``f_h_bottom_hz`` at its top and at its bottom, the reflection point (the
    one that fixed an X level).  ``skipped`` maps a reason to the positions left out: ``not_finite``, ``below_start`` (level at
    or below the starting plasma frequency), ``x_below_gyro`` (X at or below the gyrofrequency), ``not_above_previous`` (level
    not above the lamina before it), ``evanescent`` (the row is undefined), ``above_max_level`` (X above the stop level) and ``x_nonpositive`` (an X lamina of no thickness).
    """

    thickness_m: np.ndarray
    level_hz: np.ndarray
    is_x: np.ndarray
    index: np.ndarray
    f_h_hz: np.ndarray
    theta_rad: np.ndarray
    f_h_top_hz: np.ndarray
    f_h_bottom_hz: np.ndarray
    skipped: dict[str, list[int]] = field(default_factory=dict)

    @property
    def n(self) -> int:
        return int(self.thickness_m.size)

    @property
    def depth_m(self) -> np.ndarray:
        return np.cumsum(self.thickness_m)


def _gyro(field_model: FieldModel, h_m: float) -> tuple[float, float]:
    f_h, th = field_model(np.array([h_m]))
    return float(np.ravel(f_h)[0]), float(np.ravel(th)[0])


def lamina_thicknesses_ox_m(freq_hz: np.ndarray, range_m: np.ndarray, is_x: np.ndarray, f_start_hz: float, h_sat_m: float,
                            field_model: FieldModel, *, min_step_rel: float = MIN_STEP_REL,
                            x_max_level_hz: float | None = None, drop_x_nonpositive: bool = True) -> OXLamination:
    """Lamina thicknesses from O and X samples together, forward substitution in order of reflection level.

    ``freq_hz`` and ``range_m`` are the sounding frequency and the group range of each sample (any order), ``is_x`` is True for
    an X sample.  Returns an :class:`OXLamination`.  The field is taken as the module docstring says, iterated with the
    thickness of the lamina being solved.  ``x_max_level_hz``: an X sample whose reflection level is above it is not used
    (``above_max_level``); a tracker's X path goes on past the peak, where the wave penetrates and no echo is there.
    ``drop_x_nonpositive``: an X sample whose lamina comes out with a non-positive thickness is not used
    (``x_nonpositive``).  The O profile has already fixed the heights above it, so an X range that cannot be reached
    from them without a negative lamina is wrong (a mislabelled or a stray sample) and would displace every level below it.
    O samples are never dropped for this, as in :mod:`tss.l1_propagation.lamination`.
    """
    f = np.asarray(freq_hz, dtype=float)
    r = np.asarray(range_m, dtype=float)
    x = np.asarray(is_x, dtype=bool)
    if f.shape != r.shape or f.shape != x.shape or f.ndim != 1:
        raise ValueError("freq_hz, range_m and is_x must be 1-D arrays of one length")
    skipped: dict[str, list[int]] = {}

    def skip(reason: str, i: int) -> None:
        skipped.setdefault(reason, []).append(int(i))

    h_s = float(h_sat_m)
    f_start = float(f_start_hz)
    remaining = []
    for i in range(f.size):
        if np.isfinite(f[i]) and np.isfinite(r[i]):
            remaining.append(i)
        else:
            skip("not_finite", i)

    levels: list[float] = []
    t: list[float] = []
    fh_mid: list[float] = []
    fh_top: list[float] = []
    fh_bot: list[float] = []
    ths: list[float] = []
    used: list[int] = []
    modes: list[bool] = []
    top = h_s
    while remaining:
        prev = levels[-1] if levels else f_start
        fh_here, _ = _gyro(field_model, top)
        lv = np.array([float(x_level_hz(f[i], fh_here)) if x[i] else float(f[i]) for i in remaining])
        alive = []
        for i, v in zip(remaining, lv, strict=True):
            if not np.isfinite(v):
                skip("x_below_gyro", i)
            elif not v > prev * (1.0 + min_step_rel):
                skip("below_start" if not levels and v <= f_start else "not_above_previous", i)
            elif x_max_level_hz is not None and x[i] and v > x_max_level_hz:
                skip("above_max_level", i)
            else:
                alive.append((v, bool(x[i]), i))
        if not alive:
            break
        alive.sort()
        i = alive[0][2]
        remaining = [j for _, _, j in alive[1:]]
        mode = "X" if x[i] else "O"
        fm, th = fh_here, _gyro(field_model, top)[1]
        fb = fh_here
        t_k = 0.0
        reason = ""
        for _it in range(_FIELD_ITERATIONS):
            level = float(x_level_hz(f[i], fb)) if x[i] else float(f[i])
            if not np.isfinite(level):
                reason = "x_below_gyro"
                break
            if not level > prev * (1.0 + min_step_rel):
                reason = "not_above_previous"
                break
            lower = np.array([f_start, *levels])
            upper = np.array([*levels, level])
            row = lamination_row_mode(
                f[i], mode, lower, upper, np.array([*fh_mid, fm]), np.array([*ths, th]),
                f_h_top_hz=np.array([*fh_top, fh_here]), f_h_bottom_hz=np.array([*fh_bot, fb]))
            diag = float(row[-1])
            if not np.all(np.isfinite(row)) or not diag > 0.0:
                reason = "evanescent"
                break
            accumulated = float(row[:-1] @ np.asarray(t)) if t else 0.0
            t_new = (float(r[i]) - accumulated) / diag
            moved = abs(t_new - t_k)
            t_k = t_new
            fm, th = _gyro(field_model, top - 0.5 * t_k)
            fb, _ = _gyro(field_model, top - t_k)
            if moved <= _FIELD_TOLERANCE * max(abs(t_new), 1.0):
                break
        if not reason and drop_x_nonpositive and x[i] and not t_k > 0.0:
            reason = "x_nonpositive"
        if reason:
            skip(reason, i)
            continue
        levels.append(float(x_level_hz(f[i], fb)) if x[i] else float(f[i]))
        t.append(t_k)
        fh_mid.append(fm)
        fh_top.append(fh_here)
        fh_bot.append(fb)
        ths.append(th)
        used.append(i)
        modes.append(bool(x[i]))
        top -= t_k
    return OXLamination(thickness_m=np.array(t), level_hz=np.array(levels), is_x=np.array(modes, dtype=bool),
                        index=np.array(used, dtype=int), f_h_hz=np.array(fh_mid), theta_rad=np.array(ths),
                        f_h_top_hz=np.array(fh_top), f_h_bottom_hz=np.array(fh_bot), skipped=skipped)


def virtual_range_from_laminae_ox_m(lam: OXLamination, freq_hz: np.ndarray, f_start_hz: float, h_sat_m: float,
                                    field_model: FieldModel) -> np.ndarray:
    """Forward operator: the group range each used sample of ``lam`` would show.

    The field is taken as in :func:`lamina_thicknesses_ox_m`: mid height for the O rows, top and bottom of each lamina for the
    X rows.  ``freq_hz`` is the array the samples were taken from.  A round trip through :func:`lamina_thicknesses_ox_m`
    returns the ranges to the tolerance of the field iteration.
    """
    f = np.asarray(freq_hz, dtype=float)[lam.index]
    t = lam.thickness_m
    tops = float(h_sat_m) - (np.cumsum(t) - t)
    f_mid, theta = field_model(tops - 0.5 * t)
    f_top = np.asarray(field_model(tops)[0])
    f_bot = np.asarray(field_model(tops - t)[0])
    lower = np.concatenate(([float(f_start_hz)], lam.level_hz[:-1]))
    upper = lam.level_hz
    out = np.empty(lam.n, dtype=float)
    for k in range(lam.n):
        row = lamination_row_mode(f[k], "X" if lam.is_x[k] else "O", lower[: k + 1], upper[: k + 1],
                                  np.asarray(f_mid)[: k + 1], np.asarray(theta)[: k + 1],
                                  f_h_top_hz=f_top[: k + 1], f_h_bottom_hz=f_bot[: k + 1])
        out[k] = float(row @ t[: k + 1])
    return out
