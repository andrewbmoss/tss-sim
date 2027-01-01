"""Layer: studies
WP: WP2, WP6, WP7
Claims: C2
Status: partial
Requirements: SCI-01

How far a measured topside shape improves the F2 peak inferred from a total electron content (TEC).

The second route from a topside sounder to the bottomside (the first is the peak itself, ``topside_bottomside_link``).  A TEC measurement
(GNSS) integrates the whole column, so it fixes NmF2 only through the slab thickness, ``tau = TEC / NmF2``.  A climatological model supplies
``tau`` and inherits its error; a topside sounder measures the topside part of it.

Truth: the perturbed profile of the link study (peak, B0, B1 and F1 scattered about the reference) with one of the three IRI topside options,
so the topside shape differs from the reference's (NeQuick).  TEC is the integral of the truth's density from 80 km to ``top_km`` (2000 km by
default; the plasmasphere above is not in IRI's profile, an error the relative TEC error ``tec_sigma`` stands in for).  Inferred peaks:

* ``tec_model``: ``NmF2 = TEC_measured / tau_reference`` with the reference's whole slab thickness; hmF2 from the reference.
* ``tec_topside``: the bottomside part of ``tau`` from the reference, the topside part of the truth's shape scaled by ``(1 + scale_error)``
  (the measured topside; ``scale_error`` 0 is a perfect shape, 0.15 an assumed 15 % error), hmF2 from the sounder (truth plus ``hmf2_sigma_km``).
* ``tec_topside_hmref``: as ``tec_topside`` with the reference's hmF2, which isolates what the topside shape does for NmF2 alone.

Each inferred peak replaces foF2 and hmF2 of the reference; the result is scored like the updates of the link study (MUF, skip,
registration, pointing).  Outputs: ``tec_rows.csv``, ``tec_peaks.csv`` (the inferred peaks and slab thicknesses), ``summary.md`` and
``topside_bottomside_link_tec.json``.  ``--set topside_bottomside_link_tec.generate=true`` makes the IRI profiles (profiles to 2000 km at 1 km).

What it does not do: the plasmasphere and a real TEC calibration error are one relative number; the sounder's topside shape is the truth's shape
with a scale error, not a retrieval; one hop, ordinary mode (as the link study).
"""

from __future__ import annotations

import json
import math
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from typing import Any

import numpy as np

from tss.studies import StudyResult, register_study
from tss.studies.topside_bottomside_link import (
    DEFAULTS as LINK_DEFAULTS,
)
from tss.studies.topside_bottomside_link import (
    METRICS,
    base_cases,
    read_mat,
    run_matlab,
    score_row,
    score_task,
    stat_block,
    write_cases,
    write_rows,
)

# PHaRLAP's iri2020 returns at most 1000 heights: 2 km steps to 1998 km for the TEC, 1 km to 700 km for the ray tracing
GRID = (80.0, 2.0, 960)
RAY_GRID = (80.0, 1.0, 621)
DEFAULTS: dict[str, Any] = {
    **{k: LINK_DEFAULTS[k] for k in ("sites", "seasons", "lt_hours", "r12s", "sigma_fof2", "sigma_hmf2_km", "sigma_b0", "sigma_b1", "p_no_f1")},
    "n_draws": 4, "seed": 20270101, "top_km": 2000.0, "tec_sigma": [0.0, 0.10], "scale_errors": [0.0, 0.05, 0.10], "scale_sweep": [0.0, 0.05, 0.10, 0.20, 0.30, 0.40, 0.50], "hmf2_sigma_km": 10.0,
    "ranges_km": [2000.0], "f_frac": 0.85, "workers": 8, "generate": False, "bridge_dir": None,
}
SCHEMES = ("tec_model", "tec_topside", "tec_topside_hmref")


def slab(alt: np.ndarray, ne: np.ndarray, hm_km: float, top_km: float) -> dict[str, float]:
    """NmF2, the TEC (m^-2) from 80 km to ``top_km`` and the bottomside and topside slab thicknesses (km) about ``hm_km``."""
    ne = np.nan_to_num(ne, nan=0.0)
    m = alt <= top_km
    a, n = alt[m], ne[m]
    k = int(np.argmax(n))
    nm = float(n[k])
    hm = hm_km if np.isfinite(hm_km) else float(a[k])
    below, above = a <= hm, a >= hm
    return {"nmf2": nm, "tec": float(np.trapezoid(n, a) * 1e3), "tau_bot_km": float(np.trapezoid(n[below], a[below]) / nm) if nm > 0 else float("nan"),
            "tau_top_km": float(np.trapezoid(n[above], a[above]) / nm) if nm > 0 else float("nan")}


def infer_peaks(ref: dict[str, float], truth: dict[str, float], ref_hm: float, truth_hm: float, ref_fo: float, *, tec_rel_error: float,
                scale_error: float, hm_error_km: float) -> dict[str, dict[str, float]]:
    """foF2 (MHz) and hmF2 (km) of the three schemes.  ``ref`` and ``truth`` are :func:`slab` results."""
    tec_meas = truth["tec"] * (1.0 + tec_rel_error)
    tau_ref = ref["tau_bot_km"] + ref["tau_top_km"]
    tau_top_meas = truth["tau_top_km"] * (1.0 + scale_error)

    def fo(nm: float) -> float:
        return ref_fo * math.sqrt(max(nm, 1e9) / ref["nmf2"])

    nm_model = tec_meas / (tau_ref * 1e3)
    nm_top = tec_meas / ((ref["tau_bot_km"] + tau_top_meas) * 1e3)
    return {"tec_model": {"fof2_mhz": fo(nm_model), "hmf2_km": ref_hm},
            "tec_topside": {"fof2_mhz": fo(nm_top), "hmf2_km": truth_hm + hm_error_km},
            "tec_topside_hmref": {"fof2_mhz": fo(nm_top), "hmf2_km": ref_hm}}


def run(out_dir: Path, *, config: dict[str, Any], manifest: Any) -> StudyResult:
    from tss.config import repo_root

    opts = {**DEFAULTS, **dict(config.get("topside_bottomside_link_tec", {}) or {})}
    for k in ("sites", "seasons", "lt_hours", "r12s", "tec_sigma", "scale_errors", "scale_sweep", "ranges_km"):
        if not isinstance(opts[k], list):
            opts[k] = [opts[k]]
    manifest.seeds["draws"] = int(opts["seed"])
    root = repo_root()
    out_dir.mkdir(parents=True, exist_ok=True)
    bridge = Path(opts["bridge_dir"] or root / "data" / "bridge")
    py, mt = bridge / "python", bridge / "matlab"
    py.mkdir(parents=True, exist_ok=True)
    mt.mkdir(parents=True, exist_ok=True)
    generate = str(opts["generate"]).lower() in ("1", "true", "yes")
    t0 = time.time()
    bases = base_cases(opts)
    tag = f"tbl_tec_{int(opts['seed'])}_{len(bases)}_{int(opts['n_draws'])}"
    ranges = [float(x) for x in opts["ranges_km"]]

    # stage A: references (default topside) and the truths, each in its own topside option
    rng = np.random.default_rng(int(opts["seed"]))
    rows: list[list[float]] = []
    meta: dict[int, dict[str, Any]] = {}

    def add(m: dict[str, Any], row: list[float]) -> int:
        i = len(rows) + 1
        row[0] = i
        rows.append(row)
        meta[i] = m
        return i

    _ = {b["base"]: add({"kind": "ref", "base": b["base"]}, score_row(0, b)) for b in bases}
    truth_rows: list[tuple[int, dict[str, Any], dict[str, float]]] = []
    for b in bases:
        for dr in range(int(opts["n_draws"])):
            z = rng.standard_normal(7)
            top = int(rng.integers(0, 3))
            draw = {"fo": z[0], "hm": z[1], "b0": z[2], "b1": z[3], "f1": rng.random() < opts["p_no_f1"], "top": top, "tec_z": float(rng.standard_normal()),
                    "hm_z": float(rng.standard_normal()), "base": b["base"], "draw": dr}
            truth_rows.append((b["base"], draw, {}))
    # the reference values are needed to draw the truth: two passes through MATLAB
    cases_a = py / f"{tag}_a.csv"
    write_cases(cases_a, [r for r in rows])
    mat_a = mt / f"{tag}_a.mat"
    run_matlab(cases_a, mat_a, generate=generate, root=root, grid=GRID)
    ra = read_mat(mat_a)
    if np.any(ra["extra"][:, 5] == 1):
        raise RuntimeError("reference profiles failed in IRI")
    mat_a1 = mt / f"{tag}_a1.mat"
    run_matlab(cases_a, mat_a1, generate=generate, root=root, grid=RAY_GRID)
    ra1 = read_mat(mat_a1)
    ref_extra = {b["base"]: ra["extra"][k] for k, b in enumerate(bases)}

    rows_b: list[list[float]] = []
    meta_b: dict[int, dict[str, Any]] = {}
    nid = [0]

    def add_b(m: dict[str, Any], row: list[float]) -> int:
        nid[0] += 1
        row[0] = nid[0]
        rows_b.append(row)
        meta_b[nid[0]] = m
        return nid[0]

    truth_of: dict[int, dict[str, Any]] = {}
    for base, d, _ in truth_rows:
        b = bases[base]
        nm, hm, b0, b1, fo = (float(x) for x in ref_extra[base][[0, 1, 2, 3, 4]])
        fo_t = float(np.clip(fo * math.exp(opts["sigma_fof2"] * d["fo"]), 1.5, 25.0))
        hm_t = float(np.clip(hm + opts["sigma_hmf2_km"] * d["hm"], 200.0, 560.0))
        b0_t = float(np.clip(b0 * math.exp(opts["sigma_b0"] * d["b0"]), 20.0, 400.0))
        b1_t = float(np.clip(b1 * math.exp(opts["sigma_b1"] * d["b1"]), 0.8, 5.0))
        tid = add_b({"kind": "truth", "base": base, "draw": d["draw"], "topside_option": d["top"], "fof2_truth": fo_t, "hmf2_truth": hm_t}, score_row(0, b, fof2=fo_t, hmf2=hm_t, b0=b0_t, b1=b1_t, top=d["top"], f1=int(d["f1"])))
        truth_of[tid] = {**d, "fo_ref": fo, "hm_ref": hm, "fo_t": fo_t, "hm_t": hm_t}
    cases_b = py / f"{tag}_b.csv"
    write_cases(cases_b, rows_b)
    mat_b = mt / f"{tag}_b.mat"
    run_matlab(cases_b, mat_b, generate=generate, root=root, grid=GRID)
    tb = read_mat(mat_b)
    if np.any(tb["extra"][:, 5] == 1):
        raise RuntimeError("truth profiles failed in IRI")
    alt = tb["alt"]
    ne_truth = {int(i): tb["ne"][k] for k, i in enumerate(tb["id"])}
    ne_ref = {b["base"]: ra["ne"][k] for k, b in enumerate(bases)}
    mat_b1 = mt / f"{tag}_b1.mat"
    run_matlab(cases_b, mat_b1, generate=generate, root=root, grid=RAY_GRID)
    tb1 = read_mat(mat_b1)
    ray_truth = {int(i): tb1["ne"][k] for k, i in enumerate(tb1["id"])}
    ray_ref = {b["base"]: ra1["ne"][k] for k, b in enumerate(bases)}

    # the inferred peaks
    peaks: list[dict[str, Any]] = []
    sweep: list[dict[str, Any]] = []
    upd_rows: list[list[float]] = []
    upd_meta: dict[int, dict[str, Any]] = {}
    uid = 0
    for tid, td in truth_of.items():
        base = td["base"]
        sl_ref = slab(alt, ne_ref[base], td["hm_ref"], opts["top_km"])
        sl_t = slab(alt, ne_truth[tid], td["hm_t"], opts["top_km"])
        for ts in opts["tec_sigma"]:
            for se in opts["scale_sweep"]:
                # peak only (no tracing): the foF2 error against the error of the measured topside scale, for the break-even with the model's own topside
                v = infer_peaks(sl_ref, sl_t, td["hm_ref"], td["hm_t"], td["fo_ref"], tec_rel_error=float(ts) * td["tec_z"], scale_error=float(se),
                                hm_error_km=0.0)["tec_topside"]
                sweep.append({"truth_id": tid, "topside_option": meta_b[tid]["topside_option"], "tec_sigma": float(ts), "scale_error": float(se),
                              "dfof2_pct": 100.0 * (v["fof2_mhz"] / td["fo_t"] - 1.0)})
            for se in opts["scale_errors"]:
                inf = infer_peaks(sl_ref, sl_t, td["hm_ref"], td["hm_t"], td["fo_ref"], tec_rel_error=float(ts) * td["tec_z"], scale_error=float(se),
                                  hm_error_km=(opts["hmf2_sigma_km"] * td["hm_z"] if se > 0 else 0.0))
                for sch, v in inf.items():
                    if sch == "tec_model" and se != opts["scale_errors"][0]:
                        continue  # the model scheme does not use the topside
                    label = f"{sch}|tec{ts:g}|scale{se:g}" if sch != "tec_model" else f"{sch}|tec{ts:g}"
                    peaks.append({"truth_id": tid, "scenario": label, "topside_option": meta_b[tid]["topside_option"], "fof2_truth": td["fo_t"],
                                  "fof2_inferred": v["fof2_mhz"], "dfof2_pct": 100.0 * (v["fof2_mhz"] / td["fo_t"] - 1.0), "dhmf2_km": v["hmf2_km"] - td["hm_t"],
                                  "tau_ref_km": sl_ref["tau_bot_km"] + sl_ref["tau_top_km"], "tau_truth_km": sl_t["tau_bot_km"] + sl_t["tau_top_km"],
                                  "tau_top_ref_km": sl_ref["tau_top_km"], "tau_top_truth_km": sl_t["tau_top_km"], "tau_bot_ref_km": sl_ref["tau_bot_km"],
                                  "tau_bot_truth_km": sl_t["tau_bot_km"]})
                    if sch == "tec_topside_hmref" and se != opts["scale_errors"][0]:
                        continue  # scored at a perfect shape only
                    uid += 1
                    upd_rows.append(score_row(uid, bases[base], fof2=float(np.clip(v["fof2_mhz"], 1.0, 30.0)), hmf2=float(np.clip(v["hmf2_km"], 150.0, 700.0))))
                    upd_meta[uid] = {"truth_id": tid, "scenario": label}
    cases_c = py / f"{tag}_c.csv"
    write_cases(cases_c, upd_rows)
    mat_c = mt / f"{tag}_c.mat"
    run_matlab(cases_c, mat_c, generate=generate, root=root, grid=RAY_GRID)
    uc = read_mat(mat_c)
    ne_upd = {int(i): uc["ne"][k] for k, i in enumerate(uc["id"])}
    t_gen = time.time() - t0

    # scores on the 621-point grid of the link study (the tracer needs nothing above 700 km)
    by_truth: dict[int, list[int]] = {}
    for u, m in upd_meta.items():
        by_truth.setdefault(m["truth_id"], []).append(u)
    tasks = []
    for tid, ups in by_truth.items():
        models = [("reference", ray_ref[truth_of[tid]["base"]])] + [(upd_meta[u]["scenario"], ne_upd[u]) for u in ups]
        tasks.append(({"truth_id": tid}, uc["alt"], ray_truth[tid], models, ranges, opts["f_frac"]))
    with ProcessPoolExecutor(max_workers=max(1, int(opts["workers"]))) as ex:
        scored = [r for part in ex.map(score_task, tasks, chunksize=4) for r in part]
    t_total = time.time() - t0
    cols = ["truth_id", "scenario", "range_km", *METRICS, "miss_el", "miss_delay", "miss_plan"]
    p_rows = out_dir / "tec_rows.csv"
    write_rows(p_rows, scored, cols)
    p_peaks = out_dir / "tec_peaks.csv"
    write_rows(p_peaks, peaks, list(peaks[0]))
    summ = summarise(scored, peaks, ranges)
    summ["scale_sweep"] = sweep_summary(sweep)
    p_sweep = out_dir / "tec_scale_sweep.csv"
    write_rows(p_sweep, sweep, list(sweep[0]))
    p_json = out_dir / "topside_bottomside_link_tec.json"
    p_json.write_text(json.dumps({"options": {k: opts[k] for k in opts if k != "bridge_dir"}, "summary": summ,
                                  "timing_s": {"profiles": t_gen, "total": t_total}}, indent=2, default=str), encoding="utf-8")
    return StudyResult(outputs=[p_rows, p_peaks, p_sweep, p_json], summary=_text(summ), metrics={"n_truths": len(truth_of)})


def summarise(rows: list[dict[str, Any]], peaks: list[dict[str, Any]], ranges: list[float]) -> dict[str, Any]:
    lab = np.array([r["scenario"] for r in rows])
    rg = np.array([r["range_km"] for r in rows], dtype=float)
    col = {k: np.array([r[k] for r in rows], dtype=float) for k in METRICS}
    by: dict[str, Any] = {}
    for s in sorted(set(lab)):
        for d in ranges:
            m = (lab == s) & (rg == d)
            by.setdefault(s, {})[f"{d:g}"] = {k: stat_block(col[k][m]) for k in METRICS}
    pk: dict[str, Any] = {}
    plab = np.array([p["scenario"] for p in peaks])
    for s in sorted(set(plab)):
        m = plab == s
        df = np.array([p["dfof2_pct"] for p in peaks], dtype=float)[m]
        dh = np.array([p["dhmf2_km"] for p in peaks], dtype=float)[m]
        pk[s] = {"dfof2_pct": stat_block(df), "dhmf2_km": stat_block(dh)}
    # where the slab-thickness error comes from: the topside or the bottomside part of the reference's tau
    ref = [p for p in peaks if p["scenario"] == "tec_model|tec0"]
    if ref:
        et = np.array([p["tau_top_ref_km"] - p["tau_top_truth_km"] for p in ref])
        eb = np.array([p["tau_bot_ref_km"] - p["tau_bot_truth_km"] for p in ref])
        tot = et + eb
        tau = {"tau_top_error_km": stat_block(et), "tau_bot_error_km": stat_block(eb), "tau_total_error_km": stat_block(tot),
               "tau_top_truth_mean_km": float(np.mean([p["tau_top_truth_km"] for p in ref])),
               "tau_bot_truth_mean_km": float(np.mean([p["tau_bot_truth_km"] for p in ref])),
               "top_bottom_error_correlation": float(np.corrcoef(et, eb)[0, 1]),
               "by_topside_option": {str(o): stat_block(np.array([p["dfof2_pct"] for p in ref if p["topside_option"] == o])) for o in (0, 1, 2)}}
    else:
        tau = {}
    share: dict[str, Any] = {}
    for s in by:
        if s == "reference":
            continue
        for d in ranges:
            for k in METRICS:
                a, b = by["reference"][f"{d:g}"][k]["rms"], by[s][f"{d:g}"][k]["rms"]
                share.setdefault(s, {}).setdefault(f"{d:g}", {})[k] = float(1.0 - (b / a) ** 2) if a > 0 else float("nan")
    return {"by_scenario": by, "peak_errors": pk, "slab": tau, "removed_share_of_variance": share, "n_truths": len({r["truth_id"] for r in rows})}


def sweep_summary(sweep: list[dict[str, Any]]) -> dict[str, Any]:
    """RMS foF2 error of the TEC and measured-topside scheme against the error of the topside scale, all truths and by whether the truth's topside is the reference's."""
    out: dict[str, Any] = {}
    for ts in sorted({r["tec_sigma"] for r in sweep}):
        for se in sorted({r["scale_error"] for r in sweep}):
            sel = [r for r in sweep if r["tec_sigma"] == ts and r["scale_error"] == se]
            v = np.array([r["dfof2_pct"] for r in sel])
            same = np.array([r["dfof2_pct"] for r in sel if r["topside_option"] == 0])
            diff = np.array([r["dfof2_pct"] for r in sel if r["topside_option"] != 0])
            out.setdefault(f"{ts:g}", {})[f"{se:g}"] = {"all": stat_block(v), "reference_topside": stat_block(same), "other_topside": stat_block(diff)}
    return out


def _text(s: dict[str, Any]) -> str:
    out = ["# topside_bottomside_link_tec", "", "NmF2 inferred from a TEC with and without a measured topside shape (simulated truths).", ""]
    out += ["| scheme | foF2 error rms % | foF2 bias % | hmF2 error rms km |", "|---|---|---|---|"]
    for k, v in s["peak_errors"].items():
        out.append(f"| {k} | {v['dfof2_pct']['rms']:.1f} | {v['dfof2_pct']['bias']:.1f} | {v['dhmf2_km']['rms']:.1f} |")
    if s["slab"]:
        q = s["slab"]
        out += ["", f"Slab thickness error of the reference model (truth {q['tau_top_truth_mean_km']:.0f} km topside, {q['tau_bot_truth_mean_km']:.0f} km bottomside, on average): "
                f"topside part {q['tau_top_error_km']['rms']:.0f} km rms, bottomside part {q['tau_bot_error_km']['rms']:.0f} km, total {q['tau_total_error_km']['rms']:.0f} km; "
                f"the two errors correlate {q['top_bottom_error_correlation']:.2f}."]
    if s.get("scale_sweep"):
        out += ["", "foF2 error (rms %) of the TEC and measured-topside scheme against the error of the measured topside scale (truths with another topside than the reference's in brackets):", "",
                "| TEC error | " + " | ".join(f"scale {k}" for k in next(iter(s["scale_sweep"].values()))) + " |", "|---|" + "---|" * len(next(iter(s["scale_sweep"].values())))]
        for ts, row in s["scale_sweep"].items():
            out.append(f"| {float(ts):.2f} | " + " | ".join(f"{v['all']['rms']:.1f} ({v['other_topside']['rms']:.1f})" for v in row.values()) + " |")
    for d in sorted(next(iter(s["by_scenario"].values()))):
        out += ["", f"RMS error at {d} km:", "", "| scenario | MUF % | skip km | registration (elevation) km | registration (delay) km | pointing km |", "|---|---|---|---|---|---|"]
        for name, v in s["by_scenario"].items():
            q = v[d]
            out.append(f"| {name} | {q['muf_pct']['rms']:.1f} | {q['skip_km']['rms']:.0f} | {q['reg_el_km']['rms']:.0f} | {q['reg_delay_km']['rms']:.0f} | {q['plan_km']['rms']:.0f} |")
    return "\n".join(out)


register_study(
    "topside_bottomside_link_tec",
    description="How far a measured topside shape improves the F2 peak inferred from a TEC, and the skywave error left",
    work_packages=["WP2", "WP6", "WP7"],
    claims=["C2"],
    status="partial",
    requirements=["SCI-01"],
)(run)
