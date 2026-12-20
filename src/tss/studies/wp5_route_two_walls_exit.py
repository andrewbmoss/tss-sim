"""Layer: studies
WP: WP5
Claims: C3
Status: implemented
Requirements: SCI-23

WP5 Phase 6d, both edges of a depletion: the exit edge placed beside the entry edge,
so that a change of width no longer reads as drift (``docs/route-two.md``, "Depletion
walls (P6d)").

WHAT IS RUN
-----------
The cases, depletion, screen and noise of :mod:`~tss.studies.wp5_route_two_walls`
(P6c).  Each pass has two windows of ``sweeps`` ionograms on one sweep grid: the P6c
window at the entry edge, and one at the exit edge, placed at random round it in the
same way.  A sweep that falls in both windows is one ionogram.  The entry windows
are P6c's ionograms, seed for seed, so the entry-edge results are P6c's again.

ESTIMATORS, FIXED BEFORE ANY RUN
--------------------------------
Per pass, the entry edge ``e_in`` is P6c's change-point rule on the entry window's
flags.  The exit edge ``e_out`` is the same rule on the exit window's flags read
backwards (:func:`exit_estimate`).  Per pair of passes, ``d_in`` and ``d_out`` are
the two edges' shifts from the first pass to the second.

* ``mean``: the shift is ``(d_in + d_out) / 2``; needs all four edges.  The verdict
  rests on it.
* ``entry`` and ``exit``: one edge alone, over every pair that has that edge.
* ``entry_same``: the entry edge alone over the pairs that ``mean`` used, so the two
  are compared on the same pairs.
* ``blind``: ``mean`` with the middle of each window in place of each edge.

The change of width is ``d_out - d_in``, and its error is that less the true change.

The screen is not changed.  The verdict rests on its default, the tracker's trace,
with the second reading beside it.

WHAT IS NOT DONE
----------------
Each window holds its edge: finding the depletion along the track, and telling the
entry from the exit, are not scored.  The other limits are P6c's.

RUNNING
-------
``tss study wp5_route_two_walls_exit --out results/wp5_route_two_walls_exit --strict``.
A ``wp5_route_two_walls_exit`` configuration block sets the fields of
:class:`~tss.studies.wp5_route_two_walls.Settings`.

A long run can be stopped and resumed: set ``checkpoint`` in the configuration block to a JSON-lines path,
and each finished ionogram is kept there.  A rerun with the same settings skips them and gives the rows of an
uninterrupted run.  A checkpoint written under other settings is refused.
"""

from __future__ import annotations

import dataclasses
import io
import json
import math
import os
import time
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any

import numpy as np

from tss.studies import StudyResult, register_study
from tss.studies import wp5_route_two_walls as walls
from tss.studies.jobs import record_seeds

NAME = "wp5_route_two_walls_exit"
EDGES = ("entry", "exit")
ESTIMATORS = ("mean", "entry_same", "entry", "exit", "blind")
"""``mean`` carries the verdict; see the module text."""


def settings(config: Mapping[str, Any]) -> walls.Settings:
    """P6c's settings, read from the ``wp5_route_two_walls_exit`` block."""
    out = walls.settings({"wp5_route_two_walls": dict(config.get(NAME, {}) or {})})
    # A window must not reach the other edge, or one change point cannot describe its flags.
    spacing = out.speed_mps * 4.3
    reach = ((out.sweeps - 1) // 2 + out.jitter + 1) * spacing
    narrowest = out.width_m * (1.0 - 0.5 * max((abs(e) for e in out.evolve), default=0.0))
    if reach >= narrowest:
        raise ValueError(f"the windows reach {reach / 1e3:.0f} km, past the other edge of a"
                         f" {out.width_m / 1e3:.0f} km depletion")
    return out


# -- the windows ---------------------------------------------------------------------------


def exit_offset(case: Mapping[str, Any], pas: Mapping[str, Any], spacing_m: float, s: walls.Settings) -> int:
    """Where the exit window sits on the pass's sweep grid, as :func:`walls.sweep_centres_m`'s ``offset``.

    The grid is the entry window's.  The middle sweep of the exit window is the one within half a spacing of the
    rigid exit edge, moved up to ``jitter`` sweeps either way.  The draw has its own stream, so P6c's draws stand.
    """
    nominal = math.ceil(s.width_m / spacing_m - float(pas["phase"]))
    name = "first" if pas["pass"] == "first" else "second"
    rng = np.random.default_rng(walls._seed(s, "exit", case["profile"], case["seed"], name))
    return int(nominal + rng.integers(-s.jitter, s.jitter + 1))


def pass_sweeps(case: Mapping[str, Any], pas: Mapping[str, Any], spacing_m: float,
                s: walls.Settings) -> list[dict[str, Any]]:
    """The ionograms of one pass: each grid place once, with the windows it belongs to and how to run it.

    A sweep of the entry window is run exactly as P6c runs it.  A sweep of the exit window alone is run through
    the same function with the window moved there and with its own noise seed.
    """
    half = (s.sweeps - 1) // 2
    entry = int(pas.get("offset", 0))
    out = {entry - half + k: {"g": entry - half + k, "k": k, "offset": entry, "seed": s.seed, "entry": True,
                              "exit": False}
           for k in range(s.sweeps)}
    out_offset = exit_offset(case, pas, spacing_m, s)
    exit_seed = walls._seed(s, "exit-noise")
    for k in range(s.sweeps):
        g = out_offset - half + k
        if g in out:
            out[g]["exit"] = True
        else:
            out[g] = {"g": g, "k": k, "offset": out_offset, "seed": exit_seed, "entry": False, "exit": True}
    return [out[g] for g in sorted(out)]


def run_sweep(case: Mapping[str, Any], pas: Mapping[str, Any], sweep: Mapping[str, Any], s: walls.Settings,
              config: Mapping[str, Any]) -> dict[str, Any]:
    """One ionogram, screened both ways: P6c's row, with the windows it belongs to."""
    row = walls.run_sweep(case, {**pas, "offset": sweep["offset"]}, sweep["k"],
                          dataclasses.replace(s, seed=sweep["seed"]), config)
    row.update(rel=sweep["g"], entry=sweep["entry"], exit=sweep["exit"])
    del row["k"]
    return row


# -- the edges -----------------------------------------------------------------------------


def exit_estimate(flags: Sequence[bool], centres_m: Sequence[float], spacing_m: float, rule: str) -> float:
    """The exit edge from the flags of one window, NaN when none is found.

    :func:`walls.edge_estimate` on the window read backwards, so the edge is put half a spacing past the last
    sweep inside, and every rule means at the exit what it means at the entry.
    """
    back = walls.edge_estimate(list(flags)[::-1], [-float(c) for c in centres_m][::-1], spacing_m, rule)
    return -back


def pass_edges(rows: Sequence[Mapping[str, Any]], spacing_m: float, s: walls.Settings) -> list[dict[str, Any]]:
    """The error of both edges of every pass, against the rigid depletion's edges."""
    by: dict[tuple, list[Mapping[str, Any]]] = {}
    for r in rows:
        by.setdefault((r["profile"], r["seed"], r["pass"]), []).append(r)
    out = []
    for (profile, seed, name), sweeps in by.items():
        sweeps = sorted(sweeps, key=lambda r: r["rel"])
        for config in walls.CONFIGS:
            for rule in (walls.VERDICT_RULE, "blind"):
                for edge in EDGES:
                    window = [r for r in sweeps if r[edge]]
                    estimate = walls.edge_estimate if edge == "entry" else exit_estimate
                    got = estimate([r[f"flag_{config}"] for r in window], [r["x_m"] for r in window],
                                   spacing_m, rule)
                    true = 0.0 if edge == "entry" else s.width_m
                    out.append({"profile": profile, "seed": seed, "pass": name, "evolve": sweeps[0]["evolve"],
                                "config": config, "rule": rule, "edge": edge, "error_m": got - true})
    return out


def pair_shifts(edges: Sequence[Mapping[str, Any]], s: walls.Settings) -> list[dict[str, Any]]:
    """Each pair's two edge shifts, rigid or evolved, with the drift shift of every estimator and the width error.

    Shifts are of the edge errors against the rigid depletion, so ``d_in`` of an evolved pair holds the edge's
    true move as well as the error of placing it: that move is what reads as drift from one edge alone.
    """
    by: dict[tuple, dict[tuple[str, str], Mapping[str, Any]]] = {}
    for e in edges:
        by.setdefault((e["profile"], e["seed"], e["config"]), {})[(e["pass"], f"{e['edge']}:{e['rule']}")] = e
    out = []
    for (profile, seed, config), got in by.items():
        for name in ("second", "evolved"):
            keys = [(p, f"{edge}:{walls.VERDICT_RULE}") for p in ("first", name) for edge in EDGES]
            if any(k not in got for k in keys):
                continue

            def shift(edge: str, rule: str, got: dict = got, name: str = name) -> float:
                return got[(name, f"{edge}:{rule}")]["error_m"] - got[("first", f"{edge}:{rule}")]["error_m"]

            d_in, d_out = shift("entry", walls.VERDICT_RULE), shift("exit", walls.VERDICT_RULE)
            mean = 0.5 * (d_in + d_out)
            evolve = got[(name, f"entry:{walls.VERDICT_RULE}")]["evolve"]
            out.append({"profile": profile, "seed": seed, "config": config,
                        "kind": "rigid" if name == "second" else "evolved", "evolve": evolve,
                        "d_in_m": d_in, "d_out_m": d_out, "mean_m": mean,
                        "entry_same_m": d_in if math.isfinite(mean) else math.nan,
                        "entry_m": d_in, "exit_m": d_out,
                        "blind_m": 0.5 * (shift("entry", "blind") + shift("exit", "blind")),
                        "width_error_m": d_out - d_in - evolve * s.width_m})
    return out


def _sizes(pairs: Sequence[Mapping[str, Any]]) -> list[tuple[str, float]]:
    return sorted({(p["kind"], round(abs(p["evolve"]), 6)) for p in pairs}, key=lambda t: (t[0] != "rigid", t[1]))


def summarise(rows: Sequence[Mapping[str, Any]], s: walls.Settings,
              spacing_m: float) -> dict[str, list[dict[str, Any]]]:
    """Edge error, the drift error of each estimator, and the width error."""
    edges = pass_edges(rows, spacing_m, s)
    pairs = pair_shifts(edges, s)
    names = [*dict.fromkeys(r["profile"] for r in rows), "all"]
    per_edge, per_pair, per_width = [], [], []
    for profile in names:
        def member(r: Mapping[str, Any], profile: str = profile) -> bool:
            # The pool takes the same number of cases from every profile.
            return r["seed"] < s.seeds if profile == "all" else r["profile"] == profile

        for config in walls.CONFIGS:
            for edge in EDGES:
                sel = [e for e in edges if member(e) and e["config"] == config and e["edge"] == edge
                       and e["rule"] == walls.VERDICT_RULE and e["pass"] in ("first", "second")]
                err = np.array([e["error_m"] for e in sel])
                per_edge.append({"profile": profile, "config": config, "edge": edge, "n": int(err.size),
                                 "found": float(np.mean(np.isfinite(err))),
                                 **{f"{k}_m": v for k, v in walls._spread(err).items()}})
            mine = [p for p in pairs if member(p) and p["config"] == config]
            for kind, size in _sizes(mine):
                got = [p for p in mine if p["kind"] == kind and round(abs(p["evolve"]), 6) == size]
                head = {"profile": profile, "config": config, "kind": kind, "width_change": size}
                for estimator in ESTIMATORS:
                    d = np.array([p[f"{estimator}_m"] for p in got])
                    for dt_min in s.dts_min:
                        # The interval only divides one sample of shift errors, so the rows
                        # for the intervals are one measurement scaled, not three independent
                        # ones (code review C-M01).  The scatter is over the pairs that found
                        # the edges; the share of all pairs is reported beside it.
                        u = d / (60.0 * float(dt_min))
                        spread = walls._spread(u)
                        away = np.nan_to_num(np.abs(u), nan=np.inf)
                        finite = u[np.isfinite(u)]
                        per_pair.append({
                            **head, "estimator": estimator, "dt_min": float(dt_min), "n": int(u.size),
                            "used": float(np.mean(np.isfinite(u))),
                            **{f"{k}_mps": v for k, v in spread.items()},
                            "rmse_mps": float(np.sqrt(np.mean(finite**2))) if finite.size else math.nan,
                            "within_threshold_of_all": float(np.mean(away <= walls.THRESHOLD_MPS)),
                            "within_goal_of_all": float(np.mean(away <= walls.GOAL_MPS))})
                w_err = np.array([p["width_error_m"] for p in got])
                both = np.array([[p["d_in_m"], p["d_out_m"]] for p in got
                                 if math.isfinite(p["d_in_m"]) and math.isfinite(p["d_out_m"])])
                corr = (float(np.corrcoef(both[:, 0], both[:, 1])[0, 1])
                        if kind == "rigid" and len(both) > 2 and both.std(axis=0).all() else math.nan)
                per_width.append({**head, "n": int(w_err.size), "used": float(np.mean(np.isfinite(w_err))),
                                  **{f"{k}_m": v for k, v in walls._spread(w_err).items()},
                                  "edge_shift_correlation": corr})
    return {"edges": per_edge, "pairs": per_pair, "width": per_width,
            "shift_check": shift_check(rows, edges)}


def shift_check(rows: Sequence[Mapping[str, Any]], edges: Sequence[Mapping[str, Any]]) -> list[dict[str, Any]]:
    """The second pass with the depletion moved against the second pass itself: the same flags and edges?"""
    by = {(r["profile"], r["seed"], r["pass"], r["rel"]): r for r in rows}
    edge_of = {(e["profile"], e["seed"], e["pass"], e["config"], e["rule"], e["edge"]): e["error_m"] for e in edges}
    sweeps = [(r, by[(r["profile"], r["seed"], "second", r["rel"])]) for r in rows if r["pass"] == "shifted"]
    out = []
    if not sweeps:
        return out
    for config in walls.CONFIGS:
        for edge in EDGES:
            passes = [(v, edge_of[(k[0], k[1], "second", *k[3:])]) for k, v in edge_of.items()
                      if k[2:] == ("shifted", config, walls.VERDICT_RULE, edge)]
            flags = [a[f"flag_{config}"] == b[f"flag_{config}"] for a, b in sweeps if a[edge]]
            out.append({"config": config, "edge": edge, "n_sweeps": len(flags), "same_flag": float(np.mean(flags)),
                        "n_passes": len(passes),
                        "same_edge": float(np.mean([a == b or (math.isnan(a) and math.isnan(b))
                                                    for a, b in passes]))})
    return out


# -- the study -----------------------------------------------------------------------------


def jobs(s: walls.Settings, spacing_m: float) -> list[tuple[dict[str, Any], dict[str, Any], dict[str, Any]]]:
    """``(case, pass, sweep)`` of every ionogram."""
    from tss.studies import wp4_campaign as w

    out = []
    for profile in w.PROFILES:
        for n in range(s.headline_seeds if profile == s.headline_profile else s.seeds):
            case = walls.draw_case(profile, n, s)
            for pas in walls.passes_of(case, n, s):
                out += [(case, pas, sweep) for sweep in pass_sweeps(case, pas, spacing_m, s)]
    return out


def _worker(args: tuple) -> tuple[dict[str, Any], float]:
    for name in ("OMP_NUM_THREADS", "MKL_NUM_THREADS", "OPENBLAS_NUM_THREADS", "NUMEXPR_NUM_THREADS"):
        os.environ.setdefault(name, "1")
    t0 = time.process_time()
    row = run_sweep(*args)
    return row, time.process_time() - t0


def compute(config: Mapping[str, Any]) -> dict[str, Any]:
    from tss import sweep_law
    from tss.studies import sweep_from_config

    s = settings(config)
    sweep, _ = sweep_from_config(config, io.StringIO())
    duration = sweep_law.active_duration_s(sweep)
    spacing = float(s.speed_mps) * duration
    work = [(case, pas, at, s, dict(config)) for case, pas, at in jobs(s, spacing)]
    workers = max(1, min(int(s.processes or max((os.cpu_count() or 2) - 2, 1)), len(work)))
    t0 = time.perf_counter()
    rows, cpu = walls.run_jobs(work, _worker, workers, NAME, s, config)
    order = {"first": 0, "second": 1, "evolved": 2, "shifted": 3}
    rows.sort(key=lambda r: (r["profile"], r["seed"], order[r["pass"]], r["rel"]))
    return {"settings": dataclasses.asdict(s), "workers": workers, "n_ionograms": len(work),
            "wall_s": time.perf_counter() - t0, "job_cpu_s": cpu, "sweep_s": duration, "spacing_m": spacing,
            "summary": summarise(rows, s, spacing), "rows": rows}


def _group_tables(summary: Mapping[str, Sequence[Mapping[str, Any]]], group: str, title: str) -> list[str]:
    lines = [f"## {title}", "", "Error of one edge of one pass, km.", "",
             "| setting | edge | passes | found | bias | std | robust | 95th |", "|" + "---|" * 8]
    for r in summary["edges"]:
        if r["profile"] == group:
            lines.append(f"| {r['config']} | {r['edge']} | {r['n']} | {r['found']:.2f} | {r['bias_m'] / 1e3:.1f}"
                         f" | {r['std_m'] / 1e3:.1f} | {r['robust_m'] / 1e3:.1f} | {r['p95_abs_m'] / 1e3:.1f} |")
    lines += ["", "Drift error of a pair, m/s.  `mean` carries the verdict.", "",
              "| setting | case | estimator | dt (min) | pairs | used | std | rmse | 68th | 95th |"
              " within 50 of all | within 25 |", "|" + "---|" * 12]
    for r in summary["pairs"]:
        if r["profile"] != group or (r["estimator"] == "blind" and r["config"] != walls.CONFIGS[0]):
            continue
        case = "rigid" if r["kind"] == "rigid" else f"width {100 * r['width_change']:.0f} %"
        lines.append(f"| {r['config']} | {case} | {r['estimator']} | {r['dt_min']:g} | {r['n']} | {r['used']:.2f}"
                     f" | {r['std_mps']:.0f} | {r['rmse_mps']:.0f} | {r['p68_abs_mps']:.0f} | {r['p95_abs_mps']:.0f}"
                     f" | {r['within_threshold_of_all']:.2f} | {r['within_goal_of_all']:.2f} |")
    lines += ["", "Change of width from the two edges, error in km.", "",
              "| setting | case | pairs | used | bias | std | 68th | correlation of the two shifts |",
              "|" + "---|" * 8]
    for r in summary["width"]:
        if r["profile"] == group:
            case = "rigid" if r["kind"] == "rigid" else f"width {100 * r['width_change']:.0f} %"
            lines.append(f"| {r['config']} | {case} | {r['n']} | {r['used']:.2f} | {r['bias_m'] / 1e3:.1f}"
                         f" | {r['std_m'] / 1e3:.1f} | {r['p68_abs_m'] / 1e3:.1f}"
                         f" | {r['edge_shift_correlation']:.2f} |")
    return [*lines, ""]


def _text(res: Mapping[str, Any]) -> str:
    summary, s = res["summary"], res["settings"]
    lines = [
        f"# {NAME}: both edges of a depletion from two passes", "",
        f"{res['n_ionograms']} ionograms on {res['workers']} workers, {res['wall_s'] / 60:.1f} min wall,"
        f" {res['job_cpu_s'] / max(res['n_ionograms'], 1):.1f} CPU-s each.  Sweep {res['sweep_s']:.2f} s,"
        f" {res['spacing_m'] / 1e3:.1f} km apart.", "",
        "The verdict rests on the screen on the tracker's trace (`trace`, the default), the change-point rule at",
        "each edge, and the `mean` estimator, chosen before any run.  `entry_same` is the entry edge alone on the",
        "pairs `mean` used.  Each window holds its edge: finding the depletion is not scored.  A drift error of an",
        "evolved pair from one edge includes the edge's own move.", "",
    ]
    lines += _group_tables(summary, s["headline_profile"], f"Headline: {s['headline_profile']}")
    lines += _group_tables(summary, "all", "The six profiles pooled")
    lines += ["## Check of the rigid shortcut: the second pass again with the depletion moved", ""]
    for r in summary["shift_check"]:
        lines.append(f"* `{r['config']}`, {r['edge']} edge: the same flag in {r['same_flag']:.2f} of"
                     f" {r['n_sweeps']} ionograms, the same edge in {r['same_edge']:.2f} of {r['n_passes']} passes.")
    return "\n".join(lines)


@register_study(
    NAME,
    description="WP5 P6d: both edges of a depletion, the drift from their mean and the width change from their "
                "difference",
    work_packages=("WP5",),
    claims=("C3",),
    status="implemented",
    requirements=("SCI-23",),
)
def run(out_dir: Path, *, config: dict[str, Any], manifest: Any) -> StudyResult:
    res = compute(config)
    record_seeds(manifest, res)
    rows = res.pop("rows")
    outputs = [walls._csv(out_dir / f"{NAME}_rows.csv", rows)]
    for name, table in res["summary"].items():
        outputs.append(walls._csv(out_dir / f"{NAME}_{name}.csv", table))
    jpath = out_dir / f"{NAME}.json"
    jpath.write_text(json.dumps(res, indent=2, default=str), encoding="utf-8")
    metrics: dict[str, Any] = {"n_ionograms": res["n_ionograms"]}
    for r in res["summary"]["pairs"]:
        if (r["profile"] == res["settings"]["headline_profile"] and r["estimator"] == "mean"
                and r["kind"] == "rigid" and r["dt_min"] == 8.7):
            metrics[f"std_mps_{r['config']}"] = r["std_mps"]
    return StudyResult(outputs=[*outputs, jpath], summary=_text(res), metrics=metrics)
