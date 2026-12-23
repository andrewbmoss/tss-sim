"""Layer: L4
WP: WP6
Claims: C2
Status: implemented
Requirements: SCI-18, SCI-05

The bias of a wide first lamina, and its flag (WP6 first-lamina plan, step 2, Option B).

The lamination takes the plasma frequency as linear in height inside each lamina.  The first lamina runs
from the plasma frequency at the spacecraft ``f0`` to the first detected echo ``f1``, and one measurement
sets its thickness.  When ``f1 / f0`` is large the real profile is closer to exponential than to linear
across that interval, the first lamina comes out too thin, and the levels under it are too high.  The
error is one-signed.  This module carries it as a term of the bias budget and as a flag.  It does not
correct the profile: the estimate does not move (Option B of ``Plans/WP6_first_lamina_plan.md``).

Where the numbers come from
---------------------------
The table ``config/uncertainty/first_lamina.yaml`` is built by ``scripts/make_first_lamina_table.py`` from
the pinned synthetic sweep of step 1 (``data/reference/wp6_first_lamina``, the study ``wp6_first_lamina``):
exact exponential topsides, the L1 analytic tier with the magnetoionic group index, no noise, no
instrument, no tracker, the true ``f0``, the lowest echoes removed to set ``f1 / f0``, on the grid of
0.6 % steps.  Two shapes are tabulated: a scale height of 150 km (``exp_800km``) and of 500 km
(``exp_1400km_wide``).  For each, the height error at the first level and the median over the levels,
retrieved less true, less the same figure at a ratio of 1 (so that the lamina-law term of the bias table,
measured at a ratio near 1, is not counted twice).

The shape
---------
The instrument does not know the shape between ``f0`` and ``f1``.  The first-level error divided by the
scale height is nearly one curve of ``f1 / f0`` for the measured shapes (within about 7 % between 150, 200
and 500 km at a ratio of 2), as the field-free closed form for an exponential says it must be
(``2 H [ln r - (r - 1) arccosh(r) / (r arccos(1 / r))]``).  The term therefore scales with the scale height.
The table's ``shape`` names the curve the term uses; the default is the 500 km curve, the upper of the two
measured shapes, and the flag carries both.  It is not an upper bound for a topside whose scale height is
above 500 km (the TOPIST profiles of ISIS-2 have 520 to 690 km between ``f0`` and the first sample).

The levels
----------
The sweep records the first-level error, the deepest level's and the median over the levels, and only the
first is tabulated per level here.  The table's ``level_rule`` sets the term at every retrieved level below
the spacecraft point: ``first_level`` (default) puts the first-level error at every level, which is the
largest of the three figures at every ratio of 1.2 or more on the exponential topsides, so it bounds each
level from above for that shape; ``profile_median`` puts the median over the levels at every level, which
is right on average over the profile and low near the top of it.  The spacecraft point is exact (zero).

Below ``ratio_zero`` (1.1) the term is zero.  Between it and the first tabulated ratio (about 1.2) it rises
linearly from zero; above the last (about 3.0) it is extrapolated linearly and the flag says so.

The default, and when to switch it on
-------------------------------------
The flag (``flags["first_lamina"]``) is always written by ``error_budget.with_uncertainty``.  The term enters the
bias budget and ``alt_sigma_total_m`` only with the campaign key ``uncertainty.first_lamina: true``.  It is off by
default, and Andrew decided on 7 December 2026 to keep it off for now: switched on, it would move the coverage of
``tab:wp6cover`` (ISIS-1 clutter on 0.44 to 0.46 within one sigma) and the Phase 2 peak-fit weights.  Switching it on
needs his decision, then a re-run of ``wp6_coverage`` and the Phase 2 runs, a measurement of the weight change, and an
update of ``tab:wp6cover``, its text and ``fig:wp6cover``.  It may help for measured data with f_N at the spacecraft
under about 1.5 MHz (ISIS-1: 13 % of those runs at 1.2 or more), ISIS-2-like data whose trace starts high (10 of 46
TOPIST passes at 1.6 or more), and a flight that loses the low end to the resonance bands.  The flag alone serves to
discount profiles.  Its limit: it sees the starting value used, so it marks only 14 of the 23 late-start ISIS-1
clutter-on runs, whose start followed the late trace.  ``docs/error-budget.md`` (section "WP6 first-lamina plan") has the numbers.
"""

from __future__ import annotations

import csv
import math
from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path
from typing import Any

import numpy as np

__all__ = [
    "FirstLaminaTable",
    "LEVEL_RULES",
    "default_first_lamina_table_path",
    "load_first_lamina_table",
    "write_first_lamina_table",
    "resolve_first_lamina_table",
    "default_first_lamina_laws_path",
    "first_lamina_table_for_law",
    "write_first_lamina_law",
    "table_from_synthetic_rows",
    "first_lamina_bias_m",
    "first_level_plasma_hz",
    "first_lamina_flag",
]

LEVEL_RULES: tuple[str, ...] = ("first_level", "profile_median")
"""How the term is laid on the levels: the first-level error at every level, or the median over the levels."""

SYNTHETIC_SHAPES: dict[str, tuple[str, float]] = {"h150": ("exp_800km", 1.5e5), "h500": ("exp_1400km_wide", 5.0e5)}
"""The shapes of the step-1 sweep the table carries: profile name and topside scale height, metres."""


@dataclass(frozen=True)
class FirstLaminaTable:
    """The bias of a wide first lamina against ``f1 / f0``, per shape (retrieved less true, metres)."""

    ratio: dict[str, tuple[float, ...]] = field(default_factory=dict)
    first_level_m: dict[str, tuple[float, ...]] = field(default_factory=dict)
    profile_median_m: dict[str, tuple[float, ...]] = field(default_factory=dict)
    scale_height_m: dict[str, float] = field(default_factory=dict)
    shape: str = "h500"
    level_rule: str = "first_level"
    ratio_zero: float = 1.1
    ratio_wide: float = 1.2
    provenance: dict[str, Any] = field(default_factory=dict)


def default_first_lamina_table_path() -> Path:
    from tss.config import config_dir

    return config_dir() / "uncertainty" / "first_lamina.yaml"


def default_first_lamina_laws_path() -> Path:
    """The tables of the optional lamina laws (``log``, ``jackson``), one per law, each in the layout of ``first_lamina.yaml``."""
    from tss.config import config_dir

    return config_dir() / "uncertainty" / "first_lamina_laws.yaml"


def load_first_lamina_table(path: str | Path | None = None, *, law: str | None = None) -> FirstLaminaTable:
    """The table at ``path`` (default ``first_lamina.yaml``); with ``law``, that law's entry of a laws file."""
    import yaml

    p = Path(path) if path is not None else (default_first_lamina_table_path() if law is None else default_first_lamina_laws_path())
    with p.open(encoding="utf-8") as fh:
        d = yaml.safe_load(fh) or {}
    if law is not None:
        d = dict((d.get("laws") or {}).get(law) or {})
        if not d:
            raise ValueError(f"{p} has no first-lamina table for the lamina law {law!r}")
    shapes = dict(d.get("shapes") or {})

    def col(key: str) -> dict[str, tuple[float, ...]]:
        return {s: tuple(float(x) for x in (v.get(key) or ())) for s, v in shapes.items()}

    return FirstLaminaTable(ratio=col("ratio"), first_level_m=col("first_level_m"), profile_median_m=col("profile_median_m"),
                            scale_height_m={s: float(v.get("scale_height_m", math.nan)) for s, v in shapes.items()},
                            shape=str(d.get("shape", "h500")), level_rule=str(d.get("level_rule", "first_level")),
                            ratio_zero=float(d.get("ratio_zero", 1.1)), ratio_wide=float(d.get("ratio_wide", 1.2)),
                            provenance=dict(d.get("provenance") or {}))


def _table_body(table: FirstLaminaTable) -> dict[str, Any]:
    return {
        "provenance": table.provenance, "shape": table.shape, "level_rule": table.level_rule,
        "ratio_zero": table.ratio_zero, "ratio_wide": table.ratio_wide,
        "shapes": {s: {"scale_height_m": table.scale_height_m.get(s), "ratio": list(table.ratio[s]),
                       "first_level_m": list(table.first_level_m[s]), "profile_median_m": list(table.profile_median_m[s])}
                   for s in table.ratio},
    }


def write_first_lamina_law(table: FirstLaminaTable, law: str, path: str | Path) -> None:
    """Put ``table`` under ``law`` in the laws file at ``path`` (the other laws' entries are kept)."""
    import yaml

    p = Path(path)
    laws: dict[str, Any] = {}
    if p.exists():
        with p.open(encoding="utf-8") as fh:
            laws = dict((yaml.safe_load(fh) or {}).get("laws") or {})
    laws[law] = _table_body(table)
    head = ("# First-lamina bias tables of the optional lamina laws (WP6).  Generated by "
            "`scripts/make_first_lamina_table.py --law <law>`; never edit by hand.\n"
            "# One table per law, each in the layout of first_lamina.yaml and measured the same way (the synthetic sweep of\n"
            "# wp6_first_lamina with the retrieval's lamina_law set).  first_lamina.yaml itself is the default law's and is\n"
            "# never overwritten.  A law with no entry here has no first-lamina term (not evaluated).\n")
    p.write_text(head + yaml.safe_dump({"laws": laws}, sort_keys=False, default_flow_style=False), encoding="utf-8")


def write_first_lamina_table(table: FirstLaminaTable, path: str | Path, *, header: str = "") -> None:
    import yaml

    body = _table_body(table)
    text = header or ("# First-lamina bias table (WP6 first-lamina plan, step 2).  Generated by "
                      "`scripts/make_first_lamina_table.py`; never edit by hand.\n"
                      "# The flag is always written.  The term enters the bias budget only with the campaign key\n"
                      "# uncertainty.first_lamina: true, off by default and kept off (Andrew, 2026-12-07): it would move\n"
                      "# tab:wp6cover and the Phase 2 peak-fit weights.  It never corrects the profile.  The 500 km shape\n"
                      "# is not an upper value for ISIS-2 TOPIST profiles (H of 520 to 690 km).  When it might help:\n"
                      "# tss.l4_retrieval.first_lamina and docs/error-budget.md (first-lamina sections).\n")
    Path(path).write_text(text + yaml.safe_dump(body, sort_keys=False, default_flow_style=False), encoding="utf-8")


@lru_cache(maxsize=8)
def _load_cached(path: str) -> FirstLaminaTable:
    return load_first_lamina_table(path)


def resolve_first_lamina_table(table: Any = None) -> FirstLaminaTable:
    """A table, a path to one, or ``None`` / ``"default"`` (``config/uncertainty/first_lamina.yaml``)."""
    if isinstance(table, FirstLaminaTable):
        return table
    if table is None or str(table) == "default":
        return _load_cached(str(default_first_lamina_table_path()))
    return _load_cached(str(Path(table)))


def first_lamina_table_for_law(law: str) -> FirstLaminaTable | None:
    """The first-lamina table of the lamina law: ``first_lamina.yaml`` for the default law, the laws file's entry for
    another, ``None`` where there is none (the term is then not evaluated for that law)."""
    if law == "linear_f":
        return resolve_first_lamina_table(None)
    p = default_first_lamina_laws_path()
    if not p.exists():
        return None
    try:
        return _load_cached_law(str(p), law)
    except ValueError:
        return None


@lru_cache(maxsize=8)
def _load_cached_law(path: str, law: str) -> FirstLaminaTable:
    return load_first_lamina_table(path, law=law)


def table_from_synthetic_rows(rows: list[dict[str, Any]], *, grid: str = "topist", shape: str = "h500",
                              level_rule: str = "first_level", ratio_zero: float = 1.1, ratio_wide: float = 1.2,
                              provenance: dict[str, Any] | None = None) -> FirstLaminaTable:
    """The table from the rows of ``wp6_first_lamina_synthetic.csv`` (step 1's sweep).

    For each shape of :data:`SYNTHETIC_SHAPES`, the rows of that profile on ``grid`` with status ``ok``, sorted
    by the achieved ratio; the row nearest a ratio of 1 is the baseline, taken off every value, and the rows at
    or above ``ratio_wide`` are the table.
    """
    if level_rule not in LEVEL_RULES:
        raise ValueError(f"level_rule must be one of {LEVEL_RULES}, not {level_rule!r}")
    if shape not in SYNTHETIC_SHAPES:
        raise ValueError(f"shape must be one of {tuple(SYNTHETIC_SHAPES)}, not {shape!r}")
    ratio, first, med, hs = {}, {}, {}, {}
    for s, (name, h_m) in SYNTHETIC_SHAPES.items():
        sel = sorted((r for r in rows if r["profile"] == name and r["grid"] == grid and r["status"] == "ok"),
                     key=lambda r: float(r["ratio_actual"]))
        if not sel:
            raise ValueError(f"no rows for {name} on the {grid} grid")
        base = min(sel, key=lambda r: abs(float(r["ratio_actual"]) - 1.0))
        b_first, b_med = float(base["err_first_m"]), float(base["err_median_m"])
        use = [r for r in sel if float(r["ratio_actual"]) >= ratio_wide - 0.05]
        ratio[s] = tuple(float(r["ratio_actual"]) for r in use)
        first[s] = tuple(float(r["err_first_m"]) - b_first for r in use)
        med[s] = tuple(float(r["err_median_m"]) - b_med for r in use)
        hs[s] = h_m
    return FirstLaminaTable(ratio=ratio, first_level_m=first, profile_median_m=med, scale_height_m=hs, shape=shape,
                            level_rule=level_rule, ratio_zero=ratio_zero, ratio_wide=ratio_wide,
                            provenance=dict(provenance or {}))


def read_synthetic_csv(path: str | Path) -> list[dict[str, Any]]:
    with Path(path).open(encoding="utf-8", newline="") as fh:
        return list(csv.DictReader(fh))


def first_lamina_bias_m(ratio: float, table: FirstLaminaTable, *, shape: str | None = None,
                        level_rule: str | None = None) -> tuple[float, bool]:
    """The term at ``f1 / f0`` (retrieved less true, metres, positive is too high) and whether it was extrapolated.

    Zero at or below ``ratio_zero``; linear from zero there to the first tabulated ratio; linear between the
    tabulated ratios; extrapolated linearly from the last two above the last.  NaN for a ratio that is not finite.
    """
    shape = shape or table.shape
    level_rule = level_rule or table.level_rule
    if level_rule not in LEVEL_RULES:
        raise ValueError(f"level_rule must be one of {LEVEL_RULES}, not {level_rule!r}")
    if not math.isfinite(ratio):
        return math.nan, False
    if ratio <= table.ratio_zero:
        return 0.0, False
    x = np.concatenate(([table.ratio_zero], np.asarray(table.ratio[shape], dtype=float)))
    y = np.concatenate(([0.0], np.asarray((table.first_level_m if level_rule == "first_level" else table.profile_median_m)[shape],
                                          dtype=float)))
    if ratio <= x[-1]:
        return float(np.interp(ratio, x, y)), False
    slope = (y[-1] - y[-2]) / (x[-1] - x[-2])
    return float(y[-1] + slope * (ratio - x[-1])), True


def first_level_plasma_hz(plasma_hz: Any, f0_hz: float, *, rel_tol: float = 1.0e-6) -> float:
    """``f1``: the lowest plasma frequency of the levels below the spacecraft point, NaN if there is none."""
    pf = np.asarray(plasma_hz, dtype=float)
    ok = np.isfinite(pf) & (pf > f0_hz * (1.0 + rel_tol))
    return float(pf[ok].min()) if ok.any() else math.nan


def first_lamina_flag(f0_hz: float, f1_hz: float, table: FirstLaminaTable, *, in_budget: bool) -> dict[str, Any]:
    """The flag a profile carries (``flags["first_lamina"]``): the ratio, whether it is wide, and the term.

    ``term_m`` is the term of the table's shape and rule (positive: the retrieved levels are too high);
    ``term_first_level_m`` and ``term_profile_median_m`` give both measured shapes.  ``in_budget`` says whether the
    term is in ``bias_budget_m`` and ``alt_sigma_total_m`` (the switch); the profile itself is never corrected.
    """
    r = f1_hz / f0_hz if (f0_hz > 0.0 and math.isfinite(f1_hz)) else math.nan
    term, extrap = first_lamina_bias_m(r, table)
    return {
        "f0_hz": float(f0_hz), "f1_hz": float(f1_hz), "ratio": float(r),
        "wide": bool(math.isfinite(r) and r >= table.ratio_wide),
        "term_m": term, "extrapolated": extrap, "shape": table.shape, "level_rule": table.level_rule,
        "term_first_level_m": {s: first_lamina_bias_m(r, table, shape=s, level_rule="first_level")[0] for s in table.ratio},
        "term_profile_median_m": {s: first_lamina_bias_m(r, table, shape=s, level_rule="profile_median")[0] for s in table.ratio},
        "in_budget": bool(in_budget), "corrects_profile": False,
    }
