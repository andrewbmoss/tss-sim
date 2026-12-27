"""Layer: L3
WP: WP2, WP10
Claims: C2
Status: implemented (single-antenna trace-consistency flag, INS-16 threshold; measured on simulated traces only)
Requirements: SCI-25, INS-16

The off-vertical flag of INS-16 at threshold: a profile is marked suspect from the behaviour of its own trace, with one
receive antenna.  Rev H says "range discontinuities and shape anomalies"; this module turns that into three rules, each
physical and none tuned on a result.

``jump``
    The ordinary trace steps by more than 45 km and more than three times the local median step
    (:func:`tss.l3_signal.ox_jumps.find_jumps`).  Two echoes at one frequency, one of which is not the vertical one, make
    a tracker hop between them.
    Revision 2: a jump whose later sample is one of the last ``CUSP_SAMPLES`` traced samples is ignored.  The group
    range of a vertical echo rises steeply as the frequency approaches the layer's critical frequency, so a step there is
    the cusp of the ordinary trace.  Revision 1 had no such exclusion and fired on 9 of 18 level cases, all at the cusp
    (study ``oblique_a3``, 26 December 2026, 23:00 UTC run), so the false-alarm rate of revision 1 is not a measure of
    revision 2.  Revision 2 is scored on seeds the revision was not made from.
``falling``
    The ordinary trace's virtual range falls by more than ``fall_m`` over ``fall_samples`` successive traced samples as the
    frequency rises.  The group range of a vertical echo from a monotone profile never falls with frequency, but the
    wall echo of :mod:`tss.l1_propagation.offvertical` does, in the lower half of its band.
``nonpositive``
    The lamination found a layer of non-positive thickness (``profile.flags["n_nonpositive_laminae"]``), which a
    trace that is not a vertical echo of a monotone profile can produce.

What the flag cannot do, stated so that a rate is not read further than it goes.  It sees only what the tracker passes on.
If the tracker never follows the off-vertical echo, the trace is clean, the flag is quiet and the profile is not
contaminated: that is a correct negative.  If the tracker follows it smoothly, with no jump and no fall, the flag is quiet
and the profile is contaminated: that is a miss, and the study that scores this module counts it.  The goal of SCI-25,
discrimination by arrival angle, needs the vector receive of WP11 and is not here.
"""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

import numpy as np

__all__ = ["CUSP_SAMPLES", "FALL_M", "FALL_SAMPLES", "off_vertical_flag"]

#: Last traced samples, at the layer's critical frequency, where a step in range is the cusp of the ordinary trace.
CUSP_SAMPLES = 3
#: Fall of virtual range that counts as a falling trace: three of the tracker's 15 km cells.
FALL_M = 45.0e3
#: Successive traced samples over which the fall is taken.
FALL_SAMPLES = 3


def off_vertical_flag(
    freq_hz: np.ndarray,
    range_o_m: np.ndarray,
    *,
    profile_flags: Mapping[str, Any] | None = None,
    fall_m: float = FALL_M,
    fall_samples: int = FALL_SAMPLES,
    cusp_samples: int = CUSP_SAMPLES,
) -> dict[str, Any]:
    """The INS-16 flag for one ionogram and its retrieved profile.

    ``range_o_m`` is the traced ordinary virtual range (NaN where none).  Returns ``flag`` (bool), ``signatures`` (the
    rules that fired, in the order jump, falling, nonpositive) and ``first_affected_hz`` (the frequency of the first
    sample a rule points at, ``None`` when none fired).
    """
    from tss.l3_signal.ox_jumps import find_jumps

    f = np.asarray(freq_hz, dtype=float)
    r = np.asarray(range_o_m, dtype=float)
    order = np.argsort(f)
    f, r = f[order], r[order]
    idx = np.flatnonzero(np.isfinite(r))
    fired: list[str] = []
    first: list[float] = []

    if int(cusp_samples) <= 0 or idx.size == 0:
        cusp_start = f.size
    else:
        cusp_start = idx[-min(int(cusp_samples), idx.size)]
    jumps = [j for j in find_jumps(r) if j[1] < cusp_start]
    if jumps:
        fired.append("jump")
        first.append(float(f[jumps[0][1]]))

    k = max(int(fall_samples), 2)
    for j in range(idx.size - k + 1):
        w = idx[j: j + k]
        if np.all(np.diff(r[w]) < 0.0) and r[w[0]] - r[w[-1]] > float(fall_m):
            fired.append("falling")
            first.append(float(f[w[0]]))
            break

    if profile_flags and int(profile_flags.get("n_nonpositive_laminae", 0) or 0) > 0:
        fired.append("nonpositive")
        first.append(float(f[idx[0]]) if idx.size else float("nan"))

    return {"flag": bool(fired), "signatures": fired, "first_affected_hz": min(first) if first else None}
