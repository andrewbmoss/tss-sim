"""Layer: studies
WP: WP5
Claims: C3
Status: implemented
Requirements: SCI-15

WP5 P4 step B1: the rough patch and the halo with fading, the study ``wp5_halo_fading``.

M3 (``docs/drift-tier.md`` sections 14 and 16) found that a randomly phased patch passes route one's
compact-facet test about half the time and that a halo 10 dB under the facet moves the drift by 15 to 60 m/s,
and that no rule separates them.  This study adds what M3 left out and tests a flag for it:

* the facet's own Rayleigh fading together with the halo (the M3 halo block had none), at 0.1, 0.5 and 1.0 s,
* a halo that rises and falls with the pass (``halo: {follow: true}`` in ``l1/facet``; the M3 halo's power is
  constant), and
* the flag ``ROUGH_PATCH_SUSPECT`` of the drift tier (:class:`tss.l3_signal.drift.RoughPatchRule`; decision D4,
  Andrew, 2026-12-01: a flag, not a rejection, so availability and the M3 numbers do not change).

THE CASES
---------
The plasma 5 MHz facet of the M3 halo block (``wp5_route_one.HALO_SCENE``, 2 km, 25 m/s) with no halo (``none``,
the true reflector, for the false-flag rate), and halos of 2 facet lengths at K = 10, 3 and 0 (the patch alone),
each with a constant power (``K10``, ``K3``, ``K0``, the M3 halo) and rising and falling with the pass (``K10f``,
``K3f``, ``K0f``).  A new halo each seed, the same draw for a constant halo and its following twin.  The true
reflector is received without fading and at Rayleigh fading times of 0.1, 0.5 and 1.0 s, a halo case without
fading and at 0.5 s (not at K = 0, which has no facet to fade), each at 10 dB per sweep and at the link budget's SNR
(30 dB at this scene).  The cost is L2: about 110 s of CPU for each fading time and level of a halo draw, because
its 201 echoes are summed in every sweep, against 4 s for the L1 run and 1 to 3 s for the tier.

THE FLAG AND ITS THRESHOLDS
---------------------------
The tier records two shares of the peak's power for each echo, away from the peak and at the window's ends, with
the noise taken out (:func:`tss.l3_signal.drift.rough_patch_measures`), so one threshold serves every SNR.  The
study records them with the flag rule in record-only mode.  :func:`calibrate` sets the thresholds on the
calibration seeds (the first ``calibration_seeds`` of each case) from the true reflector alone, at every fading
time and level: each measure's threshold is the quantile that lets ``false_flag_share`` / 2 of its formed drifts
through.  :func:`flag_table` then applies the rule and reports the flag share and what is left of the error, for
the calibration seeds and for the held-out seeds, which set nothing.

RUNNING
-------
``tss study wp5_halo_fading --out results/wp5_halo_fading --strict``.  Each job writes ``parts/<job>.json`` as it
ends, so a run that stops is resumed by the same command with the same ``--out`` from the same commit.  The
``wp5_halo_fading`` configuration block (``--set wp5_halo_fading.seeds=4``; lists as JSON) sets
:class:`Settings`' fields.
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
from collections.abc import Mapping, Sequence
from concurrent.futures import ProcessPoolExecutor
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import numpy as np

from tss.l3_signal.drift import RoughPatchRule
from tss.studies import StudyResult, register_study
from tss.studies import wp5_route_one as W
from tss.studies.jobs import resume_key
from tss.studies.route_one_tilt_map import SCI15

__all__ = [
    "CASES",
    "EXTRAS",
    "ROW_FIELDS",
    "Job",
    "RoughPatchRule",
    "Settings",
    "calibrate",
    "fading_times",
    "flag_table",
    "jobs",
    "run_job",
    "settings",
]

#: case name: (K, follows the pass).  K = None is no halo, K = 0 the patch alone.
CASES: dict[str, tuple[float | None, bool]] = {
    "none": (None, False),
    "K10": (10.0, False), "K3": (3.0, False), "K0": (0.0, False),
    "K10f": (10.0, True), "K3f": (3.0, True), "K0f": (0.0, True),
}
EXTRAS = ("rough_far_fraction", "rough_edge_fraction")
ROW_FIELDS = (*W.ROW_FIELDS, *EXTRAS)
WRONG_MPS = SCI15["goal"]  # a drift this far off is wrong at the SCI-15 goal

Job = W.Job


@dataclass(frozen=True)
class Settings:
    """The study's numbers; the ``wp5_halo_fading`` configuration block overrides them."""

    seed: int = 20261201
    seeds: int = 100  # of the true reflector (``none``), which is cheap; the first ``calibration_seeds`` set the rule
    rough_seeds: int = 50  # of each halo case, all held out: the rule never sees them
    calibration_seeds: int = 50
    processes: int = 14
    cases: tuple[str, ...] = tuple(CASES)
    halo_ratios: tuple[float, ...] = (2.0,)
    halo_points: int = 200
    tau_c_s: tuple[Any, ...] = (None, 0.1, 0.5, 1.0)  # of the true reflector
    halo_tau_c_s: tuple[Any, ...] = (None, 0.5)  # of the halo cases: each is about 110 s of L2 per level
    levels: tuple[Any, ...] = (10.0, "link")
    estimators: tuple[str, ...] = W.ESTIMATORS
    oscillator_main: float = 5.8e-8  # INS-26 threshold, as in wp5_route_one
    false_flag_share: float = 0.05  # of the true reflector's drifts, at both measures together


def settings(config: Mapping[str, Any]) -> Settings:
    """:class:`Settings` from the study configuration."""
    given = dict(config.get("wp5_halo_fading", {}) or {})
    known = {f.name for f in dataclasses.fields(Settings)}
    unknown = set(given) - known
    if unknown:
        raise ValueError(f"unknown wp5_halo_fading keys {sorted(unknown)}")
    for key, value in given.items():
        if isinstance(getattr(Settings(), key), tuple) and isinstance(value, str):
            raise ValueError(f'wp5_halo_fading.{key} needs a JSON list, such as ["a"]')
        if isinstance(value, list):
            given[key] = tuple(value)
    if "levels" in given:
        given["levels"] = tuple(v if v == "link" else float(v) for v in given["levels"])
    for key in ("tau_c_s", "halo_tau_c_s"):
        if key in given:
            given[key] = tuple(None if v in (None, "none") else float(v) for v in given[key])
    if "halo_ratios" in given:
        given["halo_ratios"] = tuple(float(v) for v in given["halo_ratios"])
        if not given["halo_ratios"]:
            raise ValueError("wp5_halo_fading.halo_ratios needs at least one length")
    out = Settings(**given)
    bad = set(out.cases) - set(CASES)
    if bad:
        raise ValueError(f"unknown cases {sorted(bad)}")
    return out


def jobs(s: Settings) -> list[Job]:
    """One job per case, halo length and seed: one L1 run, every fading time and level taken from it."""
    out: list[Job] = []
    for case in s.cases:
        k, _ = CASES[case]
        ratios = (None,) if k is None else s.halo_ratios[:1] if k == 0.0 else s.halo_ratios
        n_seeds = s.seeds if k is None else s.rough_seeds
        out += [Job("halo", W.HALO_SCENE, n, halo=case, halo_ratio=r) for r in ratios for n in range(n_seeds)]
    return out


def fading_times(s: Settings, case: str) -> tuple[Any, ...]:
    """The facet's fading times of a case: the patch alone has no facet to fade."""
    k = CASES[case][0]
    return (None,) if k == 0.0 else s.tau_c_s if k is None else s.halo_tau_c_s


def _w_settings(s: Settings) -> W.Settings:
    return W.Settings(seed=s.seed, processes=s.processes, estimators=s.estimators,
                      oscillator_main=s.oscillator_main, halo_levels=s.levels, halo_points=s.halo_points)


def run_job(job: Job, s: Settings, cache: Mapping[str, Any]) -> list[dict[str, Any]]:
    """The rows of one job: one L1 run, then L2 and the tier at each fading time and level."""
    ws = _w_settings(s)
    cached = cache[f"straight:{W.HALO_SCENE}"]
    k, follow = CASES[job.halo]
    got = cached
    if k is not None:
        # The same scatterers for a constant halo and its following twin: the draw is keyed on K, not on the case.
        halo = {"k": k, "ratio": job.halo_ratio, "n_points": s.halo_points,
                "seed": W._seed(ws, "halo", k, job.halo_ratio, job.seed)}
        if follow:
            halo["follow"] = True
        run = W._straight(dataclasses.replace(cached["setup"], facet={**cached["setup"].facet, "halo": halo}))
        got = {**cached, "echoes": run["echoes"], "base": run["base"]}
    tier = {"rough_patch": RoughPatchRule.record_only()}
    rows: list[dict[str, Any]] = []
    for tau in fading_times(s, job.halo):
        rows += W._receive_rows(dataclasses.replace(job, tau_c_s=tau), ws, got, tier=tier, extras=EXTRAS)
    return rows


# ---------------------------------------------------------------------------
# Thresholds and the table
# ---------------------------------------------------------------------------


def _is_nan(x: Any) -> bool:
    return isinstance(x, float) and math.isnan(x)


def _facet_rows(rows: Sequence[Mapping[str, Any]], estimator: str) -> list[Mapping[str, Any]]:
    return [r for r in rows if r["facet_echo"] and r["estimator"] == estimator]


def calibrate(rows: Sequence[Mapping[str, Any]], *, calibration_seeds: int, false_flag_share: float = 0.05,
              estimator: str = "joint_fading") -> RoughPatchRule:
    """The rule from the true reflector's calibration seeds: each measure lets ``share / 2`` of its drifts pass."""
    clean = [r for r in _facet_rows(rows, estimator)
             if r["halo"] == "none" and r["formed"] and r["seed"] < calibration_seeds]
    out = {}
    for name, key in (("far_max", "rough_far_fraction"), ("edge_max", "rough_edge_fraction")):
        v = np.array([float(r[key]) for r in clean], dtype=float)
        v = v[np.isfinite(v)]
        if not v.size:
            raise ValueError(f"no calibration drift of the true reflector has {key}")
        out[name] = max(float(np.quantile(v, 1.0 - 0.5 * false_flag_share)), 0.0)
    return RoughPatchRule(**out)


def flag_table(rows: Sequence[Mapping[str, Any]], rule: RoughPatchRule, *, calibration_seeds: int,
               estimator: str = "joint_fading") -> list[dict[str, Any]]:
    """One row per case, halo length, fading time, level and seed set (calibration or held out)."""
    groups: dict[tuple, list[Mapping[str, Any]]] = {}
    for r in _facet_rows(rows, estimator):
        tau = "none" if _is_nan(r["tau_c_s"]) else float(r["tau_c_s"])
        length = math.nan if _is_nan(r["halo_ratio"]) else float(r["halo_ratio"])
        # The rule is set on the true reflector's first seeds; every halo case is held out.
        which = "calibration" if r["halo"] == "none" and r["seed"] < calibration_seeds else "held_out"
        groups.setdefault((r["halo"], length, tau, str(r["level_db"]), which), []).append(r)
    out = []
    for (case, length, tau, level, which), sel in sorted(groups.items(), key=lambda kv: tuple(map(str, kv[0]))):
        formed = [r for r in sel if r["formed"]]
        flagged = [r for r in formed if rule.suspect(float(r["rough_far_fraction"]), float(r["rough_edge_fraction"]))]
        flagged_ids = {id(r) for r in flagged}
        kept = [r for r in formed if id(r) not in flagged_ids]
        err = np.array([r["err_mps"] for r in formed], dtype=float)
        kept_err = np.array([r["err_mps"] for r in kept], dtype=float)
        wrong = np.abs(err) > WRONG_MPS
        wrong_kept = np.abs(kept_err) > WRONG_MPS
        out.append({
            "halo": case, "halo_ratio": length, "tau_c_s": tau, "level_db": level, "set": which,
            "n": len(sel), "formed": len(formed), "availability": len(formed) / len(sel),
            "flagged": len(flagged), "n_unflagged": len(kept),
            "flag_share": len(flagged) / len(formed) if formed else math.nan,
            "wrong_share": float(wrong.mean()) if err.size else math.nan,
            "wrong_unflagged_share": float(wrong_kept.sum() / err.size) if err.size else math.nan,
            "rms_err_mps": float(np.sqrt(np.mean(err**2))) if err.size else math.nan,
            "rms_err_unflagged_mps": float(np.sqrt(np.mean(kept_err**2))) if kept_err.size else math.nan,
            "median_abs_err_mps": float(np.median(np.abs(err))) if err.size else math.nan,
            "median_abs_err_unflagged_mps": float(np.median(np.abs(kept_err))) if kept_err.size else math.nan,
        })
    return out


def _fmt(x: Any, spec: str = ".2f") -> str:
    if isinstance(x, float):
        return "-" if math.isnan(x) else format(x, spec)
    return str(x)


def _report(rows: list[dict[str, Any]], rule: RoughPatchRule | None, table: list[dict[str, Any]], s: Settings,
            failed: list[str]) -> tuple[str, dict[str, Any]]:
    lines = ["# wp5_halo_fading: the rough patch and the halo with fading", "",
             f"{len(rows)} rows; seeds {s.seeds} of the true reflector (the first {s.calibration_seeds} set the "
             f"thresholds) and {s.rough_seeds} of each halo case, all held out.  Definitions in the module `tss.studies.wp5_halo_fading`; every row in "
             "`wp5_halo_fading_echoes.csv.gz`."]
    metrics: dict[str, Any] = {"rows": len(rows), "jobs_failed": len(failed), "seeds": s.seeds}
    if rule is not None:
        metrics.update(far_max=rule.far_max, edge_max=rule.edge_max)
        lines += ["", f"Thresholds from the true reflector's calibration seeds (false-flag share "
                  f"{s.false_flag_share:.0%}): power away from the peak {rule.far_max:.4f} of the peak, window "
                  f"ends {rule.edge_max:.4f} of the peak."]
    held = [t for t in table if t["set"] == "held_out"]
    if held:
        lines += ["", "## Held-out seeds: the flag on the drifts formed", "",
                  "| halo | length | tau_c s | level | formed / n | flagged | wrong | wrong, unflagged | RMS m/s | "
                  "RMS unflagged |", "|" + "---|" * 10]
        for t in held:
            lines.append("| " + " | ".join([
                t["halo"], _fmt(t["halo_ratio"], "g"), str(t["tau_c_s"]), t["level_db"],
                f"{t['formed']}/{t['n']}", _fmt(t["flag_share"], ".0%"), _fmt(t["wrong_share"], ".0%"),
                _fmt(t["wrong_unflagged_share"], ".0%"), _fmt(t["rms_err_mps"], ".1f"),
                _fmt(t["rms_err_unflagged_mps"], ".1f")]) + " |")
    if failed:
        lines += ["", "## Failed jobs", ""] + [f"- {f}" for f in failed]
    return "\n".join(lines) + "\n", metrics


# ---------------------------------------------------------------------------
# The run
# ---------------------------------------------------------------------------


def _worker_job(args: tuple[Job, Settings, Path, Path]) -> tuple[str, float, str]:
    job, s, cache_path, part = args
    t0 = time.time()
    try:
        cache = {f"straight:{W.HALO_SCENE}": pickle.loads(cache_path.read_bytes())}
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
    "wp5_halo_fading",
    description="WP5 P4 B1: the rough patch and the halo with fading, and the ROUGH_PATCH_SUSPECT flag",
    work_packages=["WP5"],
    claims=["C3"],
    status="implemented",
    requirements=["SCI-15"],
)
def run(out_dir: Path, *, config: dict[str, Any], manifest: Any) -> StudyResult:
    s = settings(config)
    out_dir = Path(out_dir)
    parts, cache_dir = out_dir / "parts", out_dir / "cache"
    for folder in (parts, cache_dir):
        folder.mkdir(parents=True, exist_ok=True)
    ws = _w_settings(s)
    W._check_parts(out_dir, resume_key(), ws)
    meta = out_dir / "parts_meta_halo_fading.json"
    wanted = json.loads(json.dumps({k: v for k, v in dataclasses.asdict(s).items() if k != "processes"},
                                   default=str))
    if meta.exists() and json.loads(meta.read_text(encoding="utf-8")) != wanted:
        raise RuntimeError(f"{out_dir} holds parts made with other wp5_halo_fading settings; choose a new --out")
    W._write_json(meta, wanted)
    work = jobs(s)
    manifest.seeds.update({"study": s.seed, "seeds_per_case": s.seeds, "calibration_seeds": s.calibration_seeds})
    todo = [j for j in work if not (parts / W._file_name(j)).exists()]
    # One BLAS thread per worker, in spawned workers (see wp5_tilt_map).
    for name in ("OMP_NUM_THREADS", "MKL_NUM_THREADS", "OPENBLAS_NUM_THREADS", "NUMEXPR_NUM_THREADS"):
        os.environ[name] = "1"
    cache_path = cache_dir / "straight__halo_scene.pkl"
    if todo and not cache_path.exists():
        tmp = cache_path.with_suffix(".tmp")
        tmp.write_bytes(pickle.dumps(W.prepare(f"straight:{W.HALO_SCENE}", ws)))
        os.replace(tmp, cache_path)
    pool = (ProcessPoolExecutor(s.processes, mp_context=multiprocessing.get_context("spawn"))
            if s.processes > 1 else None)
    started = time.time()
    failed: list[str] = []
    try:
        order = sorted(range(len(todo)), key=lambda i: (todo[i].seed, todo[i].halo, todo[i].job_id))
        args = [(todo[i], s, cache_path, parts / W._file_name(todo[i])) for i in order]
        clock = time.time()
        for n, (job_id, seconds, error) in enumerate(W._map(pool, _worker_job, args), start=1):
            if error:
                failed.append(f"{job_id}: {error}")
                print(f"FAILED {job_id}: {error}", flush=True)
            if n % 10 == 0 or n == len(args) or n <= 3 or error:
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
    rule: RoughPatchRule | None = None
    table: list[dict[str, Any]] = []
    try:
        rule = calibrate(rows, calibration_seeds=s.calibration_seeds, false_flag_share=s.false_flag_share)
        table = flag_table(rows, rule, calibration_seeds=s.calibration_seeds)
    except ValueError:  # a reduced run without the true reflector or its calibration seeds
        pass
    text, metrics = _report(rows, rule, table, s, failed)
    echo_path = out_dir / "wp5_halo_fading_echoes.csv.gz"
    with gzip.open(echo_path, "wt", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=list(ROW_FIELDS))
        writer.writeheader()
        writer.writerows(rows)
    table_path, summary_path = out_dir / "flag_table.csv", out_dir / "wp5_halo_fading_summary.csv"
    _write_csv(table_path, table)
    _write_csv(summary_path, W.summarise(rows))
    json_path = out_dir / "wp5_halo_fading.json"
    json_path.write_text(json.dumps({"settings": dataclasses.asdict(s), "metrics": metrics, "failed": failed,
                                     "jobs": len(work), "wall_s_this_run": time.time() - started},
                                    indent=2, default=str), encoding="utf-8")
    return StudyResult(outputs=[echo_path, table_path, summary_path, json_path], summary=text, metrics=metrics,
                       exit_code=1 if failed else 0)
