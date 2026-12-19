"""Layer: L4
WP: WP6
Claims: C2
Status: implemented
Requirements: SCI-09

Depletion crossings: the minimum.  A crossing is detected from the trace, the
levels it spoils are withheld, and the profile says so.  Inversion across the
crossing is not implemented; it is goal level, WP10.

What is implemented (WP6 Phase 5)
---------------------------------
Three signatures, none of which needs an arrival angle:

``late_start``
    The first echo is more than ``late_hz`` above the plasma frequency at the
    spacecraft: the sounding frequencies between were not returned as a trace.
``flat``
    Four traced points over which the virtual range grows by less than
    ``slope_m_per_hz`` (a Theil-Sen slope), or falls.  Over a smooth layer it grows
    by tens of kilometres per megahertz.
``non_positive_lamina``
    The lamination formed a layer of no thickness or less.

:func:`screen_depletion` withholds the levels from the first affected sounding
down, since nothing under a crossing has a starting height, and writes
``flags["depletion"]``.  It is composed after L4 behind the campaign's
``depletion`` block, off by default.  With ``reader: second`` in that block the
signatures are judged on a second reading of the soundings
(:mod:`tss.l3_signal.second_reading`), which the inversion does not use.  What it catches and misses on a synthetic
set is in ``docs/depletion.md`` (study ``wp6_depletion``): weak or narrow
traces give no signature, so a clean flag is not proof of a smooth layer.

Why the classical method fails here
------------------------------------
:mod:`tss.l4_retrieval.lamination` assumes two things that an equatorial plasma
bubble breaks at once.

It assumes the profile is monotonic, density increasing all the way down from
the spacecraft to the F2 peak.  Inside a depletion the density falls with
depth over some interval, and a sounding frequency that would have reflected
inside that interval passes through it instead and reflects deeper.  The
lamination has no lamina to put the interval in.  What it produces is a
thickness for the lamina that spans the depletion, and that thickness is wrong
in a way that displaces every height beneath it, because the inversion
accumulates downward.

It also assumes every echo came from directly below.  A depletion has steep
walls, and a wall returns energy from a direction that is not straight down, at
a shorter slant range than a vertical echo of the same delay.  On the ionogram
that appears as a second trace above the vertical one, and a trace extractor
that takes the first leading edge will take the wall return.  That geometry is
:mod:`tss.l1_propagation.offvertical` and it is a stub for the same reason.

The failure mode is the dangerous kind.  The inversion does not raise, does not
return NaN and does not produce anything obviously wrong.  It returns a smooth
plausible profile that is displaced, and the displacement is largest exactly
where the science is.

What would have to exist first
-------------------------------
1.  An L0 depletion model, planned as ``src/tss/l0_ionosphere/bubbles.py``.
    There is nothing to invert across until there is something to fly past.
2.  The off-vertical echo geometry of :mod:`tss.l1_propagation.offvertical`,
    which needs the ray-traced L1 tier of WP2.
3.  Arrival angle from the vector receive of :mod:`tss.l3_signal.vector`,
    WP11, if the detection of an off-vertical echo is to be made from the
    measurement rather than from a model.  If it is, then this work depends on
    C5 and it moves from goal level to conditional on another goal.

Open questions
--------------
* **Detect or model.**  Detecting a depletion crossing from the ionogram alone
  means recognising a signature in the trace, and the signature is not
  established.  Modelling one means assuming a bubble geometry and fitting it,
  which answers a different question.
* **Reject or ingest.**  Rejecting the affected frequencies loses the crossing,
  which is the science case for looking at bubbles at all.  Ingesting them
  corrupts the profile below.  A third option, inverting the profile above and
  below the crossing separately and leaving the crossing unretrieved with a
  stated gap, is probably the honest one, and it costs the continuity that the
  downward accumulation depends on.
* **What a retrieved profile through a depletion even means.**  A vertical
  profile is a fiction inside a structure whose horizontal scale is comparable
  to the sounding geometry.  The retrieval might have to return something other
  than a one-dimensional profile, and :class:`~tss.interfaces.DensityProfile`
  cannot represent that.  If it does, the interface changes, and that is worth
  knowing before WP10 rather than during it.

Raises
------
NotImplementedError
    :func:`invert_across_depletion`, and :func:`detect_depletion_crossing` with ``aoa_threshold_deg``, raise it
    (WP10).  The trace-signature detector and :func:`screen_depletion` are implemented and used (WP6; code
    review B-M02).
"""

from __future__ import annotations

from dataclasses import replace
from typing import Any

import numpy as np

from tss.constants import plasma_frequency
from tss.interfaces import DensityProfile, Ionogram, PlatformState

__all__ = [
    "LATE_HZ",
    "SLOPE_M_PER_HZ",
    "detect_depletion_crossing",
    "invert_across_depletion",
    "screen_depletion",
    "segment_trace",
    "trace_signatures",
]

LATE_HZ = 3.5e5
"""A first echo this far above the plasma frequency at the spacecraft is late, Hz."""
SLOPE_M_PER_HZ = 0.010
"""Virtual range growing more slowly than this is flat, m per Hz (10 km per MHz).

Both thresholds were set on the development set of ``wp6_depletion`` to keep the
false alarms near 5 % (``docs/depletion.md``)."""
_WINDOW = 4
_STEP_OVER_MEDIAN = 3.0

_MESSAGE = (
    "WP10: inversion across a depletion crossing is not implemented.  It is goal "
    "level and it depends on the L0 depletion model, the off-vertical geometry of "
    "tss.l1_propagation.offvertical and, for a measured rather than modelled "
    "detection, the vector receive of tss.l3_signal.vector.  WP6 detects a crossing "
    "and withholds what lies under it (screen_depletion); it does not invert across "
    "one.  See docs/work-packages.md row WP10."
)


def _theil_sen(x: np.ndarray, y: np.ndarray) -> float:
    i, j = np.triu_indices(x.size, 1)
    return float(np.median((y[j] - y[i]) / (x[j] - x[i])))


def trace_signatures(
    freq_hz: np.ndarray,
    range_m: np.ndarray,
    *,
    f0_hz: float | None,
    late_hz: float = LATE_HZ,
    slope_m_per_hz: float = SLOPE_M_PER_HZ,
    window: int = _WINDOW,
) -> dict[str, Any]:
    """The signatures of a crossing in one trace.

    ``range_m`` is NaN where no echo was traced.  ``first_affected`` is the column
    from which the trace cannot be trusted, ``None`` when nothing was found.  A late
    start spoils the whole trace.  A flat stretch spoils it from the step before it,
    where one stands out (more than three times the median increment), and
    otherwise wholly.  ``late_by_hz`` and ``min_slope_m_per_hz`` are the two
    measures themselves, NaN where the trace is too short (or ``f0_hz`` unknown).
    """
    f = np.asarray(freq_hz, dtype=float)
    r = np.asarray(range_m, dtype=float)
    idx = np.flatnonzero(np.isfinite(r))
    found: list[str] = []
    first: list[int] = []
    late_by = float(f[idx[0]] - float(f0_hz)) if idx.size and f0_hz is not None else float("nan")
    n = int(window)
    slopes = [_theil_sen(f[w], r[w]) for w in (idx[k : k + n] for k in range(idx.size - n + 1))]
    if late_by > float(late_hz):
        found.append("late_start")
        first.append(int(idx[0]))
    for k, slope in enumerate(slopes):
        if slope < float(slope_m_per_hz):
            found.append("flat")
            start = int(idx[0])
            steps = np.diff(r[idx[: k + 1]])
            if steps.size:
                j = int(np.argmax(steps))
                if steps[j] > _STEP_OVER_MEDIAN * max(float(np.median(np.diff(r[idx]))), 0.0):
                    start = int(idx[j + 1])
            first.append(start)
            break
    return {"detected": bool(found), "signatures": found, "first_affected": min(first) if first else None,
            "late_by_hz": late_by, "min_slope_m_per_hz": min(slopes) if slopes else float("nan")}


def _column(ionogram: Ionogram, mode_index: int) -> np.ndarray:
    r = np.asarray(ionogram.virtual_range_m, dtype=float)
    return r[:, int(mode_index)] if r.ndim == 2 else r


def detect_depletion_crossing(
    ionogram: Ionogram,
    *,
    aoa_threshold_deg: float | None = None,
    f0_hz: float | None = None,
    late_hz: float = LATE_HZ,
    slope_m_per_hz: float = SLOPE_M_PER_HZ,
    mode_index: int = 0,
) -> np.ndarray:
    """Boolean mask, one per column, of the trace points a depletion spoils.

    ``f0_hz`` is the plasma frequency at the spacecraft; by default the tracker's
    prior where the ionogram carries one, and without it a late start is not judged.
    Arrival angle is not used.

    Raises
    ------
    NotImplementedError
        With ``aoa_threshold_deg``: detection by arrival angle is WP10.
    """
    if aoa_threshold_deg is not None:
        raise NotImplementedError(_MESSAGE)
    if f0_hz is None:
        prior = (((ionogram.flags or {}).get("tracker") or {}).get("priors") or {}).get("f_n_hz")
        f0_hz = float(prior) if isinstance(prior, (int, float)) else None
    r = _column(ionogram, mode_index)
    got = trace_signatures(ionogram.freq_hz, r, f0_hz=f0_hz, late_hz=late_hz, slope_m_per_hz=slope_m_per_hz)
    mask = np.zeros(r.shape, dtype=bool)
    if got["first_affected"] is not None:
        mask[got["first_affected"] :] = True
    return mask & np.isfinite(r)


def segment_trace(
    ionogram: Ionogram,
    affected: np.ndarray,
    *,
    mode_index: int = 0,
) -> list[tuple[int, int]]:
    """The runs of traced points the classical method can invert, as column ranges.

    ``(start, stop)`` pairs, ``stop`` exclusive, split where an affected point lies.
    Only the run that starts under the spacecraft has a starting height.
    """
    r = _column(ionogram, mode_index)
    bad = np.asarray(affected, dtype=bool)
    out: list[tuple[int, int]] = []
    open_run: list[int] = []
    for i in np.flatnonzero(np.isfinite(r)):
        if bad[i]:
            if open_run:
                out.append((open_run[0], open_run[-1] + 1))
                open_run = []
        else:
            open_run.append(int(i))
    if open_run:
        out.append((open_run[0], open_run[-1] + 1))
    return out


def screen_depletion(
    profile: DensityProfile,
    ionogram: Ionogram,
    *,
    late_hz: float = LATE_HZ,
    slope_m_per_hz: float = SLOPE_M_PER_HZ,
    mode_index: int = 0,
    window: int = _WINDOW,
    reading: np.ndarray | None = None,
) -> DensityProfile:
    """The profile with the levels a crossing spoils withheld, and ``flags["depletion"]``.

    The levels kept are those whose plasma frequency is below the first affected
    sounding; the spacecraft's own point is always among them.  A profile with no
    trace is returned as it is.

    ``reading`` is a range per sounding to judge in place of the ionogram's own trace (the second reading of
    :mod:`tss.l3_signal.second_reading`); the profile's levels are still those inverted from the ionogram.
    """
    flags = dict(profile.flags or {})
    if flags.get("no_trace") or np.size(profile.alt_m) == 0:
        return profile
    f0 = flags.get("start_plasma_hz")
    r = _column(ionogram, mode_index) if reading is None else np.asarray(reading, dtype=float)
    got = trace_signatures(ionogram.freq_hz, r, f0_hz=f0, late_hz=late_hz, slope_m_per_hz=slope_m_per_hz,
                           window=window)
    signatures, first = list(got["signatures"]), got["first_affected"]
    traced = np.flatnonzero(np.isfinite(r))
    if int(flags.get("n_nonpositive_laminae", 0) or 0) > 0 and traced.size:
        signatures.append("non_positive_lamina")
        first = int(traced[0])
    if reading is not None and first is not None and traced.size and first <= traced[0]:
        # Everything read is suspect.  The levels were inverted from the trace, which may start lower than the
        # reading does, so withhold from the trace's own first sounding.
        own = np.flatnonzero(np.isfinite(_column(ionogram, mode_index)))
        if own.size:
            first = int(min(first, own[0]))
    record: dict[str, Any] = {
        "detected": bool(signatures), "signatures": signatures, "affected_from_hz": None, "withheld_levels": 0,
        "late_hz": float(late_hz), "slope_m_per_hz": float(slope_m_per_hz), "window": int(window),
        "reading": "trace" if reading is None else "second",
    }
    if not signatures or first is None:
        flags["depletion"] = record
        return replace(profile, flags=flags)

    f_first = float(np.asarray(ionogram.freq_hz, dtype=float)[first])
    n = int(np.size(profile.alt_m))
    keep = plasma_frequency(np.asarray(profile.ne, dtype=float)) < f_first * (1.0 - 1.0e-6)
    record.update(affected_from_hz=f_first, withheld_levels=int(n - np.count_nonzero(keep)),
                  gap="nothing below the last level kept: no starting height under a crossing")

    def cut(a: Any) -> Any:
        return None if a is None else np.asarray(a)[keep]

    if flags.get("bias_budget_levels_m"):
        flags["bias_budget_levels_m"] = {k: np.asarray(v)[keep].tolist()
                                         for k, v in flags["bias_budget_levels_m"].items()}
    if flags.get("alt_sigma_total_m") is not None:
        flags["alt_sigma_total_m"] = np.asarray(flags["alt_sigma_total_m"])[keep].tolist()
    unc = flags.get("uncertainty")
    if isinstance(unc, dict) and isinstance(unc.get("sigma_terms_m"), dict):
        # the per-level terms of the budget follow the levels (code review B-M02)
        n_all = int(keep.size)
        unc = dict(unc)
        unc["sigma_terms_m"] = {k: (np.asarray(v)[keep].tolist() if np.asarray(v).shape == (n_all,) else v)
                                for k, v in unc["sigma_terms_m"].items()}
        flags["uncertainty"] = unc
    alt = np.asarray(profile.alt_m)[keep]
    flags["lowest_retrieved_alt_m"] = float(np.min(alt)) if alt.size else float("nan")
    flags["depletion"] = record
    cov = profile.alt_cov_m2
    return replace(profile, alt_m=alt, ne=cut(profile.ne), ne_sigma=cut(profile.ne_sigma),
                   alt_sigma_m=cut(profile.alt_sigma_m),
                   alt_cov_m2=None if cov is None else np.asarray(cov)[np.ix_(keep, keep)], flags=flags)


def invert_across_depletion(
    ionogram: Ionogram,
    platform: PlatformState,
) -> DensityProfile:
    """Retrieve a profile through a depletion crossing.  Not implemented.

    Raises
    ------
    NotImplementedError
        Always.  WP10.
    """
    del ionogram, platform
    raise NotImplementedError(_MESSAGE)
