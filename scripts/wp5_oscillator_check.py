#!/usr/bin/env python3
"""The oscillator's range-correlation cancellation: theory against the simulator.

    python scripts/wp5_oscillator_check.py OUT_DIR [--draws 200] [--jobs 14]

Report only.  Changes nothing in the instrument or the study.

THEORY
------
The de-chirp reference and the transmitted chirp share one oscillator, so an echo
of delay ``tau`` keeps ``phi_r(t) = phi(t) - phi(t - tau)`` of its phase noise.
With ``phi = 2 pi f int y dt`` and ``S_y(f) = h f^a`` from the Allan deviation
(:func:`tss.l2_instrument.impairments.power_law_h`), the one-sided spectrum is

    S_r(f) = 4 sin^2(pi f tau) * f_c^2 S_y(f) / f^2

(an independent reference of the same specification: ``2 f_c^2 S_y / f^2``).  The
drift tier takes one value per sweep, the sum over a gate of length ``T_g``, so
a sweep's phase error is the gate's average of ``phi_r``.  An estimator that
turns the per-sweep phase errors ``e_n`` into a drift error ``sum g_n e_n`` then
has

    var(v) = int S_r(f) sinc^2(f T_g) |sum g_n exp(-2 pi i f t_n)|^2 df.

``g_n`` is measured on the tier itself: the phase of one record at a time is
turned by a small angle on the noise-free sequence and the drift's change read.
It is measured for ``pinned`` and ``joint``; ``joint_fading``, an iterative
likelihood fit, is simulated only.

SIMULATION
----------
Each scene through L1 once; then L2 with the oscillator as its only impairment
(no thermal noise, quantisation, leakage, synthesiser floor, spurs or AM), one
draw per trial, and the drift tier.  The shift is the drift minus the drift of
the same record without the oscillator.  The control repeats the draws with an
independent reference (``single_reference`` off); flicker FM then has no finite
integral at zero frequency, so its prediction is the sum on the simulator's own
frequency grid.

The oscillator is the study's: flicker FM with the INS-26 threshold (5.8e-8) or
goal (3.2e-9) Allan deviation, flat in tau.  ``noise_types.csv`` repeats the
theory for white and random-walk FM anchored at the intervals INS-26 states
(0.05 s and 1.15 s).

OUTPUT
------
``drift.csv``, ``phase_step.csv``, ``noise_types.csv``, ``tolerance.csv``,
``summary.md`` and ``manifest.json``.  Under half an hour on 14 processes.
"""

from __future__ import annotations

import argparse
import csv
import dataclasses
import math
import os
from collections.abc import Mapping, Sequence
from concurrent.futures import ProcessPoolExecutor
from functools import lru_cache
from pathlib import Path
from typing import Any

import numpy as np

#: Straight scenes of ``wp5_route_one``: three frequencies at 500 km, 1000 km at
#: 5 MHz, and the two plasma budget points.
SCENES = (
    "A_free_3MHz_500km_x0_v25", "A_free_5MHz_500km_x0_v25", "A_free_10MHz_500km_x0_v25",
    "A_free_5MHz_1000km_x0_v25", "E_plasma_5MHz_P500km_v25", "E_plasma_10MHz_P500km_v25",
)
#: Scenes that also run with an independent reference.
CONTROL_SCENES = ("A_free_5MHz_500km_x0_v25", "A_free_10MHz_500km_x0_v25")
SIGMA = {"threshold": 5.8e-8, "goal": 3.2e-9}  # INS-26
SIGMA_AT_S = {"threshold": 0.05, "goal": 1.15}
ESTIMATORS = ("pinned", "joint", "joint_fading")
LINEAR = ("pinned", "joint")
REPETITION_HZ = 45.0
PERTURBATION_RAD = 0.01
F_MAX_HZ = 3.0e3
DF_HZ = 0.02


# ---------------------------------------------------------------------------
# Theory
# ---------------------------------------------------------------------------


def residual_psd(f_hz: np.ndarray, *, f_carrier_hz: float, delay_s: float, sigma_y: float, noise_type: str,
                 sigma_at_s: float, single_reference: bool = True) -> np.ndarray:
    """One-sided spectrum of the residual phase, rad^2/Hz, at ``f_hz > 0``."""
    from tss.l2_instrument.impairments import power_law_h
    from tss.l2_instrument.oscillator import Oscillator

    h, a = power_law_h(Oscillator({float(sigma_at_s): float(sigma_y)}, noise_type=noise_type), sigma_at_s)
    f = np.asarray(f_hz, dtype=float)
    phi = float(f_carrier_hz) ** 2 * h * f ** float(a) / f**2
    if single_reference:
        return 4.0 * np.sin(np.pi * f * float(delay_s)) ** 2 * phi
    return 2.0 * phi


def predicted_variance(g: np.ndarray, t_s: np.ndarray, *, gate_s: float, f_max_hz: float = F_MAX_HZ,
                       df_hz: float = DF_HZ, f_min_hz: float | None = None, **spectrum: Any) -> float:
    """``var(sum g_n e_n)`` for the gate-averaged residual phase (module docstring).

    A sum on the grid ``f_min_hz + k df_hz``; without ``f_min_hz`` the midpoints,
    which is the integral.  ``spectrum`` goes to :func:`residual_psd`.
    """
    g = np.asarray(g, dtype=float)
    t = np.asarray(t_s, dtype=float)
    start = 0.5 * df_hz if f_min_hz is None else float(f_min_hz)
    n_f = int(math.floor((f_max_hz - start) / df_hz)) + 1
    total = 0.0
    block = max(1, int(2_000_000 // max(g.size, 1)))
    for lo in range(0, n_f, block):
        f = start + df_hz * np.arange(lo, min(lo + block, n_f))
        transfer = np.abs(np.exp(-2j * np.pi * np.outer(f, t - t.mean())) @ g) ** 2 if g.size > 1 else g[0] ** 2
        weight = residual_psd(f, **spectrum) * np.sinc(f * float(gate_s)) ** 2
        total += float(np.sum(weight * transfer))
    return total * df_hz


def unshared_tolerance(g: np.ndarray, t_s: np.ndarray, *, f_hz: float, mu_sat: float,
                       drift_mps: float) -> dict[str, float]:
    """How much phase not shared by the two paths would move the drift by ``drift_mps``."""
    from tss.constants import C_LIGHT

    g = np.asarray(g, dtype=float)
    t = np.asarray(t_s, dtype=float)
    return {
        "frequency_offset_hz": 2.0 * float(f_hz) * float(mu_sat) * drift_mps / C_LIGHT,
        "phase_ramp_rad_per_s_from_g": drift_mps / abs(float(np.sum(g * (t - t.mean())))),
        "white_phase_rad_per_sweep": drift_mps / float(np.sqrt(np.sum(g * g))),
    }


# ---------------------------------------------------------------------------
# The simulator
# ---------------------------------------------------------------------------


@dataclasses.dataclass(frozen=True)
class Case:
    """One scene prepared: its echoes, its record without impairments and its numbers."""

    scene_id: str
    got: Mapping[str, Any]
    fb_hz: float
    echo_id: str
    drift0: Mapping[str, float]
    times_s: np.ndarray
    delay_s: float
    gate_s: float
    f_hz: float
    mu_sat: float


def _instrument(sigma: float | None, *, single_reference: bool = True) -> Any:
    from tss.l2_instrument.baseline import BaselineInstrument
    from tss.l2_instrument.impairments import TransmitImpairments
    from tss.l2_instrument.oscillator import Oscillator

    if sigma is None:
        return BaselineInstrument(quantise=False, thermal_noise=False)
    osc = Oscillator({1.0: sigma, 2.0: sigma}, noise_type="flicker_fm", single_reference=single_reference)
    return BaselineInstrument(quantise=False, thermal_noise=False, oscillator=osc,
                              impairments=TransmitImpairments(oscillator=osc, single_reference=single_reference))


def _drift(case_got: Mapping[str, Any], sequence: Any, fb: float, estimator: str) -> tuple[float, Any, int]:
    from tss.l3_signal.drift import DriftProcessing
    from tss.studies import wp5_route_one as study

    prior = study._prior(case_got["setup"].medium)
    prod = DriftProcessing(prior=prior, estimator=estimator).process_sequence(sequence)
    j = study._facet_echo(prod, fb, case_got["sweep"].k_f_hz_per_s)
    if j is None:
        return math.nan, prod, -1
    return float(prod.products["drift_mps"][j]), prod, j


@lru_cache(maxsize=2)
def prepare(scene_id: str) -> Case:
    from tss.constants import C_LIGHT
    from tss.l3_signal.drift import DriftProcessing
    from tss.studies import wp5_route_one as study
    from tss.studies.wp5_campaign import SCENES as ALL

    setup = study.scene_setup({s.scene_id: s for s in ALL}[scene_id])
    got = study._straight(setup)
    base = got["base"]
    prod = DriftProcessing(prior=study._prior(setup.medium)).process_sequence(base)
    j = int(np.argmax(prod.flags["detection"]["excess_db"]))
    fb = 2.0 * got["sweep"].k_f_hz_per_s * float(prod.products["range_beat_m"][j]) / C_LIGHT
    drift0 = {e: _drift(got, base, fb, e)[0] for e in ESTIMATORS}
    mid = got["echoes"][len(got["echoes"]) // 2]
    delay = float(np.nanmax(np.asarray(mid.group_delay_s, dtype=float)))
    record = base.records[0]
    fs = float(record.fs_hz)
    n = record.samples.shape[1]
    i0 = int(math.ceil(delay * fs)) + DriftProcessing().guard_samples
    return Case(scene_id, got, fb, str(prod.echo_id[j]), drift0, np.asarray(setup.t_s, dtype=float), delay,
                (n - i0) / fs, float(setup.f_hz), float(prod.products["mu_sat"][j]))


def sensitivity_column(args: tuple[str, str, int]) -> float:
    """``g_n``: the drift's change per radian on record ``n``."""
    scene_id, estimator, n = args
    case = prepare(scene_id)
    base = case.got["base"]
    records = list(base.records)
    records[n] = dataclasses.replace(records[n], samples=records[n].samples * np.exp(1j * PERTURBATION_RAD))
    v, _, _ = _drift(case.got, dataclasses.replace(base, records=records), case.fb_hz, estimator)
    return (v - case.drift0[estimator]) / PERTURBATION_RAD


def draw(args: tuple[str, str, bool, int, tuple[str, ...]]) -> dict[str, Any]:
    """One oscillator draw: the drift shifts and the sweep-to-sweep phase steps."""
    from tss.studies import wp5_route_one as study

    scene_id, level, single_reference, seed, estimators = args
    case = prepare(scene_id)
    got = case.got
    records = _instrument(SIGMA[level], single_reference=single_reference).receive_sequence(
        got["echoes"], got["sweep"], got["setup"].t_s, np.random.default_rng([seed, 20261128]))
    z = study._gate_values(records, case.fb_hz)[0]
    z0 = study._gate_values(got["base"].records, case.fb_hz)[0]
    lobe = np.abs(z0) > 0.3 * np.abs(z0).max()
    pair = lobe[1:] & lobe[:-1]
    error = z * np.conj(z0)
    step = np.angle(error[1:] * np.conj(error[:-1]))[pair]
    sequence = dataclasses.replace(got["base"], records=records)
    shift = {e: _drift(got, sequence, case.fb_hz, e)[0] - case.drift0[e] for e in estimators}
    return {"shift": shift, "step_sq": float(np.mean(step**2))}


def _map(pool: ProcessPoolExecutor | None, fn: Any, args: Sequence[Any]) -> list[Any]:
    if pool is None:
        return [fn(a) for a in args]
    return list(pool.map(fn, args, chunksize=max(1, len(args) // 200)))


def _grid_period_s(case: Case) -> float:
    """The period of the simulator's noise synthesis for this sequence."""
    got = case.got
    real, _ = _instrument(SIGMA["goal"]).sequence_realization(
        got["echoes"], got["sweep"], got["setup"].t_s, np.random.default_rng(0))
    return real.m / real.fs


def run_case(scene_id: str, *, draws: Mapping[str, int], control_draws: int,
             estimators: tuple[str, ...] = ESTIMATORS, pool: ProcessPoolExecutor | None) -> dict[str, list]:
    """Every table row of one scene."""
    from tss.constants import C_LIGHT

    case = prepare(scene_id)
    n = case.times_s.size
    g = {e: np.array(_map(pool, sensitivity_column, [(scene_id, e, i) for i in range(n)]))
         for e in estimators if e in LINEAR}
    period = _grid_period_s(case)
    out: dict[str, list] = {"drift": [], "phase_step": [], "noise_types": [], "tolerance": []}
    head = {"scene_id": scene_id, "f_mhz": case.f_hz / 1e6, "delay_ms": 1e3 * case.delay_s,
            "range_km": C_LIGHT * case.delay_s / 2e3, "mu_sat": case.mu_sat, "sweeps": n, "gate_ms": 1e3 * case.gate_s}
    spectrum = {"f_carrier_hz": case.f_hz, "delay_s": case.delay_s, "gate_s": case.gate_s}
    runs = [(level, True, count) for level, count in draws.items()]
    if control_draws:
        runs.append(("threshold", False, control_draws))
    step_g, step_t = np.array([-1.0, 1.0]), np.array([0.0, 1.0 / REPETITION_HZ])
    for level, single, count in runs:
        got = _map(pool, draw, [(scene_id, level, single, seed, estimators) for seed in range(count)])
        kw = {**spectrum, "sigma_y": SIGMA[level], "noise_type": "flicker_fm", "sigma_at_s": 1.0,
              "single_reference": single}
        grid = {"df_hz": 1.0 / period, "f_min_hz": 1.0 / period}
        reference = "shared" if single else "independent"
        budget = C_LIGHT * SIGMA[level] / (2.0 * case.mu_sat)
        step_var = predicted_variance(step_g, step_t, **kw, **({} if single else grid))
        step_sim = math.sqrt(float(np.mean([d["step_sq"] for d in got])))
        out["phase_step"].append({**head, "oscillator": level, "reference": reference, "draws": count,
                                  "predicted_rms_rad": math.sqrt(step_var), "simulated_rms_rad": step_sim,
                                  "ratio": step_sim / math.sqrt(step_var)})
        for e in estimators:
            shift = np.array([d["shift"][e] for d in got], dtype=float)
            ok = shift[np.isfinite(shift)]
            rms = float(np.sqrt(np.mean(ok**2))) if ok.size else math.nan
            predicted = on_grid = math.nan
            if e in g:
                on_grid = math.sqrt(predicted_variance(g[e], case.times_s, **kw, **grid))
                predicted = math.sqrt(predicted_variance(g[e], case.times_s, **kw)) if single else on_grid
            out["drift"].append({**head, "oscillator": level, "reference": reference, "estimator": e, "draws": count,
                                 "formed": int(ok.size), "predicted_rms_mps": predicted,
                                 "predicted_on_grid_rms_mps": on_grid, "simulated_rms_mps": rms,
                                 "simulated_mean_mps": float(ok.mean()) if ok.size else math.nan,
                                 "ratio": rms / predicted if predicted > 0 else math.nan,
                                 "budget_formula_mps": budget,
                                 "budget_over_simulated": budget / rms if rms > 0 else math.nan})
    for e in g:
        for noise in ("white_fm", "flicker_fm", "random_walk_fm"):
            for level, sigma in SIGMA.items():
                var = predicted_variance(g[e], case.times_s, **spectrum, sigma_y=sigma, noise_type=noise,
                                         sigma_at_s=SIGMA_AT_S[level])
                budget = C_LIGHT * sigma / (2.0 * case.mu_sat)
                out["noise_types"].append({**head, "estimator": e, "noise_type": noise, "oscillator": level,
                                           "sigma_at_s": SIGMA_AT_S[level], "predicted_rms_mps": math.sqrt(var),
                                           "budget_formula_mps": budget,
                                           "budget_over_predicted": budget / math.sqrt(var)})
        tol = unshared_tolerance(g[e], case.times_s, f_hz=case.f_hz, mu_sat=case.mu_sat, drift_mps=0.1)
        out["tolerance"].append({**head, "estimator": e, "drift_mps": 0.1, **tol})
    return out


def main(argv: list[str] | None = None) -> None:
    from tss.provenance import Manifest, check_clean

    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("out", type=Path)
    ap.add_argument("--draws", type=int, default=200, help="threshold draws; the goal and the control take half")
    ap.add_argument("--jobs", type=int, default=max(1, (os.cpu_count() or 2) - 6))
    ap.add_argument("--scenes", nargs="*", default=list(SCENES))
    ap.add_argument("--strict", action="store_true", help="refuse a dirty working tree")
    a = ap.parse_args(argv)
    check_clean(strict=a.strict)
    for name in ("OMP_NUM_THREADS", "MKL_NUM_THREADS", "OPENBLAS_NUM_THREADS"):
        os.environ.setdefault(name, "1")
    manifest = Manifest(study="wp5_oscillator_check", config={"draws": a.draws, "scenes": list(a.scenes)},
                        seed=20261128)
    a.out.mkdir(parents=True, exist_ok=True)
    tables: dict[str, list] = {}
    pool = ProcessPoolExecutor(a.jobs) if a.jobs > 1 else None
    try:
        for scene in a.scenes:
            got = run_case(scene, draws={"threshold": a.draws, "goal": a.draws // 2},
                           control_draws=a.draws // 2 if scene in CONTROL_SCENES else 0, pool=pool)
            for name, rows in got.items():
                tables.setdefault(name, []).extend(rows)
            print(f"done {scene}", flush=True)
    finally:
        if pool is not None:
            pool.shutdown()
    lines = ["# wp5_oscillator_check: the range-correlation cancellation, theory against simulation", "",
             "Definitions in `scripts/wp5_oscillator_check.py`.", ""]
    outputs = []
    for name, rows in tables.items():
        path = a.out / f"{name}.csv"
        with open(path, "w", newline="", encoding="utf-8") as fh:
            writer = csv.DictWriter(fh, fieldnames=list(rows[0]), lineterminator="\n")
            writer.writeheader()
            writer.writerows(rows)
        outputs.append(str(path))
        columns = list(rows[0])
        lines += [f"## {name}", "", "| " + " | ".join(columns) + " |", "|" + "---|" * len(columns)]
        lines += ["| " + " | ".join(f"{r[c]:.4g}" if isinstance(r[c], float) else str(r[c]) for c in columns) + " |"
                  for r in rows]
        lines.append("")
    summary = a.out / "summary.md"
    summary.write_text("\n".join(lines), encoding="utf-8", newline="\n")
    manifest.outputs = [*outputs, str(summary)]
    manifest.write(a.out)
    print(f"written to {a.out}")


if __name__ == "__main__":
    main()
