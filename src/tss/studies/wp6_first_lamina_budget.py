"""Layer: studies
WP: WP6
Claims: C2
Status: implemented
Requirements: SCI-18, SCI-05, SCI-07

WP6 first-lamina plan, step 2 (Option B): what the first-lamina term does to the coverage, from the pinned runs.

THE QUESTION
------------
Step 2 adds a term to the bias budget for a wide first lamina (:mod:`tss.l4_retrieval.first_lamina`), off by
default, and a flag.  The term would enter ``alt_sigma_total_m``, which SCI-18's coverage is stated against
(Technical Volume ``tab:wp6cover``).  This study measures, without a chain rerun, how the coverage and its tails
change if the term is switched on, so that the default can be chosen on numbers.

HOW
---
The pinned ``wp5_rebaseline_coverage_terms_off`` (the 860 runs of ``wp6_coverage`` with the uncertainty switch on) stores, per
retrieved point, the height error, the random terms and every bias term, and per run the starting value used.
``f1`` is the lowest plasma frequency of a run's levels below the spacecraft point, as the pipeline's flag takes it
(:func:`tss.l4_retrieval.first_lamina.first_level_plasma_hz`).  The term of the table is added at every level below
the spacecraft point, as :func:`tss.l4_retrieval.error_budget.bias_budget_m` does with the switch on, and the
coverage is recomputed with :func:`tss.studies.wp6_coverage.coverage_of` at its base treatment of the starting value
(``quad_half_step``, the one ``tab:wp6cover`` reports).  Four cases: the term off (which must give the pinned
numbers), and on with the packaged table (500 km shape, first-level rule), the 150 km shape, and the profile-median
rule.  The ISIS-1 rows by scaling quality and by plasma frequency at the spacecraft, which the Technical Volume
quotes, are given too, and so is the coverage of the flagged runs alone.

Route two (``tab:wp6routetwo``) differences the random sigma of a plasma level (``alt_sigma_m``), which the term
never enters; the study counts the Chapman runs whose term is not zero, which bounds what it could do there.

RUNNING
-------
``tss study wp6_first_lamina_budget --out results/wp6_first_lamina_budget --strict``; a few seconds.  Options under
``wp6_first_lamina_budget``: ``reference_root`` (default ``data/reference``) and ``coverage`` (the folder of the coverage runs
under it, default :data:`PINNED`).  Since the freeze of 16 December 2026 the coverage study has both terms on, so a
run on the frozen chain names a coverage run made with them off.
"""

from __future__ import annotations

import csv
import gzip
import json
from pathlib import Path
from typing import Any

import numpy as np

from tss.studies import StudyResult, register_study

PINNED = "wp5_rebaseline_coverage_terms_off"
VARIANT = "quad_half_step"
CELLS = ("chapman/off", "chapman/on", "isis1/off", "isis1/on")
CASES: dict[str, dict[str, Any]] = {
    "off": {},
    "on, 500 km shape, first level": {"shape": "h500", "level_rule": "first_level"},
    "on, 150 km shape, first level": {"shape": "h150", "level_rule": "first_level"},
    "on, 500 km shape, profile median": {"shape": "h500", "level_rule": "profile_median"},
}
"""The term off, and the term on in three forms; the second is the packaged table."""
FN_BANDS = ("0-1.5 MHz", "1.5-2.5 MHz", "2.5-4 MHz", ">= 4 MHz")


def _read_csv(path: Path) -> list[dict[str, str]]:
    opener = gzip.open if path.suffix == ".gz" else open
    with opener(path, "rt", encoding="utf-8", newline="") as fh:  # type: ignore[operator]
        return list(csv.DictReader(fh))


def _f(v: str | None) -> float:
    try:
        return float(v) if v not in (None, "") else float("nan")
    except ValueError:
        return float("nan")


def load_runs(folder: Path) -> list[dict[str, Any]]:
    """The runs of a pinned coverage folder, each with its levels as arrays (the columns ``coverage_of`` reads)."""
    runs = _read_csv(folder / "wp6_campaign_runs.csv")
    by_run: dict[str, dict[str, list[float]]] = {}
    cols: list[str] = []
    for r in _read_csv(folder / "wp6_campaign_levels.csv.gz"):
        if not cols:
            cols = [c for c in r if c not in ("run_id", "level")]
        d = by_run.setdefault(r["run_id"], {c: [] for c in cols})
        for c in cols:
            d[c].append(_f(r[c]))
    out = []
    for r in runs:
        lv = by_run.get(r["run_id"])
        if lv is None:
            continue
        out.append({"run": r, "levels": {c: np.asarray(v, dtype=float) for c, v in lv.items()}})
    return out


def with_term(lv: dict[str, np.ndarray], f0_hz: float, table: Any, *, shape: str | None, level_rule: str | None
              ) -> tuple[dict[str, np.ndarray], float, float]:
    """The levels with ``bias_first_lamina_m`` filled as the switch fills it, the ratio ``f1 / f0`` and the term."""
    from tss.l4_retrieval.first_lamina import first_lamina_bias_m, first_level_plasma_hz

    pf = np.asarray(lv["plasma_freq_hz"], dtype=float)
    f1 = first_level_plasma_hz(pf, f0_hz)
    ratio = f1 / f0_hz if f0_hz > 0.0 else float("nan")
    term = 0.0
    if shape is not None:
        term, _ = first_lamina_bias_m(ratio, table, shape=shape, level_rule=level_rule)
        term = term if np.isfinite(term) else 0.0
    below = np.isfinite(pf) & (pf > f0_hz * (1.0 + 1.0e-6))
    out = dict(lv)
    out["bias_first_lamina_m"] = np.where(below, term, 0.0)
    return out, float(ratio), float(term)


def _cov(levels: list[dict[str, np.ndarray]]) -> dict[str, Any]:
    from tss.studies.wp6_coverage import coverage_of

    return coverage_of(levels, VARIANT)


def evaluate(runs: list[dict[str, Any]], table: Any) -> dict[str, Any]:
    """The coverage of every cell and group, for each case of :data:`CASES`; the ratio and the term of every run."""
    out: dict[str, Any] = {"cases": {}, "runs": []}
    for name, kw in CASES.items():
        rows = []
        for r in runs:
            lv, ratio, term = with_term(r["levels"], _f(r["run"]["f0_hz"]), table, shape=kw.get("shape"),
                                        level_rule=kw.get("level_rule"))
            rows.append((r["run"], lv, ratio, term))
        cells: dict[str, Any] = {}
        for cell in CELLS:
            s, c = cell.split("/")
            cells[cell] = _cov([lv for run, lv, *_ in rows if run["set"] == s and run["clutter"] == c])
        isis = [(run, lv, ratio) for run, lv, ratio, _ in rows if run["set"] == "isis1"]
        for q in sorted({run["quality_index"] for run, *_ in isis}):
            cells[f"isis1 quality {q}"] = _cov([lv for run, lv, _ in isis if run["quality_index"] == q])
        for band in FN_BANDS:
            cells[f"isis1 f_N {band}"] = _cov([lv for run, lv, _ in isis if run.get("fn_band") == band])
        for c in ("off", "on"):
            cells[f"isis1/{c}, flagged (f1/f0 >= 1.2)"] = _cov([lv for run, lv, ratio in isis if run["clutter"] == c and ratio >= 1.2])
        out["cases"][name] = cells
        if name == "on, 500 km shape, first level":
            out["runs"] = [{"run_id": run["run_id"], "set": run["set"], "clutter": run["clutter"], "ratio_used": ratio, "term_m": term}
                           for run, _, ratio, term in rows]
    return out


def _fmt(c: dict[str, Any], key: str, spec: str) -> str:
    v = c.get(key)
    return "-" if v is None or not np.isfinite(v) else format(v, spec)


def _summary(res: dict[str, Any], pinned_metrics: dict[str, Any], pinned: str = PINNED) -> str:
    lines = ["Coverage of the retrieved heights by the total sigma, with the first-lamina term off and on, recomputed from the pinned "
             f"`{pinned}` (starting value `{VARIANT}`).  Off must equal the pinned run.", ""]
    head = ("| Cell | Case | Points | Within 1 | Within 2 | Beyond 3 | Too high, of outside 1 | Random | Debiased | "
            "Mean error (m) | Pred. bias (m) | Median total sigma (m) |")
    lines += [head, "|" + "---|" * 12]
    groups = list(next(iter(res["cases"].values())).keys())
    for cell in groups:
        for name, cells in res["cases"].items():
            c = cells[cell]
            if not c.get("n"):
                continue
            lines.append(f"| {cell} | {name} | {c['n']} | {_fmt(c, 'within_1', '.3f')} | {_fmt(c, 'within_2', '.3f')} | "
                         f"{_fmt(c, 'beyond_3', '.3f')} | {_fmt(c, 'outside_1_high_share', '.2f')} | {_fmt(c, 'within_1_random', '.3f')} | "
                         f"{_fmt(c, 'within_1_debiased', '.3f')} | {_fmt(c, 'mean_error_m', '.0f')} | "
                         f"{_fmt(c, 'mean_predicted_bias_m', '.0f')} | {_fmt(c, 'median_total_sigma_m', '.0f')} |")
    lines.append("")
    runs = res["runs"]
    lines += ["### The term by set (500 km shape, first level)", "", "| Set / clutter | Runs | f1/f0 > 1.1 (term not zero) | f1/f0 >= 1.2 (flag) | "
              "Largest f1/f0 | Largest term (km) |", "|---|---|---|---|---|---|"]
    for cell in CELLS:
        s, c = cell.split("/")
        rr = [r for r in runs if r["set"] == s and r["clutter"] == c and np.isfinite(r["ratio_used"])]
        if not rr:
            continue
        lines.append(f"| {cell} | {len(rr)} | {sum(r['term_m'] > 0 for r in rr)} | {sum(r['ratio_used'] >= 1.2 for r in rr)} | "
                     f"{max(r['ratio_used'] for r in rr):.3f} | {max(r['term_m'] for r in rr) / 1e3:.1f} |")
    lines.append("")
    if pinned_metrics:
        lines += ["### Check: the case `off` against the pinned run's own metrics", "", "| Cell | Within 1, pinned | Within 1, here | Within 2, pinned | Within 2, here |",
                  "|---|---|---|---|---|"]
        for cell in CELLS:
            p = pinned_metrics.get(f"{VARIANT}|{cell}", {})
            h = res["cases"]["off"][cell]
            lines.append(f"| {cell} | {p.get('within_1', float('nan')):.4f} | {h['within_1']:.4f} | {p.get('within_2', float('nan')):.4f} | {h['within_2']:.4f} |")
        lines.append("")
    lines += ["Route two (`tab:wp6routetwo`) uses the random sigma `alt_sigma_m`, which the term never enters, so its sigma_z does not change "
              "with the switch; the Chapman rows above give the runs whose term is not zero.", ""]
    return "\n".join(lines)


@register_study(
    "wp6_first_lamina_budget",
    description="WP6 first-lamina step 2: the coverage with the first-lamina term off and on, from the pinned coverage runs",
    work_packages=["WP6"],
    claims=["C2"],
    status="implemented",
    requirements=["SCI-18", "SCI-05", "SCI-07"],
)
def run(out_dir: Path, *, config: dict[str, Any], manifest: Any) -> StudyResult:
    from tss.config import repo_root
    from tss.l4_retrieval.first_lamina import load_first_lamina_table

    opts = dict(config.get("wp6_first_lamina_budget", {}) or {})
    root = Path(opts.get("reference_root") or (repo_root() / "data" / "reference"))
    pinned = str(opts.get("coverage") or PINNED)
    folder = root / pinned
    table = load_first_lamina_table()
    runs = load_runs(folder)
    res = evaluate(runs, table)
    pinned_metrics = json.loads((folder / "wp6_coverage.json").read_text(encoding="utf-8")).get("table", {})
    out_dir.mkdir(parents=True, exist_ok=True)
    p_json = out_dir / "wp6_first_lamina_budget.json"
    p_json.write_text(json.dumps({"pinned": pinned, "variant": VARIANT, "table_provenance": table.provenance,
                                  "cases": res["cases"]}, indent=1, default=float) + "\n", encoding="utf-8")
    p_runs = out_dir / "wp6_first_lamina_budget_runs.csv"
    with p_runs.open("w", encoding="utf-8", newline="") as fh:
        wr = csv.DictWriter(fh, fieldnames=["run_id", "set", "clutter", "ratio_used", "term_m"])
        wr.writeheader()
        wr.writerows(res["runs"])
    metrics = {f"{case}|{cell}": {k: v for k, v in cells[cell].items() if k in ("n", "within_1", "within_2", "beyond_3", "mean_predicted_bias_m")}
               for case, cells in res["cases"].items() for cell in CELLS}
    return StudyResult(outputs=[p_json, p_runs], summary=_summary(res, pinned_metrics, pinned), metrics=metrics)
