"""Layer: studies
WP: WP6
Claims: C2
Status: implemented
Requirements: SCI-18, INS-05

WP6 Phase 1a, first cut: how large is the random height error of a retrieved
profile, and does the linear propagation of
:mod:`tss.l4_retrieval.error_budget` agree with a Monte Carlo of the inversion.

L4 LEVEL ONLY
-------------
No instrument, no signal chain, no tracker.  Each case is a noise-free trace
from the forward model, inverted with the magnetoionic lamination, then
perturbed:

* the **Chapman cases** are the six profiles of ``wp4_campaign`` (the same
  ionospheres, positions and A1 sounding frequencies), with the ordinary-wave
  virtual range of the analytic L1 tier at vertical incidence and the plasma
  frequency at the spacecraft of the truth state as ``f_0``;
* the **exponential cases** are those of ``field_inversion``: an exponential
  topside (1 MHz at the spacecraft, 150 km scale height, 800 km, gyrofrequency
  0.9 MHz) with the field at 5 to 90 degrees from the vertical, soundings 4 %
  apart, the exact trace by quadrature.

The starting value is the tracker's: ``f_0`` is half a step below the first
sounding frequency (``tracker.onboard_priors``, ``trace_floor``), so the first
lamina is half a step wide, and the true plasma frequency at the spacecraft is
anywhere in the step below the first sounding.  The inversion is done at that
``f_0`` (the truth's own value is in the output as ``f0_true_hz``), and the
perturbation is a range error per sounding, independent, of sigma
``mc_range_sigma_m`` (0.3 km is the tracker's formula at 20 dB with a 1 km
cell), and an error of ``f_0`` drawn from the sigma rule: normal for
``frac:`` and ``half_step``, uniform over plus or minus half a step for
``uniform``.  Draws of ``f_0`` at or above ``(1 - F0_TRUNCATION_EPS)`` times the first sounding (error_budget, 1e-3) are rejected and
counted: no echo could have come from there.  The same standard draws serve
every setting of a case.  The bias that the half-step start puts into the
profile is not a variance and is Phase 1b's.

WHAT IS REPORTED
----------------
Per case and setting, per level: the linear sigma of the height (range term,
starting-value term, total) from the Jacobians of
:func:`tss.l1_propagation.lamination.lamination_jacobian`, and the empirical
sigma of ``draws`` inversions with the range errors alone, the ``f_0`` error
alone and both.  Then the share of levels where the linear sigma is within 10 %
of the Monte Carlo, the worst ratio and the levels that fail, which are listed
and not hidden.

The sigma settings tried in the linear table are the three range sigmas and the
three starting-value rules; the Monte Carlo runs at ``mc_range_sigma_m`` with the
rules named in ``mc_f0_rules``.  The starting-value rules are ``frac:0.005`` (the
0.5 % of the interface note ``WP5P6_WP6_interface.md``), ``half_step`` (half the
local frequency step, the tracker's stated bound, as one sigma) and ``uniform``
(that bound as a uniform distribution, a step over root twelve).

The question for route two is the first: the height error at the reflection
level, ``sigma_z``, against the 100 m the route-two trade study assumes, and
whether the starting-value term is the larger.  This is not a TV value: it is
the first look, at L4 level, with independent range errors and a sigma that is
not calibrated (D2, Phase 1b).

RUNNING
-------
``tss study wp6_uncertainty --out results/wp6_uncertainty --strict``, or to
``data/reference/wp6_sigma_first_look`` from a clean commit.  A few minutes on
several cores.  Options in the ``wp6_uncertainty`` block: ``draws``, ``seed``,
``range_sigma_m`` (list), ``f0_rules`` (list), ``mc_range_sigma_m``,
``mc_f0_rules``, ``profiles``, ``theta_deg``, ``workers``, ``jacobian_method``.
"""

from __future__ import annotations

import csv
import json
import math
import os
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from typing import Any

import numpy as np

from tss.constants import C_LIGHT
from tss.studies import StudyResult, register_study

EPOCH = "2026-01-01T12:00:00Z"
L1_ECHO_SEED = 0
"""Seed of the analytic L1 tier's generator; the tier draws nothing for a noise-free O echo, and the seed is recorded anyway (code review F9)."""
RULES = ("frac:0.005", "half_step", "uniform")

DEFAULTS: dict[str, Any] = {
    "draws": 200,
    "seed": 20261201,
    "range_sigma_m": [100.0, 300.0, 1000.0],
    "f0_rules": list(RULES),
    "mc_range_sigma_m": 300.0,
    "mc_f0_rules": ["frac:0.005", "half_step"],
    "profiles": None,
    "theta_deg": None,
    "configuration": "leo_500km_single",
    "workers": None,
    "jacobian_method": "fd",
}


def _f0_sigma_hz(grid_hz: np.ndarray, f0_hz: float, rule: str) -> float:
    from tss.interfaces import Ionogram
    from tss.l4_retrieval.error_budget import starting_value_sigma_hz

    ion = Ionogram(freq_hz=np.asarray(grid_hz, dtype=float), virtual_range_m=np.zeros((len(grid_hz), 1)),
                   snr_db=np.zeros((len(grid_hz), 1)), modes=("O",))
    if rule.startswith("frac:"):
        return starting_value_sigma_hz(ion, f0_hz, "onboard", f_sigma_frac=float(rule.split(":")[1]))
    return starting_value_sigma_hz(ion, f0_hz, "onboard", rule=rule)


def tracker_start_hz(grid_hz: np.ndarray, f_first_hz: float) -> float:
    """The tracker's starting value: half a step below the first sounding (``trace_floor``).

    ``f - half`` with ``half`` the half-width of the frequency step of the column,
    as :func:`tss.l3_signal.tracker.onboard_priors` forms it.
    """
    g = np.asarray(grid_hz, dtype=float)
    d = np.diff(g)
    half = 0.5 * np.concatenate(([d[0]], 0.5 * (d[:-1] + d[1:]), [d[-1]]))
    i = int(np.argmin(np.abs(g - f_first_hz)))
    return float(g[i] - half[i])


# -- the cases -----------------------------------------------------------------------


def chapman_case(name: str, config: dict[str, Any], configuration: str, *, l0: Any = None) -> dict[str, Any]:
    """A Chapman profile of ``wp4_campaign``: noise-free O trace at the A1 sounding frequencies.

    ``l0`` replaces the profile's own L0 tier (a shifted or reshaped Chapman layer at the same
    position); the case then carries the truth state it was made from.
    """
    from dataclasses import replace

    from tss.config import load_yaml, resolve_path
    from tss.l1_propagation.lamination import geomagnetic_field_model
    from tss.registry import build
    from tss.studies import campaign_grids, platform_for
    from tss.studies import wp4_campaign as w

    conf = load_yaml(resolve_path(configuration, subdir="configurations"))
    lat, lt, *_ = w.PROFILES[name]
    platform = replace(platform_for(conf, EPOCH), lat_deg=float(lat), lon_deg=w._lon_for_local_time(lt))
    alt_m, freq_grid = campaign_grids(config)
    l0 = l0 if l0 is not None else w._l0_for(name)
    truth = l0.state_at(platform.lat_deg, platform.lon_deg, EPOCH, alt_m)
    l1 = build("l1", "analytic", modes=["O"])
    e = l1.echoes(truth, platform, np.asarray(freq_grid, dtype=float), np.random.default_rng(L1_ECHO_SEED))
    is_o = np.array([str(m) == "O" for m in e.mode]) & np.isfinite(e.group_delay_s)
    order = np.argsort(e.freq_hz[is_o])
    f = np.asarray(e.freq_hz, dtype=float)[is_o][order]
    r = 0.5 * C_LIGHT * np.asarray(e.group_delay_s, dtype=float)[is_o][order]
    f0_true = float(l1.plasma_frequency_at(truth, platform.alt_m))
    keep = f > f0_true
    field, _ = geomagnetic_field_model(platform.lat_deg, platform.lon_deg, EPOCH, platform.alt_m)
    grid = np.asarray(freq_grid, dtype=float)
    return {"label": name, "kind": "chapman", "freq_hz": f[keep], "range_m": r[keep], "f0_true_hz": f0_true,
            "f0_hz": tracker_start_hz(grid, float(f[keep][0])),
            "h_s_m": float(platform.alt_m), "field": field, "grid_hz": grid, "truth": truth,
            "platform": platform, "theta_deg": float("nan")}


def exponential_case(theta_deg: float) -> dict[str, Any]:
    """The exponential topside of ``field_inversion``, exact trace by quadrature, soundings 4 % apart."""
    from tss.interfaces import PlatformState
    from tss.l1_propagation.lamination import constant_field
    from tss.studies import field_inversion as fi

    f = fi.F_SAT_HZ * 1.04 ** np.arange(1, 54)
    r = fi.exponential_trace_m(f, math.radians(theta_deg))
    platform = PlatformState(alt_m=fi.ALT_SAT_M, lat_deg=0.0, lon_deg=0.0,
                             velocity_ned_mps=np.array([7600.0, 0.0, 0.0]), epoch=EPOCH)
    grid = np.concatenate(([fi.F_SAT_HZ], f))
    from tss.constants import density_from_plasma_frequency
    from tss.interfaces import IonosphereState

    z = np.linspace(1.0e5, fi.ALT_SAT_M, 1400)
    truth = IonosphereState(alt_m=z, ne=density_from_plasma_frequency(fi.F_SAT_HZ * np.exp((fi.ALT_SAT_M - z) / (2.0 * fi.SCALE_HEIGHT_M))),
                            lat_deg=0.0, lon_deg=0.0, epoch=EPOCH, source="exponential topside of field_inversion")
    return {"label": f"exp_theta_{theta_deg:g}", "truth": truth, "kind": "exponential", "freq_hz": f, "range_m": r,
            "f0_true_hz": fi.F_SAT_HZ, "f0_hz": tracker_start_hz(grid, float(f[0])), "h_s_m": fi.ALT_SAT_M,
            "field": constant_field(fi.F_H_HZ, math.radians(theta_deg)),
            "grid_hz": grid, "platform": platform, "theta_deg": float(theta_deg)}


# -- one case ------------------------------------------------------------------------


def _law(opts: dict[str, Any] | None = None) -> str:
    """The lamina law of the study: ``opts["lamina_law"]`` or the retrieval's default (Jackson's since 25 December 2026)."""
    from tss.l4_retrieval.lamination import DEFAULT_LAMINA_LAW

    return str((opts or {}).get("lamina_law") or DEFAULT_LAMINA_LAW)


def _solve(case: dict[str, Any], r: np.ndarray, f0: float, law: str = "linear_f") -> np.ndarray:
    """Heights of the levels of one inversion, by the law's own solver (the Monte Carlo and the direct sum use the one the chain uses)."""
    from tss.l1_propagation.lamination import (
        lamina_thicknesses_magnetoionic_law_m,
        lamina_thicknesses_magnetoionic_m,
    )

    if law == "linear_f":
        return case["h_s_m"] - np.cumsum(
            lamina_thicknesses_magnetoionic_m(r, case["freq_hz"], f0, case["h_s_m"], case["field"]))
    t, _a, _b = lamina_thicknesses_magnetoionic_law_m(r, case["freq_hz"], f0, case["h_s_m"], case["field"], law)
    return case["h_s_m"] - np.cumsum(t)


def _mc(case: dict[str, Any], z_r: np.ndarray, z_0: np.ndarray, sigma_r: float, sigma_0: float,
        use_range: bool, use_f0: bool, law: str = "linear_f") -> tuple[np.ndarray, int, int]:
    # ``z_0`` is the unit-variance draw of the f0 error (normal, or uniform for the uniform rule)
    """Empirical sigma of the height of each level, the draws used and the draws rejected."""
    from tss.l4_retrieval import error_budget as eb

    f, r, f0 = case["freq_hz"], case["range_m"], case["f0_hz"]
    zs = []
    rejected = 0
    for d in range(z_r.shape[0]):
        f0_d = f0 + (sigma_0 * z_0[d] if use_f0 else 0.0)
        if f0_d >= f[0] * (1.0 - eb.F0_TRUNCATION_EPS) or f0_d <= 0.0:
            rejected += 1
            continue
        try:
            zs.append(_solve(case, r + (sigma_r * z_r[d] if use_range else 0.0), f0_d, law))
        except ValueError:
            rejected += 1
    if len(zs) < 2:
        return np.full(f.size, np.nan), len(zs), rejected
    return np.std(np.array(zs), axis=0, ddof=1), len(zs), rejected


def production_objects(case: dict[str, Any], range_sigma_m: float, lamina_law: str | None = None) -> tuple[Any, Any, Any]:
    """The ionogram, L4 tier and profile of a noise-free case, as the chain would hand them to ``with_uncertainty``.

    The tracker's sigma is ``range_sigma_m`` at every traced sounding and its starting value is the
    case's (``trace_floor``); the profile is the inversion of the exact trace.  ``lamina_law`` ``None`` is the
    retrieval's default law (``tss.l4_retrieval.lamination.DEFAULT_LAMINA_LAW``).
    """
    from tss.interfaces import Ionogram
    from tss.l4_retrieval.lamination import LaminationRetrieval

    f, r, f0 = case["freq_hz"], case["range_m"], case["f0_hz"]
    grid = case["grid_hz"]
    vr = np.full(grid.size, np.nan)
    vr[np.searchsorted(grid, f)] = r
    sig_grid = np.full(grid.size, -1.0)
    sig_grid[np.searchsorted(grid, f)] = float(range_sigma_m)
    ion = Ionogram(freq_hz=grid, virtual_range_m=vr[:, None], snr_db=np.full((grid.size, 1), 25.0), modes=("O",),
                   flags={"range_sigma_m": sig_grid[:, None].tolist(),
                          "tracker": {"priors": {"f_n_hz": f0, "f_n_method": "trace_floor"}}})
    tier = LaminationRetrieval(magnetoionic=True, field=case["field"], lamina_law=lamina_law)
    return ion, tier, tier.invert(ion, case["platform"])


def sigma_z_levels(case: dict[str, Any], *, range_sigma_m: float, f0_frac: float | None, method: str = "normal_quadrature",
                   calibration: Any = None, lamina_law: str | None = None) -> dict[str, np.ndarray]:
    """Sigma of the height of each sounding's level (lowest frequency first), by term, metres.

    The starting value is a normal of sigma ``f0_frac`` times ``f_0``, cut off at the first sounding,
    propagated by quadrature (``method="normal_quadrature"``) or by the derivative (``"linear"``).
    ``f0_frac=None`` leaves the sigma to the tracker's rule (half a local step).
    """
    from tss.l4_retrieval import error_budget as eb

    ion, tier, prof = production_objects(case, range_sigma_m, lamina_law)
    out = eb.with_uncertainty(prof, ion, case["platform"], l4=tier, f0_method=method, f0_sigma_frac=None if f0_frac is None else float(f0_frac),
                              calibration=calibration)
    terms = out.flags["uncertainty"]["sigma_terms_m"]
    return {k: np.asarray(v, dtype=float)[:-1][::-1] for k, v in (*terms.items(), ("total", out.alt_sigma_m.tolist()))}


def run_case(args: tuple[int, dict[str, Any], dict[str, Any]]) -> dict[str, Any]:
    """Linear and Monte Carlo sigma for one case (in a worker)."""
    for name in ("OMP_NUM_THREADS", "MKL_NUM_THREADS", "OPENBLAS_NUM_THREADS"):
        os.environ.setdefault(name, "1")
    from tss.l1_propagation.lamination import lamination_jacobian
    from tss.l4_retrieval import error_budget as eb

    index, spec, opts = args
    case = (exponential_case(spec["theta_deg"]) if spec["kind"] == "exponential"
            else chapman_case(spec["name"], spec["config"], opts["configuration"]))
    f, r, f0, h_s = case["freq_hz"], case["range_m"], case["f0_hz"], case["h_s_m"]
    n = f.size
    law = _law(opts)
    z0 = _solve(case, r, f0, law)

    jac = lamination_jacobian(r, f, f0, h_s, case["field"], wrt=("range", "f0"),
                              method=opts["jacobian_method"] if law == "linear_f" else "fd", law=law)
    s = np.tril(np.ones((n, n)))
    d_r, d_0 = s @ jac["range"], s @ jac["f0"]

    sig_r_list = [float(v) for v in opts["range_sigma_m"]]
    rules = [str(v) for v in opts["f0_rules"]]
    linear: dict[str, dict[str, np.ndarray]] = {}
    for sr in sig_r_list:
        for rule in rules:
            s0 = _f0_sigma_hz(case["grid_hz"], f0, rule)
            var_r = (sr**2) * np.sum(d_r**2, axis=1)
            var_0 = (s0**2) * d_0**2
            linear[f"{sr:g}|{rule}"] = {"range": np.sqrt(var_r), "f0": np.sqrt(var_0),
                                        "total": np.sqrt(var_r + var_0), "sigma_f0_hz": s0}

    # the production path must give the same numbers as the direct sum above
    ion, tier, prof = production_objects(case, float(opts["mc_range_sigma_m"]), law)
    out = eb.with_uncertainty(prof, ion, case["platform"], l4=tier, f0_sigma_hz=linear[
        f"{float(opts['mc_range_sigma_m']):g}|{opts['mc_f0_rules'][0]}"]["sigma_f0_hz"] if
        f"{float(opts['mc_range_sigma_m']):g}|{opts['mc_f0_rules'][0]}" in linear else None)
    ref = linear.get(f"{float(opts['mc_range_sigma_m']):g}|{opts['mc_f0_rules'][0]}")
    path_check = float("nan")
    if ref is not None and np.all(np.diff(z0) < 0.0):   # monotone: profile order is the reverse of the soundings
        direct = ref["total"][::-1]
        path_check = float(np.max(np.abs(out.alt_sigma_m[:-1] - direct)) / max(float(np.max(direct)), 1.0))

    # the starting-value term by quadrature over its bounded distribution (WP6 Phase 1b): the same
    # rule as the Monte Carlo, uniform over the interval or a normal cut off at the first sounding
    quad: dict[str, np.ndarray] = {}
    if np.all(np.diff(z0) < 0.0):
        for rule in opts["mc_f0_rules"]:
            s0 = _f0_sigma_hz(case["grid_hz"], f0, rule)
            q = eb.with_uncertainty(prof, ion, case["platform"], l4=tier,
                                    f0_method="uniform_quadrature" if rule == "uniform" else "normal_quadrature",
                                    f0_sigma_hz=s0)
            quad[rule] = np.asarray(q.flags["uncertainty"]["sigma_terms_m"]["f0"], dtype=float)[:-1][::-1]

    rng = np.random.default_rng(np.random.SeedSequence([int(opts["seed"]), int(index)]))
    z_r = rng.standard_normal((int(opts["draws"]), n))
    z_norm = rng.standard_normal(int(opts["draws"]))
    z_unif = rng.uniform(-math.sqrt(3.0), math.sqrt(3.0), int(opts["draws"]))   # unit variance
    sr = float(opts["mc_range_sigma_m"])
    mc: dict[str, Any] = {}
    s_range, used, rej = _mc(case, z_r, z_norm, sr, 0.0, True, False, law)
    mc["range"] = {"sigma_z_m": s_range, "used": used, "rejected": rej}
    for rule in opts["mc_f0_rules"]:
        s0 = _f0_sigma_hz(case["grid_hz"], f0, rule)
        z_0 = z_unif if rule == "uniform" else z_norm
        s_f0, used_f, rej_f = _mc(case, z_r, z_0, 0.0, s0, False, True, law)
        s_both, used_b, rej_b = _mc(case, z_r, z_0, sr, s0, True, True, law)
        mc[f"f0|{rule}"] = {"sigma_z_m": s_f0, "used": used_f, "rejected": rej_f}
        mc[f"both|{rule}"] = {"sigma_z_m": s_both, "used": used_b, "rejected": rej_b}
    return {"index": index, "label": case["label"], "kind": case["kind"], "theta_deg": case["theta_deg"],
            "freq_hz": f, "alt_m": z0, "f0_hz": f0, "f0_true_hz": case["f0_true_hz"], "h_s_m": h_s, "linear": linear, "mc": mc,
            "quad": quad,
            "path_check": path_check, "monotone": bool(np.all(np.diff(z0) < 0.0)),
            "f_top_hz": float(f[-1]), "n": int(n)}


# -- the tables ----------------------------------------------------------------------


def _agreement(lin: np.ndarray, emp: np.ndarray, tol: float = 0.10) -> dict[str, Any]:
    ok = np.isfinite(lin) & np.isfinite(emp) & (lin > 0.0)
    if not np.any(ok):
        return {"n": 0, "within": float("nan"), "worst_ratio": float("nan"), "failing": []}
    ratio = np.full(lin.shape, np.nan)
    ratio[ok] = emp[ok] / lin[ok]
    within = np.abs(ratio[ok] - 1.0) <= tol
    bad = np.flatnonzero(ok & (np.abs(np.nan_to_num(ratio, nan=1.0) - 1.0) > tol))
    worst = float(ratio[ok][np.argmax(np.abs(ratio[ok] - 1.0))])
    return {"n": int(np.count_nonzero(ok)), "within": float(np.mean(within)), "worst_ratio": worst,
            "failing": [int(i) for i in bad]}


def summarise(results: list[dict[str, Any]], opts: dict[str, Any]) -> tuple[str, dict[str, Any], list[dict[str, Any]]]:
    base_r = float(opts["mc_range_sigma_m"])
    base_rule = str(opts["mc_f0_rules"][0])
    lines = [
        f"L4-level Monte Carlo, {opts['draws']} draws per setting (seed {opts['seed']}), range sigma "
        f"{base_r:g} m per sounding (independent), starting-value rules {', '.join(opts['mc_f0_rules'])}.",
        "",
        "The linear sigma of the height of each level, in metres, with the share of the variance that "
        "is the starting value, at the base setting (range sigma "
        f"{base_r:g} m, rule `{base_rule}`).  Levels run from the lowest sounding frequency (nearest the "
        "spacecraft) to the highest (nearest the peak).  `sigma_z/sigma_R` is the range term over the "
        "range sigma.",
        "",
        "| Case | Levels | f0 sigma (kHz) | Range term, median (min-max) | f0 term, median (min-max) | Total, median (min-max) | First / middle / last level, total | f0 share of variance, median | sigma_z/sigma_R, median |",
        "|---|---|---|---|---|---|---|---|---|",
    ]
    metrics: dict[str, Any] = {}
    rows: list[dict[str, Any]] = []
    for res in results:
        lin = res["linear"][f"{base_r:g}|{base_rule}"]
        t, a, b = lin["total"], lin["range"], lin["f0"]
        share = b**2 / np.maximum(t**2, 1e-30)
        n = res["n"]
        mid = n // 2

        def rng3(v: np.ndarray) -> str:
            return f"{np.median(v):.0f} ({np.min(v):.0f}-{np.max(v):.0f})"

        lines.append(
            f"| {res['label']} | {n} | {lin['sigma_f0_hz'] / 1e3:.1f} | {rng3(a)} | {rng3(b)} | {rng3(t)} | "
            f"{t[0]:.0f} / {t[mid]:.0f} / {t[-1]:.0f} | {np.median(share):.2f} | {np.median(a) / base_r:.2f} |")
        metrics[res["label"]] = {
            "n_levels": n, "sigma_f0_hz": lin["sigma_f0_hz"], "total_median_m": float(np.median(t)),
            "range_median_m": float(np.median(a)), "f0_median_m": float(np.median(b)),
            "f0_share_median": float(np.median(share)), "sigma_z_over_sigma_R_median": float(np.median(a) / base_r),
        }
        for key, ll in res["linear"].items():
            sr, rule = key.split("|")
            for k in range(res["n"]):
                rows.append({"case": res["label"], "range_sigma_m": float(sr), "f0_rule": rule, "level": k,
                             "freq_hz": float(res["freq_hz"][k]), "alt_m": float(res["alt_m"][k]),
                             "sigma_range_m": float(ll["range"][k]), "sigma_f0_m": float(ll["f0"][k]),
                             "sigma_total_m": float(ll["total"][k]), "sigma_f0_hz": float(ll["sigma_f0_hz"])})

    # the sensitivity: the median total sigma for every setting, over the Chapman cases and over the exponential ones
    lines += ["", "Median over levels of the linear total sigma (m), by setting; the first row of each group is the "
              "Chapman cases (median over cases), the second the exponential cases.", "",
              "| Range sigma (m) | " + " | ".join(f"f0 `{r}`" for r in opts["f0_rules"]) + " |",
              "|---|" + "---|" * len(opts["f0_rules"])]
    for kind, label in (("chapman", "Chapman"), ("exponential", "exponential")):
        sel = [r for r in results if r["kind"] == kind]
        if not sel:
            continue
        for sr in opts["range_sigma_m"]:
            cells = []
            for rule in opts["f0_rules"]:
                cells.append(f"{np.median([np.median(r['linear'][f'{float(sr):g}|{rule}']['total']) for r in sel]):.0f}")
            lines.append(f"| {label}, {float(sr):g} | " + " | ".join(cells) + " |")

    lines += ["", "Linear sigma against the Monte Carlo: the share of levels within 10 %, the worst ratio "
              "(Monte Carlo over linear) and the draws used.", "",
              "| Case | Term | Setting | Levels within 10 % | Worst ratio | Draws used (rejected) | Failing levels (MHz) |",
              "|---|---|---|---|---|---|---|"]
    agree: dict[str, Any] = {}
    for res in results:
        for key, m in res["mc"].items():
            term, _, rule = key.partition("|")
            rule = rule or base_rule
            lin = res["linear"][f"{base_r:g}|{rule}"]
            ref = {"range": lin["range"], "f0": lin["f0"], "both": lin["total"]}[term]
            ag = _agreement(ref, m["sigma_z_m"])
            agree[f"{res['label']}|{key}"] = {**ag, "used": m["used"], "rejected": m["rejected"]}
            fail = ", ".join(f"{res['freq_hz'][i] / 1e6:.2f}" for i in ag["failing"][:6])
            if len(ag["failing"]) > 6:
                fail += f", ... ({len(ag['failing'])} in all)"
            lines.append(f"| {res['label']} | {term} | {rule if term != 'range' else '-'} | {100 * ag['within']:.0f} % "
                         f"| {ag['worst_ratio']:.2f} | {m['used']} ({m['rejected']}) | {fail or '-'} |")
    metrics["agreement"] = {k: {kk: vv for kk, vv in v.items() if kk != "failing"} | {"n_failing": len(v["failing"])}
                            for k, v in agree.items()}
    checks = [r["path_check"] for r in results if np.isfinite(r["path_check"])]
    lines += ["", f"Check: `with_uncertainty` through the L4 tier gives the same sigma as the direct sum, "
              f"to {max(checks) if checks else float('nan'):.1e} of the largest sigma, over {len(checks)} monotone cases."]
    nonmono = [r["label"] for r in results if not r["monotone"]]
    if nonmono:
        lines.append(f"Non-monotone noise-free profiles (not mapped through the tier): {', '.join(nonmono)}.")
    return "\n".join(lines) + "\n", metrics, rows


def _specs(opts: dict[str, Any], config: dict[str, Any]) -> list[dict[str, Any]]:
    from tss.studies import field_inversion as fi
    from tss.studies import wp4_campaign as w

    names = list(opts["profiles"] or w.PROFILES)
    thetas = list(opts["theta_deg"] or fi.ANGLES_DEG)
    return ([{"kind": "chapman", "name": n, "config": config} for n in names]
            + [{"kind": "exponential", "theta_deg": float(t)} for t in thetas])


@register_study(
    "wp6_uncertainty",
    description="WP6 Phase 1a: linear against Monte Carlo sigma of the retrieved heights, at L4 level",
    work_packages=["WP6"],
    claims=["C2"],
    status="implemented",
    requirements=["SCI-18", "INS-05"],
)
def run(out_dir: Path, *, config: dict[str, Any], manifest: Any) -> StudyResult:
    opts = {**DEFAULTS, **dict(config.get("wp6_uncertainty", {}) or {})}
    manifest.seeds = {**dict(getattr(manifest, "seeds", {}) or {}), "wp6_uncertainty_draws": int(opts["seed"]),
                      "l1_echoes": L1_ECHO_SEED}
    specs = _specs(opts, config)
    jobs = [(i, s, opts) for i, s in enumerate(specs)]
    workers = int(opts["workers"] or min(len(jobs), max((os.cpu_count() or 2) - 2, 1), 8))
    if workers <= 1:
        results = [run_case(j) for j in jobs]
    else:
        with ProcessPoolExecutor(max_workers=workers) as ex:
            results = list(ex.map(run_case, jobs))
    results.sort(key=lambda r: r["index"])
    text, metrics, rows = summarise(results, opts)

    levels = out_dir / "wp6_uncertainty_levels.csv"
    with levels.open("w", encoding="utf-8", newline="") as fh:
        wr = csv.DictWriter(fh, fieldnames=list(rows[0]))
        wr.writeheader()
        wr.writerows(rows)
    mc_rows = []
    for res in results:
        for key, m in res["mc"].items():
            for k in range(res["n"]):
                mc_rows.append({"case": res["label"], "term": key, "level": k, "freq_hz": float(res["freq_hz"][k]),
                                "sigma_mc_m": float(m["sigma_z_m"][k])})
    mc_path = out_dir / "wp6_uncertainty_mc.csv"
    with mc_path.open("w", encoding="utf-8", newline="") as fh:
        wr = csv.DictWriter(fh, fieldnames=list(mc_rows[0]))
        wr.writeheader()
        wr.writerows(mc_rows)
    jpath = out_dir / "wp6_uncertainty.json"
    jpath.write_text(json.dumps({"options": {k: v for k, v in opts.items()}, "metrics": metrics}, indent=2,
                                default=str), encoding="utf-8")
    return StudyResult(outputs=[levels, mc_path, jpath], summary=text, metrics=metrics)
