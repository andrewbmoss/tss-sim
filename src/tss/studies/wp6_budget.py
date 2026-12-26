"""Layer: studies
WP: WP6
Claims: C2
Status: implemented
Requirements: SCI-05, SCI-07, SCI-18

WP6 Phase 6a: the two budget tables per configuration for WP7 (random; bias), at the standard cases
and by plasma-frequency band.

For each configuration named in ``wp6_budget.configurations`` the study runs the Chapman set of
``wp6_campaign`` (the six ``wp4_campaign`` profiles by five noise seeds, clutter on and off, 60 chain
runs) with the whole uncertainty step on, **including every optional bias term** (first lamina, field
model and the lateral gradient of WP6 Phase 4 at the default tilt, 10 degrees since 26 December 2026), keeps the per-point terms through
a levels hook, and cuts the points into the cells of :mod:`tss.l4_retrieval.budget_tables`.  The
default grid is the A1 stepped sweep at 900 and 1400 km with antennas of 5, 10, 20 and 40 m
(``config/configurations/wp7_a1_*``), and the 500 km, 5 m baseline as the control: its random sigma
and its terms must equal those of the pinned ``wp5_rebaseline_coverage`` run, and the summary says by
how much they differ (nothing, to rounding).

Not covered: the A2 sweep (the tracker and L3 chain are built for the A1 stepped sweep, so no A2 chain
result exists), the orbit classes O1 to O3 (they set local time and latitude, which the Chapman cases
override), ISIS-1 (measured records at ISIS-1's own altitudes and instrument, not a grid point) and
any altitude or antenna off the grid.

RUNNING
-------
``tss study wp6_budget --out data/reference/wp6_budget --strict`` (9 configurations of 60 runs, about
10 to 15 minutes on 17 workers).  Options in the ``wp6_budget`` block: ``configurations``, ``profiles``,
``seeds``, ``clutter``, ``workers``, ``tilt_deg``, ``control_reference``.
"""

from __future__ import annotations

import csv
import gzip
import json
import os
import time
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path
from typing import Any

import numpy as np

from tss.l4_retrieval import budget_tables as bt
from tss.l4_retrieval.error_budget import BIAS_TERMS
from tss.l4_retrieval.lateral_offset import DEFAULT_TILT_DEG
from tss.studies import StudyResult, register_study

ALTITUDES_KM = (900, 1400)
ANTENNAS_M = (5, 10, 20, 40)
CONTROL = "leo_500km_single"
GRID = tuple(bt.configuration_name(h, a) for h in ALTITUDES_KM for a in ANTENNAS_M)
UNCERTAINTY = {"calibration": "default", "bias": True, "jacobian_method": "frozen", "f0_method": "normal_quadrature",
               "first_lamina": True, "field_model": True, "lateral_offset": True}
"""What the uncertainty step is given: every optional term on, so each value is shown."""
DEFAULTS: dict[str, Any] = {
    "configurations": [CONTROL, *GRID], "profiles": None, "seeds": [1, 2, 3, 4, 5], "clutter": ["on", "off"],
    "workers": None, "tilt_deg": DEFAULT_TILT_DEG, "control_reference": "wp5_rebaseline_coverage",
}


def extra_levels(res: Any, tiers: dict[str, Any], platform: Any) -> dict[str, np.ndarray]:
    """Each bias term by retrieved point (``bias_<term>_m``), from the run's own flags (runs in the worker)."""
    prof = res.retrieved
    n = int(np.asarray(prof.alt_m).size)
    levels = dict((prof.flags or {}).get("bias_budget_levels_m") or {})
    return {f"bias_{t}_m": np.asarray(levels.get(t, np.full(n, np.nan)), dtype=float) for t in BIAS_TERMS}


def _levels_of_rows(results: list[dict[str, Any]]) -> dict[str, dict[str, np.ndarray]]:
    return {r["run"]["run_id"]: {k: np.asarray(v, dtype=float) for k, v in r["levels"].items()}
            for r in results if r["levels"] is not None and not r["run"].get("error")}


def compare_control(results: list[dict[str, Any]], ref_dir: Path) -> dict[str, Any]:
    """Largest difference of the control's levels from the pinned run of the same Chapman cases."""
    path = ref_dir / "wp6_campaign_levels.csv.gz"
    if not path.exists():
        return {"available": False}
    ref: dict[tuple[str, int], dict[str, float]] = {}
    with gzip.open(path, "rt", newline="", encoding="utf-8") as fh:
        for rec in csv.DictReader(fh):
            if rec["run_id"].startswith("chapman:"):
                ref[(rec["run_id"], int(rec["level"]))] = {k: float(v) for k, v in rec.items()
                                                          if k not in ("run_id", "level") and v != ""}
    names = ["alt_sigma_m", "sigma_range_m", "sigma_f0_m", "ne_sigma", "height_error_m",
             *[f"bias_{t}_m" for t in BIAS_TERMS if t != "lateral_gradient"]]
    worst: dict[str, float] = {}
    worst_abs: dict[str, float] = {}
    matched = 0
    lv = _levels_of_rows(results)
    for rid, cols in lv.items():
        n = len(cols["alt_m"])
        for k in range(n):
            r = ref.get((rid, k))
            if r is None:
                continue
            matched += 1
            for name in names:
                if name in r and name in cols and np.isfinite(r[name]) and np.isfinite(cols[name][k]):
                    scale = max(abs(r[name]), 1.0)
                    worst[name] = max(worst.get(name, 0.0), abs(cols[name][k] - r[name]) / scale)
                    worst_abs[name] = max(worst_abs.get(name, 0.0), abs(cols[name][k] - r[name]))
    return {"available": True, "points_matched": matched, "points_run": int(sum(len(c["alt_m"]) for c in lv.values())),
            "largest_relative_difference": worst,
            "largest_absolute_difference": worst_abs}


@register_study(
    "wp6_budget",
    description="WP6 Phase 6a: the two budget tables (random; bias) per WP7 configuration, by case and by f_N band",
    work_packages=["WP6", "WP7"],
    claims=["C2"],
    status="implemented",
    requirements=["SCI-05", "SCI-07", "SCI-18"],
)
def run(out_dir: Path, *, config: dict[str, Any], manifest: Any) -> StudyResult:
    from tss.config import repo_root
    from tss.studies import wp6_campaign as wc

    t0 = time.perf_counter()
    copts = {**DEFAULTS, **dict(config.get("wp6_budget", {}) or {})}
    unc = {**UNCERTAINTY, "lateral_tilt_deg": float(copts["tilt_deg"])}
    manifest.seeds = {**dict(getattr(manifest, "seeds", {}) or {}), "chapman_noise": list(copts["seeds"])}
    workers = int(copts["workers"] or max((os.cpu_count() or 2) - 2, 1))
    all_rows: list[dict[str, Any]] = []
    all_runs: list[dict[str, Any]] = []
    control: dict[str, Any] = {"available": False}
    level_cols: list[str] = []
    level_rows: list[list[Any]] = []
    per_config: dict[str, dict[str, Any]] = {}
    for name in copts["configurations"]:
        opts = {**wc.DEFAULTS, "configuration": name, "isis_sample": 0, "profiles": copts["profiles"],
                "seeds": list(copts["seeds"]), "clutter": list(copts["clutter"]), "uncertainty": unc,
                "levels_hook": "tss.studies.wp6_budget:extra_levels"}
        wc._init(config, opts)
        jobs = wc.job_list(opts, 0)
        w = max(1, min(workers, len(jobs)))
        results: dict[str, dict[str, Any]] = {}
        with ProcessPoolExecutor(max_workers=w, initializer=wc._init, initargs=(config, opts)) as ex:
            futs = {ex.submit(wc.run_job, j): j for j in jobs}
            for fut in as_completed(futs):
                results[wc.run_id(futs[fut])] = fut.result()
        ordered = [results[wc.run_id(j)] for j in sorted(jobs, key=lambda j: (str(j[1]), j[2], j[3]))]
        good = [r for r in ordered if r["levels"] is not None and not r["run"].get("error")]
        runs = [dict(r["run"]) for r in ordered]
        lv = _levels_of_rows(ordered)
        rows = bt.build_rows(name, [r["run"] for r in good], lv)
        all_rows += rows
        all_runs += [{"configuration": name, **r} for r in runs]
        if name == CONTROL:
            control = compare_control(ordered, repo_root() / "data" / "reference" / str(copts["control_reference"]))
        conf = wc._S["conf"]
        per_config[name] = {"altitude_km": float(conf["orbit"]["altitude_m"]) / 1e3, "antenna_length_m": float(conf["antenna_length_m"]),
                            "runs": len(runs), "failed": len(runs) - len(good), "wall_s": time.perf_counter() - t0}
        for r in good:
            cols = r["levels"]
            if not level_cols:
                level_cols = sorted(cols)
            for k in range(len(cols["alt_m"])):
                level_rows.append([name, r["run"]["run_id"], k, *(repr(float(cols[c][k])) for c in level_cols)])

    outputs: list[Path] = []
    table_cols: list[str] = []
    for r in all_rows:
        for k in r:
            if k not in table_cols:
                table_cols.append(k)
    p_all = out_dir / "wp6_budget_table.csv"
    _write_csv(p_all, table_cols, all_rows)
    outputs.append(p_all)
    for tab in ("random", "bias"):
        cols = bt.columns_of(tab, table_cols)
        p = out_dir / f"wp6_budget_{tab}.csv"
        _write_csv(p, cols, all_rows)
        outputs.append(p)
    run_cols = sorted({k for r in all_runs for k in r}, key=lambda k: (k != "configuration", k != "run_id", k))
    p_runs = out_dir / "wp6_budget_runs.csv"
    _write_csv(p_runs, run_cols, all_runs)
    outputs.append(p_runs)
    p_lv = out_dir / "wp6_budget_levels.csv.gz"
    with gzip.open(p_lv, "wt", newline="", encoding="utf-8") as fh:
        wr = csv.writer(fh)
        wr.writerow(["configuration", "run_id", "level", *level_cols])
        wr.writerows(level_rows)
    outputs.append(p_lv)
    p_fig = _figure(out_dir, all_rows)
    if p_fig is not None:
        outputs.append(p_fig)
    p_json = out_dir / "wp6_budget.json"
    p_json.write_text(json.dumps({"options": copts, "uncertainty": unc, "bias_states": bt.BIAS_STATES, "configurations": per_config,
                                  "control": control, "not_covered": NOT_COVERED}, indent=2, default=str), encoding="utf-8")
    outputs.append(p_json)
    summary = _summary(all_rows, per_config, control, copts, time.perf_counter() - t0, workers)
    metrics = {"n_configurations": len(per_config), "n_runs": len(all_runs), "n_cells": len(all_rows),
               "control_largest_relative_difference": max(control.get("largest_relative_difference", {"x": float("nan")}).values(), default=float("nan"))}
    return StudyResult(outputs=outputs, summary=summary, metrics=metrics)


NOT_COVERED = [
    "The A2 sweep (37.3 MHz/s continuous): the tracker and the L3 chain are built for the A1 stepped sweep, so no A2 chain result exists.",
    "Orbit classes O1 to O3: they set local time and latitude, which the six Chapman profiles override.",
    "ISIS-1: measured records at the altitudes and with the instrument of ISIS-1, not a point of the WP7 grid; see wp5_rebaseline_coverage.",
    "Altitudes other than 900 and 1400 km, antennas other than 5, 10, 20 and 40 m, transmit power and sweep rate off the defaults.",
]


def _write_csv(path: Path, cols: list[str], rows: list[dict[str, Any]]) -> None:
    with path.open("w", encoding="utf-8", newline="") as fh:
        wr = csv.DictWriter(fh, fieldnames=cols, extrasaction="ignore")
        wr.writeheader()
        for r in rows:
            wr.writerow({k: (repr(v) if isinstance(v, float) else v) for k, v in r.items()})


def _figure(out_dir: Path, rows: list[dict[str, Any]]) -> Path | None:
    try:
        import matplotlib

        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        import matplotlib.ticker
    except Exception:  # noqa: BLE001 - the figure is a convenience
        return None
    cases = [r for r in rows if r["basis"] == "case" and r["cell"] == "all" and r["clutter"] == "on"]
    fig, (ax, ax2) = plt.subplots(1, 2, figsize=(9.0, 3.6))
    for alt, mk in ((900, "o"), (1400, "s")):
        sel = [r for r in cases if f"_{alt}km_" in r["configuration"]]
        x = [int(r["configuration"].rsplit("_", 1)[1].rstrip("m")) for r in sel]
        ax.plot(x, [r["sigma_h_random_m"] for r in sel], mk + "-", label=f"{alt} km")
        ax2.plot(x, [r["share_sci05_threshold"] for r in sel], mk + "-", label=f"{alt} km")
    base = [r for r in cases if r["configuration"] == CONTROL]
    if base:
        ax.axhline(base[0]["sigma_h_random_m"], color="0.5", ls=":", label="500 km, 5 m")
        ax2.axhline(base[0]["share_sci05_threshold"], color="0.5", ls=":", label="500 km, 5 m")
    ax.set_xlabel("antenna length (m)")
    ax.set_ylabel("random height sigma, median (m)")
    ax.set_title("Random sigma, Chapman cases, clutter on", fontsize=9)
    ax2.set_xlabel("antenna length (m)")
    ax2.set_ylabel("share of runs at or better than SCI-05")
    ax2.set_ylim(0, 1.05)
    ax2.set_title("Where the budget is defined", fontsize=9)
    ax.legend(fontsize=8)
    for a in (ax, ax2):
        if not any(r["configuration"] != CONTROL for r in cases):   # a reduced run with only the control has no antenna axis to put on a log scale
            continue
        a.set_xscale("log")
        a.set_xticks(list(ANTENNAS_M))
        a.set_xticklabels([str(v) for v in ANTENNAS_M])
        a.xaxis.set_minor_formatter(matplotlib.ticker.NullFormatter())
        a.grid(alpha=0.3)
    fig.tight_layout()
    p = out_dir / "wp6_budget_sigma.png"
    fig.savefig(p, dpi=150)
    plt.close(fig)
    return p


def _fmt(v: Any, nd: int = 0) -> str:
    return "-" if v is None or (isinstance(v, float) and v != v) else f"{v:.{nd}f}"


def _summary(rows: list[dict[str, Any]], per_config: dict[str, dict[str, Any]], control: dict[str, Any],
             copts: dict[str, Any], wall_s: float, workers: int) -> str:
    n_runs = sum(c["runs"] for c in per_config.values())
    n_fail = sum(c["failed"] for c in per_config.values())
    lines = [f"{len(per_config)} configurations, {n_runs} chain runs ({n_fail} failed), {wall_s / 60:.1f} min wall on {workers} workers.  "
             "A1 stepped sweep, the six Chapman profiles by five seeds, clutter on and off; the whole uncertainty step on with every optional "
             f"bias term (first lamina, field model, lateral gradient at {copts['tilt_deg']:g} deg).", "",
             "### Random part, all cases pooled, clutter on (median over the retrieved points)", "",
             "| Configuration | Altitude | Antenna | Runs at or better than SCI-05 | sigma_h range (m) | sigma_h start (m) | sigma_h random (m) | sigma_Ne/Ne | points |",
             "|---|---|---|---|---|---|---|---|---|"]
    allon = {r["configuration"]: r for r in rows if r["basis"] == "case" and r["cell"] == "all" and r["clutter"] == "on"}
    for name, c in per_config.items():
        r = allon.get(name)
        if r is None:
            continue
        lines.append(f"| {name} | {c['altitude_km']:g} km | {c['antenna_length_m']:g} m | {_fmt(r['share_sci05_threshold'], 2)} | "
                     f"{_fmt(r.get('sigma_h_range_m'))} | {_fmt(r.get('sigma_h_start_m'))} | {_fmt(r.get('sigma_h_random_m'))} | "
                     f"{_fmt(r.get('sigma_ne_rel'), 3)} | {r['n_points']} |")
    lines += ["", "### Bias budget, all cases pooled, clutter on (median over the retrieved points, metres; unsigned terms are magnitudes)", "",
              "| Configuration | trace_quality | lamina_law | first_lamina | field_model | lateral_gradient (off by default) | predicted bias | measured mean error | total sigma | total without lateral |",
              "|---|---|---|---|---|---|---|---|---|---|"]
    for name in per_config:
        r = allon.get(name)
        if r is None:
            continue
        lines.append(f"| {name} | {_fmt(r.get('trace_quality_median_m'))} | {_fmt(r.get('lamina_law_median_m'))} | {_fmt(r.get('first_lamina_median_m'))} | "
                     f"{_fmt(r.get('field_model_median_m'))} | {_fmt(r.get('lateral_gradient_median_m'))} | {_fmt(r.get('bias_predicted_m'))} | "
                     f"{_fmt(r.get('bias_measured_mean_m'))} | {_fmt(r.get('sigma_h_total_m'))} | {_fmt(r.get('sigma_h_total_no_lateral_m'))} |")
    lines += ["", "The terms and their states in the default pipeline: " + ", ".join(f"`{t}` {s}" for t, s in bt.BIAS_STATES.items()) + ".", ""]
    if control.get("available"):
        worst = control["largest_relative_difference"]
        top = max(worst.items(), key=lambda kv: kv[1]) if worst else ("none", float("nan"))
        lines += [f"Control ({CONTROL}) against `{copts['control_reference']}`: {control['points_matched']} of {control['points_run']} points matched; "
                  f"largest relative difference {top[1]:.2e} ({top[0]}); in absolute terms "
                  + ", ".join(f"{k} {v:.3g}" for k, v in control["largest_absolute_difference"].items() if k in ("alt_sigma_m", "height_error_m", "ne_sigma")) + ".", ""]
    else:
        lines += [f"Control ({CONTROL}) was not compared (no `{copts['control_reference']}` levels).", ""]
    lines += ["Not covered:"] + [f"* {t}" for t in NOT_COVERED] + [""]
    return "\n".join(lines)
