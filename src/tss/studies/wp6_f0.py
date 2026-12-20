"""Layer: studies
WP: WP6
Claims: C2
Status: implemented
Requirements: SCI-18

WP6 Phase 1b, step 3: the starting plasma frequency.  P1a found that an error of
``f_0`` moves every height below it and dominates the height sigma on four of the
six Chapman profiles.  This study measures that error, asks whether it is common to
two passes, propagates it properly, and says what each accuracy costs.  It reports;
it changes neither the tracker nor the starting-value estimator.

(a) THE ERROR OF THE ONBOARD START
    The starting value the inversion used (``f0_hz``, from the tracker's resonances,
    trace floor or trace start) against the truth plasma frequency at the spacecraft
    (the L0 state at the spacecraft height), by source and method, over the runs of
    ``wp6_campaign``: median, 5th and 95th percentile, in hertz and in local
    frequency steps, and how often the error is within half a step (the tracker's
    claim) and within a step over root twelve (the uniform rule's sigma).

(b) TWO PASSES OF ONE GROUND TRACK
    Pairs of ISIS-1 records on one pass, about 1 and 4.4 minutes apart (the archive
    holds an ionogram every 28 s, so the offsets are two and nine records), are put
    through the chain, clutter on and off.  The error of each start, in steps, is
    correlated between the two passes, and binned by how far the true plasma
    frequency at the spacecraft moved between them (a start is quantised to the
    sweep's frequency grid, so errors are common to two passes if the plasma
    frequency moved by less than a step).  ``var(e1 - e2) / (var(e1) + var(e2))`` is 1
    for independent errors and 0 for a common one: it is what route two's
    difference of two heights sees.

(c) THE QUADRATURE AGAINST THE DERIVATIVE AND THE MONTE CARLO
    The cases of ``wp6_uncertainty`` at three starting-value rules, with the
    starting-value term by the derivative, by quadrature over the bounded
    distribution (``error_budget.with_uncertainty(f0_method=...)``) and by a Monte
    Carlo of the inversion: the share of levels within 10 % of the Monte Carlo and
    the median ratio.

(d) WHAT AN ACCURACY OF f_0 COSTS
    ``sigma_z`` at the reflection level (the median over a case's levels, the
    starting value by quadrature) for ``f_0`` good to 0.1, 0.5, 1 and 2.5 %, with
    the tracker's range sigma as it is and as calibrated, and the vertical drift
    error ``sigma_w = sqrt(2) sigma_z / dt`` of route two at ``dt`` of 1, 2, 4.4 and
    8.7 minutes.

RUNNING
-------
``tss study wp6_f0 --out results/wp6_f0 --strict``; options in the ``wp6_f0`` block:
``input`` (the ``wp6_campaign`` folder, default ``data/reference/wp5_rebaseline_campaign``),
``pairs_per_offset`` (80), ``pair_clutter`` (``["on", "off"]``), ``draws`` (200),
``workers``.
"""

from __future__ import annotations

import csv
import json
import math
import os
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from typing import Any

import numpy as np

from tss.studies import StudyResult, register_study

PAIR_SEED = 20261202
"""Seed of the draw of ISIS-1 record pairs."""
PAIR_OFFSETS_S = ((60.0, 15.0), (264.0, 30.0))
"""The along-track offsets (seconds) and their tolerances: about 1 and 4.4 minutes."""
PAIR_DALT_MAX_KM = 150.0
"""Records of a pair must be this close in spacecraft height (one pass)."""
F0_FRACTIONS = (0.001, 0.005, 0.01, 0.025)
DTS_S = (60.0, 120.0, 264.0, 522.0)
"""1, 2, 4.4 and 8.7 minutes."""
MOVE_BINS = (("<0.5", 0.0, 0.5), ("0.5-1", 0.5, 1.0), ("1-2", 1.0, 2.0), (">=2", 2.0, math.inf))

DEFAULTS: dict[str, Any] = {
    "input": "data/reference/wp5_rebaseline_campaign", "pairs_per_offset": 80, "pair_clutter": ["on", "off"],
    "draws": 200, "workers": None, "range_sigma_m": [300.0, "calibrated"],
}


# -- (a) the error of the onboard start -----------------------------------------------


def local_step_hz(grid_hz: np.ndarray, f_hz: float) -> float:
    """The frequency step of the sweep across ``f_hz``."""
    g = np.unique(np.asarray(grid_hz, dtype=float))
    g = g[np.isfinite(g)]
    if g.size < 2:
        return float("nan")
    i = int(np.searchsorted(g, float(f_hz)))
    lo, hi = max(i - 1, 0), min(i, g.size - 1)
    if hi == lo:
        hi = min(lo + 1, g.size - 1)
    return float(g[hi] - g[lo])


def _stats(e_hz: np.ndarray, step_hz: np.ndarray) -> dict[str, Any]:
    ok = np.isfinite(e_hz) & np.isfinite(step_hz) & (step_hz > 0)
    e, st = e_hz[ok], step_hz[ok]
    es = e / st
    if e.size == 0:
        return {"n": 0}
    return {
        "n": int(e.size), "median_hz": float(np.median(e)), "p5_hz": float(np.percentile(e, 5)),
        "p95_hz": float(np.percentile(e, 95)), "rms_hz": float(np.sqrt(np.mean(e**2))),
        "median_steps": float(np.median(es)), "p5_steps": float(np.percentile(es, 5)),
        "p95_steps": float(np.percentile(es, 95)), "rms_steps": float(np.sqrt(np.mean(es**2))),
        "above_truth": float(np.mean(e > 0.0)), "within_half_step": float(np.mean(np.abs(es) <= 0.5 + 1e-12)),
        "within_uniform_sigma": float(np.mean(np.abs(es) <= 1.0 / math.sqrt(12.0))),
    }


def error_table(runs: list[dict[str, Any]]) -> dict[str, dict[str, Any]]:
    """Error of the start (``f0_hz`` less the true plasma frequency) by source and method, and overall."""
    e = np.array([float(r["f0_hz"]) - float(r["fn_sat_true_hz"]) for r in runs])
    st = np.array([float(r["step_hz"]) for r in runs])
    keys = np.array([f"{r['f0_source']}|{r['f0_method']}" for r in runs])
    out = {k: _stats(e[keys == k], st[keys == k]) for k in sorted(set(keys))}
    out["all"] = _stats(e, st)
    return out


# -- (b) two passes -------------------------------------------------------------------


def select_pairs(t_s: np.ndarray, alt_km: np.ndarray, *, offset_s: float, tol_s: float, n: int, seed: int,
                 dalt_max_km: float = PAIR_DALT_MAX_KM) -> list[tuple[int, int]]:
    """Disjoint pairs ``(i, j)`` of records ``offset_s`` apart (within ``tol_s``) at one spacecraft height.

    Candidates are drawn in a seeded random order and a record is used once.
    """
    t = np.asarray(t_s, dtype=float)
    alt = np.asarray(alt_km, dtype=float)
    order = np.argsort(t)
    ts = t[order]
    cand: list[tuple[int, int]] = []
    for ii, i in enumerate(order):
        lo = int(np.searchsorted(ts, ts[ii] + offset_s - tol_s))
        hi = int(np.searchsorted(ts, ts[ii] + offset_s + tol_s, side="right"))
        for jj in range(lo, hi):
            j = int(order[jj])
            if j != i and abs(alt[j] - alt[i]) <= dalt_max_km:
                cand.append((int(i), j))
    if not cand:
        return []
    rng = np.random.default_rng(int(seed))
    used: set[int] = set()
    out: list[tuple[int, int]] = []
    for k in rng.permutation(len(cand)):
        i, j = cand[int(k)]
        if i in used or j in used:
            continue
        used.update((i, j))
        out.append((i, j))
        if len(out) >= n:
            break
    return out


def pair_statistics(e1_steps: np.ndarray, e2_steps: np.ndarray, moved_steps: np.ndarray) -> dict[str, Any]:
    """Correlation of the two passes' errors, and ``var(e1 - e2) / (var(e1) + var(e2))``, overall and by move."""
    a, b, m = (np.asarray(x, dtype=float) for x in (e1_steps, e2_steps, moved_steps))
    ok = np.isfinite(a) & np.isfinite(b) & np.isfinite(m)
    a, b, m = a[ok], b[ok], m[ok]

    def block(sel: np.ndarray) -> dict[str, Any]:
        x, y = a[sel], b[sel]
        if x.size < 5:
            return {"n": int(x.size), "corr": float("nan"), "spearman": float("nan"), "var_diff_over_sum": float("nan")}
        rx, ry = np.argsort(np.argsort(x)), np.argsort(np.argsort(y))
        return {"n": int(x.size), "corr": float(np.corrcoef(x, y)[0, 1]),
                "spearman": float(np.corrcoef(rx, ry)[0, 1]),
                "var_diff_over_sum": float(np.var(x - y) / (np.var(x) + np.var(y)))}

    out = block(np.ones(a.size, dtype=bool))
    out["by_move"] = [{"bin": name, **block((m >= lo) & (m < hi))} for name, lo, hi in MOVE_BINS]
    return out


# -- (d) what an accuracy costs -------------------------------------------------------


def drift_error_rows(sigma_z_m: dict[str, float], *, dts_s: tuple[float, ...] = DTS_S) -> list[dict[str, Any]]:
    """Route two's vertical drift error ``sqrt(2) sigma_z / dt`` for each case and interval."""
    return [{"case": c, "sigma_z_m": float(s), "dt_s": float(dt), "sigma_w_mps": math.sqrt(2.0) * float(s) / float(dt)}
            for c, s in sigma_z_m.items() for dt in dts_s]


# -- the study ------------------------------------------------------------------------


def _read_runs(folder: Path) -> list[dict[str, Any]]:
    from tss.studies.wp6_campaign import read_gz

    with (folder / "wp6_campaign_runs.csv").open(encoding="utf-8", newline="") as fh:
        runs = [r for r in csv.DictReader(fh) if not r.get("error")]
    grids: dict[str, list[float]] = {}
    for r in read_gz(folder / "wp6_campaign_samples.csv.gz"):
        grids.setdefault(r["run_id"], []).append(float(r["freq_hz"]))
    out = []
    for r in runs:
        if r.get("no_trace") in ("True", "true", "1") or not r.get("f0_hz") or not math.isfinite(float(r["f0_hz"])):
            continue
        r = dict(r)
        r["step_hz"] = local_step_hz(np.array(grids.get(r["run_id"], [])), float(r["f0_hz"]))
        out.append(r)
    return out


def _pair_job(job: tuple[Any, ...]) -> dict[str, Any]:
    from tss.studies import wp6_campaign as wc

    out = wc.run_job(job)
    run = out["run"]
    if out["samples"] is None or run.get("error"):
        return {"run_id": run["run_id"], "error": run.get("error", "no result")}
    return {"run_id": run["run_id"], "f0_hz": run["f0_hz"], "fn_sat_true_hz": run["fn_sat_true_hz"],
            "f0_source": run["f0_source"], "f0_method": run["f0_method"], "no_trace": run["no_trace"],
            "step_hz": local_step_hz(out["samples"]["freq_hz"], run["f0_hz"]), "error": ""}


def _case_job(args: tuple[Any, ...]) -> dict[str, Any]:
    from tss.studies import wp6_uncertainty as wu

    kind = args[0]
    if kind == "run_case":
        return {"kind": kind, "result": wu.run_case(args[1])}
    _, idx, spec, sr, frac, config = args
    case = (wu.exponential_case(spec["theta_deg"]) if spec["kind"] == "exponential"
            else wu.chapman_case(spec["name"], config, "leo_500km_single"))
    lv = wu.sigma_z_levels(case, range_sigma_m=float(sr), f0_frac=float(frac))
    return {"kind": "sigma", "case": case["label"], "range_sigma_m": float(sr), "f0_frac": float(frac),
            "total": lv["total"], "range": lv["range"], "f0": lv["f0"], "freq_hz": case["freq_hz"]}


def _calibrated_range_sigma_m() -> float | None:
    """The tracker's typical sigma (435 m) times the calibration's clean-group scale, if a table exists."""
    from tss.l4_retrieval import range_sigma as rs

    try:
        cal = rs.load_calibration()
    except OSError:
        return None
    return 435.0 * float(cal.scale_by_group.get("clean", cal.scale_global))


@register_study(
    "wp6_f0",
    description="WP6 Phase 1b: the error of the onboard starting plasma frequency, its pass-to-pass independence and cost",
    work_packages=["WP6"],
    claims=["C2"],
    status="implemented",
    requirements=["SCI-18"],
)
def run(out_dir: Path, *, config: dict[str, Any], manifest: Any) -> StudyResult:
    from tss.config import repo_root
    from tss.studies import isis1_retrieval as iso
    from tss.studies import wp6_campaign as wc
    from tss.studies import wp6_uncertainty as wu

    opts = {**DEFAULTS, **dict(config.get("wp6_f0", {}) or {})}
    manifest.seeds = {**dict(getattr(manifest, "seeds", {}) or {}), "pair_draw": PAIR_SEED,
                      "wp6_uncertainty_draws": int(wu.DEFAULTS["seed"])}
    folder = Path(opts["input"])
    if not folder.is_absolute():
        folder = repo_root() / folder
    workers = int(opts["workers"] or max(min((os.cpu_count() or 2) - 2, 17), 1))
    lines: list[str] = []
    metrics: dict[str, Any] = {}
    outputs: list[Path] = []

    # (a) -----------------------------------------------------------------------------
    runs = _read_runs(folder)
    tab = error_table(runs)
    by_set = {f"{s}/{c}": error_table([r for r in runs if r["set"] == s and r["clutter"] == c])["all"]
              for s in sorted({r["set"] for r in runs}) for c in sorted({r["clutter"] for r in runs})}
    lines += ["## (a) The error of the onboard start", "",
              f"{len(runs)} runs of `{opts['input']}` with a trace.  Error is `f0` less the true plasma frequency at the "
              "spacecraft; steps are the sweep's frequency step at `f0`.  The tracker's claim is an error within half a step.", "",
              "| Source / method | Runs | Median (kHz) | 5th to 95th (kHz) | Median (steps) | 5th to 95th (steps) | RMS (steps) | "
              "Start above truth | Within half a step | Within step/sqrt(12) |", "|---|---|---|---|---|---|---|---|---|---|"]
    for k, v in {**tab, **{f"set {k}": x for k, x in by_set.items()}}.items():
        if v.get("n", 0):
            lines.append(f"| {k} | {v['n']} | {v['median_hz'] / 1e3:.1f} | {v['p5_hz'] / 1e3:.1f} to {v['p95_hz'] / 1e3:.1f} | "
                         f"{v['median_steps']:.2f} | {v['p5_steps']:.2f} to {v['p95_steps']:.2f} | {v['rms_steps']:.2f} | "
                         f"{100 * v['above_truth']:.0f} % | {100 * v['within_half_step']:.0f} % | {100 * v['within_uniform_sigma']:.0f} % |")
    metrics["error_table"] = {k: v for k, v in tab.items()}
    metrics["error_by_set"] = by_set
    p_err = out_dir / "wp6_f0_errors.csv"
    with p_err.open("w", encoding="utf-8", newline="") as fh:
        wr = csv.writer(fh)
        wr.writerow(["run_id", "set", "clutter", "f0_source", "f0_method", "f0_hz", "fn_sat_true_hz", "step_hz", "error_hz", "error_steps"])
        for r in runs:
            e = float(r["f0_hz"]) - float(r["fn_sat_true_hz"])
            wr.writerow([r["run_id"], r["set"], r["clutter"], r["f0_source"], r["f0_method"], r["f0_hz"],
                         r["fn_sat_true_hz"], r["step_hz"], repr(e), repr(e / float(r["step_hz"]))])
    outputs.append(p_err)

    # (b) -----------------------------------------------------------------------------
    recs = iso.select_records([4, 5, 6, 7, 8, 9])
    t = np.array([r.epoch.timestamp() for r in recs])
    alt = np.array([r.sat_alt_km for r in recs])
    pairs: list[tuple[float, int, int]] = []
    for off, tol in PAIR_OFFSETS_S:
        for i, j in select_pairs(t, alt, offset_s=off, tol_s=tol, n=int(opts["pairs_per_offset"]), seed=PAIR_SEED):
            pairs.append((off, i, j))
    idx = sorted({k for _, i, j in pairs for k in (i, j)})
    wopts = {**wc.DEFAULTS, "isis_sample": 1}
    jobs = [("isis", k, k + wc.ISIS_NOISE_SEED_OFFSET, c) for k in idx for c in opts["pair_clutter"]]
    res: dict[str, dict[str, Any]] = {}
    with ProcessPoolExecutor(max_workers=min(workers, len(jobs)), initializer=wc._init, initargs=(config, wopts)) as ex:
        for r in ex.map(_pair_job, jobs, chunksize=2):
            res[r["run_id"]] = r
    rows_b = []
    for off, i, j in pairs:
        for c in opts["pair_clutter"]:
            a, b = res.get(wc.run_id(("isis", i, i + 1, c))), res.get(wc.run_id(("isis", j, j + 1, c)))
            if not a or not b or a.get("error") or b.get("error") or a["no_trace"] or b["no_trace"]:
                continue
            ea, eb_ = (a["f0_hz"] - a["fn_sat_true_hz"]) / a["step_hz"], (b["f0_hz"] - b["fn_sat_true_hz"]) / b["step_hz"]
            moved = abs(b["fn_sat_true_hz"] - a["fn_sat_true_hz"]) / max(a["step_hz"], 1.0)
            rows_b.append({"offset_s": off, "clutter": c, "i": i, "j": j, "e1_steps": ea, "e2_steps": eb_, "moved_steps": moved,
                           "src1": a["f0_source"], "src2": b["f0_source"]})
    lines += ["", "## (b) Two passes of one ground track", "",
              f"{len(pairs)} pairs of ISIS-1 records on one pass (disjoint, seed {PAIR_SEED}, spacecraft heights within "
              f"{PAIR_DALT_MAX_KM:.0f} km) at each offset, through the chain with clutter {', '.join(opts['pair_clutter'])}.  "
              "`var(e1-e2)/(var(e1)+var(e2))` is 1 for independent errors and 0 for a common one.", "",
              "| Offset | Clutter | Pairs | Correlation | Spearman | var(e1-e2)/(var(e1)+var(e2)) | Median plasma-frequency move (steps) |",
              "|---|---|---|---|---|---|---|"]
    pair_stats: dict[str, Any] = {}
    for off, _ in PAIR_OFFSETS_S:
        for c in [*opts["pair_clutter"], "all"]:
            sel = [r for r in rows_b if r["offset_s"] == off and (c == "all" or r["clutter"] == c)]
            if not sel:
                continue
            s = pair_statistics(np.array([r["e1_steps"] for r in sel]), np.array([r["e2_steps"] for r in sel]),
                                np.array([r["moved_steps"] for r in sel]))
            pair_stats[f"{off:g}|{c}"] = s
            lines.append(f"| {off / 60:.1f} min | {c} | {s['n']} | {s['corr']:.2f} | {s['spearman']:.2f} | "
                         f"{s['var_diff_over_sum']:.2f} | {np.median([r['moved_steps'] for r in sel]):.1f} |")
    lines += ["", "By how far the true plasma frequency at the spacecraft moved between the two records (in steps), both offsets and both clutter states:", "",
              "| Move (steps) | Pairs | Correlation | var(e1-e2)/(var(e1)+var(e2)) |", "|---|---|---|---|"]
    if rows_b:
        allp = pair_statistics(np.array([r["e1_steps"] for r in rows_b]), np.array([r["e2_steps"] for r in rows_b]),
                               np.array([r["moved_steps"] for r in rows_b]))
        pair_stats["all"] = allp
        for r in allp["by_move"]:
            lines.append(f"| {r['bin']} | {r['n']} | {r['corr']:.2f} | {r['var_diff_over_sum']:.2f} |")
    metrics["pairs"] = pair_stats
    p_pairs = out_dir / "wp6_f0_pairs.csv"
    with p_pairs.open("w", encoding="utf-8", newline="") as fh:
        wr = csv.DictWriter(fh, fieldnames=list(rows_b[0]) if rows_b else ["offset_s"])
        wr.writeheader()
        wr.writerows(rows_b)
    outputs.append(p_pairs)

    # (c) and (d) ---------------------------------------------------------------------
    wopts_u = {**wu.DEFAULTS, "draws": int(opts["draws"]), "range_sigma_m": [300.0], "f0_rules": list(wu.RULES),
               "mc_f0_rules": list(wu.RULES), "workers": 1}
    specs = wu._specs(wopts_u, config)
    cal_sigma = _calibrated_range_sigma_m()
    sr_list = [300.0] + ([cal_sigma] if cal_sigma is not None and "calibrated" in opts["range_sigma_m"] else [])
    chapman_specs = [(i, s) for i, s in enumerate(specs) if s["kind"] == "chapman"]
    jobs_c = [("run_case", (i, s, wopts_u)) for i, s in enumerate(specs)]
    jobs_d = [("sigma", i, s, sr, fr, config) for i, s in chapman_specs for sr in sr_list for fr in F0_FRACTIONS]
    with ProcessPoolExecutor(max_workers=min(workers, len(jobs_c) + len(jobs_d))) as ex:
        out_c = list(ex.map(_case_job, jobs_c))
        out_d = list(ex.map(_case_job, jobs_d))
    cases = sorted((o["result"] for o in out_c), key=lambda r: r["index"])
    lines += ["", "## (c) The quadrature against the derivative and the Monte Carlo", "",
              f"The starting-value term of the height sigma at {int(opts['draws'])} draws, by the derivative and by quadrature over "
              "the bounded distribution, against the Monte Carlo of the inversion.  Share of levels within 10 % of the Monte Carlo, "
              "and the median ratio to it.", "",
              "| Case | Rule | Derivative: within 10 % | median ratio | Quadrature: within 10 % | median ratio | Draws used (rejected) |",
              "|---|---|---|---|---|---|---|"]
    agree: dict[str, Any] = {}
    for rc in cases:
        for rule in wu.RULES:
            mc = rc["mc"][f"f0|{rule}"]["sigma_z_m"]
            lin = rc["linear"][f"300|{rule}"]["f0"]
            q = rc["quad"].get(rule)
            if q is None:
                continue
            okl = np.isfinite(mc) & (lin > 0)
            rl, rq = lin[okl] / mc[okl], q[okl] / mc[okl]
            agree[f"{rc['label']}|{rule}"] = {"linear_within_10": float(np.mean(np.abs(rl - 1) <= 0.1)),
                                              "quad_within_10": float(np.mean(np.abs(rq - 1) <= 0.1)),
                                              "linear_ratio": float(np.median(rl)), "quad_ratio": float(np.median(rq))}
            a = agree[f"{rc['label']}|{rule}"]
            lines.append(f"| {rc['label']} | {rule} | {100 * a['linear_within_10']:.0f} % | {a['linear_ratio']:.2f} | "
                         f"{100 * a['quad_within_10']:.0f} % | {a['quad_ratio']:.2f} | "
                         f"{rc['mc'][f'f0|{rule}']['used']} ({rc['mc'][f'f0|{rule}']['rejected']}) |")
    metrics["quadrature_agreement"] = agree
    sig_rows = []
    for o in out_d:
        for k in range(o["total"].size):
            sig_rows.append({"case": o["case"], "range_sigma_m": o["range_sigma_m"], "f0_frac": o["f0_frac"], "level": k,
                             "freq_hz": float(o["freq_hz"][k]), "sigma_total_m": float(o["total"][k]),
                             "sigma_range_m": float(o["range"][k]), "sigma_f0_m": float(o["f0"][k])})
    p_sig = out_dir / "wp6_f0_sigma_z.csv"
    with p_sig.open("w", encoding="utf-8", newline="") as fh:
        wr = csv.DictWriter(fh, fieldnames=list(sig_rows[0]))
        wr.writeheader()
        wr.writerows(sig_rows)
    outputs.append(p_sig)

    lines += ["", "## (d) What an accuracy of the starting frequency costs", "",
              "Sigma of the height of a reflection level, the median over a case's levels, in metres; the starting value a normal "
              "of the stated fraction of `f0` cut off at the first sounding, by quadrature.  Range sigma per sounding: "
              + ", ".join(f"{s:.0f} m" for s in sr_list) + (" (the second is the tracker's typical 435 m times the calibration's clean scale)"
                                                          if len(sr_list) > 1 else "") + ".  "
              "Chapman cases: median over the six, and their range.", "",
              "| Range sigma (m) | f0 accuracy | Median | Lowest case | Highest case | " + " | ".join(
                  f"sigma_w at {dt / 60:.1f} min (m/s), median" for dt in DTS_S) + " |",
              "|---|---|---|---|---|" + "---|" * len(DTS_S)]
    sens: dict[str, Any] = {}
    drift_rows: list[dict[str, Any]] = []
    for sr in sr_list:
        for fr in F0_FRACTIONS:
            per_case = {o["case"]: float(np.median(o["total"])) for o in out_d
                        if o["range_sigma_m"] == sr and o["f0_frac"] == fr}
            vals = np.array(list(per_case.values()))
            med = float(np.median(vals))
            sens[f"{sr:g}|{fr:g}"] = {"median_m": med, "min_m": float(vals.min()), "max_m": float(vals.max()), "per_case": per_case}
            lines.append(f"| {sr:.0f} | {100 * fr:g} % | {med:.0f} | {vals.min():.0f} | {vals.max():.0f} | "
                         + " | ".join(f"{math.sqrt(2.0) * med / dt:.2f}" for dt in DTS_S) + " |")
            for row in drift_error_rows(per_case):
                drift_rows.append({"range_sigma_m": sr, "f0_frac": fr, **row})
    metrics["sensitivity"] = sens
    p_drift = out_dir / "wp6_f0_drift_error.csv"
    with p_drift.open("w", encoding="utf-8", newline="") as fh:
        wr = csv.DictWriter(fh, fieldnames=list(drift_rows[0]))
        wr.writeheader()
        wr.writerows(drift_rows)
    outputs.append(p_drift)
    p_json = out_dir / "wp6_f0.json"
    p_json.write_text(json.dumps({"options": opts, "metrics": metrics}, indent=2, default=str), encoding="utf-8")
    outputs.append(p_json)
    return StudyResult(outputs=outputs, summary="\n".join(lines) + "\n", metrics={
        "n_runs": len(runs), "error_all": tab["all"], "pairs": {k: {"corr": v["corr"], "var_diff_over_sum": v["var_diff_over_sum"],
                                                                      "n": v["n"]} for k, v in pair_stats.items() if "corr" in v}})
