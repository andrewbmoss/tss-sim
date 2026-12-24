"""Layer: L3
WP: WP6
Claims: C2
Status: partial
Requirements: SCI-05, SCI-07

The O and X traces as a pair: which of the two echoes of an ionogram is the ordinary one (``ox_pair``, off by default).

THE PROBLEM
-----------
On an ISIS pass the O and X traces run 45 to 150 km apart for most of the sweep, and the track-before-detect search that
finds the O path is free to rise from one to the other (a rise of up to the rise limit costs nothing) and to fall back.  Over
46 ISIS-2 passes the tracked O path lies on TOPIST's X trace for a quarter of TOPIST's O samples (``ox_jump_sort``,
``docs/tracker.md``).  Each jump has an echo on both sides of it, so this is a question of which echo is O, not of finding an echo.

WHAT IT DOES
------------
It acts on the paths the search has found (:func:`pair_paths`), and replaces them by one echo at each column that has two:

1. *The echoes of each column.*  The tracked O and X samples, where the image supports them (a coherent echo within a cell
   or a cell over the detector's design SNR), and the coherent echoes (:func:`tss.l3_signal.ox_jumps.coherent_mask`) beside
   them within ``max_sep_m``.  At most two are kept: the two nearest the tracked O sample.
2. *Two curves by continuity.*  The echoes of consecutive columns are joined into two curves, A and B, by the smaller total
   change in range, which keeps each curve on its own echo through a crossing.  A single echo goes to the curve it is nearer to.
3. *Which curve is O.*  One density profile and the onboard field give both traces.  A, read as O, is inverted by the
   magnetoionic lamination and the X trace it implies is compared with B (:func:`tss.l3_signal.ox_jumps.pair_residual_m`),
   and then B as O against A.  The reading that leaves a median residual within ``fit_abs_m``, and at most ``fit_ratio`` of the
   other reading's, wins.
4. *When the profile cannot say*, the tracker's paths stand and the ionogram is flagged (``info["decision"] ==
   "kept_undecided"``).  An earlier rule that voted on the start and the end of each curve (O starts at ``f_N``, X higher; O ends
   at foF2, X higher) was worse than no decision on the 46 TOPIST passes and was dropped.  A decision for a whole run of
   ionograms (:mod:`tss.l3_signal.ox_pass`) can supply the answer through ``force_o_lower``.

Where there is one echo and no second curve the paths are left as the search found them.

The decision is for the whole pass, not for each jump: an O trace that hops is one trace, and the pair has one assignment.  The
output paths are the bins of the chosen curves; the samples are then refined from the spectra as for any path point.

THE NARROWER FORM (``swap``)
---------------------------
On 49 TOPIST passes that the design had not seen, the replacement above lowered the share of TOPIST's O found (0.362 to 0.343) although
the decision named the right echo in 10 of 11 ionograms: it rebuilds a path that was already right.  With ``swap`` the tracker's paths
are kept everywhere except where the tracked O sample sits on the echo of the other curve (within ``MIN_SEP_CELLS`` cells) and the
chosen O curve has an echo in that column; there it moves to the O curve, and the X path takes the echo the O path left.  A pass the
tracker had right is not touched.

THE REPAIR (``tracked_only``, ``keep_unreached``)
------------------------------------------------
Of the O samples that the replacement lost on the passes where it lost (260 samples in 12 passes, ``docs/tracker.md``), 42 % had no
tracked point (a column where the chosen curve had no echo and the search's sample was on the other curve was blanked), 25 % were
strays (the O path put on a nearer coherent echo that is not TOPIST's O) and 30 % were on TOPIST's X.  ``keep_unreached`` removes the
first cause (a column the chosen curve does not reach keeps what the search found, and the X path gives way only where it would land on
the O path's bin) and ``tracked_only`` the second (the curves are built from the tracked O and X samples alone, so no coherent echo the
search did not pick can become the O path).  Both combine with ``swap``.  Scored on 95 TOPIST passes (``docs/tracker.md``).

NOT DONE
--------
The search itself is not changed (that is ``ox_switch_cost``), the pair does not use the X trace to *find* the O echo where O is
too weak to see, and the assignment is one per pass: a pass whose two traces swap order and whose profile cannot say which is
which stays as the tracker had it.
"""

from __future__ import annotations

import math
from collections.abc import Callable
from typing import Any

import numpy as np

__all__ = ["pair_paths", "smooth_curve"]

MIN_SEP_CELLS = 2
"""Two echoes nearer than this are one."""
MAX_SEP_M = 400.0e3
FIT_ABS_M = 200.0e3
FIT_RATIO = 0.5
NEAR_M = 250.0e3
"""Ranges nearer than this (resonances and the start) are left out of the test of which curve is O."""
MIN_COLS = 5
"""A second curve needs this many columns to be a trace."""
FORGET = 8
SMOOTH_WIDTH = 25
SMOOTH_STEP = 8
"""A curve not seen for this many columns is lost, and the next echo is a new start."""


def _clusters(col: np.ndarray) -> list[int]:
    rows = np.flatnonzero(col)
    if rows.size == 0:
        return []
    return [int(round(float(g.mean()))) for g in np.split(rows, np.flatnonzero(np.diff(rows) > 1) + 1)]


def _echoes(i: int, p_o: np.ndarray, p_x: np.ndarray, mask: np.ndarray, img_db: np.ndarray, snr_db: float,
            max_sep_cells: int, tracked_only: bool = False) -> list[int]:
    """The (at most two) echoes of column ``i`` as range bins, nearest the tracked O sample first.  With ``tracked_only`` the
    second echo can only be the tracked X sample (never a coherent echo the search did not pick)."""
    lo, hi = max(i - 1, 0), i + 2
    cl = _clusters(mask[lo:hi].any(axis=0))

    def supported(b: int) -> bool:
        return bool(mask[lo:hi, max(b - 1, 0): b + 2].any() or img_db[i, b] > snr_db)

    # the tracked O sample is always an echo (the search found it, weak or not); the tracked X sample and the coherent
    # echoes beside it must be seen in the image
    if p_o[i] >= 0:
        first, rest = int(p_o[i]), [int(p_x[i])] if p_x[i] >= 0 and supported(int(p_x[i])) else []
    else:
        sup = [int(b) for b in (p_x[i],) if b >= 0 and supported(int(b))]
        if not sup:
            return []
        first, rest = sup[0], []
    out = [first]
    seconds = rest if tracked_only else rest + cl
    seconds = [b for b in seconds if abs(b - first) >= MIN_SEP_CELLS and abs(b - first) <= max_sep_cells]
    if seconds:
        out.append(min(seconds, key=lambda b: abs(b - first)))
    return out


def _curves(echoes: list[list[int]]) -> tuple[np.ndarray, np.ndarray]:
    """Join the echoes of consecutive columns into two curves by continuity: bins per column (-1 where a curve is absent)."""
    n = len(echoes)
    a = np.full(n, -1, dtype=int)
    b = np.full(n, -1, dtype=int)
    last = [None, None]            # last position and column of A and B
    for i, e in enumerate(echoes):
        for k in (0, 1):
            if last[k] is not None and i - last[k][1] > FORGET:
                last[k] = None
        if not e:
            continue
        pos = [None if last[k] is None else last[k][0] for k in (0, 1)]
        if len(e) == 2:
            lo, up = sorted(e)
            if pos[0] is not None and pos[1] is not None:
                straight = abs(lo - pos[0]) + abs(up - pos[1])
                swapped = abs(up - pos[0]) + abs(lo - pos[1])
                ia, ib = (lo, up) if straight <= swapped else (up, lo)
            elif pos[0] is not None:
                ia = lo if abs(lo - pos[0]) <= abs(up - pos[0]) else up
                ib = up if ia == lo else lo
            elif pos[1] is not None:
                ib = lo if abs(lo - pos[1]) <= abs(up - pos[1]) else up
                ia = up if ib == lo else lo
            else:
                ia, ib = lo, up
            a[i], b[i] = ia, ib
        else:
            x = e[0]
            if pos[0] is not None and pos[1] is not None:
                k = 0 if abs(x - pos[0]) <= abs(x - pos[1]) else 1
            elif pos[0] is not None:
                k = 0 if abs(x - pos[0]) < MIN_SEP_CELLS + 1 else 1
            elif pos[1] is not None:
                k = 1 if abs(x - pos[1]) < MIN_SEP_CELLS + 1 else 0
            else:
                k = 0
            (a if k == 0 else b)[i] = x
        for k, arr in ((0, a), (1, b)):
            if arr[i] >= 0:
                last[k] = (int(arr[i]), i)
    return a, b


def smooth_curve(r_m: np.ndarray, *, width: int = SMOOTH_WIDTH, step: int = SMOOTH_STEP) -> np.ndarray:
    """A curve for inversion: the running median of ``width`` tracked samples, kept at every ``step``-th sample, NaN elsewhere.

    The lamination inversion turns every wiggle of the range into a thin or a thick lamina and takes the running maximum of the
    range, which biases a noisy trace high; the profile it gives predicts an X trace 100 to 300 km off.  Smoothed, the right
    reading of which curve is O wins on 32 of 43 TOPIST passes against 24 unsmoothed."""
    out = np.full(r_m.size, np.nan)
    idx = np.flatnonzero(np.isfinite(r_m))
    for j in range(0, idx.size, step):
        seg = r_m[idx[max(j - width // 2, 0): j + width // 2 + 1]]
        out[idx[j]] = float(np.median(seg))
    return out


def pair_paths(img_db: np.ndarray, r_grid_m: np.ndarray, freq_hz: np.ndarray, p_o: np.ndarray, p_x: np.ndarray, *,
               h_sat_m: float, fld: Callable[..., Any], f_start_hz: float, grid_m: float, snr_db: float = 10.0,
               max_sep_m: float = MAX_SEP_M, fit_abs_m: float = FIT_ABS_M, fit_ratio: float = FIT_RATIO,
               min_cols: int = MIN_COLS, near_m: float = NEAR_M,
               force_o_lower: bool | None = None, swap: bool = False,
               tracked_only: bool = False, keep_unreached: bool = False) -> tuple[np.ndarray, np.ndarray, dict[str, Any]]:
    """Replace the O and X paths (range bins per column, -1 where none) by the two echoes of the ionogram, O and X in the right
    order (module docstring).  Returns the new paths and a record of the decision.

    ``force_o_lower`` (True: the nearer echo is O, False: the farther one) takes the choice of the curve from outside, as the pooled
    decision of a run of ionograms does (:mod:`tss.l3_signal.ox_pass`); the test of this ionogram is still recorded.

    ``swap`` keeps the tracker's paths except where the tracked O sample is on the other curve (module docstring).

    ``tracked_only`` builds the two curves from the tracked O and X samples alone (no coherent echo the search did not pick).
    ``keep_unreached`` leaves a column the chosen curve does not reach as the tracker had it, where the replacement would blank it
    (module docstring, "THE REPAIR")."""
    from tss.l3_signal.ox_jumps import coherent_mask, pair_residual_m

    n = len(freq_hz)
    f = np.asarray(freq_hz, dtype=float)
    mask = coherent_mask(img_db, r_grid_m)
    max_sep_cells = int(round(max_sep_m / grid_m))
    echoes = [_echoes(i, p_o, p_x, mask, img_db, snr_db, max_sep_cells, tracked_only) if (p_o[i] >= 0 or p_x[i] >= 0) else []
              for i in range(n)]
    a, b = _curves(echoes)
    info: dict[str, Any] = {"decision": "kept", "n_a": int(np.count_nonzero(a >= 0)), "n_b": int(np.count_nonzero(b >= 0))}
    if info["n_b"] < min_cols or info["n_a"] < min_cols:
        info["decision"] = "kept_single_echo"
        return p_o, p_x, info
    r_a = np.where(a >= 0, (a + 0.5) * grid_m, np.nan)
    r_b = np.where(b >= 0, (b + 0.5) * grid_m, np.nan)
    r_a[r_a < near_m] = np.nan
    r_b[r_b < near_m] = np.nan
    both = np.flatnonzero(np.isfinite(r_a) & np.isfinite(r_b))
    res_a = pair_residual_m(f, smooth_curve(r_a), r_b, both, f_start_hz, h_sat_m, fld)[0]      # A as O
    res_b = pair_residual_m(f, smooth_curve(r_b), r_a, both, f_start_hz, h_sat_m, fld)[0]      # B as O
    a_lower = bool(both.size == 0 or np.nanmedian(r_a[both] - r_b[both]) < 0.0)
    info.update(res_a_is_o_m=res_a, res_b_is_o_m=res_b, n_both=int(both.size), a_is_lower=a_lower,
                res_lower_is_o_m=res_a if a_lower else res_b, res_upper_is_o_m=res_b if a_lower else res_a)
    o_is_a: bool | None = None
    if force_o_lower is not None:
        o_is_a = bool(force_o_lower) == a_lower
        info["decision"] = "forced"
    elif math.isfinite(res_a) or math.isfinite(res_b):
        a_better = math.isfinite(res_a) and (not math.isfinite(res_b) or res_a <= res_b)
        win, lose = (res_a, res_b) if a_better else (res_b, res_a)
        if win <= fit_abs_m and (not math.isfinite(lose) or win <= fit_ratio * lose):
            o_is_a = a_better
            info["decision"] = "profile"
    if o_is_a is None:
        info["decision"] = "kept_undecided"
        return p_o, p_x, info
    o_cur, x_cur = (a, b) if o_is_a else (b, a)
    info["o_is"] = "A" if o_is_a else "B"
    info["o_is_lower"] = bool(o_is_a == a_lower)
    if swap:
        tol = MIN_SEP_CELLS
        on_x = (p_o >= 0) & (o_cur >= 0) & (x_cur >= 0) & (np.abs(p_o - x_cur) < tol) & (np.abs(p_o - o_cur) >= tol)
        x_on_o = (p_x >= 0) & (o_cur >= 0) & (x_cur >= 0) & (np.abs(p_x - o_cur) < tol)
        new_o = np.where(on_x, o_cur, p_o)
        new_x = np.where(on_x & (x_on_o | (p_x < 0)), p_o, np.where(x_on_o, x_cur, p_x))
        info["changed_o"] = int(np.sum(new_o != p_o))
        info["swapped_o"] = int(np.sum(on_x))
        return new_o.astype(int), new_x.astype(int), info
    if keep_unreached:
        # nothing is blanked: a column the chosen curve does not reach keeps what the search found; the X path gives way only where
        # it would land on the O path's bin
        new_o = np.where(o_cur >= 0, o_cur, p_o)
        new_x = np.where((x_cur >= 0) & (x_cur != new_o), x_cur, p_x)
        new_x = np.where((new_x == new_o) & (new_o >= 0), -1, new_x)
        info["changed_o"] = int(np.sum(new_o != p_o))
        return new_o.astype(int), new_x.astype(int), info
    # a column where the chosen curve has no echo keeps what the search found, unless that is the other curve's echo
    new_o = np.where(o_cur >= 0, o_cur, np.where((p_o >= 0) & (p_o != x_cur), p_o, -1))
    new_x = np.where(x_cur >= 0, x_cur, np.where((p_x >= 0) & (p_x != o_cur), p_x, -1))
    info["changed_o"] = int(np.sum(new_o != p_o))
    return new_o.astype(int), new_x.astype(int), info
