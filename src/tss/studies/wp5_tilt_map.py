"""Layer: studies
WP: WP5
Claims: C3
Status: implemented
Requirements: SCI-15, INS-26

WP5 P4 step A1: the tilt map at signal level, the study ``wp5_tilt_map``.

``route_one_tilt_map`` gives the facet tilt route one tolerates from the closed form of
the bias, ``v_s mu_f sin(a) / mu_sat``, and the parameter-level random budget (TV Table
``c3tiltallow``).  This study measures both through L1, L2 and the drift tier with noise,
fading, the oscillator and the leakage residual (the chain of ``wp5_route_one``, whose
helpers it uses), at the 11 points of that table (its mu_f = 0.2 rows at 0.25, see ``POINTS``).

THE BLOCKS
----------
``sigma``
    Each point at zero tilt, with no fading and Rayleigh specular fading at 0.1, 0.5 and
    1.0 s, at 10 dB per sweep and at the link budget's own SNR.  This gives the random
    error and the availability (the share of facet echoes that form a drift).
``tilt``
    Each point tilted 0.3, 1 and 3 degrees along track, at the link SNR, without fading
    and at 0.5 s.  This checks the bias law with noise and fading, and the predicted error
    in quadrature with the random error.

THE TABLE
---------
``tilt_allowance.csv`` has one row per point, fading, level and estimator.  The random
error is taken three ways, all measured at zero tilt: the RMS error with the outliers in
it (the strict reading; an outlier is an error beyond three Cramer-Rao bounds, as in the
M3 scoring), the RMS without them, and the 68th percentile of the absolute error.  Each
is combined with the bias as the TV does, by linear sum, and in quadrature, which is how
a measured RMS error combines.  Allowances are given for the SCI-15 goal (50 m/s) and
threshold (100 m/s).  Every row carries the availability and the outlier share, since a
tolerable tilt for a facet that route one declines most of the time must say so.
``tilt_check.csv`` compares the tilted runs with the bias law and with the predicted RMS.

The estimators are those of ``wp5_route_one``; ``joint_fading`` is the one M3 scores.  No
tier default changes in this study.  Straight track, as M3 is scored; the reference
profile (``f_N,sat`` 1.5 MHz, scale height 200 km) and a 2 km facet drifting 25 m/s.

RUNNING
-------
``tss study wp5_tilt_map --out results/wp5_tilt_map --strict``.  Every job writes
``parts/<job>.json`` as it ends, so a run that stops is resumed by the same command with
the same ``--out`` from the same commit.  The ``wp5_tilt_map`` configuration block
(``--set wp5_tilt_map.seeds=3``; lists as JSON) sets :class:`Settings`' fields.
"""

from __future__ import annotations

import csv
import dataclasses
import gzip
import json
import math
import multiprocessing
import os
import pickle
import re
import time
from collections.abc import Mapping
from concurrent.futures import ProcessPoolExecutor
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import numpy as np

from tss.studies import StudyResult, register_study
from tss.studies import wp5_route_one as W
from tss.studies.route_one_tilt_map import (
    PROFILES,
    SCI15,
    max_doppler_hz,
    nyquist_tilt_deg,
    tilt_allowance_deg,
    vertical_group_path_m,
)
from tss.studies.wp5_campaign import Scene

__all__ = [
    "BLOCKS",
    "POINTS",
    "Job",
    "Settings",
    "allowance_deg",
    "allowance_table",
    "jobs",
    "parse_scene_id",
    "prepare",
    "run_job",
    "scene",
    "settings",
    "sigma_stats",
    "tilt_check",
]

BLOCKS = ("sigma", "tilt")
#: (sounding frequency in MHz, index at the facet) of TV Table c3tiltallow, with the table's
#: mu_f = 0.2 rows taken at 0.25.  The plate model refuses a plate within mu^2 = 0.05 of its
#: reflection level (``plate_echo``), which is mu_f = 0.224, so the nearest index it can
#: simulate is used.  The closed-form table keeps 0.2.
POINTS: tuple[tuple[float, float], ...] = (
    (3.0, 0.8), (3.0, 0.5), (3.0, 0.25),
    (5.0, 0.8), (5.0, 0.5), (5.0, 0.25),
    (10.0, 0.8), (10.0, 0.5), (10.0, 0.25),
    (20.0, 0.8), (20.0, 0.5),
)
DRIFT_MPS = 25.0
PROFILE = PROFILES["ref_1p5MHz"]
OUTLIER_BOUNDS = 3.0  # an error beyond this many Cramer-Rao bounds is an outlier (M3's definition)

Job = W.Job


@dataclass(frozen=True)
class Settings:
    """The study's numbers; the ``wp5_tilt_map`` configuration block overrides them."""

    seed: int = 20261130
    seeds: int = 100
    tilt_seeds: int = 50
    processes: int = 14
    blocks: tuple[str, ...] = BLOCKS
    points: tuple[tuple[float, float], ...] = POINTS
    tilts_deg: tuple[float, ...] = (0.3, 1.0, 3.0)
    tau_c_s: tuple[Any, ...] = (None, 0.1, 0.5, 1.0)
    tilt_tau_c_s: tuple[Any, ...] = (None, 0.5)
    levels: tuple[Any, ...] = (10.0, "link")
    tilt_levels: tuple[Any, ...] = ("link",)
    estimators: tuple[str, ...] = W.ESTIMATORS
    oscillator_main: float = 5.8e-8  # INS-26 threshold, as in wp5_route_one


def settings(config: Mapping[str, Any]) -> Settings:
    """:class:`Settings` from the study configuration."""
    given = dict(config.get("wp5_tilt_map", {}) or {})
    known = {f.name for f in dataclasses.fields(Settings)}
    unknown = set(given) - known
    if unknown:
        raise ValueError(f"unknown wp5_tilt_map keys {sorted(unknown)}")
    for key, value in given.items():
        if isinstance(getattr(Settings(), key), tuple) and isinstance(value, str):
            raise ValueError(f'wp5_tilt_map.{key} needs a JSON list, such as ["a"]')
        if isinstance(value, list):
            given[key] = tuple(value)
    for key in ("levels", "tilt_levels"):
        if key in given:
            given[key] = tuple(v if v == "link" else float(v) for v in given[key])
    for key in ("tau_c_s", "tilt_tau_c_s"):
        if key in given:
            given[key] = tuple(None if v in (None, "none") else float(v) for v in given[key])
    if "points" in given:
        given["points"] = tuple((float(f), float(m)) for f, m in given["points"])
    if "tilts_deg" in given:
        given["tilts_deg"] = tuple(float(v) for v in given["tilts_deg"])
    out = Settings(**given)
    bad = set(out.blocks) - set(BLOCKS)
    if bad:
        raise ValueError(f"unknown blocks {sorted(bad)}")
    return out


# ---------------------------------------------------------------------------
# Scenes and jobs
# ---------------------------------------------------------------------------

_ID = re.compile(r"^T_plasma_(?P<f>[0-9.]+)MHz_mu(?P<mu>[0-9.]+)_t(?P<t>[0-9.]+)_v25$")


def scene(f_mhz: float, mu_f: float, tilt_deg: float) -> Scene:
    """The campaign scene of one map point: a 2 km plasma facet drifting 25 m/s, tilted along track."""
    return Scene(
        scene_id=f"T_plasma_{f_mhz:g}MHz_mu{mu_f:g}_t{tilt_deg:g}_v25", group="T_tilt_map",
        echo_class_truth="compact_facet", medium="plasma", f_mhz=float(f_mhz),
        environment=f"plasma_{f_mhz:g}MHz_mu{mu_f:g}", tilt_deg=float(tilt_deg), drift_mps=DRIFT_MPS,
        mu_facet=float(mu_f))


def parse_scene_id(scene_id: str) -> tuple[float, float, float]:
    """(frequency MHz, mu_f, tilt deg) of a scene made by :func:`scene`."""
    m = _ID.match(scene_id)
    if not m:
        raise ValueError(f"{scene_id!r} is not a wp5_tilt_map scene")
    return float(m["f"]), float(m["mu"]), float(m["t"])


def jobs(s: Settings) -> list[Job]:
    """Every job of the study, in block order."""
    out: list[Job] = []
    if "sigma" in s.blocks:
        out += [Job("sigma", scene(f, m, 0.0).scene_id, n, tau_c_s=tau)
                for f, m in s.points for tau in s.tau_c_s for n in range(s.seeds)]
    if "tilt" in s.blocks:
        out += [Job("tilt", scene(f, m, a).scene_id, n, tau_c_s=tau)
                for f, m in s.points for a in s.tilts_deg for tau in s.tilt_tau_c_s
                for n in range(s.tilt_seeds)]
    return out


def _w_settings(s: Settings, levels: tuple[Any, ...] | None = None) -> W.Settings:
    return W.Settings(seed=s.seed, processes=s.processes, estimators=s.estimators,
                      oscillator_main=s.oscillator_main,
                      levels=s.levels if levels is None else levels)


def needed_scene_ids(work: list[Job]) -> list[str]:
    """The scenes the jobs read, each prepared once."""
    return list(dict.fromkeys(j.scene_id for j in work))


def prepare(scene_id: str, s: Settings) -> dict[str, Any]:
    """L1 and the SNR reference of one scene."""
    f, m, a = parse_scene_id(scene_id)
    return W._reference(W._straight(W.scene_setup(scene(f, m, a))), _w_settings(s))


def run_job(job: Job, s: Settings, cache: Mapping[str, Any]) -> list[dict[str, Any]]:
    """The rows of one job (``wp5_route_one``'s rows, with this study's block name)."""
    levels = s.levels if job.block == "sigma" else s.tilt_levels
    ws = _w_settings(s, levels)
    wjob = W.Job("monte_carlo", job.scene_id, job.seed, tau_c_s=job.tau_c_s)
    rows = W.run_job(wjob, ws, {f"straight:{job.scene_id}": cache[job.scene_id]})
    return [{**r, "block": job.block} for r in rows]


# ---------------------------------------------------------------------------
# The table
# ---------------------------------------------------------------------------


def allowance_deg(limit_mps: float, sigma_mps: float, *, mu_f: float, mu_sat: float, linear: bool) -> float:
    """Largest tilt whose bias, with the random error ``sigma``, stays within ``limit`` (route_one_tilt_map's rule)."""
    return tilt_allowance_deg(limit_mps, sigma_mps, mu_f, mu_sat, linear=linear)


def sigma_stats(rows: list[Mapping[str, Any]], *, bound_mps: float) -> dict[str, float]:
    """The random error of one group of zero-tilt rows: availability, RMS, RMS without outliers, 68th percentile."""
    mine = [r for r in rows if r["facet_echo"]]
    err = np.array([r["err_mps"] for r in mine if r["formed"]], dtype=float)
    n = len(mine)
    nan = math.nan
    inlier = err[np.abs(err) <= OUTLIER_BOUNDS * bound_mps] if math.isfinite(bound_mps) else err
    return {
        "n": n, "formed": int(err.size), "availability": err.size / n if n else nan,
        "rms_mps": float(np.sqrt(np.mean(err**2))) if err.size else nan,
        "rms_inlier_mps": float(np.sqrt(np.mean(inlier**2))) if inlier.size else nan,
        "p68_abs_mps": float(np.percentile(np.abs(err), 68)) if err.size else nan,
        "outlier_share": (float(np.mean(np.abs(err) > OUTLIER_BOUNDS * bound_mps))
                          if err.size and math.isfinite(bound_mps) else nan),
        "bound_mps": float(bound_mps),
    }


def _key(r: Mapping[str, Any]) -> tuple[Any, ...]:
    f, m, a = parse_scene_id(r["scene_id"])
    tau = r["tau_c_s"]
    return (f, m, "none" if isinstance(tau, float) and math.isnan(tau) else float(tau),
            str(r["level_db"]), r["estimator"]), a


def _by_group(rows: list[Mapping[str, Any]]) -> dict[tuple[Any, ...], dict[float, list[Mapping[str, Any]]]]:
    out: dict[tuple[Any, ...], dict[float, list[Mapping[str, Any]]]] = {}
    for r in rows:
        key, a = _key(r)
        out.setdefault(key, {}).setdefault(a, []).append(r)
    return out


def tilt_check(rows: list[Mapping[str, Any]]) -> list[dict[str, Any]]:
    """The tilted runs against the bias law and the predicted RMS (bias in quadrature with sigma)."""
    out: list[dict[str, Any]] = []
    for key, by_tilt in _by_group(rows).items():
        zero = by_tilt.get(0.0)
        for a, group in sorted(by_tilt.items()):
            if a == 0.0 or not zero:
                continue
            mine = [r for r in group if r["facet_echo"]]
            ok = [r for r in mine if r["formed"]]
            if not ok:
                continue
            err = np.array([r["err_mps"] for r in ok], dtype=float)
            bias = float(np.mean([r["bias_mps"] for r in ok]))
            s0 = sigma_stats(zero, bound_mps=math.nan)
            out.append({
                "f_mhz": key[0], "mu_f": key[1], "tau_c_s": key[2], "level_db": key[3], "estimator": key[4],
                "tilt_deg": a, "n": len(mine), "formed": len(ok), "availability": len(ok) / len(mine),
                "predicted_bias_mps": bias, "mean_err_mps": float(err.mean()),
                "mean_err_over_bias": float(err.mean()) / bias if bias else math.nan,
                "rms_mps": float(np.sqrt(np.mean(err**2))),
                "predicted_rms_mps": math.hypot(bias, s0["rms_mps"]),
                "sigma0_rms_mps": s0["rms_mps"],
                "aliased": max_doppler_hz(key[0] * 1e6, float(ok[0]["mu_sat"]), a, float(ok[0]["p_group_m"]))
                >= W.REPETITION_HZ / 2,
            })
    return out


def allowance_table(rows: list[Mapping[str, Any]]) -> list[dict[str, Any]]:
    """One row per point, fading, level and estimator, from the zero-tilt rows."""
    zero_rows = [r for r in rows if parse_scene_id(r["scene_id"])[2] == 0.0]
    summary = W.summarise([dict(r) for r in zero_rows])
    bound = {(s["scene_id"], str(s["level_db"]), s["tau_c_s"], s["estimator"]): s["bound_mps"] for s in summary}
    out: list[dict[str, Any]] = []
    for key, by_tilt in _by_group(zero_rows).items():
        group = by_tilt[0.0]
        f, m, tau, level, est = key
        sid = group[0]["scene_id"]
        tau_key = "none" if tau == "none" else tau
        stats = sigma_stats(group, bound_mps=bound.get((sid, level, tau_key, est), math.nan))
        mu_s = float(np.sqrt(PROFILE.mu_squared(f * 1e6, 0.0)))
        depth = PROFILE.depth_for_mu(f * 1e6, m)
        pg = vertical_group_path_m(PROFILE, f * 1e6, depth)
        row: dict[str, Any] = {
            "f_mhz": f, "mu_f": m, "mu_sat": mu_s, "depth_km": depth / 1e3, "p_prime_km": pg / 1e3,
            "tau_c_s": tau, "level_db": level, "estimator": est, **stats,
            "nyquist_tilt_deg": nyquist_tilt_deg(f * 1e6, mu_s, pg)}
        for lname, limit in SCI15.items():
            for comb, linear in (("rss", False), ("lin", True)):
                for case, sigma in (("rms", stats["rms_mps"]), ("inlier", stats["rms_inlier_mps"]),
                                    ("p68", stats["p68_abs_mps"])):
                    row[f"allow_{lname}_{comb}_{case}_deg"] = allowance_deg(
                        limit, sigma, mu_f=m, mu_sat=mu_s, linear=linear)
        out.append(row)
    return sorted(out, key=lambda r: (r["estimator"], r["f_mhz"], -r["mu_f"], str(r["tau_c_s"]), str(r["level_db"])))


def _fmt(x: Any, spec: str = ".2f") -> str:
    if isinstance(x, float):
        return "-" if math.isnan(x) else format(x, spec)
    return str(x)


def _report(rows: list[dict[str, Any]], table: list[dict[str, Any]], check: list[dict[str, Any]],
            s: Settings, failed: list[str]) -> tuple[str, dict[str, Any]]:
    lines = ["# wp5_tilt_map: the tilt map at signal level", "",
             f"{len(rows)} rows; seeds per case {s.seeds} (zero tilt) and {s.tilt_seeds} (tilted).  "
             "Definitions in the module `tss.studies.wp5_tilt_map`; every row in "
             "`wp5_tilt_map_echoes.csv.gz`."]
    metrics: dict[str, Any] = {"rows": len(rows), "jobs_failed": len(failed), "seeds": s.seeds,
                               "tilt_seeds": s.tilt_seeds}
    for est in ("joint_fading", "joint", "pinned"):
        for level in dict.fromkeys(t["level_db"] for t in table):
            sel = [t for t in table if t["estimator"] == est and t["level_db"] == level]
            if not sel:
                continue
            lines += ["", f"## {est}, SNR per sweep {level}", "",
                      "| MHz | mu_f | tau_c s | formed | sigma rms | sigma no outliers | outliers | goal rss rms | "
                      "goal rss no outliers | goal lin rms | thr rss rms | thr lin rms | Nyquist |",
                      "|" + "---|" * 13]
            for t in sel:
                lines.append("| " + " | ".join([
                    f"{t['f_mhz']:g}", f"{t['mu_f']:g}", str(t["tau_c_s"]),
                    f"{t['formed']}/{t['n']}", _fmt(t["rms_mps"], ".1f"), _fmt(t["rms_inlier_mps"], ".1f"),
                    _fmt(t["outlier_share"], ".1%"), _fmt(t["allow_goal_rss_rms_deg"]),
                    _fmt(t["allow_goal_rss_inlier_deg"]), _fmt(t["allow_goal_lin_rms_deg"]),
                    _fmt(t["allow_threshold_rss_rms_deg"]), _fmt(t["allow_threshold_lin_rms_deg"]),
                    _fmt(t["nyquist_tilt_deg"], ".1f")]) + " |")
    if check:
        lines += ["", "## Tilted runs against the bias law", "",
                  "| MHz | mu_f | tau_c s | level | estimator | tilt deg | formed | predicted bias | mean error | "
                  "ratio | RMS | predicted RMS | aliased |", "|" + "---|" * 13]
        for c in check:
            lines.append("| " + " | ".join([
                f"{c['f_mhz']:g}", f"{c['mu_f']:g}", str(c["tau_c_s"]), str(c["level_db"]), c["estimator"],
                f"{c['tilt_deg']:g}", f"{c['formed']}/{c['n']}", _fmt(c["predicted_bias_mps"], ".1f"),
                _fmt(c["mean_err_mps"], ".1f"), _fmt(c["mean_err_over_bias"], ".3f"), _fmt(c["rms_mps"], ".1f"),
                _fmt(c["predicted_rms_mps"], ".1f"), str(c["aliased"])]) + " |")
        ratios = [c["mean_err_over_bias"] for c in check if c["estimator"] == "joint_fading"
                  and c["formed"] >= 10 and not c["aliased"] and math.isfinite(c["mean_err_over_bias"])]
        if ratios:
            metrics["joint_fading_mean_err_over_bias_range"] = [float(min(ratios)), float(max(ratios))]
    if failed:
        lines += ["", "## Failed jobs", ""] + [f"- {f}" for f in failed]
    return "\n".join(lines) + "\n", metrics


# ---------------------------------------------------------------------------
# The run
# ---------------------------------------------------------------------------


def _worker_prepare(args: tuple[str, Settings, Path]) -> str:
    scene_id, s, path = args
    if not path.exists():
        tmp = path.with_suffix(".tmp")
        tmp.write_bytes(pickle.dumps(prepare(scene_id, s)))
        os.replace(tmp, path)
    return scene_id


def _cache_path(folder: Path, scene_id: str) -> Path:
    return folder / (scene_id + ".pkl")


def _worker_job(args: tuple[Job, Settings, Path, Path]) -> tuple[str, float, str]:
    job, s, cache_dir, part = args
    t0 = time.time()
    try:
        cache = {job.scene_id: pickle.loads(_cache_path(cache_dir, job.scene_id).read_bytes())}
        W._write_json(part, run_job(job, s, cache))
    except Exception as exc:  # noqa: BLE001 - one job's failure must not lose the others; it is reported
        return job.job_id, time.time() - t0, f"{type(exc).__name__}: {exc}"
    return job.job_id, time.time() - t0, ""


def _write_csv(path: Path, rows: list[dict[str, Any]]) -> None:
    with open(path, "w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=list(rows[0]) if rows else ["empty"])
        writer.writeheader()
        writer.writerows(rows)


@register_study(
    "wp5_tilt_map",
    description="WP5 P4 A1: the tilt map at signal level, with noise, fading, oscillator and leakage",
    work_packages=["WP5"],
    claims=["C3"],
    status="implemented",
    requirements=["SCI-15", "INS-26"],
)
def run(out_dir: Path, *, config: dict[str, Any], manifest: Any) -> StudyResult:
    from tss.provenance import git_state

    s = settings(config)
    out_dir = Path(out_dir)
    parts, cache_dir = out_dir / "parts", out_dir / "cache"
    for folder in (parts, cache_dir):
        folder.mkdir(parents=True, exist_ok=True)
    W._check_parts(out_dir, str(git_state().get("commit")), _w_settings(s))
    # The parts check above sees only the shared settings; this study's own go in a second file.
    meta = out_dir / "parts_meta_tilt_map.json"
    wanted = json.loads(json.dumps({k: v for k, v in dataclasses.asdict(s).items() if k != "processes"},
                                   default=str))
    if meta.exists() and json.loads(meta.read_text(encoding="utf-8")) != wanted:
        raise RuntimeError(f"{out_dir} holds parts made with other wp5_tilt_map settings; choose a new --out")
    W._write_json(meta, wanted)
    work = jobs(s)
    manifest.seeds.update({"study": s.seed, "seeds_per_case": s.seeds, "tilt_seeds_per_case": s.tilt_seeds})
    todo = [j for j in work if not (parts / W._file_name(j)).exists()]
    # One BLAS thread per worker.  The workers are spawned (a fresh interpreter reads these variables when numpy
    # loads), because a forked worker keeps the parent's thread pool.  On a 4-CPU machine 14 workers with 7 BLAS
    # threads each ran about 60 times slower than the same jobs with one thread.
    for name in ("OMP_NUM_THREADS", "MKL_NUM_THREADS", "OPENBLAS_NUM_THREADS", "NUMEXPR_NUM_THREADS"):
        os.environ[name] = "1"
    pool = (ProcessPoolExecutor(s.processes, mp_context=multiprocessing.get_context("spawn"))
            if s.processes > 1 else None)
    started = time.time()
    failed: list[str] = []
    try:
        for sid in W._map(pool, _worker_prepare, [(i, s, _cache_path(cache_dir, i)) for i in needed_scene_ids(todo)]):
            print(f"prepared {sid} [{time.time() - started:.0f} s]", flush=True)
        order = sorted(range(len(todo)), key=lambda i: (todo[i].seed, todo[i].block, todo[i].job_id))
        args = [(todo[i], s, cache_dir, parts / W._file_name(todo[i])) for i in order]
        clock = time.time()
        for n, (job_id, seconds, error) in enumerate(W._map(pool, _worker_job, args), start=1):
            if error:
                failed.append(f"{job_id}: {error}")
                print(f"FAILED {job_id}: {error}", flush=True)
            if n % 20 == 0 or n == len(args) or n <= 3 or error:
                W._write_json(out_dir / "progress.json", {
                    "done": n, "of": len(args), "failed": len(failed), "elapsed_s": time.time() - clock,
                    "remaining_s_by_rate": (time.time() - clock) / n * (len(args) - n), "last_job_s": seconds})
    finally:
        if pool is not None:
            pool.shutdown(cancel_futures=True)

    rows: list[dict[str, Any]] = []
    for job in work:
        part = parts / W._file_name(job)
        if part.exists():
            rows += json.loads(part.read_text(encoding="utf-8"))
    table, check = allowance_table(rows), tilt_check(rows)
    text, metrics = _report(rows, table, check, s, failed)
    echo_path = out_dir / "wp5_tilt_map_echoes.csv.gz"
    with gzip.open(echo_path, "wt", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=list(W.ROW_FIELDS))
        writer.writeheader()
        writer.writerows(rows)
    allow_path, check_path = out_dir / "tilt_allowance.csv", out_dir / "tilt_check.csv"
    _write_csv(allow_path, table)
    _write_csv(check_path, check)
    json_path = out_dir / "wp5_tilt_map.json"
    json_path.write_text(json.dumps({"settings": dataclasses.asdict(s), "metrics": metrics, "failed": failed,
                                     "jobs": len(work), "wall_s_this_run": time.time() - started},
                                    indent=2, default=str), encoding="utf-8")
    return StudyResult(outputs=[echo_path, allow_path, check_path, json_path], summary=text, metrics=metrics,
                       exit_code=1 if failed else 0)
