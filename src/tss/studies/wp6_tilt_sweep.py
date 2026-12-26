"""Layer: studies
WP: WP6
Claims: C2
Status: implemented
Requirements: SCI-07, SCI-18

WP6 close-out: the height sigma of the budget across the tilt of the isodensity surfaces, 0 to 10 degrees (Andrew, 26 December 2026).

THE QUESTION
------------
The lateral bound ``|offset| tan(tilt)`` is the largest unsigned term of the budget at its default tilt of 10 deg and a small one at 1 deg.  How does the
total height sigma, and the coverage of the height error by it, change with the tilt, for each WP7 configuration, so that the performance of the
instrument can be stated across the conditions that are expected and not at one value?

WHAT IS DONE
------------
No chain run.  The tilt enters only the lateral term, so the pinned levels of ``wp6_budget`` (``wp6_p6d_budget``, the term evaluated at 10 deg) give the
offset of every retrieved level, and the total sigma and the coverage at any other tilt follow level by level (:mod:`tss.l4_retrieval.tilt_sweep`).
The study checks that against the pin: the median total at 10 deg and at 0 deg must equal the pinned ``sigma_h_total_m`` and
``sigma_h_total_no_lateral_m`` of every configuration.  Per configuration, clutter on, off and both, at 0 to 10 deg in steps of 1 (and 0.5), it writes the
lateral term, the total sigma, its ratio to the total without the term, the SCI-18 coverage statement, the tilt at which the total is 10 % above
its no-lateral value, and the tilts that are expected (:data:`tss.l4_retrieval.tilt_sweep.EXPECTED_TILTS`).

RUNNING
-------
``tss study wp6_tilt_sweep --out results/wp6_tilt_sweep --strict`` (seconds).  Options under ``wp6_tilt_sweep``: ``pin`` (a folder of ``data/reference``,
default ``wp6_p6d_budget``), ``reference_tilt_deg`` (the tilt of the lateral term in that pin, 10), ``tilts_deg``.
"""

from __future__ import annotations

import csv
import json
import math
from pathlib import Path
from typing import Any

from tss.l4_retrieval import tilt_sweep as ts
from tss.l4_retrieval.error_budget import BIAS_TERMS
from tss.studies import StudyResult, register_study

DEFAULT_PIN = "wp6_p6d_budget"
RATIO_MARK = 1.1
"""The total sigma 10 % above its value without the lateral term."""
COLUMNS = ["configuration", "clutter", *ts.sweep_cell([1.0], {}, [0.0], [0.0], (0.0,))[0].keys()]


def _clutter_of(run_id: str) -> str:
    return str(run_id).rsplit(":", 1)[-1]


def sweep_levels(df: Any, tilts: tuple[float, ...], reference_tilt_deg: float) -> list[dict[str, Any]]:
    """Every configuration of a levels table at each tilt, for clutter on, off and both."""
    rows: list[dict[str, Any]] = []
    for name in sorted(df["configuration"].unique()):
        d = df[df["configuration"] == name]
        clutter = d["run_id"].map(_clutter_of)
        for cl in ("on", "off", "all"):
            sel = d[clutter == cl] if cl != "all" else d
            if sel.empty:
                continue
            others = {t: sel[f"bias_{t}_m"].to_numpy(dtype=float) for t in BIAS_TERMS if t != "lateral_gradient" and f"bias_{t}_m" in sel}
            off = ts.offsets_m(sel["bias_lateral_gradient_m"].to_numpy(dtype=float), reference_tilt_deg)
            for r in ts.sweep_cell(sel["alt_sigma_m"].to_numpy(dtype=float), others, off, sel["height_error_m"].to_numpy(dtype=float), tilts):
                rows.append({"configuration": name, "clutter": cl, **r})
    return rows


def _write(path: Path, cols: list[str], rows: list[dict[str, Any]]) -> None:
    with path.open("w", encoding="utf-8", newline="") as fh:
        wr = csv.DictWriter(fh, fieldnames=cols, extrasaction="ignore")
        wr.writeheader()
        for r in rows:
            wr.writerow({k: (repr(v) if isinstance(v, float) else v) for k, v in r.items()})


def check_against_pin(rows: list[dict[str, Any]], pin_table: Any, reference_tilt_deg: float) -> dict[str, float]:
    """Largest difference of the sweep at the reference tilt and at 0 deg from the pinned table's totals (case ``all``, clutter on), metres."""
    worst = {"at_reference_tilt_m": 0.0, "at_zero_tilt_m": 0.0}
    sel = pin_table[(pin_table["basis"] == "case") & (pin_table["cell"] == "all") & (pin_table["clutter"] == "on")]
    for _, p in sel.iterrows():
        for tilt, col, key in ((reference_tilt_deg, "sigma_h_total_m", "at_reference_tilt_m"), (0.0, "sigma_h_total_no_lateral_m", "at_zero_tilt_m")):
            mine = [r for r in rows if r["configuration"] == p["configuration"] and r["clutter"] == "on" and abs(r["tilt_deg"] - tilt) < 1e-9]
            if mine:
                worst[key] = max(worst[key], abs(mine[0]["total_median_m"] - float(p[col])))
    return worst


@register_study(
    "wp6_tilt_sweep",
    description="WP6 close-out: the total height sigma and its coverage across the tilt of the isodensity surfaces, 0 to 10 deg",
    work_packages=["WP6", "WP7"],
    claims=["C2"],
    status="implemented",
    requirements=["SCI-07", "SCI-18"],
)
def run(out_dir: Path, *, config: dict[str, Any], manifest: Any) -> StudyResult:
    import gzip

    import pandas as pd

    from tss.config import repo_root

    opts = dict(config.get("wp6_tilt_sweep", {}) or {})
    pin = repo_root() / "data" / "reference" / str(opts.get("pin", DEFAULT_PIN))
    ref_tilt = float(opts.get("reference_tilt_deg", ts.REFERENCE_TILT_DEG))
    tilts = tuple(float(x) for x in (opts.get("tilts_deg") or (0.0, 0.5, 1.0, 1.5, 2.0, 3.0, 4.0, 5.0, 6.0, 7.0, 8.0, 9.0, 10.0)))
    lv, tbl = pin / "wp6_budget_levels.csv.gz", pin / "wp6_budget_table.csv"
    for p in (lv, tbl):
        if not p.exists():
            raise FileNotFoundError(f"{p} not found; the sweep reads the pinned wp6_budget run")
        manifest.add_input(p, role="pinned wp6_budget run read by the tilt sweep")
    with gzip.open(lv, "rt", encoding="utf-8") as fh:
        levels = pd.read_csv(fh)
    rows = sweep_levels(levels, tilts, ref_tilt)
    table = pd.read_csv(tbl)
    check = check_against_pin(rows, table, ref_tilt)

    out_dir.mkdir(parents=True, exist_ok=True)
    p_csv = out_dir / "wp6_tilt_sweep.csv"
    _write(p_csv, COLUMNS, rows)
    per_config: dict[str, dict[str, Any]] = {}
    for name in sorted({r["configuration"] for r in rows}):
        mine = [r for r in rows if r["configuration"] == name and r["clutter"] == "on"]
        at0 = next(r for r in mine if r["tilt_deg"] == 0.0)
        ref = next(r for r in mine if abs(r["tilt_deg"] - ref_tilt) < 1e-9)
        med_off = ref["lateral_median_m"] / math.tan(math.radians(ref_tilt))
        per_config[name] = {
            "total_at_0_m": at0["total_median_m"], "total_at_reference_m": ref["total_median_m"],
            "lateral_equals_total_without_it_at_deg": math.degrees(math.atan(at0["total_median_m"] / med_off)) if med_off > 0 else math.nan,
            f"total_{RATIO_MARK:g}_times_at_deg": ts.tilt_for_ratio(mine, RATIO_MARK),
        }
    (out_dir / "wp6_tilt_sweep.json").write_text(json.dumps(
        {"pin": pin.name, "reference_tilt_deg": ref_tilt, "tilts_deg": list(tilts), "ratio_mark": RATIO_MARK,
         "expected_tilts": [{"label": a, "low_deg": b, "high_deg": c, "source": d} for a, b, c, d in ts.EXPECTED_TILTS],
         "check_against_pin_m": check, "per_configuration_clutter_on": per_config}, indent=1, default=float) + "\n", encoding="utf-8")
    summary = _summary(rows, per_config, check, pin.name, ref_tilt)
    metrics = {"n_rows": len(rows), "check_at_reference_tilt_m": check["at_reference_tilt_m"], "check_at_zero_tilt_m": check["at_zero_tilt_m"]}
    return StudyResult(outputs=[p_csv, out_dir / "wp6_tilt_sweep.json"], summary=summary, metrics=metrics)


def _f(v: float, nd: int = 0) -> str:
    return "-" if v != v else f"{v:.{nd}f}"


def _summary(rows: list[dict[str, Any]], per_config: dict[str, dict[str, Any]], check: dict[str, float], pin: str, ref_tilt: float) -> str:
    lines = [f"The pinned `{pin}` levels (the lateral term at {ref_tilt:g} deg) re-evaluated at each tilt; no chain run.  Check against the pinned table: largest difference of "
             f"the median total sigma {check['at_reference_tilt_m']:.2g} m at {ref_tilt:g} deg and {check['at_zero_tilt_m']:.2g} m at 0 deg.", "",
             "Expected tilts: " + "; ".join(f"{a} {b:g} to {c:g} deg ({d})" for a, b, c, d in ts.EXPECTED_TILTS) + ".", "",
             "### Median total height sigma (m) against tilt, six Chapman profiles, clutter on", "",
             "| Configuration | 0 deg | 1 deg | 2 deg | 3 deg | 5 deg | 10 deg | ratio at 3 deg | ratio at 10 deg | tilt at +10 % (deg) | lateral = rest at (deg) |", "|---|---|---|---|---|---|---|---|---|---|---|"]
    for name, pc in per_config.items():
        mine = {r["tilt_deg"]: r for r in rows if r["configuration"] == name and r["clutter"] == "on"}
        cells = " | ".join(_f(mine[t]["total_median_m"]) if t in mine else "-" for t in (0.0, 1.0, 2.0, 3.0, 5.0, 10.0))
        lines.append(f"| {name} | {cells} | {_f(mine[3.0]['total_over_no_lateral'], 2)} | {_f(mine[10.0]['total_over_no_lateral'], 2)} | "
                     f"{_f(pc[f'total_{RATIO_MARK:g}_times_at_deg'], 1)} | {_f(pc['lateral_equals_total_without_it_at_deg'], 1)} |")
    lines += ["", "### Share of points within 1 sigma (beyond 3 sigma) of the height error, clutter on", "",
              "| Configuration | 0 deg | 1 deg | 3 deg | 5 deg | 10 deg |", "|---|---|---|---|---|---|"]
    for name in per_config:
        mine = {r["tilt_deg"]: r for r in rows if r["configuration"] == name and r["clutter"] == "on"}
        cells = " | ".join(f"{mine[t]['within_1sigma']:.2f} ({mine[t]['beyond_3sigma']:.3f})" if t in mine else "-" for t in (0.0, 1.0, 3.0, 5.0, 10.0))
        lines.append(f"| {name} | {cells} |")
    lines += ["", "The SCI-05 and SCI-07 verdicts do not depend on the tilt.  The tilt is not measured for a pass: the expected tilts are those of the literature and of IRI's own gradients "
              "at three latitudes on one date, and the bound is an upper bound for a full-angle tilt in the meridian over the whole offset.", ""]
    return "\n".join(lines)


