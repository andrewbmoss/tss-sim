"""Layer: studies
WP: WP6
Claims: C2
Status: implemented
Requirements: SCI-05, SCI-07

WP6 follow-on tracker, step 1: where the late-start runs lose their first echoes (``Plans/WP6_followon_tracker_plan.md``).

THE QUESTION
------------
In 23 ISIS-1 clutter-on runs of ``trk_both_campaign`` the first retrieved level is at 1.2 f0 or more (true f0), although
the truth returns an O echo at a median 1.02 f0: the chain starts several echoes late.  This study reruns those runs and a
matched control set with the tracker unchanged and says, echo by echo, why each truth O echo under the first level was
not used: below the evidence threshold, masked as a streak, shadowed, excluded by the search region, the X path, the X
prediction or the ground echo, trimmed from the path, refused by the slope limit, outscored, rejected after tracking, or
traced but under the starting value used.

HOW
---
The runs are the campaign's own (``wp6_campaign.run_job``: same record, seed, clutter and configuration), so a run here
is the pinned run again; the study checks that its first level is the pinned one.  The tracker's internal arrays are
read by wrapping its module functions in the worker (nothing in the tracker is changed): the flattened image, the streak
columns, the priors, the last O search (allowed cells, start cost, path before and after the trim), the X path and the X
prediction it used.

Sets (from ``data/reference/wp6_first_lamina/wp6_first_lamina_pinned.csv``):

* ``exposed``: the ISIS-1 clutter-on runs with f1 / f0 of 1.2 or more (23);
* ``exposed_off``: the same records with clutter off;
* ``control``: for each exposed run, an ISIS-1 clutter-on run with f1 / f0 under 1.1, of the same band of f_N at the
  spacecraft and the nearest true f0, each used once;
* ``control_off``: the same records with clutter off.

A truth O echo is looked for within 8 km (four cells of the tracker's grid) of its range.

RUNNING
-------
``tss study wp6_late_start --out results/wp6_late_start --strict``; 92 chain runs, a few minutes on 12 workers.  Options
under ``wp6_late_start``: ``sets``, ``workers``, ``tracker`` (settings passed to the L3 tier, for example
``{preset: low_start}``), ``reference_root``.
"""

from __future__ import annotations

import csv
import json
import math
import os
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path
from typing import Any

import numpy as np

from tss.studies import StudyResult, register_study

PINNED_RUNS = "wp6_first_lamina/wp6_first_lamina_pinned.csv"
SETS: tuple[str, ...] = ("exposed", "exposed_off", "control", "control_off")
WINDOW_M = 8.0e3
"""How near a cell or a sample must lie to a truth echo to count as it, metres."""
OFF_M = 20.0e3
"""A sample this far from the truth O echo of its column, or in a column with none, is counted as wrong."""
WIDE_M = 30.0e3
"""A wider window, reported beside the cause so that an echo displaced in range is not mistaken for an absent one."""
CAUSES: tuple[str, ...] = (
    "traced_below_start", "rejected_after_tracking", "trimmed", "streak", "weak", "shadow", "region", "taken_by_x",
    "order_x", "x_gate", "ground", "fall", "steep_rise", "gap", "outscored", "beyond_range",
)

_REC: dict[str, Any] = {}


# -- the cases -------------------------------------------------------------------------


def read_pinned(path: Path) -> list[dict[str, str]]:
    with path.open(encoding="utf-8", newline="") as fh:
        return list(csv.DictReader(fh))


def _num(v: Any) -> float:
    try:
        return float(v)
    except (TypeError, ValueError):
        return float("nan")


def case_sets(rows: list[dict[str, str]], *, exposed_ratio: float = 1.2, control_ratio: float = 1.1) -> dict[str, list[int]]:
    """The record indices of the exposed set and of its matched controls (the ``_off`` sets are the same records).

    A control is an ISIS-1 clutter-on run with ``ratio_true`` under ``control_ratio``, in the same ``fn_band`` as the
    exposed run and nearest to its true f0 (in the logarithm), each used once; exposed runs are matched in order of
    their index.
    """
    isis = [r for r in rows if r["set"] == "isis1" and r["clutter"] == "on" and math.isfinite(_num(r["ratio_true"]))]

    def index(r: dict[str, str]) -> int:
        return int(r["run_id"].split(":")[1].rsplit("_", 1)[-1])

    exposed = sorted((r for r in isis if _num(r["ratio_true"]) >= exposed_ratio), key=index)
    pool = [r for r in isis if _num(r["ratio_true"]) < control_ratio]
    used: set[str] = set()
    controls = []
    for e in exposed:
        cand = [r for r in pool if r["fn_band"] == e["fn_band"] and r["run_id"] not in used]
        if not cand:
            continue
        best = min(cand, key=lambda r: (abs(math.log(_num(r["f0_true_hz"]) / _num(e["f0_true_hz"]))), index(r)))
        used.add(best["run_id"])
        controls.append(best)
    ex, co = [index(r) for r in exposed], [index(r) for r in controls]
    return {"exposed": ex, "exposed_off": ex, "control": sorted(co), "control_off": sorted(co)}


def jobs_of(sets: dict[str, list[int]], names: tuple[str, ...]) -> list[tuple[str, tuple[Any, ...]]]:
    """``(set name, campaign job)`` for every run of the named sets."""
    from tss.studies.wp6_campaign import ISIS_NOISE_SEED_OFFSET

    out = []
    for name in names:
        clutter = "off" if name.endswith("_off") else "on"
        out += [(name, ("isis", int(i), int(i) + ISIS_NOISE_SEED_OFFSET, clutter)) for i in sets[name]]
    return out


# -- the recorder ------------------------------------------------------------------------


def _install_recorder() -> None:
    """Wrap the tracker's module functions so that the last searches of a run can be read; behaviour is unchanged."""
    from tss.l3_signal import tracker as tk

    if getattr(tk, "_late_start_recorder", False):
        return
    streak0, shadow0, priors0, viterbi0, trim0, predict0, check0 = (tk.streak_columns, tk._shadow_suppress, tk.onboard_priors,
                                                                     tk.viterbi_path, tk._trim, tk.predict_x_range_m, tk.check_start)

    def streak(*a: Any, **k: Any) -> Any:
        out = streak0(*a, **k)
        _REC["streak"] = out
        return out

    def shadow(img: Any, *a: Any, **k: Any) -> Any:
        out = shadow0(img, *a, **k)
        _REC["img"], _REC["img_shadowed"] = img, out
        _REC["x_path"], _REC["x_pred"], _REC["calls"] = None, None, 0
        return out

    def priors(*a: Any, **k: Any) -> Any:
        out = priors0(*a, **k)
        _REC["priors"] = dict(out)
        return out

    def check(*a: Any, **k: Any) -> Any:
        out = check0(*a, **k)
        _REC["checked"] = dict(out)
        return out

    def trim(path: Any, *a: Any, **k: Any) -> Any:
        _REC["untrimmed"] = np.array(path, copy=True)
        return trim0(path, *a, **k)

    def predict(*a: Any, **k: Any) -> Any:
        out = predict0(*a, **k)
        _REC["x_pred_last"] = out
        return out

    def viterbi(score: Any, allowed: Any, start_cost: Any, grid_m: float, s: Any, up_cap_cols: Any = None,
                **k: Any) -> Any:
        out = viterbi0(score, allowed, start_cost, grid_m, s, up_cap_cols, **k)
        # the O search is the one that is given the column caps (None unless cusp tracking is on)
        _REC["calls"] = _REC.get("calls", 0) + 1
        if _REC.get("is_o"):
            _REC["o"] = {"allowed": np.array(allowed, copy=True), "start_cost": np.array(start_cost, copy=True),
                         "score": score, "path": out[0].copy(), "untrimmed": _REC.get("untrimmed"),
                         "x_path": _REC.get("x_path"), "x_pred": _REC.get("x_pred"), "settings": s}
        else:
            _REC["x_path_last"] = out[0].copy()
        return out

    def viterbi_dispatch(score: Any, allowed: Any, start_cost: Any, grid_m: float, s: Any, *a: Any, **k: Any) -> Any:
        is_o = "up_cap_cols" in k
        if is_o:
            _REC["x_path"], _REC["x_pred"] = _REC.get("x_path_last"), _REC.get("x_pred_last")
        _REC["is_o"] = is_o
        cap = k.pop("up_cap_cols", a[0] if a else None)
        return viterbi(score, allowed, start_cost, grid_m, s, cap, **k)

    tk.streak_columns, tk._shadow_suppress, tk.onboard_priors = streak, shadow, priors
    tk._trim, tk.predict_x_range_m, tk.viterbi_path, tk.check_start = trim, predict, viterbi_dispatch, check
    tk._late_start_recorder = True


# -- the classification --------------------------------------------------------------------


def x_gates(x_pred: np.ndarray, s: Any) -> np.ndarray:
    """The width of the gate about the predicted X trace, as ``track_traces`` forms it."""
    g = np.maximum(s.x_gate_m, s.x_gate_frac * np.nan_to_num(x_pred))
    fin = np.isfinite(x_pred)
    slope = np.zeros(x_pred.size)
    if np.count_nonzero(fin) >= 2:
        filled = np.where(fin, x_pred, np.interp(np.arange(x_pred.size), np.flatnonzero(fin), x_pred[fin]))
        slope = np.where(fin, np.abs(np.gradient(filled)), 0.0)
    return g + s.x_gate_slope * slope


def step_cause(r_from_m: float, r_to_m: float, s: Any) -> str:
    """Why the search may not step from one range to another between two path points: ``fall``, ``steep_rise`` or ``""``."""
    if r_to_m - r_from_m < -s.down_tol_m - 1e-6:
        return "fall"
    if r_to_m - r_from_m > min(max(s.up_max_m, s.up_frac * r_from_m), s.up_cap_m) + 1e-6:
        return "steep_rise"
    return ""


def chain_cause(i: int, r_m: float, ahead: list[tuple[int, float]], join: int | None, s: Any) -> tuple[str, float, int]:
    """What stops a path along the truth trace from column ``i`` to the column ``join`` where the final path meets it.

    ``ahead`` holds the later columns whose truth echo the search could have used (allowed, positive evidence), with
    the truth range.  The first obstacle is returned with the step that makes it (metres) and its column: a gap of more
    than ``max_gap`` columns, a fall past ``down_tol_m`` or a rise past the slope limit; ``outscored`` if the truth
    trace could be followed and was not chosen.
    """
    prev_i, prev_r = i, r_m
    for j, r in ahead:
        if join is not None and j > join:
            break
        if j - prev_i > s.max_gap + 1:
            return "gap", r - prev_r, j
        bad = step_cause(prev_r, r, s)
        if bad:
            return bad, r - prev_r, j
        prev_i, prev_r = j, r
    if join is not None and join - prev_i > s.max_gap + 1:
        return "gap", math.nan, join
    return "outscored", math.nan, -1


def usable(i: int, rt_m: float, rec: dict[str, Any]) -> bool:
    """Whether the O search had a cell near a truth echo that it could use."""
    o = rec["o"]
    s = o["settings"]
    r_grid = (np.arange(o["allowed"].shape[1]) + 0.5) * s.grid_m
    return not rec["streak"][i] and bool(np.any((np.abs(r_grid - rt_m) <= WINDOW_M) & o["allowed"][i] & (o["score"][i] > 0.0)))


def classify_echo(i: int, rt_m: float, *, freq: np.ndarray, rec: dict[str, Any], out_range: np.ndarray,
                  quality: np.ndarray, f0_used_hz: float, next_echoes: list[tuple[int, float]]) -> dict[str, Any]:
    """The cause for which the truth O echo of column ``i`` at ``rt_m`` was not used (module docstring)."""
    o = rec["o"]
    s = o["settings"]
    img, shadowed = rec["img"], rec["img_shadowed"]
    n_r = img.shape[1]
    r_grid = (np.arange(n_r) + 0.5) * s.grid_m
    win = np.abs(r_grid - rt_m) <= WINDOW_M
    snr = float(np.max(img[i][win])) if win.any() else float("-inf")
    traced = float(out_range[i]) if i < out_range.size else float("nan")
    wide = np.abs(r_grid - rt_m) <= WIDE_M
    info: dict[str, Any] = {"snr_db": snr, "snr_wide_db": float(np.max(img[i][wide])) if wide.any() else math.nan,
                            "streak": bool(rec["streak"][i]), "path_offset_m": math.nan, "quality": int(quality[i])}

    def near(path: np.ndarray | None) -> bool:
        return path is not None and path[i] >= 0 and abs(r_grid[path[i]] - rt_m) <= WINDOW_M

    if o["path"][i] >= 0:
        info["path_offset_m"] = float(r_grid[o["path"][i]] - rt_m)
    if math.isfinite(traced) and abs(traced - rt_m) <= 2.5 * WINDOW_M and freq[i] <= f0_used_hz * (1.0 + 1e-6):
        return {"cause": "traced_below_start", **info}
    if not win.any():
        return {"cause": "beyond_range", **info}
    if near(o["path"]):
        return {"cause": "rejected_after_tracking" if not math.isfinite(traced) else "traced_below_start", **info}
    if near(o["untrimmed"]):
        return {"cause": "trimmed", **info}
    if near(o["x_path"]):
        return {"cause": "taken_by_x", **info}
    if rec["streak"][i]:
        return {"cause": "streak", **info}
    if snr < 10.0 * math.log10(s.tbd_bias):
        return {"cause": "weak", **info}
    if not np.any(shadowed[i][win] > 10.0 * math.log10(s.tbd_bias)):
        return {"cause": "shadow", **info}
    if not usable(i, rt_m, rec):
        pri = rec["priors"]
        half = np.diff(freq, prepend=freq[0] - (freq[1] - freq[0])) * 0.5
        o_lo = float(freq[0]) if pri.get("f_n_method") == "trace_floor" else float(pri.get("f_n_hz") or freq[0])
        if freq[i] < o_lo - 1.5 * half[i]:
            return {"cause": "region", **info}
        x = o["x_path"]
        sep = int(round(s.order_sep_m / s.grid_m))
        if x is not None and x[i] >= 0 and not np.any(win[x[i] + sep + 1:]):
            return {"cause": "order_x", **info}
        pred = o["x_pred"]
        if pred is not None and np.isfinite(pred[i]) and (x is None or x[i] < 0):
            if np.all(np.abs(r_grid[win] - pred[i]) <= x_gates(pred, s)[i]):
                return {"cause": "x_gate", **info}
        return {"cause": "ground", **info}
    join = next((j for j, r in next_echoes if o["path"][j] >= 0 and abs(r_grid[o["path"][j]] - r) <= WINDOW_M), None)
    cause, step_m, col = chain_cause(i, rt_m, [(j, r) for j, r in next_echoes if usable(j, r, rec)], join, s)
    return {"cause": cause, **info, "obstacle_step_m": step_m, "obstacle_column": col}


def analyse_run(out: dict[str, Any], rec: dict[str, Any]) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    """The run row and one row per truth O echo under the first retrieved level."""
    run, samples, levels = out["run"], out["samples"], out["levels"]
    freq = samples["freq_hz"]
    truth = samples["truth_range_m"]
    f0_true, f0_used = float(run["fn_sat_true_hz"]), float(run["f0_hz"])
    pf = levels["plasma_freq_hz"]
    below = pf[np.isfinite(pf) & (pf > f0_used * (1.0 + 1e-6))]
    f1 = float(below.min()) if below.size else float("nan")
    echo = [(int(i), float(truth[i])) for i in np.flatnonzero(np.isfinite(truth) & (freq > f0_true))]
    lost = [(i, r) for i, r in echo if math.isfinite(f1) and freq[i] < f1 * (1.0 - 1e-6)]
    traced = np.flatnonzero(np.isfinite(samples["track_range_m"]))
    pri = rec.get("priors") or {}
    rows = []
    for i, rt in lost:
        c = classify_echo(i, rt, freq=freq, rec=rec, out_range=samples["track_range_m"], quality=samples["quality"].astype(int),
                          f0_used_hz=f0_used, next_echoes=[(j, r) for j, r in echo if j > i])
        rows.append({"run_id": run["run_id"], "column": i, "freq_hz": float(freq[i]), "ratio": float(freq[i]) / f0_true,
                     "truth_range_m": rt, "track_range_m": float(samples["track_range_m"][i]), **c})
    got = samples["track_range_m"]
    ok = np.isfinite(got)
    wrong = ok & ~(np.abs(got - truth) <= OFF_M)
    counts = {c: sum(r["cause"] == c for r in rows) for c in CAUSES}
    checked = rec.get("checked") or {}
    row = {
        "run_id": run["run_id"], "index": run["index"], "clutter": run["clutter"], "f0_true_hz": f0_true, "f0_used_hz": f0_used,
        "f1_hz": f1, "ratio_true": f1 / f0_true if f0_true > 0 else math.nan, "f_first_traced_hz": float(freq[traced].min()) if traced.size else math.nan,
        "f_n_search_hz": float(pri.get("f_n_hz", math.nan)), "f_n_search_method": str(pri.get("f_n_method")),
        "f_n_final_method": str(checked.get("f_n_method")), "f0_check": str(checked.get("f0_check")),
        "trace_floor_hz": float(pri.get("trace_floor_hz", math.nan)),
        "n_lost": len(rows), "dominant": max(counts, key=counts.get) if rows else "none",
        "first_lost": rows[0]["cause"] if rows else "none",
        "sci05_span": run.get("sci05_span", math.nan), "sci07_span_m": run.get("sci07_span_m", math.nan),
        "n_traced": run.get("n_traced"), "n_samples": int(np.count_nonzero(ok)), "n_wrong": int(np.count_nonzero(wrong)),
        "n_echoes": len(echo), "n_echoes_traced": int(sum(bool(ok[i]) and not wrong[i] for i, _ in echo)), **{f"n_{c}": v for c, v in counts.items()},
    }
    return row, rows


# -- one run, in a worker --------------------------------------------------------------


def _init(config: dict[str, Any], opts: dict[str, Any]) -> None:
    from tss.studies import wp6_campaign as wc

    wc._init(config, opts)
    _install_recorder()


def _run(name: str, job: tuple[Any, ...]) -> dict[str, Any]:
    from tss.studies import wp6_campaign as wc

    _REC.clear()
    out = wc.run_job(job)
    if out["samples"] is None or "o" not in _REC:
        return {"set": name, "run": out["run"], "row": None, "echoes": []}
    row, echoes = analyse_run(out, _REC)
    return {"set": name, "run": out["run"], "row": row, "echoes": echoes}


# -- the study ---------------------------------------------------------------------------


def write_rows(path: Path, rows: list[dict[str, Any]]) -> None:
    keys: list[str] = []
    for r in rows:
        keys += [k for k in r if k not in keys]
    with path.open("w", encoding="utf-8", newline="") as fh:
        wr = csv.DictWriter(fh, fieldnames=keys)
        wr.writeheader()
        wr.writerows(rows)


def _median(v: list[float]) -> float:
    a = np.asarray([x for x in v if x is not None and math.isfinite(x)], dtype=float)
    return float(np.median(a)) if a.size else float("nan")


def summarise(rows: list[dict[str, Any]], echoes: list[dict[str, Any]], names: tuple[str, ...]) -> str:
    by_set = {n: [r for r in rows if r["set"] == n] for n in names}
    lines = ["Truth O echoes under the first retrieved level, by the cause for which the chain did not use them (module "
             "docstring), and the runs by their most common cause.", "",
             "| Set | Runs | f1/f0 median | f1/f0 >= 1.2 | Echoes lost, median per run | SCI-05 span fails | f_N start method (final) |",
             "|---|---|---|---|---|---|---|"]
    for n, rs in by_set.items():
        methods: dict[str, int] = {}
        for r in rs:
            methods[r["f0_method"]] = methods.get(r["f0_method"], 0) + 1
        lines.append(f"| {n} | {len(rs)} | {_median([r['ratio_true'] for r in rs]):.2f} | "
                     f"{sum(r['ratio_true'] >= 1.2 for r in rs if math.isfinite(r['ratio_true']))} | {_median([r['n_lost'] for r in rs]):.0f} | "
                     f"{sum(_num(r['sci05_span']) > 0.15 for r in rs)} | "
                     + ", ".join(f"{k} {v}" for k, v in sorted(methods.items(), key=lambda x: -x[1])) + " |")
    lines += ["", "### Echoes lost, by cause", "", "| Cause | " + " | ".join(names) + " |", "|---|" + "---|" * len(names)]
    for c in CAUSES:
        counts = [sum(r[f"n_{c}"] for r in by_set[n]) for n in names]
        if any(counts):
            lines.append(f"| {c} | " + " | ".join(str(v) for v in counts) + " |")
    lines.append("| all | " + " | ".join(str(sum(r["n_lost"] for r in by_set[n])) for n in names) + " |")
    for title, key in (("most common cause", "dominant"), ("cause of the lowest lost echo", "first_lost")):
        lines += ["", f"### Runs by {title}", "", "| Cause | " + " | ".join(names) + " |", "|---|" + "---|" * len(names)]
        for c in (*CAUSES, "none"):
            counts = [sum(r[key] == c for r in by_set[n]) for n in names]
            if any(counts):
                lines.append(f"| {c} | " + " | ".join(str(v) for v in counts) + " |")
    lines += ["", f"{len(rows)} runs, {len(echoes)} lost echoes.", ""]
    return "\n".join(lines)


@register_study(
    "wp6_late_start",
    description="WP6 follow-on tracker step 1: why the late-start runs lose their first echoes (no tracker change)",
    work_packages=["WP6"],
    claims=["C2"],
    status="implemented",
    requirements=["SCI-05", "SCI-07"],
)
def run(out_dir: Path, *, config: dict[str, Any], manifest: Any) -> StudyResult:
    from tss.config import repo_root
    from tss.studies import wp6_campaign as wc

    opts = dict(config.get("wp6_late_start", {}) or {})
    root = Path(opts.get("reference_root") or (repo_root() / "data" / "reference"))
    pinned = read_pinned(root / PINNED_RUNS)
    sets = case_sets(pinned)
    from tss.studies.wp6_field_error import as_list

    names = tuple(str(n) for n in as_list(opts.get("sets"))) or SETS
    jobs = jobs_of(sets, names)
    tracker = dict(opts.get("tracker") or {})
    # The pinned runs were made before ``uh_start`` was on by default (2026-12-12), so it is off unless asked for,
    # and with the simulator as it was then.
    from tss.config import apply_simulator_preset

    cfg = apply_simulator_preset(config, "legacy")
    l3 = cfg["tiers"].get("l3") or "baseline"
    l3 = {"name": l3} if isinstance(l3, str) else dict(l3)
    cfg["tiers"] = {**cfg["tiers"], "l3": {**l3, "tracker": {"preset": "pre_freeze", "uh_start": False, **tracker}}}
    indices = sorted({j[1] for _, j in jobs})
    wopts = {**wc.DEFAULTS, "isis_indices": indices}
    workers = int(opts.get("workers") or max(min((os.cpu_count() or 2) - 2, 12), 1))
    manifest.seeds = {**dict(getattr(manifest, "seeds", {}) or {}), "isis_noise_offset": wc.ISIS_NOISE_SEED_OFFSET}
    results: dict[tuple[str, str], dict[str, Any]] = {}
    if workers <= 1:
        _init(cfg, wopts)
        for name, job in jobs:
            results[(name, wc.run_id(job))] = _run(name, job)
    else:
        with ProcessPoolExecutor(max_workers=workers, initializer=_init, initargs=(cfg, wopts)) as ex:
            futs = {ex.submit(_run, name, job): (name, wc.run_id(job)) for name, job in jobs}
            for fut in as_completed(futs):
                results[futs[fut]] = fut.result()
    rows, echoes, failed = [], [], []
    p1 = {r["run_id"].replace("isis_", ""): r for r in pinned}
    for name, job in jobs:
        res = results[(name, wc.run_id(job))]
        if res["row"] is None:
            failed.append(f"{wc.run_id(job)}: {res['run'].get('error', 'no trace')}")
            continue
        ref = p1.get(wc.run_id(job))
        row = {"set": name, "f0_method": res["run"].get("f0_method"), **res["row"]}
        row["f1_pinned_hz"] = _num(ref["f1_hz"]) if ref else math.nan
        rows.append(row)
        echoes += [{"set": name, **e} for e in res["echoes"]]
    out_dir.mkdir(parents=True, exist_ok=True)
    p_runs, p_echo = out_dir / "wp6_late_start_runs.csv", out_dir / "wp6_late_start_echoes.csv"
    write_rows(p_runs, rows)
    write_rows(p_echo, echoes)
    same = [r for r in rows if math.isfinite(r["f1_pinned_hz"]) and math.isfinite(r["f1_hz"])]
    n_same = sum(abs(r["f1_hz"] - r["f1_pinned_hz"]) <= 1.0 for r in same)
    text = summarise(rows, echoes, names)
    if not tracker:
        text += f"\nFirst level against the pinned run (`{PINNED_RUNS}`): the same in {n_same} of {len(same)} runs.\n"
    else:
        text += f"\nTracker settings: {json.dumps(tracker)}.\n"
    if failed:
        text += "\nRuns without a result: " + "; ".join(failed) + "\n"
    p_json = out_dir / "wp6_late_start.json"
    p_json.write_text(json.dumps({"sets": {k: sets[k] for k in names}, "tracker": tracker, "n_runs": len(rows),
                                  "failed": failed, "first_level_same_as_pinned": [n_same, len(same)]}, indent=1) + "\n",
                      encoding="utf-8")
    metrics = {n: {"n": sum(r["set"] == n for r in rows),
                   "n_exposed": sum(r["set"] == n and r["ratio_true"] >= 1.2 for r in rows if math.isfinite(r["ratio_true"]))}
               for n in names}
    return StudyResult(outputs=[p_runs, p_echo, p_json], summary=text, metrics=metrics)
