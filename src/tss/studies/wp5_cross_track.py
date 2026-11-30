"""Layer: studies
WP: WP5
Claims: C3
Status: implemented
Requirements: SCI-15

WP5 P4 step A2: the cross-track null at signal level, the study ``wp5_cross_track``.

A single pass over a facet cannot recover the facet's tilt across the track (TV
``sec:c3cross``), so route one reads the same drift whatever that tilt is, if the drift
tier is blind to it.  This study shows whether it is.  It runs three plasma facets as 3-D
plates (``plate_model: 3d``, a 2 km by 2 km rectangle on the flat model's sphere of 1e15
m) with a cross-track tilt of 0, 0.1, 0.3, 1 and 3 degrees, alone and with 0.5 degrees
along track, through L1, the bare receiver and the drift tier.  A null stated from the 2-D
plate would only repeat the model's own assumption, which is why the plate is 3-D.

THE BLOCKS
----------
``free``
    One noise-free sequence per scene, every estimator.  The drift error, the slope ratio
    and the flags are deterministic, so their change with the cross-track tilt is the
    sensitivity of the sequence.
``link``
    The same scenes at the link budget's own SNR, with the thermal noise and the
    oscillator at the INS-26 threshold, ``seeds`` draws each.  The shift of the mean error
    is given with its standard error, so a null reads as a shift inside it.

THE TABLE
---------
``cross_track.csv`` has one row per point, along-track tilt, cross-track tilt, estimator and
level.  ``shift_mps`` is the mean error less that of the same facet with no cross-track
tilt, ``shift_per_deg_mps`` its ratio to the cross-track tilt, and ``sensitivity_ratio``
that ratio over the along-track sensitivity (the shift per degree of along-track tilt at
zero cross-track tilt, which is the bias law).  The plan expects the ratio near zero.  If
it is not, that is the result.

RUNNING
-------
``tss study wp5_cross_track --out results/wp5_cross_track --strict``, resumed by the same
command, as ``wp5_tilt_map``.  The ``wp5_cross_track`` configuration block sets
:class:`Settings`' fields (``--set wp5_cross_track.seeds=5``; lists as JSON).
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
from tss.studies import wp5_tilt_map as T

__all__ = [
    "BLOCKS",
    "Job",
    "Settings",
    "cross_table",
    "jobs",
    "parse_scene_id",
    "prepare",
    "run_job",
    "scene_id",
    "setup",
    "settings",
]

BLOCKS = ("free", "link")
DRIFT_MPS = T.DRIFT_MPS
PLATE_M = 2.0e3

Job = W.Job


@dataclass(frozen=True)
class Settings:
    """The study's numbers; the ``wp5_cross_track`` configuration block overrides them."""

    seed: int = 20261201
    seeds: int = 50
    processes: int = 14
    blocks: tuple[str, ...] = BLOCKS
    points: tuple[tuple[float, float], ...] = ((3.0, 0.5), (5.0, 0.5), (10.0, 0.5))
    along_deg: tuple[float, ...] = (0.0, 0.5)
    cross_deg: tuple[float, ...] = (0.0, 0.1, 0.3, 1.0, 3.0)
    tau_c_s: tuple[Any, ...] = (None,)
    levels: tuple[Any, ...] = ("link",)
    estimators: tuple[str, ...] = ("joint_fading",)
    free_estimators: tuple[str, ...] = W.ESTIMATORS
    oscillator_main: float = 5.8e-8  # INS-26 threshold, as in wp5_route_one


def settings(config: Mapping[str, Any]) -> Settings:
    """:class:`Settings` from the study configuration."""
    given = dict(config.get("wp5_cross_track", {}) or {})
    known = {f.name for f in dataclasses.fields(Settings)}
    unknown = set(given) - known
    if unknown:
        raise ValueError(f"unknown wp5_cross_track keys {sorted(unknown)}")
    for key, value in given.items():
        if isinstance(getattr(Settings(), key), tuple) and isinstance(value, str):
            raise ValueError(f'wp5_cross_track.{key} needs a JSON list, such as ["a"]')
        if isinstance(value, list):
            given[key] = tuple(value)
    if "levels" in given:
        given["levels"] = tuple(v if v == "link" else float(v) for v in given["levels"])
    if "tau_c_s" in given:
        given["tau_c_s"] = tuple(None if v in (None, "none") else float(v) for v in given["tau_c_s"])
    if "points" in given:
        given["points"] = tuple((float(f), float(m)) for f, m in given["points"])
    for key in ("along_deg", "cross_deg"):
        if key in given:
            given[key] = tuple(float(v) for v in given[key])
    out = Settings(**given)
    bad = set(out.blocks) - set(BLOCKS)
    if bad:
        raise ValueError(f"unknown blocks {sorted(bad)}")
    return out


# ---------------------------------------------------------------------------
# Scenes and jobs
# ---------------------------------------------------------------------------

_ID = re.compile(r"^X_plasma_(?P<f>[0-9.]+)MHz_mu(?P<mu>[0-9.]+)_a(?P<a>[0-9.]+)_c(?P<c>[0-9.]+)_v25$")


def scene_id(f_mhz: float, mu_f: float, along_deg: float, cross_deg: float) -> str:
    return f"X_plasma_{f_mhz:g}MHz_mu{mu_f:g}_a{along_deg:g}_c{cross_deg:g}_v25"


def parse_scene_id(sid: str) -> tuple[float, float, float, float]:
    """(frequency MHz, mu_f, along-track tilt deg, cross-track tilt deg) of a scene made by :func:`scene_id`."""
    m = _ID.match(sid)
    if not m:
        raise ValueError(f"{sid!r} is not a wp5_cross_track scene")
    return float(m["f"]), float(m["mu"]), float(m["a"]), float(m["c"])


def setup(f_mhz: float, mu_f: float, along_deg: float, cross_deg: float) -> W.Setup:
    """The scene of one case: ``wp5_tilt_map``'s 2 km facet as a 3-D plate with a cross-track tilt."""
    base = W.scene_setup(T.scene(f_mhz, mu_f, along_deg))
    facet = {**base.facet, "width_m": PLATE_M, "cross_tilt_deg": float(cross_deg)}
    return dataclasses.replace(base, scene_id=scene_id(f_mhz, mu_f, along_deg, cross_deg), group="X_cross_track",
                               facet=facet, l1_kwargs={**base.l1_kwargs, "plate_model": "3d"})


def jobs(s: Settings) -> list[Job]:
    """Every job of the study, in block order."""
    cases = [(f, m, a, c) for f, m in s.points for a in s.along_deg for c in s.cross_deg]
    out: list[Job] = []
    if "free" in s.blocks:
        out += [Job("free", scene_id(*case)) for case in cases]
    if "link" in s.blocks:
        out += [Job("link", scene_id(*case), n, tau_c_s=tau) for case in cases for tau in s.tau_c_s
                for n in range(s.seeds)]
    return out


def _w_settings(s: Settings, estimators: tuple[str, ...] | None = None) -> W.Settings:
    return W.Settings(seed=s.seed, processes=s.processes, oscillator_main=s.oscillator_main, levels=s.levels,
                      estimators=s.estimators if estimators is None else estimators)


def needed_scene_ids(work: list[Job]) -> list[str]:
    """The scenes the jobs read, each prepared once."""
    return list(dict.fromkeys(j.scene_id for j in work))


def prepare(sid: str, s: Settings) -> dict[str, Any]:
    """L1 and the SNR reference of one scene."""
    return W._reference(W._straight(setup(*parse_scene_id(sid))), _w_settings(s))


def run_job(job: Job, s: Settings, cache: Mapping[str, Any]) -> list[dict[str, Any]]:
    """The rows of one job, in ``wp5_route_one``'s format with this study's block name."""
    got = cache[job.scene_id]
    if job.block == "free":
        ws = _w_settings(s, s.free_estimators)
        rows = W._rows(job, ws, got, got["base"], "none", "none", [(math.nan, W._prior("plasma"))], math.nan)
    else:
        wjob = W.Job("monte_carlo", job.scene_id, job.seed, tau_c_s=job.tau_c_s)
        rows = W.run_job(wjob, _w_settings(s), {f"straight:{job.scene_id}": got})
    return [{**r, "block": job.block} for r in rows]


# ---------------------------------------------------------------------------
# The table
# ---------------------------------------------------------------------------


def _group(rows: list[Mapping[str, Any]]) -> dict[tuple[Any, ...], dict[tuple[float, float], list[Mapping[str, Any]]]]:
    out: dict[tuple[Any, ...], dict[tuple[float, float], list[Mapping[str, Any]]]] = {}
    for r in rows:
        f, m, a, c = parse_scene_id(r["scene_id"])
        tau = r["tau_c_s"]
        key = (f, m, r["estimator"], str(r["level_db"]),
               "none" if isinstance(tau, float) and math.isnan(tau) else float(tau))
        out.setdefault(key, {}).setdefault((a, c), []).append(r)
    return out


def _stats(group: list[Mapping[str, Any]]) -> dict[str, Any]:
    mine = [r for r in group if r["facet_echo"]]
    ok = [r for r in mine if r["formed"]]
    err = np.array([r["err_mps"] for r in ok], dtype=float)
    slope = np.array([r["slope_ratio"] for r in ok], dtype=float)
    snr = np.array([r["snr_db"] for r in mine], dtype=float)
    return {
        "n": len(mine), "formed": len(ok), "availability": len(ok) / len(mine) if mine else math.nan,
        "mean_err_mps": float(err.mean()) if err.size else math.nan,
        "sd_err_mps": float(err.std(ddof=1)) if err.size > 1 else math.nan,
        "rms_mps": float(np.sqrt(np.mean(err**2))) if err.size else math.nan,
        "slope_ratio_mean": float(np.nanmean(slope)) if slope.size and np.isfinite(slope).any() else math.nan,
        "declined_share": float(np.mean(["DECLINED" in r["flags"] for r in mine])) if mine else math.nan,
        "snr_db_median": float(np.nanmedian(snr)) if snr.size and np.isfinite(snr).any() else math.nan,
    }


def cross_table(rows: list[Mapping[str, Any]]) -> list[dict[str, Any]]:
    """One row per point, tilts, estimator and level, with the shift against no cross-track tilt."""
    out: list[dict[str, Any]] = []
    for (f, m, est, level, tau), cases in _group(rows).items():
        stats = {case: _stats(g) for case, g in cases.items()}
        along_values = sorted({a for a, _ in stats if a != 0.0})
        a_ref = along_values[0] if along_values else None
        sens = math.nan
        if a_ref is not None and (0.0, 0.0) in stats and (a_ref, 0.0) in stats:
            sens = (stats[(a_ref, 0.0)]["mean_err_mps"] - stats[(0.0, 0.0)]["mean_err_mps"]) / a_ref
        for (a, c), st in sorted(stats.items()):
            zero = stats.get((a, 0.0))
            shift = st["mean_err_mps"] - zero["mean_err_mps"] if zero else math.nan
            se = math.nan
            if zero and c != 0.0 and st["formed"] > 1 and zero["formed"] > 1:
                se = math.sqrt(st["sd_err_mps"] ** 2 / st["formed"] + zero["sd_err_mps"] ** 2 / zero["formed"])
            per_deg = shift / c if c else math.nan
            out.append({"f_mhz": f, "mu_f": m, "estimator": est, "level_db": level, "tau_c_s": tau,
                        "along_deg": a, "cross_deg": c, **st, "shift_mps": shift, "shift_se_mps": se,
                        "shift_per_deg_mps": per_deg, "along_sensitivity_mps_per_deg": sens,
                        "sensitivity_ratio": per_deg / sens if c and sens else math.nan})
    return sorted(out, key=lambda r: (r["level_db"], r["estimator"], r["f_mhz"], r["along_deg"], r["cross_deg"]))


def _fmt(x: Any, spec: str = ".3f") -> str:
    return T._fmt(x, spec)


def _report(rows: list[dict[str, Any]], table: list[dict[str, Any]], s: Settings,
            failed: list[str]) -> tuple[str, dict[str, Any]]:
    lines = ["# wp5_cross_track: the cross-track null at signal level", "",
             f"{len(rows)} rows; {s.seeds} seeds per case at the link SNR.  Definitions in the module "
             "`tss.studies.wp5_cross_track`; every row in `wp5_cross_track_echoes.csv.gz`."]
    metrics: dict[str, Any] = {"rows": len(rows), "jobs_failed": len(failed), "seeds": s.seeds}
    head = ("| MHz | mu_f | along deg | cross deg | formed | mean error | shift | shift se | shift per deg | "
            "ratio to along | slope ratio | declined | SNR dB |")
    for est in dict.fromkeys(t["estimator"] for t in table):
        for level in dict.fromkeys(t["level_db"] for t in table):
            sel = [t for t in table if t["estimator"] == est and t["level_db"] == level]
            if not sel:
                continue
            lines += ["", f"## {est}, SNR per sweep {level}", "", head, "|" + "---|" * 13]
            for t in sel:
                lines.append("| " + " | ".join([
                    f"{t['f_mhz']:g}", f"{t['mu_f']:g}", f"{t['along_deg']:g}", f"{t['cross_deg']:g}",
                    f"{t['formed']}/{t['n']}", _fmt(t["mean_err_mps"]), _fmt(t["shift_mps"]),
                    _fmt(t["shift_se_mps"]), _fmt(t["shift_per_deg_mps"]), _fmt(t["sensitivity_ratio"], ".4f"),
                    _fmt(t["slope_ratio_mean"]), _fmt(t["declined_share"], ".1%"),
                    _fmt(t["snr_db_median"], ".1f")]) + " |")
    for level in ("none", "link"):
        for est in ("joint_fading", "joint", "pinned"):
            sel = [t for t in table if t["level_db"] == level and t["estimator"] == est and t["cross_deg"] > 0
                   and math.isfinite(t["shift_per_deg_mps"])]
            if sel:
                metrics[f"{est}_{level}_max_abs_shift_per_deg_mps"] = float(max(abs(t["shift_per_deg_mps"]) for t in sel))
                ratios = [abs(t["sensitivity_ratio"]) for t in sel if math.isfinite(t["sensitivity_ratio"])]
                if ratios:
                    metrics[f"{est}_{level}_max_abs_sensitivity_ratio"] = float(max(ratios))
    if failed:
        lines += ["", "## Failed jobs", ""] + [f"- {f}" for f in failed]
    return "\n".join(lines) + "\n", metrics


# ---------------------------------------------------------------------------
# The run
# ---------------------------------------------------------------------------


def _cache_path(folder: Path, sid: str) -> Path:
    return folder / (sid + ".pkl")


def _worker_prepare(args: tuple[str, Settings, Path]) -> str:
    sid, s, path = args
    if not path.exists():
        tmp = path.with_suffix(".tmp")
        tmp.write_bytes(pickle.dumps(prepare(sid, s)))
        os.replace(tmp, path)
    return sid


def _worker_job(args: tuple[Job, Settings, Path, Path]) -> tuple[str, float, str]:
    job, s, cache_dir, part = args
    t0 = time.time()
    try:
        cache = {job.scene_id: pickle.loads(_cache_path(cache_dir, job.scene_id).read_bytes())}
        W._write_json(part, run_job(job, s, cache))
    except Exception as exc:  # noqa: BLE001 - one job's failure must not lose the others; it is reported
        return job.job_id, time.time() - t0, f"{type(exc).__name__}: {exc}"
    return job.job_id, time.time() - t0, ""


@register_study(
    "wp5_cross_track",
    description="WP5 P4 A2: the cross-track null at signal level, with a 3-D plate",
    work_packages=["WP5"],
    claims=["C3"],
    status="implemented",
    requirements=["SCI-15"],
)
def run(out_dir: Path, *, config: dict[str, Any], manifest: Any) -> StudyResult:
    from tss.provenance import git_state

    s = settings(config)
    out_dir = Path(out_dir)
    parts, cache_dir = out_dir / "parts", out_dir / "cache"
    for folder in (parts, cache_dir):
        folder.mkdir(parents=True, exist_ok=True)
    W._check_parts(out_dir, str(git_state().get("commit")), _w_settings(s))
    meta = out_dir / "parts_meta_cross_track.json"
    wanted = json.loads(json.dumps({k: v for k, v in dataclasses.asdict(s).items() if k != "processes"},
                                   default=str))
    if meta.exists() and json.loads(meta.read_text(encoding="utf-8")) != wanted:
        raise RuntimeError(f"{out_dir} holds parts made with other wp5_cross_track settings; choose a new --out")
    W._write_json(meta, wanted)
    work = jobs(s)
    manifest.seeds.update({"study": s.seed, "seeds_per_case": s.seeds})
    todo = [j for j in work if not (parts / W._file_name(j)).exists()]
    # One BLAS thread per spawned worker, as in wp5_tilt_map.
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
    table = cross_table(rows)
    text, metrics = _report(rows, table, s, failed)
    echo_path = out_dir / "wp5_cross_track_echoes.csv.gz"
    with gzip.open(echo_path, "wt", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=list(W.ROW_FIELDS))
        writer.writeheader()
        writer.writerows(rows)
    table_path = out_dir / "cross_track.csv"
    T._write_csv(table_path, table)
    json_path = out_dir / "wp5_cross_track.json"
    json_path.write_text(json.dumps({"settings": dataclasses.asdict(s), "metrics": metrics, "failed": failed,
                                     "jobs": len(work), "wall_s_this_run": time.time() - started},
                                    indent=2, default=str), encoding="utf-8")
    return StudyResult(outputs=[echo_path, table_path, json_path], summary=text, metrics=metrics,
                       exit_code=1 if failed else 0)

