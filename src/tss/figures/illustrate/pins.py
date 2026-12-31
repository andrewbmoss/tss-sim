"""Layer: support
WP: WP8
Claims: C3
Status: implemented
Requirements: SCI-15, SCI-23, MIS-10

The few pinned numbers that the illustrative figures print, read from the pins and not typed.

The route-one, route-two and depletion-wall results are the ones drawn in the "at a glance" chapter (``glance_c3_drift``); the readers are the
same functions, so an illustrative caption and that figure cannot disagree.  Each function returns plain numbers and the list of pin paths to
name at the foot of the drawing.
"""

from __future__ import annotations

from typing import Any

from tss.figures.glance_limits import (
    _R1_BUDGET,
    _WALLS_500,
    _WALLS_900,
    _WALLS_EXIT_500,
    SCI15_GOAL_MPS,
    SCI15_THRESHOLD_MPS,
    SCI23_GOAL_MPS,
    SCI23_THRESHOLD_MPS,
    route_one_points,
    route_two_cases,
    walls_scatter,
)
from tss.figures.glance_perf import _SD_ROUTE_TWO, _csv, _json

__all__ = ["route_one", "route_two", "walls", "SCI15_GOAL_MPS", "SCI15_THRESHOLD_MPS", "SCI23_GOAL_MPS", "SCI23_THRESHOLD_MPS"]


def route_one() -> dict[str, Any]:
    """Route one at 500 km: the RMS of the jointly fitted drift for each frequency and coherence time, and the worst of them (m/s)."""
    pts = route_one_points(_csv(_R1_BUDGET))
    return {"points": pts, "worst_rms": max(p["rms"] for p in pts), "pins": [_R1_BUDGET]}


def route_two() -> dict[str, Any]:
    """Route two at 500 km: the robust scatter of the vertical drift of the main (shift) case at each interval, in min and m/s."""
    cases = route_two_cases(_json(_SD_ROUTE_TWO)["summary"])
    return {"shift": cases["shift"], "pins": [_SD_ROUTE_TWO]}


def walls(dt_min: float = 8.7) -> dict[str, Any]:
    """The depletion walls: scatter of the drift from the entry edge and from the mean of both edges at 500 km, and at 900 km for the antennas."""
    entry = dict(walls_scatter(_csv(_WALLS_500), rule="change"))
    both = dict(walls_scatter(_csv(_WALLS_EXIT_500), rule=None, estimator="mean"))
    at900 = {label: dict(walls_scatter(_csv(rel), rule="change")) for label, rel in _WALLS_900}
    return {"entry_500": entry, "both_500": both, "entry_900": at900, "pins": [_WALLS_500, _WALLS_EXIT_500, *(p for _, p in _WALLS_900)]}
