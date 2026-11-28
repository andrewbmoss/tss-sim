#!/usr/bin/env python3
"""Diagnosis of three open problems of the ``wp5_route_one`` study.

    python scripts/wp5_open_problems.py OUT_DIR [--problem range tilt sheet] [--jobs 12]

Noise free throughout; changes no instrument, study or tier code.  The gates are
defined at ``GATES``.

``range``  The 0.5 km plate's bias (and the 1 and 2 km plates beside it): how far
           the facet's range walks over the window against the 1 km range cell,
           and the tier on records whose per-sweep beat has been moved to a fixed
           value (a gate that follows the range, using L1's own prediction:
           a local experiment), whole, range part only and Doppler part only, and
           on shorter windows.
``tilt``   The tilted facets and their untilted twins: the drift error less the
           predicted bias ``-v_s mu_f sin(a) / mu_sat`` at parameter level (an
           ideal field), through the tier on the fixed gate, on the experiment's
           following gate and with the tier's own, and the bias of the exact
           geometry of the facet's centre.
``sheet``  The field-aligned sheets: which test declines them and with what
           values, the Doppler slope the specular point's motion predicts, and
           how far that point slides along the sheet.

Writes one CSV per problem.
"""

from __future__ import annotations

import argparse
import csv
import dataclasses
import math
import os
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from typing import Any

import numpy as np

V_S = 7600.0
ESTIMATORS = ("pinned", "joint", "joint_fading")
RANGE_SCENES = ("D_free_5MHz_500km_L0.5", "D_free_5MHz_500km_L1", "D_free_5MHz_500km_L2")
#: Half windows, s, for the shorter-window runs (each only where shorter than the scene's own).
HALF_WINDOWS_S = (6.5, 4.4, 3.0, 2.2)
#: ``fixed``: the tier's gate of ``wp5_route_one``.  ``follow``, ``follow_range``,
#: ``follow_doppler``: the local experiment, L1's own beat per sweep (whole, range
#: part, Doppler part) fed to the fixed gate.  ``tier``: the tier's own
#: ``gate="follow"``, which predicts the beat from its first estimate.
GATES = ("fixed", "follow", "follow_range", "follow_doppler", "tier")


# ---------------------------------------------------------------------------
# Pieces
# ---------------------------------------------------------------------------


def follow_gate(records: list[Any], beat_hz: np.ndarray, reference_hz: float, first_sample: int) -> list[Any]:
    """``records`` with each sweep's beat ``beat_hz[n]`` moved to ``reference_hz``.

    The shift is referenced to the gate's centre, so the phase there is kept: what
    changes is only that a tone away from the gate frequency no longer loses
    amplitude (or turns) against it.
    """
    out = []
    for record, beat in zip(records, beat_hz, strict=True):
        n = record.samples.shape[-1]
        t = np.arange(n) / record.fs_hz
        t_ref = float(np.mean(t[first_sample:]))
        shift = np.exp(-2j * math.pi * (float(beat) - reference_hz) * (t - t_ref))
        out.append(dataclasses.replace(record, samples=record.samples * shift))
    return out


def exact_tilt_bias_mps(env: Any, tilt_rad: float, drift_mps: float, x_m: float = 0.0) -> float:
    """Route one's drift error with the exact times of the facet-centre geometry.

    ``t_pk``: the platform is on the facet's normal, ``q = mu_f sin a``.  ``t_zc``:
    the phase path to the facet's centre is stationary: the horizontal part
    ``q v`` cancels the vertical drift's ``V sqrt(mu_s^2 - q^2)`` at the platform
    (the medium moves with the facet), ``q = mu_s V / hypot(v, V)``.  Both are
    solved with the depth at that time, and put into
    ``v = v_s^2 (t_zc - t_pk) / (mu_sat P')`` with ``P'`` at ``t_pk``.
    """
    from tss.studies import c3_verify as cv

    depth0 = env.plate_depth()
    nodes, weights = np.polynomial.legendre.leggauss(64)

    mu_s = cv._mu_at_depth(env.f_hz, 0.0) if env.plasma else 1.0

    def rays(depth: float, q: float) -> tuple[float, float]:
        """Horizontal offset and group path of the ray of Snell invariant ``q`` to that depth."""
        d = 0.5 * depth * (1.0 + nodes)
        mu2 = cv.PROFILE.mu_squared(env.f_hz, d) if env.plasma else np.ones_like(d)
        root = np.sqrt(mu2 - q * q)
        weight = 0.5 * depth * weights
        return float(np.sum(weight * q / root)), float(np.sum(weight / root))

    def solve(normal: bool) -> tuple[float, float]:
        t = x_m / V_S
        path = depth0
        for _ in range(50):
            depth = depth0 - drift_mps * t
            if normal:
                mu_f = cv._mu_at_depth(env.f_hz, depth) if env.plasma else 1.0
                q = mu_f * math.sin(tilt_rad)
            else:
                q = mu_s * drift_mps / math.hypot(V_S, drift_mps)
            offset, path = rays(depth, q)
            t = (x_m + offset) / V_S
        return t, path

    t_pk, path = solve(True)
    t_zc, _ = solve(False)
    estimate = V_S**2 * (t_zc - t_pk) / (mu_s * path)
    return float(estimate - drift_mps)


def sheet_slope_ratio_geometry(heading_rad: float, height_m: float, curvature_m: float) -> float:
    """Doppler slope of a long, narrow, curved reflector over a point reflector's.

    The part of the motion across the sheet sweeps like a point; the part along it
    moves the specular point round the curve, which keeps ``h / (h + R)`` of it.
    ``heading_rad`` is the platform's horizontal heading from the sheet's long
    axis.
    """
    along = math.cos(heading_rad) ** 2
    return 1.0 - along + along * height_m / (height_m + curvature_m)


def _tier(sequence: Any, medium: str, estimator: str, gate: str = "fixed") -> Any:
    from tss.l3_signal.drift import DriftProcessing
    from tss.studies import wp5_route_one as study

    tier = DriftProcessing(prior=study._prior(medium), estimator=estimator, gate=gate)
    return tier.process_sequence(sequence)


def _facet_rows(echoes: list[Any]) -> dict[str, np.ndarray]:
    """The facet's own row of every sweep."""
    out: dict[str, list[float]] = {k: [] for k in ("group_delay_s", "phase_delay_s", "doppler_hz",
                                                   "amplitude_db", "freq_hz")}
    for e in echoes:
        (i,) = [j for j, tag in enumerate(e.flags) if str(tag).startswith("facet:") and "halo" not in str(tag)]
        for key, values in out.items():
            values.append(float(getattr(e, key)[i]))
    return {key: np.array(values) for key, values in out.items()}


def _beats(got: dict[str, Any]) -> tuple[float, int, np.ndarray, np.ndarray]:
    """The tier's beat, its first gated sample, and L1's range and Doppler beats per sweep."""
    from tss.constants import C_LIGHT
    from tss.l3_signal.drift import DriftProcessing

    prod = _tier(got["base"], got["setup"].medium, "pinned")
    j = int(np.argmax(prod.flags["detection"]["excess_db"]))
    k = got["sweep"].k_f_hz_per_s
    fb = 2.0 * k * float(prod.products["range_beat_m"][j]) / C_LIGHT
    fs = got["base"].records[0].fs_hz
    first = int(math.ceil(fb / k * fs)) + DriftProcessing().guard_samples
    rows = _facet_rows(got["echoes"])
    return fb, first, k * rows["group_delay_s"], -rows["doppler_hz"]


def _measured_beat(record: Any, first: int, near_hz: float) -> float:
    """The beat of one sweep's gated samples, from a fine search around ``near_hz``."""
    x = record.samples[0][first:]
    t = np.arange(first, record.samples.shape[-1]) / record.fs_hz
    f = near_hz + np.arange(-300.0, 300.5, 0.5)
    return float(f[np.argmax(np.abs(np.exp(-2j * math.pi * np.outer(f, t)) @ x))])


def _gated(got: dict[str, Any], gate: str) -> tuple[Any, dict[str, Any]]:
    """The scene's sequence on one gate, and the beats' summary."""
    fb, first, f_range, f_doppler = _beats(got)
    base = got["base"]
    peak = int(np.argmax(_facet_rows(got["echoes"])["amplitude_db"]))
    parts = {"follow": f_range + f_doppler, "follow_range": f_range + f_doppler[peak],
             "follow_doppler": f_range[peak] + f_doppler}
    info = {"fb_hz": fb, "first": first, "predicted": f_range + f_doppler, "range": f_range,
            "doppler": f_doppler, "peak": peak}
    if gate in ("fixed", "tier"):
        return base, info
    beat = parts[gate]
    # Move the predicted beat to the tier's own, keeping its constant offset out of the shift.
    records = follow_gate(list(base.records), beat - beat[peak] + fb, fb, first)
    return dataclasses.replace(base, records=records), info


def _ideal_field(scene: Any, setup: Any) -> tuple[np.ndarray, np.ndarray, float, float]:
    """The parameter-level echo at the sweep centres: times, field, group path at the peak, mu_sat."""
    from tss.l1_propagation.plate_echo import Plate
    from tss.studies import c3_verify as cv
    from tss.studies import wp5_route_one as study

    env = {e.name: e for e in cv.ENVIRONMENTS}.get(scene.environment) or cv.Environment(
        scene.environment, scene.f_mhz * 1e6, scene.medium == "plasma", mu_facet=float(scene.mu_facet))
    plate = Plate(x_m=scene.x_m, depth_m=env.plate_depth(), tilt_rad=math.radians(scene.tilt_deg),
                  length_m=scene.plate_m, drift_mps=scene.drift_mps)
    t = setup.t_s + 0.5 * study.SWEEP_S
    echo = cv._echo(env, plate, t)
    i = int(np.argmax(np.abs(echo.field)))
    return t, echo.field, float(echo.group_path_m[i]), float(echo.mu_sat)


def _ideal_drifts(scene: Any, setup: Any) -> dict[str, float]:
    from tss.l3_signal.novel.route_one_estimator import estimate_route_one
    from tss.l3_signal.novel.route_one_joint import (
        estimate_route_one_joint,
        estimate_route_one_joint_fading,
    )

    t, field, path, mu = _ideal_field(scene, setup)
    field = field / np.abs(field).max()
    kw = {"f_hz": setup.f_hz, "group_path_m": path, "mu_sat": mu, "v_s_mps": V_S}
    first = estimate_route_one(t, field, **kw)
    out = {"pinned": first.drift_mps}
    start = {"t0_start_s": first.t_power_peak_s, "drift_start_mps": first.drift_mps}
    out["joint"] = estimate_route_one_joint(t, field, **start, **kw).drift_mps
    out["joint_fading"] = estimate_route_one_joint_fading(t, field, noise_var=1e-30, **start, **kw).drift_mps
    return out


def _scene(scene_id: str) -> Any:
    from tss.studies.wp5_campaign import SCENES

    return {s.scene_id: s for s in SCENES}[scene_id]


# ---------------------------------------------------------------------------
# The three problems
# ---------------------------------------------------------------------------


def range_case(args: tuple[str, float | None]) -> list[dict[str, Any]]:
    """One plate on one window (``half`` None: the scene's own), every gate and estimator."""
    from tss.constants import C_LIGHT
    from tss.studies import wp5_route_one as study

    scene_id, half = args
    scene = _scene(scene_id)
    setup = study.scene_setup(scene)
    own = 0.5 * float(setup.t_s[-1] - setup.t_s[0])
    if half is not None:
        centre = 0.5 * float(setup.t_s[0] + setup.t_s[-1])
        setup = dataclasses.replace(setup, t_s=study._starts(centre + 0.5 * study.SWEEP_S, half))
    got = study._straight(setup)
    rows = _facet_rows(got["echoes"])
    _, info = _gated(got, "fixed")
    power = 10.0 ** ((rows["amplitude_db"] - rows["amplitude_db"].max()) / 10.0)
    lobe = power > 0.1
    r = 0.5 * C_LIGHT * rows["group_delay_s"]
    k = got["sweep"].k_f_hz_per_s
    pick = np.flatnonzero(lobe)[:: max(1, int(lobe.sum()) // 15)]
    miss = [_measured_beat(got["base"].records[i], info["first"], info["predicted"][i]) - info["predicted"][i]
            for i in pick]
    head = {
        "scene_id": scene_id, "plate_km": scene.plate_m / 1e3, "half_window_s": own if half is None else half,
        "sweeps": int(setup.t_s.size), "envelope_width_s": setup.w_s,
        "range_cell_m": C_LIGHT / (2.0 * k * float(got["sweep"].sweep_period_s)),
        "range_walk_window_m": float(r.max() - r.min()), "range_walk_lobe_m": float(r[lobe].max() - r[lobe].min()),
        "beat_walk_lobe_hz": float(np.ptp(info["predicted"][lobe])),
        "beat_walk_range_part_hz": float(np.ptp(info["range"][lobe])),
        "beat_walk_doppler_part_hz": float(np.ptp(info["doppler"][lobe])),
        "predicted_beat_error_hz_max": float(np.max(np.abs(np.array(miss) - np.median(miss)))),
    }
    ideal = _ideal_drifts(scene, setup)
    out = []
    for gate in GATES:
        sequence, _ = _gated(got, gate)
        for est in ESTIMATORS:
            prod = _tier(sequence, setup.medium, est, "follow" if gate == "tier" else "fixed")
            j = study._facet_echo(prod, info["fb_hz"], k)
            v = math.nan if j is None else float(prod.products["drift_mps"][j])
            out.append({**head, "gate": gate, "estimator": est, "err_mps": v - setup.truth_mps,
                        "ideal_field_err_mps": ideal[est] - setup.truth_mps,
                        "formed": math.isfinite(v),
                        "slope_ratio": math.nan if j is None else float(prod.products["slope_ratio"][j])})
    return out


def tilt_case(scene_id: str) -> list[dict[str, Any]]:
    from tss.studies import c3_verify as cv
    from tss.studies import wp5_route_one as study

    scene = _scene(scene_id)
    setup = study.scene_setup(scene)
    env = {e.name: e for e in cv.ENVIRONMENTS}[scene.environment]
    a = math.radians(scene.tilt_deg)
    formula = float(cv.predicted_tilt_bias_mps(env, a))
    exact = exact_tilt_bias_mps(env, a, scene.drift_mps, scene.x_m)
    ideal = _ideal_drifts(scene, setup)
    got = study._straight(setup)
    out = []
    found: dict[tuple[str, str], float] = {}
    for gate in ("fixed", "follow", "tier"):
        sequence, info = _gated(got, gate)
        for est in ESTIMATORS:
            prod = _tier(sequence, setup.medium, est, "follow" if gate == "tier" else "fixed")
            j = study._facet_echo(prod, info["fb_hz"], got["sweep"].k_f_hz_per_s)
            found[(gate, est)] = math.nan if j is None else float(prod.products["drift_mps"][j]) - setup.truth_mps
    for est in ESTIMATORS:
        out.append({
            "scene_id": scene_id, "environment": scene.environment, "f_mhz": scene.f_mhz,
            "tilt_deg": scene.tilt_deg, "drift_mps": scene.drift_mps, "estimator": est,
            "formula_bias_mps": formula, "exact_minus_formula_mps": exact - formula,
            "ideal_minus_formula_mps": ideal[est] - setup.truth_mps - formula,
            "fixed_gate_minus_formula_mps": found[("fixed", est)] - formula,
            "follow_gate_minus_formula_mps": found[("follow", est)] - formula,
            "tier_follow_minus_formula_mps": found[("tier", est)] - formula,
        })
    return out


def sheet_case(scene_id: str) -> list[dict[str, Any]]:
    from tss.l1_propagation import sheet_echo as se
    from tss.l3_signal.novel.route_one_estimator import estimate_route_one
    from tss.studies import field_aligned_verify as fa
    from tss.studies import wp5_route_one as study

    scene = _scene(scene_id)
    setup = study.scene_setup(scene)
    got = study._straight(setup)
    sheet = fa._sheet(scene.dip_deg, scene.rotation_deg, 25.0, 30.0, setup.facet["length_m"])
    heading = math.radians(scene.heading_deg)
    t = setup.t_s + 0.5 * study.SWEEP_S
    plasma = scene.medium == "plasma"
    if plasma:
        echo = se.echo_stratified(t, setup.f_hz, sheet, fa.PROFILE, height_m=setup.facet["height_m"],
                                  heading_rad=heading)
    else:
        echo = se.echo_free_space(t, setup.f_hz, sheet, height_m=fa.HEIGHT_M, heading_rad=heading)
    i = int(np.argmax(np.abs(echo.field)))
    path = float(echo.group_path_m[i])
    ideal = estimate_route_one(t, echo.field, f_hz=setup.f_hz, group_path_m=path, mu_sat=echo.mu_sat, v_s_mps=V_S)
    # The specular point (free space) over the part of the window within half power.
    power = np.abs(echo.field) ** 2
    strong = power >= 0.5 * power.max()
    travel = geometry = math.nan
    if not plasma:
        p0 = se.platform_start(sheet, fa.HEIGHT_M)
        velocity = se.sheet_velocity(sheet)
        points = [se.specular_point(sheet, p0 + (V_S * se.heading_vector(heading) - velocity) * tj) for tj in t]
        a = np.array([p["a"] for p in points])
        r = np.array([p["range_m"] for p in points])
        travel = float(np.ptp(a[strong]))
        geometry = sheet_slope_ratio_geometry(heading, r[i], float(sheet.curvature_radius_m))
    fresnel = math.sqrt(299792458.0 / setup.f_hz * path / 2.0)
    out = []
    for est in ESTIMATORS:
        prod = _tier(got["base"], setup.medium, est)
        j = int(np.argmax(prod.flags["detection"]["excess_db"]))
        slope = float(prod.products["slope_ratio"][j])
        contrast = float(prod.products["peak_contrast"][j])
        out.append({
            "scene_id": scene_id, "medium": scene.medium, "dip_deg": scene.dip_deg,
            "heading_deg": scene.heading_deg, "rotation_deg": scene.rotation_deg, "estimator": est,
            "echo_class": str(prod.products["echo_class"][j]), "slope_ratio_tier": slope,
            "slope_test_passes": abs(slope - 1.0) <= 0.2, "peak_contrast_tier": contrast,
            "contrast_test_passes": contrast >= 4.0, "slope_ratio_ideal_field": ideal.slope_ratio,
            "peak_contrast_ideal_field": ideal.peak_contrast, "slope_ratio_closed_form": geometry,
            "curvature_radius_km": float(sheet.curvature_radius_m) / 1e3, "range_km": path / 1e3,
            "half_power_duration_s": float(strong.sum() * study.SWEEP_S), "window_s": float(t[-1] - t[0]),
            "specular_travel_half_power_km": travel / 1e3, "fresnel_radius_km": fresnel / 1e3,
            "sheet_length_km": sheet.length_m / 1e3, "width_km": sheet.width_m / 1e3,
        })
    return out


def _cases(problem: str) -> tuple[Any, list[Any]]:
    from tss.studies.wp5_campaign import SCENES

    if problem == "range":
        from tss.studies import wp5_route_one as study

        out: list[tuple[str, float | None]] = []
        for scene_id in RANGE_SCENES:
            setup = study.scene_setup(_scene(scene_id))
            own = 0.5 * float(setup.t_s[-1] - setup.t_s[0])
            out += [(scene_id, None)] + [(scene_id, h) for h in HALF_WINDOWS_S if h < 0.95 * own]
        return range_case, out
    if problem == "tilt":
        tilted = [s for s in SCENES if s.group == "B_tilted"]
        twins = {(s.environment, s.drift_mps) for s in tilted}
        untilted = [s for s in SCENES if s.group == "A_untilted" and s.x_m == 0.0
                    and (s.environment, s.drift_mps) in twins]
        return tilt_case, [s.scene_id for s in untilted + tilted]
    return sheet_case, [s.scene_id for s in SCENES if s.group == "S_sheet"]


def main(argv: list[str] | None = None) -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("out", type=Path)
    ap.add_argument("--problem", nargs="*", default=["range", "tilt", "sheet"])
    ap.add_argument("--jobs", type=int, default=max(1, (os.cpu_count() or 2) - 8))
    a = ap.parse_args(argv)
    for name in ("OMP_NUM_THREADS", "MKL_NUM_THREADS", "OPENBLAS_NUM_THREADS"):
        os.environ.setdefault(name, "1")
    a.out.mkdir(parents=True, exist_ok=True)
    with ProcessPoolExecutor(a.jobs) as pool:
        for problem in a.problem:
            fn, cases = _cases(problem)
            rows = [r for got in pool.map(fn, cases) for r in got]
            with open(a.out / f"{problem}.csv", "w", newline="", encoding="utf-8") as fh:
                writer = csv.DictWriter(fh, fieldnames=list(rows[0]), lineterminator="\n")
                writer.writeheader()
                writer.writerows(rows)
            print(f"{problem}: {len(cases)} cases, {len(rows)} rows", flush=True)


if __name__ == "__main__":
    main()
