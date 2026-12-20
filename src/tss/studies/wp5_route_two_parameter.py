"""Layer: studies
WP: WP5
Claims: C3
Status: implemented
Requirements: SCI-23

WP5 Phase 6b, the parameter level of route two beside the signal-level run at the same
signal-to-noise ratio (``docs/route-two.md``).

WHAT IS RUN
-----------
The parameter level of TV ``sec:c3twohow`` takes the horizontal drift error of two
looks at a compact facet from the spread of the fitted overflight time,
``sigma_u = sqrt(2) v sigma_t0 / dt``, with ``sigma_t0`` from route one's Monte Carlo
of the power envelope (``route_one.overflight_time_sigma_s``) at 10 dB per sweep.
This study evaluates the same function at the frequencies, apparent ranges and fading
levels of a pinned ``wp5_route_two_facets`` run, at 10 dB (the TV's level) and at the
SNR per sweep that run measured.  It also evaluates the TV's own case (5 MHz, 500 km)
at both, as a check of the 1.3 and 7.0 m/s.

The envelope width is the parameter level's (the free-space wavelength), not the one
in the medium.  The vertical drift of the parameter level comes from an assumed 100 m
of range noise, not from the SNR, so there is nothing to recompute for it.

No signal is simulated here.  Availability, matching and the estimators are outside
the parameter level, so it says nothing about them.

RUNNING
-------
``tss study wp5_route_two_parameter --out results/wp5_route_two_parameter --strict``.
A ``wp5_route_two_parameter`` configuration block sets :class:`Settings`' fields.
"""

from __future__ import annotations

import csv
import dataclasses
import json
import math
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import numpy as np

from tss.studies import StudyResult, register_study
from tss.studies.jobs import record_seeds

#: The TV's parameter-level case: frequency and apparent range.
TV_F_MHZ = 5.0
TV_P_GROUP_M = 500e3


@dataclass(frozen=True)
class Settings:
    """The study's numbers; the ``wp5_route_two_parameter`` configuration block overrides them."""

    seed: int = 20261214
    trials: int = 4000
    run: str = "data/reference/wp5_route_two_facets"
    facet_m: float = 2.0e3
    snr_db: float = 10.0


def settings(config: Mapping[str, Any]) -> Settings:
    """:class:`Settings` from the study configuration."""
    given = dict(config.get("wp5_route_two_parameter", {}) or {})
    unknown = set(given) - {f.name for f in dataclasses.fields(Settings)}
    if unknown:
        raise ValueError(f"unknown wp5_route_two_parameter keys {sorted(unknown)}")
    return Settings(**given)


def run_tables(folder: Path) -> dict[str, list[dict[str, str]]]:
    """The tables of a ``wp5_route_two_facets`` run this study reads."""
    out = {}
    for name in ("echoes", "passes", "pairs"):
        with open(folder / f"wp5_route_two_facets_{name}.csv", newline="", encoding="utf-8") as fh:
            out[name] = list(csv.DictReader(fh))
    return out


def run_geometry(tables: Mapping[str, Sequence[Mapping[str, str]]]) -> dict[float, dict[str, float]]:
    """``P'`` of the first pass and the measured SNR per sweep, by frequency in MHz."""
    out = {}
    for f in sorted({float(r["f_mhz"]) for r in tables["passes"]}):
        first = [float(r["p_true_m"]) for r in tables["echoes"]
                 if float(r["f_mhz"]) == f and float(r["dt_s"]) == 0.0 and r["noise"] == "True"]
        snr = [float(r["snr_db"]) for r in tables["passes"] if float(r["f_mhz"]) == f]
        out[f] = {"p_group_m": float(np.median(first)), "snr_db": float(np.median(snr))}
    return out


def sigma_t0_s(f_mhz: float, p_group_m: float, snr_db: float, tau_c_s: float | None, s: Settings) -> float:
    """Route one's parameter-level spread of the fitted overflight time, s."""
    from tss.studies.route_one import PLATFORM_SPEED_MPS, envelope_width_s, overflight_time_sigma_s

    width = float(envelope_width_s(f_mhz * 1e6, p_group_m, s.facet_m, PLATFORM_SPEED_MPS))
    return float(overflight_time_sigma_s(width, n_trials=s.trials, seed=s.seed, snr_db=float(snr_db),
                                         fading_tau_s=tau_c_s))


def drift_sigma_mps(sigma_t_s: float, dt_s: float) -> float:
    """``sqrt(2) v sigma_t0 / dt``, the horizontal drift error of two looks."""
    from tss.studies.route_one import PLATFORM_SPEED_MPS

    return math.sqrt(2.0) * PLATFORM_SPEED_MPS * float(sigma_t_s) / float(dt_s)


def _tau(label: str) -> float | None:
    return None if label in ("none", "nan") else float(label)


def compute(config: Mapping[str, Any]) -> dict[str, Any]:
    from tss.config import repo_root
    from tss.studies.route_one import PLATFORM_SPEED_MPS

    s = settings(config)
    tables = run_tables(repo_root() / s.run)
    geometry = run_geometry(tables)
    taus = list(dict.fromkeys(r["tau_c_s"] for r in tables["passes"]))
    dts = sorted({float(r["dt_s"]) for r in tables["pairs"]})

    peak: list[dict[str, Any]] = []
    drift: list[dict[str, Any]] = []
    for f, geo in geometry.items():
        for label in taus:
            sig = {case: sigma_t0_s(f, geo["p_group_m"], snr, _tau(label), s)
                   for case, snr in (("requirement", s.snr_db), ("run", geo["snr_db"]))}
            measured = {r["estimator"]: float(r["peak_x_robust_m"]) for r in tables["passes"]
                        if float(r["f_mhz"]) == f and r["tau_c_s"] == label}
            peak.append({"f_mhz": f, "tau_c_s": label, "p_group_m": geo["p_group_m"],
                         "snr_db": s.snr_db, "run_snr_db": geo["snr_db"],
                         "sigma_x_m": PLATFORM_SPEED_MPS * sig["requirement"],
                         "sigma_x_at_run_snr_m": PLATFORM_SPEED_MPS * sig["run"],
                         "run_pinned_m": measured["pinned"], "run_joint_fading_m": measured["joint_fading"]})
            for dt in dts:
                pairs = {r["estimator"]: r for r in tables["pairs"]
                         if float(r["f_mhz"]) == f and r["tau_c_s"] == label and float(r["dt_s"]) == dt}
                pinned = pairs["pinned"]
                drift.append({
                    "f_mhz": f, "tau_c_s": label, "dt_s": dt,
                    "parameter_u_mps": drift_sigma_mps(sig["requirement"], dt),
                    "parameter_u_at_run_snr_mps": drift_sigma_mps(sig["run"], dt),
                    "run_pinned_u_mps": float(pinned["u_robust_mps"]),
                    "run_joint_fading_u_mps": float(pairs["joint_fading"]["u_robust_mps"]),
                    "run_pairs": int(round(float(pinned["matched_correct"]) * int(pinned["n"]))),
                })

    tv: list[dict[str, Any]] = []
    link = geometry[TV_F_MHZ]["snr_db"]
    for label in taus:
        for snr in (s.snr_db, link):
            sig_t = sigma_t0_s(TV_F_MHZ, TV_P_GROUP_M, snr, _tau(label), s)
            for dt in dts:
                tv.append({"f_mhz": TV_F_MHZ, "p_group_m": TV_P_GROUP_M, "tau_c_s": label, "snr_db": snr,
                           "dt_s": dt, "sigma_t0_s": sig_t, "u_mps": drift_sigma_mps(sig_t, dt)})
    return {"settings": dataclasses.asdict(s), "peak": peak, "drift": drift, "tv": tv}


def _csv(path: Path, rows: Sequence[Mapping[str, Any]]) -> Path:
    with path.open("w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]))
        w.writeheader()
        for r in rows:
            w.writerow({k: f"{v:.6g}" if isinstance(v, float) else v for k, v in r.items()})
    return path


def _text(res: Mapping[str, Any]) -> str:
    lines = [
        "# wp5_route_two_parameter: the parameter level beside the signal-level run", "",
        f"{res['settings']['trials']} trials per case; run {res['settings']['run']}.", "",
        "## Horizontal drift error, m/s", "",
        "| f (MHz) | tau_c (s) | dt (min) | parameter, 10 dB | parameter, run SNR | run pinned | run joint fading"
        " | pairs |", "|" + "---|" * 8,
    ]
    for r in res["drift"]:
        lines.append(
            f"| {r['f_mhz']:g} | {r['tau_c_s']} | {r['dt_s'] / 60:.1f} | {r['parameter_u_mps']:.2f}"
            f" | {r['parameter_u_at_run_snr_mps']:.2f} | {r['run_pinned_u_mps']:.2f}"
            f" | {r['run_joint_fading_u_mps']:.2f} | {r['run_pairs']} |")
    lines += ["", "## The TV case, 5 MHz and 500 km", "", "| tau_c (s) | SNR (dB) | dt (min) | u (m/s) |",
              "|" + "---|" * 4]
    for r in res["tv"]:
        lines.append(f"| {r['tau_c_s']} | {r['snr_db']:.1f} | {r['dt_s'] / 60:.1f} | {r['u_mps']:.2f} |")
    return "\n".join(lines)


@register_study(
    "wp5_route_two_parameter",
    description="WP5 P6b: the parameter level of route two at the SNR of the signal-level run and at 10 dB",
    work_packages=("WP5",),
    claims=("C3",),
    status="implemented",
    requirements=("SCI-23",),
)
def run(out_dir: Path, *, config: dict[str, Any], manifest: Any) -> StudyResult:
    res = compute(config)
    record_seeds(manifest, res)
    outputs = [_csv(out_dir / f"wp5_route_two_parameter_{name}.csv", res[name]) for name in ("peak", "drift", "tv")]
    jpath = out_dir / "wp5_route_two_parameter.json"
    jpath.write_text(json.dumps(res, indent=2, default=str), encoding="utf-8")
    metrics: dict[str, Any] = {
        f"u_mps_tv_tau_{r['tau_c_s']}_{r['snr_db']:.0f}dB": r["u_mps"] for r in res["tv"] if r["dt_s"] == 120.0}
    return StudyResult(outputs=[*outputs, jpath], summary=_text(res), metrics=metrics)
