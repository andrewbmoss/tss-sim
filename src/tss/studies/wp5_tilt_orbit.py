"""Layer: studies
WP: WP5
Claims: C3
Status: implemented
Requirements: SCI-15

WP5 P4 step A1, orbit spot checks: the study ``wp5_tilt_orbit``.

``wp5_tilt_map`` is run on a straight track, as M3 is scored.  This study puts the tilted
plate on the orbit (Earth curvature and flattening, the platform's real motion) and compares
the drift route one reads with the straight-track bias law of ``c3_verify``.  Three orbit
scenes of ``wp5_route_one`` (``plasma_3MHz_mu0.5``, ``plasma_5MHz_mu0.5`` and
``plasma_10MHz_mu0.8``) are given a plate tilted along track, by default 1 degree, with the
analysis window centred on the platform's crossing of the plate's normal.

For each scene the study reports the drift error read noise free from the L1 record, and the
error with noise, the oscillator and the leakage residual at the link SNR (``joint_fading``
is the scored estimator), each over the straight-track bias.  The tier takes the scale height
from the scene's own profile (200 km); ``wp5_route_one`` also tries 100 and 300 km, and the
rows of those are kept in the echo file but not tabulated.

``tilt_deg = 0`` is the M3 orbit scene unchanged: the new parameter is additive.

RUNNING
-------
``tss study wp5_tilt_orbit --out results/wp5_tilt_orbit --strict``.  Parts are written as
each job ends, so a run that stops is resumed by the same command with the same ``--out``
from the same commit.  The ``wp5_tilt_orbit`` configuration block sets :class:`Settings`.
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
import time
from collections.abc import Mapping
from concurrent.futures import ProcessPoolExecutor
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import numpy as np

from tss.studies import StudyResult, register_study
from tss.studies import wp5_route_one as W

__all__ = [
    "ENVIRONMENTS",
    "Job",
    "Settings",
    "jobs",
    "orbit_table",
    "prepare",
    "run_job",
    "scene_id",
    "settings",
]

ENVIRONMENTS: tuple[str, ...] = W.ORBIT_ENVIRONMENTS
SCALE_HEIGHT_KM = 200.0  # the scene's own profile; the table uses these rows
Job = W.Job


@dataclass(frozen=True)
class Settings:
    """The study's numbers; the ``wp5_tilt_orbit`` configuration block overrides them."""

    seed: int = 20261202
    seeds: int = 20
    processes: int = 14
    environments: tuple[str, ...] = ENVIRONMENTS
    tilts_deg: tuple[float, ...] = (1.0,)
    tau_c_s: tuple[Any, ...] = (None, 0.5)
    levels: tuple[Any, ...] = ("link",)
    estimators: tuple[str, ...] = W.ESTIMATORS
    oscillator_main: float = 5.8e-8  # INS-26 threshold, as in wp5_route_one


def settings(config: Mapping[str, Any]) -> Settings:
    """:class:`Settings` from the study configuration."""
    given = dict(config.get("wp5_tilt_orbit", {}) or {})
    known = {f.name for f in dataclasses.fields(Settings)}
    unknown = set(given) - known
    if unknown:
        raise ValueError(f"unknown wp5_tilt_orbit keys {sorted(unknown)}")
    for key, value in given.items():
        if isinstance(getattr(Settings(), key), tuple) and isinstance(value, str):
            raise ValueError(f'wp5_tilt_orbit.{key} needs a JSON list, such as ["a"]')
        if isinstance(value, list):
            given[key] = tuple(value)
    if "levels" in given:
        given["levels"] = tuple(v if v == "link" else float(v) for v in given["levels"])
    if "tau_c_s" in given:
        given["tau_c_s"] = tuple(None if v in (None, "none") else float(v) for v in given["tau_c_s"])
    if "tilts_deg" in given:
        given["tilts_deg"] = tuple(float(v) for v in given["tilts_deg"])
    out = Settings(**given)
    bad = set(out.environments) - set(ENVIRONMENTS)
    if bad:
        raise ValueError(f"unknown orbit environments {sorted(bad)}")
    return out


def scene_id(environment: str, tilt_deg: float) -> str:
    """The id of an orbit scene, as ``wp5_route_one`` names its orbit scenes."""
    return f"O_{W.orbit_key(environment, tilt_deg)}"


def jobs(s: Settings) -> list[Job]:
    """Every job of the study."""
    return [Job("orbit", scene_id(env, a), n, tau_c_s=tau)
            for env in s.environments for a in s.tilts_deg for tau in s.tau_c_s for n in range(s.seeds)]


def _w_settings(s: Settings) -> W.Settings:
    return W.Settings(seed=s.seed, processes=s.processes, estimators=s.estimators,
                      oscillator_main=s.oscillator_main, orbit_levels=s.levels,
                      orbit_scale_heights_km=(SCALE_HEIGHT_KM,))


def prepare(sid: str, s: Settings) -> dict[str, Any]:
    """L1, the SNR reference and the noise-free drift error of one orbit scene."""
    from tss.l3_signal.drift import DriftProcessing

    got = W.prepare(f"orbit:{sid[2:]}", _w_settings(s))
    setup = got["setup"]
    prod = DriftProcessing(prior=W._prior("plasma", SCALE_HEIGHT_KM * 1e3, "assumed")).process_sequence(got["base"])
    if len(prod.echo_id):
        j = int(np.argmax(prod.flags["detection"]["excess_db"]))
        err = float(prod.products["drift_mps"][j]) - float(setup.truth_mps)
    else:
        err = math.nan
    return {**got, "noise_free_err_mps": err}


def run_job(job: Job, s: Settings, cache: Mapping[str, Any]) -> list[dict[str, Any]]:
    """The rows of one job (``wp5_route_one``'s orbit rows, at the scene's own scale height)."""
    key = f"orbit:{job.scene_id[2:]}"
    rows = W.run_job(job, _w_settings(s), {key: cache[job.scene_id]})
    return [r for r in rows if float(r["h_assumed_km"]) == SCALE_HEIGHT_KM]


# ---------------------------------------------------------------------------
# The table
# ---------------------------------------------------------------------------


def orbit_table(rows: list[Mapping[str, Any]], noise_free: Mapping[str, float]) -> list[dict[str, Any]]:
    """One row per scene, fading, level and estimator: the error over the straight-track bias."""
    groups: dict[tuple[Any, ...], list[Mapping[str, Any]]] = {}
    for r in rows:
        tau = r["tau_c_s"]
        tau = "none" if isinstance(tau, float) and math.isnan(tau) else float(tau)
        groups.setdefault((r["scene_id"], tau, str(r["level_db"]), r["estimator"]), []).append(r)
    out: list[dict[str, Any]] = []
    for (sid, tau, level, est), group in sorted(groups.items(), key=lambda kv: tuple(map(str, kv[0]))):
        mine = [r for r in group if r["facet_echo"]]
        ok = [r for r in mine if r["formed"]]
        env, tilt = W.parse_orbit_key(sid[2:])
        err = np.array([r["err_mps"] for r in ok], dtype=float)
        bias = float(np.mean([r["bias_mps"] for r in ok])) if ok else math.nan
        nf = float(noise_free.get(sid, math.nan))
        out.append({
            "environment": env, "tilt_deg": tilt, "tau_c_s": tau, "level_db": level, "estimator": est,
            "n": len(mine), "formed": len(ok), "availability": len(ok) / len(mine) if mine else math.nan,
            "straight_bias_mps": bias, "mean_err_mps": float(err.mean()) if err.size else math.nan,
            "mean_err_over_bias": float(err.mean()) / bias if err.size and bias else math.nan,
            "rms_mps": float(np.sqrt(np.mean(err**2))) if err.size else math.nan,
            "sd_mps": float(err.std(ddof=1)) if err.size > 1 else math.nan,
            "noise_free_err_mps": nf, "noise_free_over_bias": nf / bias if bias else math.nan})
    return out


def _fmt(x: Any, spec: str = ".2f") -> str:
    if isinstance(x, float):
        return "-" if math.isnan(x) else format(x, spec)
    return str(x)


def _report(table: list[dict[str, Any]], s: Settings, failed: list[str]) -> tuple[str, dict[str, Any]]:
    scored = [r for r in table if r["estimator"] == "joint_fading" and r["tau_c_s"] == "none"]
    ratios = [r["noise_free_over_bias"] for r in scored if not math.isnan(r["noise_free_over_bias"])]
    lines = ["# wp5_tilt_orbit: tilted plates on the orbit", "",
             f"Seeds per case {s.seeds}; tilts {list(s.tilts_deg)} deg; link SNR.  Error over the "
             "straight-track bias law of c3_verify.", "",
             "| scene | tilt deg | tau_c s | estimator | formed | straight bias m/s | noise-free err m/s "
             "| noise-free / bias | mean err m/s | mean / bias | RMS m/s |",
             "|---|---|---|---|---|---|---|---|---|---|---|"]
    for r in table:
        lines.append(f"| {r['environment']} | {_fmt(r['tilt_deg'], 'g')} | {r['tau_c_s']} | {r['estimator']} | "
                     f"{r['formed']}/{r['n']} | {_fmt(r['straight_bias_mps'], '.1f')} | "
                     f"{_fmt(r['noise_free_err_mps'], '.1f')} | {_fmt(r['noise_free_over_bias'], '.3f')} | "
                     f"{_fmt(r['mean_err_mps'], '.1f')} | {_fmt(r['mean_err_over_bias'], '.3f')} | "
                     f"{_fmt(r['rms_mps'], '.1f')} |")
    metrics = {"rows": len(table), "jobs_failed": len(failed),
               "noise_free_over_bias_range": [min(ratios), max(ratios)] if ratios else None}
    return "\n".join(lines) + "\n", metrics


# ---------------------------------------------------------------------------
# The run
# ---------------------------------------------------------------------------


def _worker_prepare(args: tuple[str, Settings, Path]) -> str:
    sid, s, path = args
    if not path.exists():
        tmp = path.with_suffix(".tmp")
        tmp.write_bytes(pickle.dumps(prepare(sid, s)))
        os.replace(tmp, path)
    return sid


def _cache_path(folder: Path, sid: str) -> Path:
    return folder / (sid + ".pkl")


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
    "wp5_tilt_orbit",
    description="WP5 P4 A1: tilted plates on the orbit against the straight-track bias law",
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
    meta = out_dir / "parts_meta_tilt_orbit.json"
    wanted = json.loads(json.dumps({k: v for k, v in dataclasses.asdict(s).items() if k != "processes"},
                                   default=str))
    if meta.exists() and json.loads(meta.read_text(encoding="utf-8")) != wanted:
        raise RuntimeError(f"{out_dir} holds parts made with other wp5_tilt_orbit settings; choose a new --out")
    W._write_json(meta, wanted)
    work = jobs(s)
    manifest.seeds.update({"study": s.seed, "seeds_per_case": s.seeds})
    todo = [j for j in work if not (parts / W._file_name(j)).exists()]
    for name in ("OMP_NUM_THREADS", "MKL_NUM_THREADS", "OPENBLAS_NUM_THREADS", "NUMEXPR_NUM_THREADS"):
        os.environ[name] = "1"
    pool = (ProcessPoolExecutor(s.processes, mp_context=multiprocessing.get_context("spawn"))
            if s.processes > 1 else None)
    started = time.time()
    failed: list[str] = []
    try:
        scenes = list(dict.fromkeys(j.scene_id for j in work))  # every scene, for the noise-free reads
        for sid in W._map(pool, _worker_prepare, [(i, s, _cache_path(cache_dir, i)) for i in scenes]):
            print(f"prepared {sid} [{time.time() - started:.0f} s]", flush=True)
        order = sorted(range(len(todo)), key=lambda i: (todo[i].seed, todo[i].job_id))
        args = [(todo[i], s, cache_dir, parts / W._file_name(todo[i])) for i in order]
        clock = time.time()
        for n, (job_id, seconds, error) in enumerate(W._map(pool, _worker_job, args), start=1):
            if error:
                failed.append(f"{job_id}: {error}")
                print(f"FAILED {job_id}: {error}", flush=True)
            if n % 5 == 0 or n == len(args) or n <= 3 or error:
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
    noise_free = {sid: pickle.loads(_cache_path(cache_dir, sid).read_bytes())["noise_free_err_mps"]
                  for sid in dict.fromkeys(j.scene_id for j in work)}
    table = orbit_table(rows, noise_free)
    text, metrics = _report(table, s, failed)
    echo_path = out_dir / "wp5_tilt_orbit_echoes.csv.gz"
    with gzip.open(echo_path, "wt", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=list(W.ROW_FIELDS))
        writer.writeheader()
        writer.writerows(rows)
    table_path = out_dir / "orbit_tilt.csv"
    _write_csv(table_path, table)
    json_path = out_dir / "wp5_tilt_orbit.json"
    json_path.write_text(json.dumps({"settings": dataclasses.asdict(s), "metrics": metrics, "failed": failed,
                                     "noise_free_err_mps": noise_free, "jobs": len(work),
                                     "wall_s_this_run": time.time() - started}, indent=2, default=str),
                         encoding="utf-8")
    return StudyResult(outputs=[echo_path, table_path, json_path], summary=text, metrics=metrics,
                       exit_code=1 if failed else 0)
