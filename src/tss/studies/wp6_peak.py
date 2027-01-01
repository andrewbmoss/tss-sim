"""Layer: studies
WP: WP6
Claims: C2
Status: implemented
Requirements: SCI-01, SCI-02, SCI-05, SCI-07

WP6 Phase 2: coverage to the peak.  How well NmF2, hmF2 and the topside scale height are
estimated from the retrieved profile and the tracker's cusp fit (:mod:`tss.l4_retrieval.peak`), and
whether the sigma they carry is honest.

CASES
-----
The harness cases of ``wp6_campaign``, run through the whole chain with the uncertainty switch on
at the installed calibration (``wp6_coverage.UNCERTAINTY``) and the peak switch on: the six
``wp4_campaign`` Chapman profiles by five noise seeds (``chapman``), and the 400-record ISIS-1
development sample of WP4 Phase 6 (``isis_sample_seed`` 20261105).  Clutter is on by default, which is
the plan's exit case; ``clutter: ["on", "off"]`` runs both.  The tracker keeps its defaults (the
fixes of 2 and 5 December): L3 is not touched.

EXIT CRITERION (``WP6_plan.md``, P2)
------------------------------------
On the six Chapman profiles with clutter on, the median hmF2 error is at most 20 km (SCI-07's
threshold) and the median NmF2 error at most 15 per cent (SCI-05's); mid-latitude night
(``mid_night_min``) is reported separately.  The targets are the thresholds of those requirements,
borrowed; SCI-01 itself has no threshold and none is added.

WHAT IS KEPT
------------
``wp6_peak_runs.csv``
    One row per run: the truth's peak, the estimate and its sigma terms, the foF2 of the cusp fit
    and of the ground echo against the truth's, the gap, and the L5 peak metrics.
``wp6_peak_inputs.json.gz``
    The inputs of the peak step of every run (the lowest 24 points of the retrieved profile with
    their covariance, the frequency grid, the cusp and ground reports, the truth's peak), so that the
    settings can be changed and the estimate redone with no chain run (:func:`reestimate`).
``wp6_peak.json``
    The tables of the summary as numbers, the options, and the sensitivity to the settings.

TRUTH ON ISIS-1
---------------
The truth of an ISIS-1 run is the measured topside with an alpha-Chapman cap below its lowest scaled
height whose peak is IRI's (``wp4_dispersion.MeasuredTopside``): its hmF2 is IRI's, or 30 km under the lowest
scaled height where that is lower, and its NmF2 is the larger of IRI's and 1.15 times the lowest scaled
density.  The archive (``isis1_ne.asc``, 38,953 records, header and profile points) carries no
scaled peak.  Every ISIS-1 number here is an error against IRI's peak, and is stated so.

RUNNING
-------
``tss study wp6_peak --out results/wp6_peak --strict``.  ``wp6_peak.peak`` holds the settings of
:data:`tss.l4_retrieval.peak.DEFAULTS` (the pipeline's ``peak`` block); ``wp6_peak.workers``; the
case options are those of ``wp6_campaign``.
"""

from __future__ import annotations

import csv
import gzip
import json
import math
import os
import time
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path
from typing import Any

import numpy as np

from tss.studies import StudyResult, register_study

N_KEEP = 24
"""Points of the retrieved profile kept for re-estimation (the peak step reads the lowest ``n_fit``)."""
EXIT_HMF2_M = 20.0e3
EXIT_NMF2_FRAC = 0.15
"""The plan's exit targets: SCI-07's threshold and SCI-05's (borrowed, not new thresholds)."""
SENSITIVITY: dict[str, list[dict[str, Any]]] = {
    "n_fit": [{"n_fit": n} for n in (6, 8, 12, 16, 24)],
    "model": [{"model": "chapman"}, {"model": "parabolic"}],
    "fo_source": [{"fo_source": "cusp"}, {"fo_source": "ground"}],
    "spread_weight": [{"spread_weight": w} for w in (0.0, 0.1, 0.25, 1.0)],
    "spread_n_fit": [{"spread_n_fit": n} for n in (4, 6, 8)],
}

DEFAULTS: dict[str, Any] = {"workers": None, "peak": {}, "uncertainty": None, "clutter": ["on"]}


def _uncertainty() -> dict[str, Any]:
    from tss.studies import wp6_coverage as cov

    return dict(cov.UNCERTAINTY)


# -- per run (in the worker) ---------------------------------------------------------------------


def _truth_peak(truth: Any) -> tuple[float, float]:
    alt = np.asarray(truth.alt_m, dtype=float)
    ne = np.asarray(truth.ne, dtype=float)
    k = int(np.nanargmax(ne))
    return float(alt[k]), float(ne[k])


def peak_row(res: Any) -> dict[str, Any]:
    """The columns of one run's peak estimate: the truth, the estimate, its sigma terms, foF2 and the L5 metrics."""
    from tss.constants import plasma_frequency
    from tss.l5_assessment.scoring import peak_metrics

    prof, truth, ion = res.retrieved, res.truth, res.ionogram
    pk = dict((prof.flags or {}).get("peak") or {})
    pf = dict(pk.get("flags") or {})
    hm_t, nm_t = _truth_peak(truth)
    pm = peak_metrics(prof, truth)
    cusp = dict(((ion.flags or {}).get("tracker") or {}).get("cusp") or {})
    ex = dict(getattr(truth, "extra", None) or {})

    def g(d: dict[str, Any], k: str) -> float:
        v = d.get(k)
        try:
            x = float(v)
        except (TypeError, ValueError):
            return float("nan")
        return x

    pfl = dict((prof.flags or {}).get("peak_flag") or {})
    return {
        "peak_unreliable": bool(pfl.get("unreliable", True)), "peak_flag_score": g(pfl, "score"),
        "peak_status": str(pf.get("status", "absent")), "peak_source": str(pk.get("source", "")), "peak_fallback": str(pf.get("fallback")),
        "nmf2_true": nm_t, "hmf2_true_m": hm_t, "fo_true_hz": float(plasma_frequency(nm_t)),
        "scale_height_true_m": g(ex, "plasma_scale_height_km") * 1.0e3,
        "nmf2_est": g(pk, "nmf2"), "nmf2_sigma": g(pk, "nmf2_sigma"), "hmf2_est_m": g(pk, "hmf2_m"), "hmf2_sigma_m": g(pk, "hmf2_sigma_m"),
        "scale_height_m": g(pk, "scale_height_m"), "scale_height_sigma_m": g(pk, "scale_height_sigma_m"),
        "fo_cusp_hz": g(pf, "fo_cusp_hz"), "fo_ground_hz": g(pf, "fo_ground_hz"), "fo_used_hz": g(pf, "fo_used_hz"),
        "fo_sigma_hz": g(pf, "fo_sigma_hz"), "cusp_rms_m": g(pf, "cusp_rms_m"), "cusp_n_dropped": g(cusp, "n_dropped"),
        "fo_disagree": bool(pf.get("fo_disagree", False)),
        "fit_sigma_hmf2_m": g(pf, "fit_sigma_hmf2_m"), "nm_sigma_hmf2_m": g(pf, "nm_sigma_hmf2_m"),
        "model_spread_hmf2_m": g(pf, "model_spread_hmf2_m"), "hmf2_other_model_m": g(pf, "hmf2_other_model_m"),
        "chi2_per_dof": g(pf, "chi2_per_dof"), "fit_at_bound": bool(pf.get("fit_at_bound", False)),
        "lowest_retrieved_alt_m": g(pf, "lowest_retrieved_alt_m"), "gap_m": g(pf, "gap_m"),
        "gap_scale_heights": g(pf, "gap_scale_heights"), "large_gap": bool(pf.get("large_gap", False)),
        "reaches_peak": bool(pf.get("reaches_peak", False)),
        **{k: (float("nan") if v is None else v) for k, v in pm.items()},
    }


def peak_inputs(res: Any, run_id: str) -> dict[str, Any]:
    """What the peak step of a run was given, kept so that it can be redone with other settings."""
    prof, ion, truth = res.retrieved, res.ionogram, res.truth
    alt = np.asarray(prof.alt_m, dtype=float)
    ne = np.asarray(prof.ne, dtype=float)
    ok = np.flatnonzero(np.isfinite(alt) & np.isfinite(ne) & (ne > 0.0))
    idx = ok[np.argsort(alt[ok])][:N_KEEP]
    n = alt.size

    def sub(v: Any) -> Any:
        if v is None:
            return None
        a = np.asarray(v, dtype=float)
        return a[idx].tolist() if a.shape == (n,) else None

    cov = None
    if prof.alt_cov_m2 is not None and np.asarray(prof.alt_cov_m2).shape == (n, n):
        cov = np.asarray(prof.alt_cov_m2, dtype=float)[np.ix_(idx, idx)].tolist()
    tr = dict((ion.flags or {}).get("tracker") or {})
    hm_t, nm_t = _truth_peak(truth)
    return {
        "run_id": run_id, "alt_m": alt[idx].tolist(), "ne": ne[idx].tolist(), "alt_sigma_m": sub(prof.alt_sigma_m),
        "alt_cov_m2": cov, "alt_sigma_total_m": sub((prof.flags or {}).get("alt_sigma_total_m")),
        "sigma_f0_m": sub((((prof.flags or {}).get("uncertainty") or {}).get("sigma_terms_m") or {}).get("f0")),
        "freq_hz": np.asarray(ion.freq_hz, dtype=float).tolist(), "cusp": tr.get("cusp"),
        "fo_from_ground_hz": (tr.get("ground") or {}).get("fo_from_ground_hz"),
        "truth": {"hmf2_m": hm_t, "nmf2": nm_t},
    }


def reestimate(inp: dict[str, Any], **settings: Any) -> dict[str, Any]:
    """The peak estimate of a stored run with other settings (``model``, ``fo_source``, ``n_fit`` ...), as a dict."""
    from tss.interfaces import DensityProfile, Ionogram
    from tss.l4_retrieval.peak import complete_to_peak

    flags: dict[str, Any] = {"magnetoionic": True}
    if inp.get("alt_sigma_total_m") is not None:
        flags["alt_sigma_total_m"] = list(inp["alt_sigma_total_m"])
    if inp.get("sigma_f0_m") is not None:
        flags["uncertainty"] = {"sigma_terms_m": {"f0": list(inp["sigma_f0_m"])}}
    prof = DensityProfile(
        alt_m=np.asarray(inp["alt_m"], dtype=float), ne=np.asarray(inp["ne"], dtype=float),
        alt_sigma_m=None if inp.get("alt_sigma_m") is None else np.asarray(inp["alt_sigma_m"], dtype=float),
        alt_cov_m2=None if inp.get("alt_cov_m2") is None else np.asarray(inp["alt_cov_m2"], dtype=float), flags=flags)
    f = np.asarray(inp["freq_hz"], dtype=float)
    ion = Ionogram(freq_hz=f, virtual_range_m=np.full((f.size, 2), np.nan), snr_db=np.full((f.size, 2), np.nan),
                   modes=("O", "X"),
                   flags={"tracker": {"cusp": inp.get("cusp"), "ground": {"fo_from_ground_hz": inp.get("fo_from_ground_hz")}}})
    _, est = complete_to_peak(prof, ion, **settings)
    return est.as_dict()


# -- tables ---------------------------------------------------------------------------------------


def _med(v: Any) -> float:
    a = np.asarray([x for x in v if x is not None and math.isfinite(float(x))], dtype=float)
    return float(np.median(a)) if a.size else float("nan")


def _q(v: Any, q: float) -> float:
    a = np.asarray([x for x in v if x is not None and math.isfinite(float(x))], dtype=float)
    return float(np.quantile(a, q)) if a.size else float("nan")


def _f(x: float, d: int = 1, scale: float = 1.0) -> str:
    return "n/a" if x is None or not math.isfinite(x) else f"{x * scale:.{d}f}"


def cell_stats(rows: list[dict[str, Any]]) -> dict[str, Any]:
    """The errors of a set of runs: medians of the absolute errors, the signed medians, the z-score coverage and the gap."""
    ok = [r for r in rows if r.get("peak_status") == "estimated"]
    hm = [r["hmf2_error_m"] for r in ok]
    nm = [r["nmf2_error_fractional"] for r in ok]
    zh = [r["hmf2_zscore"] for r in ok if r.get("hmf2_zscore") is not None and math.isfinite(r["hmf2_zscore"])]
    zn = [r["nmf2_zscore"] for r in ok if r.get("nmf2_zscore") is not None and math.isfinite(r["nmf2_zscore"])]

    def share(z: list[float], k: float) -> float:
        return float(np.mean(np.abs(np.asarray(z)) <= k)) if z else float("nan")

    return {
        "n": len(rows), "n_estimated": len(ok),
        "hmf2_abs_median_m": _med([abs(x) for x in hm if math.isfinite(x)]), "hmf2_abs_q90_m": _q([abs(x) for x in hm if math.isfinite(x)], 0.9),
        "hmf2_abs_max_m": float(max([abs(x) for x in hm if math.isfinite(x)], default=float("nan"))),
        "hmf2_signed_median_m": _med(hm), "nmf2_abs_median": _med([abs(x) for x in nm if math.isfinite(x)]),
        "nmf2_abs_max": float(max([abs(x) for x in nm if math.isfinite(x)], default=float("nan"))), "nmf2_signed_median": _med(nm),
        "hmf2_within_1sigma": share(zh, 1.0), "hmf2_within_2sigma": share(zh, 2.0),
        "nmf2_within_1sigma": share(zn, 1.0), "nmf2_within_2sigma": share(zn, 2.0),
        "hmf2_sigma_median_m": _med([r["hmf2_sigma_m"] for r in ok]), "nmf2_sigma_median": _med([r["nmf2_sigma"] / r["nmf2_est"] for r in ok]),
        "coverage_gap_median_m": _med([r["coverage_gap_m"] for r in rows]), "coverage_gap_max_m": float(max(
            [r["coverage_gap_m"] for r in rows if r.get("coverage_gap_m") is not None and math.isfinite(r["coverage_gap_m"])], default=float("nan"))),
        "gap_scale_heights_median": _med([r["gap_scale_heights"] for r in ok]),
        "scale_height_error_median": _med([r["peak_scale_height_error_fractional"] for r in ok]),
        "cusp_source_share": float(np.mean([r["peak_source"] == "cusp" for r in ok])) if ok else float("nan"),
        "disagree_share": float(np.mean([bool(r["fo_disagree"]) for r in ok])) if ok else float("nan"),
        "large_gap_share": float(np.mean([bool(r["large_gap"]) for r in ok])) if ok else float("nan"),
    }


def stats_table(title: str, cells: dict[str, list[dict[str, Any]]]) -> list[str]:
    lines = [f"### {title}", "", "| Cell | Runs | Estimated | hmF2 error, median abs (km) | q90 (km) | hmF2, signed median (km) | NmF2 error, median abs (%) | "
             "NmF2, signed median (%) | hmF2 within 1 (2) sigma | NmF2 within 1 (2) sigma | median hmF2 sigma (km) | gap, median (km) | gap, scale heights | "
             "ground source share |", "|---|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for name, rows in cells.items():
        if not rows:
            continue
        c = cell_stats(rows)
        lines.append(
            f"| {name} | {c['n']} | {c['n_estimated']} | {_f(c['hmf2_abs_median_m'], 1, 1e-3)} | {_f(c['hmf2_abs_q90_m'], 1, 1e-3)} | "
            f"{_f(c['hmf2_signed_median_m'], 1, 1e-3)} | {_f(c['nmf2_abs_median'], 1, 100)} | {_f(c['nmf2_signed_median'], 1, 100)} | "
            f"{_f(c['hmf2_within_1sigma'], 2)} ({_f(c['hmf2_within_2sigma'], 2)}) | {_f(c['nmf2_within_1sigma'], 2)} ({_f(c['nmf2_within_2sigma'], 2)}) | "
            f"{_f(c['hmf2_sigma_median_m'], 1, 1e-3)} | {_f(c['coverage_gap_median_m'], 1, 1e-3)} | {_f(c['gap_scale_heights_median'], 2)} | "
            f"{_f(1.0 - c['cusp_source_share'], 2)} |")
    lines.append("")
    return lines


def exit_verdict(rows: list[dict[str, Any]]) -> dict[str, Any]:
    """The plan's exit criterion on a set of Chapman runs (clutter on): the two medians against 20 km and 15 per cent."""
    c = cell_stats(rows)
    return {**c, "hmf2_met": bool(c["hmf2_abs_median_m"] <= EXIT_HMF2_M), "nmf2_met": bool(c["nmf2_abs_median"] <= EXIT_NMF2_FRAC)}


def fo_table(rows: list[dict[str, Any]]) -> list[str]:
    """How good the two foF2 sources are, against the truth's, by cusp rms: where a quality floor would go."""
    ok = [r for r in rows if math.isfinite(r.get("fo_cusp_hz", float("nan"))) and r.get("fo_true_hz")]
    lines = ["### foF2: the cusp fit and the ground echo against the truth", "",
             "| Cusp rms band (km) | Runs | cusp error, median abs (%) | q90 (%) | ground error, median abs (%) | q90 (%) | runs with a ground foF2 |",
             "|---|---|---|---|---|---|---|"]
    edges = [0.0, 0.5e3, 1.0e3, 2.0e3, 4.0e3, 1.0e9]
    for lo, hi in zip(edges[:-1], edges[1:], strict=True):
        sel = [r for r in ok if lo <= r["cusp_rms_m"] < hi]
        if not sel:
            continue
        ce = [abs(r["fo_cusp_hz"] / r["fo_true_hz"] - 1.0) for r in sel]
        ge = [abs(r["fo_ground_hz"] / r["fo_true_hz"] - 1.0) for r in sel if math.isfinite(r["fo_ground_hz"])]
        label = f"{lo / 1e3:g} to {hi / 1e3:g}" if hi < 1e8 else f">= {lo / 1e3:g}"
        lines.append(f"| {label} | {len(sel)} | {_f(_med(ce), 2, 100)} | {_f(_q(ce, 0.9), 2, 100)} | {_f(_med(ge), 2, 100)} | {_f(_q(ge, 0.9), 2, 100)} | {len(ge)} |")
    lines.append("")
    return lines


# -- the study --------------------------------------------------------------------------------------


def sensitivity(inputs: dict[str, dict[str, Any]], rows: dict[str, dict[str, Any]], run_ids: list[str],
                base: dict[str, Any]) -> dict[str, Any]:
    """The medians of the errors when one setting is changed, from the stored inputs (no chain run)."""
    out: dict[str, Any] = {}
    for group, variants in SENSITIVITY.items():
        for v in variants:
            hm, nm, zh, sg = [], [], [], []
            for rid in run_ids:
                inp = inputs.get(rid)
                if inp is None:
                    continue
                est = reestimate(inp, **{**base, **v})
                if (est.get("flags") or {}).get("status") != "estimated":
                    continue
                t = inp["truth"]
                hm.append(abs(est["hmf2_m"] - t["hmf2_m"]))
                nm.append(abs(est["nmf2"] / t["nmf2"] - 1.0))
                zh.append(abs(est["hmf2_m"] - t["hmf2_m"]) / est["hmf2_sigma_m"])
                sg.append(est["hmf2_sigma_m"])
            out[f"{group}={list(v.values())[0]}"] = {
                "n": len(hm), "hmf2_abs_median_m": _med(hm), "nmf2_abs_median": _med(nm),
                "hmf2_within_1sigma": float(np.mean(np.asarray(zh) <= 1.0)) if zh else float("nan"),
                "hmf2_within_2sigma": float(np.mean(np.asarray(zh) <= 2.0)) if zh else float("nan"),
                "hmf2_sigma_median_m": _med(sg)}
    return out


@register_study(
    "wp6_peak",
    description="WP6 Phase 2: NmF2, hmF2 and the topside scale height from the retrieved profile and the cusp fit, against truth",
    work_packages=["WP6"],
    claims=["C2"],
    status="implemented",
    requirements=["SCI-01", "SCI-02", "SCI-05", "SCI-07"],
)
def run(out_dir: Path, *, config: dict[str, Any], manifest: Any) -> StudyResult:
    from tss.studies import wp6_campaign as wc

    t0 = time.perf_counter()
    popts = {**DEFAULTS, **dict(config.get("wp6_peak", {}) or {})}
    unc = {**_uncertainty(), **dict(popts.get("uncertainty") or {})}
    peak_block = {"enabled": True, **dict(popts.get("peak") or {})}
    opts = {**wc.DEFAULTS, **dict(config.get("wp6_campaign", {}) or {}), "uncertainty": unc, "peak": peak_block,
            "clutter": list(popts["clutter"])}
    manifest.seeds = {**dict(getattr(manifest, "seeds", {}) or {}), "chapman_noise": list(opts["seeds"]),
                      "isis_sample": int(opts["isis_sample_seed"]), "isis_noise_offset": wc.ISIS_NOISE_SEED_OFFSET}
    workers = int(popts["workers"] or max((os.cpu_count() or 2) - 2, 1))
    wc._init(config, opts)
    jobs = wc.job_list(opts, len(wc._S["records"]))
    workers = max(1, min(workers, len(jobs)))
    results: dict[str, dict[str, Any]] = {}
    with ProcessPoolExecutor(max_workers=workers, initializer=wc._init, initargs=(config, opts)) as ex:
        futs = {ex.submit(wc.run_job, j): j for j in jobs}
        for fut in as_completed(futs):
            results[wc.run_id(futs[fut])] = fut.result()
    ordered = [results[wc.run_id(j)] for j in sorted(jobs, key=lambda j: (j[0] != "chapman", str(j[1]).zfill(8), j[2], j[3]))]
    good = [r for r in ordered if r["levels"] is not None and not r["run"].get("error")]
    rows = [r["run"] for r in ordered]
    for r in rows:        # IRI's own peak, which the ISIS-1 truth cap follows (or is pinned under the lowest scaled height)
        if r.get("set") == "isis1" and r.get("index", -1) >= 0:
            ex_ = dict(getattr(wc._S["records"][int(r["index"])], "extra", {}) or {})
            r["iri_hmf2_km"] = float(ex_.get("hmf2_iri_km", float("nan")))
            r["iri_fof2_mhz"] = float(ex_.get("fof2_iri_mhz", float("nan")))
    inputs = {r["run"]["run_id"]: r["peak_inputs"] for r in good if r.get("peak_inputs")}

    cols = sorted({k for r in rows for k in r}, key=lambda k: (k != "run_id", k))
    p_runs = out_dir / "wp6_peak_runs.csv"
    with p_runs.open("w", encoding="utf-8", newline="") as fh:
        wr = csv.DictWriter(fh, fieldnames=cols)
        wr.writeheader()
        wr.writerows(rows)
    p_in = out_dir / "wp6_peak_inputs.json.gz"
    with open(p_in, "wb") as raw, gzip.GzipFile(filename="", mode="wb", fileobj=raw, mtime=0) as gz:
        gz.write(json.dumps(inputs, separators=(",", ":")).encode("utf-8"))

    ok = [r for r in rows if not r.get("error")]
    chap = {c: [r for r in ok if r.get("set") == "chapman" and r["clutter"] == c] for c in opts["clutter"]}
    lines = [f"{len(rows)} chain runs ({len(rows) - len(ok)} failed), {(time.perf_counter() - t0) / 60:.1f} min wall on {workers} workers; "
             "uncertainty switch on at the installed calibration, peak switch on.  Errors are estimate less truth; `abs` is the median of the "
             "absolute errors.", ""]
    table: dict[str, Any] = {}
    exit_lines: list[str] = []
    for c, rs in chap.items():
        if not rs:
            continue
        v = exit_verdict(rs)
        table[f"exit/chapman/{c}"] = v
        exit_lines.append(
            f"* Chapman, clutter {c}, {len(rs)} runs: hmF2 median {v['hmf2_abs_median_m'] / 1e3:.1f} km "
            f"({'met' if v['hmf2_met'] else 'NOT met'}, target {EXIT_HMF2_M / 1e3:.0f} km); NmF2 median {v['nmf2_abs_median'] * 100:.1f} % "
            f"({'met' if v['nmf2_met'] else 'NOT met'}, target {EXIT_NMF2_FRAC * 100:.0f} %).")
    lines += ["### The exit criterion", "", *exit_lines, ""]
    prof_names = sorted({r["case"] for r in ok if r.get("set") == "chapman"})
    for c in opts["clutter"]:
        cells = {f"{p}, clutter {c}": [r for r in ok if r.get("set") == "chapman" and r["case"] == p and r["clutter"] == c] for p in prof_names}
        cells[f"all six, clutter {c}"] = chap[c]
        cells[f"all but mid_night_min, clutter {c}"] = [r for r in chap[c] if r["case"] != "mid_night_min"]
        lines += stats_table(f"Chapman profiles, clutter {c}", cells)
        for k, rs in cells.items():
            table[f"chapman/{k}"] = cell_stats(rs)
    isis = [r for r in ok if r.get("set") == "isis1"]
    if isis:
        cells_i: dict[str, list[dict[str, Any]]] = {}
        for c in opts["clutter"]:
            sel = [r for r in isis if r["clutter"] == c]
            cells_i[f"ISIS-1, clutter {c}"] = sel
            for b in ("0-1.5 MHz", "1.5-2.5 MHz", "2.5-4 MHz", ">= 4 MHz"):
                cells_i[f"ISIS-1, f_N {b}, clutter {c}"] = [r for r in sel if r.get("fn_band") == b]
            for st in sorted({str(r.get("stratum")) for r in sel}):
                cells_i[f"ISIS-1, {st}, clutter {c}"] = [r for r in sel if str(r.get("stratum")) == st]
        lines += stats_table("ISIS-1 development sample (truth peak: IRI's, in the Chapman cap)", cells_i)
        for k, rs in cells_i.items():
            table[f"isis1/{k}"] = cell_stats(rs)
        pinned = [r for r in isis if r.get("hmf2_true_m") is not None and r.get("iri_hmf2_km") is not None
                  and math.isfinite(r["iri_hmf2_km"]) and abs(r["hmf2_true_m"] - r["iri_hmf2_km"] * 1e3) > 500.0]
        lines += [f"The truth cap's hmF2 is pinned 30 km under the lowest scaled height, not IRI's, in {len(pinned)} of {len(isis)} ISIS-1 runs; "
                  "the hmF2 errors against IRI's own value would differ by that.", ""]
    lines += fo_table([r for r in ok if r.get("set") == "chapman"])
    base = {k: v for k, v in dict(popts.get("peak") or {}).items() if k != "enabled"}
    sens: dict[str, Any] = {}
    for label, sel in (("chapman_on", [r["run_id"] for r in chap.get("on", [])]), ("isis1_on", [r["run_id"] for r in isis if r["clutter"] == "on"])):
        if sel:
            sens[label] = sensitivity(inputs, {r["run_id"]: r for r in ok}, sel, base)
    if sens:
        lines += ["### Sensitivity to the settings (from the stored inputs, no chain run)", "",
                  "| Set | Setting | Runs | hmF2 error, median abs (km) | NmF2 error, median abs (%) | hmF2 within 1 (2) sigma | median hmF2 sigma (km) |",
                  "|---|---|---|---|---|---|---|"]
        for label, d in sens.items():
            for k, v in d.items():
                lines.append(f"| {label} | {k} | {v['n']} | {_f(v['hmf2_abs_median_m'], 1, 1e-3)} | {_f(v['nmf2_abs_median'], 1, 100)} | "
                             f"{_f(v['hmf2_within_1sigma'], 2)} ({_f(v['hmf2_within_2sigma'], 2)}) | {_f(v['hmf2_sigma_median_m'], 1, 1e-3)} |")
        lines.append("")
    p_json = out_dir / "wp6_peak.json"
    p_json.write_text(json.dumps({"options": {k: v for k, v in opts.items() if k not in ("uncertainty",)}, "uncertainty": unc,
                                  "table": table, "sensitivity": sens}, indent=2, default=str), encoding="utf-8")
    metrics = {k: {kk: vv for kk, vv in v.items() if kk in ("n", "hmf2_abs_median_m", "nmf2_abs_median", "hmf2_within_1sigma", "nmf2_within_1sigma")}
               for k, v in table.items() if k.startswith("exit/")}
    return StudyResult(outputs=[p_runs, p_in, p_json], summary="\n".join(lines) + "\n", metrics=metrics)
