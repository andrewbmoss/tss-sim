"""Layer: studies
WP: WP6
Claims: C2
Status: implemented
Requirements: SCI-18, SCI-07

WP6 Phase 1b, step 5: how often the retrieved height is within its reported 1 sigma of truth.

The harness cases of ``wp6_campaign`` (six Chapman profiles by five seeds, and the 400-record
ISIS-1 development sample, clutter on and off, 860 runs) are run again with the uncertainty
switch on at its calibrated settings: the tracker's range sigma scaled by the calibration table
with its lag-1 band (``config/uncertainty/range_sigma.yaml``), the bias budget of
``config/uncertainty/bias.yaml``, the starting value propagated by quadrature, the Jacobian
by the frozen-field matrix (a few parts in a thousand from the finite-difference one).

The total sigma of a point is the range term, the starting-value term and every bias term added
in quadrature (``alt_sigma_total_m``).  Four treatments of the starting value are scored from the
same runs, because the calibration cannot set it: ``linear_half_step`` (the derivative, the
tracker's bound as one sigma: the P1a default), ``quad_half_step`` (the same sigma, a normal cut
off at the first sounding, by quadrature), ``quad_uniform`` (the bound as a uniform distribution)
and ``linear_0p5pct`` (0.5 % of f0, what route two's 100 m needs).

For each set and clutter state the table gives the share of points within one and two sigma
(``total``), the share within the random sigma alone (the range and starting-value terms, which
is low where the biases dominate), and the tails: the share beyond three sigma and the share of
the points outside one sigma that lie too high.  Gate G1 (Andrew, 5 December 2026) made SCI-18 a
statement of the coverage with its tails, with no band; the pinned run ``trk_both_coverage``
(2026-12-05) still shows the band column of the proposal, and its z-score histogram gives the
tails (``tails_from_histogram``).  It also compares the mean height error with the signed part of
the bias budget, which says whether the budget predicts the bias it claims to.

RUNNING
-------
``tss study wp6_coverage --out results/wp6_coverage --strict`` (about 20 minutes on 17 workers).
``wp6_coverage.uncertainty`` replaces keys of the uncertainty settings, for example
``{"calibration": "<folder>/range_sigma.yaml", "bias_table": "<folder>/bias.yaml"}`` to score
a run with the tables of another (the tracker fixes of 2026-12-03).
"""

from __future__ import annotations

import csv
import json
import os
import time
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path
from typing import Any

import numpy as np

from tss.l4_retrieval.error_budget import BIAS_TERMS, UNSIGNED_BIAS_TERMS
from tss.studies import StudyResult, register_study

VARIANTS: dict[str, dict[str, Any]] = {
    "linear_half_step": {"f0_method": "linear", "f0_rule": "half_step"},
    "quad_half_step": {"f0_method": "normal_quadrature", "f0_rule": "half_step"},
    "quad_uniform": {"f0_method": "uniform_quadrature"},
    "linear_0p5pct": {"f0_method": "linear", "f0_sigma_frac": 0.005},
}
BASE_VARIANT = "quad_half_step"
"""The treatment the switch itself applies in these runs (``alt_sigma_total_m``)."""
SIGNED_TERMS = tuple(t for t in BIAS_TERMS if t not in UNSIGNED_BIAS_TERMS)
"""The bias terms with a sign; the lamina-law and field-model terms are magnitudes for the quadrature sum."""
Z_BINS = np.arange(-6.0, 6.0 + 1e-9, 0.25)

UNCERTAINTY = {"calibration": "default", "bias": True, "jacobian_method": "frozen", "f0_method": "normal_quadrature",
               "first_lamina": True, "field_model": True}
"""What the pipeline's uncertainty step is given in these runs."""

DEFAULTS: dict[str, Any] = {"workers": None, "uncertainty": None}


# -- the levels hook (runs in the worker) ----------------------------------------------


def extra_levels(res: Any, tiers: dict[str, Any], platform: Any) -> dict[str, np.ndarray]:
    """The bias terms and the starting-value term of each treatment, per retrieved point."""
    from tss.l4_retrieval import error_budget as eb

    prof, ion = res.retrieved, res.ionogram
    n = int(np.asarray(prof.alt_m).size)
    flags = dict(prof.flags or {})
    out: dict[str, np.ndarray] = {}
    levels = flags.get("bias_budget_levels_m") or {}
    for term in BIAS_TERMS:
        out[f"bias_{term}_m"] = np.asarray(levels.get(term, np.full(n, np.nan)), dtype=float)
    if flags.get("no_trace") or "uncertainty" not in flags:
        for name in VARIANTS:
            out[f"sigma_f0__{name}_m"] = np.full(n, np.nan)
        return out
    for name, kw in VARIANTS.items():
        terms = eb.covariance_terms(prof, ion, platform, l4=tiers["l4"], calibration="default",
                                    jacobian_method="frozen", **kw)
        out[f"sigma_f0__{name}_m"] = np.sqrt(np.clip(np.diag(terms["f0"]), 0.0, None))
    return out


# -- recombination and tabulation -------------------------------------------------------


def random_sigma(lv: dict[str, np.ndarray], variant: str) -> np.ndarray:
    """The range and starting-value terms of a treatment in quadrature (no bias)."""
    return np.sqrt(np.asarray(lv["sigma_range_m"], dtype=float) ** 2 + np.asarray(lv[f"sigma_f0__{variant}_m"], dtype=float) ** 2)


def _term(lv: dict[str, np.ndarray], t: str) -> np.ndarray:
    """One bias term by point; zero where a run's levels predate the term (``first_lamina`` before 2026-12-07)."""
    v = lv.get(f"bias_{t}_m")
    return np.zeros_like(np.asarray(lv["height_error_m"], dtype=float)) if v is None else np.asarray(v, dtype=float)


def total_sigma(lv: dict[str, np.ndarray], variant: str) -> np.ndarray:
    """The random sigma and every bias term added in quadrature (the lamina law as its magnitude)."""
    b2 = sum(_term(lv, t) ** 2 for t in BIAS_TERMS)
    return np.sqrt(random_sigma(lv, variant) ** 2 + b2)


def predicted_bias(lv: dict[str, np.ndarray]) -> np.ndarray:
    """The signed terms of the bias budget summed: the shift the budget says the heights carry."""
    return sum(_term(lv, t) for t in SIGNED_TERMS)


def tails_from_histogram(rows: list[dict[str, Any]]) -> dict[str, float]:
    """The coverage and its tails from one cell's z-score histogram (``wp6_coverage_zscores.csv``).

    The bins are a quarter sigma wide with edges on the whole sigmas, and the end bins hold the
    clipped tails, so the shares within one and two sigma and beyond three are exact.
    """
    lo = np.array([float(r["z_lo"]) for r in rows])
    hi = np.array([float(r["z_hi"]) for r in rows])
    k = np.array([float(r["count"]) for r in rows])
    n = float(k.sum())
    if n == 0.0:
        return {"n": 0}
    above1, below1 = k[lo >= 1.0].sum(), k[hi <= -1.0].sum()
    out_1 = above1 + below1
    return {"n": int(n), "within_1": float(k[(lo >= -1.0) & (hi <= 1.0)].sum() / n),
            "within_2": float(k[(lo >= -2.0) & (hi <= 2.0)].sum() / n),
            "beyond_3": float(k[(lo >= 3.0) | (hi <= -3.0)].sum() / n),
            "outside_1_high_share": float(above1 / out_1) if out_1 else float("nan")}


def coverage_of(levels: list[dict[str, np.ndarray]], variant: str) -> dict[str, Any]:
    """Coverage of a set of runs' levels by their total and random sigma, one and two sigma."""
    err, tot, rnd, pred, lam_ = [], [], [], [], []
    for lv in levels:
        e = np.asarray(lv["height_error_m"], dtype=float)
        t, r = total_sigma(lv, variant), random_sigma(lv, variant)
        ok = np.isfinite(e) & np.isfinite(t) & (t > 0.0)
        err.append(e[ok])
        tot.append(t[ok])
        rnd.append(r[ok])
        pred.append(predicted_bias(lv)[ok])
        lam_.append(np.asarray(lv["bias_lamina_law_m"], dtype=float)[ok])
    if not err:
        return {"n": 0}
    e, t, r, p, lam = (np.concatenate(x) for x in (err, tot, rnd, pred, lam_))
    if e.size == 0:
        return {"n": 0}
    within_r = np.abs(e) <= r
    d = np.abs(e - p) <= np.sqrt(r**2 + lam**2)
    z = e / t
    outside = np.abs(z) > 1.0
    return {"n": int(e.size), "within_1": float(np.mean(np.abs(z) <= 1.0)), "within_2": float(np.mean(np.abs(z) <= 2.0)),
            "beyond_3": float(np.mean(np.abs(z) > 3.0)),
            "outside_1_high_share": float(np.mean(z[outside] > 0.0)) if np.any(outside) else float("nan"),
            "within_1_random": float(np.mean(within_r)), "within_1_debiased": float(np.mean(d)),
            "mean_error_m": float(np.mean(e)), "median_error_m": float(np.median(e)), "mean_predicted_bias_m": float(np.mean(p)),
            "rms_error_m": float(np.sqrt(np.mean(e**2))), "median_total_sigma_m": float(np.median(t)),
            "median_random_sigma_m": float(np.median(r)), "z_median_abs": float(np.median(np.abs(e) / t))}


def zscore_histogram(levels: list[dict[str, np.ndarray]], variant: str, *, total: bool) -> np.ndarray:
    z = []
    for lv in levels:
        e = np.asarray(lv["height_error_m"], dtype=float)
        s = total_sigma(lv, variant) if total else random_sigma(lv, variant)
        ok = np.isfinite(e) & np.isfinite(s) & (s > 0.0)
        z.append(e[ok] / s[ok])
    zz = np.clip(np.concatenate(z) if z else np.empty(0), Z_BINS[0], Z_BINS[-1] - 1e-9)
    return np.histogram(zz, bins=Z_BINS)[0]


# -- the study --------------------------------------------------------------------------


@register_study(
    "wp6_coverage",
    description="WP6 Phase 1b: the share of retrieved heights within their reported 1 sigma, for the harness cases",
    work_packages=["WP6"],
    claims=["C2"],
    status="implemented",
    requirements=["SCI-18", "SCI-07"],
)
def run(out_dir: Path, *, config: dict[str, Any], manifest: Any) -> StudyResult:
    from tss.studies import wp6_campaign as wc

    t0 = time.perf_counter()
    copts = {**DEFAULTS, **dict(config.get("wp6_coverage", {}) or {})}
    # ``wp6_coverage.uncertainty`` replaces keys of UNCERTAINTY: a calibration table or bias
    # table of another run (the tracker fixes of 2026-12-03 are scored with their own).
    unc = {**UNCERTAINTY, **dict(copts.get("uncertainty") or {})}
    opts = {**wc.DEFAULTS, **dict(config.get("wp6_campaign", {}) or {}), "uncertainty": unc,
            "levels_hook": "tss.studies.wp6_coverage:extra_levels"}
    manifest.seeds = {**dict(getattr(manifest, "seeds", {}) or {}), "chapman_noise": list(opts["seeds"]),
                      "isis_sample": int(opts["isis_sample_seed"]), "isis_noise_offset": wc.ISIS_NOISE_SEED_OFFSET}
    workers = int(copts["workers"] or max((os.cpu_count() or 2) - 2, 1))
    wc._init(config, opts)
    jobs = wc.job_list(opts, len(wc._S["records"]))
    workers = max(1, min(workers, len(jobs)))
    results: dict[str, dict[str, Any]] = {}
    with ProcessPoolExecutor(max_workers=workers, initializer=wc._init, initargs=(config, opts)) as ex:
        futs = {ex.submit(wc.run_job, j): j for j in jobs}
        for fut in as_completed(futs):
            results[wc.run_id(futs[fut])] = fut.result()
    ordered = [results[wc.run_id(j)] for j in sorted(jobs, key=lambda j: (j[0] != "chapman", str(j[1]).zfill(8), j[2], j[3]))]
    written = wc.write_outputs(out_dir, ordered)     # runs, samples, levels
    written[1].unlink()                              # the samples are the harness's own; not repeated
    outputs = [written[0], written[2]]

    good = [r for r in ordered if r["levels"] is not None and not r["run"].get("error")]
    cells = {f"{s}/{c}": [r["levels"] for r in good if r["run"]["set"] == s and r["run"]["clutter"] == c]
             for s in ("chapman", "isis1") for c in opts["clutter"]}
    cells["all"] = [r["levels"] for r in good]
    table: dict[str, Any] = {}
    lines = [f"{len(ordered)} chain runs ({len(ordered) - len(good)} failed), {(time.perf_counter() - t0) / 60:.1f} min wall on {workers} workers; "
             "uncertainty switch on with the calibration, the bias budget and the starting value by quadrature.", "",
             "Share of retrieved points whose height error at matched density is within one (two) of their reported total sigma "
             "(range, starting value and every bias term in quadrature), for each treatment of the starting value, the share beyond three, and the share of the points "
             "outside one sigma that lie too high (SCI-18 states these, with no band).  `random` is the share within the random sigma alone; `debiased` the share within the random "
             "sigma and the lamina-law magnitude after the signed bias budget is taken off.", ""]
    for variant in VARIANTS:
        lines += [f"### Starting value: `{variant}`", "", "| Set / clutter | Points | Within 1 sigma | Within 2 sigma | Beyond 3 sigma | Too high, of those outside 1 sigma | "
                  "Random only | Debiased | Mean error (m) | Predicted bias (m) | Median total sigma (m) | Median random sigma (m) |",
                  "|---|---|---|---|---|---|---|---|---|---|---|---|"]
        for cell, lvs in cells.items():
            c = coverage_of(lvs, variant)
            table[f"{variant}|{cell}"] = c
            if c["n"]:
                lines.append(f"| {cell} | {c['n']} | {c['within_1']:.2f} | {c['within_2']:.2f} | {c['beyond_3']:.3f} | {c['outside_1_high_share']:.2f} | "
                             f"{c['within_1_random']:.2f} | {c['within_1_debiased']:.2f} | {c['mean_error_m']:.0f} | "
                             f"{c['mean_predicted_bias_m']:.0f} | {c['median_total_sigma_m']:.0f} | {c['median_random_sigma_m']:.0f} |")
        lines.append("")
    # the by-group view of the ISIS-1 runs, for the base treatment
    lines += [f"### ISIS-1 by scaling quality index and plasma frequency at the spacecraft (`{BASE_VARIANT}`, clutter on and off together)", "",
              "| Group | Points | Within 1 sigma | Random only |", "|---|---|---|---|"]
    isis = [r for r in good if r["run"]["set"] == "isis1"]
    for q in sorted({r["run"]["quality_index"] for r in isis}):
        c = coverage_of([r["levels"] for r in isis if r["run"]["quality_index"] == q], BASE_VARIANT)
        table[f"{BASE_VARIANT}|isis_quality_{q}"] = c
        if c["n"]:
            lines.append(f"| quality {q} | {c['n']} | {c['within_1']:.2f} | {c['within_1_random']:.2f} |")
    for band in ("0-1.5 MHz", "1.5-2.5 MHz", "2.5-4 MHz", ">= 4 MHz"):
        c = coverage_of([r["levels"] for r in isis if r["run"].get("fn_band") == band], BASE_VARIANT)
        table[f"{BASE_VARIANT}|isis_fn_{band}"] = c
        if c["n"]:
            lines.append(f"| f_N {band} | {c['n']} | {c['within_1']:.2f} | {c['within_1_random']:.2f} |")

    hist_rows = []
    for cell in ("chapman/off", "chapman/on", "isis1/off", "isis1/on"):
        if not cells.get(cell):
            continue
        for kind, tot in (("total", True), ("random", False)):
            h = zscore_histogram(cells[cell], BASE_VARIANT, total=tot)
            hist_rows += [{"cell": cell, "sigma": kind, "z_lo": float(lo), "z_hi": float(hi), "count": int(c)}
                          for lo, hi, c in zip(Z_BINS[:-1], Z_BINS[1:], h, strict=True)]
    p_hist = out_dir / "wp6_coverage_zscores.csv"
    with p_hist.open("w", encoding="utf-8", newline="") as fh:
        wr = csv.DictWriter(fh, fieldnames=["cell", "sigma", "z_lo", "z_hi", "count"])
        wr.writeheader()
        wr.writerows(hist_rows)
    outputs.append(p_hist)
    p_json = out_dir / "wp6_coverage.json"
    p_json.write_text(json.dumps({"options": {k: v for k, v in opts.items() if k != "uncertainty"}, "uncertainty": opts["uncertainty"],
                                  "variants": VARIANTS, "table": table}, indent=2, default=str), encoding="utf-8")
    outputs.append(p_json)
    metrics = {k: {kk: vv for kk, vv in v.items() if kk in ("n", "within_1", "within_2", "within_1_random", "mean_error_m", "mean_predicted_bias_m")}
               for k, v in table.items() if k.endswith(("chapman/off", "chapman/on", "isis1/off", "isis1/on"))}
    return StudyResult(outputs=outputs, summary="\n".join(lines) + "\n", metrics=metrics)
