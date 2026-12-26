"""Feasibility per cell of the WP7 trade study grid.

Layer:        study
WP:           WP7
Claims:       C2
Status:       partial
Requirements: INS-01a, INS-01b, INS-02, INS-03, INS-04, INS-05, INS-07, INS-10, INS-14, SCI-01, SCI-05,
              SCI-07, SCI-09, SCI-18

The grid is the one approved on 24 December 2026 (``Plans/WP7_design_note.md`` of the Dissertation
repository) and is stored in ``config/campaigns/trade_space.yaml``: four crossed axes (altitude, antenna
length, orbit class, solar level) and three one-factor slices (power, step dwell, sky level), for the A1
stepped sweep.  Each cell is one named instrument.  The study scores it on the 27 requirements of
:data:`tss.l5_assessment.feasibility.SUBSET`, reports every requirement with its source and scope, and
labels the cell with :func:`tss.l5_assessment.feasibility.cell_label`.  A cell is never reduced to a number.

INS-10, SCI-01 and SCI-18 are logged, not scored (Andrew, 24 December 2026): each record carries the counts of
scenes at its own threshold and goal with Wilson intervals and the spread of the achieved value, and the
label leaves them out.  SCI-05 and SCI-07 keep the 95 and 99 per cent bars of INS-01a.

What this phase (P1) does and does not do.  It builds the machinery and runs the **smoke grid**: the
Chapman set of ``wp6_campaign`` (two profiles by two seeds, clutter on, by default) through the cells named
under ``trade_space.smoke``, with every run's L5 verdicts kept, and it compares those runs with the pinned
``wp6_budget`` rows of the same runs.  Not yet done, and said so in every result: the IRI scene sets and the
coverage of the orbit class's samples (P2), the C3 and WP3 carries (P2), the slices (P2) and the full sweep
(P3, asked for first).  A requirement whose source is not in yet is ``not_evaluated``, so a smoke cell
never reads as closed.

RUNNING
-------
``tss study trade_space --out results/trade_space_smoke`` (two cells of four runs, a few minutes).
``--set 'trade_space.smoke.cells=["wp7_a1_700km_10m_o2"]'`` names other cells (the value is JSON).  ``python scripts/make_wp7_configurations.py``
writes the 32 configuration files of the crossed grid, and ``--check`` fails if they differ from it.
"""

from __future__ import annotations

import csv
import json
import os
import re
import time
from collections import Counter
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path
from typing import Any

import numpy as np

from tss.l4_retrieval.lateral_offset import DEFAULT_TILT_DEG
from tss.l5_assessment import feasibility as fe
from tss.studies import StudyResult, register_study

CONFIG_PATTERN = re.compile(r"^wp7_a1_(\d+)km_(\d+)m_(o[12])$")
"""The configuration files of the crossed grid; the older ``wp7_a1_900km_5m`` set has no orbit class."""

#: Requirements whose value varies by scene and is scored as a share of scenes against the bar (the note).
SHARE_REQUIREMENTS = fe.DISTRIBUTION_REQUIREMENTS
#: Of those, the ones that need the retrieval to start, and so the coverage of the orbit class's samples.
COVERAGE_REQUIREMENTS = ("SCI-05", "SCI-07")
#: Scene-dependent requirements with their own threshold and goal, logged without a pass or fail (Andrew, 24 Dec).
LOGGED_REQUIREMENTS = fe.LOGGED_REQUIREMENTS
COMPARED = ("sci05", "sci07_m", "ins10_db")
"""The run columns checked against the pinned ``wp6_budget`` rows."""

NOT_YET = {
    "carried": "the carry table of the WP5 and WP3 results is loaded in P2",
    "coverage": "coverage of the orbit class's samples by the sweep comes from the IRI scene sets, P2",
}


# -- the grid and its configuration files ---------------------------------------------------------


def load_grid(config: dict[str, Any]) -> dict[str, Any]:
    """The ``trade_space`` block of the campaign file, with the overrides of ``config`` laid over it."""
    import yaml

    from tss.config import resolve_path

    with open(resolve_path("trade_space", subdir="campaigns"), encoding="utf-8") as fh:
        block = dict(yaml.safe_load(fh)["trade_space"])
    return _merge(block, dict(config.get("trade_space") or {}))


def _merge(base: dict[str, Any], over: dict[str, Any]) -> dict[str, Any]:
    out = dict(base)
    for k, v in over.items():
        out[k] = _merge(out[k], v) if isinstance(v, dict) and isinstance(out.get(k), dict) else v
    return out


def configuration_text(altitude_km: int, antenna_length_m: int, orbit_class: str, inclination_deg: float) -> str:
    """The text of ``config/configurations/wp7_a1_<alt>km_<len>m_<class>.yaml``."""
    cls = orbit_class.lower()
    lines = [
        f"name: wp7_a1_{altitude_km}km_{antenna_length_m}m_{cls}",
        "description: >-",
        "  WP7 trade study cell (design note of 24 December 2026): the A1 stepped sweep, a circular",
        f"  orbit of {altitude_km} km at {inclination_deg:g} deg, orbit class {orbit_class}, and one antenna",
        f"  of {antenna_length_m} m deployed scale.  Written by scripts/make_wp7_configurations.py and not",
        "  edited by hand.",
        "orbit:",
        f"  altitude_m: {altitude_km * 1000:.1f}",
        f"  inclination_deg: {inclination_deg:g}",
        "  eccentricity: 0.0",
        "antenna_count: 1",
        f"antenna_length_m: {antenna_length_m:.1f}",
    ]
    return "\n".join(lines) + "\n"


def configuration_files(grid: dict[str, Any]) -> dict[str, str]:
    """File name to text for every crossed (altitude, antenna, orbit class) of the grid."""
    out: dict[str, str] = {}
    for o in grid["orbit_classes"]:
        for h in grid["altitudes_km"]:
            for a in grid["antenna_lengths_m"]:
                out[f"wp7_a1_{h}km_{a}m_{o.lower()}.yaml"] = configuration_text(
                    int(h), int(a), str(o), float(grid["inclination_deg"][o]))
    return out


def cell_from_configuration(name: str, conf: dict[str, Any]) -> fe.CellSpec:
    """The cell a configuration file stands for.  A file without an orbit class gets ``none`` and its own name."""
    alt_km = int(round(float(conf["orbit"]["altitude_m"]) / 1e3))
    length = int(round(float(conf["antenna_length_m"])))
    m = CONFIG_PATTERN.match(name)
    if m:
        return fe.CellSpec(alt_km, length, m.group(3).upper(), "chapman")
    return fe.CellSpec(alt_km, length, "none", "chapman")


# -- records of one cell --------------------------------------------------------------------------


def _verdicts(runs: list[dict[str, Any]], req: str) -> list[dict[str, Any]]:
    out = []
    for r in runs:
        rec = (r.get("assessment") or {}).get(req)
        if rec is not None:
            out.append(rec)
    return out


def requirement_records(runs: list[dict[str, Any]], cell: fe.CellSpec, *, bar_threshold: float, bar_goal: float,
                        covered: tuple[int, int] | None = None) -> dict[str, dict[str, Any]]:
    """One record per requirement of the subset for a cell, from the L5 verdicts of its chain runs."""
    out: dict[str, dict[str, Any]] = {}
    for req in fe.SUBSET:
        scope, why = fe.scope_of(req, orbit_class=cell.orbit_class)
        rec: dict[str, Any] = {"requirement": req, "group": fe.group_of(req), "source": fe.source_of(req),
                               "scope": scope, "scope_reason": why, "scored": fe.is_scored(req), "verdict": "not_evaluated",
                               "margin": None,
                               "marginal": False, "n_runs": 0, "reason": ""}
        out[req] = rec
        if scope == "out":
            continue
        if not fe.evaluable_in_sweep(req, cell.sweep):
            rec["reason"] = f"no {cell.sweep} value without a chain result"
            continue
        if rec["source"] == "carried":
            rec["reason"] = NOT_YET["carried"]
            continue
        got = _verdicts(runs, req)
        ver = [str(g.get("verdict", "not_evaluated")) for g in got]
        used = [v for v in ver if v != "not_evaluated"]
        rec["n_runs"] = len(used)
        if not used:
            rec["reason"] = "not evaluated in any run" if got else "no run carried this requirement"
            continue
        margins = [g["margin"] for g in got if g.get("margin") is not None and g.get("verdict") != "not_evaluated"]
        rec["margin"] = float(np.median(margins)) if margins else None
        rec["threshold"] = got[0].get("threshold")
        achieved = [g["achieved"] for g in got if isinstance(g.get("achieved"), (int, float))]
        rec["achieved_median"] = float(np.median(achieved)) if achieved else None
        if req in LOGGED_REQUIREMENTS:
            margins_all = [g["margin"] for g in got if g.get("verdict") != "not_evaluated" and g.get("margin") is not None]
            rec.update(fe.logged_statistics(used, achieved, margins_all), scored=False, verdict="logged")
            for key in ("ci_threshold", "ci_goal"):
                if key in rec:
                    rec[key] = list(rec[key])
        elif req in SHARE_REQUIREMENTS:
            k_t = sum(v in ("threshold", "goal") for v in used)
            k_g = sum(v == "goal" for v in used)
            if req in COVERAGE_REQUIREMENTS:
                tv = fe.two_step_verdict(covered, (k_t, k_g, len(used)), bar_threshold=bar_threshold, bar_goal=bar_goal)
                step2 = tv["step2"]
                rec.update(verdict=tv["verdict"], marginal=tv["marginal"], reason=tv.get("reason", ""))
                if tv["verdict"] == "not_evaluated" and covered is None:
                    rec["reason"] = NOT_YET["coverage"]
            else:
                step2 = fe.share_verdict(k_t, k_g, len(used), bar_threshold=bar_threshold, bar_goal=bar_goal)
                rec.update(verdict=step2["verdict"], marginal=step2["marginal"])
            rec.update(share_threshold=step2["share_threshold"], share_goal=step2["share_goal"],
                       ci_threshold=list(step2["ci_threshold"]), step2_verdict=step2["verdict"])
        else:
            worst = min(used, key=lambda v: {"fail": 0, "threshold": 1, "goal": 2}[v])
            rec["verdict"] = worst
            rec["scene_dependent"] = len(set(used)) > 1
    return out


# -- the check against the pinned rows ------------------------------------------------------------


def reference_check(runs: list[dict[str, Any]], ref_dir: Path) -> dict[str, Any]:
    """The smoke runs against the same runs in a pinned ``wp6_budget``-style ``..._runs.csv``."""
    path = next(iter(sorted(ref_dir.glob("*_runs.csv"))), None)
    if path is None:
        return {"available": False, "reason": f"no *_runs.csv in {ref_dir}"}
    with path.open(encoding="utf-8", newline="") as fh:
        ref = {(r["configuration"], r["run_id"]): r for r in csv.DictReader(fh)}
    worst = dict.fromkeys(COMPARED, 0.0)
    matched, missing = 0, []
    for r in runs:
        key = (r["configuration"], r["run_id"])
        pin = ref.get(key)
        if pin is None or r.get("error"):
            missing.append(f"{key[0]} {key[1]}")
            continue
        matched += 1
        for col in COMPARED:
            a, b = float(r.get(col, "nan")), float(pin[col])
            if np.isfinite(a) and np.isfinite(b):
                worst[col] = max(worst[col], abs(a - b) / max(abs(b), 1e-12))
    return {"available": True, "file": path.name, "runs_compared": matched, "runs_not_found": missing,
            "largest_relative_difference": worst}


# -- the study ------------------------------------------------------------------------------------


def _write_csv(path: Path, cols: list[str], rows: list[dict[str, Any]]) -> None:
    with path.open("w", encoding="utf-8", newline="") as fh:
        wr = csv.DictWriter(fh, fieldnames=cols, extrasaction="ignore")
        wr.writeheader()
        for r in rows:
            wr.writerow({k: (repr(v) if isinstance(v, float) else v) for k, v in r.items()})


@register_study(
    "trade_space",
    description="Feasibility per cell of the WP7 trade study grid (P1: machinery and the smoke grid)",
    work_packages=["WP7"],
    claims=["C2"],
    status="partial",
    requirements=["INS-01a", "INS-01b", "INS-02", "INS-03", "INS-04", "INS-05", "INS-07", "INS-10", "INS-14",
                  "SCI-01", "SCI-05", "SCI-07", "SCI-09", "SCI-18"],
)
def run(out_dir: Path, *, config: dict[str, Any], manifest: Any) -> StudyResult:
    from tss.config import load_yaml, repo_root, resolve_path
    from tss.studies import wp6_budget as wb
    from tss.studies import wp6_campaign as wc

    t0 = time.perf_counter()
    block = load_grid(config)
    grid = block["grid"]
    smoke = dict(block["smoke"])
    bars = {"bar_threshold": float(block["verdict"]["bar_threshold"]), "bar_goal": float(block["verdict"]["bar_goal"])}
    arithmetic = fe.count_runs(grid)
    manifest.seeds = {**dict(getattr(manifest, "seeds", {}) or {}), "chapman_noise": list(smoke["seeds"])}
    workers = int(smoke.get("workers") or max((os.cpu_count() or 2) - 2, 1))
    unc = {**wb.UNCERTAINTY, "lateral_tilt_deg": DEFAULT_TILT_DEG}

    cell_rows: list[dict[str, Any]] = []
    record_rows: list[dict[str, Any]] = []
    all_runs: list[dict[str, Any]] = []
    per_cell: dict[str, dict[str, Any]] = {}
    for name in smoke["cells"]:
        opts = {**wc.DEFAULTS, "configuration": name, "isis_sample": 0, "profiles": list(smoke["profiles"]),
                "seeds": list(smoke["seeds"]), "clutter": list(smoke["clutter"]), "uncertainty": unc,
                "keep_assessment": True}
        wc._init(config, opts)
        jobs = wc.job_list(opts, 0)
        results: dict[str, dict[str, Any]] = {}
        with ProcessPoolExecutor(max_workers=max(1, min(workers, len(jobs))), initializer=wc._init,
                                 initargs=(config, opts)) as ex:
            futs = {ex.submit(wc.run_job, j): j for j in jobs}
            for fut in as_completed(futs):
                results[wc.run_id(futs[fut])] = fut.result()
        runs = [dict(results[wc.run_id(j)]["run"], configuration=name) for j in jobs]
        for r in runs:
            r["assessment"] = json.loads(r["assessment"]) if r.get("assessment") else {}
        conf = load_yaml(resolve_path(name, subdir="configurations"))
        cell = cell_from_configuration(name, conf)
        good = [r for r in runs if not r.get("error")]
        records = requirement_records(good, cell, **bars)
        lab = fe.cell_label(records)
        row = {"cell": name, **{k: v for k, v in cell.as_dict().items() if k != "cell"}, "label": lab["label"],
               "binding": lab["binding"], "failing": ";".join(lab["failing"]), "n_in_scope": lab["n_in_scope"],
               "n_evaluated": lab["n_evaluated"], "marginal": ";".join(lab["marginal"]), "runs": len(runs),
               "runs_failed": len(runs) - len(good)}
        cell_rows.append(row)
        for rec in records.values():
            record_rows.append({"cell": name, **{k: v for k, v in rec.items() if not isinstance(v, (list, dict))}})
        all_runs += runs
        per_cell[name] = {"cell": cell.as_dict(), "label": lab, "wall_s": time.perf_counter() - t0}

    ref = reference_check(all_runs, repo_root() / "data" / "reference" / str(smoke["reference"]))
    outputs: list[Path] = []
    p = out_dir / "trade_space_cells.csv"
    _write_csv(p, list(cell_rows[0]) if cell_rows else [], cell_rows)
    outputs.append(p)
    rec_cols = sorted({k for r in record_rows for k in r}, key=lambda k: (k != "cell", k != "requirement", k))
    p = out_dir / "trade_space_records.csv"
    _write_csv(p, rec_cols, record_rows)
    outputs.append(p)
    run_cols = sorted({k for r in all_runs for k in r if k != "assessment"}, key=lambda k: (k != "configuration", k != "run_id", k))
    p = out_dir / "trade_space_runs.csv"
    _write_csv(p, run_cols, [{**r, "assessment": ""} for r in all_runs])
    outputs.append(p)
    p = out_dir / "trade_space.json"
    p.write_text(json.dumps({"trade_space": block, "subset": list(fe.SUBSET), "subset_sha256": fe.subset_hash(),
                             "groups": fe.GROUPS, "run_arithmetic": arithmetic, "reference_check": ref,
                             "cells": per_cell}, indent=2, default=str), encoding="utf-8")
    outputs.append(p)
    wall = time.perf_counter() - t0
    summary = _summary(cell_rows, record_rows, ref, arithmetic, smoke, wall, workers)
    diff = ref.get("largest_relative_difference", {})
    failed = [r for r in all_runs if r.get("error")]
    if failed:
        summary += (f"\n**{len(failed)} of {len(all_runs)} chain runs failed**, so the cells above are not a result.  "
                    f"First error: {failed[0]['configuration']} {failed[0]['run_id']}: {failed[0]['error']}\n")
    metrics = {"n_cells": len(cell_rows), "n_runs": len(all_runs), "n_runs_failed": len(failed),
               "reference_largest_relative_difference": max(diff.values(), default=float("nan")),
               "grid_total_runs": arithmetic["total"]}
    return StudyResult(outputs=outputs, summary=summary, metrics=metrics, exit_code=1 if failed else 0)


def _summary(cells: list[dict[str, Any]], records: list[dict[str, Any]], ref: dict[str, Any], arithmetic: dict[str, int],
             smoke: dict[str, Any], wall_s: float, workers: int) -> str:
    n_runs = sum(int(c["runs"]) for c in cells)
    lines = [f"P1 smoke grid: {len(cells)} cells, {n_runs} chain runs, {wall_s / 60:.1f} min wall on {workers} workers.  "
             f"Chapman profiles {', '.join(smoke['profiles'])} by seeds {smoke['seeds']}, clutter {smoke['clutter']}.  "
             "Four runs per cell say nothing about a share, so every share verdict below is a check of the machinery.  "
             "INS-10, SCI-01 and SCI-18 are logged and form no verdict.", "",
             "| Cell | Label | Binding | Evaluated | Marginal |", "|---|---|---|---|---|"]
    for c in cells:
        lines.append(f"| {c['cell']} | {c['label']} | {c['binding'] or '-'} | {c['n_evaluated']} of {c['n_in_scope']} | {c['marginal'] or '-'} |")
    cnt = Counter((r["verdict"], r["source"]) for r in records if r["scope"] == "in")
    lines += ["", "Requirement records in scope, by verdict and source: "
              + ", ".join(f"{v} / {s} {n}" for (v, s), n in sorted(cnt.items())) + ".", ""]
    if ref.get("available"):
        d = ref["largest_relative_difference"]
        lines.append(f"Against the pinned rows of {ref['file']}: {ref['runs_compared']} runs compared, largest relative "
                     "difference " + ", ".join(f"{k} {v:.2e}" for k, v in d.items()) + ".  "
                     + (f"Not found in the pin: {len(ref['runs_not_found'])}." if ref["runs_not_found"] else ""))
    else:
        lines.append(f"The pinned rows were not available ({ref.get('reason')}).")
    lines += ["", f"Grid arithmetic of the design note: {arithmetic['crossed_cells']} crossed cells and "
              f"{arithmetic['total']:,} chain runs for the full sweep ({arithmetic['crossed_iri']:,} IRI scenes, "
              f"{arithmetic['chapman']:,} Chapman, {arithmetic['slices']:,} slices).  Not yet in: the IRI scene sets and "
              "the coverage of the orbit class (P2), the C3 and WP3 carries (P2), the slices (P2), the full sweep (P3).", ""]
    return "\n".join(lines)
