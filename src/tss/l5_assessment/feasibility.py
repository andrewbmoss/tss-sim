"""Layer: L5
WP: WP7
Claims: C1, C2
Status: partial
Requirements: INS-01a, INS-05, INS-10, INS-14, SCI-05, SCI-07, SCI-09

Feasibility of a configuration, per cell of the WP7 grid.  Written to the design note
``Plans/WP7_design_note.md`` of the Dissertation repository (approved by Andrew on 24 December 2026).

The module answers the three questions the stub left open:

1.  **What counts as feasible when a requirement is not evaluated.**  The requirement subset is fixed
    here as :data:`SUBSET`, the 27 scored requirements of Rev H, in the five groups of the note
    (:data:`GROUPS`), and its hash is :func:`subset_hash`.  A cell is labelled "closes" only when every
    in-scope requirement was evaluated (:func:`cell_label`).  Otherwise the label says "where evaluated".
2.  **How configurations share an axis.**  They do not.  A cell is one named instrument
    (:class:`CellSpec`), every row carries its name, and a surface (:func:`feasibility_surface`) is one
    panel of orbit class, solar level and sweep, in altitude against antenna length.
3.  **Which axes a surface shows.**  Altitude against antenna length.  Power, dwell and sky level are
    slices about the governing cell (:func:`grid_slices`) and are not surfaces.

Verdicts.  The four verdicts of :data:`tss.l5_assessment.base.VERDICTS` are kept.  A distribution
requirement (SCI-05, SCI-07) is scored from the shares of scenes at threshold and at goal against the bar of
INS-01a, 95 per cent for threshold and 99 per cent for goal, with a Wilson interval, and carries a
``marginal`` flag when the interval holds the bar (:func:`share_verdict`).  The sweep must also cover the
bar share of the orbit class's samples, which is the band-edge sampler's number and not the chain's
(:func:`two_step_verdict`).  Until that number is supplied the verdict is ``not_evaluated`` and the
second step is reported beside it.

Logged requirements.  INS-10, SCI-01 and SCI-18 have their own threshold and goal values, and Andrew decided
on 24 December 2026 that the grid logs their statistics and does not pass or fail them on a share
(:data:`LOGGED_REQUIREMENTS`).  A record of such a requirement carries ``scored: False``, the scenes at each
of its own values with Wilson intervals, and the spread of the achieved value (:func:`logged_statistics`).
:func:`cell_label` leaves it out of the label and lists it under ``logged``.

Nothing here runs the chain.  :mod:`tss.studies.trade_space` does that and hands the records here.
"""

from __future__ import annotations

import hashlib
import itertools
import math
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass
from typing import Any

import numpy as np

from tss.interfaces import Assessment

__all__ = [
    "GROUPS", "SUBSET", "BAR_THRESHOLD", "BAR_GOAL", "CellSpec", "subset_hash", "group_of", "source_of",
    "scope_of", "evaluable_in_sweep", "wilson_interval", "share_verdict", "two_step_verdict", "cell_name",
    "grid_cells", "grid_slices", "count_runs", "cell_label", "relative_margin", "feasible_mask",
    "binding_requirement", "feasibility_surface", "LOGGED_REQUIREMENTS", "DISTRIBUTION_REQUIREMENTS", "is_scored",
    "logged_statistics", "weighted_counts",
]

# -- the subset -----------------------------------------------------------------------------------

GROUPS: dict[str, tuple[str, ...]] = {
    "A": ("INS-01a", "INS-01b", "INS-02", "INS-03", "INS-04", "INS-05", "INS-07", "INS-10", "INS-14",
          "SCI-01", "SCI-05", "SCI-07", "SCI-09", "SCI-18"),
    "C": ("SCI-15", "SCI-23", "INS-09", "INS-15", "INS-26"),
    "D": ("INS-11", "INS-23", "INS-24", "INS-29", "INS-30", "INS-31"),
    "E": ("INS-08", "INS-18"),
}
"""Group A: one chain run per scene.  C: carried from the WP5 pins.  D: carried from WP3 at 1 W.  E: outside
the dissertation boundary (C5, WP11).  Group B of the note (the orbit-class distributions) holds analysis
items and has no scored requirement."""

SUBSET: tuple[str, ...] = tuple(sorted(r for g in GROUPS.values() for r in g))
_SOURCE = {"A": "run", "C": "carried", "D": "carried", "E": "out"}
_GROUP = {r: g for g, ids in GROUPS.items() for r in ids}

BAR_THRESHOLD = 0.95
BAR_GOAL = 0.99
"""The share of scenes that must meet a distribution requirement: the 95 and 99 per cent of INS-01a."""

DISTRIBUTION_REQUIREMENTS: tuple[str, ...] = ("SCI-05", "SCI-07")
"""Scored from the shares of scenes against the 95 and 99 per cent bars, as INS-01a is."""

LOGGED_REQUIREMENTS: tuple[str, ...] = ("INS-10", "SCI-01", "SCI-18")
"""Scene-dependent requirements with their own threshold and goal, whose statistics are logged and which are
not passed or failed on a share (Andrew, 24 December 2026)."""


def is_scored(req_id: str) -> bool:
    """Whether a requirement gives a pass or fail to the label of a cell, as against being logged."""
    return req_id not in LOGGED_REQUIREMENTS

_A2_CLOSED_FORM = ("INS-02", "INS-03", "INS-07", "INS-14", "SCI-09")
"""The requirements that have a value for the A2 sweep without a chain result (design note, 3.3)."""

_RANK = {"fail": 0, "threshold": 1, "goal": 2}


def subset_hash() -> str:
    """SHA-256 of the sorted requirement IDs of :data:`SUBSET`, written into every manifest."""
    return hashlib.sha256("\n".join(SUBSET).encode("utf-8")).hexdigest()


def group_of(req_id: str) -> str:
    """The group letter of a requirement of the subset."""
    try:
        return _GROUP[req_id]
    except KeyError:
        raise KeyError(f"{req_id!r} is not in the WP7 subset of {len(SUBSET)} requirements") from None


def source_of(req_id: str) -> str:
    """Where the number comes from: ``run``, ``carried`` or ``out``."""
    return _SOURCE[group_of(req_id)]


def scope_of(req_id: str, *, orbit_class: str) -> tuple[str, str]:
    """``("in", "")`` or ``("out", reason)`` for a requirement in a cell of this orbit class."""
    if group_of(req_id) == "E":
        return "out", "goal-level C5 requirement, WP11, outside the dissertation boundary"
    if req_id == "SCI-23" and orbit_class == "O1":
        return "out", "SCI-23 is stated for O2 and O3, the zonal drift is cross-track in O1 (Rev H 5.5)"
    return "in", ""


def evaluable_in_sweep(req_id: str, sweep: str) -> bool:
    """Whether a value exists for this requirement with this sweep.  A1 has the chain, A2 has closed forms only."""
    return sweep == "A1" or req_id in _A2_CLOSED_FORM


# -- shares ---------------------------------------------------------------------------------------


def wilson_interval(k: float, n: float, z: float = 1.96) -> tuple[float, float]:
    """The Wilson score interval of a share ``k`` of ``n`` (95 per cent at the default ``z``)."""
    if n <= 0:
        return (float("nan"), float("nan"))
    p = k / n
    d = 1.0 + z * z / n
    centre = (p + z * z / (2 * n)) / d
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return (max(0.0, centre - half), min(1.0, centre + half))


def weighted_counts(verdicts: Sequence[str], weights: Sequence[float]) -> tuple[float, float, float]:
    """``(k_threshold, k_goal, n)`` of a weighted set of scenes, for :func:`share_verdict`.

    The scenes of a stratified set stand for the probability of their stratum (the weights of
    :mod:`tss.studies.trade_scenes`), so the share is the weighted share.  The Wilson interval needs a count, so the
    weighted share is returned as ``share * n_eff`` of ``n_eff = (sum w)^2 / sum w^2`` (Kish's effective sample size,
    which is the number of scenes when the weights are equal).  ``not_evaluated`` scenes are left out.
    """
    v = [str(x) for x in verdicts]
    w = np.asarray(weights, dtype=float)
    if len(v) != w.size:
        raise ValueError("one weight per verdict")
    keep = np.array([x != "not_evaluated" for x in v], dtype=bool) & np.isfinite(w) & (w > 0.0)
    if not keep.any():
        return 0.0, 0.0, 0.0
    w = w[keep]
    vv = [x for x, k in zip(v, keep, strict=True) if k]
    n_eff = float(w.sum() ** 2 / np.sum(w**2))
    share_t = float(np.sum(w[[x in ("threshold", "goal") for x in vv]]) / w.sum())
    share_g = float(np.sum(w[[x == "goal" for x in vv]]) / w.sum())
    return share_t * n_eff, share_g * n_eff, n_eff


def share_verdict(k_threshold: float, k_goal: float, n: float, *, bar_threshold: float = BAR_THRESHOLD,
                  bar_goal: float = BAR_GOAL) -> dict[str, Any]:
    """The verdict of a distribution requirement from the shares of scenes that met it.

    ``k_threshold`` counts the scenes at threshold or better and ``k_goal`` those at goal, out of ``n``.
    ``marginal`` is true when the Wilson interval of the share that decides the label, or of the one just
    above it, holds its bar.  The verdict is never rounded either way for that reason.
    """
    if n <= 0:
        return {"verdict": "not_evaluated", "n": 0, "share_threshold": float("nan"), "share_goal": float("nan"),
                "ci_threshold": (float("nan"), float("nan")), "ci_goal": (float("nan"), float("nan")),
                "marginal": False}
    if not -1e-9 <= k_goal <= k_threshold + 1e-9 <= n + 2e-9:
        raise ValueError(f"need 0 <= k_goal <= k_threshold <= n, got {k_goal}, {k_threshold}, {n}")
    s_t, s_g = k_threshold / n, k_goal / n
    ci_t, ci_g = wilson_interval(k_threshold, n), wilson_interval(k_goal, n)
    verdict = "goal" if s_g >= bar_goal else "threshold" if s_t >= bar_threshold else "fail"
    straddles_t = ci_t[0] < bar_threshold <= ci_t[1]
    straddles_g = ci_g[0] < bar_goal <= ci_g[1]
    marginal = {"fail": straddles_t, "threshold": straddles_t or straddles_g, "goal": straddles_g}[verdict]
    return {"verdict": verdict, "n": float(n) if n != int(n) else int(n), "share_threshold": s_t, "share_goal": s_g, "ci_threshold": ci_t,
            "ci_goal": ci_g, "marginal": bool(marginal)}


def two_step_verdict(covered: tuple[int, int] | None, passed: tuple[int, int, int], *,
                     bar_threshold: float = BAR_THRESHOLD, bar_goal: float = BAR_GOAL) -> dict[str, Any]:
    """Coverage of the orbit class's samples by the sweep, then the share of covered scenes that pass.

    ``covered`` is ``(k, n)``, the samples of the orbit class whose plasma frequency at the spacecraft is
    above the band edge, from the band-edge sampler.  ``passed`` is ``(k_threshold, k_goal, n)`` over the
    scenes where the retrieval starts.  ``covered=None`` gives ``not_evaluated``, with the second step shown.
    """
    step2 = share_verdict(*passed, bar_threshold=bar_threshold, bar_goal=bar_goal)
    out: dict[str, Any] = {"step2": step2, "step1": None}
    if covered is None:
        out.update(verdict="not_evaluated", marginal=step2["marginal"],
                   reason="coverage of the orbit class's samples not supplied")
        return out
    k, n = covered
    step1 = share_verdict(k, k, n, bar_threshold=bar_threshold, bar_goal=bar_goal)
    out["step1"] = step1
    if "not_evaluated" in (step1["verdict"], step2["verdict"]):
        out.update(verdict="not_evaluated", marginal=False, reason="no samples")
        return out
    lowest = min((step1["verdict"], step2["verdict"]), key=_RANK.__getitem__)
    out.update(verdict=lowest, marginal=bool(step1["marginal"] or step2["marginal"]),
               product=(k / n) * step2["share_threshold"])
    return out


def logged_statistics(verdicts: Sequence[str], achieved: Sequence[float] = (), margins: Sequence[float] = (),
                      ) -> dict[str, Any]:
    """The statistics of a logged requirement over scenes: counts at each of its own values and the spread.

    ``verdicts`` are the per-scene verdicts against the requirement's own threshold and goal, with the
    ``not_evaluated`` ones already removed.  No verdict is formed from them.  Shares carry Wilson 95 per cent
    intervals.  ``achieved`` and ``margins`` give the minimum, 5th percentile, median, 95th percentile and
    maximum, each omitted when it is not supplied.
    """
    n = len(verdicts)
    k_g = sum(v == "goal" for v in verdicts)
    k_t = sum(v in ("threshold", "goal") for v in verdicts)
    out: dict[str, Any] = {"n": n, "n_fail": n - k_t, "n_threshold": k_t - k_g, "n_goal": k_g}
    if n:
        out.update(share_threshold=k_t / n, share_goal=k_g / n, ci_threshold=wilson_interval(k_t, n),
                   ci_goal=wilson_interval(k_g, n))
    for name, vals in (("achieved", achieved), ("margin", margins)):
        v = np.asarray([x for x in vals if x is not None and np.isfinite(x)], dtype=float)
        if v.size:
            lo, p05, med, p95, hi = (float(x) for x in np.percentile(v, [0, 5, 50, 95, 100]))
            out.update({f"{name}_min": lo, f"{name}_p05": p05, f"{name}_median": med, f"{name}_p95": p95,
                        f"{name}_max": hi})
    return out


# -- the grid -------------------------------------------------------------------------------------


@dataclass(frozen=True)
class CellSpec:
    """One named instrument: every axis of the grid, and the name every result carries."""

    altitude_km: int
    antenna_length_m: int
    orbit_class: str
    solar: str
    sweep: str = "A1"
    power_w: float = 1.0
    dwell_s: float = 0.0268
    sky_k: float | None = None

    @property
    def name(self) -> str:
        return cell_name(self)

    def as_dict(self) -> dict[str, Any]:
        return {"cell": self.name, "altitude_km": self.altitude_km, "antenna_length_m": self.antenna_length_m,
                "orbit_class": self.orbit_class, "solar": self.solar, "sweep": self.sweep,
                "power_w": self.power_w, "dwell_ms": round(self.dwell_s * 1e3, 3), "sky_k": self.sky_k}


def cell_name(c: CellSpec) -> str:
    """``wp7_a1_900km_20m_o1_min``, with a suffix for each axis off its default (power, dwell, sky)."""
    name = f"wp7_{c.sweep.lower()}_{c.altitude_km}km_{c.antenna_length_m}m_{c.orbit_class.lower()}_{c.solar}"
    if c.power_w != 1.0:
        name += f"_p{c.power_w:g}w"
    if abs(c.dwell_s - 0.0268) > 1e-9:
        name += f"_d{c.dwell_s * 1e3:g}ms"
    if c.sky_k is not None:
        name += f"_sky{c.sky_k:.0e}k".replace("+", "")
    return name


def configuration_name(c: CellSpec) -> str:
    """The file name under ``config/configurations`` that holds the orbit and antenna of a cell."""
    return f"wp7_{c.sweep.lower()}_{c.altitude_km}km_{c.antenna_length_m}m_{c.orbit_class.lower()}"


def grid_cells(grid: Mapping[str, Any]) -> list[CellSpec]:
    """The crossed cells of ``grid``: altitude, antenna length, orbit class and solar level, for one sweep."""
    sweep = str(grid.get("sweep", "A1"))
    return [CellSpec(int(h), int(a), str(o), str(s), sweep)
            for o, s, h, a in itertools.product(grid["orbit_classes"], grid["solar"], grid["altitudes_km"],
                                                grid["antenna_lengths_m"])]


def grid_slices(grid: Mapping[str, Any]) -> list[CellSpec]:
    """The one-factor slices about the governing cell, at each antenna length the slices name."""
    gov = grid["governing"]
    base = dict(altitude_km=int(gov["altitude_km"]), orbit_class=str(gov["orbit_class"]), solar=str(gov["solar"]))
    out: list[CellSpec] = []
    sl = grid.get("slices", {})
    for a in sl.get("antenna_lengths_m", []):
        for p in sl.get("power_w", []):
            out.append(CellSpec(antenna_length_m=int(a), power_w=float(p), **base))
        for d in sl.get("dwell_s", []):
            out.append(CellSpec(antenna_length_m=int(a), dwell_s=float(d), **base))
        for k in sl.get("sky_k", []):
            out.append(CellSpec(antenna_length_m=int(a), sky_k=float(k), **base))
    # the governing value of each axis is the crossed cell itself, so it is not a slice
    return [c for c in out if c != CellSpec(c.altitude_km, c.antenna_length_m, c.orbit_class, c.solar)]


def count_runs(grid: Mapping[str, Any]) -> dict[str, int]:
    """Chain runs of the grid in the design note's arithmetic (section 7)."""
    runs = grid["runs"]
    crossed = len(grid_cells(grid))
    n_scene_sets = len(grid["altitudes_km"]) * len(grid["orbit_classes"]) * len(grid["solar"])
    n_alt_ant = len(grid["altitudes_km"]) * len(grid["antenna_lengths_m"])
    out = {
        "crossed_iri": n_scene_sets * len(grid["antenna_lengths_m"]) * int(runs["iri_scenes_per_set"]),
        "chapman": n_alt_ant * int(runs["chapman_runs_per_cell"]),
        "slices": len(grid_slices(grid)) * int(runs["iri_scenes_per_set"]),
    }
    out["crossed_cells"] = crossed
    out["total"] = out["crossed_iri"] + out["chapman"] + out["slices"]
    return out


# -- the label of a cell --------------------------------------------------------------------------


def relative_margin(record: Mapping[str, Any]) -> float:
    """The margin of a requirement record over its threshold, so that margins of different units compare.

    A record with no margin (a boolean requirement, or one not evaluated) is the worst, ``-inf``.
    """
    m = record.get("margin")
    if m is None:
        return float("-inf")
    thr = record.get("threshold")
    if isinstance(thr, (int, float)) and thr:
        return float(m) / abs(float(thr))
    return float(m)


#: The altitude of SCI-02's goal and the note its cells carry (design note, section 5): 45 to 65 per cent coverage at a deep
#: minimum is already a stated result, so the exceedance is expected and is not read as a finding.
GOAL_ALTITUDE_KM = 1400
GOAL_ALTITUDE_NOTE = "goal altitude, expected exceedance"


def cell_label(records: Mapping[str, Mapping[str, Any]], *, altitude_km: int | None = None) -> dict[str, Any]:
    """The label of a cell from its requirement records (``verdict``, ``scope``, ``margin``, ``marginal``).

    With ``altitude_km`` at :data:`GOAL_ALTITUDE_KM` the label ends with :data:`GOAL_ALTITUDE_NOTE` and the result
    carries it as ``note``.

    Records whose scope is ``out`` are not counted, and neither are the logged ones (``scored`` false),
    which are listed under ``logged``.  The label is the list of failing requirements, worst first, when any
    fails.  A cell with a scored requirement not evaluated never reads as closed.
    """
    inside = {k: v for k, v in records.items() if v.get("scope", "in") != "out"}
    logged = sorted(k for k, v in inside.items() if not v.get("scored", True))
    inside = {k: v for k, v in inside.items() if v.get("scored", True)}
    ver = {k: str(v.get("verdict", "not_evaluated")) for k, v in inside.items()}
    failing = sorted((k for k, v in ver.items() if v == "fail"), key=lambda k: relative_margin(inside[k]))
    unevaluated = sorted(k for k, v in ver.items() if v == "not_evaluated")
    n_in, n_eval = len(inside), len(inside) - len(unevaluated)
    if failing:
        label = "does not close"
    elif not inside:
        label = "nothing in scope"
    else:
        level = "goal" if all(v == "goal" for k, v in ver.items() if v != "not_evaluated") and n_eval else "threshold"
        label = f"closes at {level}" if not unevaluated else f"closes at {level} where evaluated ({n_eval} of {n_in})"
    # SCI-05 and SCI-07 cannot be scored where no coverage step exists (the Chapman cells): say so in the label rather than let
    # "closes where evaluated" read as if they had passed (the P3 sweep's Chapman labels did; WP7 follow-up, 27 December 2026).
    no_coverage = sorted(k for k in unevaluated if k in DISTRIBUTION_REQUIREMENTS
                         and "coverage" in str(inside[k].get("reason", "")))
    if no_coverage and not failing:
        label = f"{label}; not scored for {'/'.join(no_coverage)}: no coverage step"
    note = GOAL_ALTITUDE_NOTE if altitude_km is not None and int(altitude_km) == GOAL_ALTITUDE_KM else ""
    return {"label": f"{label}; {note}" if note else label, "failing": failing,
            "binding": failing[0] if failing else "", "n_in_scope": n_in, "n_evaluated": n_eval,
            "not_evaluated": unevaluated, "logged": logged, "note": note,
            "marginal": sorted(k for k, v in inside.items() if v.get("marginal"))}


# -- over Assessments -----------------------------------------------------------------------------


def _need_ids(required_ids: Sequence[str] | None) -> tuple[str, ...]:
    if required_ids is None:
        raise ValueError("required_ids must be given: a feasible region is defined against a stated subset of "
                         "requirements, and a default of all of them would grow as the codebase grows "
                         "(feasibility module docstring, question 1)")
    return tuple(required_ids)


def feasible_mask(assessments: Sequence[Assessment], *, level: str = "threshold",
                  required_ids: Sequence[str] | None = None) -> np.ndarray:
    """Which runs closed at ``level`` (``threshold`` or ``goal``) on every requirement of ``required_ids``.

    A requirement missing from an assessment, or not evaluated, does not close.
    """
    if level not in ("threshold", "goal"):
        raise ValueError(f"level must be threshold or goal, got {level!r}")
    ids = _need_ids(required_ids)
    ok = ("threshold", "goal") if level == "threshold" else ("goal",)
    return np.array([all((a.requirements.get(r) or {}).get("verdict") in ok for r in ids) for a in assessments],
                    dtype=bool)


def binding_requirement(assessments: Sequence[Assessment], *, required_ids: Sequence[str] | None = None) -> np.ndarray:
    """The failing requirement with the smallest relative margin in each assessment, ``""`` where none fails."""
    ids = _need_ids(required_ids)
    out = []
    for a in assessments:
        bad = [r for r in ids if (a.requirements.get(r) or {}).get("verdict") == "fail"]
        out.append(min(bad, key=lambda r: relative_margin(a.requirements[r])) if bad else "")
    return np.array(out, dtype=object)


def feasibility_surface(rows: Iterable[Mapping[str, Any]], *, x: str = "antenna_length_m",
                        y: str = "altitude_km", panel: Mapping[str, Any] | None = None) -> dict[str, Any]:
    """One panel of the cell table as a grid: label and binding requirement at each ``(y, x)``.

    ``rows`` are cell-table rows carrying ``label`` and ``binding`` with the axis columns.  ``panel`` selects
    the rows of one orbit class, solar level and sweep, so that cells of different instruments are never
    drawn on one surface.  A repeated ``(x, y)`` in the selection is an error and not an overwrite.
    """
    sel = [r for r in rows if all(r.get(k) == v for k, v in (panel or {}).items())]
    xs = sorted({r[x] for r in sel})
    ys = sorted({r[y] for r in sel})
    label = np.full((len(ys), len(xs)), "", dtype=object)
    binding = np.full((len(ys), len(xs)), "", dtype=object)
    for r in sel:
        i, j = ys.index(r[y]), xs.index(r[x])
        if label[i, j]:
            raise ValueError(f"two cells at {y}={r[y]}, {x}={r[x]} in one panel: select one orbit class, solar level and sweep")
        label[i, j], binding[i, j] = r["label"], r.get("binding", "")
    return {"x": x, "y": y, "x_values": xs, "y_values": ys, "label": label, "binding": binding,
            "panel": dict(panel or {})}
