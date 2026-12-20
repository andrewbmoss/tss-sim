"""Layer: studies
WP: WP5
Claims: C3
Status: implemented
Requirements: SCI-23

WP5 Phase 6b, route two at signal level for a compact facet: two drift-mode passes of
one ground track over the same facet (``docs/route-two.md``).

WHAT IS RUN
-----------
The plasma facets of the M3 set at 3, 5 and 10 MHz (``wp5_route_one``'s straight-track
scenes, a 2 km facet in the exponential topside, 600 km).  The first pass is the M3
scene with the facet also drifting along track at ``u_mps``.  In the second pass,
``dt`` later, the facet is ``u dt`` further along track and ``w dt`` higher, and the
medium has risen with it (``l0/translated``), so the facet sits at the same plasma
level.  Both passes go through L1, the full instrument with its thermal noise and the
oscillator at the INS-26 threshold, and the drift tier with the true plasma frequency
at the spacecraft.  The signal-to-noise ratio per sweep is the link budget's (30 to
34 dB), or, with ``snr_db`` set, that level: the thermal noise is then off and white
noise is added against the unfaded peak, as the M3 set does it
(``wp5_route_one``).  Fading is none, or Rayleigh specular fading at ``tau_c``, drawn
independently for the two passes.  The first pass of a frequency, fading and seed
serves all the intervals, so the intervals are not independent of each other.

The facet chain uses the drift tier's own windowed detector.  It does not use the
ionogram tracker, so the tracker's rise limit found in P6a does not reach it.

The window of each pass is moved by up to ``window_jitter`` envelope widths from the
true overflight, because a sounder does not know where the facet is.  (The M3 set
centres its window on the truth.  ``window_jitter: 0`` does the same here.)

WHAT IS COUNTED
---------------
Per pass, the error of the echo's apparent range ``P'`` (100 m is assumed at parameter
level) and of the position of its power peak.  Per pair, the matching rule, then the
vertical drift from the change of ``P'`` and the horizontal drift from the shift of the
power peak (``horizontal_drift_from_peaks``), over the time between the two peaks.

MATCHING
--------
An echo of the second pass can be the first one's if it moved along track by at most
``u_max_mps`` and in range by at most ``w_max_mps / mu_sat`` over the time between
them, with a margin.  The pair is formed when exactly one echo does.

With one facet in the scene this tests only that the facet is found again.  The
false-match rate with several facets is a separate calculation on the measured errors
(:func:`false_match_rates`): ``neighbours`` other facets fall uniformly in the window,
and the partner is there or has gone.  Three rules are compared: ``window`` (the rule
above), ``drift_gate`` (also the range change that the first pass's own route-one drift
predicts, within three times its scatter) and ``nearest`` (the candidate nearest that
prediction, never declined while there is one).  How long a kilometre facet lives has
no source, so how often the partner has gone is not quantified.

RUNNING
-------
``tss study wp5_route_two_facets --out results/wp5_route_two_facets --strict``.  A
``wp5_route_two_facets`` configuration block sets :class:`Settings`' fields.
"""

from __future__ import annotations

import csv
import dataclasses
import json
import math
import os
import time
import zlib
from collections.abc import Mapping, Sequence
from concurrent.futures import ProcessPoolExecutor, as_completed
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import numpy as np

from tss.constants import C_LIGHT
from tss.studies import StudyResult, register_study
from tss.studies.jobs import record_seeds

MATCH_RULES = ("window", "drift_gate", "nearest")
SCENE_IDS = {3.0: "A_plasma_3MHz_mu0.5_x0_v25", 5.0: "A_plasma_5MHz_mu0.5_x0_v25",
             10.0: "A_plasma_10MHz_mu0.8_x0_v25"}
F_N_SAT_HZ = 1.5e6
SCALE_HEIGHT_M = 200e3
ALT_M = np.linspace(0.0, 700e3, 1401)
#: An echo this close to the true apparent range of a pass is the facet's.
FACET_WITHIN_M = 3.0e3
#: Parameter-level horizontal drift error at 5 MHz, m/s (TV sec:c3twohow): no fading, tau_c 0.5 s.
PARAMETER_U_MPS = {60.0: (5.9, 31.0), 120.0: (3.0, 15.0), 264.0: (1.3, 7.0)}
ASSUMED_RANGE_SIGMA_M = 100.0


@dataclass(frozen=True)
class Settings:
    """The study's numbers; the ``wp5_route_two_facets`` configuration block overrides them."""

    seed: int = 20261213
    seeds: int = 50
    processes: int | None = None
    f_mhz: tuple[float, ...] = (3.0, 5.0, 10.0)
    dts_s: tuple[float, ...] = (60.0, 120.0, 264.0)
    tau_c_s: tuple[Any, ...] = (None, 0.1, 0.5, 1.0)
    snr_db: float | None = None       # SNR per sweep at the peak; None is the link budget
    estimators: tuple[str, ...] = ("pinned", "joint", "joint_fading")
    u_mps: float = 100.0
    w_mps: float = 25.0
    u_max_mps: float = 250.0
    w_max_mps: float = 100.0
    x_margin_m: float = 1.0e3
    range_margin_m: float = 1.0e3
    window_jitter: float = 0.5
    noise_free: bool = True
    tilt_check_deg: float = 1.0
    neighbours: tuple[int, ...] = (0, 1, 2, 4, 9)
    draws: int = 20000


def settings(config: Mapping[str, Any]) -> Settings:
    """:class:`Settings` from the study configuration."""
    given = dict(config.get("wp5_route_two_facets", {}) or {})
    known = {f.name for f in dataclasses.fields(Settings)}
    unknown = set(given) - known
    if unknown:
        raise ValueError(f"unknown wp5_route_two_facets keys {sorted(unknown)}")
    for key, value in given.items():
        if isinstance(value, list):
            given[key] = tuple(value)
    if "tau_c_s" in given:
        given["tau_c_s"] = tuple(None if v in (None, "none") else float(v) for v in given["tau_c_s"])
    for key in ("f_mhz", "dts_s"):
        if key in given:
            given[key] = tuple(float(v) for v in given[key])
    out = Settings(**given)
    bad = set(out.f_mhz) - set(SCENE_IDS)
    if bad:
        raise ValueError(f"no facet scene at {sorted(bad)} MHz")
    return out


@dataclass(frozen=True)
class Job:
    """Both passes of one frequency, fading and seed, at every interval."""

    f_mhz: float
    tau_c_s: float | None = None
    seed: int = 0
    noise: bool = True
    tilt_deg: float = 0.0


def jobs(s: Settings) -> list[Job]:
    """The noisy jobs, then the noise-free ones (level, and tilted as a check of the w tan(theta) term)."""
    out = [Job(f, tau, n) for f in s.f_mhz for tau in s.tau_c_s for n in range(s.seeds)]
    if s.noise_free:
        tilts = (0.0, s.tilt_check_deg) if s.tilt_check_deg else (0.0,)
        out += [Job(f, noise=False, tilt_deg=t) for f in s.f_mhz for t in tilts]
    return out


def passes_per_job(s: Settings) -> int:
    return 1 + len(s.dts_s)


# -- the truth -----------------------------------------------------------------------------


def truth_tier(dz_m: float) -> Any:
    """The scenes' exponential topside, risen by ``dz_m``."""
    from tss.l0_ionosphere.translated import TranslatedTruth
    from tss.studies import wp5_route_one as r1

    return TranslatedTruth(r1._ExponentialL0(), offset_m=float(dz_m))


def f_n_sat_hz(dz_m: float) -> float:
    """The true plasma frequency at the spacecraft under a topside risen by ``dz_m``."""
    return F_N_SAT_HZ * math.exp(float(dz_m) / (2.0 * SCALE_HEIGHT_M))


def moved_facet(facet: Mapping[str, Any], *, dt_s: float, u_mps: float, w_mps: float) -> dict[str, Any]:
    """The facet as a pass starting ``dt_s`` after the first one finds it."""
    return {**facet, "x_m": float(facet.get("x_m", 0.0)) + u_mps * dt_s, "drift_x_mps": float(u_mps),
            "depth_m": float(facet["depth_m"]) - w_mps * dt_s, "drift_mps": float(w_mps)}


def needed_scenes(job: Job, s: Settings) -> list[tuple[float, float, float]]:
    """The ``(f_mhz, interval, tilt)`` of the L1 runs a job reads; interval 0 is the first pass."""
    return [(job.f_mhz, dt, job.tilt_deg) for dt in (0.0, *s.dts_s)]


def prepare(key: tuple[float, float, float], s: Settings) -> dict[str, Any]:
    """L1 of one pass over a window wide enough for the jitter, and the SNR reference."""
    from tss.interfaces import PlatformState
    from tss.registry import build
    from tss.studies import c3_verify as cv
    from tss.studies import wp5_route_one as r1
    from tss.studies.wp5_campaign import SCENES

    f_mhz, dt, tilt = key
    scene = {sc.scene_id: sc for sc in SCENES}[SCENE_IDS[f_mhz]]
    setup = r1.scene_setup(scene)
    env = {e.name: e for e in cv.ENVIRONMENTS}[scene.environment]
    facet = moved_facet(setup.facet, dt_s=dt, u_mps=s.u_mps, w_mps=s.w_mps)
    facet["tilt_deg"] = float(tilt)
    offset = cv.normal_crossing_offset_m(env, math.radians(tilt)) if tilt else 0.0
    t_true = (facet["x_m"] + offset) / (r1.V_S - s.u_mps)
    w_env = 0.2 * float(setup.t_s[-1] - setup.t_s[0])      # the scene's window is 2.5 widths each side
    spare = int(round(s.window_jitter * w_env * r1.REPETITION_HZ))
    n = int(setup.t_s.size)
    t_s = t_true + (np.arange(n + 2 * spare) - (n + 2 * spare) // 2) / r1.REPETITION_HZ - 0.5 * r1.SWEEP_S
    setup = dataclasses.replace(setup, facet=facet, t_s=t_s)

    dz = s.w_mps * dt
    platforms = [PlatformState(alt_m=r1.PLATFORM_ALT_M, lat_deg=0.0, lon_deg=0.0) for _ in t_s]
    tiers = {"l0": truth_tier(dz),
             "l1": build("l1", "facet", facets=[facet], profile="l0", ref_alt_m=r1.PLATFORM_ALT_M),
             "l2": r1._instrument(None)}
    from tss import sweep_law
    from tss.pipeline import Pipeline

    sweep = sweep_law.drift_mode(setup.f_hz)
    run = Pipeline(tiers, seed=1).run_sequence(setup.scene_id, sweep=sweep, t_s=t_s, platforms=platforms,
                                               alt_m=ALT_M, epoch=r1.EPOCH)
    got = {"setup": setup, "echoes": list(run.echoes), "base": run.sequence, "sweep": sweep}
    # the SNR reference of the unfaded record, as the M3 set takes it
    ref = _reference(got, s)
    group = np.array([float(e.group_delay_s[0]) for e in got["echoes"]]) * C_LIGHT / 2.0
    p_true = float(np.interp(t_true, t_s + 0.5 * r1.SWEEP_S, group))
    return {**ref, "dt_s": dt, "dz_m": dz, "n": n, "spare": spare, "t_true_s": t_true, "p_true_m": p_true,
            "x_true_m": r1.V_S * t_true}


def _reference(got: dict[str, Any], s: Settings) -> dict[str, Any]:
    from tss.studies import wp5_route_one as r1

    return r1._reference(got, r1.Settings(seed=s.seed))


# -- one pass ------------------------------------------------------------------------------


def _seed(s: Settings, *parts: Any) -> int:
    return zlib.crc32("|".join([str(s.seed), *(str(p) for p in parts)]).encode())


def _window(scene: Mapping[str, Any], start: int) -> tuple[list[Any], Any]:
    n = scene["n"]
    base = scene["base"]
    cut = slice(start, start + n)
    seq = dataclasses.replace(base, records=list(base.records)[cut], t_s=np.asarray(base.t_s)[cut],
                              platforms=list(base.platforms)[cut])
    return list(scene["echoes"])[cut], seq


def run_pass(job: Job, s: Settings, scene: Mapping[str, Any], dt: float) -> list[dict[str, Any]]:
    """One pass: a row per estimator and echo, and one for a facet that was not found."""
    from tss.l3_signal.drift import DriftProcessing, OnboardPrior
    from tss.l3_signal.novel.route_one_joint import sample_noise_variance
    from tss.studies import wp5_route_one as r1

    ids = (job.f_mhz, job.tau_c_s, job.seed, dt)
    rng = np.random.default_rng(_seed(s, "window", *ids))
    start = int(rng.integers(0, 2 * scene["spare"] + 1)) if job.noise else scene["spare"]
    echoes, base = _window(scene, start)
    if job.noise:
        link = s.snr_db is None
        instrument = r1._instrument(r1.Settings().oscillator_main, thermal=link, tau_c_s=job.tau_c_s)
        records = instrument.receive_sequence(echoes, scene["sweep"], base.t_s,
                                              np.random.default_rng(_seed(s, "l2", *ids)))
        if link:
            base = dataclasses.replace(base, records=records)
        else:
            base = r1._noisy(base, scene, records, float(s.snr_db), _seed(s, "noise", *ids))
    prior = OnboardPrior.exponential(f_n_sat_hz=f_n_sat_hz(scene["dz_m"]), scale_height_m=SCALE_HEIGHT_M,
                                     ref_alt_m=r1.PLATFORM_ALT_M, source="truth")
    common = {"f_mhz": job.f_mhz, "tau_c_s": math.nan if job.tau_c_s is None else job.tau_c_s,
              "seed": job.seed, "noise": job.noise, "tilt_deg": job.tilt_deg, "dt_s": dt,
              "t_true_s": scene["t_true_s"], "p_true_m": scene["p_true_m"], "x_true_m": scene["x_true_m"]}
    out: list[dict[str, Any]] = []
    for est in s.estimators:
        prod = DriftProcessing(prior=prior, estimator=est).process_sequence(base)
        det = prod.flags["detection"]
        snr = math.nan
        if job.noise and det.get("noise_power_per_bin"):
            var = sample_noise_variance(det["noise_power_per_bin"], det["segment_samples"])
            snr = 10.0 * math.log10(scene["ref_peak"] / (scene["n_gate"] * var))
        rows = []
        for j in range(len(prod.echo_id)):
            def num(name: str, j: int = j, p: Any = prod) -> float:
                return float(p.products[name][j]) if name in p.products else math.nan

            row = {**common, "estimator": est, "echo": j, "detected": True, "snr_db": snr,
                   "range_m": num("range_m"), "t_pk_s": num("t_pk_s"), "drift_mps": num("drift_mps"),
                   "los_rate_mps": num("los_rate_mps"), "mu_sat": num("mu_sat"),
                   "excess_db": float(det["excess_db"][j]) if "excess_db" in det else math.nan}
            rows.append(row)
        near = [r for r in rows if abs(r["range_m"] - scene["p_true_m"]) <= FACET_WITHIN_M]
        best = max(near, key=lambda r: r["excess_db"]) if near else None
        for r in rows:
            r["facet_echo"] = r is best
        if best is None:
            rows.append({**common, "estimator": est, "echo": -1, "detected": False, "facet_echo": True,
                         "snr_db": snr, "excess_db": math.nan,
                         **{n: math.nan for n in ("range_m", "t_pk_s", "drift_mps", "los_rate_mps", "mu_sat")}})
        out += rows
    return out


def run_job(job: Job, s: Settings, scenes: Mapping[tuple, Mapping[str, Any]]) -> list[dict[str, Any]]:
    """The rows of one job's passes."""
    rows: list[dict[str, Any]] = []
    for key in needed_scenes(job, s):
        rows += run_pass(job, s, scenes[key], key[1])
    return rows


# -- matching and the pair -----------------------------------------------------------------


def _formed(echo: Mapping[str, Any]) -> bool:
    return all(math.isfinite(float(echo[n])) for n in ("t_pk_s", "drift_mps", "range_m"))


def match(first: Mapping[str, Any], seconds: Sequence[Mapping[str, Any]], *, dt_s: float, v_mps: float,
          u_max_mps: float, w_max_mps: float, x_margin_m: float, range_margin_m: float) -> int | None:
    """The index of the one echo of ``seconds`` inside both windows of ``first``, or None."""
    inside = []
    for i, e in enumerate(seconds):
        if not _formed(e):
            continue
        t = dt_s + e["t_pk_s"] - first["t_pk_s"]
        dx = v_mps * (e["t_pk_s"] - first["t_pk_s"])
        dp = e["range_m"] - first["range_m"]
        mu = 0.5 * (first["mu_sat"] + e["mu_sat"])
        if abs(dx) <= u_max_mps * t + x_margin_m and abs(dp) <= w_max_mps * t / mu + range_margin_m:
            inside.append(i)
    return inside[0] if len(inside) == 1 else None


def pair_estimate(first: Mapping[str, Any], second: Mapping[str, Any], *, dt_s: float,
                  v_mps: float) -> dict[str, float]:
    """Vertical and horizontal drift of one facet from its echo on the two passes.

    ``t_pk_s`` of each echo is from the start of its own pass, ``dt_s`` apart.  The
    positions of the power peaks are ``v t_pk``, and the drift along track is their
    difference over the time between the peaks.
    """
    from tss.l3_signal.novel.second_look_estimator import (
        PassMeasurement,
        estimate_second_look,
        horizontal_drift_from_peaks,
    )

    t1, t2 = float(first["t_pk_s"]), float(dt_s) + float(second["t_pk_s"])

    def measured(e: Mapping[str, Any], t: float) -> PassMeasurement:
        # the tier's line-of-sight rate is already divided by mu_sat; the estimator takes r
        return PassMeasurement(t, float(e["range_m"]), float(e["los_rate_mps"]) * float(e["mu_sat"]),
                               (float(v_mps), 0.0), float(e["mu_sat"]))

    got = estimate_second_look(measured(first, t1), measured(second, t2), facet=True)
    u = horizontal_drift_from_peaks(v_mps * float(first["t_pk_s"]), v_mps * float(second["t_pk_s"]), t2 - t1,
                                    got.drift_mps, got.slope_along)
    return {"w_mps": float(got.drift_mps), "u_mps": float(u), "slope_along": float(got.slope_along),
            "doppler_change_mps": float(got.doppler_change_mps)}


def pairs(rows: Sequence[Mapping[str, Any]], s: Settings, *, v_mps: float = 7600.0) -> list[dict[str, Any]]:
    """One row per facet pair: whether it was matched, and its drifts."""
    by: dict[tuple, dict[float, list[Mapping[str, Any]]]] = {}
    for r in rows:
        tau = "none" if math.isnan(r["tau_c_s"]) else r["tau_c_s"]
        key = (r["f_mhz"], tau, r["seed"], r["noise"], r["tilt_deg"], r["estimator"])
        by.setdefault(key, {}).setdefault(r["dt_s"], []).append(r)
    out = []
    for (f_mhz, tau, seed, noise, tilt, est), passes in by.items():
        first = next((r for r in passes.get(0.0, []) if r["facet_echo"]), None)
        for dt in (d for d in passes if d > 0.0):
            row = {"f_mhz": f_mhz, "tau_c_s": tau, "seed": seed, "noise": noise, "tilt_deg": tilt,
                   "estimator": est, "dt_s": dt, "matched": "not_tried", "w_mps": math.nan,
                   "u_mps": math.nan, "slope_along": math.nan, "doppler_change_mps": math.nan}
            if first is not None and _formed(first):
                seconds = [r for r in passes[dt] if r["detected"]]
                i = match(first, seconds, dt_s=dt, v_mps=v_mps, u_max_mps=s.u_max_mps,
                          w_max_mps=s.w_max_mps, x_margin_m=s.x_margin_m, range_margin_m=s.range_margin_m)
                if i is None:
                    row["matched"] = "declined"
                else:
                    row["matched"] = "correct" if seconds[i]["facet_echo"] else "false"
                    row.update(pair_estimate(first, seconds[i], dt_s=dt, v_mps=v_mps))
            out.append(row)
    return out


def false_match_rates(rule: str, *, neighbours: int, partner: bool, dt_s: float, w_max_mps: float,
                      sigma_w1_mps: float, p_detect: float, draws: int, seed: int,
                      gate_sigmas: float = 3.0) -> dict[str, float]:
    """Shares of ``correct``, ``false`` and ``declined`` with other facets in the window.

    The range change is in units of metres of drift: the window is ``+/- w_max dt``,
    the partner sits at the true change and the first pass's drift predicts it with
    scatter ``sigma_w1 dt``.  ``neighbours`` other facets are uniform over the window.
    Along track every candidate is inside the window and nothing predicts where the
    partner is, so only the range separates them.
    """
    if rule not in MATCH_RULES:
        raise ValueError(f"rule must be one of {MATCH_RULES}")
    rng = np.random.default_rng([int(seed), MATCH_RULES.index(rule), int(neighbours), int(partner),
                                 int(round(dt_s))])
    half = w_max_mps * dt_s
    true = 0.0
    predicted = true + rng.normal(0.0, sigma_w1_mps * dt_s, draws)
    there = (rng.random(draws) < p_detect) if partner else np.zeros(draws, dtype=bool)
    cand = np.concatenate([np.full((draws, 1), true), rng.uniform(-half, half, (draws, int(neighbours)))], axis=1)
    present = np.concatenate([there[:, None], np.ones((draws, int(neighbours)), dtype=bool)], axis=1)
    if rule in ("window", "nearest"):
        usable = present
    else:
        usable = present & (np.abs(cand - predicted[:, None]) <= gate_sigmas * sigma_w1_mps * dt_s)
    count = usable.sum(axis=1)
    if rule == "nearest":
        miss = np.where(usable, np.abs(cand - predicted[:, None]), np.inf)
        chosen, formed = np.argmin(miss, axis=1), count >= 1
    else:
        chosen, formed = np.argmax(usable, axis=1), count == 1
    correct = float(np.mean(formed & (chosen == 0)))
    false = float(np.mean(formed & (chosen != 0)))
    return {"correct": correct, "false": false, "declined": float(np.mean(~formed))}


# -- the counting --------------------------------------------------------------------------


def _spread(err: np.ndarray) -> dict[str, float]:
    e = err[np.isfinite(err)]
    if e.size < 2:
        return {"n": int(e.size), "bias": math.nan, "std": math.nan, "robust": math.nan, "rms": math.nan,
                "p95_abs": math.nan}
    return {"n": int(e.size), "bias": float(np.mean(e)), "std": float(np.std(e, ddof=1)),
            "robust": float(1.4826 * np.median(np.abs(e - np.median(e)))),
            "rms": float(np.sqrt(np.mean(e**2))), "p95_abs": float(np.percentile(np.abs(e), 95))}


def summarise(rows: Sequence[Mapping[str, Any]], made: Sequence[Mapping[str, Any]], s: Settings,
              *, v_mps: float = 7600.0) -> dict[str, list[dict[str, Any]]]:
    """Per-pass errors, pair errors, the noise-free check and the false-match rates."""
    per_pass: list[dict[str, Any]] = []
    out_pairs: list[dict[str, Any]] = []
    false_rows: list[dict[str, Any]] = []
    for f_mhz in s.f_mhz:
        for tau in s.tau_c_s:
            label = "none" if tau is None else tau
            for est in s.estimators:
                mine = [r for r in rows if r["noise"] and r["facet_echo"] and r["f_mhz"] == f_mhz
                        and r["estimator"] == est
                        and (math.isnan(r["tau_c_s"]) if tau is None else r["tau_c_s"] == tau)]
                if not mine:
                    continue
                formed = [r for r in mine if _formed(r)]
                rng_err = _spread(np.array([r["range_m"] - r["p_true_m"] for r in formed]))
                x_err = _spread(np.array([v_mps * r["t_pk_s"] - r["x_true_m"] for r in formed]))
                w1 = _spread(np.array([r["drift_mps"] - s.w_mps for r in formed]))
                p_formed = len(formed) / len(mine)
                per_pass.append({
                    "f_mhz": f_mhz, "tau_c_s": label, "estimator": est, "n_passes": len(mine),
                    "formed": p_formed, "snr_db": float(np.median([r["snr_db"] for r in mine])),
                    **{f"range_{k}_m": rng_err[k] for k in ("bias", "std", "robust", "p95_abs")},
                    **{f"peak_x_{k}_m": x_err[k] for k in ("bias", "std", "robust", "p95_abs")},
                    **{f"route_one_w_{k}_mps": w1[k] for k in ("bias", "std", "robust")},
                })
                for dt in s.dts_s:
                    sel = [p for p in made if p["noise"] and p["f_mhz"] == f_mhz and p["tau_c_s"] == label
                           and p["estimator"] == est and p["dt_s"] == dt]
                    if not sel:
                        continue
                    ok = [p for p in sel if p["matched"] == "correct"]
                    u = _spread(np.array([p["u_mps"] - s.u_mps for p in ok]))
                    w = _spread(np.array([p["w_mps"] - s.w_mps for p in ok]))
                    n = len(sel)
                    level = PARAMETER_U_MPS.get(dt, (math.nan, math.nan))
                    out_pairs.append({
                        "f_mhz": f_mhz, "tau_c_s": label, "estimator": est, "dt_s": dt, "n": n,
                        **{f"matched_{m}": sum(p["matched"] == m for p in sel) / n
                           for m in ("correct", "declined", "false", "not_tried")},
                        **{f"u_{k}_mps": u[k] for k in ("bias", "std", "robust", "rms", "p95_abs")},
                        **{f"w_{k}_mps": w[k] for k in ("bias", "std", "robust", "rms", "p95_abs")},
                        "u_formula_mps": math.sqrt(2.0) * x_err["robust"] / dt,
                        "w_formula_mps": math.sqrt(2.0) * rng_err["robust"] / dt,
                        "parameter_u_no_fading_mps": level[0], "parameter_u_fading_mps": level[1],
                    })
                    if math.isfinite(w1["robust"]) and w1["robust"] > 0.0:
                        for rule in MATCH_RULES:
                            for partner in (True, False):
                                for k in s.neighbours:
                                    got = false_match_rates(
                                        rule, neighbours=k, partner=partner, dt_s=dt, w_max_mps=s.w_max_mps,
                                        sigma_w1_mps=w1["robust"], p_detect=p_formed, draws=s.draws,
                                        seed=_seed(s, "false", f_mhz, label, est))
                                    false_rows.append({"f_mhz": f_mhz, "tau_c_s": label, "estimator": est,
                                                       "dt_s": dt, "rule": rule, "partner": partner,
                                                       "neighbours": k, **got})
    free = []
    for p in made:
        if not p["noise"]:
            free.append({"f_mhz": p["f_mhz"], "tilt_deg": p["tilt_deg"], "estimator": p["estimator"],
                         "dt_s": p["dt_s"], "matched": p["matched"], "u_error_mps": p["u_mps"] - s.u_mps,
                         "w_error_mps": p["w_mps"] - s.w_mps, "slope_along": p["slope_along"]})
    return {"passes": per_pass, "pairs": out_pairs, "noise_free": free, "false_match": false_rows}


# -- the run -------------------------------------------------------------------------------


def _one_thread() -> None:
    for name in ("OMP_NUM_THREADS", "MKL_NUM_THREADS", "OPENBLAS_NUM_THREADS", "NUMEXPR_NUM_THREADS"):
        os.environ.setdefault(name, "1")


def _prepare_worker(args: tuple) -> dict[str, Any]:
    _one_thread()
    return prepare(*args)


def _job_worker(args: tuple) -> tuple[list[dict[str, Any]], float]:
    _one_thread()
    t0 = time.process_time()
    rows = run_job(*args)
    return rows, time.process_time() - t0


def compute(config: Mapping[str, Any]) -> dict[str, Any]:
    s = settings(config)
    work = jobs(s)
    keys = list(dict.fromkeys(k for j in work for k in needed_scenes(j, s)))
    workers = int(s.processes or max((os.cpu_count() or 2) - 2, 1))
    t0 = time.perf_counter()
    rows: list[dict[str, Any]] = []
    cpu = 0.0
    if workers == 1:
        scenes = {k: prepare(k, s) for k in keys}
        t_prepared = time.perf_counter() - t0
        for job in work:
            got, sec = _job_worker((job, s, scenes))
            rows += got
            cpu += sec
    else:
        with ProcessPoolExecutor(max_workers=workers) as ex:
            scenes = dict(zip(keys, ex.map(_prepare_worker, [(k, s) for k in keys]), strict=True))
            t_prepared = time.perf_counter() - t0
            futures = [ex.submit(_job_worker, (job, s, {k: scenes[k] for k in needed_scenes(job, s)}))
                       for job in work]
            for i, fut in enumerate(as_completed(futures), 1):
                got, sec = fut.result()
                rows += got
                cpu += sec
                if i % 50 == 0:
                    print(f"wp5_route_two_facets: {i}/{len(work)} jobs, {(time.perf_counter() - t0) / 60:.1f} min",
                          flush=True)
    rows.sort(key=lambda r: (not r["noise"], r["f_mhz"], str(r["tau_c_s"]), r["seed"], r["tilt_deg"], r["dt_s"],
                             r["estimator"], r["echo"]))
    made = pairs(rows, s)
    n_passes = len(work) * passes_per_job(s)
    return {"settings": dataclasses.asdict(s), "workers": workers, "n_jobs": len(work), "n_passes": n_passes,
            "n_scenes": len(keys), "wall_s": time.perf_counter() - t0, "prepare_wall_s": t_prepared,
            "job_cpu_s": cpu, "p_true_m": {f"{k[0]:g} MHz, dt {k[1]:g} s": v["p_true_m"]
                                           for k, v in scenes.items() if not k[2]},
            "summary": summarise(rows, made, s), "rows": rows, "made": made}


def _csv(path: Path, rows: Sequence[Mapping[str, Any]]) -> Path:
    with path.open("w", encoding="utf-8", newline="") as fh:
        if rows:
            w = csv.DictWriter(fh, fieldnames=list(rows[0]))
            w.writeheader()
            for r in rows:
                w.writerow({k: f"{v:.6g}" if isinstance(v, float) else v for k, v in r.items()})
    return path


def _text(res: Mapping[str, Any]) -> str:
    s, summary = res["settings"], res["summary"]
    lines = [
        "# wp5_route_two_facets: two passes over one compact facet", "",
        f"{res['n_jobs']} jobs, {res['n_passes']} passes, {res['workers']} workers, {res['wall_s'] / 60:.1f} min wall"
        f" ({res['prepare_wall_s'] / 60:.1f} min of it L1), {res['job_cpu_s'] / max(res['n_passes'], 1):.1f} CPU-s"
        f" per pass.  Drift {s['u_mps']:g} m/s along track, {s['w_mps']:g} m/s up.  SNR per sweep: "
        + ("the link budget." if s["snr_db"] is None else f"set to {s['snr_db']:g} dB."), "",
        "## Per pass (facet echo)", "",
        "| f (MHz) | tau_c (s) | estimator | formed | SNR (dB) | P' std / robust (m) | peak position std / robust (m)"
        " | route-one w std / robust (m/s) |", "|" + "---|" * 8,
    ]
    for r in summary["passes"]:
        lines.append(
            f"| {r['f_mhz']:g} | {r['tau_c_s']} | {r['estimator']} | {r['formed']:.2f} | {r['snr_db']:.1f}"
            f" | {r['range_std_m']:.0f} / {r['range_robust_m']:.0f} | {r['peak_x_std_m']:.0f} / {r['peak_x_robust_m']:.0f}"
            f" | {r['route_one_w_std_mps']:.2f} / {r['route_one_w_robust_mps']:.2f} |")
    lines += ["", f"The parameter level assumes {ASSUMED_RANGE_SIGMA_M:g} m for P'.", "", "## Pairs", "",
              "| f (MHz) | tau_c (s) | estimator | dt (min) | correct | declined | false | u bias | u robust | u rms"
              " | u formula | parameter u (quiet / fading) | w bias | w robust | w rms |", "|" + "---|" * 15]
    for r in summary["pairs"]:
        lines.append(
            f"| {r['f_mhz']:g} | {r['tau_c_s']} | {r['estimator']} | {r['dt_s'] / 60:.1f} | {r['matched_correct']:.2f}"
            f" | {r['matched_declined'] + r['matched_not_tried']:.2f} | {r['matched_false']:.2f}"
            f" | {r['u_bias_mps']:.2f} | {r['u_robust_mps']:.2f} | {r['u_rms_mps']:.2f} | {r['u_formula_mps']:.2f}"
            f" | {r['parameter_u_no_fading_mps']:g} / {r['parameter_u_fading_mps']:g} | {r['w_bias_mps']:.2f}"
            f" | {r['w_robust_mps']:.2f} | {r['w_rms_mps']:.2f} |")
    lines += ["", "Drift errors in m/s, over the correctly matched pairs.", "", "## Noise free", "",
              "| f (MHz) | tilt (deg) | estimator | dt (min) | matched | u error (m/s) | w error (m/s) |",
              "|" + "---|" * 7]
    for r in summary["noise_free"]:
        lines.append(f"| {r['f_mhz']:g} | {r['tilt_deg']:g} | {r['estimator']} | {r['dt_s'] / 60:.1f} | {r['matched']}"
                     f" | {r['u_error_mps']:.2f} | {r['w_error_mps']:.2f} |")
    lines += ["", "## False matches", "",
              "In `false_match.csv`: correct, false and declined shares for each rule, with the partner present or"
              " gone and other facets in the window.  Facet lifetime has no source, so how often the partner has"
              " gone is not quantified."]
    return "\n".join(lines)


@register_study(
    "wp5_route_two_facets",
    description="WP5 P6b: two drift-mode passes over one compact facet, matching and both drifts",
    work_packages=("WP5",),
    claims=("C3",),
    status="implemented",
    requirements=("SCI-23",),
)
def run(out_dir: Path, *, config: dict[str, Any], manifest: Any) -> StudyResult:
    res = compute(config)
    record_seeds(manifest, res)
    rows, made = res.pop("rows"), res.pop("made")
    outputs = [_csv(out_dir / "wp5_route_two_facets_echoes.csv", rows),
               _csv(out_dir / "wp5_route_two_facets_pair_rows.csv", made)]
    for name, table in res["summary"].items():
        outputs.append(_csv(out_dir / f"wp5_route_two_facets_{name}.csv", table))
    jpath = out_dir / "wp5_route_two_facets.json"
    jpath.write_text(json.dumps(res, indent=2, default=str), encoding="utf-8")
    base = [r for r in res["summary"]["pairs"]
            if r["f_mhz"] == 5.0 and r["dt_s"] == 120.0 and r["estimator"] == res["settings"]["estimators"][0]]
    metrics: dict[str, Any] = {"n_passes": res["n_passes"]}
    for r in base:
        metrics[f"u_robust_mps_tau_{r['tau_c_s']}"] = r["u_robust_mps"]
    return StudyResult(outputs=[*outputs, jpath], summary=_text(res), metrics=metrics)
