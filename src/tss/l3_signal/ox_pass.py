"""Layer: L3
WP: WP6
Claims: C2
Status: partial
Requirements: SCI-05, SCI-07

Which echo is O for a run of ionograms, not for one (``ox_pass``, off by default; a function, not a tracker switch).

THE IDEA
--------
:func:`tss.l3_signal.ox_pair.pair_paths` tests, for one ionogram, whether the nearer or the farther of its two echoes is the O
trace, by predicting one from the other through one density profile and the onboard field.  On 46 ISIS-2 passes the test decides
14 and leaves 32 undecided, and the rest of the test is noise (TOPIST's own two traces fit one profile to 5 to 30 km on about
half the passes and miss by 100 to 470 km on the rest).  Ionograms taken seconds apart along the orbit see the same ionosphere, so
the answer to "is the nearer echo O" is the same for all of them, and their residuals can be pooled.

HOW
---
1. Ionograms are put in runs: consecutive ones no more than ``max_gap_s`` apart (ISIS ionograms are 14 to 22 s apart in the
   runs on this machine) and from the same satellite.
2. Every ionogram is tracked with ``ox_pair`` on.  Its record carries the median residual of the one-profile test when the
   nearer echo is read as O and when the farther one is (``res_lower_is_o_m``, ``res_upper_is_o_m``) and the number of columns
   it was formed on (``n_both``).
3. For a run, the two residuals are pooled by the median over the ionograms that have one, each ionogram counting as often
   as it has columns (a weighted median).  The decision rule is the one of a single ionogram: the reading with the smaller
   pooled residual wins when it is within ``fit_abs_m`` and at most ``fit_ratio`` times the other.  No new threshold.
4. An ionogram whose own decision differs from the run's, or that had none, is tracked again with ``ox_pair_force`` set to the run's
   answer.  An ionogram that decided for itself in agreement keeps its result.  When the run's pooled test does not decide, every
   ionogram keeps its own result (decided or not): the run does not override a single ionogram's clear result.

The assumption is that the nearer echo is the same mode throughout a run.  It is checked against TOPIST (the pairs of its ionograms
a few minutes apart) and by how often the ionograms of a run agree with each other (``docs/tracker.md``).  It does not hold across
a long run in which the two traces cross; the gap limit and the run length are the guards.
"""

from __future__ import annotations

import math
from collections.abc import Sequence
from typing import Any

import numpy as np

from tss.l3_signal.ox_pair import FIT_ABS_M, FIT_RATIO

__all__ = ["pool_orientation", "runs_by_time", "track_runs", "weighted_median"]

MAX_GAP_S = 60.0
"""Ionograms further apart than this are in different runs."""


def weighted_median(values: Sequence[float], weights: Sequence[float]) -> float:
    """The median of ``values`` with ``weights``; NaN when there is no finite value."""
    v = np.asarray(values, dtype=float)
    w = np.asarray(weights, dtype=float)
    ok = np.isfinite(v) & (w > 0)
    if not np.any(ok):
        return float("nan")
    v, w = v[ok], w[ok]
    o = np.argsort(v)
    cum = np.cumsum(w[o])
    return float(v[o][int(np.searchsorted(cum, 0.5 * cum[-1]))])


def runs_by_time(times_s: Sequence[float], keys: Sequence[Any] | None = None, max_gap_s: float = MAX_GAP_S) -> list[list[int]]:
    """Indices in runs: consecutive ionograms (by time, within one ``key``) no more than ``max_gap_s`` apart."""
    t = np.asarray(times_s, dtype=float)
    keys = list(keys) if keys is not None else [0] * t.size
    order = sorted(range(t.size), key=lambda i: (str(keys[i]), t[i]))
    runs: list[list[int]] = []
    for i in order:
        if runs and str(keys[runs[-1][-1]]) == str(keys[i]) and t[i] - t[runs[-1][-1]] <= max_gap_s:
            runs[-1].append(i)
        else:
            runs.append([i])
    return runs


def pool_orientation(infos: Sequence[dict[str, Any]], *, fit_abs_m: float = FIT_ABS_M, fit_ratio: float = FIT_RATIO) -> dict[str, Any]:
    """Pool the one-profile tests of the ionograms of a run: ``{"o_lower": True / False / None, "res_lower_is_o_m", "res_upper_is_o_m",
    "n_used"}``; ``o_lower`` is None when the pooled test does not decide (or fewer than two ionograms have a test)."""
    use = [i for i in infos if i.get("n_both", 0) > 0 and (math.isfinite(i.get("res_lower_is_o_m", float("nan")))
                                                          or math.isfinite(i.get("res_upper_is_o_m", float("nan"))))]
    w = [i["n_both"] for i in use]
    lo = weighted_median([i.get("res_lower_is_o_m", float("nan")) for i in use], w)
    up = weighted_median([i.get("res_upper_is_o_m", float("nan")) for i in use], w)
    out: dict[str, Any] = {"o_lower": None, "res_lower_is_o_m": lo, "res_upper_is_o_m": up, "n_used": len(use)}
    if len(use) < 2 or not (math.isfinite(lo) or math.isfinite(up)):
        return out
    lower_wins = math.isfinite(lo) and (not math.isfinite(up) or lo <= up)
    win, lose = (lo, up) if lower_wins else (up, lo)
    if win <= fit_abs_m and (not math.isfinite(lose) or win <= fit_ratio * lose):
        out["o_lower"] = bool(lower_wins)
    return out


def track_runs(ionograms: Sequence[Any], *, max_gap_s: float = MAX_GAP_S, **settings: Any) -> tuple[list[Any], list[dict[str, Any]]]:
    """Track ISIS ionograms with ``ox_pair`` on and settle the O echo for each run (module docstring).

    Each ionogram is tracked with its own onboard field (``ion.dipole_field``).  ``settings`` are tracker settings as for
    :func:`tss.l3_signal.isis_tracking.track_ionogram`.  Returns the results in the order
    of ``ionograms`` and one record per run (``members``, the pooled test, how many ionograms were tracked again)."""
    from tss.l3_signal.isis_tracking import track_ionogram

    times = [(i.doy * 24.0 + i.hour) * 3600.0 + i.minute * 60.0 + i.second for i in ionograms]
    keys = [(i.satellite, i.year) for i in ionograms]
    settings = {**settings, "ox_pair": True}
    results = [track_ionogram(i, i.dipole_field, **settings) for i in ionograms]
    records: list[dict[str, Any]] = []
    for members in runs_by_time(times, keys, max_gap_s):
        infos = [results[k].info.get("ox_pair", {}) for k in members]
        pooled = pool_orientation(infos, fit_abs_m=float(settings.get("ox_pair_fit_abs_m", FIT_ABS_M)),
                                  fit_ratio=float(settings.get("ox_pair_fit_ratio", FIT_RATIO)))
        n_again = 0
        if pooled["o_lower"] is not None:
            for k, info in zip(members, infos, strict=True):
                if info.get("decision") == "profile" and info.get("o_is_lower") == pooled["o_lower"]:
                    continue
                if info.get("decision") == "kept_single_echo" or not info:
                    continue
                results[k] = track_ionogram(ionograms[k], ionograms[k].dipole_field, **{**settings, "ox_pair_force": "lower" if pooled["o_lower"] else "upper"})
                results[k].info["ox_pair"]["pooled"] = True
                n_again += 1
        records.append({"members": members, **pooled, "n_tracked_again": n_again})
    return results, records
