"""Layer: studies
WP: WP6
Claims: C2
Status: implemented
Requirements: SCI-18, SCI-05, SCI-07

WP6 Phase 3: what the field-model term does to the coverage, from the pinned runs.

THE QUESTION
------------
Phase 3 adds a term to the bias budget for an error in the reference field (:mod:`tss.l4_retrieval.field_model_error`),
off by default, and a flag.  The term would enter ``alt_sigma_total_m``, which SCI-18's coverage is stated against
(Technical Volume ``tab:wp6cover``).  This study measures, without a chain rerun, how the coverage changes if the
term is switched on, so that the default can be chosen on numbers.  It follows ``wp6_first_lamina_budget``.

HOW
---
The pinned ``wp5_rebaseline_coverage_terms_off`` (the 860 runs of ``wp6_coverage``, magnetoionic lamination) stores, per retrieved
point, the height error, the random terms and every bias term.  For each run the angle between the field and the
vertical at the spacecraft is taken from IGRF (``geomag.field_ned_t``) at the run's place, height and epoch (the
Chapman runs carry no height in the table: 800 km, ``field_inversion``'s), the term of the table there is added at
every level below the spacecraft point, as :func:`tss.l4_retrieval.error_budget.bias_budget_m` does with the switch on,
and the coverage is recomputed with :func:`tss.studies.wp6_coverage.coverage_of` at its base treatment of the starting
value (``quad_half_step``, the one ``tab:wp6cover`` reports).  Three cases: the term off (which must give the pinned
numbers), on with the packaged table (one sigma), and on with the 95.4 % figures of the same source.  The term is a
magnitude, so it never moves the predicted bias.

Route two (``tab:wp6routetwo``) differences the random sigma of a plasma level (``alt_sigma_m``), which the term never
enters; the field error is also common to two passes of one ground track (interface item I5), so it cancels in their
difference.

RUNNING
-------
``tss study wp6_field_model_budget --out results/wp6_field_model_budget --strict``; a few seconds.  Options under
``wp6_field_model_budget``: ``reference_root`` (default ``data/reference``) and ``coverage`` (the folder of the coverage runs
under it, default :data:`PINNED`).  Since the freeze of 16 December 2026 the coverage study has both terms on, so a
run on the frozen chain names a coverage run made with them off.
"""

from __future__ import annotations

import csv
import json
from pathlib import Path
from typing import Any

import numpy as np

from tss.studies import StudyResult, register_study

PINNED = "wp5_rebaseline_coverage_terms_off"
FIELD_REFERENCE = "wp6_field_error"
VARIANT = "quad_half_step"
CELLS = ("chapman/off", "chapman/on", "isis1/off", "isis1/on")
FN_BANDS = ("0-1.5 MHz", "1.5-2.5 MHz", "2.5-4 MHz", ">= 4 MHz")
CHAPMAN_ALT_M = 8.0e5


def theta_at_deg(lat_deg: float, lon_deg: float, alt_m: float, epoch: str) -> float:
    """The angle between the IGRF field and the vertical, degrees."""
    from tss.l0_ionosphere import geomag

    b, _ = geomag.field_ned_t(float(lat_deg), float(lon_deg), np.array([float(alt_m)]), epoch, prefer="igrf")
    b = np.asarray(b, dtype=float).reshape(3, -1)[:, 0]
    return float(np.degrees(np.arccos(min(1.0, abs(b[2]) / float(np.linalg.norm(b))))))


def _f(v: str | None) -> float:
    """A CSV field as a float, NaN where it is empty."""
    try:
        return float(v) if v not in (None, "") else float("nan")
    except ValueError:
        return float("nan")


def _cov(levels: list[dict[str, np.ndarray]]) -> dict[str, Any]:
    """The coverage of these runs' levels, with the starting value of the pinned coverage study."""
    from tss.studies.wp6_coverage import coverage_of
    from tss.studies.wp6_first_lamina_budget import VARIANT

    return coverage_of(levels, VARIANT)


def run_theta_deg(run: dict[str, str]) -> float:
    alt_km = _f(run.get("sat_alt_km"))
    alt_m = alt_km * 1e3 if np.isfinite(alt_km) else CHAPMAN_ALT_M
    return theta_at_deg(_f(run["lat_deg"]), _f(run["lon_deg"]), alt_m, run["epoch"])


def with_term(lv: dict[str, np.ndarray], f0_hz: float, term_m: float) -> dict[str, np.ndarray]:
    """The levels with ``bias_field_model_m`` filled as the switch fills it: the term below the spacecraft point."""
    pf = np.asarray(lv["plasma_freq_hz"], dtype=float)
    below = np.isfinite(pf) & (pf > f0_hz * (1.0 + 1.0e-6))
    out = dict(lv)
    out["bias_field_model_m"] = np.where(below, float(term_m), 0.0)
    return out


def evaluate(runs: list[dict[str, Any]], tables: dict[str, Any]) -> dict[str, Any]:
    """The coverage of every cell and group for the term off and for each table; the angle and term of every run."""
    from tss.l4_retrieval.field_model_error import field_model_bias_m

    thetas = {r["run"]["run_id"]: run_theta_deg(r["run"]) for r in runs}
    out: dict[str, Any] = {"cases": {}, "runs": []}
    cases = {"off": None, **tables}
    for name, table in cases.items():
        rows = []
        for r in runs:
            th = thetas[r["run"]["run_id"]]
            term = 0.0 if table is None else field_model_bias_m(th, table)
            rows.append((r["run"], with_term(r["levels"], _f(r["run"]["f0_hz"]), term), th, term))
        cells: dict[str, Any] = {}
        for cell in CELLS:
            s, c = cell.split("/")
            cells[cell] = _cov([lv for run, lv, *_ in rows if run["set"] == s and run["clutter"] == c])
        isis = [(run, lv) for run, lv, *_ in rows if run["set"] == "isis1"]
        for q in sorted({run["quality_index"] for run, _ in isis}):
            cells[f"isis1 quality {q}"] = _cov([lv for run, lv in isis if run["quality_index"] == q])
        for band in FN_BANDS:
            cells[f"isis1 f_N {band}"] = _cov([lv for run, lv in isis if run.get("fn_band") == band])
        out["cases"][name] = cells
        if table is not None and not out["runs"]:
            out["runs"] = [{"run_id": run["run_id"], "set": run["set"], "clutter": run["clutter"], "theta_deg": th, "term_m": term}
                           for run, _, th, term in rows]
    return out


def _fmt(c: dict[str, Any], key: str, spec: str) -> str:
    v = c.get(key)
    return "-" if v is None or not np.isfinite(v) else format(v, spec)


def _summary(res: dict[str, Any], pinned_metrics: dict[str, Any], pinned: str = PINNED) -> str:
    lines = ["Coverage of the retrieved heights by the total sigma, with the field-model term off and on, recomputed from the "
             f"pinned `{pinned}` (starting value `{VARIANT}`).  Off must equal the pinned run.", ""]
    lines += ["| Cell | Case | Points | Within 1 | Within 2 | Beyond 3 | Too high, of outside 1 | Random | Debiased | Mean error (m) | "
              "Pred. bias (m) | Median total sigma (m) |", "|" + "---|" * 12]
    groups = list(next(iter(res["cases"].values())).keys())
    for cell in groups:
        for name, cells in res["cases"].items():
            c = cells[cell]
            if not c.get("n"):
                continue
            lines.append(f"| {cell} | {name} | {c['n']} | {_fmt(c, 'within_1', '.3f')} | {_fmt(c, 'within_2', '.3f')} | "
                         f"{_fmt(c, 'beyond_3', '.3f')} | {_fmt(c, 'outside_1_high_share', '.3f')} | {_fmt(c, 'within_1_random', '.3f')} | "
                         f"{_fmt(c, 'within_1_debiased', '.3f')} | {_fmt(c, 'mean_error_m', '.0f')} | {_fmt(c, 'mean_predicted_bias_m', '.0f')} | "
                         f"{_fmt(c, 'median_total_sigma_m', '.0f')} |")
    lines.append("")
    runs = res["runs"]
    lines += ["### The term by set (one sigma)", "", "| Set / clutter | Runs | Angle at the spacecraft (deg) | Term (m) |", "|---|---|---|---|"]
    for cell in CELLS:
        s, c = cell.split("/")
        rr = [r for r in runs if r["set"] == s and r["clutter"] == c]
        if rr:
            th = [r["theta_deg"] for r in rr]
            tm = [r["term_m"] for r in rr]
            lines.append(f"| {cell} | {len(rr)} | {min(th):.1f} to {max(th):.1f} | {min(tm):.0f} to {max(tm):.0f} |")
    lines.append("")
    if pinned_metrics:
        lines += ["### Check: the case `off` against the pinned run's own metrics", "", "| Cell | Within 1, pinned | Within 1, here | "
                  "Within 2, pinned | Within 2, here |", "|---|---|---|---|---|"]
        for cell in CELLS:
            p = pinned_metrics.get(f"{VARIANT}|{cell}", {})
            h = res["cases"]["off"][cell]
            lines.append(f"| {cell} | {p.get('within_1', float('nan')):.4f} | {h['within_1']:.4f} | {p.get('within_2', float('nan')):.4f} | "
                         f"{h['within_2']:.4f} |")
        lines.append("")
    lines += ["The term is a magnitude: the predicted bias is the same in every case.  Route two (`tab:wp6routetwo`) uses the random sigma "
              "`alt_sigma_m`, which the term never enters, and the field error is common to two passes of one ground track (I5).", ""]
    return "\n".join(lines)


@register_study(
    "wp6_field_model_budget",
    description="WP6 P3: the coverage with the field-model term off and on, from the pinned coverage runs",
    work_packages=["WP6"],
    claims=["C2"],
    status="implemented",
    requirements=["SCI-18", "SCI-05", "SCI-07"],
)
def run(out_dir: Path, *, config: dict[str, Any], manifest: Any) -> StudyResult:
    from tss.config import repo_root
    from tss.l4_retrieval.field_model_error import (
        load_field_model_table,
        read_cases_csv,
        table_from_study_rows,
    )
    from tss.studies.wp6_first_lamina_budget import load_runs

    opts = dict(config.get("wp6_field_model_budget", {}) or {})
    root = Path(opts.get("reference_root") or (repo_root() / "data" / "reference"))
    pinned = str(opts.get("coverage") or PINNED)
    folder = root / pinned
    packaged = load_field_model_table()
    ci954 = table_from_study_rows(read_cases_csv(root / FIELD_REFERENCE / "wp6_field_error_cases.csv"), level="ci954")
    tables = {"on, one sigma (packaged)": packaged, "on, 95.4 %": ci954}
    runs = load_runs(folder)
    res = evaluate(runs, tables)
    pinned_metrics = json.loads((folder / "wp6_coverage.json").read_text(encoding="utf-8")).get("table", {})
    out_dir.mkdir(parents=True, exist_ok=True)
    p_json = out_dir / "wp6_field_model_budget.json"
    p_json.write_text(json.dumps({"pinned": pinned, "variant": VARIANT, "table_provenance": packaged.provenance,
                                  "cases": res["cases"]}, indent=1, default=float) + "\n", encoding="utf-8")
    p_runs = out_dir / "wp6_field_model_budget_runs.csv"
    with p_runs.open("w", encoding="utf-8", newline="") as fh:
        wr = csv.DictWriter(fh, fieldnames=["run_id", "set", "clutter", "theta_deg", "term_m"])
        wr.writeheader()
        wr.writerows(res["runs"])
    metrics = {f"{case}|{cell}": {k: v for k, v in cells[cell].items() if k in ("n", "within_1", "within_2", "beyond_3", "mean_predicted_bias_m")}
               for case, cells in res["cases"].items() for cell in CELLS}
    return StudyResult(outputs=[p_json, p_runs], summary=_summary(res, pinned_metrics, pinned), metrics=metrics)
