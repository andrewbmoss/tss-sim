"""Layer: studies
WP: WP6
Claims: C2
Status: implemented
Requirements: SCI-05, SCI-07

WP6 follow-on tracker, step 3: the ``low_start`` preset off and on (``Plans/WP6_followon_tracker_plan.md``).

THE RUNS
--------
The late-start runs and their matched controls of ``wp6_late_start`` (23 + 23 ISIS-1 records) and the Chapman
profiles of the campaign by five noise seeds, each with clutter on and off, once with the tracker's defaults and once
with ``preset="low_start"``.  Each run is the campaign's own (``wp6_campaign.run_job``), so a preset-off run is a run
of ``trk_both_campaign`` again, and the study checks its scores against the pinned rows.

PER RUN
-------
SCI-05 and SCI-07 over the span (ISIS-1) or as scored (Chapman); ``f1 / f0`` (true f_N at the spacecraft) and the
first-lamina flag (``f1 / f0`` used of 1.2 or more); the coverage gap (lowest retrieved height above the true hmF2);
the O completeness (``wp4_campaign.trace_measures``); and the O samples, counted as wrong where they lie more than
20 km from the truth echo of their frequency or where there is none.

The preset's two parameters were looked at on these ISIS-1 runs, so the gain on them is likely optimistic; the Chapman
profiles were not used.

RUNNING
-------
``tss study wp6_low_start --out results/wp6_low_start --strict``; 304 chain runs, about 10 minutes on 12 workers.
Options under ``wp6_low_start``: ``workers``, ``sets``, ``seeds``, ``profiles``, ``reference_root``.
"""

from __future__ import annotations

import json
import math
import os
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path
from typing import Any

import numpy as np

from tss.studies import StudyResult, register_study

PINNED_CAMPAIGN = "trk_both_campaign/wp6_campaign_runs.csv"
VARIANTS: tuple[str, ...] = ("off", "on")
PRESET = "low_start"
OFF_M = 20.0e3
FLAG_RATIO = 1.2
SCI05_LIMIT = 0.15
SCI07_LIMIT_M = 20.0e3
FIGURE_RUNS = 4


# -- one run, in a worker --------------------------------------------------------------


def run_measures(result: Any, tiers: dict[str, Any], platform: Any) -> dict[str, np.ndarray]:
    """Campaign levels hook: the run's coverage gap and O completeness, as columns of its profile."""
    from tss.studies import wp4_campaign as w

    del tiers, platform
    n = np.asarray(result.retrieved.alt_m).size
    gap = w._coverage_gap(result.retrieved, result.truth)
    comp = w.trace_measures(result.ionogram, result.echoes).get("completeness_o", float("nan"))
    return {"coverage_gap_m": np.full(n, gap, dtype=float), "completeness_o": np.full(n, comp, dtype=float)}


def _num(v: Any) -> float:
    try:
        return float(v)
    except (TypeError, ValueError):
        return float("nan")


def measure(out: dict[str, Any]) -> dict[str, Any]:
    """The measures of one campaign run (module docstring)."""
    from tss.studies.wp6_first_lamina import f1_from_levels

    run, samples, levels = out["run"], out["samples"], out["levels"]
    row = {k: run.get(k) for k in ("run_id", "set", "case", "clutter", "seed", "index", "f0_method", "n_traced", "error")}
    if samples is None or levels is None:
        return row
    isis = run["set"] == "isis1"
    f0_true, f0_used = _num(run.get("fn_sat_true_hz")), _num(run.get("f0_hz"))
    f1 = f1_from_levels(levels["plasma_freq_hz"], levels["alt_m"], f0_hz=f0_used)
    got, truth = samples["track_range_m"], samples["truth_range_m"]
    ok = np.isfinite(got)
    wrong = ok & ~(np.abs(got - truth) <= OFF_M)
    alt = np.asarray(levels["alt_m"], dtype=float)
    row.update({
        "sci05": _num(run.get("sci05_span" if isis else "sci05")),
        "sci07_m": _num(run.get("sci07_span_m" if isis else "sci07_m")),
        "ratio_true": f1 / f0_true if f0_true > 0 else math.nan,
        "ratio_used": f1 / f0_used if f0_used > 0 else math.nan,
        "flag": bool(f0_used > 0 and f1 / f0_used >= FLAG_RATIO),
        "coverage_gap_m": float(levels["coverage_gap_m"][0]) if alt.size else math.nan,
        "completeness_o": float(levels["completeness_o"][0]) if alt.size else math.nan,
        "n_samples": int(np.count_nonzero(ok)), "n_wrong": int(np.count_nonzero(wrong)),
    })
    return row


def _init(config: dict[str, Any], opts: dict[str, Any]) -> None:
    from tss.studies import wp6_campaign as wc

    wc._init(config, opts)


def _run(job: tuple[Any, ...]) -> dict[str, Any]:
    from tss.studies import wp6_campaign as wc

    out = wc.run_job(job)
    samples = out["samples"]
    keep = None if samples is None else {k: samples[k] for k in ("freq_hz", "truth_range_m", "track_range_m")}
    return {"row": measure(out), "samples": keep, "f0_true_hz": _num(out["run"].get("fn_sat_true_hz"))}


# -- the study ---------------------------------------------------------------------------


def _with_tracker(config: dict[str, Any], settings: dict[str, Any]) -> dict[str, Any]:
    l3 = config["tiers"].get("l3") or "baseline"
    l3 = {"name": l3} if isinstance(l3, str) else dict(l3)
    l3["tracker"] = {**dict(l3.get("tracker") or {}), **settings}
    return {**config, "tiers": {**config["tiers"], "l3": l3}}


def with_preset(config: dict[str, Any], preset: str) -> dict[str, Any]:
    return _with_tracker(config, {"preset": preset})


def start_off(config: dict[str, Any]) -> dict[str, Any]:
    """The tracker of ``trk_both_campaign``: ``uh_start`` off (on by default since 2026-12-12), and as before the freeze.

    The simulator of those runs too (``simulator_preset: legacy``).
    """
    from tss.config import apply_simulator_preset

    return _with_tracker(apply_simulator_preset(config, "legacy"), {"preset": "pre_freeze", "uh_start": False})


def _med(v: list[float]) -> float:
    a = np.asarray([x for x in v if x is not None and math.isfinite(x)], dtype=float)
    return float(np.median(a)) if a.size else float("nan")


def totals(rows: list[dict[str, Any]]) -> dict[str, Any]:
    """The table row of one set and variant."""
    r = [x for x in rows if "sci05" in x]
    n_s = sum(x["n_samples"] for x in r)
    return {
        "runs": len(r),
        "late": sum(x["ratio_true"] >= FLAG_RATIO for x in r if math.isfinite(x["ratio_true"])),
        "flagged": sum(bool(x["flag"]) for x in r),
        "sci05_fail": sum(not x["sci05"] <= SCI05_LIMIT for x in r),
        "sci07_fail": sum(not x["sci07_m"] <= SCI07_LIMIT_M for x in r),
        "sci05_median": _med([x["sci05"] for x in r]),
        "sci07_median_m": _med([x["sci07_m"] for x in r]),
        "coverage_gap_median_m": _med([x["coverage_gap_m"] for x in r]),
        "completeness_median": _med([x["completeness_o"] for x in r]),
        "samples": n_s,
        "wrong_share": sum(x["n_wrong"] for x in r) / n_s if n_s else float("nan"),
    }


def table(results: dict[str, dict[str, dict[str, Any]]], groups: dict[str, list[str]]) -> tuple[str, dict[str, Any]]:
    head = ("| Set | Preset | Runs | f1/f0 >= 1.2 | Flagged | SCI-05 fail | SCI-07 fail | SCI-05 median | SCI-07 median, km "
            "| Coverage gap, km | O completeness | O samples | Wrong |")
    lines = [head, "|" + "---|" * 13]
    metrics: dict[str, Any] = {}
    for name, ids in groups.items():
        for v in VARIANTS:
            t = totals([results[v][i]["row"] for i in ids])
            metrics[f"{name} / {v}"] = t
            lines.append(f"| {name} | {v} | {t['runs']} | {t['late']} | {t['flagged']} | {t['sci05_fail']} | {t['sci07_fail']} | "
                         f"{t['sci05_median']:.3f} | {t['sci07_median_m'] / 1e3:.1f} | {t['coverage_gap_median_m'] / 1e3:.1f} | "
                         f"{t['completeness_median']:.2f} | {t['samples']} | {t['wrong_share']:.1%} |")
    return "\n".join(lines), metrics


def changed(results: dict[str, dict[str, dict[str, Any]]], ids: list[str]) -> dict[str, list[str]]:
    """The runs whose SCI-05 moved by more than 0.02, and those that crossed its limit."""
    out: dict[str, list[str]] = {"better": [], "worse": [], "pass_to_fail": [], "fail_to_pass": []}
    for i in ids:
        a, b = results["off"][i]["row"].get("sci05", math.nan), results["on"][i]["row"].get("sci05", math.nan)
        if not (math.isfinite(a) and math.isfinite(b)):
            continue
        if b < a - 0.02:
            out["better"].append(i)
        if b > a + 0.02:
            out["worse"].append(i)
        if a <= SCI05_LIMIT < b:
            out["pass_to_fail"].append(i)
        if b <= SCI05_LIMIT < a:
            out["fail_to_pass"].append(i)
    return out


def figure(path: Path, results: dict[str, dict[str, dict[str, Any]]], ids: list[str]) -> None:
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    fig, axes = plt.subplots(2, 2, figsize=(10, 7.5), constrained_layout=True)
    for ax, i in zip(axes.ravel(), ids, strict=False):
        on, off = results["on"][i], results["off"][i]
        f = on["samples"]["freq_hz"] / on["f0_true_hz"]
        truth = on["samples"]["truth_range_m"] / 1e3
        top = np.nanmax(f[np.isfinite(truth)]) if np.isfinite(truth).any() else np.nanmax(f)
        ax.plot(f, truth, color="0.6", lw=3.0, label="truth O echo")
        ax.plot(f, off["samples"]["track_range_m"] / 1e3, "o", ms=6, mfc="none", color="#1f77b4", label="preset off")
        ax.plot(f, on["samples"]["track_range_m"] / 1e3, "x", ms=5, color="#d62728", label="low_start")
        ax.set_xlim(0.9, min(float(top), 8.0) + 0.1)
        ax.set_title(f"{on['row']['case']}, clutter {on['row']['clutter']}")
        ax.set_xlabel("f / f_N at the spacecraft")
        ax.set_ylabel("virtual range, km")
        ax.grid(alpha=0.3)
    axes[0, 0].legend(frameon=False)
    fig.savefig(path, dpi=150)
    plt.close(fig)


@register_study(
    "wp6_low_start",
    description="WP6 follow-on tracker step 3: the low_start preset off and on, late runs, controls and Chapman",
    work_packages=["WP6"],
    claims=["C2"],
    status="implemented",
    requirements=["SCI-05", "SCI-07"],
)
def run(out_dir: Path, *, config: dict[str, Any], manifest: Any) -> StudyResult:
    from tss.config import repo_root
    from tss.studies import wp6_campaign as wc
    from tss.studies import wp6_late_start as ls
    from tss.studies.wp6_field_error import as_list

    opts = dict(config.get("wp6_low_start", {}) or {})
    root = Path(opts.get("reference_root") or (repo_root() / "data" / "reference"))
    sets = ls.case_sets(ls.read_pinned(root / ls.PINNED_RUNS))
    names = tuple(str(n) for n in as_list(opts.get("sets"))) or ("exposed", "control")
    indices = sorted({i for n in names for i in sets[n]})
    wopts = {**wc.DEFAULTS, "isis_indices": indices, "levels_hook": "tss.studies.wp6_low_start:run_measures",
             "seeds": [int(s) for s in as_list(opts.get("seeds"))] or list(wc.CHAPMAN_SEEDS),
             "profiles": [str(p) for p in as_list(opts.get("profiles"))] or None}
    jobs = wc.job_list(wopts, 0)
    workers = int(opts.get("workers") or max(min((os.cpu_count() or 2) - 2, 12), 1))
    manifest.seeds = {**dict(getattr(manifest, "seeds", {}) or {}), "chapman_noise": list(wopts["seeds"]),
                      "isis_noise_offset": wc.ISIS_NOISE_SEED_OFFSET}
    results: dict[str, dict[str, dict[str, Any]]] = {}
    for v in VARIANTS:
        cfg = start_off(config) if v == "off" else with_preset(start_off(config), PRESET)
        results[v] = {}
        if workers <= 1:
            _init(cfg, wopts)
            for job in jobs:
                results[v][wc.run_id(job)] = _run(job)
        else:
            with ProcessPoolExecutor(max_workers=workers, initializer=_init, initargs=(cfg, wopts)) as ex:
                futs = {ex.submit(_run, job): wc.run_id(job) for job in jobs}
                for fut in as_completed(futs):
                    results[v][futs[fut]] = fut.result()

    groups: dict[str, list[str]] = {}
    for kind, key, seed, clutter in jobs:
        rid = wc.run_id((kind, key, seed, clutter))
        if kind == "chapman":
            groups.setdefault(f"chapman, clutter {clutter}", []).append(rid)
            continue
        for n in names:
            if key in sets[n]:
                groups.setdefault(f"{n}, clutter {clutter}", []).append(rid)
    groups = {k: groups[k] for k in sorted(groups, key=lambda k: (k.startswith("chapman"), not k.startswith("exposed"), k))}
    errors = [f"{v} {i}: {results[v][i]['row']['error']}" for v in VARIANTS for i in results[v] if results[v][i]["row"].get("error")]

    # the preset-off runs against the pinned campaign
    pinned = {r["run_id"]: r for r in ls.read_pinned(root / PINNED_CAMPAIGN)}
    compared = same = 0
    for rid, res in results["off"].items():
        ref = pinned.get(rid)
        if ref is None or "sci05" not in res["row"]:
            continue
        isis = res["row"]["set"] == "isis1"
        a, b = res["row"]["sci05"], _num(ref["sci05_span" if isis else "sci05"])
        compared += 1
        same += (math.isnan(a) and math.isnan(b)) or abs(a - b) <= 1e-9

    text, metrics = table(results, groups)
    moved = changed(results, [i for ids in groups.values() for i in ids])
    out_dir.mkdir(parents=True, exist_ok=True)
    rows = [{"preset": v, "set_name": name, **results[v][i]["row"]} for v in VARIANTS for name, ids in groups.items() for i in ids]
    p_runs, p_json, p_fig = out_dir / "wp6_low_start_runs.csv", out_dir / "wp6_low_start.json", out_dir / "wp6_low_start.png"
    ls.write_rows(p_runs, rows)

    def gained(i: str) -> int:
        a, b = results["off"][i]["row"], results["on"][i]["row"]
        if "n_samples" not in a or "n_samples" not in b:
            return -10**6
        return (b["n_samples"] - b["n_wrong"]) - (a["n_samples"] - a["n_wrong"])

    exposed = groups.get("exposed, clutter on", [])
    shown = sorted(exposed, key=lambda i: (-gained(i), i))[:FIGURE_RUNS - 1]
    others = [i for ids in groups.values() for i in ids if i not in shown]
    if others:
        shown.append(min(others, key=lambda i: (gained(i), i)))
    figure(p_fig, results, shown)
    p_json.write_text(json.dumps({"metrics": metrics, "changed": moved, "figure_runs": shown, "errors": errors,
                                  "off_same_sci05_as_pinned": [same, compared]}, indent=1) + "\n", encoding="utf-8")
    summary = "\n".join([
        "The tracker's `low_start` preset off and on, on the late-start runs of `wp6_late_start`, their controls and the "
        "Chapman profiles (module docstring).  `f1/f0` is on the true f_N at the spacecraft, the flag on the value used.", "",
        text, "",
        f"SCI-05 moved by more than 0.02: better in {len(moved['better'])} runs, worse in {len(moved['worse'])}; "
        f"fail to pass {len(moved['fail_to_pass'])}, pass to fail {len(moved['pass_to_fail'])}"
        + (f" ({', '.join(moved['pass_to_fail'])})" if moved["pass_to_fail"] else "") + ".",
        f"Preset-off SCI-05 against the pinned `{PINNED_CAMPAIGN}`: the same in {same} of {compared} runs.", "",
        "`wp6_low_start.png`: the three late-start runs (clutter on) that gain most correct samples with the preset, and the "
        "run that loses most (last panel).", "",
        ("Runs with an error: " + "; ".join(errors)) if errors else "No run failed.", ""])
    return StudyResult(outputs=[p_runs, p_json, p_fig], summary=summary, metrics=metrics)
