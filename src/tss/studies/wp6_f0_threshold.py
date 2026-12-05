"""Layer: studies
WP: WP6
Claims: C2
Status: implemented
Requirements: SCI-05, SCI-07, SCI-18

The start check of the tracker (``TrackerSettings.f0_check``, on by default since
2026-12-05) refuses a single resonance or a near-range trace start that lies more
than ``f0_check_steps`` (12) frequency steps below the lowest traced ordinary (O)
sample, and replaces a start at or above that sample by the sample less
``f0_offset_steps`` (0.65) of a step.  Both numbers were chosen on the WP6
development sample for pull request 29 by an analysis that was not a registered
study.  This study is that analysis, registered, with the checks it lacked.  It
reads pinned campaign outputs only and runs no chain.

PLAN
----
Question.  What gap, in steps, between the tracker's prior f_N and the lowest
traced O sample separates the good starts from the gross errors; does 12 steps sit
inside that window, on both the model and the measured profiles; and does the 0.65
step offset hold on both sets?

Data.  ``data/reference/wp6_baseline`` (strict, e084036): 860 runs, the six Chapman
profiles x five seeds and 400 ISIS-1 records, clutter on and off, with the P4
reading and no check, so every prior is the tracker's own.  The check that the
range corrections do not move the answer reads ``trk_fix1_campaign`` (the corrected
reading, no check; f8bcf56) for the gaps, and ``trk_both_campaign`` (both fixes,
check at 12) for which runs the check refused and for the scores.

Method.  The gap is ``(f_lo - prior) / step``, with ``f_lo`` the lowest frequency
with a traced O range and ``step`` the sweep's step there (``tracker.step_halfwidths``, as
the tracker computes it).  The check compares against the lower of ``f_lo`` and the
trace floor; the floor is not kept in the campaign outputs, so the gap here is the
one against ``f_lo``, an upper bound on the gap the check sees.  The error is
``(prior - f_N true) / step``.  A start is **good** if its error is within
``good_tol_steps`` (2) of the truth, **gross** if it is more than that below it (the
case an upper bound can catch) and **late** if more than that above it (the case it
cannot).  Only resonances and trace starts below ``f_lo`` are checked by the rule,
and only they are classed.

(a) The window: the largest good gap, the smallest gross gap and the thresholds
    that refuse every gross start and keep every good one; whether the stricter
    tolerance of half a step changes the largest good gap.  Compared with the 9.6,
    17.8 and 19.9 steps quoted in the TV.
(b) Split sample: the window fitted on the Chapman runs and tested on ISIS-1, and
    the reverse.  The threshold chosen on a fitting set is the middle of its
    window when it has gross errors, and its largest good gap plus ``margin_steps``
    (1) when it has none.  Reported: good starts refused and gross starts missed on
    the test set, for the chosen threshold and for 12.
(c) A sweep of the threshold from 8 to 15 steps in half steps: good starts refused,
    gross starts caught, and the SCI-05 and SCI-07 medians by set and clutter with
    the defaults.  The medians are assembled from the existing outputs: every run
    takes its ``trk_both_campaign`` scores (check at 12), except a run refused at 12
    but not at the threshold, which takes its ``trk_fix1_campaign`` scores (the
    unchecked prior, same reading).  A good start refused below 12 has no output, so
    its effect is the range of the median when that one value may be anything.
(d) The offset: over the runs whose start fell back on the lowest O sample
    (``f0_source`` ``lowest_trace``), the distribution of ``(f_lo - f_N true) / step``
    (median, quartiles, 5th to 95th) by set; the same over every run with a trace,
    which says whether the lowest O sample sits as far above the truth on both
    sets; and a sweep of the offset (0 to 1 step) giving the share of fallback starts
    within half a step and their rms error.
(e) The regression ``chapman:high_night:4:off``: its prior, ``f_lo`` and truth in
    steps, what the offset did, its scores without and with the check, and two
    onboard rules tried on every fallback run, report only: a smaller offset, and
    no offset when the lowest O sample is at a near range (below ``near_range_km``),
    where the echo says the plasma frequency is close below it.

What would change the threshold.  If 12 is outside the window of (a), or if either
direction of (b) refuses a good start or misses a gross one at 12, the study says
so and proposes the middle of the pooled window.  The default is not changed by
this study.

RUNNING
-------
``tss study wp6_f0_threshold --out results/wp6_f0_threshold --strict``; options in
the ``wp6_f0_threshold`` block: ``input`` (``data/reference/wp6_baseline``),
``check_input`` (``data/reference/trk_fix1_campaign``), ``scored_input``
(``data/reference/trk_both_campaign``), ``good_tol_steps`` (2), ``margin_steps`` (1),
``sweep_steps`` ([8, 15, 0.5]), ``offsets_steps``, ``near_range_km``.
"""

from __future__ import annotations

import csv
import json
import math
from pathlib import Path
from typing import Any

import numpy as np

from tss.studies import StudyResult, register_study

DEFAULTS: dict[str, Any] = {
    "input": "data/reference/wp6_baseline",
    "check_input": "data/reference/trk_fix1_campaign",
    "scored_input": "data/reference/trk_both_campaign",
    "good_tol_steps": 2.0,
    "margin_steps": 1.0,
    "sweep_steps": [8.0, 15.0, 0.5],
    "offsets_steps": [0.0, 0.25, 0.4, 0.5, 0.65, 0.8, 1.0],
    "near_range_km": [100.0, 150.0, 200.0],
    "current_threshold_steps": 12.0,
    "current_offset_steps": 0.65,
    "regression_run": "chapman:high_night:4:off",
}
CHECKED_METHODS = ("resonance", "trace_start")
"""The priors the rule refuses for being far low; pairs and the trace floor are not checked."""
TV_NUMBERS = {"largest_good_gap": 9.6, "gross_gaps": (17.8, 19.9)}
"""The values the Technical Volume quoted from the analysis for pull request 29."""


# -- reading -----------------------------------------------------------------------


def step_halfwidths(freq_hz: np.ndarray) -> np.ndarray:
    """Half the sweep's step at each frequency, as the tracker computes it."""
    from tss.l3_signal.tracker import step_halfwidths as _tracker_halfwidths

    return _tracker_halfwidths(np.asarray(freq_hz, dtype=float))


def lowest_o_sample(freq_hz: np.ndarray, range_m: np.ndarray) -> tuple[float, float, float]:
    """``(f_lo, step at f_lo, range at f_lo)`` of the lowest traced O sample, or NaNs."""
    f = np.asarray(freq_hz, dtype=float)
    r = np.asarray(range_m, dtype=float)
    ok = np.flatnonzero(np.isfinite(r) & np.isfinite(f))
    if ok.size == 0:
        return float("nan"), float("nan"), float("nan")
    j = int(ok[np.argmin(f[ok])])
    return float(f[j]), float(2.0 * step_halfwidths(f)[j]), float(r[j])


def read_campaign(folder: Path) -> list[dict[str, Any]]:
    """Runs of a ``wp6_campaign`` folder with a trace, each with its lowest O sample, gap and errors."""
    from tss.studies.wp6_campaign import read_gz

    with (folder / "wp6_campaign_runs.csv").open(encoding="utf-8", newline="") as fh:
        runs = [r for r in csv.DictReader(fh) if not r.get("error")]
    freq: dict[str, list[float]] = {}
    rng: dict[str, list[float]] = {}
    for s in read_gz(folder / "wp6_campaign_samples.csv.gz"):
        freq.setdefault(s["run_id"], []).append(float(s["freq_hz"]))
        rng.setdefault(s["run_id"], []).append(float(s["track_range_m"]) if s["track_range_m"] not in ("", "nan") else float("nan"))
    out = []
    for r in runs:
        rid = r["run_id"]
        if rid not in freq:
            continue
        f_lo, step, r_lo = lowest_o_sample(np.array(freq[rid]), np.array(rng[rid]))
        if not math.isfinite(f_lo) or not step > 0:
            continue
        prior = _f(r.get("f0_prior_hz"))
        truth = _f(r.get("fn_sat_true_hz"))
        out.append({
            "run_id": rid, "set": r["set"], "clutter": r["clutter"], "f0_method": r["f0_method"],
            "f0_source": r["f0_source"], "prior_hz": prior, "f0_hz": _f(r.get("f0_hz")), "truth_hz": truth,
            "f_lo_hz": f_lo, "step_hz": step, "r_lo_m": r_lo,
            "gap_steps": (f_lo - prior) / step, "error_steps": (prior - truth) / step,
            "lo_above_truth_steps": (f_lo - truth) / step,
            "sci05": _f(r.get("sci05")), "sci07_m": _f(r.get("sci07_m")),
        })
    return out


def _f(x: Any) -> float:
    try:
        return float(x)
    except (TypeError, ValueError):
        return float("nan")


# -- (a) and (b): the window --------------------------------------------------------


def classify(error_steps: float, tol_steps: float) -> str:
    """``good`` within the tolerance, ``gross`` further below the truth, ``late`` further above."""
    if not math.isfinite(error_steps):
        return "unknown"
    if abs(error_steps) <= tol_steps:
        return "good"
    return "gross" if error_steps < 0.0 else "late"


def checked_runs(runs: list[dict[str, Any]], tol_steps: float) -> list[dict[str, Any]]:
    """The runs the far-low rule applies to (a resonance or trace start below ``f_lo``), classed."""
    out = []
    for r in runs:
        if r["f0_method"] in CHECKED_METHODS and math.isfinite(r["gap_steps"]) and r["gap_steps"] > 0.0:
            out.append({**r, "class": classify(r["error_steps"], tol_steps)})
    return out


def window(rows: list[dict[str, Any]]) -> dict[str, Any]:
    """The largest good gap, the smallest gross gap, and whether they separate."""
    good = [r["gap_steps"] for r in rows if r["class"] == "good"]
    gross = [r["gap_steps"] for r in rows if r["class"] == "gross"]
    lo = max(good) if good else float("nan")
    hi = min(gross) if gross else float("nan")
    return {"n": len(rows), "n_good": len(good), "n_gross": len(gross),
            "n_late": sum(r["class"] == "late" for r in rows),
            "largest_good_gap": lo, "smallest_gross_gap": hi,
            "gross_gaps": sorted(gross), "separates": bool(good and gross and lo < hi)}


def choose_threshold(w: dict[str, Any], margin_steps: float) -> float:
    """The middle of the window if it has gross errors, else the largest good gap plus the margin."""
    lo, hi = w["largest_good_gap"], w["smallest_gross_gap"]
    if math.isfinite(lo) and math.isfinite(hi):
        return 0.5 * (lo + hi)
    if math.isfinite(lo):
        return lo + margin_steps
    return float("nan")


def outcome(rows: list[dict[str, Any]], threshold_steps: float) -> dict[str, int]:
    """Good starts refused and gross starts missed (and caught) at a threshold."""
    good = [r for r in rows if r["class"] == "good"]
    gross = [r for r in rows if r["class"] == "gross"]
    return {"good_refused": sum(r["gap_steps"] > threshold_steps for r in good),
            "gross_caught": sum(r["gap_steps"] > threshold_steps for r in gross),
            "gross_missed": sum(r["gap_steps"] <= threshold_steps for r in gross),
            "n_good": len(good), "n_gross": len(gross)}


# -- (c): the medians ---------------------------------------------------------------


def median_bounds(known: np.ndarray, unknown: int) -> tuple[float, float]:
    """The range of the median of ``known`` values together with ``unknown`` values that may be anything."""
    v = np.asarray(known, dtype=float)
    v = v[np.isfinite(v)]
    if v.size + unknown == 0:
        return float("nan"), float("nan")
    lo = np.concatenate([v, np.full(unknown, -np.inf)])
    hi = np.concatenate([v, np.full(unknown, np.inf)])
    return float(np.median(lo)), float(np.median(hi))


def assembled_scores(base: dict[str, dict[str, Any]], other: dict[str, dict[str, Any]],
                     swap_ids: set[str]) -> dict[str, dict[str, Any]]:
    """Scores by run from ``base``, except the runs in ``swap_ids``, which come from ``other``."""
    return {rid: (other[rid] if rid in swap_ids and rid in other else r) for rid, r in base.items()}


def medians_by_group(scores: dict[str, dict[str, Any]]) -> dict[str, dict[str, float]]:
    out: dict[str, dict[str, float]] = {}
    groups: dict[str, list[dict[str, Any]]] = {}
    for r in scores.values():
        groups.setdefault(f"{r['set']}/{r['clutter']}", []).append(r)
    for g, rs in sorted(groups.items()):
        s5 = np.array([r["sci05"] for r in rs])
        s7 = np.array([r["sci07_m"] for r in rs])
        out[g] = {"n": len(rs), "sci05": float(np.nanmedian(s5)), "sci07_km": float(np.nanmedian(s7)) / 1e3}
    return out


# -- (d) and (e): the offset ---------------------------------------------------------


def offset_table(fallback: list[dict[str, Any]], offsets: list[float]) -> list[dict[str, Any]]:
    """For each offset, the share of fallback starts within half a step of the truth and their rms (steps)."""
    a = np.array([r["lo_above_truth_steps"] for r in fallback])
    rows = []
    for off in offsets:
        e = a - float(off)
        rows.append({"offset_steps": float(off), "n": int(e.size),
                     "within_half_step": float(np.mean(np.abs(e) <= 0.5)) if e.size else float("nan"),
                     "rms_steps": float(np.sqrt(np.mean(e**2))) if e.size else float("nan"),
                     "median_steps": float(np.median(e)) if e.size else float("nan")})
    return rows


def near_range_rule(fallback: list[dict[str, Any]], offset: float, near_m: float) -> dict[str, Any]:
    """No offset where the lowest O sample is nearer than ``near_m``, the offset elsewhere."""
    e = np.array([r["lo_above_truth_steps"] - (0.0 if r["r_lo_m"] < near_m else offset) for r in fallback])
    return {"near_range_km": near_m / 1e3, "n_no_offset": int(sum(r["r_lo_m"] < near_m for r in fallback)),
            "within_half_step": float(np.mean(np.abs(e) <= 0.5)) if e.size else float("nan"),
            "rms_steps": float(np.sqrt(np.mean(e**2))) if e.size else float("nan")}


def _dist(x: np.ndarray) -> dict[str, float]:
    x = x[np.isfinite(x)]
    if x.size == 0:
        return {"n": 0}
    p5, p25, p50, p75, p95 = np.percentile(x, [5, 25, 50, 75, 95])
    return {"n": int(x.size), "median": float(p50), "p25": float(p25), "p75": float(p75), "p5": float(p5), "p95": float(p95)}


# -- the study ------------------------------------------------------------------------


@register_study(
    "wp6_f0_threshold",
    description="WP6: the start check's 12-step threshold and 0.65-step offset, from the pinned campaign outputs",
    work_packages=["WP6", "WP4"],
    claims=["C2"],
    status="implemented",
    requirements=["SCI-05", "SCI-07", "SCI-18"],
)
def run(out_dir: Path, *, config: dict[str, Any], manifest: Any) -> StudyResult:
    from tss.config import repo_root

    opts = {**DEFAULTS, **dict(config.get("wp6_f0_threshold", {}) or {})}

    def folder(key: str) -> Path:
        p = Path(opts[key])
        return p if p.is_absolute() else repo_root() / p

    tol = float(opts["good_tol_steps"])
    t_now = float(opts["current_threshold_steps"])
    base = read_campaign(folder("input"))
    rows = checked_runs(base, tol)
    lines: list[str] = []
    metrics: dict[str, Any] = {"options": {k: v for k, v in opts.items()}}
    outputs: list[Path] = []

    # (a) the window -------------------------------------------------------------------
    w_all = window(rows)
    strict = window(checked_runs(base, 0.5))
    in_window = bool(w_all["separates"] and w_all["largest_good_gap"] < t_now < w_all["smallest_gross_gap"])
    tv_same = (abs(w_all["largest_good_gap"] - TV_NUMBERS["largest_good_gap"]) < 0.05
               and len(w_all["gross_gaps"]) == len(TV_NUMBERS["gross_gaps"])
               and all(abs(a - b) < 0.05 for a, b in zip(w_all["gross_gaps"], TV_NUMBERS["gross_gaps"], strict=True)))
    metrics["window"] = {**w_all, "threshold_in_window": in_window, "same_as_tv": tv_same,
                         "largest_good_gap_half_step_tol": strict["largest_good_gap"]}
    lines += ["## (a) The window", "",
              f"{len(base)} runs of `{opts['input']}` with a trace; {len(rows)} have a single resonance or a trace start below the "
              f"lowest traced O sample, which is what the far-low rule checks.  Good: the prior within {tol:g} steps of the true "
              f"f_N; gross: more than that below it; late: more than that above it (an upper bound cannot catch those).", "",
              "| | Runs | Largest good gap (steps) | Gross gaps (steps) | Late |", "|---|---|---|---|---|",
              f"| all | {w_all['n']} ({w_all['n_good']} good, {w_all['n_gross']} gross) | {w_all['largest_good_gap']:.2f} | "
              f"{', '.join(f'{g:.2f}' for g in w_all['gross_gaps']) or 'none'} | {w_all['n_late']} |", "",
              f"Thresholds from {w_all['largest_good_gap']:.2f} to {w_all['smallest_gross_gap']:.2f} steps refuse every gross start "
              f"and keep every good one.  **{t_now:g} steps is {'inside' if in_window else 'outside'} the window.**  With a tolerance "
              f"of half a step the largest good gap is {strict['largest_good_gap']:.2f}.  The TV quotes "
              f"{TV_NUMBERS['largest_good_gap']} and {' and '.join(str(g) for g in TV_NUMBERS['gross_gaps'])} steps: "
              f"{'the same' if tv_same else 'DIFFERENT'}."]

    # the check that the corrected reading does not move the gaps
    chk = checked_runs(read_campaign(folder("check_input")), tol)
    w_chk = window(chk)
    metrics["window_corrected_reading"] = w_chk
    scored = {r["run_id"]: r for r in read_campaign(folder("scored_input"))}
    fix1 = {r["run_id"]: r for r in read_campaign(folder("check_input"))}
    refused_12 = sorted(rid for rid, r in fix1.items()
                        if r["f0_method"] in CHECKED_METHODS and r["gap_steps"] > 0.0 and rid in scored
                        and abs(scored[rid]["prior_hz"] - r["prior_hz"]) > 1.0)
    gross_ids = sorted(r["run_id"] for r in chk if r["class"] == "gross")
    metrics["refused_at_12_in_scored"] = refused_12
    lines += ["", f"With the corrected reading and no check (`{opts['check_input']}`): largest good gap "
              f"{w_chk['largest_good_gap']:.2f}, gross gaps {', '.join(f'{g:.2f}' for g in w_chk['gross_gaps']) or 'none'}.  "
              f"With the check at {t_now:g} (`{opts['scored_input']}`) the far-low rule replaced "
              f"{', '.join(f'`{r}`' for r in refused_12) or 'no run'}; the gross runs are "
              f"{', '.join(f'`{r}`' for r in gross_ids) or 'none'}."]

    # (b) split sample -------------------------------------------------------------------
    lines += ["", "## (b) Split sample", "",
              f"The threshold chosen on the fitting set is the middle of its window when it has gross starts, and its largest good gap "
              f"plus {float(opts['margin_steps']):g} step when it has none.", "",
              "| Fit on | Test on | Fit window (steps) | Chosen | Test: good refused / gross missed (chosen) | Test: good refused / gross missed (12) |",
              "|---|---|---|---|---|---|"]
    split: dict[str, Any] = {}
    sets = sorted({r["set"] for r in rows})
    for fit in sets:
        for test in sets:
            if fit == test:
                continue
            wf = window([r for r in rows if r["set"] == fit])
            th = choose_threshold(wf, float(opts["margin_steps"]))
            test_rows = [r for r in rows if r["set"] == test]
            oc, o12 = outcome(test_rows, th), outcome(test_rows, t_now)
            split[f"{fit}->{test}"] = {"fit_window": wf, "chosen": th, "test_chosen": oc, "test_12": o12}
            hi = f"{wf['smallest_gross_gap']:.2f}" if math.isfinite(wf["smallest_gross_gap"]) else "none gross"
            lines.append(f"| {fit} | {test} | {wf['largest_good_gap']:.2f} to {hi} | {th:.2f} | "
                         f"{oc['good_refused']} of {oc['n_good']} / {oc['gross_missed']} of {oc['n_gross']} | "
                         f"{o12['good_refused']} of {o12['n_good']} / {o12['gross_missed']} of {o12['n_gross']} |")
    metrics["split_sample"] = split
    fails_12 = any(v["test_12"]["good_refused"] or v["test_12"]["gross_missed"] for v in split.values())
    metrics["split_sample_12_ok"] = not fails_12

    # (c) the sweep --------------------------------------------------------------------
    a0, a1, da = (float(x) for x in opts["sweep_steps"])
    sweep_t = [round(a0 + k * da, 6) for k in range(int(round((a1 - a0) / da)) + 1)]
    lines += ["", "## (c) The threshold from 8 to 15 steps", "",
              f"SCI-05 and SCI-07 medians with the defaults, assembled from the existing outputs: every run takes its "
              f"`{opts['scored_input']}` scores (both fixes, the check at {t_now:g}), except a run the far-low rule refuses at "
              f"{t_now:g} but not at the threshold, which takes its `{opts['check_input']}` scores (the unchecked prior, same reading).  "
              f"A good start refused below {w_all['largest_good_gap']:.2f} steps has no output; the median is then the range one "
              "changed value allows.", "",
              "| Threshold (steps) | Good refused | Gross caught | " + " | ".join(
                  f"{g}: SCI-05 / SCI-07 km" for g in ("chapman/off", "chapman/on", "isis1/off", "isis1/on")) + " |",
              "|---|---|---|---|---|---|---|"]
    sweep_rows = []
    for t in sweep_t:
        oc = outcome(rows, t)
        refused_ids = {r["run_id"] for r in rows if r["gap_steps"] > t}
        no_output = refused_ids - set(refused_12)
        known = assembled_scores(scored, fix1, set(refused_12) - refused_ids)
        med = medians_by_group(known)
        cells = []
        for g in ("chapman/off", "chapman/on", "isis1/off", "isis1/on"):
            m = med.get(g, {})
            changed = sum(1 for rid in no_output if f"{fix1[rid]['set']}/{fix1[rid]['clutter']}" == g) if no_output else 0
            if changed:
                vals = [r for k, r in known.items() if f"{r['set']}/{r['clutter']}" == g and k not in no_output]
                b5 = median_bounds(np.array([r["sci05"] for r in vals]), changed)
                b7 = median_bounds(np.array([r["sci07_m"] for r in vals]), changed)
                cells.append(f"{b5[0]:.4f} to {b5[1]:.4f} / {b7[0] / 1e3:.2f} to {b7[1] / 1e3:.2f}")
                m = {**m, "sci05_range": b5, "sci07_km_range": (b7[0] / 1e3, b7[1] / 1e3)}
            else:
                cells.append(f"{m.get('sci05', float('nan')):.4f} / {m.get('sci07_km', float('nan')):.2f}")
            med[g] = m
        sweep_rows.append({"threshold_steps": t, **oc, "no_output_runs": sorted(no_output), "medians": med})
        lines.append(f"| {t:g} | {oc['good_refused']} | {oc['gross_caught']} of {oc['n_gross']} | " + " | ".join(cells) + " |")
    none_med = medians_by_group(assembled_scores(scored, fix1, set(refused_12)))
    nocheck_med = medians_by_group(fix1)
    lines += ["", f"Without the far-low rule (the runs it refuses at {t_now:g} from `{opts['check_input']}`): " + "; ".join(
        f"{g} {m['sci05']:.4f} / {m['sci07_km']:.2f} km" for g, m in none_med.items()) + ".  "
        f"Without either rule (every run from `{opts['check_input']}`): " + "; ".join(
        f"{g} {m['sci05']:.4f} / {m['sci07_km']:.2f} km" for g, m in nocheck_med.items()) + "."]
    metrics["no_far_low_rule_medians"] = none_med
    metrics["sweep"] = sweep_rows
    metrics["no_check_medians"] = nocheck_med
    p_sweep = out_dir / "wp6_f0_threshold_sweep.csv"
    with p_sweep.open("w", encoding="utf-8", newline="") as fh:
        wr = csv.writer(fh)
        wr.writerow(["threshold_steps", "good_refused", "gross_caught", "gross_missed", "n_good", "n_gross", "group",
                     "sci05_median", "sci07_median_km"])
        for s in sweep_rows:
            for g, m in s["medians"].items():
                wr.writerow([s["threshold_steps"], s["good_refused"], s["gross_caught"], s["gross_missed"], s["n_good"],
                             s["n_gross"], g, repr(m.get("sci05", float("nan"))), repr(m.get("sci07_km", float("nan")))])
    outputs.append(p_sweep)

    # (d) the offset ---------------------------------------------------------------------
    fallback = [r for r in base if r["f0_source"] == "lowest_trace" and math.isfinite(r["lo_above_truth_steps"])]
    d_fb = {s: _dist(np.array([r["lo_above_truth_steps"] for r in fallback if r["set"] == s])) for s in sets}
    d_fb["all"] = _dist(np.array([r["lo_above_truth_steps"] for r in fallback]))
    d_all = {s: _dist(np.array([r["lo_above_truth_steps"] for r in base if r["set"] == s])) for s in sets}
    d_all["all"] = _dist(np.array([r["lo_above_truth_steps"] for r in base]))
    offs = offset_table(fallback, [float(x) for x in opts["offsets_steps"]])
    metrics["offset"] = {"fallback": d_fb, "every_run": d_all, "sweep": offs}
    lines += ["", "## (d) The fallback offset", "",
              "How far the lowest traced O sample lies above the true f_N, in steps: over the runs whose start fell back on it "
              "(`f0_source` `lowest_trace`, where the offset applies) and over every run with a trace.", "",
              "| Runs | Set | n | Median | Quartiles | 5th to 95th |", "|---|---|---|---|---|---|"]
    for label, dd in (("fallback", d_fb), ("every run", d_all)):
        for s, v in dd.items():
            if v.get("n"):
                lines.append(f"| {label} | {s} | {v['n']} | {v['median']:.3f} | {v['p25']:.2f} to {v['p75']:.2f} | "
                             f"{v['p5']:.2f} to {v['p95']:.2f} |")
    lines += ["", "The offset over the fallback runs (error is the start less the truth):", "",
              "| Offset (steps) | Within half a step | RMS (steps) | Median error (steps) |", "|---|---|---|---|"]
    for o in offs:
        lines.append(f"| {o['offset_steps']:g} | {100 * o['within_half_step']:.0f} % | {o['rms_steps']:.2f} | {o['median_steps']:+.2f} |")

    # (e) the regression -----------------------------------------------------------------
    rid = str(opts["regression_run"])
    reg = next((r for r in base if r["run_id"] == rid), None)
    lines += ["", f"## (e) The regression `{rid}`", ""]
    if reg is not None:
        off_now = float(opts["current_offset_steps"])
        r_fix1, r_both = fix1.get(rid), scored.get(rid)
        rules = [near_range_rule(fallback, off_now, 1e3 * float(x)) for x in opts["near_range_km"]]
        reg_info = {"prior_minus_truth_steps": reg["error_steps"], "lo_above_truth_steps": reg["lo_above_truth_steps"],
                    "r_lo_km": reg["r_lo_m"] / 1e3, "error_with_offset_steps": reg["lo_above_truth_steps"] - off_now,
                    "sci07_km_without": r_fix1["sci07_m"] / 1e3 if r_fix1 else float("nan"),
                    "sci07_km_with": r_both["sci07_m"] / 1e3 if r_both else float("nan"),
                    "sci05_without": r_fix1["sci05"] if r_fix1 else float("nan"),
                    "sci05_with": r_both["sci05"] if r_both else float("nan"),
                    "largest_offset_keeping_it_within_half_step": reg["lo_above_truth_steps"] + 0.5,
                    "near_range_rules": rules}
        metrics["regression"] = reg_info
        lines += [f"The prior ({reg['f0_method']}) was {reg['error_steps']:+.2f} steps from the truth and at or above the lowest O "
                  f"sample, so the start fell back on that sample, which lay {reg['lo_above_truth_steps']:+.2f} steps from the truth "
                  f"at a range of {reg['r_lo_m'] / 1e3:.0f} km.  The offset of {off_now:g} took it to "
                  f"{reg_info['error_with_offset_steps']:+.2f} steps.  SCI-05 {reg_info['sci05_without']:.4f} to "
                  f"{reg_info['sci05_with']:.4f}, SCI-07 {reg_info['sci07_km_without']:.2f} to {reg_info['sci07_km_with']:.2f} km "
                  f"(without and with the check).", "",
                  f"An offset of at most {reg_info['largest_offset_keeping_it_within_half_step']:.2f} steps keeps this run within half "
                  "a step; the offset table of (d) gives what a smaller offset costs the other fallback runs.  No offset where the "
                  "lowest O sample is near (report only):", "",
                  "| Near range (km) | Runs with no offset | Within half a step | RMS (steps) |", "|---|---|---|---|"]
        for ru in rules:
            lines.append(f"| {ru['near_range_km']:g} | {ru['n_no_offset']} | {100 * ru['within_half_step']:.0f} % | {ru['rms_steps']:.2f} |")
        lines += ["", f"(The regression run's lowest O sample is at {reg['r_lo_m'] / 1e3:.0f} km.)"]
    else:
        lines.append("The run is not in the input.")

    verdict = in_window and not fails_12
    lines += ["", "## Verdict", "",
              (f"{t_now:g} steps is inside the window and passes the split-sample test both ways: the threshold stands."
               if verdict else
               f"{t_now:g} steps {'is outside the window' if not in_window else 'fails the split-sample test'}; the middle of the "
               f"pooled window is {choose_threshold(w_all, float(opts['margin_steps'])):.2f} steps.  The default is not changed here.")]
    metrics["verdict_threshold_stands"] = verdict

    p_gaps = out_dir / "wp6_f0_threshold_gaps.csv"
    with p_gaps.open("w", encoding="utf-8", newline="") as fh:
        wr = csv.writer(fh)
        wr.writerow(["run_id", "set", "clutter", "f0_method", "f0_source", "prior_hz", "truth_hz", "f_lo_hz", "step_hz", "r_lo_m",
                     "gap_steps", "error_steps", "lo_above_truth_steps", "class"])
        cls = {r["run_id"]: r["class"] for r in rows}
        for r in base:
            wr.writerow([r["run_id"], r["set"], r["clutter"], r["f0_method"], r["f0_source"], repr(r["prior_hz"]),
                         repr(r["truth_hz"]), repr(r["f_lo_hz"]), repr(r["step_hz"]), repr(r["r_lo_m"]), repr(r["gap_steps"]),
                         repr(r["error_steps"]), repr(r["lo_above_truth_steps"]), cls.get(r["run_id"], "")])
    outputs.append(p_gaps)
    p_json = out_dir / "wp6_f0_threshold.json"
    p_json.write_text(json.dumps(metrics, indent=2, default=str), encoding="utf-8")
    outputs.append(p_json)
    return StudyResult(outputs=outputs, summary="\n".join(lines) + "\n", metrics={
        "largest_good_gap": w_all["largest_good_gap"], "gross_gaps": w_all["gross_gaps"],
        "threshold_in_window": in_window, "split_sample_12_ok": not fails_12, "same_as_tv": tv_same,
        "fallback_offset_median": d_fb["all"].get("median"), "verdict_threshold_stands": verdict})
