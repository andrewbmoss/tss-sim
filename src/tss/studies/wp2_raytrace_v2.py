"""Layer: studies
WP: WP2
Claims: C1, C2
Status: implemented
Requirements: INS-01a, INS-01b

WP2 P1, the V2 case for L1: the analytic tier against PHaRLAP at vertical incidence.

THE QUESTION
------------
At vertical incidence in a horizontally uniform ionosphere the analytic tier
(:mod:`tss.l1_propagation.analytic`) and the ray-traced tier
(:mod:`tss.l1_propagation.raytrace`, PHaRLAP ``raytrace_3d``) must give the same
group path.  How far apart are they, for the ionospheres and the orbits the
trade study will use, in the ordinary and the extraordinary mode?  If they agree
to within a range cell, the analytic tier is usable for the sweeps the ray
tracer is too slow for (``docs/verification.md``, V2).

THE CASES
---------
The six Chapman classes of ``wp4_campaign`` (the ionospheres the pipeline's
acceptance studies use), the field of IGRF at the case's latitude, and the
platform at 500 km at latitudes 0, 45 and 70 deg, then at 900 and 1400 km at 45
deg.  Six controls repeat the 500 km case at 45 deg with no field (the analytic tier then uses the
field-free group index and PHaRLAP traces the no-field wave), to separate what the field does from what the ray tracer does.  The truth is the L0 ``chapman`` tier on a 5 km altitude grid to 2000 km, and
the same ``IonosphereState`` goes to both tiers, so the field, the density and
the collision frequency are identical on the two sides and what differs is the
propagation.  ``n_freq`` sounding frequencies (48) run from 0.9 of the plasma frequency at
the spacecraft to 1.06 of the extraordinary cutoff of the peak, so every case has
rows that are evanescent, reflected and penetrating, and rows within a percent
of a cutoff, where the group path diverges and the two tiers are most likely to
differ.

THE CRITERION
-------------
Stated before the first run (project note, WP2 P1, 24 December 2026): the
virtual ranges agree when they differ by at most one range cell, taken as 1.0 km,
the finest cell of the baseline sweep (``docs/ins09.md``).  The statement for the
V2 case is the largest difference, its 95th percentile, the share of reflected
rows within the cell, and the rows where the two tiers disagree on whether there
is an echo at all.  PHaRLAP also traces the ordinary branch just below the plasma
frequency at the spacecraft (the Z trace, 1 < X < 1 + Y), which the analytic tier
does not generate (its docstring says so).  Those rows are counted apart as
``z_branch`` and are not disagreements.  Reflection height, absorption and amplitude are compared as
well and carry no criterion.

RUNNING
-------
The ray files come from PHaRLAP, on the machine that has it.  First write the
requests and trace them::

    tss study wp2_raytrace_v2 --set wp2_raytrace_v2.generate=true --out results/wp2_raytrace_v2

``generate=true`` writes one request for each case under ``data/bridge/python/``
and runs ``matlab -batch`` once over all of them.  Without it, or when a ray file
is missing, the study writes the requests and stops with exit status 3 naming the
MATLAB command.  Options under ``wp2_raytrace_v2``: ``profiles``,
``latitudes_deg``, ``altitudes_km``, ``n_freq``, ``bridge_dir``, ``generate``, ``no_field_control``.
"""

from __future__ import annotations

import csv
import dataclasses
import json
import math
import shutil
from pathlib import Path
from typing import Any

import numpy as np

from tss.constants import C_LIGHT, gyrofrequency, plasma_frequency, x_mode_cutoff
from tss.studies import StudyInputMissing, StudyResult, register_study

EPOCH = "2026-03-21T12:00:00Z"
#: The generator the L1 tiers are handed.  Neither tier draws from it (the analytic tier at vertical incidence and the ray reader are deterministic), so no result depends on it.
L1_ECHO_SEED = 0
LON_DEG = 0.0
RANGE_CELL_KM = 1.0
#: The range cell of the A1 stepped sweep is 1.0 km above 3 MHz and 9.1 km at 0.33 MHz (``docs/drift-mode.md``), which is 3 MHz / f.
CELL_KNEE_MHZ = 3.0
N_FREQ = 48
ALT_GRID_M = np.arange(9.0e4, 2.0e6 + 1.0, 5.0e3)
#: (latitude, altitude km): the baseline orbit at three latitudes, then the other orbits at 45 deg
DEFAULT_GEOMETRIES = ((0.0, 500.0), (45.0, 500.0), (70.0, 500.0), (45.0, 900.0), (45.0, 1400.0))


def as_list(value: Any) -> list[Any]:
    if value is None:
        return []
    if isinstance(value, str):
        return [v.strip() for v in value.strip().strip("[]").split(",") if v.strip()]
    return list(value)


def _write_csv(path: Path, rows: list[dict[str, Any]]) -> None:
    keys: list[str] = []
    for r in rows:
        keys += [k for k in r if k not in keys]
    with path.open("w", encoding="utf-8", newline="") as fh:
        wr = csv.DictWriter(fh, fieldnames=keys)
        wr.writeheader()
        wr.writerows(rows)


def cell_km(freq_mhz: float) -> float:
    """The range cell at a sounding frequency: 1.0 km from 3 MHz up, and 3 MHz / f below it (9.1 km at 0.33 MHz)."""
    return max(RANGE_CELL_KM, CELL_KNEE_MHZ / float(freq_mhz))


def step_khz(freq_mhz: float, *, goal: bool = False) -> float:
    """The A1 frequency step at a sounding frequency, kHz: INS-02's min(0.05 f, 150 kHz), or its goal min(0.025 f, 150 kHz)."""
    return min((0.025 if goal else 0.05) * float(freq_mhz) * 1e3, 150.0)


def case_list(profiles: list[str], geometries: list[tuple[float, float]], *, control: bool = True) -> list[dict[str, Any]]:
    """The cases: each profile at each geometry with the field, then (``control``) each profile again with no field at the
    first 500 km geometry, which separates what the field does from what the ray tracer does."""
    cases = [{"case": f"{p}:{lat:g}:{alt:g}", "profile": p, "lat_deg": lat, "platform_alt_km": alt, "field": True}
             for p in profiles for lat, alt in geometries]
    if control:
        lat, alt = next((g for g in geometries if g[1] == 500.0), geometries[0])
        cases += [{"case": f"{p}:{lat:g}:{alt:g}:nofield", "profile": p, "lat_deg": lat, "platform_alt_km": alt, "field": False}
                  for p in profiles]
    return cases


def case_inputs(case: dict[str, Any], n_freq: int):
    """The truth state, the platform and the sounding frequencies of one case."""
    from tss.interfaces import PlatformState
    from tss.studies import wp4_campaign as w

    truth = w._l0_for(case["profile"]).state_at(case["lat_deg"], LON_DEG, EPOCH, ALT_GRID_M)
    state = truth if case.get("field", True) else dataclasses.replace(truth, b_field_t=None)
    sat_m = case["platform_alt_km"] * 1e3
    platform = PlatformState(alt_m=sat_m, lat_deg=case["lat_deg"], lon_deg=LON_DEG, epoch=EPOCH)
    alt = np.asarray(truth.alt_m, dtype=float)
    ne = np.asarray(truth.ne, dtype=float)
    f_n = plasma_frequency(ne)
    i_pk = int(np.argmax(ne))
    b = np.asarray(truth.b_field_t, dtype=float)
    f_ce_pk = float(gyrofrequency(np.sqrt(np.sum(b[:, i_pk] ** 2))))
    f_sat = float(np.interp(sat_m, alt, f_n))
    f_hi = 1.06 * float(x_mode_cutoff(float(f_n[i_pk]), f_ce_pk))
    return state, platform, np.linspace(0.9 * f_sat, f_hi, int(n_freq))


#: How far the ray tracer is pushed to see how much of the difference is its own numerical noise: a tighter tolerance and a finer grid.
SENSITIVITY_VARIANTS = {
    "toolkit_tolerance": {"tolerance": (1e-8, 0.01, 5.0), "tolerance_fallback": ()},
    "tolerance_1e-12": {"tolerance": (1e-12, 0.001, 1.0), "tolerance_fallback": ()},
    "grid": {"grid_step_km": 2.5, "tolerance_fallback": ()},
}
#: A row is near its cutoff when the virtual range is more than this many times the geometric range to the reflection point.
NEAR_CUTOFF_RETARDATION = 2.0


def compare_case(case: dict[str, Any], state, platform, freqs, ray_tier, analytic) -> list[dict[str, Any]]:
    """One row per mode and frequency: the two tiers' answers side by side."""
    rng = np.random.default_rng(L1_ECHO_SEED)
    ea = analytic.echoes(state, platform, freqs, rng)
    ep = ray_tier.echoes(state, platform, freqs, rng)
    ra_all = 0.5 * C_LIGHT * np.asarray(ea.group_delay_s, dtype=float) / 1e3
    rp_all = 0.5 * C_LIGHT * np.asarray(ep.group_delay_s, dtype=float) / 1e3
    n_f = len(freqs)
    # The analytic range's slope against frequency, to say what frequency shift a range difference is equivalent to.
    slope = np.full(len(ra_all), np.nan)
    for m in range(len(ra_all) // n_f):
        sl = slice(m * n_f, (m + 1) * n_f)
        ok = np.isfinite(ra_all[sl])
        if ok.sum() >= 3:
            g = np.full(n_f, np.nan)
            g[ok] = np.gradient(ra_all[sl][ok], np.asarray(ea.freq_hz)[sl][ok])
            slope[sl] = g
    rows = []
    for k in range(len(ea.freq_hz)):
        fa, fp = str(ea.flags[k] or ""), str(ep.flags[k] or "")
        ra, rp = float(ra_all[k]), float(rp_all[k])
        both = math.isfinite(ra) and math.isfinite(rp)
        geometric_km = (float(platform.alt_m) - float(ea.reflection_alt_m[k])) / 1e3 if math.isfinite(ra) else math.nan
        retardation = ra / geometric_km if math.isfinite(ra) and geometric_km > 0 else math.nan
        diff = rp - ra if both else math.nan
        eq_khz = abs(diff / slope[k]) / 1e3 if both and math.isfinite(slope[k]) and slope[k] != 0 else math.nan
        within_cell = bool(both and abs(diff) <= cell_km(float(ea.freq_hz[k]) / 1e6))
        rows.append({
            **{key: case[key] for key in ("case", "profile", "lat_deg", "platform_alt_km", "field")},
            "mode": str(ea.mode[k]), "freq_mhz": float(ea.freq_hz[k]) / 1e6,
            "analytic_flag": fa or "echo", "pharlap_flag": fp or "echo",
            # Where the analytic tier has no echo because the wave is evanescent at the spacecraft, PHaRLAP traces the
            # ordinary branch below the plasma frequency (the Z trace, 1 < X < 1 + Y), which the analytic tier does not
            # generate (its docstring says so), or fails to trace it, or does not trace the whistler branch.  None of
            # these is a disagreement about the ordinary or the extraordinary echo.
            "other_branch": fa == "evanescent" and fp != "evanescent",
            "analytic_range_km": ra, "pharlap_range_km": rp,
            "range_diff_km": diff, "range_diff_relative": diff / ra if both and ra > 0 else math.nan,
            "cell_km": cell_km(float(ea.freq_hz[k]) / 1e6),
            "within_cell": within_cell,
            "retardation": retardation,
            "near_cutoff": bool(math.isfinite(retardation) and retardation > NEAR_CUTOFF_RETARDATION),
            "equivalent_freq_shift_khz": eq_khz,
            "step_khz": step_khz(float(ea.freq_hz[k]) / 1e6),
            # The agreement rule (Andrew, 24 Dec 2026, "Single rule"): within one range cell, or within one A1 frequency step.
            "agrees": bool(both and (within_cell or eq_khz <= step_khz(float(ea.freq_hz[k]) / 1e6))),
            "agrees_goal": bool(both and (within_cell or eq_khz <= step_khz(float(ea.freq_hz[k]) / 1e6, goal=True))),
            "analytic_refl_km": float(ea.reflection_alt_m[k]) / 1e3, "pharlap_refl_km": float(ep.reflection_alt_m[k]) / 1e3,
            "refl_diff_km": (float(ep.reflection_alt_m[k]) - float(ea.reflection_alt_m[k])) / 1e3 if both else math.nan,
            "analytic_absorption_db": float(ea.absorption_db[k]), "pharlap_absorption_db": float(ep.absorption_db[k]),
            "absorption_diff_db": float(ep.absorption_db[k]) - float(ea.absorption_db[k]) if both else math.nan,
            "amplitude_diff_db": float(ep.amplitude_db[k]) - float(ea.amplitude_db[k]) if both else math.nan,
            "lateral_offset_km": math.hypot(float(ray_tier.last_rays["north_refl_m"][k]),
                                            float(ray_tier.last_rays["east_refl_m"][k])) / 1e3
            if fp == "" else math.nan,
            "pharlap_tol_step": int(ray_tier.last_rays["tol_step"][k]) if math.isfinite(ray_tier.last_rays["tol_step"][k]) else 0,
        })
    return rows


def _stats(sel: list[dict[str, Any]]) -> dict[str, Any]:
    """The range statistics of a set of rows that have an echo in both tiers."""
    d = np.array([abs(r["range_diff_km"]) for r in sel])
    rel = np.array([abs(r["range_diff_relative"]) for r in sel])
    return {
        "n": len(sel),
        "share_within_flat_1km": float(np.mean(d <= RANGE_CELL_KM)) if d.size else math.nan,
        "mean_signed_relative": float(np.mean([r["range_diff_relative"] for r in sel])) if sel else math.nan,
        "max_abs_range_diff_km": float(d.max()) if d.size else math.nan,
        "p95_abs_range_diff_km": float(np.percentile(d, 95)) if d.size else math.nan,
        "median_abs_range_diff_km": float(np.median(d)) if d.size else math.nan,
        "max_abs_range_diff_relative": float(rel.max()) if rel.size else math.nan,
        "share_within_cell": float(np.mean([r["within_cell"] for r in sel])) if sel else math.nan,
    }


def summarise(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Per case and mode, then per mode over the cases with the field (``all``) and over the no-field controls (``nofield``).

    ``bulk`` is the rows away from the cutoff (retardation up to :data:`NEAR_CUTOFF_RETARDATION`), ``near`` the rest.
    """
    out = []
    keys = sorted({(r["case"], r["mode"]) for r in rows}) + [(g, m) for g in ("all", "nofield") for m in ("O", "X")]
    for case, mode in keys:
        sel = [r for r in rows if r["mode"] == mode and (case == "all" and r["field"] or case == "nofield" and not r["field"]
                                                           or r["case"] == case)]
        if not sel:
            continue
        both = [r for r in sel if math.isfinite(r["range_diff_km"])]
        bulk = [r for r in both if not r["near_cutoff"]]
        near = [r for r in both if r["near_cutoff"]]
        beyond = [r for r in both if not r["within_cell"]]
        eq = np.array([r["equivalent_freq_shift_khz"] for r in beyond if math.isfinite(r["equivalent_freq_shift_khz"])])
        disagree = [r for r in sel if r["analytic_flag"] != r["pharlap_flag"] and not r["other_branch"]]
        ratios = [r["pharlap_absorption_db"] / r["analytic_absorption_db"] for r in both if r["analytic_absorption_db"] > 0]
        out.append({
            "case": case, "mode": mode, "n_rows": len(sel), "n_both_echo": len(both),
            **{k: v for k, v in _stats(both).items() if k != "n"},
            **{f"bulk_{k}": v for k, v in _stats(bulk).items()},
            **{f"near_{k}": v for k, v in _stats(near).items()},
            "n_beyond_cell": len(beyond),
            "n_agree": sum(r["agrees"] for r in both), "n_disagree": sum(not r["agrees"] for r in both),
            "share_agree": float(np.mean([r["agrees"] for r in both])) if both else math.nan,
            "n_disagree_goal": sum(not r["agrees_goal"] for r in both),
            "bulk_n_disagree": sum(not r["agrees"] for r in bulk), "near_n_disagree": sum(not r["agrees"] for r in near),
            "beyond_cell_max_equivalent_freq_shift_khz": float(eq.max()) if eq.size else math.nan,
            "beyond_cell_median_equivalent_freq_shift_khz": float(np.median(eq)) if eq.size else math.nan,
            "n_flag_disagreements": len(disagree),
            "n_other_branch": sum(bool(r["other_branch"]) for r in sel),
            "n_fallback_tolerance": sum(r["pharlap_tol_step"] > 1 for r in sel),
            "max_abs_refl_diff_km": float(max((abs(r["refl_diff_km"]) for r in both), default=math.nan)),
            "max_abs_absorption_diff_db": float(np.nanmax([abs(r["absorption_diff_db"]) for r in both])) if both else math.nan,
            "median_absorption_ratio": float(np.median(ratios)) if ratios else math.nan,
            "max_abs_amplitude_diff_db": float(np.nanmax([abs(r["amplitude_diff_db"]) for r in both])) if both else math.nan,
            "max_lateral_offset_km": float(np.nanmax([r["lateral_offset_km"] for r in both])) if both else math.nan,
        })
    return out


def self_consistency(base: Any, variant: Any, freqs: np.ndarray, platform: Any, state: Any) -> list[dict[str, Any]]:
    """PHaRLAP's range at the tier's settings against its range at the toolkit's own tolerance, a tighter tolerance or a finer grid, row by row."""
    rng = np.random.default_rng(L1_ECHO_SEED)
    eb = base.echoes(state, platform, freqs, rng)
    ev = variant.echoes(state, platform, freqs, rng)
    rb = 0.5 * C_LIGHT * np.asarray(eb.group_delay_s, dtype=float) / 1e3
    rv = 0.5 * C_LIGHT * np.asarray(ev.group_delay_s, dtype=float) / 1e3
    out = []
    for k in range(len(rb)):
        if math.isfinite(rb[k]) and math.isfinite(rv[k]):
            geometric = (float(platform.alt_m) - float(eb.reflection_alt_m[k])) / 1e3
            ret = rb[k] / geometric if geometric > 0 else math.nan
            out.append({"mode": str(eb.mode[k]), "freq_mhz": float(eb.freq_hz[k]) / 1e6, "range_diff_km": float(rv[k] - rb[k]),
                        "retardation": ret, "near_cutoff": bool(math.isfinite(ret) and ret > NEAR_CUTOFF_RETARDATION)})
    return out


def _md_summary(summary: list[dict[str, Any]], rows: list[dict[str, Any]], n_cases: int, prov: dict[str, Any],
                selfc: dict[str, list[dict[str, Any]]]) -> str:
    groups = {(s["case"], s["mode"]): s for s in summary if s["case"] in ("all", "nofield")}
    lines = [
        f"PHaRLAP raytrace_3d against the analytic tier, vertical incidence, {n_cases} cases (six Chapman classes, "
        f"IGRF field, horizontally uniform, {N_FREQ} frequencies each, O and X; the controls repeat the 500 km case "
        "with no field).  Virtual range is half the round-trip group range.  "
        f"Criterion: at most one range cell of the A1 stepped sweep, {RANGE_CELL_KM:.1f} km from {CELL_KNEE_MHZ:g} MHz up and "
        f"{CELL_KNEE_MHZ:g} MHz / f below (9.1 km at 0.33 MHz); the share within a flat {RANGE_CELL_KM:.1f} km is given beside it.  "
        "**Agreement rule** (Andrew, 24 Dec 2026): a row with an echo in both tiers agrees if its virtual range is within one cell, or if "
        "the frequency shift that would remove the difference (the range difference over the analytic range's slope) is within one A1 "
        "step, min(0.05 f, 150 kHz) from INS-02; the stricter goal step min(0.025 f, 150 kHz) is counted beside it.  The tiers must also "
        "agree on whether there is an echo.  The split into rows near and away from the cutoff, a virtual range of more than "
        f"{NEAR_CUTOFF_RETARDATION:g} times the geometric range to the reflection point, is descriptive only and does not enter the rule.", "",
        "| Rows | Mode | Echo in both | Largest (km) | 95th percentile (km) | Median (km) | Within one cell | "
        "Agree by the rule (rows that fail; at the goal step) | "
        "Away from cutoff: median / largest (km), within cell | Near cutoff: n, largest (km), largest equivalent frequency shift (kHz) | "
        "Disagree on echo | Other branch (analytic evanescent) |", "|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for g, label in (("all", "with the field"), ("nofield", "no field (control)")):
        for m in ("O", "X"):
            s = groups.get((g, m))
            if s is None or (g == "nofield" and m == "X"):
                continue
            near_eq = max((r["equivalent_freq_shift_khz"] for r in rows
                           if r["mode"] == m and r["field"] == (g == "all") and r["near_cutoff"]
                           and math.isfinite(r["equivalent_freq_shift_khz"])), default=math.nan)
            lines.append(
                f"| {label} | {m} | {s['n_both_echo']} of {s['n_rows']} | {s['max_abs_range_diff_km']:.2f} | "
                f"{s['p95_abs_range_diff_km']:.2f} | {s['median_abs_range_diff_km']:.3f} | {100 * s['share_within_cell']:.1f} % | "
                f"{100 * s['share_agree']:.1f} % ({s['n_disagree']}; {s['n_disagree_goal']}) | "
                f"{s['bulk_median_abs_range_diff_km']:.2f} / {s['bulk_max_abs_range_diff_km']:.2f}, "
                f"{100 * s['bulk_share_within_cell']:.1f} % | {s['near_n']}, {s['near_max_abs_range_diff_km']:.1f}, {near_eq:.1f} | "
                f"{s['n_flag_disagreements']} | {s['n_other_branch']} |")
    lines.append("")
    for g, label in (("all", "With the field"), ("nofield", "With no field")):
        parts = []
        for m in ("O", "X"):
            s = groups.get((g, m))
            if s is None or (g == "nofield" and m == "X"):
                continue
            parts.append(f"{m}: reflection height {s['max_abs_refl_diff_km']:.2f} km, absorption {s['max_abs_absorption_diff_db']:.2f} dB "
                         f"(PHaRLAP over analytic, median ratio {s['median_absorption_ratio']:.2f}), amplitude "
                         f"{s['max_abs_amplitude_diff_db']:.2f} dB, lateral offset {s['max_lateral_offset_km']:.1f} km")
        lines.append(f"{label}, largest differences: " + "; ".join(parts) + ".")
    lines.append("")
    if selfc:
        lines += ["PHaRLAP against itself, the 45 deg, 500 km cases with the field (the range at the tier's settings, 1e-10 with steps "
                  "0.001 to 1 km on a 5 km grid, against the range at the toolkit's suggested tolerance 1e-8 with steps 0.01 to 5 km, at 1e-12, and on a 2.5 km grid), rows with an echo in both:", "",
                  "| Change | Mode | Rows | Median (km) | 95th percentile (km) | Largest away from cutoff (km) | Largest near cutoff (km) |",
                  "|---|---|---|---|---|---|---|"]
        for name, rws in selfc.items():
            for m in ("O", "X"):
                sel = [r for r in rws if r["mode"] == m]
                if not sel:
                    continue
                d = np.array([abs(r["range_diff_km"]) for r in sel])
                far = [abs(r["range_diff_km"]) for r in sel if not r["near_cutoff"]]
                near = [abs(r["range_diff_km"]) for r in sel if r["near_cutoff"]]
                lines.append(f"| {name} | {m} | {len(sel)} | {np.median(d):.3f} | {np.percentile(d, 95):.2f} | "
                             f"{max(far, default=math.nan):.2f} | {max(near, default=math.nan):.1f} |")
        lines.append("")
    dis = [r for r in rows if r["analytic_flag"] != r["pharlap_flag"] and not r["other_branch"]]
    if dis:
        lines += ["Rows where the tiers disagree on whether there is an echo (first 12):", "",
                  "| Case | Mode | Frequency (MHz) | Analytic | PHaRLAP |", "|---|---|---|---|---|"]
        lines += [f"| {r['case']} | {r['mode']} | {r['freq_mhz']:.4f} | {r['analytic_flag']} | {r['pharlap_flag']} |"
                  for r in dis[:12]]
        lines.append("")
    lines += ["Worst cases by largest range difference away from the cutoff:", "",
              "| Case | Mode | Largest away from cutoff (km) | Largest overall (km) | Within one cell |", "|---|---|---|---|---|"]
    per = sorted((s for s in summary if s["case"] not in ("all", "nofield") and math.isfinite(s["bulk_max_abs_range_diff_km"])),
                 key=lambda s: -s["bulk_max_abs_range_diff_km"])
    lines += [f"| {s['case']} | {s['mode']} | {s['bulk_max_abs_range_diff_km']:.2f} | {s['max_abs_range_diff_km']:.2f} | "
              f"{100 * s['share_within_cell']:.0f} % |" for s in per[:8]]
    n_tr = sum(r["pharlap_tol_step"] > 0 for r in rows)
    n_fb = sum(r["pharlap_tol_step"] > 1 for r in rows)
    fb_text = ", ".join(f"{sum(r['pharlap_tol_step'] == st for r in rows)} at setting {st}" for st in (2, 3)) + " (settings in the sidecar)"
    lines += ["", f"PHaRLAP {prov.get('pharlap_version', 'unknown')}; tolerance {prov.get('tolerance')} "
                  f"({n_fb} of the {n_tr} traced rows ran out of path points and were traced again at the next setting, {fb_text}); grid step "
                  f"{prov.get('grid_step_km')} km.  The analytic tier reads the profile linearly between its 5 km nodes and "
                  "integrates a plane-stratified path; PHaRLAP interpolates its grid smoothly and traces a spherical, "
                  "WGS84 path.  Both go through the same state, field and collision frequency, so none of the difference "
                  "is in the inputs.  The analytic absorption is field-free and PHaRLAP's is magnetoionic."]
    return "\n".join(lines) + "\n"


@register_study(
    "wp2_raytrace_v2",
    description="WP2 P1, V2 for L1: the analytic tier against PHaRLAP ray tracing at vertical incidence",
    work_packages=["WP2", "WP8"],
    claims=["C1", "C2"],
    status="implemented",
    requirements=["INS-01a", "INS-01b"],
)
def run(out_dir: Path, *, config: dict[str, Any], manifest: Any) -> StudyResult:
    from tss.config import repo_root
    from tss.l1_propagation.analytic import AnalyticPropagation
    from tss.l1_propagation.raytrace import RaytracePropagation
    from tss.studies import wp4_campaign as w

    manifest.seeds.update({"l1_echoes": L1_ECHO_SEED})
    opts = dict(config.get("wp2_raytrace_v2", {}) or {})
    profiles = [str(x) for x in as_list(opts.get("profiles"))] or list(w.PROFILES)
    lats = [float(x) for x in as_list(opts.get("latitudes_deg"))]
    alts = [float(x) for x in as_list(opts.get("altitudes_km"))]
    geoms = [(la, al) for la in lats for al in alts] if lats and alts else list(DEFAULT_GEOMETRIES)
    flag = lambda key, default: str(opts.get(key, default)).lower() in ("1", "true", "yes")  # noqa: E731
    control, sensitivity, generate = flag("no_field_control", True), flag("sensitivity", True), flag("generate", False)
    n_freq = int(opts.get("n_freq", N_FREQ))
    bridge = Path(opts.get("bridge_dir") or repo_root() / "data" / "bridge")

    cases = case_list(profiles, geoms, control=control)
    tiers = {"base": RaytracePropagation(bridge_dir=bridge)}
    if sensitivity:
        tiers.update({k: RaytracePropagation(bridge_dir=bridge, **v) for k, v in SENSITIVITY_VARIANTS.items()})
    analytic = AnalyticPropagation()
    inputs = {c["case"]: case_inputs(c, n_freq) for c in cases}
    #: the sensitivity cases: the first 500 km geometry, with the field
    sens_cases = [c for c in cases if c["field"] and (c["lat_deg"], c["platform_alt_km"]) == next(
        (g for g in geoms if g[1] == 500.0), geoms[0])] if sensitivity else []
    jobs = [(c["case"], "base", c) for c in cases] + [(c["case"], v, c) for c in sens_cases for v in tiers if v != "base"]
    reqs = {(k, v): tiers[v].build_request(*inputs[k], ) for k, v, _ in jobs}
    missing = [(k, v) for k, v, _ in jobs if not tiers[v].rays_path(reqs[(k, v)]).is_file()]
    if missing and generate:
        for k, v in missing:
            tiers[v].write_request(reqs[(k, v)])
        tiers["base"].run_matlab([reqs[m] for m in missing])
        missing = [(k, v) for k, v, _ in jobs if not tiers[v].rays_path(reqs[(k, v)]).is_file()]
    if missing:
        for k, v in missing:
            tiers[v].write_request(reqs[(k, v)])
        first = reqs[missing[0]]
        raise StudyInputMissing(
            f"{len(missing)} of {len(jobs)} PHaRLAP ray files are not in {bridge / 'matlab'}.  The requests were written to "
            f"{bridge / 'python'}.  Trace them on the machine with MATLAB and PHaRLAP, for example the first:\n"
            f"    matlab -batch \"{tiers['base'].matlab_command(first)}\"\n"
            "or run this study again with --set wp2_raytrace_v2.generate=true, which traces all of them in one MATLAB session."
        )

    rows: list[dict[str, Any]] = []
    selfc: dict[str, list[dict[str, Any]]] = {v: [] for v in tiers if v != "base"}
    prov: dict[str, Any] = {}
    out_dir.mkdir(parents=True, exist_ok=True)
    outputs: list[Path] = []
    for k, v, c in jobs:
        state, platform, freqs = inputs[k]
        if v == "base":
            rows += compare_case(c, state, platform, freqs, tiers["base"], analytic)
            prov = tiers["base"].last_provenance or prov
        else:
            selfc[v] += self_consistency(tiers["base"], tiers[v], freqs, platform, state)
        req = reqs[(k, v)]
        for p in (bridge / "python" / req.request_name, bridge / "python" / req.profile_name, tiers[v].rays_path(req),
                  tiers[v].rays_path(req).with_suffix(".json")):
            if p.is_file():
                manifest.add_input(p, role=f"PHaRLAP V2 case {k} ({v})")
                if p.parent.resolve() != out_dir.resolve() and not (out_dir / p.name).is_file():
                    shutil.copy2(p, out_dir / p.name)
                    outputs.append(out_dir / p.name)
    summary = summarise(rows)
    _write_csv(out_dir / "wp2_raytrace_v2_rows.csv", rows)
    _write_csv(out_dir / "wp2_raytrace_v2_summary.csv", summary)
    outputs += [out_dir / "wp2_raytrace_v2_rows.csv", out_dir / "wp2_raytrace_v2_summary.csv"]
    self_rows = [{"change": name, **r} for name, rws in selfc.items() for r in rws]
    if self_rows:
        _write_csv(out_dir / "wp2_raytrace_v2_self_consistency.csv", self_rows)
        outputs.append(out_dir / "wp2_raytrace_v2_self_consistency.csv")
    (out_dir / "wp2_raytrace_v2.json").write_text(json.dumps(
        {"epoch": EPOCH, "range_cell_km": RANGE_CELL_KM, "near_cutoff_retardation": NEAR_CUTOFF_RETARDATION, "n_freq": n_freq,
         "cases": cases, "summary": summary, "provenance": prov}, indent=1, default=float) + "\n", encoding="utf-8")
    outputs.append(out_dir / "wp2_raytrace_v2.json")
    total = {s["mode"]: s for s in summary if s["case"] == "all"}
    control_o = next((s for s in summary if s["case"] == "nofield" and s["mode"] == "O"), None)
    metrics: dict[str, Any] = {
        "n_cases": len(cases), "range_cell_km": RANGE_CELL_KM,
        "n_flag_disagreements": total["O"]["n_flag_disagreements"] + total["X"]["n_flag_disagreements"],
        "n_other_branch": total["O"]["n_other_branch"] + total["X"]["n_other_branch"],
        "n_rows_disagree_rule": total["O"]["n_disagree"] + total["X"]["n_disagree"],
        "n_rows_disagree_goal_step": total["O"]["n_disagree_goal"] + total["X"]["n_disagree_goal"],
        "o_share_agree": total["O"]["share_agree"], "x_share_agree": total["X"]["share_agree"],
        "o_median_absorption_ratio": total["O"]["median_absorption_ratio"], "x_median_absorption_ratio": total["X"]["median_absorption_ratio"],
        "control_o_median_absorption_ratio": control_o["median_absorption_ratio"] if control_o else math.nan,
    }
    for m, key in (("O", "o"), ("X", "x")):
        for k2 in ("max_abs_range_diff_km", "p95_abs_range_diff_km", "median_abs_range_diff_km", "share_within_cell",
                   "bulk_max_abs_range_diff_km", "bulk_p95_abs_range_diff_km", "bulk_share_within_cell", "near_max_abs_range_diff_km",
                   "beyond_cell_max_equivalent_freq_shift_khz"):
            metrics[f"{key}_{k2}"] = total[m][k2]
    if control_o:
        metrics["control_o_max_abs_range_diff_km"] = control_o["max_abs_range_diff_km"]
        metrics["control_o_bulk_max_abs_range_diff_km"] = control_o["bulk_max_abs_range_diff_km"]
        metrics["control_o_bulk_share_within_cell"] = control_o["bulk_share_within_cell"]
    for name, rws in selfc.items():
        d = np.array([abs(r["range_diff_km"]) for r in rws if not r["near_cutoff"]])
        if d.size:
            metrics[f"self_{name}_median_km"] = float(np.median(d))
            metrics[f"self_{name}_max_away_km"] = float(d.max())
    return StudyResult(outputs=outputs, summary=_md_summary(summary, rows, len(cases), prov, selfc), metrics=metrics)
