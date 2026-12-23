"""Layer: L4
WP: WP6
Claims: C2
Status: implemented
Requirements: SCI-18, SCI-05, SCI-07

The height bias of an error in the reference field, and its flag (WP6 Phase 3, ``Plans/WP6_plan.md`` P3 and D5).

The magnetoionic lamination takes the gyrofrequency and the angle between the field and the vertical from a
reference field (IGRF).  A real reference field is in error, so the ordinary wave's group index is in error and so
are the heights: a stronger field, or one tilted toward the vertical, raises the group index, thins the laminae and
puts the levels too high.  The sign of a real field error at a site is not known, so the term is a magnitude, like
the lamina-law term: it widens the total sigma and never shifts the predicted bias.  It does not correct the profile.

Where the numbers come from
---------------------------
The table ``config/uncertainty/field_model.yaml`` is built by ``scripts/make_field_model_table.py`` from the pinned
study ``wp6_field_error`` (``data/reference/wp6_field_error``): the six Chapman classes at latitudes 0 to 80 deg on
the prime meridian, the spacecraft at 500 km, exact ranges, the true start.  The retrieval was given the truth's
field perturbed by the one-sigma errors of Beggan (2022, Earth Planets Space 74:17, Table 1): 178 nT in the total
intensity, taken as a fraction of the IGRF surface field at the site, and 0.29 deg in the inclination, taken as a tilt
in the plane of the field and the vertical.  For each truth the magnitude part and the inclination part are the larger
of the plus and minus runs (the median over the levels of the height shift), and the two are added in quadrature, as
independent errors.  The table holds, against the angle at the spacecraft, the largest of that over the six profiles.

How it is applied
-----------------
The term is the table at the profile's angle between the field and the vertical at the spacecraft (linear between
the tabulated angles, held at the ends), the same at every level below the spacecraft point and zero at it, as the
lamina-law term is laid on.  The shift grows with depth: at the deepest level it is 1.5 to 2 times the median over
the levels (``deepest_m`` in the table, for the flag only).  A field-free (isotropic) retrieval has no term.

Assumptions (WP6 P3, 2026-12-07, Andrew away; recorded in ``docs/error-budget.md``): the ground figures hold at 500 to
1000 km (the crustal field that dominates them falls off faster than the main field, so this should overstate the
error); the fraction of the field holds at every height; the figures for IGRF-13 hold for IGRF-14; the angle at the
spacecraft, from the prime-meridian sweep, stands for the site (the magnitude fraction varies with the surface field,
0.32 to 0.56 % on that sweep).

The default
-----------
The flag (``flags["field_model"]``) is always written by ``error_budget.with_uncertainty`` for a magnetoionic
profile.  The term enters the bias budget and ``alt_sigma_total_m`` only with the campaign key
``uncertainty.field_model: true``.  It is off by default.  The study ``wp6_field_model_budget`` shows what switching it
on would do to the coverage of ``tab:wp6cover``; the decision is Andrew's.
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
    "FieldModelTable",
    "default_field_model_table_path",
    "load_field_model_table",
    "write_field_model_table",
    "resolve_field_model_table",
    "default_field_model_laws_path",
    "field_model_table_for_law",
    "write_field_model_law",
    "table_from_study_rows",
    "field_model_bias_m",
    "field_model_flag",
]


@dataclass(frozen=True)
class FieldModelTable:
    """The height shift of a one-sigma field error against the angle at the spacecraft, metres (a magnitude)."""

    theta_deg: tuple[float, ...] = ()
    total_m: tuple[float, ...] = ()
    magnitude_m: tuple[float, ...] = ()
    inclination_m: tuple[float, ...] = ()
    deepest_m: tuple[float, ...] = ()
    level: str = "sd"
    provenance: dict[str, Any] = field(default_factory=dict)


def default_field_model_table_path() -> Path:
    from tss.config import config_dir

    return config_dir() / "uncertainty" / "field_model.yaml"


def default_field_model_laws_path() -> Path:
    """The tables of the optional lamina laws (``log``, ``jackson``), one per law, each in the layout of ``field_model.yaml``."""
    from tss.config import config_dir

    return config_dir() / "uncertainty" / "field_model_laws.yaml"


def load_field_model_table(path: str | Path | None = None, *, law: str | None = None) -> FieldModelTable:
    """The table at ``path`` (default ``field_model.yaml``); with ``law``, that law's entry of a laws file."""
    import yaml

    p = Path(path) if path is not None else (default_field_model_table_path() if law is None else default_field_model_laws_path())
    with p.open(encoding="utf-8") as fh:
        d = yaml.safe_load(fh) or {}
    if law is not None:
        d = dict((d.get("laws") or {}).get(law) or {})
        if not d:
            raise ValueError(f"{p} has no field-model table for the lamina law {law!r}")

    def col(key: str) -> tuple[float, ...]:
        return tuple(float(x) for x in (d.get(key) or ()))

    return FieldModelTable(theta_deg=col("theta_deg"), total_m=col("total_m"), magnitude_m=col("magnitude_m"),
                           inclination_m=col("inclination_m"), deepest_m=col("deepest_m"), level=str(d.get("level", "sd")),
                           provenance=dict(d.get("provenance") or {}))


def _table_body(table: FieldModelTable) -> dict[str, Any]:
    return {"provenance": table.provenance, "level": table.level, "theta_deg": list(table.theta_deg),
            "total_m": list(table.total_m), "magnitude_m": list(table.magnitude_m),
            "inclination_m": list(table.inclination_m), "deepest_m": list(table.deepest_m)}


def write_field_model_law(table: FieldModelTable, law: str, path: str | Path) -> None:
    """Put ``table`` under ``law`` in the laws file at ``path`` (the other laws' entries are kept)."""
    import yaml

    p = Path(path)
    laws: dict[str, Any] = {}
    if p.exists():
        with p.open(encoding="utf-8") as fh:
            laws = dict((yaml.safe_load(fh) or {}).get("laws") or {})
    laws[law] = _table_body(table)
    head = ("# Field-model bias tables of the optional lamina laws (WP6).  Generated by "
            "`scripts/make_field_model_table.py --law <law>`; never edit by hand.\n"
            "# One table per law, each in the layout of field_model.yaml and measured the same way (wp6_field_error with the\n"
            "# retrieval's lamina_law set).  field_model.yaml itself is the default law's and is never overwritten.\n"
            "# A law with no entry here uses the default law's table.\n")
    p.write_text(head + yaml.safe_dump({"laws": laws}, sort_keys=False, default_flow_style=False), encoding="utf-8")


def write_field_model_table(table: FieldModelTable, path: str | Path, *, header: str = "") -> None:
    import yaml

    body = _table_body(table)
    text = header or ("# Field-model bias table (WP6 Phase 3).  Generated by `scripts/make_field_model_table.py`; never edit by hand.\n"
                      "# A magnitude (unsigned), against the angle between the field and the vertical at the spacecraft.\n"
                      "# The flag is always written.  The term enters the bias budget only with the campaign key\n"
                      "# uncertainty.field_model: true, off by default.  It never corrects the profile.\n"
                      "# Source of the field errors, assumptions and the default: tss.l4_retrieval.field_model_error\n"
                      "# and docs/error-budget.md (WP6 Phase 3).\n")
    Path(path).write_text(text + yaml.safe_dump(body, sort_keys=False, default_flow_style=False), encoding="utf-8")


@lru_cache(maxsize=8)
def _load_cached(path: str) -> FieldModelTable:
    return load_field_model_table(path)


def resolve_field_model_table(table: Any = None) -> FieldModelTable:
    """A table, a path to one, or ``None`` / ``"default"`` (``config/uncertainty/field_model.yaml``)."""
    if isinstance(table, FieldModelTable):
        return table
    if table is None or str(table) == "default":
        return _load_cached(str(default_field_model_table_path()))
    return _load_cached(str(Path(table)))


def field_model_table_for_law(law: str) -> FieldModelTable:
    """The field-model table of the lamina law: ``field_model.yaml`` for the default law, the laws file's entry for
    another, the default law's table where there is none."""
    if law != "linear_f":
        p = default_field_model_laws_path()
        if p.exists():
            try:
                return _load_cached_law(str(p), law)
            except ValueError:
                pass
    return resolve_field_model_table(None)


@lru_cache(maxsize=8)
def _load_cached_law(path: str, law: str) -> FieldModelTable:
    return load_field_model_table(path, law=law)


def read_cases_csv(path: str | Path) -> list[dict[str, Any]]:
    with Path(path).open(encoding="utf-8", newline="") as fh:
        return list(csv.DictReader(fh))


def table_from_study_rows(rows: list[dict[str, Any]], *, level: str = "sd",
                          provenance: dict[str, Any] | None = None) -> FieldModelTable:
    """The table from the rows of ``wp6_field_error_cases.csv``.

    Per truth (profile and latitude): the magnitude part, the larger ``|median_m|`` of ``magnitude+`` and
    ``magnitude-`` at ``level``; the inclination part, the same of ``toward vertical`` and ``away from vertical``;
    the total, the two in quadrature; and the deepest level's total likewise.  Per angle (one per latitude), the
    largest over the profiles.  Sorted by angle.
    """
    names = {"magnitude": (f"magnitude+ {level}", f"magnitude- {level}"),
             "inclination": (f"toward vertical {level}", f"away from vertical {level}")}
    per: dict[float, dict[str, list[float]]] = {}
    for lat in sorted({float(r["lat_deg"]) for r in rows}):
        acc: dict[str, list[float]] = {"theta": [], "total": [], "magnitude": [], "inclination": [], "deepest": []}
        for prof in sorted({r["profile"] for r in rows if float(r["lat_deg"]) == lat}):
            sel = [r for r in rows if float(r["lat_deg"]) == lat and r["profile"] == prof and r.get("status") == "ok"]
            part, deep = {}, {}
            for k, cases in names.items():
                rr = [r for r in sel if r["case"] in cases and math.isfinite(float(r.get("median_m") or "nan"))]
                if len(rr) != 2:
                    break
                part[k] = max(abs(float(r["median_m"])) for r in rr)
                deep[k] = max(abs(float(r["deepest_m"])) for r in rr)
            if len(part) != 2:
                continue
            acc["theta"].append(float(sel[0]["theta_deg"]))
            acc["magnitude"].append(part["magnitude"])
            acc["inclination"].append(part["inclination"])
            acc["total"].append(math.hypot(part["magnitude"], part["inclination"]))
            acc["deepest"].append(math.hypot(deep["magnitude"], deep["inclination"]))
        if acc["total"]:
            per[float(np.median(acc["theta"]))] = acc
    if not per:
        raise ValueError(f"no complete truths at level {level!r}")
    th = sorted(per)
    return FieldModelTable(theta_deg=tuple(th), total_m=tuple(max(per[t]["total"]) for t in th),
                           magnitude_m=tuple(max(per[t]["magnitude"]) for t in th),
                           inclination_m=tuple(max(per[t]["inclination"]) for t in th),
                           deepest_m=tuple(max(per[t]["deepest"]) for t in th), level=level,
                           provenance=dict(provenance or {}))


def field_model_bias_m(theta_deg: float, table: FieldModelTable, *, column: str = "total_m") -> float:
    """The term at an angle (degrees, at the spacecraft): linear between the tabulated angles, held at the ends; NaN
    for an angle that is not finite."""
    if not math.isfinite(theta_deg):
        return math.nan
    return float(np.interp(float(theta_deg), np.asarray(table.theta_deg, dtype=float),
                           np.asarray(getattr(table, column), dtype=float)))


def field_model_flag(theta_deg: float, table: FieldModelTable, *, in_budget: bool, magnetoionic: bool = True) -> dict[str, Any]:
    """The flag a profile carries (``flags["field_model"]``): the angle, the term, its parts and the switch.

    ``term_m`` is a magnitude, the same at every level below the spacecraft point; ``term_deepest_m`` is the
    deepest level's.  A field-free retrieval has no term (``term_m`` zero, ``magnetoionic`` false).
    """
    if not magnetoionic:
        return {"theta_deg": math.nan, "term_m": 0.0, "magnetoionic": False, "in_budget": bool(in_budget), "corrects_profile": False}
    return {
        "theta_deg": float(theta_deg), "term_m": field_model_bias_m(theta_deg, table),
        "term_magnitude_m": field_model_bias_m(theta_deg, table, column="magnitude_m"),
        "term_inclination_m": field_model_bias_m(theta_deg, table, column="inclination_m"),
        "term_deepest_m": field_model_bias_m(theta_deg, table, column="deepest_m"),
        "level": table.level, "signed": False, "magnetoionic": True,
        "in_budget": bool(in_budget), "corrects_profile": False,
    }
