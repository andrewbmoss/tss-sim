"""Layer: studies
WP: WP6
Claims: C2
Status: implemented
Requirements: SCI-07, SCI-09, SCI-18

WP6 Phase 4: the lateral deviation of a vertical sounding, its check against PHaRLAP, and the height error it could
hide under a tilted layer (``Plans/WP6_plan.md`` P4).

THE QUESTION
------------
A vertical sounding has a vertical wave normal, but its ray is deviated in the magnetic meridian (Budden 1961, section
13.13).  The retrieval puts every level on the vertical through the spacecraft.  How far from it does each level
reflect (SCI-09 asks for one profile per 50 km), and what height error does that cost when the isodensity surfaces are
tilted (TV section 7.2, the third limit)?

THE THREE PARTS
---------------
**The offset by latitude.**  The six Chapman classes of ``wp4_campaign`` at latitudes 0 to 80 deg in steps of 10 deg on
the prime meridian, the spacecraft at 500 km, epoch 2026-01-01 (the grid of ``wp6_field_error``).  For each truth the
ordinary and the extraordinary offsets (:func:`tss.l1_propagation.magnetoionic.lateral_offset_m`, the IGRF field of the
truth, the distance on the ground) at ``n_levels`` plasma frequencies from just above the spacecraft's to 0.97 foF2.
The extraordinary wave is sounded at the frequency whose X cutoff is that plasma frequency, with the gyrofrequency at
the ordinary level's height.  Signs: positive toward magnetic north; for a spacecraft the ordinary point is on the
equatorward side of the point beneath it.

**The PHaRLAP spot check.**  ``scripts/matlab/wp6_p4_lateral_raytrace.m`` (run on the PC, files in
``data/bridge/matlab/``, copied into the output) traces rays downward from 500 km through IRI-2020 and IGRF-2020
with ``raytrace_3d`` at three latitudes (15, 45 and 70 deg north on the prime meridian, 21 March 2026, noon, R12 105),
four frequencies each, O and X.  Each is traced through the full 3-D IRI grid (``iri3d``) and through the origin's
profile repeated everywhere with the IGRF field still varying (``homogeneous``).  The second isolates the deviation
of the ray from IRI's horizontal gradients, which the analytic offset does not contain by design.  The analytic offset
uses the origin's profile and field exactly as the trace's grid holds them.  The criterion of the plan, the analytic
offset within 10 % of PHaRLAP's at all three cases, is evaluated for both variants and for each of the O and X waves.

**The gradient bound.**  For a tilt tau of the isodensity surfaces the height under the spacecraft's vertical differs
from the height at the reflection point by ``offset * tan(tau)`` to first order.  Tabulated at 0.5, 1, 2, 3, 5 and 10 deg
(:data:`tss.l4_retrieval.lateral_offset.TILTS_DEG`; 10 deg is the default of the budget term since 26 December
2026) against latitude, from the ordinary offset.

RUNNING
-------
``tss study wp6_p4_lateral --out results/wp6_p4_lateral --strict`` (about 30 s once the PHaRLAP files exist).  Options
under ``wp6_p4_lateral``: ``latitudes_deg``, ``profiles``, ``n_levels``, ``pharlap_dir``, ``pharlap_tag``.
"""

from __future__ import annotations

import csv
import json
import math
import shutil
from pathlib import Path
from typing import Any

import numpy as np

from tss.studies import StudyResult, register_study

EPOCH = "2026-01-01T12:00:00Z"
LON_DEG = 0.0
LATITUDES_DEG = (0.0, 10.0, 20.0, 30.0, 40.0, 50.0, 60.0, 70.0, 80.0)
SAT_ALT_M = 5.0e5
N_LEVELS = 12
TOLERANCE = 0.10
PHARLAP_TAG = "iri2020_r12-105"
PHARLAP_CASES = {1: 15.0, 2: 45.0, 3: 70.0}


def as_list(value: Any) -> list[Any]:
    """A list option from the configuration or from ``--set key=[a,b]`` (a string)."""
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


# -- part 1: the offset by latitude -------------------------------------------------------------------------------


def chapman_case(profile: str, lat_deg: float, n_levels: int) -> list[dict[str, Any]]:
    """The O and X offsets of one truth at ``n_levels`` plasma frequencies."""
    from tss.constants import plasma_frequency, x_mode_cutoff
    from tss.l1_propagation import magnetoionic as mi
    from tss.studies import wp4_campaign as w

    truth = w._l0_for(profile).state_at(lat_deg, LON_DEG, EPOCH, np.arange(9.0e4, 2.0e6 + 1.0, 5.0e3))
    alt = np.asarray(truth.alt_m, dtype=float)
    ne = np.asarray(truth.ne, dtype=float)
    b = np.asarray(truth.b_field_t, dtype=float)
    f_n = plasma_frequency(ne)
    f_sat = float(np.interp(SAT_ALT_M, alt, f_n))
    f_peak = float(np.max(f_n))
    f_lo, f_hi = 1.05 * f_sat, 0.97 * f_peak
    head = {"profile": profile, "lat_deg": lat_deg}
    if f_hi <= 1.05 * f_lo:
        return [{**head, "status": "no_levels"}]
    mag = np.sqrt(np.sum(b**2, axis=0))
    inc = float(np.degrees(np.arctan2(np.interp(SAT_ALT_M, alt, b[2]), np.hypot(np.interp(SAT_ALT_M, alt, b[0]),
                                                                              np.interp(SAT_ALT_M, alt, b[1])))))
    levels = np.linspace(f_lo, f_hi, int(n_levels))
    from tss.constants import gyrofrequency

    f_ce_grid = gyrofrequency(mag)
    top = alt <= SAT_ALT_M
    rows: list[dict[str, Any]] = []
    for f_p in levels:
        # the ordinary level's height, and the gyrofrequency there, set the extraordinary sounding frequency
        below = np.flatnonzero(top & (f_n >= f_p))
        h_o = float(alt[below[-1]]) if below.size else float("nan")
        f_ce = float(np.interp(h_o, alt, f_ce_grid)) if math.isfinite(h_o) else float(np.interp(SAT_ALT_M, alt, f_ce_grid))
        f_x = float(x_mode_cutoff(f_p, f_ce))
        for mode, f in (("O", float(f_p)), ("X", f_x)):
            v = mi.lateral_offset_vector_m(np.array([f]), alt, ne, b, mode=mode, h_sat_m=SAT_ALT_M)[0]
            rows.append({**head, "status": "ok", "mode": mode, "f_plasma_hz": float(f_p), "freq_hz": f, "inclination_deg": inc,
                         "along_m": float(v[0]), "north_m": float(v[1]), "east_m": float(v[2])})
    return rows


def by_latitude(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Per latitude and mode: the offset magnitude, median over the levels (median and largest over the profiles) and the
    deepest level (largest over the profiles), kilometres."""
    out = []
    for lat in sorted({r["lat_deg"] for r in rows}):
        for mode in ("O", "X"):
            sel = [r for r in rows if r["lat_deg"] == lat and r.get("mode") == mode and np.isfinite(r["along_m"])]
            if not sel:
                continue
            med, deep = [], []
            for prof in sorted({r["profile"] for r in sel}):
                a = np.array([abs(r["along_m"]) for r in sel if r["profile"] == prof])
                med.append(float(np.median(a)))
                deep.append(float(np.max(a)))
            # toward the equator when the offset runs against the hemisphere's pole (north dips positive)
            toward = float(np.median([r["along_m"] * np.sign(r["inclination_deg"]) for r in sel]))
            out.append({"lat_deg": lat, "mode": mode, "inclination_deg": float(np.median([r["inclination_deg"] for r in sel])),
                        "median_over_levels_median_km": float(np.median(med)) / 1e3, "median_over_levels_max_km": float(np.max(med)) / 1e3,
                        "deepest_median_km": float(np.median(deep)) / 1e3, "deepest_max_km": float(np.max(deep)) / 1e3,
                        "direction": "equatorward" if toward < 0.0 else "poleward", "n_profiles": len(med)})
    return out


def gradient_table(table: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """The first-order height error ``offset * tan(tilt)`` of the ordinary offset, by latitude and tilt, metres."""
    from tss.l4_retrieval.lateral_offset import TILTS_DEG, gradient_bias_m

    rows = []
    for t in table:
        if t["mode"] != "O":
            continue
        row = {"lat_deg": t["lat_deg"], "inclination_deg": t["inclination_deg"],
               "offset_median_km": t["median_over_levels_median_km"], "offset_deepest_max_km": t["deepest_max_km"]}
        for tilt in TILTS_DEG:
            row[f"median_m_{tilt:g}deg"] = float(gradient_bias_m(t["median_over_levels_median_km"] * 1e3, tilt))
            row[f"deepest_max_m_{tilt:g}deg"] = float(gradient_bias_m(t["deepest_max_km"] * 1e3, tilt))
        rows.append(row)
    return rows


# -- part 2: PHaRLAP --------------------------------------------------------------------------------------------


def _read_table(path: Path) -> dict[str, np.ndarray]:
    with path.open(encoding="utf-8", newline="") as fh:
        rd = csv.DictReader(fh)
        cols: dict[str, list[float]] = {k: [] for k in rd.fieldnames or []}
        for row in rd:
            for k, v in row.items():
                cols[k].append(float(v))
    return {k: np.asarray(v) for k, v in cols.items()}


def pharlap_files(directory: Path, tag: str) -> tuple[Path, Path]:
    return (directory / f"wp6p4_lateral_profile_{tag}.csv", directory / f"wp6p4_lateral_rays_{tag}.csv")


def pharlap_check(directory: Path, tag: str) -> list[dict[str, Any]]:
    """One row per traced ray: the analytic offset (curved and flat) against PHaRLAP's, for the origin's profile and field."""
    from tss.l1_propagation import magnetoionic as mi

    prof_path, ray_path = pharlap_files(directory, tag)
    prof, rays = _read_table(prof_path), _read_table(ray_path)
    sat_m = SAT_ALT_M
    rows: list[dict[str, Any]] = []
    for case in sorted({int(c) for c in rays["case"]}):
        sel = prof["case"] == case
        alt = prof["alt_km"][sel] * 1e3
        ne = prof["ne_m3"][sel]
        b = np.vstack([prof["bn_t"][sel], prof["be_t"][sel], prof["bd_t"][sel]])
        for k in np.flatnonzero(rays["case"] == case):
            mode = "O" if rays["ox_mode"][k] > 0 else "X"
            f = np.array([rays["freq_mhz"][k] * 1e6])
            curved = mi.lateral_offset_vector_m(f, alt, ne, b, mode=mode, h_sat_m=sat_m)[0]
            flat = mi.lateral_offset_vector_m(f, alt, ne, b, mode=mode, h_sat_m=sat_m, earth_radius_m=None)[0]
            ph_n, ph_e = float(rays["north_m"][k]), float(rays["east_m"][k])
            ph = math.hypot(ph_n, ph_e)
            an = math.hypot(float(curved[1]), float(curved[2]))
            fl = math.hypot(float(flat[1]), float(flat[2]))
            rows.append({
                "case": case, "lat_deg": PHARLAP_CASES.get(case, math.nan),
                "variant": "homogeneous" if rays["homogeneous"][k] > 0 else "iri3d", "mode": mode,
                "freq_mhz": float(rays["freq_mhz"][k]), "pharlap_refl_height_km": float(rays["refl_height_km"][k]),
                "analytic_north_m": float(curved[1]), "analytic_east_m": float(curved[2]),
                "pharlap_north_m": ph_n, "pharlap_east_m": ph_e,
                "analytic_m": an, "pharlap_m": ph, "ratio": an / ph if ph > 0 else math.nan,
                "diff_m": an - ph, "flat_ratio": fl / ph if ph > 0 else math.nan,
                "return_error_m": math.hypot(float(rays["return_north_m"][k]), float(rays["return_east_m"][k])),
                "ray_label": int(rays["ray_label"][k]),
            })
    # what IRI's horizontal gradients add: the 3-D trace's reflection point less the uniform-ionosphere trace's, same ray
    for r in rows:
        r["gradient_shift_north_m"] = r["gradient_shift_east_m"] = math.nan
        if r["variant"] != "iri3d":
            continue
        base = next((q for q in rows if q["variant"] == "homogeneous" and q["case"] == r["case"] and q["mode"] == r["mode"]
                     and abs(q["freq_mhz"] - r["freq_mhz"]) < 1e-9), None)
        if base is not None:
            r["gradient_shift_north_m"] = r["pharlap_north_m"] - base["pharlap_north_m"]
            r["gradient_shift_east_m"] = r["pharlap_east_m"] - base["pharlap_east_m"]
    return rows


def pharlap_summary(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Per case, variant and mode: the range of the ratio and whether every ray is within the tolerance."""
    out = []
    for case in sorted({r["case"] for r in rows}):
        for variant in ("homogeneous", "iri3d"):
            for mode in ("O", "X"):
                sel = [r for r in rows if r["case"] == case and r["variant"] == variant and r["mode"] == mode]
                if not sel:
                    continue
                ratio = np.array([r["ratio"] for r in sel])
                flat = np.array([r["flat_ratio"] for r in sel])
                diff = np.array([r["diff_m"] for r in sel])
                shift = np.array([math.hypot(r["gradient_shift_north_m"], r["gradient_shift_east_m"]) for r in sel])
                out.append({"case": case, "lat_deg": sel[0]["lat_deg"], "variant": variant, "mode": mode, "n_rays": len(sel),
                            "ratio_min": float(np.min(ratio)), "ratio_max": float(np.max(ratio)),
                            "max_abs_dev": float(np.max(np.abs(ratio - 1.0))),
                            "flat_ratio_min": float(np.min(flat)), "flat_ratio_max": float(np.max(flat)),
                            "max_abs_diff_km": float(np.max(np.abs(diff))) / 1e3,
                            "gradient_shift_max_km": float(np.nanmax(shift)) / 1e3 if np.any(np.isfinite(shift)) else math.nan,
                            "within_tolerance": bool(np.all(np.abs(ratio - 1.0) <= TOLERANCE))})
    return out


# -- the report ---------------------------------------------------------------------------------------------------


def _summary(table: list[dict[str, Any]], grad: list[dict[str, Any]], phar: list[dict[str, Any]] | None,
             phar_rows: list[dict[str, Any]] | None, n_truths: int) -> str:
    from tss.l4_retrieval.lateral_offset import TILTS_DEG

    lines = ["Positive toward magnetic north; distances on the ground.  For a spacecraft the ordinary reflection point is "
             "on the equatorward side of the point beneath it and the extraordinary one on the poleward side.  "
             f"Six Chapman classes, the spacecraft at {SAT_ALT_M / 1e3:.0f} km, epoch {EPOCH}, IGRF; {n_truths} truths.", "",
             "### The offset by latitude, kilometres (median over the sounding levels: median / largest over the profiles; deepest level: largest)", "",
             "| Latitude | Dip at 500 km | O median | O deepest | X median | X deepest |", "|---|---|---|---|---|---|"]
    for lat in sorted({t["lat_deg"] for t in table}):
        o = next((t for t in table if t["lat_deg"] == lat and t["mode"] == "O"), None)
        x = next((t for t in table if t["lat_deg"] == lat and t["mode"] == "X"), None)
        if o is None:
            continue
        xs = (f"{x['median_over_levels_median_km']:.1f} / {x['median_over_levels_max_km']:.1f}", f"{x['deepest_max_km']:.1f}") if x else ("-", "-")
        lines.append(f"| {lat:.0f} | {o['inclination_deg']:.1f} deg | {o['median_over_levels_median_km']:.1f} / "
                     f"{o['median_over_levels_max_km']:.1f} | {o['deepest_max_km']:.1f} | {xs[0]} | {xs[1]} |")
    lines += ["", "### The height error under a tilted layer: ordinary offset times the tangent of the tilt, metres (median over levels / deepest level, largest)", "",
              "| Latitude | Offset (median, km) | " + " | ".join(f"{t:g} deg" for t in TILTS_DEG) + " |",
              "|---|---|" + "---|" * len(TILTS_DEG)]
    for g in grad:
        cells = " | ".join(f"{g[f'median_m_{t:g}deg']:.0f} / {g[f'deepest_max_m_{t:g}deg']:.0f}" for t in TILTS_DEG)
        lines.append(f"| {g['lat_deg']:.0f} | {g['offset_median_km']:.1f} | {cells} |")
    if phar is None or phar_rows is None:
        lines += ["", "### PHaRLAP spot check", "", "Not run: the files of `scripts/matlab/wp6_p4_lateral_raytrace.m` were not found."]
    else:
        lines += ["", "### PHaRLAP spot check: analytic offset over PHaRLAP's (ratio), four frequencies per row", "",
                  "| Case | Variant | Mode | Ratio (curved), min to max | Flat-Earth ratio | Largest difference (km) | "
                  "Shift from IRI gradients, largest (km) | Within 10 % |", "|---|---|---|---|---|---|---|---|"]
        for s in phar:
            lines.append(f"| {s['lat_deg']:.0f} deg N | {s['variant']} | {s['mode']} | {s['ratio_min']:.3f} to {s['ratio_max']:.3f} | "
                         f"{s['flat_ratio_min']:.3f} to {s['flat_ratio_max']:.3f} | {s['max_abs_diff_km']:.1f} | "
                         f"{'-' if not math.isfinite(s['gradient_shift_max_km']) else format(s['gradient_shift_max_km'], '.1f')} | "
                         f"{'yes' if s['within_tolerance'] else 'no'} |")
        for variant in ("homogeneous", "iri3d"):
            sel = [s for s in phar if s["variant"] == variant]
            lines.append("")
            lines.append(f"* {variant}: {sum(s['within_tolerance'] for s in sel)} of {len(sel)} case-and-mode rows within "
                         f"{100 * TOLERANCE:.0f} %; the largest deviation of the ratio from 1 is {max(s['max_abs_dev'] for s in sel):.3f}.")
    return "\n".join(lines) + "\n"


@register_study(
    "wp6_p4_lateral",
    description="WP6 P4: the lateral ray deviation of a vertical sounding by latitude, its check against PHaRLAP, and the gradient bound",
    work_packages=["WP6"],
    claims=["C2"],
    status="implemented",
    requirements=["SCI-07", "SCI-09", "SCI-18"],
)
def run(out_dir: Path, *, config: dict[str, Any], manifest: Any) -> StudyResult:
    from tss.config import repo_root
    from tss.l0_ionosphere import geomag
    from tss.studies import wp4_campaign as w

    opts = dict(config.get("wp6_p4_lateral", {}) or {})
    lats = tuple(float(x) for x in as_list(opts.get("latitudes_deg")) or LATITUDES_DEG)
    profiles = [str(x) for x in as_list(opts.get("profiles"))] or list(w.PROFILES)
    n_levels = int(opts.get("n_levels", N_LEVELS))
    tag = str(opts.get("pharlap_tag", PHARLAP_TAG))
    directory = Path(opts.get("pharlap_dir") or repo_root() / "data" / "bridge" / "matlab")
    _, prov = geomag.field_ned_t(40.0, 0.0, np.array([5.0e5]), EPOCH, prefer="igrf")
    rows: list[dict[str, Any]] = []
    for p in profiles:
        for lat in lats:
            rows += chapman_case(p, lat, n_levels)
    ok = [r for r in rows if r.get("status") == "ok"]
    table = by_latitude(ok)
    grad = gradient_table(table)
    out_dir.mkdir(parents=True, exist_ok=True)
    outputs = [out_dir / "wp6_p4_lateral_cases.csv", out_dir / "wp6_p4_lateral_by_latitude.csv", out_dir / "wp6_p4_lateral_gradient.csv"]
    _write_csv(outputs[0], rows)
    _write_csv(outputs[1], table)
    _write_csv(outputs[2], grad)

    phar_rows = phar = None
    prof_path, ray_path = pharlap_files(directory, tag)
    if prof_path.is_file() and ray_path.is_file():
        for p in (prof_path, ray_path, prof_path.with_suffix(".json"), ray_path.with_suffix(".json")):
            if p.is_file():
                manifest.add_input(p, role="PHaRLAP raytrace_3d spot check (scripts/matlab/wp6_p4_lateral_raytrace.m)")
                if p.parent.resolve() != out_dir.resolve():
                    shutil.copy2(p, out_dir / p.name)
                    outputs.append(out_dir / p.name)
        phar_rows = pharlap_check(directory, tag)
        phar = pharlap_summary(phar_rows)
        _write_csv(out_dir / "wp6_p4_lateral_pharlap.csv", phar_rows)
        _write_csv(out_dir / "wp6_p4_lateral_pharlap_summary.csv", phar)
        outputs += [out_dir / "wp6_p4_lateral_pharlap.csv", out_dir / "wp6_p4_lateral_pharlap_summary.csv"]
    (out_dir / "wp6_p4_lateral.json").write_text(json.dumps(
        {"epoch": EPOCH, "lon_deg": LON_DEG, "latitudes_deg": list(lats), "profiles": profiles, "sat_alt_m": SAT_ALT_M,
         "n_levels": n_levels, "field_provenance": prov, "by_latitude": table, "gradient": grad, "pharlap": phar,
         "tolerance": TOLERANCE, "pharlap_tag": tag},
        indent=1, default=float) + "\n", encoding="utf-8")
    outputs.append(out_dir / "wp6_p4_lateral.json")
    metrics: dict[str, Any] = {
        "o_deepest_max_km": max((t["deepest_max_km"] for t in table if t["mode"] == "O"), default=math.nan),
        "x_deepest_max_km": max((t["deepest_max_km"] for t in table if t["mode"] == "X"), default=math.nan),
    }
    if phar:
        for variant in ("homogeneous", "iri3d"):
            sel = [s for s in phar if s["variant"] == variant]
            metrics[f"pharlap_{variant}_max_abs_dev"] = max(s["max_abs_dev"] for s in sel)
            metrics[f"pharlap_{variant}_within_tolerance"] = all(s["within_tolerance"] for s in sel)
    return StudyResult(outputs=outputs, summary=_summary(table, grad, phar, phar_rows, len({(r["profile"], r["lat_deg"]) for r in ok})),
                       metrics=metrics)
