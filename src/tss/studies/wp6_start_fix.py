"""Layer: studies
WP: WP6
Claims: C2
Status: implemented
Requirements: SCI-05, SCI-07

WP6 follow-on: the start frequency that comes out too high.  How far the clutter-on results move with the tracker's
``start_fix`` preset, with the clutter model's ``plasma_resonances.row_jitter``, and with both.

WHAT IS COMPARED
----------------
Four campaign folders of ``wp6_campaign`` (860 runs each): ``off`` (default: the pinned ``trk_both_campaign``),
``start_fix``, ``jitter`` and ``both``.  This study runs no chain; it reads their ``wp6_campaign_runs.csv``.

Rows with clutter on are scored.  The ISIS-1 runs are split into the *development* runs, which the rule was designed
from (the late and control runs of ``wp6_late_start``, and every run whose start with the defaults is more than 1.1
times the true f_N), and the runs *held out*, which it never saw.  Neither switch touches a run without clutter (it has
no resonances), and the study checks that those rows are the ``off`` rows.

PER GROUP
---------
Starts more than 1.08 and 1.2 times the true f_N and below 0.9 times it; runs at or under the SCI-05 and SCI-07 limits
(ISIS-1 over the span) and the medians; against ``off``, the runs whose SCI-05 moved by more than 0.02 or crossed its
limit; and where ``start_fix`` read a line as the upper hybrid, whether the start came closer to the truth.

RUNNING
-------
``tss study wp6_start_fix --out results/wp6_start_fix --strict --set wp6_start_fix.start_fix=<folder> --set
wp6_start_fix.jitter=<folder> --set wp6_start_fix.both=<folder>``; a few seconds.  Options: ``off``, ``start_fix``,
``jitter``, ``both``, ``late_runs``.
"""

from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Any

import numpy as np

from tss.studies import StudyResult, register_study

OFF_CAMPAIGN = "trk_both_campaign"
LATE_RUNS = "wp6_late_start/wp6_late_start_runs.csv"
VARIANTS: tuple[str, ...] = ("off", "start_fix", "jitter", "both")
SCI05_LIMIT = 0.15
SCI07_LIMIT_M = 20.0e3
HIGH = (1.08, 1.2)
LOW = 0.9
LOOKED_AT_RATIO = 1.1
MOVE = 0.02
GROUPS = ("isis1, all", "isis1, development", "isis1, held out", "chapman")


def _num(v: Any) -> float:
    try:
        return float(v)
    except (TypeError, ValueError):
        return float("nan")


def start_ratio(row: dict[str, Any]) -> float:
    truth = _num(row.get("fn_sat_true_hz"))
    return _num(row.get("f0_hz")) / truth if truth > 0 else float("nan")


def sci(row: dict[str, Any]) -> tuple[float, float]:
    """SCI-05 and SCI-07 (m) as the run is scored: over the span for ISIS-1."""
    isis = row.get("set") == "isis1"
    return _num(row.get("sci05_span" if isis else "sci05")), _num(row.get("sci07_span_m" if isis else "sci07_m"))


def _median(v: list[float]) -> float:
    a = np.asarray([x for x in v if math.isfinite(x)], dtype=float)
    return float(np.median(a)) if a.size else float("nan")


def measures(rows: list[dict[str, Any]]) -> dict[str, Any]:
    ratio = [start_ratio(r) for r in rows]
    s5 = [sci(r)[0] for r in rows]
    s7 = [sci(r)[1] for r in rows]
    return {"runs": len(rows), "high_108": sum(x > HIGH[0] for x in ratio), "high_12": sum(x > HIGH[1] for x in ratio),
            "low_09": sum(x < LOW for x in ratio), "sci05_pass": sum(x <= SCI05_LIMIT for x in s5),
            "sci07_pass": sum(x <= SCI07_LIMIT_M for x in s7), "sci05_median": _median(s5), "sci07_median_m": _median(s7)}


def moved(off: dict[str, dict[str, Any]], on: dict[str, dict[str, Any]], ids: list[str]) -> dict[str, Any]:
    """Against ``off``: SCI-05 moved by more than 0.02 or across its limit, and the readings as the upper hybrid."""
    out = {"better": 0, "worse": 0, "fail_to_pass": 0, "pass_to_fail": 0, "uh_taken": 0, "uh_closer": 0, "uh_farther": 0}
    for i in ids:
        a, b = sci(off[i])[0], sci(on[i])[0]
        out["better"] += b < a - MOVE
        out["worse"] += b > a + MOVE
        out["fail_to_pass"] += b <= SCI05_LIMIT and not a <= SCI05_LIMIT
        out["pass_to_fail"] += a <= SCI05_LIMIT and not b <= SCI05_LIMIT
        if on[i].get("f0_method") == "resonance_uh":
            out["uh_taken"] += 1
            before, after = abs(math.log(start_ratio(off[i]))), abs(math.log(start_ratio(on[i])))
            out["uh_closer"] += after < before - 0.01
            out["uh_farther"] += after > before + 0.01
    return {k: int(v) for k, v in out.items()}


def groups(off: dict[str, dict[str, Any]], looked_at: set[int]) -> dict[str, list[str]]:
    """The clutter-on run ids of each group; ``looked_at`` are the ISIS-1 records the rule was designed from."""
    on = [i for i, r in off.items() if r.get("clutter") == "on"]
    isis = [i for i in on if off[i].get("set") == "isis1"]
    dev = [i for i in isis if int(_num(off[i].get("index"))) in looked_at or start_ratio(off[i]) > LOOKED_AT_RATIO]
    return {"isis1, all": isis, "isis1, development": dev,
            "isis1, held out": [i for i in isis if i not in set(dev)],
            "chapman": [i for i in on if off[i].get("set") == "chapman"]}


def same_rows(a: dict[str, dict[str, Any]], b: dict[str, dict[str, Any]], ids: list[str]) -> tuple[int, int]:
    """How many of ``ids`` have the same row in both, run times aside, and how many were compared."""
    skip = ("run_s", "wall_s")
    same = sum({k: v for k, v in a[i].items() if k not in skip} == {k: v for k, v in b[i].items() if k not in skip}
               for i in ids)
    return int(same), len(ids)


def figure(path: Path, runs: dict[str, dict[str, dict[str, Any]]], ids: list[str]) -> None:
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    style = {"off": ("o", "#1f77b4"), "start_fix": ("x", "#d62728"), "jitter": ("+", "#2ca02c"), "both": (".", "k")}
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.6), constrained_layout=True)
    fn = np.array([_num(runs["off"][i]["fn_sat_true_hz"]) for i in ids]) / 1e3
    for v in VARIANTS:
        m, c = style[v]
        axes[0].plot(fn, [start_ratio(runs[v][i]) for i in ids], m, ms=5, color=c, mfc="none", ls="none", label=v)
    axes[0].set_xscale("log")
    axes[0].set_yscale("log")
    axes[0].set_xlabel("true f_N at the spacecraft, kHz")
    axes[0].set_ylabel("start used / true f_N")
    base = np.array([sci(runs["off"][i])[0] for i in ids])
    for v in VARIANTS[1:]:
        m, c = style[v]
        axes[1].plot(base, [sci(runs[v][i])[0] for i in ids], m, ms=5, color=c, mfc="none", ls="none", label=v)
    axes[1].plot([3e-3, 30], [3e-3, 30], color="0.6", lw=1)
    for line in (axes[1].axvline, axes[1].axhline):
        line(SCI05_LIMIT, color="0.6", lw=0.8, ls=":")
    axes[1].set_xscale("log")
    axes[1].set_yscale("log")
    axes[1].set_xlabel("SCI-05, off")
    axes[1].set_ylabel("SCI-05 with the switch")
    for ax in axes:
        ax.grid(alpha=0.3)
        ax.legend(frameon=False, fontsize=8)
    fig.savefig(path, dpi=150)
    plt.close(fig)


def report(runs: dict[str, dict[str, dict[str, Any]]], split: dict[str, list[str]]) -> tuple[str, dict[str, Any]]:
    head = ("| Group | Variant | Runs | Start > 1.08 | > 1.2 | < 0.9 | SCI-05 pass | SCI-07 pass | SCI-05 median "
            "| SCI-07 median, km | SCI-05 better / worse | Fail to pass / pass to fail | Read as f_UH (closer / farther) |")
    lines = [head, "|" + "---|" * 13]
    metrics: dict[str, Any] = {}
    for g in GROUPS:
        ids = split[g]
        for v in VARIANTS:
            m = measures([runs[v][i] for i in ids])
            d = moved(runs["off"], runs[v], ids)
            metrics[f"{g} / {v}"] = {**m, **d}
            share5, share7 = (m["sci05_pass"] / m["runs"], m["sci07_pass"] / m["runs"]) if m["runs"] else (math.nan, math.nan)
            lines.append(f"| {g} | {v} | {m['runs']} | {m['high_108']} | {m['high_12']} | {m['low_09']} | "
                         f"{m['sci05_pass']} ({share5:.1%}) | {m['sci07_pass']} ({share7:.1%}) | {m['sci05_median']:.3f} | "
                         f"{m['sci07_median_m'] / 1e3:.2f} | {d['better']} / {d['worse']} | {d['fail_to_pass']} / "
                         f"{d['pass_to_fail']} | {d['uh_taken']} ({d['uh_closer']} / {d['uh_farther']}) |")
    return "\n".join(lines), metrics


@register_study(
    "wp6_start_fix",
    description="WP6 follow-on: clutter-on movement with the start_fix preset, the resonance row jitter and both",
    work_packages=["WP6"],
    claims=["C2"],
    status="implemented",
    requirements=["SCI-05", "SCI-07"],
)
def run(out_dir: Path, *, config: dict[str, Any], manifest: Any) -> StudyResult:
    from tss.config import repo_root
    from tss.studies import wp6_late_start as ls

    opts = dict(config.get("wp6_start_fix", {}) or {})
    ref = repo_root() / "data" / "reference"
    folders = {"off": Path(opts.get("off") or ref / OFF_CAMPAIGN)}
    for v in VARIANTS[1:]:
        if not opts.get(v):
            raise ValueError(f"give wp6_start_fix.{v}=<wp6_campaign folder> (module docstring)")
        folders[v] = Path(opts[v])
    runs = {v: {r["run_id"]: r for r in ls.read_pinned(p / "wp6_campaign_runs.csv")} for v, p in folders.items()}
    ids = set(runs["off"])
    if any(set(runs[v]) != ids for v in VARIANTS):
        raise ValueError("the four campaign folders do not hold the same runs")
    late = ls.read_pinned(Path(opts.get("late_runs") or ref / LATE_RUNS))
    looked_at = {int(r["index"]) for r in late if r["set"] in ("exposed", "control")}
    split = groups(runs["off"], looked_at)
    text, metrics = report(runs, split)
    clear = sorted(i for i, r in runs["off"].items() if r.get("clutter") == "off")
    unchanged = {v: same_rows(runs["off"], runs[v], clear) for v in VARIANTS[1:]}

    out_dir.mkdir(parents=True, exist_ok=True)
    p_runs, p_json, p_fig = out_dir / "wp6_start_fix_runs.csv", out_dir / "wp6_start_fix.json", out_dir / "wp6_start_fix.png"
    scored = split["isis1, all"] + split["chapman"]
    development = set(split["isis1, development"])
    ls.write_rows(p_runs, [{"variant": v, "run_id": i, "set": runs[v][i]["set"], "development": i in development,
                            "fn_sat_true_hz": runs[v][i]["fn_sat_true_hz"], "f0_hz": runs[v][i]["f0_hz"],
                            "f0_method": runs[v][i]["f0_method"], "sci05": sci(runs[v][i])[0], "sci07_m": sci(runs[v][i])[1]}
                           for v in VARIANTS for i in scored])
    figure(p_fig, runs, split["isis1, all"])
    p_json.write_text(json.dumps({"metrics": metrics, "clutter_off_rows_same": unchanged,
                                  "folders": {v: str(p) for v, p in folders.items()}}, indent=1) + "\n", encoding="utf-8")
    checks = "; ".join(f"{v}: {a} of {b}" for v, (a, b) in unchanged.items())
    summary = "\n".join([
        "Clutter-on results with the tracker's `start_fix` preset, with the clutter model's resonance `row_jitter`, and "
        "with both, against the defaults (module docstring).  Pass is at the SCI-05 or SCI-07 limit or under.", "",
        text, "",
        f"Rows without clutter that are the `off` rows (run times aside): {checks}.", "",
        "`wp6_start_fix.png`: start used over true f_N against true f_N, and SCI-05 with each switch against SCI-05 off "
        "(ISIS-1, clutter on).", ""])
    return StudyResult(outputs=[p_runs, p_json, p_fig], summary=summary, metrics=metrics)
