"""Layer: studies
WP: WP5
Claims: C3
Status: partial (smoke trial: one case, free space, plane-mirror geometry)
Requirements: SCI-15

WP5 G3 item 4B: the receive-null scan (candidate C4) through the signal-level chain, the study ``wp5_null_scan``.

The screening of 24 November 2026 (``Plans/wp5_screening/null_scan.py``) gave 23 to 26 m/s for a pitch dither of
+/-2 degrees at 0.05 Hz over 40 s at 20 dB per sweep with fading, from a gain process of its own.  This study takes
the gain from the production chain instead: L1 ``facet`` (the extended plate), L2 ``receive_sequence`` with specular
Rayleigh fading and, only when ``oscillator`` is set (the default, and the pinned run, use none), the oscillator at the
INS-26 threshold, and then the null-scan model of
``tss.l3_signal.novel.null_scan`` on the gated per-sweep values.

HOW A JOB IS BUILT
------------------
1. The scene is an extended plate (free space, 5 MHz, 500 km below the platform, tilted ``tilt_deg`` along track),
   a window ``dwell_s`` long at 45 Hz.
2. The receiver is the chain's: Rayleigh specular fading at ``tau_c_s``, and the oscillator only if ``oscillator``
   is set.  The gate follows the facet's own group delay sweep by sweep (the beat is ``k_f`` times it): a range gate taken
   from the trace.  The per-sweep complex value is read from the bare receiver (no fading, no oscillator) and from
   the full instrument with fading and the oscillator, thermal noise off.
3. The gain is the ratio, ``g_n = z_faded / z_bare``: the specular fading and the oscillator phase, with the
   geometry phase divided out as an ideal demodulation.  Its mean power is rescaled to one.
4. ``V_n = g_n sin(beta_n - a) cos(beta_n - a) + w_n`` with ``beta`` the pitch dither and ``a`` the tilt, white
   noise at the stated SNR per sweep.  The estimators then see ``beta + attitude error``.

WHAT THIS DOES AND DOES NOT TEST
--------------------------------
The fading, its decorrelation time and the oscillator come from the chain; the receive pattern and the noise are
the screening's model, applied to the gated values.  The plasma's longitudinal field, the O/X polarisation and the
boom are not modelled.  The facet tier's extended plate does not act as a plane mirror: its delay follows the
plate's centre as the platform passes (about 0.15 ms over 40 s at 500 km), so the wave normal at the platform is
not constant at the tilt.  This study takes it constant at ``tilt_deg``, the plane mirror's value, and reports the
delay walk in the row so that the choice is visible.

RUNNING
-------
``tss study wp5_null_scan --out results/wp5_null_scan --strict``.  Every job writes ``parts/<job>.json`` as it ends,
so a run that stops is resumed with the same command, ``--out`` and commit.  The ``wp5_null_scan`` block
(``--set wp5_null_scan.seeds=3``; lists as JSON) sets :class:`Settings`' fields.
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
import zlib
from collections.abc import Mapping
from concurrent.futures import ProcessPoolExecutor
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import numpy as np

from tss.constants import C_LIGHT
from tss.studies import StudyResult, register_study
from tss.studies import wp5_route_one as W
from tss.studies.wp5_campaign import Scene

__all__ = ["Job", "Settings", "jobs", "prepare", "row_fields", "run_job", "scene", "settings", "summarise"]

V_S = W.V_S
ROW_FIELDS = (
    "scene_id", "oscillator", "amp_deg", "rate_hz", "snr_db", "tau_c_s", "att_err_deg", "seed", "estimator", "tilt_deg",
    "est_deg", "err_deg", "err_mps", "n_sweeps", "dwell_s", "loss_db", "gain_power", "delay_walk_us", "job_s",
)


def row_fields() -> tuple[str, ...]:
    return ROW_FIELDS


@dataclass(frozen=True)
class Settings:
    """The study's numbers; the ``wp5_null_scan`` configuration block overrides them."""

    seed: int = 20261218
    seeds: int = 100
    processes: int = 14
    tilt_deg: float = 0.5
    dwell_s: float = 40.0
    plate_km: float = 400.0
    amplitudes_deg: tuple[float, ...] = (2.0, 5.0)
    rate_hz: float = 0.05
    levels_db: tuple[float, ...] = (20.0, 30.0)
    tau_c_s: tuple[Any, ...] = (None, 0.1, 0.5, 1.0)
    attitude_errors_deg: tuple[float, ...] = (0.0, 0.1)
    estimators: tuple[str, ...] = ("coherent", "power", "kalman")
    #: Allan deviation of the oscillator, or None for none.  The INS-26 threshold, 5.8e-8, makes the receiver's cost
    #: grow as the square of the sweep count: about 6 s for 91 sweeps, 67 s for 271 and some 55 min for the 1801 of a
    #: 40 s dwell (measured 18 December 2026 with 14 jobs running), against 1 s without it.
    oscillator: float | None = None


def settings(config: Mapping[str, Any]) -> Settings:
    """:class:`Settings` from the study configuration."""
    given = dict(config.get("wp5_null_scan", {}) or {})
    known = {f.name for f in dataclasses.fields(Settings)}
    unknown = set(given) - known
    if unknown:
        raise ValueError(f"unknown wp5_null_scan keys {sorted(unknown)}")
    for key, value in given.items():
        if isinstance(getattr(Settings(), key), tuple) and isinstance(value, str):
            raise ValueError(f'wp5_null_scan.{key} needs a JSON list, such as ["a"]')
        if isinstance(value, list):
            given[key] = tuple(value)
    if "tau_c_s" in given:
        given["tau_c_s"] = tuple(None if v in (None, "none") else float(v) for v in given["tau_c_s"])
    for key in ("amplitudes_deg", "levels_db", "attitude_errors_deg"):
        if key in given:
            given[key] = tuple(float(v) for v in given[key])
    return Settings(**given)


@dataclass(frozen=True)
class Job:
    """One fading draw: a dither amplitude, an SNR, a decorrelation time and a seed.

    The attitude errors are read from the same gain draw, so they add rows, not jobs.
    """

    amp_deg: float
    snr_db: float
    tau_c_s: float | None
    seed: int

    @property
    def job_id(self) -> str:
        tau = "none" if self.tau_c_s is None else f"{self.tau_c_s:g}"
        return f"null__a{self.amp_deg:g}__snr{self.snr_db:g}__tau{tau}__s{self.seed}"


def jobs(s: Settings) -> list[Job]:
    """Every job of the study."""
    return [Job(a, snr, tau, n) for a in s.amplitudes_deg for snr in s.levels_db for tau in s.tau_c_s
            for n in range(s.seeds)]


def scene(s: Settings) -> Scene:
    """The extended plate of the study: free space, 5 MHz, 500 km, tilted along track."""
    return Scene(scene_id=f"N_free_5MHz_500km_t{s.tilt_deg:g}_{s.plate_km:g}km", group="C_extended",
                 echo_class_truth="extended", medium="free", f_mhz=5.0, environment="free_5MHz_500km",
                 tilt_deg=s.tilt_deg, drift_mps=0.0, plate_m=s.plate_km * 1e3, half_window_s=0.5 * s.dwell_s)


def _gate(records: list[Any], beats_hz: np.ndarray, k_f: float) -> np.ndarray:
    """The per-sweep value at each sweep's own beat, after the first delay (``wp5_route_one._gate_values``, tracked)."""
    out = np.empty(len(records), dtype=complex)
    for n, (r, fb) in enumerate(zip(records, beats_hz, strict=True)):
        x = r.samples[0]
        tt = np.arange(x.size) / r.fs_hz
        i0 = int(math.ceil(fb / k_f * r.fs_hz)) + 3
        out[n] = x[i0:] @ np.exp(-2j * math.pi * fb * (tt[i0:] - tt[i0:].mean()))
    return out


def _receiver(oscillator: float | None, tau_c_s: float | None) -> Any:
    """The chain's receiver with specular fading, and the oscillator if one is given; no thermal noise."""
    from tss.l2_instrument.baseline import BaselineInstrument
    from tss.l2_instrument.fading import FadingModel

    if oscillator is not None:
        return W._instrument(oscillator, tau_c_s=tau_c_s)
    fading = None if tau_c_s is None else FadingModel(k_factor=math.inf, specular="rayleigh",
                                                      tau_i_s=float(tau_c_s), tau_log_sigma=0.0)
    return BaselineInstrument(quantise=False, thermal_noise=False, fading=fading)


def prepare(s: Settings) -> dict[str, Any]:
    """L1 for the scene, the bare-receiver values and the gate beats, once for all jobs."""
    setup = W.scene_setup(scene(s))
    got = W._straight(setup)
    k_f = got["sweep"].k_f_hz_per_s
    delay = np.array([float(e.group_delay_s[0]) for e in got["echoes"]])
    beats = k_f * delay
    bare = W._instrument(None).receive_sequence(got["echoes"], got["sweep"], setup.t_s, np.random.default_rng(s.seed))
    return {"setup": setup, "echoes": got["echoes"], "sweep": got["sweep"], "k_f": k_f, "beats": beats,
            "z_bare": _gate(bare, beats, k_f), "delay_walk_us": float((delay.max() - delay.min()) * 1e6)}


def _seed(s: Settings, *parts: Any) -> int:
    return zlib.crc32("|".join([str(s.seed), *(str(p) for p in parts)]).encode())


def run_job(job: Job, s: Settings, cache: Mapping[str, Any]) -> list[dict[str, Any]]:
    """The rows of one job: the fading draw of ``job.seed`` read by every estimator at every attitude error."""
    from tss.l3_signal.novel import null_scan as N

    t0 = time.time()
    setup = cache["setup"]
    rng = np.random.default_rng(_seed(s, job.job_id))
    records = _receiver(s.oscillator, job.tau_c_s).receive_sequence(
        cache["echoes"], cache["sweep"], setup.t_s, rng)
    gain = _gate(records, cache["beats"], cache["k_f"]) / cache["z_bare"]
    gain_power = float(np.mean(np.abs(gain) ** 2))
    gain = gain / math.sqrt(gain_power)
    t = np.arange(gain.size) / N.REPETITION_HZ
    amp = math.radians(job.amp_deg)
    beta = N.dither_angle(t, amplitude_rad=amp, rate_hz=s.rate_hz)
    alpha = math.radians(s.tilt_deg)
    v = N.voltages(gain, beta, alpha, job.snr_db, rng)
    loss_db = 10.0 * math.log10(float(np.mean(N.shape(beta, alpha) ** 2)))
    rows: list[dict[str, Any]] = []
    for att in s.attitude_errors_deg:
        offset = math.radians(att) * float(np.random.default_rng(_seed(s, job.job_id, "att")).standard_normal())
        got = N.estimate(v, beta + offset, snr_db=job.snr_db, tau_c_s=job.tau_c_s, lo_rad=-amp, hi_rad=amp,
                         estimators=s.estimators)
        for name, est in got.items():
            err = est - alpha
            rows.append({
                "scene_id": setup.scene_id, "oscillator": "none" if s.oscillator is None else s.oscillator,
                "amp_deg": job.amp_deg, "rate_hz": s.rate_hz, "snr_db": job.snr_db,
                "tau_c_s": math.nan if job.tau_c_s is None else job.tau_c_s, "att_err_deg": att,
                "seed": job.seed, "estimator": name, "tilt_deg": s.tilt_deg, "est_deg": math.degrees(est),
                "err_deg": math.degrees(err), "err_mps": V_S * err, "n_sweeps": int(gain.size),
                "dwell_s": gain.size / N.REPETITION_HZ, "loss_db": loss_db, "gain_power": gain_power,
                "delay_walk_us": cache["delay_walk_us"], "job_s": time.time() - t0})
    return rows


def summarise(rows: list[Mapping[str, Any]]) -> list[dict[str, Any]]:
    """RMS and median-based error per case and estimator, deg and m/s."""
    groups: dict[tuple[Any, ...], list[Mapping[str, Any]]] = {}
    for r in rows:
        tau = "none" if isinstance(r["tau_c_s"], float) and math.isnan(r["tau_c_s"]) else float(r["tau_c_s"])
        groups.setdefault((r["amp_deg"], r["snr_db"], tau, r["att_err_deg"], r["estimator"]), []).append(r)
    out: list[dict[str, Any]] = []
    for (amp, snr, tau, att, est), g in sorted(groups.items(), key=lambda kv: str(kv[0])):
        e = np.array([r["err_deg"] for r in g], dtype=float)
        out.append({"amp_deg": amp, "snr_db": snr, "tau_c_s": tau, "att_err_deg": att, "estimator": est,
                    "n": int(e.size), "rms_deg": float(np.sqrt(np.mean(e**2))),
                    "mad_deg": float(1.4826 * np.median(np.abs(e - np.median(e)))), "mean_deg": float(e.mean()),
                    "rms_mps": V_S * math.radians(float(np.sqrt(np.mean(e**2)))),
                    "job_s_mean": float(np.mean([r["job_s"] for r in g]))})
    return out


# ---------------------------------------------------------------------------
# The run
# ---------------------------------------------------------------------------


def _write_json(path: Path, value: Any) -> None:
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(value), encoding="utf-8")
    os.replace(tmp, path)


def _worker_prepare(args: tuple[Settings, Path]) -> str:
    s, path = args
    if not path.exists():
        tmp = path.with_suffix(".tmp")
        tmp.write_bytes(pickle.dumps(prepare(s)))
        os.replace(tmp, path)
    return path.name


def _worker_job(args: tuple[Job, Settings, Path, Path]) -> tuple[str, float, str]:
    job, s, cache_path, part = args
    t0 = time.time()
    try:
        _write_json(part, run_job(job, s, pickle.loads(cache_path.read_bytes())))
    except Exception as exc:  # noqa: BLE001 - one job's failure must not lose the others; it is reported
        return job.job_id, time.time() - t0, f"{type(exc).__name__}: {exc}"
    return job.job_id, time.time() - t0, ""


def _part_name(job: Job) -> str:
    return f"{zlib.crc32(job.job_id.encode()):08x}_null_{job.seed}.json"


def _report(summary: list[dict[str, Any]], s: Settings, failed: list[str], wall_s: float) -> str:
    lines = ["# wp5_null_scan: the receive-null scan through the signal-level chain", "",
             f"Seeds per case {s.seeds}; tilt {s.tilt_deg:g} deg; dwell {s.dwell_s:g} s at 45 Hz; dither at "
             f"{s.rate_hz:g} Hz; wall time {wall_s:.0f} s.  Definitions in `tss.studies.wp5_null_scan`.", "",
             "| amp deg | SNR dB | tau_c s | att err deg | estimator | n | RMS deg | RMS m/s | MAD deg | job s |",
             "|" + "---|" * 10]
    for r in summary:
        lines.append(f"| {r['amp_deg']:g} | {r['snr_db']:g} | {r['tau_c_s']} | {r['att_err_deg']:g} | "
                     f"{r['estimator']} | {r['n']} | {r['rms_deg']:.3f} | {r['rms_mps']:.1f} | {r['mad_deg']:.3f} | "
                     f"{r['job_s_mean']:.1f} |")
    if failed:
        lines += ["", "## Failed jobs", ""] + [f"- {f}" for f in failed]
    return "\n".join(lines) + "\n"


@register_study(
    "wp5_null_scan",
    description="WP5 G3 4B: the receive-null scan for the along-track tilt, gain from the signal-level chain",
    work_packages=["WP5"],
    claims=["C3"],
    status="partial",
    requirements=["SCI-15"],
)
def run(out_dir: Path, *, config: dict[str, Any], manifest: Any) -> StudyResult:
    from tss.provenance import git_state

    s = settings(config)
    out_dir = Path(out_dir)
    parts = out_dir / "parts"
    parts.mkdir(parents=True, exist_ok=True)
    cache_path = out_dir / "cache.pkl"
    wanted = json.loads(json.dumps({"commit": str(git_state().get("commit")),
                                    "settings": {k: v for k, v in dataclasses.asdict(s).items() if k != "processes"}},
                                   default=str))
    meta = out_dir / "parts_meta.json"
    if meta.exists() and json.loads(meta.read_text(encoding="utf-8")) != wanted:
        raise RuntimeError(f"{out_dir} holds parts from another commit or other settings; choose a new --out")
    _write_json(meta, wanted)
    work = jobs(s)
    manifest.seeds.update({"study": s.seed, "seeds_per_case": s.seeds})
    todo = [j for j in work if not (parts / _part_name(j)).exists()]
    for name in ("OMP_NUM_THREADS", "MKL_NUM_THREADS", "OPENBLAS_NUM_THREADS", "NUMEXPR_NUM_THREADS"):
        os.environ[name] = "1"
    pool = (ProcessPoolExecutor(s.processes, mp_context=multiprocessing.get_context("spawn"))
            if s.processes > 1 else None)
    started = time.time()
    failed: list[str] = []
    try:
        for name in W._map(pool, _worker_prepare, [(s, cache_path)] if todo else []):
            print(f"prepared {name} [{time.time() - started:.0f} s]", flush=True)
        order = sorted(range(len(todo)), key=lambda i: (todo[i].seed, todo[i].job_id))
        args = [(todo[i], s, cache_path, parts / _part_name(todo[i])) for i in order]
        clock = time.time()
        for n, (job_id, seconds, error) in enumerate(W._map(pool, _worker_job, args), start=1):
            if error:
                failed.append(f"{job_id}: {error}")
                print(f"FAILED {job_id}: {error}", flush=True)
            if n % 10 == 0 or n == len(args) or n <= 3 or error:
                _write_json(out_dir / "progress.json", {
                    "done": n, "of": len(args), "failed": len(failed), "elapsed_s": time.time() - clock,
                    "remaining_s_by_rate": (time.time() - clock) / n * (len(args) - n), "last_job_s": seconds})
    finally:
        if pool is not None:
            pool.shutdown(cancel_futures=True)

    rows: list[dict[str, Any]] = []
    for job in work:
        part = parts / _part_name(job)
        if part.exists():
            rows += json.loads(part.read_text(encoding="utf-8"))
    summary = summarise(rows)
    echo_path = out_dir / "wp5_null_scan_rows.csv.gz"
    with gzip.open(echo_path, "wt", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=list(ROW_FIELDS))
        writer.writeheader()
        writer.writerows(rows)
    summary_path = out_dir / "null_scan_summary.csv"
    with open(summary_path, "w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=list(summary[0]) if summary else ["empty"])
        writer.writeheader()
        writer.writerows(summary)
    wall = time.time() - started
    json_path = out_dir / "wp5_null_scan.json"
    metrics = {"rows": len(rows), "jobs": len(work), "jobs_failed": len(failed), "wall_s_this_run": wall,
               "light_speed_check_m_s": C_LIGHT}
    json_path.write_text(json.dumps({"settings": dataclasses.asdict(s), "metrics": metrics, "failed": failed},
                                    indent=2, default=str), encoding="utf-8")
    return StudyResult(outputs=[echo_path, summary_path, json_path], summary=_report(summary, s, failed, wall),
                       metrics=metrics, exit_code=1 if failed else 0)
