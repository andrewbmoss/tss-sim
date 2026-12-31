"""Feasibility per cell of the WP7 trade study grid.

Layer:        study
WP:           WP7
Claims:       C2
Status:       partial
Requirements: INS-01a, INS-01b, INS-02, INS-03, INS-04, INS-05, INS-07, INS-10, INS-14, SCI-01, SCI-05,
              SCI-07, SCI-09, SCI-18

The grid is the one approved on 24 December 2026 (``Plans/WP7_design_note.md`` of the Dissertation
repository) and is stored in ``config/campaigns/trade_space.yaml``: four crossed axes (altitude, antenna
length, orbit class, solar level) and three one-factor slices (power, step dwell, sky level), for the A1
stepped sweep.  Each cell is one named instrument.  The study scores it on the 27 requirements of
:data:`tss.l5_assessment.feasibility.SUBSET`, reports every requirement with its source and scope, and
labels the cell with :func:`tss.l5_assessment.feasibility.cell_label`.  A cell is never reduced to a number.

INS-10, SCI-01 and SCI-18 are logged, not scored (Andrew, 24 December 2026): each record carries the counts of
scenes at its own threshold and goal with Wilson intervals and the spread of the achieved value, and the
label leaves them out.  SCI-05 and SCI-07 keep the 95 and 99 per cent bars of INS-01a.

PHASE P2 (the pilot, ``trade_space.mode: pilot``).  One orbit class at two altitudes and two antenna lengths, with the
IRI scene sets of :mod:`tss.studies.trade_scenes` in place of the Chapman set: for each altitude the orbit class is sampled
with the band-edge sampler (20,000 samples), IRI-2020 is asked for every profile in one MATLAB call, and 20 scenes are kept
in each of the five bands of the plasma frequency at the spacecraft.  Every scene runs through the A1 chain at each
antenna length.  SCI-05 and SCI-07 are scored in the two steps of the design note: the coverage of the orbit class's
samples (the band-edge sampler's number), then the weighted share of the scenes that start that meet the requirement, with
Wilson intervals on Kish's effective size.  INS-10, SCI-01 and SCI-18 are logged.  The budget statistics (``sigma_h_total_m``,
with the lateral term at 10 degrees, and ``sigma_h_total_no_lateral_m``, the sigma the pilot scores on) come from the same
runs through ``budget_tables.cell_row``.

THE TILT AXIS.  The lateral term is ``|offset| tan(tilt)`` level by level and enters nothing else, so the total sigma and the
coverage of the height error at any tilt from 0 to 10 degrees follow from the levels of the runs, which are kept in
``trade_space_levels.csv.gz`` (random sigma, every bias term including ``bias_lateral_gradient_m`` at 10 degrees, height
error, plasma frequency).  :func:`tilt_axis` uses the arithmetic of ``tss.l4_retrieval.tilt_sweep.sweep_cell`` (PR 128).
The L5 verdict of SCI-18 in the records is at the 10 degree default, with the lateral term in ``alt_sigma_total_m``; the
tilt table has the same coverage at each tilt, 0 included.

PHASE P3 (the full sweep, ``trade_space.mode: full``).  The 64 crossed cells (four altitudes by four antennas by O1 and O2 by
solar minimum and maximum) and the 14 cells of the one-factor slices (power 0.1, 0.25 and 0.5 W; step dwell 13.4 and 40.2 ms; sky
level 1e7 and 4e7 K, each at 5 and 20 m about the governing cell: 900 km, O1, solar minimum), each on the IRI scenes of its
(altitude, orbit class, solar level) set, 16 sets of 100 scenes shared by band probability with a floor of 5 per band
(``full.allocation``), the peak step on so that SCI-01 is logged, and the Chapman set (the six profiles by five seeds, clutter on
and off, at each altitude and antenna length).  8,760 chain runs.  O3 is reported as the pair of its two cells
(``trade_space_o3.csv``).  The 1400 km cells carry the label "goal altitude, expected exceedance" (SCI-02).  SCI-23 is in scope in
O2 cells only.  Each finished cell is written to ``cells_done`` so that a stopped sweep resumes where it was.  The options are in
the ``full`` block; ``cell_config`` shows how a slice reaches the chain (the transmit power through ``instrument_overrides``, the
dwell through ``sweep.step_dwell_s``, the sky level through the ``l2`` entry of ``tiers``).  The sweep is started by
``tss study trade_space --out results/wp7_p3_sweep --strict --set 'trade_space.mode="full"'`` (``docs/sky-edge-level.md``).

What the first phase (P1) did and did not do.  It builds the machinery and runs the **smoke grid**: the
Chapman set of ``wp6_campaign`` (two profiles by two seeds, clutter on, by default) through the cells named
under ``trade_space.smoke``, with every run's L5 verdicts kept, and it compares those runs with the pinned
``wp6_budget`` rows of the same runs.  Not yet done, and said so in every result: the IRI scene sets and the
coverage of the orbit class's samples (P2), the C3 and WP3 carries (P2), the slices (P2) and the full sweep
(P3, asked for first).  A requirement whose source is not in yet is ``not_evaluated``, so a smoke cell
never reads as closed.

RUNNING
-------
``tss study trade_space --out results/trade_space_smoke`` (two cells of four runs, a few minutes).
``--set 'trade_space.smoke.cells=["wp7_a1_700km_10m_o2"]'`` names other cells (the value is JSON).  ``python scripts/make_wp7_configurations.py``
writes the 32 configuration files of the crossed grid, and ``--check`` fails if they differ from it.
"""

from __future__ import annotations

import csv
import gzip
import json
import math
import os
import re
import time
from collections import Counter
from concurrent.futures import ProcessPoolExecutor, as_completed
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import numpy as np

from tss.l4_retrieval import budget_tables as bt
from tss.l4_retrieval.lateral_offset import DEFAULT_TILT_DEG
from tss.l5_assessment import feasibility as fe
from tss.studies import StudyResult, register_study

CONFIG_PATTERN = re.compile(r"^wp7_a1_(\d+)km_(\d+)m_(o[12])$")
"""The configuration files of the crossed grid; the older ``wp7_a1_900km_5m`` set has no orbit class."""

#: Requirements whose value varies by scene and is scored as a share of scenes against the bar (the note).
SHARE_REQUIREMENTS = fe.DISTRIBUTION_REQUIREMENTS
#: Of those, the ones that need the retrieval to start, and so the coverage of the orbit class's samples.
COVERAGE_REQUIREMENTS = ("SCI-05", "SCI-07")
#: Scene-dependent requirements with their own threshold and goal, logged without a pass or fail (Andrew, 24 Dec).
LOGGED_REQUIREMENTS = fe.LOGGED_REQUIREMENTS
COMPARED = ("sci05", "sci07_m", "ins10_db")
"""The run columns checked against the pinned ``wp6_budget`` rows."""

NOT_YET = {
    "carried": "the carry table of the WP5 and WP3 results is loaded in P2",
    "coverage": "coverage of the orbit class's samples by the sweep comes from the IRI scene sets, P2",
}


# -- the grid and its configuration files ---------------------------------------------------------


def load_grid(config: dict[str, Any]) -> dict[str, Any]:
    """The ``trade_space`` block of the campaign file, with the overrides of ``config`` laid over it."""
    import yaml

    from tss.config import resolve_path

    with open(resolve_path("trade_space", subdir="campaigns"), encoding="utf-8") as fh:
        block = dict(yaml.safe_load(fh)["trade_space"])
    return _merge(block, dict(config.get("trade_space") or {}))


def _merge(base: dict[str, Any], over: dict[str, Any]) -> dict[str, Any]:
    out = dict(base)
    for k, v in over.items():
        out[k] = _merge(out[k], v) if isinstance(v, dict) and isinstance(out.get(k), dict) else v
    return out


def configuration_text(altitude_km: int, antenna_length_m: int, orbit_class: str, inclination_deg: float) -> str:
    """The text of ``config/configurations/wp7_a1_<alt>km_<len>m_<class>.yaml``."""
    cls = orbit_class.lower()
    lines = [
        f"name: wp7_a1_{altitude_km}km_{antenna_length_m}m_{cls}",
        "description: >-",
        "  WP7 trade study cell (design note of 24 December 2026): the A1 stepped sweep, a circular",
        f"  orbit of {altitude_km} km at {inclination_deg:g} deg, orbit class {orbit_class}, and one antenna",
        f"  of {antenna_length_m} m deployed scale.  Written by scripts/make_wp7_configurations.py and not",
        "  edited by hand.",
        "orbit:",
        f"  altitude_m: {altitude_km * 1000:.1f}",
        f"  inclination_deg: {inclination_deg:g}",
        "  eccentricity: 0.0",
        "antenna_count: 1",
        f"antenna_length_m: {antenna_length_m:.1f}",
    ]
    return "\n".join(lines) + "\n"


def configuration_files(grid: dict[str, Any]) -> dict[str, str]:
    """File name to text for every crossed (altitude, antenna, orbit class) of the grid."""
    out: dict[str, str] = {}
    for o in grid["orbit_classes"]:
        for h in grid["altitudes_km"]:
            for a in grid["antenna_lengths_m"]:
                out[f"wp7_a1_{h}km_{a}m_{o.lower()}.yaml"] = configuration_text(
                    int(h), int(a), str(o), float(grid["inclination_deg"][o]))
    return out


def cell_from_configuration(name: str, conf: dict[str, Any]) -> fe.CellSpec:
    """The cell a configuration file stands for.  A file without an orbit class gets ``none`` and its own name."""
    alt_km = int(round(float(conf["orbit"]["altitude_m"]) / 1e3))
    length = int(round(float(conf["antenna_length_m"])))
    m = CONFIG_PATTERN.match(name)
    if m:
        return fe.CellSpec(alt_km, length, m.group(3).upper(), "chapman")
    return fe.CellSpec(alt_km, length, "none", "chapman")


# -- records of one cell --------------------------------------------------------------------------


def _verdicts(runs: list[dict[str, Any]], req: str) -> list[dict[str, Any]]:
    out = []
    for r in runs:
        rec = (r.get("assessment") or {}).get(req)
        if rec is not None:
            out.append(rec)
    return out


def scene_weights(runs: list[dict[str, Any]]) -> tuple[np.ndarray | None, np.ndarray | None]:
    """The weight of each run's scene and whether the scene starts, or ``(None, None)`` for runs that are not IRI scenes."""
    from tss.studies.trade_scenes import BAND_EDGE_HZ

    if not runs or any(r.get("scene_weight") in (None, "") for r in runs):
        return None, None
    w = np.array([float(r["scene_weight"]) for r in runs])
    fn = np.array([float(r["scene_fn_sat_hz"]) for r in runs])
    return w, fn >= BAND_EDGE_HZ


def requirement_records(runs: list[dict[str, Any]], cell: fe.CellSpec, *, bar_threshold: float, bar_goal: float,
                        covered: tuple[int, int] | None = None) -> dict[str, dict[str, Any]]:
    """One record per requirement of the subset for a cell, from the L5 verdicts of its chain runs.

    Runs of IRI scenes carry ``scene_weight`` and ``scene_fn_sat_hz``.  The shares of SCI-05 and SCI-07 and the
    statistics of the logged requirements are then over the scenes where the retrieval starts (plasma frequency at the
    spacecraft at or above the band edge), weighted by the probability of their band; the exact requirements read every run.
    """
    out: dict[str, dict[str, Any]] = {}
    weights, started = scene_weights(runs)
    pool = runs if started is None else [r for r, k in zip(runs, started, strict=True) if k]
    wpool = None if weights is None or started is None else weights[started]
    for req in fe.SUBSET:
        scope, why = fe.scope_of(req, orbit_class=cell.orbit_class)
        rec: dict[str, Any] = {"requirement": req, "group": fe.group_of(req), "source": fe.source_of(req),
                               "scope": scope, "scope_reason": why, "scored": fe.is_scored(req), "verdict": "not_evaluated",
                               "margin": None,
                               "marginal": False, "n_runs": 0, "reason": ""}
        out[req] = rec
        if scope == "out":
            continue
        if not fe.evaluable_in_sweep(req, cell.sweep):
            rec["reason"] = f"no {cell.sweep} value without a chain result"
            continue
        if rec["source"] == "carried":
            rec["reason"] = NOT_YET["carried"]
            continue
        pooled = req in SHARE_REQUIREMENTS or req in LOGGED_REQUIREMENTS
        src = pool if pooled else runs
        got = _verdicts(src, req)
        ver = [str(g.get("verdict", "not_evaluated")) for g in got]
        used = [v for v in ver if v != "not_evaluated"]
        if pooled and wpool is not None:
            rec["n_scenes_started"] = len(pool)
            rec["n_scenes"] = len(runs)
            w_used = [float(wpool[i]) for i, r in enumerate(src) if (r.get("assessment") or {}).get(req) is not None
                      and str((r["assessment"][req]).get("verdict", "not_evaluated")) != "not_evaluated"]
        rec["n_runs"] = len(used)
        if not used:
            rec["reason"] = "not evaluated in any run" if got else "no run carried this requirement"
            continue
        margins = [g["margin"] for g in got if g.get("margin") is not None and g.get("verdict") != "not_evaluated"]
        rec["margin"] = float(np.median(margins)) if margins else None
        rec["threshold"] = got[0].get("threshold")
        achieved = [g["achieved"] for g in got if isinstance(g.get("achieved"), (int, float))]
        rec["achieved_median"] = float(np.median(achieved)) if achieved else None
        if req in LOGGED_REQUIREMENTS:
            margins_all = [g["margin"] for g in got if g.get("verdict") != "not_evaluated" and g.get("margin") is not None]
            rec.update(fe.logged_statistics(used, achieved, margins_all), scored=False, verdict="logged")
            for key in ("ci_threshold", "ci_goal"):
                if key in rec:
                    rec[key] = list(rec[key])
        elif req in SHARE_REQUIREMENTS:
            if wpool is not None:
                k_t, k_g, n_used = fe.weighted_counts(used, w_used)
            else:
                k_t = sum(v in ("threshold", "goal") for v in used)
                k_g = sum(v == "goal" for v in used)
                n_used = len(used)
            if req in COVERAGE_REQUIREMENTS:
                tv = fe.two_step_verdict(covered, (k_t, k_g, n_used), bar_threshold=bar_threshold, bar_goal=bar_goal)
                step2 = tv["step2"]
                rec.update(verdict=tv["verdict"], marginal=tv["marginal"], reason=tv.get("reason", ""))
                if tv["verdict"] == "not_evaluated" and covered is None:
                    rec["reason"] = NOT_YET["coverage"]
            else:
                step2 = fe.share_verdict(k_t, k_g, n_used, bar_threshold=bar_threshold, bar_goal=bar_goal)
                rec.update(verdict=step2["verdict"], marginal=step2["marginal"])
            rec.update(share_threshold=step2["share_threshold"], share_goal=step2["share_goal"],
                       ci_threshold=list(step2["ci_threshold"]), step2_verdict=step2["verdict"], n_effective=float(n_used))
            if req in COVERAGE_REQUIREMENTS and covered is not None:
                rec.update(coverage=covered[0] / covered[1] if covered[1] else float("nan"),
                           product=tv.get("product"), step1_verdict=(tv.get("step1") or {}).get("verdict", ""))
        else:
            worst = min(used, key=lambda v: {"fail": 0, "threshold": 1, "goal": 2}[v])
            rec["verdict"] = worst
            rec["scene_dependent"] = len(set(used)) > 1
    return out


def _peak_columns(started: list[dict[str, Any]]) -> dict[str, Any]:
    """What the peak step delivered over the scenes where the retrieval starts (SCI-01 is logged, not scored)."""
    w = np.array([float(r.get("scene_weight", 1.0)) for r in started], dtype=float)

    def col(key: str) -> np.ndarray:
        return np.array([float(r.get(key, float("nan"))) if r.get(key) not in (None, "") else float("nan") for r in started])

    deliv = np.array([str(r.get("peak_estimate_delivered")) == "True" for r in started], dtype=bool)
    nm, hm = col("nmf2_error_fractional"), col("hmf2_error_m")
    return {
        "sci01_delivered_share": float(w[deliv].sum() / w.sum()) if started and w.sum() > 0 else float("nan"),
        "nmf2_error_median_abs_frac": float(np.nanmedian(np.abs(nm))) if np.isfinite(nm).any() else float("nan"),
        "hmf2_error_median_abs_m": float(np.nanmedian(np.abs(hm))) if np.isfinite(hm).any() else float("nan"),
    }


# -- the tilt axis --------------------------------------------------------------------------------

TILTS_DEG: tuple[float, ...] = (0.0, 0.5, 1.0, 2.0, 3.0, 4.0, 5.0, 6.0, 7.0, 8.0, 9.0, 10.0)
"""The tilts of the isodensity surfaces tabulated, degrees (the set of ``tss.l4_retrieval.tilt_sweep``)."""


def level_arrays(levels: list[dict[str, np.ndarray]], reference_tilt_deg: float = DEFAULT_TILT_DEG) -> dict[str, np.ndarray]:
    """The points of a cell's runs pooled: random sigma, the other bias terms in quadrature, the offset and the height error.

    ``offset_m`` is the ordinary reflection offset of each level, the lateral term evaluated at ``reference_tilt_deg``
    divided by its tangent (``tilt_sweep.offsets_m``); a level with no value adds nothing.  ``others_sq_m2`` is the sum of
    the squares of every bias term but the lateral one (``budget_tables.cell_row``'s ``quad_no_lateral``).
    """
    from tss.l4_retrieval.error_budget import BIAS_TERMS

    t = math.tan(math.radians(float(reference_tilt_deg)))
    cols: dict[str, list[np.ndarray]] = {"alt_sigma_m": [], "others_sq_m2": [], "offset_m": [], "height_error_m": [],
                                         "plasma_freq_hz": []}
    for lv in levels:
        n = int(np.asarray(lv["alt_m"]).size)
        others = np.zeros(n)
        for term in BIAS_TERMS:
            if term == "lateral_gradient":
                continue
            others += np.nan_to_num(np.asarray(lv.get(f"bias_{term}_m", np.full(n, np.nan)), dtype=float)) ** 2
        lat = np.nan_to_num(np.asarray(lv.get("bias_lateral_gradient_m", np.full(n, np.nan)), dtype=float))
        cols["alt_sigma_m"].append(np.asarray(lv["alt_sigma_m"], dtype=float))
        cols["others_sq_m2"].append(others)
        cols["offset_m"].append(lat / t)
        cols["height_error_m"].append(np.asarray(lv["height_error_m"], dtype=float))
        cols["plasma_freq_hz"].append(np.asarray(lv["plasma_freq_hz"], dtype=float))
    return {k: (np.concatenate(v) if v else np.zeros(0)) for k, v in cols.items()}


def tilt_axis(pts: dict[str, np.ndarray], tilts_deg: tuple[float, ...] = TILTS_DEG) -> list[dict[str, float]]:
    """The budget of a cell at each tilt, the arithmetic of ``tss.l4_retrieval.tilt_sweep.sweep_cell`` (PR 128).

    Per tilt: the median and 90th percentile of the lateral term and of the total sigma, the median total over its value
    at 0 degrees, and the share of points within 1 and 2 total sigma and beyond 3 (the SCI-18 statement, logged).
    """
    sig, others, off, err = pts["alt_sigma_m"], pts["others_sq_m2"], pts["offset_m"], pts["height_error_m"]
    ok = np.isfinite(sig)
    sig, others, off, err = sig[ok], others[ok], off[ok], err[ok]

    def total(tilt: float) -> tuple[np.ndarray, np.ndarray]:
        lateral = np.abs(off) * math.tan(math.radians(float(tilt)))
        return lateral, np.sqrt(sig**2 + others + lateral**2)

    base = float(np.median(total(0.0)[1])) if sig.size else math.nan
    fin = np.isfinite(err)
    rows: list[dict[str, float]] = []
    for tilt in tilts_deg:
        lat, tot = total(tilt)
        med = float(np.median(tot)) if tot.size else math.nan
        a, t_ = np.abs(err[fin]), tot[fin]
        n = int(fin.sum())
        rows.append({
            "tilt_deg": float(tilt), "n_points": int(sig.size),
            "lateral_median_m": float(np.median(lat)) if lat.size else math.nan,
            "lateral_p90_m": float(np.percentile(lat, 90.0)) if lat.size else math.nan,
            "total_median_m": med, "total_p90_m": float(np.percentile(tot, 90.0)) if tot.size else math.nan,
            "total_over_no_lateral": med / base if base else math.nan,
            "within_1sigma": float(np.mean(a <= t_)) if n else math.nan,
            "within_2sigma": float(np.mean(a <= 2.0 * t_)) if n else math.nan,
            "beyond_3sigma": float(np.mean(a > 3.0 * t_)) if n else math.nan})
    return rows


def write_gz_rows(path: Path, header: list[str], rows: Any) -> None:
    """A gzip CSV with no timestamp in its header, so the same rows give the same bytes."""
    import io

    with open(path, "wb") as raw, gzip.GzipFile(filename="", mode="wb", fileobj=raw, mtime=0) as gz:
        text = io.TextIOWrapper(gz, encoding="utf-8", newline="")
        wr = csv.writer(text)
        if header:
            wr.writerow(header)
        for r in rows:
            wr.writerow(r)
        text.flush()
        text.detach()


# -- the check against the pinned rows ------------------------------------------------------------


def reference_check(runs: list[dict[str, Any]], ref_dir: Path) -> dict[str, Any]:
    """The smoke runs against the same runs in a pinned ``wp6_budget``-style ``..._runs.csv``."""
    path = next(iter(sorted(ref_dir.glob("*_runs.csv"))), None)
    if path is None:
        return {"available": False, "reason": f"no *_runs.csv in {ref_dir}"}
    with path.open(encoding="utf-8", newline="") as fh:
        ref = {(r["configuration"], r["run_id"]): r for r in csv.DictReader(fh)}
    worst = dict.fromkeys(COMPARED, 0.0)
    matched, missing = 0, []
    for r in runs:
        key = (r["configuration"], r["run_id"])
        pin = ref.get(key)
        if pin is None or r.get("error"):
            missing.append(f"{key[0]} {key[1]}")
            continue
        matched += 1
        for col in COMPARED:
            a, b = float(r.get(col, "nan")), float(pin[col])
            if np.isfinite(a) and np.isfinite(b):
                worst[col] = max(worst[col], abs(a - b) / max(abs(b), 1e-12))
    return {"available": True, "file": path.name, "runs_compared": matched, "runs_not_found": missing,
            "largest_relative_difference": worst}


# -- the study ------------------------------------------------------------------------------------


def _write_csv(path: Path, cols: list[str], rows: list[dict[str, Any]]) -> None:
    with path.open("w", encoding="utf-8", newline="") as fh:
        wr = csv.DictWriter(fh, fieldnames=cols, extrasaction="ignore")
        wr.writeheader()
        for r in rows:
            wr.writerow({k: (repr(v) if isinstance(v, float) else v) for k, v in r.items()})


@register_study(
    "trade_space",
    description="Feasibility per cell of the WP7 trade study grid (P1 smoke grid; P2 pilot on IRI scene sets, mode: pilot; P3 full sweep, mode: full)",
    work_packages=["WP7"],
    claims=["C2"],
    status="partial",
    requirements=["INS-01a", "INS-01b", "INS-02", "INS-03", "INS-04", "INS-05", "INS-07", "INS-10", "INS-14",
                  "SCI-01", "SCI-05", "SCI-07", "SCI-09", "SCI-18"],
)
def run(out_dir: Path, *, config: dict[str, Any], manifest: Any) -> StudyResult:
    from tss.config import load_yaml, repo_root, resolve_path
    from tss.studies import wp6_budget as wb
    from tss.studies import wp6_campaign as wc

    t0 = time.perf_counter()
    block = load_grid(config)
    if str(block.get("mode", "smoke")) == "pilot":
        return run_pilot(out_dir, config=config, manifest=manifest, block=block)
    if str(block.get("mode", "smoke")) == "full":
        return run_sweep(out_dir, config=config, manifest=manifest, block=block)
    grid = block["grid"]
    smoke = dict(block["smoke"])
    bars = {"bar_threshold": float(block["verdict"]["bar_threshold"]), "bar_goal": float(block["verdict"]["bar_goal"])}
    arithmetic = fe.count_runs(grid)
    manifest.seeds = {**dict(getattr(manifest, "seeds", {}) or {}), "chapman_noise": list(smoke["seeds"])}
    workers = int(smoke.get("workers") or max((os.cpu_count() or 2) - 2, 1))
    unc = {**wb.UNCERTAINTY, "lateral_tilt_deg": DEFAULT_TILT_DEG}

    cell_rows: list[dict[str, Any]] = []
    record_rows: list[dict[str, Any]] = []
    all_runs: list[dict[str, Any]] = []
    per_cell: dict[str, dict[str, Any]] = {}
    for name in smoke["cells"]:
        opts = {**wc.DEFAULTS, "configuration": name, "isis_sample": 0, "profiles": list(smoke["profiles"]),
                "seeds": list(smoke["seeds"]), "clutter": list(smoke["clutter"]), "uncertainty": unc,
                "keep_assessment": True}
        wc._init(config, opts)
        jobs = wc.job_list(opts, 0)
        results: dict[str, dict[str, Any]] = {}
        with ProcessPoolExecutor(max_workers=max(1, min(workers, len(jobs))), initializer=wc._init,
                                 initargs=(config, opts)) as ex:
            futs = {ex.submit(wc.run_job, j): j for j in jobs}
            for fut in as_completed(futs):
                results[wc.run_id(futs[fut])] = fut.result()
        runs = [dict(results[wc.run_id(j)]["run"], configuration=name) for j in jobs]
        for r in runs:
            r["assessment"] = json.loads(r["assessment"]) if r.get("assessment") else {}
        conf = load_yaml(resolve_path(name, subdir="configurations"))
        cell = cell_from_configuration(name, conf)
        good = [r for r in runs if not r.get("error")]
        records = requirement_records(good, cell, **bars)
        lab = fe.cell_label(records)
        row = {"cell": name, **{k: v for k, v in cell.as_dict().items() if k != "cell"}, "label": lab["label"],
               "binding": lab["binding"], "failing": ";".join(lab["failing"]), "n_in_scope": lab["n_in_scope"],
               "n_evaluated": lab["n_evaluated"], "marginal": ";".join(lab["marginal"]), "runs": len(runs),
               "runs_failed": len(runs) - len(good)}
        cell_rows.append(row)
        for rec in records.values():
            record_rows.append({"cell": name, **{k: v for k, v in rec.items() if not isinstance(v, (list, dict))}})
        all_runs += runs
        per_cell[name] = {"cell": cell.as_dict(), "label": lab, "wall_s": time.perf_counter() - t0}

    ref = reference_check(all_runs, repo_root() / "data" / "reference" / str(smoke["reference"]))
    outputs: list[Path] = []
    p = out_dir / "trade_space_cells.csv"
    _write_csv(p, list(cell_rows[0]) if cell_rows else [], cell_rows)
    outputs.append(p)
    rec_cols = sorted({k for r in record_rows for k in r}, key=lambda k: (k != "cell", k != "requirement", k))
    p = out_dir / "trade_space_records.csv"
    _write_csv(p, rec_cols, record_rows)
    outputs.append(p)
    run_cols = sorted({k for r in all_runs for k in r if k != "assessment"}, key=lambda k: (k != "configuration", k != "run_id", k))
    p = out_dir / "trade_space_runs.csv"
    _write_csv(p, run_cols, [{**r, "assessment": ""} for r in all_runs])
    outputs.append(p)
    p = out_dir / "trade_space.json"
    p.write_text(json.dumps({"trade_space": block, "subset": list(fe.SUBSET), "subset_sha256": fe.subset_hash(),
                             "groups": fe.GROUPS, "run_arithmetic": arithmetic, "reference_check": ref,
                             "cells": per_cell}, indent=2, default=str), encoding="utf-8")
    outputs.append(p)
    wall = time.perf_counter() - t0
    summary = _summary(cell_rows, record_rows, ref, arithmetic, smoke, wall, workers)
    diff = ref.get("largest_relative_difference", {})
    failed = [r for r in all_runs if r.get("error")]
    if failed:
        summary += (f"\n**{len(failed)} of {len(all_runs)} chain runs failed**, so the cells above are not a result.  "
                    f"First error: {failed[0]['configuration']} {failed[0]['run_id']}: {failed[0]['error']}\n")
    metrics = {"n_cells": len(cell_rows), "n_runs": len(all_runs), "n_runs_failed": len(failed),
               "reference_largest_relative_difference": max(diff.values(), default=float("nan")),
               "grid_total_runs": arithmetic["total"]}
    return StudyResult(outputs=outputs, summary=summary, metrics=metrics, exit_code=1 if failed else 0)


def _summary(cells: list[dict[str, Any]], records: list[dict[str, Any]], ref: dict[str, Any], arithmetic: dict[str, int],
             smoke: dict[str, Any], wall_s: float, workers: int) -> str:
    n_runs = sum(int(c["runs"]) for c in cells)
    lines = [f"P1 smoke grid: {len(cells)} cells, {n_runs} chain runs, {wall_s / 60:.1f} min wall on {workers} workers.  "
             f"Chapman profiles {', '.join(smoke['profiles'])} by seeds {smoke['seeds']}, clutter {smoke['clutter']}.  "
             "Four runs per cell say nothing about a share, so every share verdict below is a check of the machinery.  "
             "INS-10, SCI-01 and SCI-18 are logged and form no verdict.", "",
             "| Cell | Label | Binding | Evaluated | Marginal |", "|---|---|---|---|---|"]
    for c in cells:
        lines.append(f"| {c['cell']} | {c['label']} | {c['binding'] or '-'} | {c['n_evaluated']} of {c['n_in_scope']} | {c['marginal'] or '-'} |")
    cnt = Counter((r["verdict"], r["source"]) for r in records if r["scope"] == "in")
    lines += ["", "Requirement records in scope, by verdict and source: "
              + ", ".join(f"{v} / {s} {n}" for (v, s), n in sorted(cnt.items())) + ".", ""]
    if ref.get("available"):
        d = ref["largest_relative_difference"]
        lines.append(f"Against the pinned rows of {ref['file']}: {ref['runs_compared']} runs compared, largest relative "
                     "difference " + ", ".join(f"{k} {v:.2e}" for k, v in d.items()) + ".  "
                     + (f"Not found in the pin: {len(ref['runs_not_found'])}." if ref["runs_not_found"] else ""))
    else:
        lines.append(f"The pinned rows were not available ({ref.get('reason')}).")
    lines += ["", f"Grid arithmetic of the design note: {arithmetic['crossed_cells']} crossed cells and "
              f"{arithmetic['total']:,} chain runs for the full sweep ({arithmetic['crossed_iri']:,} IRI scenes, "
              f"{arithmetic['chapman']:,} Chapman, {arithmetic['slices']:,} slices).  Not yet in: the IRI scene sets and "
              "the coverage of the orbit class (P2), the C3 and WP3 carries (P2), the slices (P2), the full sweep (P3).", ""]
    return "\n".join(lines)


# -- P2: the pilot --------------------------------------------------------------------------------

#: The columns of the budget statistics that go to the cell table (``budget_tables.cell_row`` names).
BUDGET_COLUMNS = ("n_runs", "n_points", "share_sci05_threshold", "share_sci07_threshold", "sci05_median", "sci07_median_m",
                  "sigma_h_range_m", "sigma_h_start_m", "sigma_h_random_m", "sigma_h_total_no_lateral_m", "sigma_h_total_m",
                  "lateral_gradient_median_m", "bias_predicted_m", "bias_measured_mean_m")


def pilot_cells(block: dict[str, Any]) -> list[dict[str, Any]]:
    """The cells of the pilot: its altitudes by antenna lengths, in one orbit class and one solar level.

    ``pilot.sky_k`` (default ``[null]``) crosses them with sky levels at the band edge, K: ``null`` is the
    instrument's own sky model, a number sets ``sky_edge_k`` of L2 and adds ``_sky<level>k`` to the cell's
    name, as :func:`tss.l5_assessment.feasibility.cell_name` does.  The scenes of a cell do not depend on it.
    """
    pil = block["pilot"]
    cls, solar = str(pil["orbit_class"]), str(pil["solar"])
    skies = list(pil.get("sky_k") or [None])
    out = []
    for h in pil["altitudes_km"]:
        for a in pil["antenna_lengths_m"]:
            for k in skies:
                conf = f"wp7_a1_{int(h)}km_{int(a)}m_{cls.lower()}"
                suffix = "" if k is None else f"_sky{float(k):.0e}k".replace("+", "")
                out.append({"altitude_km": int(h), "antenna_length_m": int(a), "orbit_class": cls, "solar": solar,
                            "configuration": conf, "cell": conf + suffix, "sky_k": None if k is None else float(k)})
    return out


def _scene_indices(n: int, max_scenes: int | None) -> list[int]:
    """All the scenes of a set, or ``max_scenes`` of them evenly spaced (a smoke run, for cost only)."""
    if not max_scenes or int(max_scenes) >= n:
        return list(range(n))
    return sorted({int(round(x)) for x in np.linspace(0, n - 1, int(max_scenes))})


def _scene_runs(results: dict[str, dict[str, Any]], jobs: list[tuple[Any, ...]], wc: Any, name: str) -> list[dict[str, Any]]:
    runs = [dict(results[wc.run_id(j)]["run"], configuration=name) for j in jobs]
    for r in runs:
        r["assessment"] = json.loads(r["assessment"]) if r.get("assessment") else {}
    return runs


def with_tracker(config: dict[str, Any], options: dict[str, Any] | None) -> dict[str, Any]:
    """``config`` with ``options`` set on the L3 tracker (``tiers.l3.tracker``), for every cell; ``config`` is not modified.

    ``full.tracker`` of the sweep block: the 40 m rerun with ``ring_zero`` and ``start_agree`` on.  Without options ``config`` itself
    is returned, so a sweep that sets none runs exactly as before.
    """
    if not options:
        return config
    l3 = config["tiers"]["l3"]
    l3 = {"name": l3} if isinstance(l3, str) else dict(l3)
    l3["tracker"] = {**dict(l3.get("tracker") or {}), **dict(options)}
    return {**config, "tiers": {**config["tiers"], "l3": l3}}


def with_sky_offset(config: dict[str, Any], offset_db: float | None) -> dict[str, Any]:
    """``config`` with ``sky_offset_db`` set in the ``l2`` entry of ``tiers``, for every cell; ``config`` is not modified.

    ``full.sky_offset_db`` of the sweep block: the sky-noise sensitivity run of 31 December 2026 (the second sky of Hartz 1969, about
    2.4 dB above the L2 default near 1 MHz).  Without an offset ``config`` itself is returned, so a sweep that sets none runs exactly as before.
    """
    if offset_db is None:
        return config
    if not math.isfinite(float(offset_db)):
        raise ValueError("full.sky_offset_db must be finite")
    l2 = config["tiers"]["l2"]
    l2 = {"name": l2} if isinstance(l2, str) else dict(l2)
    return {**config, "tiers": {**config["tiers"], "l2": {**l2, "sky_offset_db": float(offset_db)}}}


def cell_config(config: dict[str, Any], c: dict[str, Any]) -> dict[str, Any]:
    """The campaign configuration one cell runs: ``config`` itself unless the cell is a slice.

    A sky level sets ``sky_edge_k`` in the ``l2`` entry of ``tiers``, a transmit power other than 1 W sets
    ``instrument_overrides.transmit.power_w`` (the instrument file's own key, so every consumer sees it), and a step dwell
    other than 26.8 ms sets ``sweep.step_dwell_s``.  ``config`` is not modified.
    """
    cfg = config
    if c.get("sky_k") is not None:
        l2 = config["tiers"]["l2"]
        l2 = {"name": l2} if isinstance(l2, str) else dict(l2)
        cfg = {**cfg, "tiers": {**cfg["tiers"], "l2": {**l2, "sky_edge_k": float(c["sky_k"])}}}
    if float(c.get("power_w", 1.0)) != 1.0:
        over = dict(cfg.get("instrument_overrides") or {})
        over["transmit"] = {**dict(over.get("transmit") or {}), "power_w": float(c["power_w"])}
        cfg = {**cfg, "instrument_overrides": over}
    if abs(float(c.get("dwell_s", 0.0268)) - 0.0268) > 1e-9:
        cfg = {**cfg, "sweep": {**dict(cfg.get("sweep") or {}), "step_dwell_s": float(c["dwell_s"])}}
    return cfg


def _scene_cell(c: dict[str, Any], sc: Any, *, config: dict[str, Any], wc: Any, unc: dict[str, Any], bars: dict[str, float],
                workers: int, tilts: tuple[float, ...], peak: dict[str, Any], scene_file: Path, max_scenes: Any,
                clutter: list[str], with_sky: bool = False, full: bool = False) -> dict[str, Any]:
    """One cell: its scenes through the chain, scored.  The rows of every output table, for the pilot and the sweep alike."""
    from tss.studies.trade_scenes import bands_mhz

    name = c["cell"]
    peak_on = bool(peak.get("enabled", False))
    opts = {**wc.DEFAULTS, "configuration": c["configuration"], "isis_sample": 0, "profiles": [], "seeds": [1],
            "clutter": clutter, "uncertainty": unc, "keep_assessment": True,
            "scene_file": str(scene_file), "scene_indices": _scene_indices(sc.n_scenes, max_scenes),
            "levels_hook": "tss.studies.wp6_budget:extra_levels"}
    if peak_on:
        opts["peak"] = peak          # the peak step after L4, so that SCI-01 is evaluated (``wp6_peak``)
    cfg = cell_config(config, c)
    wc._init(cfg, opts)
    jobs = wc.job_list(opts, 0)
    t1 = time.perf_counter()
    results: dict[str, dict[str, Any]] = {}
    with ProcessPoolExecutor(max_workers=max(1, min(workers, len(jobs))), initializer=wc._init,
                             initargs=(cfg, opts)) as ex:
        futs = {ex.submit(wc.run_job, j): j for j in jobs}
        for fut in as_completed(futs):
            results[wc.run_id(futs[fut])] = fut.result()
    wall = time.perf_counter() - t1
    runs = _scene_runs(results, jobs, wc, name)
    good = [r for r in runs if not r.get("error")]
    good_ids = {r["run_id"] for r in good}
    lev = {wc.run_id(j): {k: np.asarray(v, dtype=float) for k, v in results[wc.run_id(j)]["levels"].items()}
           for j in jobs if results[wc.run_id(j)]["levels"] is not None and wc.run_id(j) in good_ids}
    cell = fe.CellSpec(c["altitude_km"], c["antenna_length_m"], c["orbit_class"], c["solar"], sky_k=c["sky_k"],
                       power_w=float(c.get("power_w", 1.0)), dwell_s=float(c.get("dwell_s", 0.0268)))
    records = requirement_records(good, cell, covered=(sc.covered, sc.n_finite), **bars)
    lab = fe.cell_label(records, altitude_km=c["altitude_km"] if full else None)

    # budget statistics, over the scenes where the retrieval starts: all of them and by band
    started = [r for r in good if float(r["scene_fn_sat_hz"]) >= 0.33e6 and r["run_id"] in lev]
    lv_started = [lev[r["run_id"]] for r in started]
    bud = bt.cell_row(started, lv_started, [None] * len(started)) if started else {}
    bud["lateral_gradient_median_m"] = bud.get("lateral_gradient_median_m", float("nan"))
    band_rows: list[dict[str, Any]] = []
    for k, (lo, _hi) in enumerate(bands_mhz()):
        sel = [r for r in good if int(r["scene_band"]) == k and r["run_id"] in lev]
        if not sel:
            continue
        br = bt.cell_row(sel, [lev[r["run_id"]] for r in sel], [None] * len(sel))
        band_rows.append({"cell": name, "band": bt.band_of(lo + 1e-9), "scenes": len(sel),
                          "band_prob": float(sc.band_prob[k]), **{kk: br.get(kk) for kk in BUDGET_COLUMNS}})
    pts = level_arrays(lv_started)
    tilt_rows = [{"cell": name, **tr} for tr in tilt_axis(pts, tilts)]
    cpu = [float(r["cpu_s"]) for r in good if r.get("cpu_s") not in (None, "")]
    r05, r07 = records["SCI-05"], records["SCI-07"]
    row = {
        "cell": name, "altitude_km": c["altitude_km"], "antenna_length_m": c["antenna_length_m"],
        "orbit_class": c["orbit_class"], "solar": c["solar"], "label": lab["label"], "binding": lab["binding"],
        "failing": ";".join(lab["failing"]), "n_in_scope": lab["n_in_scope"], "n_evaluated": lab["n_evaluated"],
        "marginal": ";".join(lab["marginal"]), "scenes": len(runs), "scenes_failed": len(runs) - len(good),
        "scenes_started": len(started), "coverage": sc.coverage, "n_draw": sc.n_finite,
        "sci05_verdict": r05["verdict"], "sci05_share_threshold": r05.get("share_threshold"),
        "sci05_share_goal": r05.get("share_goal"), "sci05_ci_threshold": r05.get("ci_threshold"),
        "sci07_verdict": r07["verdict"], "sci07_share_threshold": r07.get("share_threshold"),
        "sci07_share_goal": r07.get("share_goal"), "sci07_ci_threshold": r07.get("ci_threshold"),
        "sci05_product": r05.get("product"), "sci07_product": r07.get("product"),
        **{kk: bud.get(kk) for kk in BUDGET_COLUMNS},
        "wall_s": wall, "workers": min(workers, len(jobs)), "cpu_s_mean": float(np.mean(cpu)) if cpu else float("nan"),
        "cpu_s_total": float(np.sum(cpu)) if cpu else float("nan"),
        **({"sky_k": c["sky_k"]} if with_sky else {}),
        **(_peak_columns(started) if peak_on else {}),
        **({"power_w": cell.power_w, "dwell_ms": round(cell.dwell_s * 1e3, 3), "sky_k": c["sky_k"], "slice": bool(c.get("slice")),
            "altitude_note": lab["note"], "sci05_n_effective": r05.get("n_effective"), "sci07_n_effective": r07.get("n_effective"),
            "scene_set": sc.name(), "scene_allocation": sc.allocation} if full else {})}
    rec_rows = [{"cell": name, **{k: v for k, v in rec.items() if not isinstance(v, dict)}} for rec in records.values()]
    level_cols: list[str] | None = None
    level_rows: list[list[Any]] = []
    for r in good:
        lv = lev.get(r["run_id"])
        if lv is None:
            continue
        keys = [k for k in lv if np.asarray(lv[k]).size == np.asarray(lv["alt_m"]).size]
        if level_cols is None:
            level_cols = keys
        for i in range(int(np.asarray(lv["alt_m"]).size)):
            level_rows.append([name, r["run_id"], i] + [repr(float(np.asarray(lv[k])[i])) if k in lv else "" for k in level_cols])
    return {"row": row, "records": rec_rows, "bands": band_rows, "tilts": tilt_rows, "runs": runs,
            "level_cols": level_cols, "level_rows": level_rows,
            "info": {"cell": cell.as_dict(), "label": lab, "scene_set": sc.describe(), "wall_s": wall}}


def run_pilot(out_dir: Path, *, config: dict[str, Any], manifest: Any, block: dict[str, Any]) -> StudyResult:
    """Phase P2: the IRI scene sets of the pilot cells through the A1 chain, scored in the two steps of the design note."""
    from tss.studies import StudyInputMissing, campaign_grids
    from tss.studies import min_frequency as mf
    from tss.studies import wp6_budget as wb
    from tss.studies import wp6_campaign as wc
    from tss.studies.trade_scenes import SceneSet, draw_scene_set, solar_r12

    t0 = time.perf_counter()
    pil = dict(block["pilot"])
    bars = {"bar_threshold": float(block["verdict"]["bar_threshold"]), "bar_goal": float(block["verdict"]["bar_goal"])}
    cells = pilot_cells(block)
    alt_m, _ = campaign_grids(config)
    workers = int(pil.get("workers") or max((os.cpu_count() or 2) - 2, 1))
    tilts = tuple(float(t) for t in pil.get("tilts_deg", TILTS_DEG))
    unc = {**wb.UNCERTAINTY, "lateral_tilt_deg": DEFAULT_TILT_DEG}
    seed = int(pil["sample_seed"])
    manifest.seeds = {**dict(getattr(manifest, "seeds", {}) or {}), "orbit_sample": seed, "scene_choice": seed + 1,
                      "chain_noise": "scene index + 1"}
    sc_dir = out_dir / "scene_sets"
    sc_dir.mkdir(parents=True, exist_ok=True)

    # 1. the scene sets: one batched IRI call per altitude (the sampler is the band-edge study's).  A smoke run may name
    #    ``pilot.scene_dir``, the scene_sets folder of a pinned pilot, and read those sets instead (no MATLAB); with
    #    ``pilot.max_scenes`` it keeps that many scenes, evenly spaced, which breaks the weights, so it is for cost only.
    plan = {"backend": str(pil.get("backend", "pharlap")), "timeout_s": float(pil.get("timeout_s", 14400)),
            "matlab": str(pil.get("matlab", "matlab"))}
    solar_case = {"name": str(pil["solar"]), "mode": "r12", "r12": solar_r12(str(pil["solar"]))}
    backend = None
    if not pil.get("scene_dir"):
        try:
            backend = mf.build_backend(plan, str(pil.get("topside", "NeQuick")), solar_case, Path(out_dir).resolve() / "iri_work", probe=True)
        except (ImportError, RuntimeError, FileNotFoundError) as exc:
            raise StudyInputMissing(f"the IRI backend could not be built: {exc}") from exc
    sets: dict[tuple[int, str], SceneSet] = {}
    draw_s: dict[str, float] = {}
    for h in pil["altitudes_km"]:
        t1 = time.perf_counter()
        if pil.get("scene_dir"):
            sc = SceneSet.load(Path(str(pil["scene_dir"])) / f"{str(pil['orbit_class']).lower()}_{int(h)}km_{pil['solar']}.npz")
        else:
            sc = draw_scene_set(backend, altitude_km=float(h), orbit_class=str(pil["orbit_class"]), solar=str(pil["solar"]),
                                alt_grid_m=alt_m, n_draw=int(pil["n_draw"]), per_band=int(pil["per_band"]), seed=seed,
                                epoch0=str(pil["epoch0"]), chunk=int(pil.get("chunk", 20000)),
                                allocation=str(pil.get("allocation", "equal")), total=int(pil.get("total", 100)),
                                floor=int(pil.get("floor", 5)))
        sc.save(sc_dir / f"{sc.name()}.npz")
        sets[(int(h), str(pil["orbit_class"]))] = sc
        draw_s[sc.name()] = time.perf_counter() - t1

    # 2. every cell: its scenes through the chain
    cell_rows: list[dict[str, Any]] = []
    record_rows: list[dict[str, Any]] = []
    band_rows: list[dict[str, Any]] = []
    tilt_rows: list[dict[str, Any]] = []
    all_runs: list[dict[str, Any]] = []
    level_rows: list[list[Any]] = []
    per_cell: dict[str, Any] = {}
    level_cols: list[str] | None = None
    pk = dict(pil.get("peak") or {})
    with_sky = any(x["sky_k"] is not None for x in cells)
    for c in cells:
        sc = sets[(c["altitude_km"], c["orbit_class"])]
        out = _scene_cell(c, sc, config=config, wc=wc, unc=unc, bars=bars, workers=workers, tilts=tilts, peak=pk,
                          scene_file=sc_dir / f"{sc.name()}.npz", max_scenes=pil.get("max_scenes"),
                          clutter=list(pil["clutter"]), with_sky=with_sky)
        name = c["cell"]
        cell_rows.append(out["row"])
        record_rows += out["records"]
        band_rows += out["bands"]
        tilt_rows += out["tilts"]
        all_runs += out["runs"]
        if level_cols is None and out["level_cols"] is not None:
            level_cols = out["level_cols"]
        level_rows += out["level_rows"]
        per_cell[name] = out["info"]

    # 3. the outputs
    outputs: list[Path] = []

    def put(fname: str, cols: list[str], rows: list[dict[str, Any]]) -> None:
        pth = out_dir / fname
        _write_csv(pth, cols, rows)
        outputs.append(pth)

    put("trade_space_cells.csv", list(cell_rows[0]) if cell_rows else [], cell_rows)
    put("trade_space_records.csv", sorted({k for r in record_rows for k in r}, key=lambda k: (k != "cell", k != "requirement", k)),
        record_rows)
    put("trade_space_bands.csv", list(band_rows[0]) if band_rows else [], band_rows)
    put("trade_space_tilt.csv", list(tilt_rows[0]) if tilt_rows else [], tilt_rows)
    put("trade_space_runs.csv", sorted({k for r in all_runs for k in r if k != "assessment"},
                                       key=lambda k: (k != "configuration", k != "run_id", k)),
        [{**r, "assessment": ""} for r in all_runs])
    pth = out_dir / "trade_space_levels.csv.gz"
    write_gz_rows(pth, ["cell", "run_id", "level"] + list(level_cols or []), level_rows)
    outputs.append(pth)
    failed = [r for r in all_runs if r.get("error")]
    pth = out_dir / "trade_space.json"
    pth.write_text(json.dumps({"trade_space": block, "subset": list(fe.SUBSET), "subset_sha256": fe.subset_hash(),
                               "groups": fe.GROUPS, "scene_sets": {sc.name(): sc.describe() for sc in sets.values()},
                               "draw_s": draw_s, "workers": workers, "tilts_deg": list(tilts),
                               "reference_tilt_deg": DEFAULT_TILT_DEG, "cells": per_cell}, indent=2, default=str),
                   encoding="utf-8")
    outputs.append(pth)
    wall_all = time.perf_counter() - t0
    summary = _summary_pilot(cell_rows, tilt_rows, sets, draw_s, workers, wall_all)
    if failed:
        summary += (f"\n**{len(failed)} of {len(all_runs)} chain runs failed**, so the cells above are not a result.  "
                    f"First error: {failed[0]['configuration']} {failed[0]['run_id']}: {failed[0]['error']}\n")
    cpu_all = [float(r["cpu_s"]) for r in all_runs if r.get("cpu_s") not in (None, "")]
    metrics = {"n_cells": len(cell_rows), "n_runs": len(all_runs), "n_runs_failed": len(failed),
               "cpu_s_per_run_mean": float(np.mean(cpu_all)) if cpu_all else float("nan"), "wall_s": wall_all}
    return StudyResult(outputs=outputs, summary=summary, metrics=metrics, exit_code=1 if failed else 0)


# -- the full sweep (P3) ---------------------------------------------------------------------------


@dataclass
class SweepPlan:
    """The cells, scene sets and Chapman cells of the full sweep, from the ``grid`` and ``full`` blocks."""

    crossed: list[dict[str, Any]]
    slices: list[dict[str, Any]]
    chapman: list[dict[str, Any]]
    sets: list[tuple[int, str, str]]
    chapman_runs_per_cell: int

    @property
    def cells(self) -> list[dict[str, Any]]:
        return [*self.crossed, *self.slices]

    def run_counts(self, scenes_per_set: int) -> dict[str, int]:
        """Chain runs in the arithmetic of the design note (section 7), at ``scenes_per_set`` scenes in each set."""
        out = {"crossed_iri": len(self.crossed) * int(scenes_per_set), "slices": len(self.slices) * int(scenes_per_set),
               "chapman": len(self.chapman) * self.chapman_runs_per_cell}
        return {**out, "total": sum(out.values())}


def _plan_cell(c: fe.CellSpec, is_slice: bool) -> dict[str, Any]:
    return {"altitude_km": c.altitude_km, "antenna_length_m": c.antenna_length_m, "orbit_class": c.orbit_class,
            "solar": c.solar, "configuration": fe.configuration_name(c), "cell": c.name, "sky_k": c.sky_k,
            "power_w": c.power_w, "dwell_s": c.dwell_s, "slice": is_slice, "set": (c.altitude_km, c.orbit_class, c.solar)}


def sweep_plan(block: dict[str, Any]) -> SweepPlan:
    """What the full sweep runs.  Slices are about the governing cell and use its scene set; the Chapman cells are one per
    altitude and antenna length, in the first orbit class (the profiles carry their own position, so the class changes nothing).

    ``full.only`` (a list of cell names) keeps those cells only, and the scene sets they need: for a smoke run of some of them.

    ``full.power_w`` (a list of transmit powers in watts, with ``full.only``) runs the cells of ``only`` at each of those powers as slice
    cells, named like the grid's power slices (``wp7_a1_1400km_5m_o1_min_p2w``), on the scene set of the crossed cell and without the 1 W
    crossed cell itself: the power survey of 31 December 2026 (1400 km), paired with the 1 W rows of an existing sweep."""
    from tss.studies import wp4_campaign as w

    grid, full = block["grid"], block.get("full") or {}
    only = set(full.get("only") or [])
    keep = (lambda c: c["cell"] in only) if only else (lambda c: True)  # noqa: E731
    crossed = [c for c in (_plan_cell(c, False) for c in fe.grid_cells(grid)) if keep(c)]
    slices = [c for c in (_plan_cell(c, True) for c in fe.grid_slices(grid)) if keep(c)]
    powers = [float(p) for p in (full.get("power_w") or [])]
    if powers:
        if not only:
            raise ValueError("full.power_w needs full.only (the crossed cells to run at those powers)")
        if any(not math.isfinite(p) or p <= 0.0 or p == 1.0 for p in powers):
            raise ValueError("full.power_w must hold finite powers above zero other than 1 W (the crossed cell is the 1 W row)")
        base = [c for c in (_plan_cell(c, False) for c in fe.grid_cells(grid)) if c["cell"] in only]
        if len(base) != len(only):
            raise ValueError("full.power_w: every name of full.only must be a crossed cell")
        crossed = []
        slices = [{**c, "cell": f"{c['cell']}_p{p:g}w", "power_w": p, "slice": True} for c in base for p in powers]
    sets = sorted({c["set"] for c in [*crossed, *slices]})
    ch = dict(full.get("chapman") or {})
    alts = [int(h) for h in (ch.get("altitudes_km") or grid["altitudes_km"])]
    ants = [int(a) for a in (ch.get("antenna_lengths_m") or grid["antenna_lengths_m"])]
    cls = str(grid["orbit_classes"][0])
    chapman = [{"altitude_km": h, "antenna_length_m": a, "orbit_class": cls, "solar": "chapman",
                "configuration": f"wp7_a1_{h}km_{a}m_{cls.lower()}", "cell": f"wp7_a1_{h}km_{a}m_{cls.lower()}_chapman"}
               for h in alts for a in ants]
    chapman = [c for c in chapman if keep(c)]
    n_prof = len(ch.get("profiles") or list(w.PROFILES))
    per = n_prof * len(ch.get("seeds") or [1]) * len(ch.get("clutter") or ["on"])
    return SweepPlan(crossed, slices, chapman, sets, per)


def o3_pairs(cell_rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """O3 is the O1 and O2 planes flown together: the pair of the two cells at each altitude, antenna length and solar level.

    A cell without its partner makes no pair.  The pair closes when both cells close (no failing requirement in either).
    """
    def key(r: dict[str, Any]) -> tuple[int, int, str]:
        return int(r["altitude_km"]), int(r["antenna_length_m"]), str(r["solar"])

    by = {(key(r), str(r["orbit_class"])): r for r in cell_rows if not r.get("slice") and r.get("orbit_class") in ("O1", "O2")}
    out = []
    for (k, cls), r1 in sorted(by.items()):
        if cls != "O1" or (k, "O2") not in by:
            continue
        r2 = by[(k, "O2")]
        failing = [x for x in (r1.get("failing", ""), r2.get("failing", "")) if x]
        binding = ";".join(sorted({x for x in (r1.get("binding"), r2.get("binding")) if x}))
        out.append({"altitude_km": k[0], "antenna_length_m": k[1], "solar": k[2], "label_o1": r1["label"], "label_o2": r2["label"],
                    "failing_o1": r1.get("failing", ""), "failing_o2": r2.get("failing", ""), "closes": not failing,
                    "binding": binding})
    return out


def _safe(name: str) -> str:
    return re.sub(r"[^A-Za-z0-9_.+-]", "_", name)


def _check_superset(new: Any, stored: Any) -> None:
    """Refuse a drawn set that does not hold every scene of the stored set it extends (position, epoch and profile)."""
    have = {(round(float(la), 9), round(float(lo), 9), ep): i for i, (la, lo, ep) in enumerate(zip(new.lat_deg, new.lon_deg, new.epoch, strict=True))}
    for j, (la, lo, ep) in enumerate(zip(stored.lat_deg, stored.lon_deg, stored.epoch, strict=True)):
        i = have.get((round(float(la), 9), round(float(lo), 9), ep))
        if i is None or not np.allclose(new.ne[i], stored.ne[j], rtol=1.0e-9, atol=0.0):
            raise RuntimeError(f"scene {j} of the stored set {stored.name()} is not in the drawn set: the draw does not extend it")


def _draw_sets(plan: SweepPlan, full: dict[str, Any], out_dir: Path, alt_m: Any, seed: int) -> tuple[dict[Any, Any], dict[str, float]]:
    """The 16 scene sets: read where a file is already there (a resumed sweep, or ``full.scene_dir``), else drawn."""
    from tss.studies import StudyInputMissing
    from tss.studies import min_frequency as mf
    from tss.studies.trade_scenes import SceneSet, draw_scene_set, solar_r12

    sc_dir = out_dir / "scene_sets"
    sc_dir.mkdir(parents=True, exist_ok=True)
    src_dir = Path(str(full["scene_dir"])) if full.get("scene_dir") else sc_dir
    plan_be = {"backend": str(full.get("backend", "pharlap")), "timeout_s": float(full.get("timeout_s", 14400)),
               "matlab": str(full.get("matlab", "matlab"))}
    backends: dict[str, Any] = {}
    sets: dict[Any, Any] = {}
    draw_s: dict[str, float] = {}
    for key in plan.sets:
        h, cls, solar = key
        fname = f"{cls.lower()}_{h}km_{solar}.npz"
        t1 = time.perf_counter()
        if (src_dir / fname).exists():
            sc = SceneSet.load(src_dir / fname)
        else:
            if solar not in backends:
                case = {"name": solar, "mode": "r12", "r12": solar_r12(solar)}
                try:
                    backends[solar] = mf.build_backend(plan_be, str(full.get("topside", "NeQuick")), case,
                                                       Path(out_dir).resolve() / f"iri_work_{solar}", probe=True)
                except (ImportError, RuntimeError, FileNotFoundError) as exc:
                    raise StudyInputMissing(f"the IRI backend could not be built: {exc}") from exc
            sc = draw_scene_set(backends[solar], altitude_km=float(h), orbit_class=cls, solar=solar, alt_grid_m=alt_m,
                                n_draw=int(full["n_draw"]), per_band=int(full.get("per_band", 20)), seed=seed,
                                epoch0=str(full["epoch0"]), chunk=int(full.get("chunk", 20000)),
                                allocation=str(full.get("allocation", "proportional")), total=int(full.get("total", 100)),
                                floor=int(full.get("floor", 5)), extend_total=int(full.get("extend_total", 0)))
            if full.get("extends_dir") and (Path(str(full["extends_dir"])) / fname).exists():
                _check_superset(sc, SceneSet.load(Path(str(full["extends_dir"])) / fname))
        if not (sc_dir / fname).exists():
            sc.save(sc_dir / fname)
        sets[key] = sc
        draw_s[sc.name()] = time.perf_counter() - t1
        print(f"  scene set {sc.name()}: {sc.n_scenes} scenes, {draw_s[sc.name()] / 60:.1f} min", flush=True)
    return sets, draw_s


def _chapman_cell(c: dict[str, Any], *, config: dict[str, Any], wc: Any, unc: dict[str, Any], bars: dict[str, float],
                  workers: int, ch: dict[str, Any]) -> dict[str, Any]:
    """The Chapman set at one altitude and antenna length: structural cases, shares in sixths."""
    opts = {**wc.DEFAULTS, "configuration": c["configuration"], "isis_sample": 0, "profiles": ch.get("profiles") or [],
            "seeds": list(ch.get("seeds") or [1]), "clutter": list(ch.get("clutter") or ["on"]), "uncertainty": unc,
            "keep_assessment": True}
    wc._init(config, opts)
    jobs = wc.job_list(opts, 0)
    t1 = time.perf_counter()
    results: dict[str, dict[str, Any]] = {}
    with ProcessPoolExecutor(max_workers=max(1, min(workers, len(jobs))), initializer=wc._init,
                             initargs=(config, opts)) as ex:
        futs = {ex.submit(wc.run_job, j): j for j in jobs}
        for fut in as_completed(futs):
            results[wc.run_id(futs[fut])] = fut.result()
    wall = time.perf_counter() - t1
    runs = _scene_runs(results, jobs, wc, c["cell"])
    good = [r for r in runs if not r.get("error")]
    cell = fe.CellSpec(c["altitude_km"], c["antenna_length_m"], c["orbit_class"], "chapman")
    records = requirement_records(good, cell, **bars)
    lab = fe.cell_label(records, altitude_km=c["altitude_km"])
    cpu = [float(r["cpu_s"]) for r in good if r.get("cpu_s") not in (None, "")]
    r05, r07 = records["SCI-05"], records["SCI-07"]
    row = {"cell": c["cell"], "altitude_km": c["altitude_km"], "antenna_length_m": c["antenna_length_m"], "label": lab["label"],
           "binding": lab["binding"], "failing": ";".join(lab["failing"]), "runs": len(runs), "runs_failed": len(runs) - len(good),
           "sci05_share_threshold": r05.get("share_threshold"), "sci05_share_goal": r05.get("share_goal"),
           "sci07_share_threshold": r07.get("share_threshold"), "sci07_share_goal": r07.get("share_goal"),
           "wall_s": wall, "cpu_s_mean": float(np.mean(cpu)) if cpu else float("nan")}
    return {"row": row, "runs": runs}


def run_sweep(out_dir: Path, *, config: dict[str, Any], manifest: Any, block: dict[str, Any]) -> StudyResult:
    """Phase P3: the 64 crossed cells and the 14 slice cells on IRI scenes, the Chapman set, scored as in the pilot."""
    import pickle
    import shutil

    from tss.studies import campaign_grids
    from tss.studies import wp6_budget as wb
    from tss.studies import wp6_campaign as wc

    t0 = time.perf_counter()
    full = dict(block["full"])
    config = with_tracker(config, full.get("tracker"))
    config = with_sky_offset(config, full.get("sky_offset_db"))
    plan = sweep_plan(block)
    bars = {"bar_threshold": float(block["verdict"]["bar_threshold"]), "bar_goal": float(block["verdict"]["bar_goal"])}
    alt_m, _ = campaign_grids(config)
    workers = int(full.get("workers") or max((os.cpu_count() or 2) - 2, 1))
    tilts = tuple(float(t) for t in full.get("tilts_deg", TILTS_DEG))
    unc = {**wb.UNCERTAINTY, "lateral_tilt_deg": DEFAULT_TILT_DEG}
    seed = int(full["sample_seed"])
    ch = dict(full.get("chapman") or {})
    manifest.seeds = {**dict(getattr(manifest, "seeds", {}) or {}), "orbit_sample": seed, "scene_choice": seed + 1,
                      "chain_noise": "scene index + 1", "chapman_noise": list(ch.get("seeds") or [1])}
    counts = plan.run_counts(int(full.get("total", 100)))
    print(f"trade_space full sweep: {len(plan.crossed)} crossed cells, {len(plan.slices)} slice cells, {len(plan.sets)} scene "
          f"sets, {counts['total']} chain runs, {workers} workers", flush=True)
    done = out_dir / "cells_done"
    done.mkdir(parents=True, exist_ok=True)
    log = out_dir / "progress.log"

    def note(msg: str) -> None:
        with log.open("a", encoding="utf-8") as fh:
            fh.write(f"{time.strftime('%H:%M:%S')} {msg}\n")
        print(msg, flush=True)

    # 1. the scene sets
    sets, draw_s = _draw_sets(plan, full, out_dir, alt_m, seed)
    note(f"scene sets ready ({sum(draw_s.values()) / 60:.1f} min)")

    # 2. the cells; each is kept as it finishes, so a stopped sweep resumes
    pk = dict(full.get("peak") or {})
    cell_rows: list[dict[str, Any]] = []
    record_rows: list[dict[str, Any]] = []
    band_rows: list[dict[str, Any]] = []
    tilt_rows: list[dict[str, Any]] = []
    all_runs: list[dict[str, Any]] = []
    per_cell: dict[str, Any] = {}
    level_cols: list[str] | None = None
    level_files: list[Path] = []
    for i, c in enumerate(plan.cells, 1):
        key = _safe(c["cell"])
        pkl, lev_file = done / f"{key}.pkl", done / f"{key}.levels.gz"
        if pkl.exists() and lev_file.exists():
            out = pickle.loads(pkl.read_bytes())
            note(f"[{i}/{len(plan.cells)}] {c['cell']}: kept from an earlier run")
        else:
            out = _scene_cell(c, sets[c["set"]], config=config, wc=wc, unc=unc, bars=bars, workers=workers, tilts=tilts,
                              peak=pk, scene_file=out_dir / "scene_sets" / f"{sets[c['set']].name()}.npz",
                              max_scenes=full.get("max_scenes"), clutter=list(full["clutter"]), full=True)
            write_gz_rows(lev_file, ["cell", "run_id", "level"] + list(out["level_cols"] or []), out.pop("level_rows"))
            out["level_rows"] = []
            pkl.write_bytes(pickle.dumps(out))
            r = out["row"]
            note(f"[{i}/{len(plan.cells)}] {c['cell']}: {r['scenes']} scenes, {r['scenes_failed']} failed, "
                 f"{r['wall_s']:.0f} s, {r['cpu_s_mean']:.1f} CPU-s per run, {r['label']}")
        cell_rows.append(out["row"])
        record_rows += out["records"]
        band_rows += out["bands"]
        tilt_rows += out["tilts"]
        all_runs += out["runs"]
        level_cols = level_cols or out["level_cols"]
        level_files.append(lev_file)
        per_cell[c["cell"]] = out["info"]

    # 3. the Chapman set
    chapman_rows: list[dict[str, Any]] = []
    for i, c in enumerate(plan.chapman, 1):
        pkl = done / f"{_safe(c['cell'])}.pkl"
        if pkl.exists():
            out = pickle.loads(pkl.read_bytes())
        else:
            out = _chapman_cell(c, config=config, wc=wc, unc=unc, bars=bars, workers=workers, ch=ch)
            pkl.write_bytes(pickle.dumps(out))
            note(f"[chapman {i}/{len(plan.chapman)}] {c['cell']}: {out['row']['runs']} runs, {out['row']['wall_s']:.0f} s, "
                 f"{out['row']['label']}")
        chapman_rows.append(out["row"])
        all_runs += out["runs"]

    # 4. the outputs
    outputs: list[Path] = []

    def put(fname: str, cols: list[str], rows: list[dict[str, Any]]) -> None:
        pth = out_dir / fname
        _write_csv(pth, cols, rows)
        outputs.append(pth)

    put("trade_space_cells.csv", list(cell_rows[0]) if cell_rows else [], cell_rows)
    put("trade_space_records.csv", sorted({k for r in record_rows for k in r}, key=lambda k: (k != "cell", k != "requirement", k)),
        record_rows)
    put("trade_space_bands.csv", list(band_rows[0]) if band_rows else [], band_rows)
    put("trade_space_tilt.csv", list(tilt_rows[0]) if tilt_rows else [], tilt_rows)
    o3 = o3_pairs(cell_rows)
    put("trade_space_o3.csv", list(o3[0]) if o3 else ["altitude_km"], o3)
    put("trade_space_chapman.csv", list(chapman_rows[0]) if chapman_rows else [], chapman_rows)
    put("trade_space_runs.csv", sorted({k for r in all_runs for k in r if k != "assessment"},
                                       key=lambda k: (k != "configuration", k != "run_id", k)),
        [{**r, "assessment": ""} for r in all_runs])
    pth = out_dir / "trade_space_levels.csv.gz"
    write_gz_rows(pth, ["cell", "run_id", "level"] + list(level_cols or []), [])      # the header, then the cells' own members
    with open(pth, "ab") as dst:
        for f in level_files:
            with open(f, "rb") as src:
                shutil.copyfileobj(src, dst)
    outputs.append(pth)
    failed = [r for r in all_runs if r.get("error")]
    pth = out_dir / "trade_space.json"
    pth.write_text(json.dumps({"trade_space": block, "subset": list(fe.SUBSET), "subset_sha256": fe.subset_hash(),
                               "groups": fe.GROUPS, "run_arithmetic": counts,
                               "scene_sets": {sc.name(): sc.describe() for sc in sets.values()}, "draw_s": draw_s,
                               "workers": workers, "tilts_deg": list(tilts), "reference_tilt_deg": DEFAULT_TILT_DEG,
                               "cells": per_cell}, indent=2, default=str), encoding="utf-8")
    outputs.append(pth)
    wall_all = time.perf_counter() - t0
    summary = _summary_full(cell_rows, chapman_rows, o3, sets, draw_s, workers, wall_all, counts)
    if failed:
        summary += (f"\n**{len(failed)} of {len(all_runs)} chain runs failed**, so the cells above are not a result.  "
                    f"First error: {failed[0]['configuration']} {failed[0]['run_id']}: {failed[0]['error']}\n")
    cpu_all = [float(r["cpu_s"]) for r in all_runs if r.get("cpu_s") not in (None, "")]
    metrics = {"n_cells": len(cell_rows), "n_chapman_cells": len(chapman_rows), "n_runs": len(all_runs),
               "n_runs_failed": len(failed), "cpu_s_per_run_mean": float(np.mean(cpu_all)) if cpu_all else float("nan"),
               "wall_s": wall_all}
    note(f"done: {len(all_runs)} runs, {len(failed)} failed, {wall_all / 3600:.2f} h")
    return StudyResult(outputs=outputs, summary=summary, metrics=metrics, exit_code=1 if failed else 0)


def _summary_full(cells: list[dict[str, Any]], chapman: list[dict[str, Any]], o3: list[dict[str, Any]], sets: dict[Any, Any],
                  draw_s: dict[str, float], workers: int, wall_s: float, counts: dict[str, int]) -> str:
    n_runs = sum(int(c["scenes"]) for c in cells) + sum(int(c["runs"]) for c in chapman)
    lines = [f"P3 full sweep: {len(cells)} cells on IRI scenes ({counts['crossed_iri']} crossed and {counts['slices']} slice runs "
             f"planned), {len(chapman)} Chapman cells, {n_runs} chain runs, {wall_s / 3600:.2f} h wall on {workers} workers "
             f"({sum(draw_s.values()) / 60:.0f} min of it scene draws).  SCI-05 and SCI-07 are scored in two steps (coverage of the "
             "orbit class, then the weighted share of the scenes that start); INS-10, SCI-01 and SCI-18 are logged.  The 1400 km "
             "cells carry the goal-altitude note.  SCI-23 is in scope in O2 cells only.", "",
             "| Cell | Label | Coverage | SCI-05 thr / goal | SCI-07 thr / goal | sigma no lateral m | sigma with lateral m | CPU-s/run |",
             "|---|---|---|---|---|---|---|---|"]
    for c in cells:
        lines.append(f"| {c['cell']} | {c['label']} | {_f(c['coverage'], 3)} | {_f(c['sci05_share_threshold'], 3)} / "
                     f"{_f(c['sci05_share_goal'], 3)} | {_f(c['sci07_share_threshold'], 3)} / {_f(c['sci07_share_goal'], 3)} | "
                     f"{_f(c['sigma_h_total_no_lateral_m'], 0)} | {_f(c['sigma_h_total_m'], 0)} | {_f(c['cpu_s_mean'], 1)} |")
    lines += ["", f"O3 pairs: {len(o3)}, of which {sum(1 for p in o3 if p['closes'])} close in both planes.", ""]
    return "\n".join(lines)


def _f(v: Any, nd: int = 2) -> str:
    try:
        x = float(v)
    except (TypeError, ValueError):
        return "-"
    return "-" if not math.isfinite(x) else f"{x:.{nd}f}"


def _summary_pilot(cells: list[dict[str, Any]], tilts: list[dict[str, Any]], sets: dict[Any, Any], draw_s: dict[str, float],
                   workers: int, wall_s: float) -> str:
    n_runs = sum(int(c["scenes"]) for c in cells)
    lines = [f"P2 pilot: {len(cells)} cells, {n_runs} chain runs of IRI scenes, {wall_s / 60:.1f} min wall on {workers} workers.  "
             "SCI-05 and SCI-07 are scored in two steps (coverage of the orbit class, then the weighted share of the scenes that "
             "start); INS-10, SCI-01 and SCI-18 are logged.  The sigma columns are the median over the retrieved points of the "
             "scenes that start.", "",
             "| Cell | Label | Coverage | SCI-05 thr / goal | SCI-07 thr / goal | Verdicts (05, 07) | sigma no lateral m | sigma with lateral m | CPU-s/run |",
             "|---|---|---|---|---|---|---|---|---|"]
    for c in cells:
        lines.append(f"| {c['cell']} | {c['label']} | {_f(c['coverage'], 3)} | {_f(c['sci05_share_threshold'], 3)} / "
                     f"{_f(c['sci05_share_goal'], 3)} | {_f(c['sci07_share_threshold'], 3)} / {_f(c['sci07_share_goal'], 3)} | "
                     f"{c['sci05_verdict']}, {c['sci07_verdict']} | {_f(c['sigma_h_total_no_lateral_m'], 0)} | "
                     f"{_f(c['sigma_h_total_m'], 0)} | {_f(c['cpu_s_mean'], 1)} |")
    lines += ["", "Scene sets (draw of "
              + ", ".join(f"{sc.name()}: {sc.n_finite} samples in {draw_s[sc.name()] / 60:.1f} min, coverage {sc.coverage:.4f}"
                          for sc in sets.values()) + ").", ""]
    return "\n".join(lines)
