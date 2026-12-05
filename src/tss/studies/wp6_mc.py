"""Layer: studies
WP: WP6
Claims: C2
Status: implemented
Requirements: SCI-18

WP6 Phase 1b, step 6: the full-chain Monte Carlo, and what the range calibration and the
starting-value findings mean for route two's difference of two heights.

(A) THE FULL-CHAIN MONTE CARLO
    Each Chapman profile is run through the whole chain (instrument, detector, tracker, inversion)
    with ``draws`` noise seeds, clutter on and off.  The spread over the draws of the retrieved
    height at a fixed plasma frequency is compared with the range term of the L4-level sigma model
    that ``with_uncertainty`` reports for each draw (the tracker's sigma, scaled by the calibration,
    with its lag-1 band), and with two simpler models: the tracker's sigma as it is, and the
    calibrated sigma without the band.  The starting-value error is the same in every draw (the
    truth does not change), so it is a fixed offset of each profile and not in the spread; it is
    reported beside, as the spread and the mean of the start's error over the draws.

(B) ROUTE TWO
    The sigma of the height of a reflection level at the calibrated range sigma, for the starting
    value known exactly, to 0.5 %, and as the tracker has it (the bound of half a step as a
    uniform distribution, and as one normal sigma), with the lag-1 band of the range errors and
    without it, and the vertical drift error ``sqrt(2) sigma_z / dt`` of two passes ``dt`` apart,
    ``dt`` of 1, 2, 4.4 and 8.7 minutes.  The two passes' errors are independent (``wp6_f0``).  The
    first table in ``wp6_f0`` took independent range errors; this one says whether that was
    optimistic or pessimistic.

RUNNING
-------
``tss study wp6_mc --out results/wp6_mc --strict`` (about 20 minutes on 17 workers: 1,200 chain
runs).  Options in the ``wp6_mc`` block: ``draws`` (100), ``profiles``, ``clutter``, ``workers``,
``calibration`` (``"default"`` or the path of another run's ``range_sigma.yaml``, for both parts).
"""

from __future__ import annotations

import csv
import json
import math
import os
import time
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path
from typing import Any

import numpy as np

from tss.studies import StudyResult, register_study

DRAW_SEED_BASE = 101
"""The first noise seed of the draws; the harness uses 1 to 5, so the draws are new realisations."""
DTS_S = (60.0, 120.0, 264.0, 522.0)
DEFAULTS: dict[str, Any] = {"draws": 100, "profiles": None, "clutter": ["off", "on"], "workers": None, "calibration": "default"}
UNCERTAINTY = {"calibration": "default", "jacobian_method": "frozen", "f0_method": "normal_quadrature"}
TRACKER_TYPICAL_SIGMA_M = 435.0
"""The tracker's typical per-sample sigma (median of the harness's clean samples), metres."""


def draw_seeds(n: int) -> list[int]:
    return [DRAW_SEED_BASE + i for i in range(int(n))]


def empirical_sigma(z: np.ndarray, *, min_draws: int = 8) -> np.ndarray:
    """Standard deviation over draws (rows) at each level (columns); NaN where fewer than ``min_draws`` are finite."""
    z = np.asarray(z, dtype=float)
    out = np.full(z.shape[1], np.nan)
    for k in range(z.shape[1]):
        col = z[:, k][np.isfinite(z[:, k])]
        if col.size >= min_draws:
            out[k] = float(np.std(col, ddof=1))
    return out


def split_error(e: np.ndarray, *, min_draws: int = 8) -> dict[str, float]:
    """Split the height error (draws in rows, levels in columns) into the part every draw repeats and the part that changes.

    ``repeatable_rms_m`` is the rms over levels of the mean error over draws, ``draw_rms_m`` the rms over
    levels of the spread over draws, and ``total_rms_m`` the rms of the error itself.  A level reached by
    fewer than ``min_draws`` draws is left out.
    """
    e = np.asarray(e, dtype=float)
    mean, var, sq = [], [], []
    for k in range(e.shape[1]):
        col = e[:, k][np.isfinite(e[:, k])]
        if col.size >= min_draws:
            mean.append(float(np.mean(col)))
            var.append(float(np.var(col, ddof=1)))
            sq.append(float(np.mean(col**2)))
    if not mean:
        nan = float("nan")
        return {"n_levels": 0, "repeatable_rms_m": nan, "draw_rms_m": nan, "total_rms_m": nan}
    return {"n_levels": len(mean), "repeatable_rms_m": float(np.sqrt(np.mean(np.square(mean)))),
            "draw_rms_m": float(np.sqrt(np.mean(var))), "total_rms_m": float(np.sqrt(np.mean(sq)))}


def compare_sigma(empirical: np.ndarray, model: np.ndarray) -> dict[str, float]:
    """The median ratio of the empirical to the model sigma and the share of levels within 20 %."""
    e, m = np.asarray(empirical, dtype=float), np.asarray(model, dtype=float)
    ok = np.isfinite(e) & np.isfinite(m) & (m > 0.0)
    if not np.any(ok):
        return {"n": 0, "median_ratio": float("nan"), "within_20": float("nan")}
    r = e[ok] / m[ok]
    return {"n": int(np.count_nonzero(ok)), "median_ratio": float(np.median(r)), "within_20": float(np.mean(np.abs(r - 1.0) <= 0.2))}


def drift_rows(sigma_z_m: dict[str, float], *, dts_s: tuple[float, ...] = DTS_S) -> list[dict[str, Any]]:
    return [{"case": c, "sigma_z_m": float(s), "dt_s": float(dt), "sigma_w_mps": math.sqrt(2.0) * float(s) / float(dt)}
            for c, s in sigma_z_m.items() for dt in dts_s]


# -- (A) the workers ---------------------------------------------------------------------


def extra_levels(res: Any, tiers: dict[str, Any], platform: Any) -> dict[str, np.ndarray]:
    """The range term under the two simpler models, per retrieved point."""
    from tss.l4_retrieval import error_budget as eb
    from tss.l4_retrieval import range_sigma as rs

    prof, ion = res.retrieved, res.ionogram
    n = int(np.asarray(prof.alt_m).size)
    if (prof.flags or {}).get("no_trace") or "uncertainty" not in (prof.flags or {}):
        return {"sigma_range_raw_m": np.full(n, np.nan), "sigma_range_norho_m": np.full(n, np.nan)}
    from tss.studies import wp6_campaign as wc

    cal = eb.resolve_calibration((wc._S.get("unc") or {}).get("calibration", "default"))
    norho = rs.RangeCalibration(cal.scale_by_class, cal.scale_by_group, cal.scale_global, cal.bias_by_group, 0.0, cal.provenance)
    out = {}
    for name, c in (("sigma_range_raw_m", None), ("sigma_range_norho_m", norho)):
        t = eb.covariance_terms(prof, ion, platform, l4=tiers["l4"], calibration=c, jacobian_method="frozen")
        out[name] = np.sqrt(np.clip(np.diag(t["range"]), 0.0, None))
    return out


def _height_at(pf: np.ndarray, alt: np.ndarray, f_req: np.ndarray) -> np.ndarray:
    """Linear interpolation of height in plasma frequency (the lamina law); NaN outside the span."""
    ok = np.isfinite(pf) & np.isfinite(alt)
    if np.count_nonzero(ok) < 3:
        return np.full(f_req.shape, np.nan)
    order = np.argsort(pf[ok])
    x, y = pf[ok][order], alt[ok][order]
    out = np.interp(f_req, x, y)
    out[(f_req < x[0]) | (f_req > x[-1])] = np.nan
    return out


def _sigma_at(pf: np.ndarray, sig: np.ndarray, f_req: np.ndarray) -> np.ndarray:
    ok = np.isfinite(pf) & np.isfinite(sig)
    if np.count_nonzero(ok) < 3:
        return np.full(f_req.shape, np.nan)
    order = np.argsort(pf[ok])
    return np.interp(f_req, pf[ok][order], sig[ok][order], left=np.nan, right=np.nan)


# -- (B) the workers ---------------------------------------------------------------------


def _route_job(args: tuple[Any, ...]) -> dict[str, Any]:
    from tss.l4_retrieval.range_sigma import RangeCalibration, load_calibration
    from tss.studies import base_config
    from tss.studies import wp6_uncertainty as wu

    name, treatment, rho, range_sigma = args
    config = base_config([])
    case = wu.chapman_case(name, config, "leo_500km_single")
    cal = RangeCalibration(scale_global=1.0, rho=float(rho), provenance={"study": "wp6_mc", "range_sigma_m": float(range_sigma)})
    kw: dict[str, Any] = {"true": {"method": "linear", "f0_frac": 0.0}, "0.5%": {"method": "normal_quadrature", "f0_frac": 0.005},
                          "uniform_bound": {"method": "uniform_quadrature", "f0_frac": 0.0},
                          "half_step_sigma": {"method": "normal_quadrature", "f0_frac": None}}[treatment]
    lv = wu.sigma_z_levels(case, range_sigma_m=float(range_sigma), calibration=cal, **kw)
    del load_calibration
    return {"case": name, "treatment": treatment, "rho": float(rho), "range_sigma_m": float(range_sigma),
            "median_total_m": float(np.median(lv["total"])), "median_range_m": float(np.median(lv["range"])),
            "median_f0_m": float(np.median(lv["f0"]))}


@register_study(
    "wp6_mc",
    description="WP6 Phase 1b: the full-chain Monte Carlo of the height sigma and the route-two consequence",
    work_packages=["WP6"],
    claims=["C2"],
    status="implemented",
    requirements=["SCI-18"],
)
def run(out_dir: Path, *, config: dict[str, Any], manifest: Any) -> StudyResult:
    from tss.l4_retrieval import range_sigma as rs
    from tss.studies import wp4_campaign as w
    from tss.studies import wp6_campaign as wc

    t0 = time.perf_counter()
    mopts = {**DEFAULTS, **dict(config.get("wp6_mc", {}) or {})}
    seeds = draw_seeds(int(mopts["draws"]))
    profiles = list(mopts["profiles"] or w.PROFILES)
    opts = {**wc.DEFAULTS, "profiles": profiles, "seeds": seeds, "clutter": list(mopts["clutter"]), "isis_sample": 0, "isis_indices": None,
            "uncertainty": {**UNCERTAINTY, "calibration": str(mopts["calibration"])},
            "levels_hook": "tss.studies.wp6_mc:extra_levels"}
    manifest.seeds = {**dict(getattr(manifest, "seeds", {}) or {}), "draw_seed_base": DRAW_SEED_BASE, "draws": int(mopts["draws"])}
    workers = int(mopts["workers"] or max((os.cpu_count() or 2) - 2, 1))
    wc._init(config, opts)
    jobs = wc.job_list(opts, 0)
    workers = max(1, min(workers, len(jobs)))
    results: dict[str, dict[str, Any]] = {}
    with ProcessPoolExecutor(max_workers=workers, initializer=wc._init, initargs=(config, opts)) as ex:
        futs = {ex.submit(wc.run_job, j): j for j in jobs}
        for fut in as_completed(futs):
            results[wc.run_id(futs[fut])] = fut.result()
    good = {k: v for k, v in results.items() if v["levels"] is not None and not v["run"].get("error")}
    lines = [f"{len(jobs)} chain runs ({len(jobs) - len(good)} failed): {len(profiles)} Chapman profiles, clutter {', '.join(mopts['clutter'])}, "
             f"{len(seeds)} noise seeds each (seeds {seeds[0]} to {seeds[-1]}), {(time.perf_counter() - t0) / 60:.1f} min wall on {workers} workers.", "",
             "## (A) The spread of the retrieved height over the draws, against the range term of the model", "",
             "Height at 12 plasma frequencies spanning the levels most draws reach.  Ratio is the empirical spread over the model sigma "
             "(median over the levels); within 20 % is the share of levels.  The models: `calibrated` is the one `with_uncertainty` reports "
             "(the tracker's sigma times the calibration table, with the lag-1 band); `no band` the same without the band; `tracker` the "
             "tracker's sigma as it is.", "",
             "| Profile | Clutter | Draws | Empirical spread, median (m) | Calibrated model (m) | Ratio | Within 20 % | No band: ratio | Tracker: ratio | "
             "Start error, mean over draws (steps) | Start error, spread over draws (steps) | Error repeated in every draw, rms (m) | "
             "Error that changes between draws, rms (m) | Total error, rms (m) |", "|---|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
    table: dict[str, Any] = {}
    rows_csv: list[dict[str, Any]] = []
    for p in profiles:
        for c in mopts["clutter"]:
            runs = [good[wc.run_id(("chapman", p, s, c))] for s in seeds if wc.run_id(("chapman", p, s, c)) in good]
            if len(runs) < 10:
                continue
            lows = np.array([np.nanmin(r["levels"]["plasma_freq_hz"]) for r in runs])
            highs = np.array([np.nanmax(r["levels"]["plasma_freq_hz"]) for r in runs])
            f_req = np.linspace(np.percentile(lows, 90), np.percentile(highs, 10), 12)
            if not np.all(np.isfinite(f_req)) or f_req[-1] <= f_req[0]:
                continue
            z = np.array([_height_at(r["levels"]["plasma_freq_hz"], r["levels"]["alt_m"], f_req) for r in runs])
            emp = empirical_sigma(z)
            err = np.array([_height_at(r["levels"]["plasma_freq_hz"], r["levels"]["height_error_m"], f_req) for r in runs])
            split = split_error(err)
            mods = {}
            for key in ("sigma_range_m", "sigma_range_norho_m", "sigma_range_raw_m"):
                s = np.array([_sigma_at(r["levels"]["plasma_freq_hz"], r["levels"][key], f_req) for r in runs])
                with np.errstate(invalid="ignore"):
                    mods[key] = np.sqrt(np.nanmean(s**2, axis=0))
            cmp_cal, cmp_norho, cmp_raw = (compare_sigma(emp, mods[k]) for k in ("sigma_range_m", "sigma_range_norho_m", "sigma_range_raw_m"))
            e_start = np.array([(r["run"]["f0_hz"] - r["run"]["fn_sat_true_hz"]) for r in runs])
            steps = np.array([wc_step(r) for r in runs])
            es = e_start / steps
            table[f"{p}|{c}"] = {"draws": len(runs), "empirical_median_m": float(np.nanmedian(emp)), "model_median_m": float(np.nanmedian(mods["sigma_range_m"])),
                                 "calibrated": cmp_cal, "no_band": cmp_norho, "tracker": cmp_raw, "error_split": split,
                                 "start_mean_steps": float(np.nanmean(es)), "start_sd_steps": float(np.nanstd(es))}
            lines.append(f"| {p} | {c} | {len(runs)} | {np.nanmedian(emp):.0f} | {np.nanmedian(mods['sigma_range_m']):.0f} | {cmp_cal['median_ratio']:.2f} | "
                         f"{100 * cmp_cal['within_20']:.0f} % | {cmp_norho['median_ratio']:.2f} | {cmp_raw['median_ratio']:.2f} | {np.nanmean(es):.2f} | {np.nanstd(es):.2f} | "
                         f"{split['repeatable_rms_m']:.0f} | {split['draw_rms_m']:.0f} | {split['total_rms_m']:.0f} |")
            for k, f in enumerate(f_req):
                rows_csv.append({"profile": p, "clutter": c, "f_hz": float(f), "empirical_m": float(emp[k]), "model_calibrated_m": float(mods["sigma_range_m"][k]),
                                 "model_no_band_m": float(mods["sigma_range_norho_m"][k]), "model_tracker_m": float(mods["sigma_range_raw_m"][k]),
                                 "mean_error_m": float(np.nanmean(err[:, k])) if np.isfinite(err[:, k]).any() else float("nan")})
    p_mc = out_dir / "wp6_mc_levels.csv"
    with p_mc.open("w", encoding="utf-8", newline="") as fh:
        wr = csv.DictWriter(fh, fieldnames=list(rows_csv[0]) if rows_csv else ["profile"])
        wr.writeheader()
        wr.writerows(rows_csv)

    # (B) ---------------------------------------------------------------------------------
    cal = rs.load_calibration(None if str(mopts["calibration"]) == "default" else mopts["calibration"])
    range_sigma = TRACKER_TYPICAL_SIGMA_M * float(cal.scale_by_group.get("clean", cal.scale_global))
    treatments = ("true", "0.5%", "uniform_bound", "half_step_sigma")
    rho_list = (0.0, float(cal.rho))
    jobs_b = [(p, t, r, range_sigma) for p in w.PROFILES for t in treatments for r in rho_list]
    with ProcessPoolExecutor(max_workers=min(workers, len(jobs_b))) as ex:
        out_b = list(ex.map(_route_job, jobs_b, chunksize=1))
    lines += ["", "## (B) What it means for route two", "",
              f"Sigma of the height of a reflection level at the calibrated range sigma ({range_sigma:.0f} m per sounding: the tracker's typical "
              f"{TRACKER_TYPICAL_SIGMA_M:.0f} m times the clean scale {cal.scale_by_group.get('clean', cal.scale_global):.2f}), the median over a Chapman "
              "profile's levels, then the median over the six profiles (range in brackets).  `vertical drift error` is sqrt(2) sigma_z / dt for two "
              "independent passes dt apart.  Start: `true` exact; `0.5%` a normal of 0.5 % of f0; `uniform_bound` the tracker's half-step bound as a uniform "
              "distribution; `half_step_sigma` that bound as one normal sigma; the last two cut off at the first sounding, by quadrature.", "",
              "| Start | Range band (lag-1) | sigma_z (m), median of profiles | range | " + " | ".join(f"sigma_w at {d / 60:.1f} min (m/s)" for d in DTS_S) + " |",
              "|---|---|---|---|" + "---|" * len(DTS_S)]
    route: dict[str, Any] = {}
    for t in treatments:
        for r in rho_list:
            sel = [o["median_total_m"] for o in out_b if o["treatment"] == t and o["rho"] == r]
            med = float(np.median(sel))
            route[f"{t}|{r:g}"] = {"median_m": med, "min_m": float(min(sel)), "max_m": float(max(sel)), "per_case": {o["case"]: o["median_total_m"] for o in out_b if o["treatment"] == t and o["rho"] == r}}
            lines.append(f"| {t} | {f'rho = {r:.2f}' if r else 'none'} | {med:.0f} | {min(sel):.0f} to {max(sel):.0f} | "
                         + " | ".join(f"{math.sqrt(2.0) * med / dt:.2f}" for dt in DTS_S) + " |")
    p_route = out_dir / "wp6_mc_route_two.csv"
    with p_route.open("w", encoding="utf-8", newline="") as fh:
        wr = csv.writer(fh)
        wr.writerow(["case", "start", "rho", "range_sigma_m", "sigma_z_median_m", "range_term_m", "f0_term_m"] + [f"sigma_w_{int(d)}s_mps" for d in DTS_S])
        for o in out_b:
            wr.writerow([o["case"], o["treatment"], o["rho"], o["range_sigma_m"], o["median_total_m"], o["median_range_m"], o["median_f0_m"],
                         *[math.sqrt(2.0) * o["median_total_m"] / d for d in DTS_S]])
    p_json = out_dir / "wp6_mc.json"
    p_json.write_text(json.dumps({"options": mopts, "range_sigma_m": range_sigma, "rho": cal.rho, "mc": table, "route_two": route}, indent=2, default=str), encoding="utf-8")
    return StudyResult(outputs=[p_mc, p_route, p_json], summary="\n".join(lines) + "\n", metrics={"mc": table, "route_two": route})


def wc_step(r: dict[str, Any]) -> float:
    """The local frequency step at a run's starting value (from the run's own sample frequencies, kept in the run row)."""
    return float(r["run"].get("step_hz", float("nan")))
