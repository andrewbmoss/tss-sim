"""Layer: L3
WP: WP6
Claims: C2
Status: implemented
Requirements: SCI-05, SCI-07

Sorting the jumps of a tracked trace: ordinary and extraordinary mode, a second echo, another coherent echo, or clutter.

WHY
---
On the ISIS ionograms the tracked O trace often hops between two echo traces that run a few tens of kilometres apart.
Before the tracker is changed to stop that (``ox_pair``, ``ox_switch_cost``), this module says what each hop *is*, so that
how much an O/X fix can gain is a count and not an impression.

WHAT A JUMP IS
--------------
A step between two neighbouring tracked samples larger than ``jump_m`` (three 15 km cells) and larger than
``local_factor`` times the median step of the samples around it (:func:`find_jumps`).  The tracked path is cut at the jumps
into runs; a jump joins the run before it (A) to the run after it (B).

THE LABELS (:func:`classify_jumps`)
-----------------------------------
``ox``
    The jump lands on the second coherent echo of its column, and the two echoes fit one density profile and the known magnetic
    field.  The echoes of each column are the tracked sample and the nearest other run of coherent cells within 400 km
    (:func:`other_ridge`); the lower and the upper of the two give two curves over the trace.  The curve read as O is inverted by
    the magnetoionic lamination from the cut-off ``f_start_hz`` (the inversion the tracker uses for its own X prediction); the X
    trace that profile implies (:func:`tss.l3_signal.tracker.predict_x_range_m`) is compared with the other curve, in a window
    round the jump and over the whole trace.  Both readings are tried (the lower curve as O, the upper as O); the better must
    leave a median residual within ``fit_abs_m`` and at most ``fit_ratio`` of the worse.  Which reading won is in
    ``evidence["o_is"]`` (-1 the lower echo is O, +1 the upper, 0 neither).
``two_echoes``
    The jump goes between the two echoes of a column (the tracked sample and the second coherent echo beside it) but the one-profile
    test does not decide: neither reading of which is O leaves a median residual within ``fit_abs_m`` and at most ``fit_ratio`` of the
    other's.  Most such jumps are O/X hops that the test is too coarse to confirm: on about half the ISIS-2 passes TOPIST's own
    O trace predicts its own X trace only to 100 to 400 km, so a fit to the profile is no better than that there.  Reported as
    its own count, never added to ``ox``.
``multiple``
    Not ``ox``, and the range of B is a whole multiple (two, within ``multiple_tol``) of the range of A at the jump, or the
    other way round: the same echo returned after a second path between the sounder and the layer.
``other_echo``
    Does not land on the second echo of its column, fits no multiple, but is a coherent echo of its own: a run of at least ``min_run`` samples, most
    of which lie on cells of the image where echo runs along frequency (:func:`coherent_mask`).  An oblique or ducted path, a
    spread-F trace, a sporadic layer.  It is a separate label because it is a real echo, not clutter.
``clutter``
    The rest: a short run, or one on no echo.
``untested``
    The jump lands on a second echo but the one-profile test cannot be made (too few columns with both echoes).  Counted,
    never read as ``ox`` or ``clutter``.

The test needs the cut-off frequency at the spacecraft and the field (``fld``: altitude to gyrofrequency and angle), nothing
else: it uses only what is on board.

``spans_gap`` is true where the columns between the two samples have no coherent echo at the range of either run, which is
the case a jump is allowed in the ``ox_switch_cost`` rule (a real gap in the echo).
"""

from __future__ import annotations

import math
from collections.abc import Callable, Sequence
from dataclasses import dataclass, field
from typing import Any

import numpy as np

__all__ = ["Jump", "LABELS", "classify_jumps", "coherent_mask", "find_jumps", "image_from_spectra", "other_ridge", "pair_residual_m", "pair_summary", "runs_between"]

LABELS: tuple[str, ...] = ("ox", "multiple", "two_echoes", "other_echo", "clutter", "untested")

CELL_M = 15.0e3
JUMP_M = 3.0 * CELL_M
LOCAL_FACTOR = 3.0
MIN_RUN = 4
"""The fewest samples a run needs to be inverted, or to count as an echo of its own."""
FIT_ABS_M = 6.0 * CELL_M
"""The most the better reading of which ridge is O may leave as median residual against the one profile."""
FIT_RATIO = 0.6
"""The better reading must leave this share or less of the residual of the other."""
MULTIPLE_TOL = 0.06
SUPPORT = 0.6
"""The share of a run's samples that lie on coherent echo for it to be an echo of its own."""
NEAR_M = 200.0e3
"""Cells nearer than this are resonances and the start of the trace, not a coherent echo."""


@dataclass(frozen=True)
class Jump:
    """One jump and its label.  Indices are into the tracker's column arrays."""

    index_a: int
    index_b: int
    freq_a_hz: float
    freq_b_hz: float
    range_a_m: float
    range_b_m: float
    label: str
    spans_gap: bool
    evidence: dict[str, float] = field(default_factory=dict)

    @property
    def step_m(self) -> float:
        return self.range_b_m - self.range_a_m


def image_from_spectra(spectra: Sequence[Any]) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """(frequency in Hz ascending, range in m, power in dB (frequency, range)) of a list of column spectra."""
    order = np.argsort([float(s.centre_frequency_hz) for s in spectra])
    freq = np.array([float(spectra[i].centre_frequency_hz) for i in order])
    rng = np.asarray(spectra[0].range_m, dtype=float)
    img = np.array([np.asarray(spectra[i].power_db)[0][: rng.size] for i in order], dtype=np.float32)
    return freq, rng, img


def coherent_mask(power_db: np.ndarray, range_m: np.ndarray) -> np.ndarray:
    """Cells of a (frequency, range) image in decibels that belong to an echo running along frequency.

    The rule of ``tss.studies.isr_echo_census.coherent_echo`` (kept here because a layer does not import a study): a cell is
    strong at 15 dB over its column's median; columns strong over more than a quarter of their cells (interference) and range
    cells strong at more than 35 % of frequencies (calibration lines) are dropped; a strong cell is kept if at least 4 of the
    27 cells in the 9 frequencies by 3 range cells around it are strong, and it is beyond :data:`NEAR_M`.
    """
    from scipy.ndimage import uniform_filter

    img = np.nan_to_num(np.asarray(power_db, dtype=float), nan=0.0, neginf=0.0)
    strong = img - np.median(img, axis=1, keepdims=True) >= 15.0
    strong[strong.mean(axis=1) > 0.25, :] = False
    strong[:, strong.mean(axis=0) > 0.35] = False
    count = uniform_filter(strong.astype(float), size=(9, 3), mode="constant") * 27.0
    keep = strong & (count >= 4.0 - 1e-9)
    keep[:, np.asarray(range_m) < NEAR_M] = False
    return keep


def find_jumps(range_m: np.ndarray, *, jump_m: float = JUMP_M, local_factor: float = LOCAL_FACTOR,
               valid: np.ndarray | None = None) -> list[tuple[int, int]]:
    """The jumps of a tracked trace as pairs of column indices ``(a, b)`` of neighbouring tracked samples.

    ``valid`` (default: the finite samples) are the samples considered.  A step is a jump when it exceeds ``jump_m`` and
    ``local_factor`` times the median absolute step of the (up to) six steps around it.
    """
    r = np.asarray(range_m, dtype=float)
    ok = np.isfinite(r) if valid is None else (np.asarray(valid, dtype=bool) & np.isfinite(r))
    idx = np.flatnonzero(ok)
    if idx.size < 2:
        return []
    steps = np.abs(np.diff(r[idx]))
    out = []
    for k, st in enumerate(steps):
        if st <= jump_m:
            continue
        lo, hi = max(k - 3, 0), min(k + 4, steps.size)
        around = np.concatenate([steps[lo:k], steps[k + 1: hi]])
        local = float(np.median(around)) if around.size else 0.0
        if st > local_factor * max(local, 0.5 * CELL_M):
            out.append((int(idx[k]), int(idx[k + 1])))
    return out


def runs_between(range_m: np.ndarray, jumps: Sequence[tuple[int, int]], *, valid: np.ndarray | None = None) -> list[np.ndarray]:
    """The runs of tracked samples between the jumps: arrays of column indices, in order."""
    r = np.asarray(range_m, dtype=float)
    ok = np.isfinite(r) if valid is None else (np.asarray(valid, dtype=bool) & np.isfinite(r))
    idx = np.flatnonzero(ok)
    cuts = sorted(b for _, b in jumps)
    runs, start = [], 0
    for b in cuts:
        k = int(np.searchsorted(idx, b))
        runs.append(idx[start:k])
        start = k
    runs.append(idx[start:])
    return [r_ for r_ in runs if r_.size]


def other_ridge(power_db: np.ndarray, image_freq_hz: np.ndarray, image_range_m: np.ndarray, freq_hz: np.ndarray,
                range_m: np.ndarray, *, min_sep_m: float = 2.0 * CELL_M, max_sep_m: float = 400.0e3) -> np.ndarray:
    """The second coherent echo in each column: the range of the coherent echo nearest to the tracked sample, beyond
    ``min_sep_m`` from it and within ``max_sep_m``.  NaN where the column has none, or no tracked sample.

    A column is read together with its neighbours (three frequencies), so that a trace that is weak in one column is not
    lost.  The position is the centre of the connected run of coherent cells nearest to the tracked sample."""
    mask = coherent_mask(power_db, image_range_m)
    f_img = np.asarray(image_freq_hz, dtype=float)
    r_img = np.asarray(image_range_m, dtype=float)
    out = np.full(len(freq_hz), np.nan)
    for i, (f, r) in enumerate(zip(freq_hz, range_m, strict=True)):
        if not np.isfinite(r):
            continue
        c = int(np.argmin(np.abs(f_img - f)))
        col = mask[max(c - 1, 0): c + 2].any(axis=0)
        rows = np.flatnonzero(col)
        if rows.size == 0:
            continue
        # connected runs of coherent cells
        splits = np.flatnonzero(np.diff(rows) > 1) + 1
        centres = [float(r_img[g].mean()) for g in np.split(rows, splits)]
        d = np.abs(np.array(centres) - r)
        ok = (d >= min_sep_m) & (d <= max_sep_m)
        if ok.any():
            out[i] = centres[int(np.argmin(np.where(ok, d, np.inf)))]
    return out


def pair_residual_m(freq_hz: np.ndarray, o_m: np.ndarray, x_m: np.ndarray, window: np.ndarray, f_start_hz: float,
                     h_sat_m: float, fld: Callable[..., Any]) -> tuple[float, int]:
    """Median absolute residual, over the ``window`` columns where ``x_m`` has a sample, of ``x_m`` against the X trace
    implied by the samples ``o_m`` read as O, inverted up to the top of the window.  ``(nan, 0)`` where it cannot be made."""
    from tss.l3_signal.tracker import predict_x_range_m

    if not window.size:
        return float("nan"), 0
    f_top = float(freq_hz[window].max())
    use = np.isfinite(o_m) & (freq_hz <= f_top)
    if np.count_nonzero(use) < MIN_RUN:
        return float("nan"), 0
    have = window[np.isfinite(x_m[window])]
    if have.size == 0:
        return float("nan"), 0
    f_start = min(float(f_start_hz), float(freq_hz[use].min()) * 0.999)
    pred = predict_x_range_m(freq_hz[use], o_m[use], f_start, h_sat_m, fld, freq_hz[have])
    res = np.abs(pred - x_m[have])
    res = res[np.isfinite(res)]
    return (float(np.median(res)) if res.size else float("nan")), int(res.size)


def pair_summary(freq_hz: np.ndarray, range_m: np.ndarray, *, power_db: np.ndarray, image_freq_hz: np.ndarray,
                 image_range_m: np.ndarray, f_start_hz: float, h_sat_m: float, fld: Callable[..., Any], f_min_hz: float = 0.0,
                 fit_abs_m: float = FIT_ABS_M, fit_ratio: float = FIT_RATIO) -> dict[str, float]:
    """Which of the two echoes of a tracked trace is O, and how much of the trace sits on the other one.

    Over the columns that have a tracked sample and a second coherent echo (:func:`other_ridge`): the median residual of the
    upper echo against the X trace the lower echo implies if it is O, and the other way round, and ``o_is`` (-1 the lower echo
    is O, +1 the upper, 0 neither reading passes the test of ``ox``).  ``on_x_share`` is the share of those columns whose
    tracked sample is on the echo that is not O (NaN when ``o_is`` is 0): the O trace followed on the wrong mode.
    """
    f = np.asarray(freq_hz, dtype=float)
    r = np.asarray(range_m, dtype=float)
    valid = np.isfinite(r) & (f >= f_min_hz)
    other = other_ridge(power_db, image_freq_hz, image_range_m, f, np.where(valid, r, np.nan))
    both = np.isfinite(other) & valid
    upper = np.where(both, np.maximum(r, other), np.nan)
    lower = np.where(both, np.minimum(r, other), np.nan)
    cols = np.flatnonzero(both)
    res_lo = pair_residual_m(f, lower, upper, cols, f_start_hz, h_sat_m, fld)[0]
    res_up = pair_residual_m(f, upper, lower, cols, f_start_hz, h_sat_m, fld)[0]
    o_is, on_x = 0.0, float("nan")
    if math.isfinite(res_lo) or math.isfinite(res_up):
        lo_better = math.isfinite(res_lo) and (not math.isfinite(res_up) or res_lo <= res_up)
        win_res, lose_res = (res_lo, res_up) if lo_better else (res_up, res_lo)
        if win_res <= fit_abs_m and (not math.isfinite(lose_res) or win_res <= fit_ratio * lose_res):
            o_is = -1.0 if lo_better else 1.0
    if o_is != 0.0 and cols.size:
        on_lower = r[cols] <= other[cols]
        on_x = float(np.mean(on_lower if o_is > 0 else ~on_lower))
    return {"n_tracked": float(np.count_nonzero(valid)), "n_both": float(cols.size), "res_lower_is_o_m": res_lo,
            "res_upper_is_o_m": res_up, "o_is": o_is, "on_x_share": on_x}


def classify_jumps(freq_hz: np.ndarray, range_m: np.ndarray, *, power_db: np.ndarray | None, image_freq_hz: np.ndarray | None,
                   image_range_m: np.ndarray | None, f_start_hz: float, h_sat_m: float, fld: Callable[..., Any],
                   f_min_hz: float = 0.0, jump_m: float = JUMP_M, window_cols: int = 14, min_run: int = MIN_RUN,
                   fit_abs_m: float = FIT_ABS_M, fit_ratio: float = FIT_RATIO, multiple_tol: float = MULTIPLE_TOL,
                   support: float = SUPPORT) -> list[Jump]:
    """Label the jumps of a tracked trace (module docstring).

    ``freq_hz`` and ``range_m`` are the tracker's columns and its O path (NaN where it has no sample).  ``power_db``,
    ``image_freq_hz`` and ``image_range_m`` are the image the tracker read (:func:`image_from_spectra`); the second echo of each
    column (:func:`other_ridge`) is what the tracked sample hopped to or from.  Without the image every jump is ``clutter``
    unless it is a multiple.  Jumps below ``f_min_hz`` (the start region) are left out.
    """
    f = np.asarray(freq_hz, dtype=float)
    r = np.asarray(range_m, dtype=float)
    valid = np.isfinite(r) & (f >= f_min_hz)
    jumps = find_jumps(r, jump_m=jump_m, valid=valid)
    if not jumps:
        return []
    runs = runs_between(r, jumps, valid=valid)
    run_of = {int(i): k for k, run in enumerate(runs) for i in run}
    have_image = power_db is not None and image_freq_hz is not None and image_range_m is not None
    other = np.full(f.size, np.nan)
    mask = None
    if have_image:
        mask = coherent_mask(power_db, image_range_m)
        img_f, img_r = np.asarray(image_freq_hz, dtype=float), np.asarray(image_range_m, dtype=float)
        other = other_ridge(power_db, img_f, img_r, f, np.where(valid, r, np.nan))
    # the two ridges: the tracked sample and its companion, the upper and the lower of each column
    # (only the columns that have both: a column with one echo cannot say which of the two it was)
    both = np.isfinite(other) & valid
    upper = np.where(both, np.maximum(r, other), np.nan)
    lower = np.where(both, np.minimum(r, other), np.nan)

    def on_echo(i: int) -> bool:
        if mask is None:
            return False
        col = int(np.argmin(np.abs(img_f - f[i])))
        row = int(np.argmin(np.abs(img_r - r[i])))
        return bool(mask[max(col - 1, 0): col + 2, max(row - 1, 0): row + 2].any())

    def support_share(run: np.ndarray) -> float:
        return float(np.mean([on_echo(int(i)) for i in run])) if run.size and mask is not None else 0.0

    out: list[Jump] = []
    glob: tuple[float, float] | None = None
    for a, b in jumps:
        ka, kb = run_of.get(a), run_of.get(b)
        if ka is None or kb is None:
            continue
        run_a, run_b = runs[ka], runs[kb]
        ev: dict[str, float] = {"len_a": float(run_a.size), "len_b": float(run_b.size)}
        # does the jump land on the echo that the tracked sample had beside it?
        land = False
        if have_image:
            land = any(np.isfinite(x) and abs(x - y) <= 2.0 * CELL_M for x, y in
                       ((other[a], r[b]), (other[b], r[a])))
        ev["lands_on_second_echo"] = float(land)
        win = np.flatnonzero(both & (np.arange(f.size) >= a - window_cols) & (np.arange(f.size) <= b + window_cols))
        res_lo_o, n1 = pair_residual_m(f, lower, upper, win, f_start_hz, h_sat_m, fld)      # lower ridge as O
        res_up_o, n2 = pair_residual_m(f, upper, lower, win, f_start_hz, h_sat_m, fld)      # upper ridge as O
        ev.update(res_lower_is_o_m=res_lo_o, res_upper_is_o_m=res_up_o, n_window=float(win.size))
        if glob is None:
            allc = np.flatnonzero(both)
            glob = (pair_residual_m(f, lower, upper, allc, f_start_hz, h_sat_m, fld)[0],
                    pair_residual_m(f, upper, lower, allc, f_start_hz, h_sat_m, fld)[0])
        ev.update(res_lower_is_o_all_m=glob[0], res_upper_is_o_all_m=glob[1])
        # the local window, or the whole trace where both ridges were found: the better reading of which ridge is O must
        # leave a residual within ``fit_abs_m`` and be ``fit_ratio`` or better of the other reading
        best_lo = min([x for x in (res_lo_o, glob[0]) if math.isfinite(x)], default=float("nan"))
        best_up = min([x for x in (res_up_o, glob[1]) if math.isfinite(x)], default=float("nan"))
        res_lo_o, res_up_o = best_lo, best_up
        fit: list[float] = []
        ev["o_is"] = 0.0
        if math.isfinite(best_lo) or math.isfinite(best_up):
            lo_better = math.isfinite(best_lo) and (not math.isfinite(best_up) or best_lo <= best_up)
            win_res, lose_res = (best_lo, best_up) if lo_better else (best_up, best_lo)
            if win_res <= fit_abs_m and (not math.isfinite(lose_res) or win_res <= fit_ratio * lose_res):
                fit = [win_res]
                ev["o_is"] = -1.0 if lo_better else 1.0
        ratio = float(r[b] / r[a]) if r[a] > 0 else float("nan")
        multiple = math.isfinite(ratio) and any(abs(ratio - m) <= multiple_tol * m for m in (2.0, 0.5))
        share_b = support_share(run_b)
        ev.update(support_b=share_b, ratio=ratio)
        testable = math.isfinite(res_lo_o) or math.isfinite(res_up_o)
        if multiple:
            label = "multiple"
        elif land and fit:
            label = "ox"
        elif land and not testable:
            label = "untested"
        elif land:
            label = "two_echoes"
        elif run_b.size >= min_run and share_b >= support:
            label = "other_echo"
        else:
            label = "clutter"
        spans_gap = False
        if mask is not None and b - a > 1:
            r_lo, r_hi = min(r[a], r[b]), max(r[a], r[b])
            seen = [bool(mask[int(np.argmin(np.abs(img_f - f[c]))),
                              int(np.searchsorted(img_r, r_lo)): int(np.searchsorted(img_r, r_hi)) + 1].any())
                    for c in range(a + 1, b)]
            spans_gap = not any(seen)
        out.append(Jump(a, b, float(f[a]), float(f[b]), float(r[a]), float(r[b]), label, spans_gap, ev))
    return out
