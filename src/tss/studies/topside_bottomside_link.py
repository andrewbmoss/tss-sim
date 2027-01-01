"""Layer: studies
WP: WP2, WP6, WP7
Claims: C2
Status: partial
Requirements: SCI-01

How much of the oblique-HF error of a reference ionosphere (over-the-horizon radar, HF geolocation) a topside F2-peak retrieval can remove.

The question
------------
Skywave HF turns at or below the F2 peak, so a topside sounder never samples the ray's bottomside path.  The two are joined by
the peak (foF2, hmF2), which the topside sounding reaches and the bottomside shares.  This study measures that link in the model
chain and says how much it cannot reach.  Nothing in the study is tuned, no default or pin changes, and the retrieval
accuracies are inputs that it sweeps, not results it carries from a simulation.

The three profiles of a case
----------------------------
Every case is one site, season, local time and solar level (``sites`` x ``seasons`` x ``lt_hours`` x ``r12s``).  IRI-2020 through
PHaRLAP (``matlab/tss/tss_link_profiles.m``, per-profile overrides) gives:

``reference``
    the IRI profile as it is: the model alone.
``truth``
    the reference with a different peak (foF2 and hmF2 drawn about IRI's by ``sigma_fof2``, ``sigma_hmf2_km``) **and a different
    bottomside** (B0 and B1 drawn about IRI's, F1 removed on a share of draws).  The truth's bottomside is not IRI's, so a peak
    update cannot reproduce it.  That is what keeps the test from assuming the link it is meant to measure.
``update``
    the reference with only foF2 and hmF2 set, to the truth's values plus an error drawn at each (``dfof2_pct`` x ``dhmf2_km``)
    pair.  Zero and zero is the oracle: a perfect peak, the best a topside retrieval can do.  The update keeps the reference's
    B0, B1 and F1, because a topside sounding does not measure them.

The observables (ordinary wave, one hop, no field, stratified: :mod:`tss.l1_propagation.oblique_ground`)
----------------------------------------------------------------------------------------------------------
For each ground range D in ``ranges_km``: the operating frequency is ``f_frac`` of the truth's MUF(D), and the truth's low ray at
that frequency lands at D with elevation beta_t and group path P_t.  A model profile (reference or update) is then scored on

``muf_pct``      the MUF of D, percent against the truth's;
``reg_el_km``    ground range the model assigns to the measured (f, beta_t), minus D: coordinate registration with a measured
                 elevation;
``reg_delay_km`` ground range the model assigns to the measured group path P_t at f: registration from delay alone;
``plan_km``      where the truth's ray lands, minus D, when the radar steers by the model: the pointing error;
``skip_km``      the model's skip distance at f minus the truth's.

A model that has no ray at the measured (f, beta_t) or no ray of the measured group path is a *miss*; the share is reported.

The peak against the rest
-------------------------
Two things are reported that do not depend on the draw widths.  (1) The *response table*: for each base case the reference is
perturbed one parameter at a time (foF2 +5 %, hmF2 +20 km, B0 +25 %, B1 +30 %, the two other IRI topside options, F1 removed)
and the observables are differenced; the topside options change nothing below the peak, which is why the topside enters only
through the peak.  (2) The *oracle residual*: the error left after the truth's own peak is put in, which is the part of the
reference's error that no topside measurement can fix.  The ratio of the two RMS errors is the share of the error that is
peak-borne.  The ``dfof2_pct`` and ``dhmf2_km`` sweep then says how much of that share survives a given retrieval accuracy.

What this does not show
-----------------------
It does not show that the retrieval reaches these accuracies on real data: SCI-01 is not verified on ISIS data, and the real-data
hmF2 error is far larger than the simulated one (RESUME, WP6 close-out).  The draw widths of the truth are assumptions
(day-to-day scatter about a monthly median), not measurements.  A single profile stands for the whole path.  For the check with
real radar profiles, see ``topside_bottomside_link_isr``.

``tss study topside_bottomside_link --out results/topside_bottomside_link --set topside_bottomside_link.generate=true``.
"""

from __future__ import annotations

import csv
import datetime as dt
import json
import math
import subprocess
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from typing import Any

import numpy as np

from tss.studies import StudyInputMissing, StudyResult, register_study

SITES: dict[str, tuple[float, float]] = {
    "low_lat_25N": (25.0, -100.0), "mid_lat_40N": (40.0, -100.0), "high_lat_55N": (55.0, -100.0),
    "europe_45N": (45.0, 15.0), "equator_10N": (10.0, 105.0), "south_30S": (-30.0, 135.0),
}
SEASONS = {"equinox_mar": (2021, 3, 20), "solstice_jun": (2021, 6, 21), "equinox_sep": (2021, 9, 22), "solstice_dec": (2021, 12, 21)}
DEFAULTS: dict[str, Any] = {
    "sites": list(SITES), "seasons": list(SEASONS), "lt_hours": [2.0, 8.0, 14.0, 20.0], "r12s": [20.0, 100.0],
    "n_draws": 8, "seed": 20261231, "sigma_fof2": 0.10, "sigma_hmf2_km": 20.0, "sigma_b0": 0.25, "sigma_b1": 0.15,
    "p_no_f1": 0.3, "dfof2_pct": [0.0, 3.0, 10.0, 20.0], "dhmf2_km": [0.0, 15.0, 40.0], "ranges_km": [1000.0, 2000.0, 3000.0],
    "f_frac": 0.85, "workers": 8, "generate": False, "bridge_dir": None, "from_rows": None,
}
SENS = ("fof2_p5pct", "hmf2_p20km", "b0_p25pct", "b1_p30pct", "topside_iri2001", "topside_iri2001c", "f1_none")
METRICS = ("muf_pct", "reg_el_km", "reg_delay_km", "plan_km", "skip_km")
ALT_START, ALT_STEP, ALT_N = 80.0, 1.0, 621
CASE_HEADER = ("id,year,month,day,hour_utc,minute_utc,lat_deg,lon_deg,r12,fof2_mhz,hmf2_km,b0_km,b1,"
               "b0b1_model,topside_model,f1_model")


# ----------------------------------------------------------------------------- cases
def base_cases(opts: dict[str, Any]) -> list[dict[str, Any]]:
    out = []
    for site in opts["sites"]:
        lat, lon = SITES[site]
        for season in opts["seasons"]:
            y, mo, d = SEASONS[season]
            for lt in opts["lt_hours"]:
                for r12 in opts["r12s"]:
                    t = dt.datetime(y, mo, d) + dt.timedelta(hours=float(lt) - lon / 15.0)
                    out.append({"base": len(out), "site": site, "season": season, "lt_h": float(lt), "r12": float(r12),
                                "lat": lat, "lon": lon, "when": t})
    return out


def score_row(i: int, b: dict[str, Any], *, fof2=np.nan, hmf2=np.nan, b0=np.nan, b1=np.nan, bm=0, top=0, f1=0) -> list[float]:
    w = b["when"]
    return [i, w.year, w.month, w.day, w.hour, w.minute, b["lat"], b["lon"], b["r12"], fof2, hmf2, b0, b1, bm, top, f1]


def write_cases(path: Path, rows: list[list[float]]) -> None:
    arr = np.array(rows, dtype=float)
    np.savetxt(path, arr, delimiter=",", header=CASE_HEADER, comments="", fmt="%.10g")


def run_matlab(cases: Path, out_mat: Path, *, generate: bool, root: Path, grid: tuple[float, float, int] | None = None) -> None:
    h0, dh, nh = grid or (ALT_START, ALT_STEP, ALT_N)
    if out_mat.is_file() and out_mat.stat().st_mtime >= cases.stat().st_mtime:
        return
    if not generate:
        raise StudyInputMissing(
            f"{out_mat} is not on this machine.  Make it with MATLAB and PHaRLAP:\n    matlab -batch \"addpath('matlab/tss'); "
            f"tss_link_profiles('{cases}', '{out_mat}', {h0:g}, {dh:g}, {nh})\"\n"
            "or run again with --set topside_bottomside_link.generate=true.")
    from tss.data.local_models import matlab_executable

    exe = matlab_executable()
    if exe is None:
        raise RuntimeError("no MATLAB found: put 'matlab' on PATH or set TSS_MATLAB")
    q = lambda p: str(Path(p).resolve()).replace("'", "''")  # noqa: E731
    cmd = (f"addpath('{q(root / 'matlab' / 'tss')}'); tss_link_profiles('{q(cases)}', '{q(out_mat)}', "
           f"{h0:g}, {dh:g}, {nh});")
    proc = subprocess.run([exe, "-batch", cmd], capture_output=True, text=True, cwd=str(root), check=False)
    if proc.returncode != 0:
        raise RuntimeError(f"MATLAB exited {proc.returncode} running tss_link_profiles.\n{proc.stdout}\n{proc.stderr}")


def read_mat(path: Path) -> dict[str, np.ndarray]:
    from scipy.io import loadmat

    d = loadmat(str(path))
    return {"id": d["id"].ravel().astype(int), "ne": np.asarray(d["ne_m3"], dtype=float), "alt": d["alt_km"].ravel(),
            "extra": np.asarray(d["extra"], dtype=float)}


# ----------------------------------------------------------------------------- observables
def make_profile(alt: np.ndarray, ne: np.ndarray):
    from tss.l1_propagation.oblique_ground import GroundProfile

    return GroundProfile(alt, np.nan_to_num(ne, nan=0.0))


def shape_metrics(alt: np.ndarray, ne: np.ndarray, *, lo_km: float = 0.0, hi_km: float = 1e9) -> dict[str, float]:
    """Peak and half-density thicknesses of one profile: hmF2, NmF2, the height below the peak at which the density is half of
    NmF2 (``bot_half_km``, the bottomside half-thickness) and above it (``top_half_km``, the topside one).

    A crossing outside [lo_km, hi_km], the range the data cover, or outside the table, is NaN.
    """
    ne = np.nan_to_num(np.asarray(ne, dtype=float), nan=0.0)
    k = int(np.argmax(ne))
    hm, nm = float(alt[k]), float(ne[k])
    out = {"hmf2_km": hm, "nmf2": nm, "fof2_mhz": math.sqrt(80.6 * nm) / 1e6, "bot_half_km": float("nan"), "top_half_km": float("nan")}
    half = 0.5 * nm
    below = np.flatnonzero(ne[:k] <= half)
    if below.size:
        j = int(below[-1])
        h = float(alt[j] + (alt[j + 1] - alt[j]) * (half - ne[j]) / max(ne[j + 1] - ne[j], 1e-30))
        if lo_km <= h:
            out["bot_half_km"] = hm - h
    above = np.flatnonzero(ne[k:] <= half)
    if above.size:
        j = k + int(above[0])
        h = float(alt[j - 1] + (alt[j] - alt[j - 1]) * (ne[j - 1] - half) / max(ne[j - 1] - ne[j], 1e-30))
        if h <= hi_km:
            out["top_half_km"] = h - hm
    return out


def correlation(x: np.ndarray, y: np.ndarray) -> dict[str, float]:
    """Pearson and Spearman correlation of two samples over the pairs where both are finite (n below 5 gives NaN)."""
    from scipy import stats

    m = np.isfinite(x) & np.isfinite(y)
    if m.sum() < 5:
        return {"n": int(m.sum()), "pearson": float("nan"), "spearman": float("nan"), "p_spearman": float("nan")}
    sp = stats.spearmanr(x[m], y[m])
    return {"n": int(m.sum()), "pearson": float(np.corrcoef(x[m], y[m])[0, 1]), "spearman": float(sp.statistic), "p_spearman": float(sp.pvalue)}


PAIRS = (("bot_half_km", "top_half_km"), ("hmf2_km", "top_half_km"), ("hmf2_km", "bot_half_km"), ("fof2_mhz", "top_half_km"),
         ("fof2_mhz", "bot_half_km"), ("fof2_mhz", "hmf2_km"))


def truth_operating_points(truth, ranges: list[float], f_frac: float) -> list[dict[str, float] | None]:
    from tss.l1_propagation.oblique_ground import low_ray_for, muf_mhz

    muf = muf_mhz(truth, ranges)
    ops: list[dict[str, float] | None] = []
    for d, m in zip(ranges, muf, strict=True):
        if not np.isfinite(m) or m < 3.0:
            ops.append(None)
            continue
        f = f_frac * float(m)
        ray = low_ray_for(truth, f, d)
        if ray is None:
            ops.append(None)
            continue
        ops.append({"range_km": d, "muf_mhz": float(m), "f_mhz": f, "elev_deg": ray["elev_deg"], "group_km": ray["group_km"]})
    return ops


def model_scores(truth, model, ops: list[dict[str, float] | None]) -> list[dict[str, float]]:
    """The five observables of ``model`` against ``truth`` at each operating point (NaN where the model has no such ray)."""
    from tss.l1_propagation.oblique_ground import (
        F_REGION_MIN_KM,
        low_ray_for,
        muf_mhz,
        skip_curve_km,
        trace,
    )

    ranges = [o["range_km"] if o else np.nan for o in ops]
    live = [i for i, o in enumerate(ops) if o]
    res = [{k: float("nan") for k in METRICS} | {"miss_el": float("nan"), "miss_delay": float("nan"), "miss_plan": float("nan")}
           for _ in ops]
    if not live:
        return res
    mm = muf_mhz(model, [ranges[i] for i in live])
    sk_m = skip_curve_km(model, [ops[i]["f_mhz"] for i in live])
    sk_t = skip_curve_km(truth, [ops[i]["f_mhz"] for i in live])
    for j, i in enumerate(live):
        o = ops[i]
        r = res[i]
        r["muf_pct"] = 100.0 * (float(mm[j]) / o["muf_mhz"] - 1.0) if np.isfinite(mm[j]) else float("nan")
        if np.isfinite(sk_m[j]) and np.isfinite(sk_t[j]):
            r["skip_km"] = float(sk_m[j] - sk_t[j])
        t = trace(model, o["f_mhz"], o["elev_deg"])
        okm = bool(t["reflects"]) and float(t["h_turn_km"]) >= F_REGION_MIN_KM
        r["miss_el"] = 0.0 if okm else 1.0
        if okm:
            r["reg_el_km"] = float(t["ground_km"]) - o["range_km"]
        b = low_ray_for(model, o["f_mhz"], o["group_km"], by="group")
        r["miss_delay"] = 0.0 if b else 1.0
        if b:
            r["reg_delay_km"] = b["ground_km"] - o["range_km"]
        c = low_ray_for(model, o["f_mhz"], o["range_km"])
        if c is None:
            r["miss_plan"] = 1.0
        else:
            tt = trace(truth, o["f_mhz"], c["elev_deg"])
            okt = bool(tt["reflects"]) and float(tt["h_turn_km"]) >= F_REGION_MIN_KM
            r["miss_plan"] = 0.0 if okt else 1.0
            if okt:
                r["plan_km"] = float(tt["ground_km"]) - o["range_km"]
    return res


def score_task(args: tuple) -> list[dict[str, Any]]:
    """One truth and the model profiles to score against it: [(label, ne_row)]."""
    meta, alt, ne_truth, models, ranges, f_frac = args
    truth = make_profile(alt, ne_truth)
    ops = truth_operating_points(truth, ranges, f_frac)
    rows: list[dict[str, Any]] = []
    for label, ne in models:
        sc = model_scores(truth, make_profile(alt, ne), ops)
        for o, s, d in zip(ops, sc, ranges, strict=True):
            if o is None:
                continue
            rows.append({**meta, "scenario": label, "range_km": d, "f_mhz": o["f_mhz"], "muf_truth_mhz": o["muf_mhz"], **s})
    return rows


# ----------------------------------------------------------------------------- study
def scenario_name(df: float, dh: float) -> str:
    return f"upd_f{df:g}_h{dh:g}"


def run(out_dir: Path, *, config: dict[str, Any], manifest: Any) -> StudyResult:
    from tss.config import repo_root

    opts = {**DEFAULTS, **dict(config.get("topside_bottomside_link", {}) or {})}
    for k in ("sites", "seasons", "lt_hours", "r12s", "dfof2_pct", "dhmf2_km", "ranges_km"):
        if not isinstance(opts[k], list):
            opts[k] = [opts[k]]
    manifest.seeds["draws"] = int(opts["seed"])
    root = repo_root()
    out_dir.mkdir(parents=True, exist_ok=True)
    if opts["from_rows"]:
        return _resummarise(out_dir, Path(opts["from_rows"]), opts)
    bridge = Path(opts["bridge_dir"] or root / "data" / "bridge")
    py, mt = bridge / "python", bridge / "matlab"
    py.mkdir(parents=True, exist_ok=True)
    mt.mkdir(parents=True, exist_ok=True)
    generate = str(opts["generate"]).lower() in ("1", "true", "yes")
    tag = f"tbl_{int(opts['seed'])}_{len(base_cases(opts))}_{int(opts['n_draws'])}"
    t0 = time.time()

    # stage A: the references
    bases = base_cases(opts)
    ref_cases = py / f"{tag}_refs.csv"
    write_cases(ref_cases, [score_row(b["base"], b) for b in bases])
    ref_mat = mt / f"{tag}_refs.mat"
    run_matlab(ref_cases, ref_mat, generate=generate, root=root)
    refs = read_mat(ref_mat)
    if np.any(refs["extra"][:, 5] == 1):
        raise RuntimeError(f"{int((refs['extra'][:, 5] == 1).sum())} reference profiles failed in IRI")
    shape = [shape_metrics(refs["alt"], refs["ne"][k]) for k in range(len(bases))]
    iri_shape = {"n_profiles": len(shape), "pairs": {f"{a} vs {b}": correlation(np.array([r[a] for r in shape]), np.array([r[b] for r in shape]))
                                                     for a, b in PAIRS}}
    rng = np.random.default_rng(int(opts["seed"]))

    # stage B: truths, updates and the one-at-a-time perturbations
    rows_b: list[list[float]] = []
    meta: dict[int, dict[str, Any]] = {}
    nid = [0]

    def add(m: dict[str, Any], row: list[float]) -> int:
        nid[0] += 1
        row[0] = nid[0]
        rows_b.append(row)
        meta[nid[0]] = m
        return nid[0]

    combos = [(df, dh) for df in opts["dfof2_pct"] for dh in opts["dhmf2_km"]]
    for b in bases:
        fo, hm, b0, b1 = (float(refs["extra"][b["base"], 4]), float(refs["extra"][b["base"], 1]),
                          float(refs["extra"][b["base"], 2]), float(refs["extra"][b["base"], 3]))
        sens = {"fof2_p5pct": dict(fof2=fo * 1.05), "hmf2_p20km": dict(hmf2=hm + 20.0), "b0_p25pct": dict(b0=b0 * 1.25, b1=b1),
                "b1_p30pct": dict(b0=b0, b1=b1 * 1.3), "topside_iri2001": dict(top=1), "topside_iri2001c": dict(top=2),
                "f1_none": dict(f1=1)}
        for name, kw in sens.items():
            add({"kind": "sens", "base": b["base"], "name": name}, score_row(0, b, **kw))
        for dr in range(int(opts["n_draws"])):
            z = rng.standard_normal(7)
            fo_t = float(np.clip(fo * math.exp(opts["sigma_fof2"] * z[0]), 1.5, 25.0))
            hm_t = float(np.clip(hm + opts["sigma_hmf2_km"] * z[1], 200.0, 560.0))
            b0_t = float(np.clip(b0 * math.exp(opts["sigma_b0"] * z[2]), 20.0, 400.0))
            b1_t = float(np.clip(b1 * math.exp(opts["sigma_b1"] * z[3]), 0.8, 5.0))
            f1_t = 1 if rng.random() < opts["p_no_f1"] else 0
            tid = add({"kind": "truth", "base": b["base"], "draw": dr, "fof2_truth": fo_t, "hmf2_truth": hm_t, "b0_truth": b0_t,
                       "b1_truth": b1_t, "no_f1": f1_t, "fof2_ref": fo, "hmf2_ref": hm, "b0_ref": b0, "b1_ref": b1},
                      score_row(0, b, fof2=fo_t, hmf2=hm_t, b0=b0_t, b1=b1_t, f1=f1_t))
            for df, dh in combos:
                add({"kind": "update", "base": b["base"], "draw": dr, "truth_id": tid, "scenario": scenario_name(df, dh)},
                    score_row(0, b, fof2=float(np.clip(fo_t * (1.0 + df / 100.0 * z[4]), 1.0, 30.0)),
                         hmf2=float(np.clip(hm_t + dh * z[5], 150.0, 700.0))))
    cases_b = py / f"{tag}_cases.csv"
    write_cases(cases_b, rows_b)
    mat_b = mt / f"{tag}_cases.mat"
    run_matlab(cases_b, mat_b, generate=generate, root=root)
    prof = read_mat(mat_b)
    if np.any(prof["extra"][:, 5] == 1):
        raise RuntimeError(f"{int((prof['extra'][:, 5] == 1).sum())} case profiles failed in IRI")
    ne_of = {int(i): prof["ne"][k] for k, i in enumerate(prof["id"])}
    alt = prof["alt"]
    t_gen = time.time() - t0

    # scores
    ranges = [float(x) for x in opts["ranges_km"]]
    tasks = []
    sens_tasks = []
    ref_ne = {b["base"]: refs["ne"][k] for k, b in enumerate(bases)}
    by_truth: dict[int, list[int]] = {}
    for i, m in meta.items():
        if m["kind"] == "update":
            by_truth.setdefault(m["truth_id"], []).append(i)
    for tid, ups in by_truth.items():
        m = meta[tid]
        models = [("reference", ref_ne[m["base"]])] + [(meta[u]["scenario"], ne_of[u]) for u in ups]
        tasks.append(({"base": m["base"], "draw": m["draw"], "truth_id": tid}, alt, ne_of[tid], models, ranges, opts["f_frac"]))
    for b in bases:
        sel = [i for i, m in meta.items() if m["kind"] == "sens" and m["base"] == b["base"]]
        models = [(meta[i]["name"], ne_of[i]) for i in sel]
        sens_tasks.append(({"base": b["base"], "draw": -1, "truth_id": -1}, alt, ref_ne[b["base"]], models, ranges, opts["f_frac"]))
    workers = max(1, int(opts["workers"]))
    with ProcessPoolExecutor(max_workers=workers) as ex:
        rows = [r for part in ex.map(score_task, tasks, chunksize=4) for r in part]
        sens_rows = [r for part in ex.map(score_task, sens_tasks, chunksize=1) for r in part]
    t_total = time.time() - t0

    cols = list(rows[0])
    p_rows = out_dir / "link_rows.csv"
    write_rows(p_rows, rows, cols)
    p_sens = out_dir / "link_sensitivity_rows.csv"
    write_rows(p_sens, sens_rows, list(sens_rows[0]))
    p_truth = out_dir / "link_truths.csv"
    tr = [{**m, "truth_id": i} for i, m in meta.items() if m["kind"] == "truth"]
    for t_ in tr:
        b = bases[t_["base"]]
        t_.update(site=b["site"], season=b["season"], lt_h=b["lt_h"], r12=b["r12"])
    write_rows(p_truth, tr, list(tr[0]))
    p_cases = out_dir / "link_cases.csv"
    p_cases.write_text(Path(cases_b).read_text(encoding="utf-8"), encoding="utf-8")
    summ = summarise(rows, sens_rows, tr, opts)
    summ["iri_climatology_shape_correlation"] = iri_shape
    p_json = out_dir / "topside_bottomside_link.json"
    p_json.write_text(json.dumps({"options": {k: opts[k] for k in opts if k != "bridge_dir"}, "summary": summ,
                                  "timing_s": {"profiles": t_gen, "total": t_total}}, indent=2, default=str), encoding="utf-8")
    return StudyResult(outputs=[p_rows, p_sens, p_truth, p_cases, p_json], summary=_text(summ, opts),
                       metrics={"n_truths": len(tr), "n_rows": len(rows), "peak_share_rms": summ["peak_share"]})


def read_rows(path: Path) -> list[dict[str, Any]]:
    out = []
    with open(path, newline="", encoding="utf-8") as fh:
        for r in csv.DictReader(fh):
            row: dict[str, Any] = {}
            for k, v in r.items():
                try:
                    row[k] = float(v) if v not in ("", None) else float("nan")
                except ValueError:
                    row[k] = v
            out.append(row)
    return out


def _resummarise(out_dir: Path, src: Path, opts: dict[str, Any]) -> StudyResult:
    """Rewrite the summary from the row files of an earlier run (``from_rows``): no IRI, no tracing."""
    rows = read_rows(src / "link_rows.csv")
    sens_rows = read_rows(src / "link_sensitivity_rows.csv")
    tr = read_rows(src / "link_truths.csv")
    prev = json.loads((src / "topside_bottomside_link.json").read_text(encoding="utf-8"))
    for k, v in prev["options"].items():
        opts.setdefault(k, v) if k not in opts else None
    opts = {**prev["options"], **{k: v for k, v in opts.items() if k == "from_rows"}}
    summ = summarise(rows, sens_rows, tr, opts)
    if "iri_climatology_shape_correlation" in prev["summary"]:
        summ["iri_climatology_shape_correlation"] = prev["summary"]["iri_climatology_shape_correlation"]
    p_json = out_dir / "topside_bottomside_link.json"
    p_json.write_text(json.dumps({"options": {k: opts[k] for k in opts if k != "bridge_dir"}, "summary": summ,
                                  "timing_s": prev.get("timing_s", {})}, indent=2, default=str), encoding="utf-8")
    outs = [p_json]
    for n in ("link_rows.csv", "link_sensitivity_rows.csv", "link_truths.csv", "link_cases.csv"):
        if (src / n).is_file() and src.resolve() != out_dir.resolve():
            (out_dir / n).write_bytes((src / n).read_bytes())
            outs.append(out_dir / n)
    return StudyResult(outputs=outs, summary=_text(summ, opts),
                       metrics={"n_truths": len(tr), "n_rows": len(rows), "peak_share_rms": summ["peak_share"]})


def write_rows(path: Path, rows: list[dict[str, Any]], cols: list[str]) -> None:
    with open(path, "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(cols)
        for r in rows:
            w.writerow([f"{r[c]:.6g}" if isinstance(r[c], float) else r[c] for c in cols])


def stat_block(x: np.ndarray) -> dict[str, float]:
    x = x[np.isfinite(x)]
    if x.size == 0:
        return {"n": 0, "rms": float("nan"), "median_abs": float("nan"), "p90_abs": float("nan"), "bias": float("nan")}
    return {"n": int(x.size), "rms": float(np.sqrt(np.mean(x**2))), "median_abs": float(np.median(np.abs(x))),
            "p90_abs": float(np.percentile(np.abs(x), 90)), "bias": float(np.mean(x))}


def summarise(rows: list[dict[str, Any]], sens_rows: list[dict[str, Any]], truths: list[dict[str, Any]], opts: dict[str, Any]) -> dict[str, Any]:
    ranges = [float(x) for x in opts["ranges_km"]]
    scen = sorted({r["scenario"] for r in rows})
    col = {k: np.array([r[k] for r in rows], dtype=float) for k in (*METRICS, "range_km", "miss_el", "miss_delay", "miss_plan")}
    lab = np.array([r["scenario"] for r in rows])
    by_scen: dict[str, Any] = {}
    for s in scen:
        for d in ranges:
            m = (lab == s) & (col["range_km"] == d)
            by_scen.setdefault(s, {})[f"{d:g}"] = {k: stat_block(col[k][m]) for k in METRICS} | {
                "miss_el": float(np.nanmean(col["miss_el"][m])) if m.any() else float("nan"),
                "miss_delay": float(np.nanmean(col["miss_delay"][m])) if m.any() else float("nan"),
                "miss_plan": float(np.nanmean(col["miss_plan"][m])) if m.any() else float("nan"),
                "n": int(m.sum())}
    sens: dict[str, Any] = {}
    slab = np.array([r["scenario"] for r in sens_rows])
    srg = np.array([r["range_km"] for r in sens_rows], dtype=float)
    for s in SENS:
        for d in ranges:
            m = (slab == s) & (srg == d)
            sens.setdefault(s, {})[f"{d:g}"] = {k: stat_block(np.array([r[k] for r in sens_rows], dtype=float)[m]) for k in METRICS}
    # peak share: RMS of the oracle against the reference, by metric and range
    share: dict[str, Any] = {}
    for d in ranges:
        for k in METRICS:
            a = by_scen["reference"][f"{d:g}"][k]["rms"]
            b = by_scen[scenario_name(0.0, 0.0)][f"{d:g}"][k]["rms"] if scenario_name(0.0, 0.0) in by_scen else float("nan")
            share.setdefault(f"{d:g}", {})[k] = {"reference_rms": a, "oracle_rms": b,
                                                 "removed_share_of_variance": float(1.0 - (b / a) ** 2) if a > 0 else float("nan")}
    allk = [share[f"{d:g}"][k]["removed_share_of_variance"] for d in ranges for k in ("reg_el_km", "reg_delay_km", "plan_km")]
    return {"by_scenario": by_scen, "sensitivity": sens, "peak_removal": share, "regression": regression(rows, truths, ranges),
            "strata": strata(rows, truths, ranges), "peak_share": float(np.nanmedian(allk)), "n_truths": len(truths)}


def _param_errors(t: dict[str, Any]) -> list[float]:
    """The reference's error in each profile parameter against the truth: ln foF2, hmF2, ln B0, ln B1, F1 absent in the truth."""
    return [math.log(float(t["fof2_ref"]) / float(t["fof2_truth"])), float(t["hmf2_ref"]) - float(t["hmf2_truth"]),
            math.log(float(t["b0_ref"]) / float(t["b0_truth"])), math.log(float(t["b1_ref"]) / float(t["b1_truth"])), float(t["no_f1"])]


def regression(rows: list[dict[str, Any]], truths: list[dict[str, Any]], ranges: list[float]) -> dict[str, Any]:
    """Share of the reference's error (variance) explained, linearly, by the peak's errors, by the bottomside's, and by both."""
    tmap = {int(t["truth_id"]): t for t in truths}
    out: dict[str, Any] = {}
    for d in ranges:
        for k in METRICS:
            y, x = [], []
            for r in rows:
                if r["scenario"] != "reference" or r["range_km"] != d or not np.isfinite(r[k]):
                    continue
                y.append(r[k])
                x.append(_param_errors(tmap[int(r["truth_id"])]))
            if len(y) < 30:
                continue
            ya, xa = np.array(y), np.array(x)

            def r2(cols: list[int], ya=ya, xa=xa) -> float:
                a = np.c_[np.ones(len(ya)), xa[:, cols]]
                b, *_ = np.linalg.lstsq(a, ya, rcond=None)
                return float(1.0 - (ya - a @ b).var() / ya.var())

            out.setdefault(f"{d:g}", {})[k] = {"n": len(y), "r2_peak": r2([0, 1]), "r2_bottomside": r2([2, 3, 4]), "r2_all": r2([0, 1, 2, 3, 4])}
    return out


def strata(rows: list[dict[str, Any]], truths: list[dict[str, Any]], ranges: list[float]) -> dict[str, Any]:
    """The reference's RMS error and the oracle's, and the share removed, for day and night and for three latitude bands."""
    tmap = {int(t["truth_id"]): t for t in truths}
    bands = {"night": lambda t: t["lt_h"] in (2.0, 20.0), "day": lambda t: t["lt_h"] in (8.0, 14.0),
             "low_lat": lambda t: t["site"] in ("low_lat_25N", "equator_10N"), "mid_lat": lambda t: t["site"] in ("mid_lat_40N", "europe_45N", "south_30S"),
             "high_lat": lambda t: t["site"] == "high_lat_55N", "solar_min": lambda t: t["r12"] == 20.0, "solar_max": lambda t: t["r12"] == 100.0}
    out: dict[str, Any] = {}
    for name, sel in bands.items():
        for d in ranges:
            for k in ("muf_pct", "reg_el_km", "reg_delay_km"):
                a = np.array([r[k] for r in rows if r["scenario"] == "reference" and r["range_km"] == d and sel(tmap[int(r["truth_id"])])], dtype=float)
                b = np.array([r[k] for r in rows if r["scenario"] == "upd_f0_h0" and r["range_km"] == d and sel(tmap[int(r["truth_id"])])], dtype=float)
                sa, sb = stat_block(a), stat_block(b)
                out.setdefault(name, {}).setdefault(f"{d:g}", {})[k] = {
                    "n": sa["n"], "reference_rms": sa["rms"], "oracle_rms": sb["rms"],
                    "removed_share_of_variance": float(1.0 - (sb["rms"] / sa["rms"]) ** 2) if sa["rms"] and sa["rms"] > 0 else float("nan")}
    return out


def _text(s: dict[str, Any], opts: dict[str, Any]) -> str:
    ranges = [float(x) for x in opts["ranges_km"]]
    lines = ["Exploratory, not strict, not citable until pinned.  Ordinary wave, one hop, stratified, field-free; IRI-2020 through PHaRLAP.",
             "", f"{s['n_truths']} truths (peak and bottomside both differ from the reference's).", "",
             "Share of the reference's squared error (RMS) removed by a perfect peak (the oracle), by observable and ground range:", ""]
    lines.append("| range km | MUF % | registration with elevation | registration from delay | pointing | skip |")
    lines.append("|---|---|---|---|---|---|")
    for d in ranges:
        p = s["peak_removal"][f"{d:g}"]
        lines.append(f"| {d:g} | " + " | ".join(f"{100 * p[k]['removed_share_of_variance']:.0f} %" for k in
                                                ("muf_pct", "reg_el_km", "reg_delay_km", "plan_km", "skip_km")) + " |")
    lines += ["", "RMS error against the truth (km, MUF in %), reference then oracle:", ""]
    for d in ranges:
        p = s["peak_removal"][f"{d:g}"]
        lines.append(f"* {d:g} km: " + "; ".join(f"{k} {p[k]['reference_rms']:.2f} to {p[k]['oracle_rms']:.2f}" for k in METRICS))
    return "\n".join(lines) + "\n"


register_study(
    "topside_bottomside_link",
    description="How much of the oblique HF error of a reference ionosphere an F2-peak update from a topside sounding removes, "
                "against a truth with a different bottomside",
    work_packages=["WP2", "WP6", "WP7"],
    claims=["C2"],
    status="partial",
    requirements=["SCI-01"],
)(run)
