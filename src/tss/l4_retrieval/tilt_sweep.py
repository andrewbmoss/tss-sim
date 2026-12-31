"""Layer: L4
WP: WP6
Claims: C2
Status: implemented
Requirements: SCI-07, SCI-18

The height sigma of the budget across the tilt of the isodensity surfaces, 0 to 10 degrees (WP6 close-out, Andrew, 26 December 2026).

WHY A SWEEP
-----------
The lateral bound of :mod:`tss.l4_retrieval.lateral_offset` is the offset of the reflection point times the tangent of the tilt of the
isodensity surfaces.  The tilt is not known for a given pass, so one value (1 deg, then 10 deg) hides how much the budget depends on it.
This module returns the budget at any tilt, so the performance of a configuration can be stated across the range of conditions that are
expected, and not at one point.

WHY NO CHAIN RUN IS NEEDED
--------------------------
The tilt does not enter the retrieval.  It enters only the unsigned term ``lateral_gradient``, which is ``|offset| tan(tilt)`` level by level,
and the total sigma is the random sigma and every bias term in quadrature (``flags["alt_sigma_total_m"]``).  A pinned ``wp6_budget`` run keeps
each level's random sigma, each bias term and the height error, and the lateral term was evaluated at a known tilt, so the offset of each level is
that term divided by the tangent of that tilt.  The total at any other tilt, and the coverage of the height error by it, follow exactly.  The
SCI-05 and SCI-07 verdicts do not depend on the tilt at all, since they are scored against truth and the term is a sigma.

THE EXPECTED CONDITIONS
-----------------------
:data:`EXPECTED_TILTS` lists the tilts to put on the axis, each with its source: the medium-scale travelling disturbances of the WP6 plan (0.5 to 3 deg,
up to 5 deg at the extreme) and the tilts of IRI's own horizontal gradients at the three latitudes of ``wp2_p1_iri3d_lateral`` (a monthly median model, one
date, so a spot check and not a survey).  None is a measurement of the tilt of a given pass.
"""

from __future__ import annotations

import math
from collections.abc import Mapping, Sequence
from typing import Any

import numpy as np

__all__ = ["EXPECTED_TILTS", "TILTS_DEG", "REFERENCE_TILT_DEG", "offsets_m", "sweep_cell", "tilt_for_ratio", "tilt_table", "sweep_folder"]

EXPECTED_TILTS: tuple[tuple[str, float, float, str], ...] = (
    ("travelling disturbances", 0.5, 3.0, "WP6 plan P4, after Reinisch et al. 2018 (Plans/project-notes/WP5/C3-research/route-one-tilt-map-and-irregularity-orientation.md)"),
    ("extreme disturbance", 3.0, 5.0, "the same notes: up to 5 deg at the extreme"),
    ("IRI gradients, 45 and 70 N", 1.7, 3.5, "wp2_p1_iri3d_lateral, one date, monthly median"),
    ("IRI gradients, 15 N", 5.4, 9.5, "wp2_p1_iri3d_lateral, one date, monthly median"),
)
"""``(label, low_deg, high_deg, source)``: the tilts to put on the axis of a plot against tilt."""

TILTS_DEG: tuple[float, ...] = (0.0, 0.5, 1.0, 2.0, 3.0, 4.0, 5.0, 6.0, 7.0, 8.0, 9.0, 10.0)
"""The tilts tabulated, degrees."""

REFERENCE_TILT_DEG = 10.0
"""The tilt at which the pinned ``wp6_budget`` run (``wp6_p6d_budget``) evaluated the lateral term."""

_QUANTILE = 90.0


def offsets_m(lateral_at_reference_m: Any, reference_tilt_deg: float = REFERENCE_TILT_DEG) -> np.ndarray:
    """The ordinary offset of each level on the ground, metres, from the lateral term evaluated at ``reference_tilt_deg``.

    A level with no value for the term (NaN: not evaluated) has no offset and adds nothing, as in the budget table.
    """
    t = math.tan(math.radians(float(reference_tilt_deg)))
    if not 0.0 < t < math.inf:
        raise ValueError(f"reference_tilt_deg must be in (0, 90); got {reference_tilt_deg}")
    return np.nan_to_num(np.asarray(lateral_at_reference_m, dtype=float)) / t


def _total(alt_sigma_m: np.ndarray, others_m: np.ndarray, offset_m: np.ndarray, tilt_deg: float) -> tuple[np.ndarray, np.ndarray]:
    lateral = np.abs(offset_m) * math.tan(math.radians(float(tilt_deg)))
    return lateral, np.sqrt(alt_sigma_m**2 + others_m + lateral**2)


def sweep_cell(
    alt_sigma_m: Any,
    other_terms_m: Mapping[str, Any],
    offset_m: Any,
    height_error_m: Any,
    tilts_deg: Sequence[float] = TILTS_DEG,
) -> list[dict[str, float]]:
    """The budget of one cell (a set of retrieved points) at each tilt.

    ``alt_sigma_m`` is the random sigma of each point, ``other_terms_m`` the bias terms other than the lateral one (each added to the total in
    quadrature, as :func:`tss.l4_retrieval.budget_tables.cell_row` does), ``offset_m`` from :func:`offsets_m` and ``height_error_m`` the
    height error at matched density.  Per tilt: the median and 90th percentile of the lateral term and of the total sigma, the total
    over the total at 0 deg (the median), and the share of points within 1 and 2 total sigma and beyond 3 (the SCI-18 statement, not scored).
    """
    sig = np.asarray(alt_sigma_m, dtype=float)
    off = np.asarray(offset_m, dtype=float)
    err = np.asarray(height_error_m, dtype=float)
    others = np.zeros_like(sig)
    for v in other_terms_m.values():
        others = others + np.nan_to_num(np.asarray(v, dtype=float)) ** 2
    ok = np.isfinite(err)
    base = float(np.median(_total(sig, others, off, 0.0)[1])) if sig.size else math.nan
    rows: list[dict[str, float]] = []
    for tilt in tilts_deg:
        lat, tot = _total(sig, others, off, tilt)
        med = float(np.median(tot)) if tot.size else math.nan
        a = np.abs(err[ok])
        t = tot[ok]
        n = int(ok.sum())
        rows.append({
            "tilt_deg": float(tilt), "n_points": int(sig.size),
            "lateral_median_m": float(np.median(lat)) if lat.size else math.nan,
            "lateral_p90_m": float(np.percentile(lat, _QUANTILE)) if lat.size else math.nan,
            "total_median_m": med,
            "total_p90_m": float(np.percentile(tot, _QUANTILE)) if tot.size else math.nan,
            "total_over_no_lateral": med / base if base else math.nan,
            "within_1sigma": float(np.mean(a <= t)) if n else math.nan,
            "within_2sigma": float(np.mean(a <= 2.0 * t)) if n else math.nan,
            "beyond_3sigma": float(np.mean(a > 3.0 * t)) if n else math.nan,
        })
    return rows


def tilt_for_ratio(rows: Sequence[Mapping[str, float]], ratio: float = 1.1) -> float:
    """The tilt at which the median total sigma first reaches ``ratio`` times its value at 0 deg, degrees (linear between rows; NaN if never)."""
    pts = sorted((float(r["tilt_deg"]), float(r["total_over_no_lateral"])) for r in rows)
    for (t0, r0), (t1, r1) in zip(pts, pts[1:], strict=False):
        if r0 < ratio <= r1:
            return t0 + (ratio - r0) / (r1 - r0) * (t1 - t0)
    return pts[0][0] if pts and pts[0][1] >= ratio else math.nan


# -- the pinned folder -----------------------------------------------------------------


def sweep_folder() -> Any:
    """The newest pinned sweep that exists under ``data/reference``, the one WP7 reads: ``wp6_startdefaults_tilt_sweep`` (30 December 2026, the
    levels of ``wp6_startdefaults_budget``), else ``wp6_tilt_sweep`` (26 December 2026, ``wp6_p6d_budget``)."""
    from pathlib import Path

    from tss.config import repo_root

    ref = Path(repo_root()) / "data" / "reference"
    for name in ("wp6_startdefaults_tilt_sweep", "wp6_tilt_sweep"):
        if (ref / name / "wp6_tilt_sweep.csv").exists():
            return ref / name
    return ref / "wp6_tilt_sweep"


def tilt_table(config: Mapping[str, Any] | str, *, folder: Any = None, clutter: str = "on") -> Any:
    """The budget of one configuration across the tilt, as a :class:`pandas.DataFrame` (WP7's input), one row per tilt.

    ``config`` is a name (``wp7_a1_900km_20m``) or a mapping with ``altitude_km``, ``antenna_length_m`` and ``sweep``, as for
    :func:`tss.l4_retrieval.error_budget.budget_table`.  Columns: ``tilt_deg``, ``lateral_median_m``, ``lateral_p90_m``, ``total_median_m``,
    ``total_p90_m``, ``total_over_no_lateral``, ``within_1sigma``, ``within_2sigma``, ``beyond_3sigma``, over all six Chapman profiles at
    ``clutter`` ("on", "off" or "all").  Refuses a configuration that was not run; never interpolates between configurations.
    """
    from pathlib import Path

    import pandas as pd

    from tss.l4_retrieval.budget_tables import configuration_name

    folder = Path(folder) if folder is not None else sweep_folder()
    path = folder / "wp6_tilt_sweep.csv"
    if not path.exists():
        raise FileNotFoundError(f"no tilt sweep at {path}; run `tss study wp6_tilt_sweep`")
    df = pd.read_csv(path)
    if isinstance(config, str):
        name = config
    else:
        sweep = str(config.get("sweep", "A1"))
        if sweep.upper() != "A1":
            raise KeyError(f"no tilt sweep for sweep {sweep}: only A1 was run")
        name = configuration_name(float(config["altitude_km"]), float(config["antenna_length_m"]), sweep)
    have = sorted(df["configuration"].unique())
    if name not in have:
        raise KeyError(f"configuration {name!r} was not run; the sweep has {have}")
    sel = df[(df["configuration"] == name) & (df["clutter"] == clutter)].sort_values("tilt_deg")
    return sel.drop(columns=["configuration", "clutter"]).reset_index(drop=True)
