"""The Zawdie et al. (2017) absorption check with the Earth's magnetic field, beside the field-free result.

Layer:        study
WP:           WP8
Claims:       C1
Status:       implemented
Requirements: INS-10

The pinned study ``zawdie_absorption`` (``data/reference/wp8_zawdie_absorption``) integrates the field-free absorption
coefficient of the tss L1 tier and leaves the field out of it (Andrew, 24 December 2026).  The paper's wave is the extraordinary
mode in the Earth's field, so Andrew asked on 31 December 2026 for the check to be made with the field.  This study does that and
leaves the field-free pin alone: it reads the same IRI-2020 and NRLMSISE-00 profiles from that pin, and it reports the result
beside the field-free one.

WHAT IS COMPUTED
The absorption coefficient of the X wave is ``(omega/c) (-Im n)`` from the complete collisional Appleton-Hartree index
(:func:`tss.l1_propagation.magnetoionic.appleton_hartree`, Budden 1961 eq. 6.1), with the collision frequency of the paper
(electron-ion plus electron-neutral), the gyrofrequency of the IGRF field along the vertical
(:func:`tss.l0_ionosphere.geomag.field_ned_t`, ``prefer="igrf"``, so a machine without ppigrf stops and does not fall back to
the centred dipole, which gives 31.3 dB and not 29.0 dB at 10 LT) and the angle between the field and a vertical wave normal at every height.  It is
integrated from 65 km to the height at which the collisionless X wave reflects (``f_p^2 = f (f - f_H)``).  The wave normal is
taken vertical, which is the vertical-incidence assumption of the paper; the ray does not bend and the field does not turn it.
The principal square root of the index is used, which is the right branch for the X wave at 5 MHz because its cutoff is away
from ``X = 1``.  The rule against the paper's readings is the one of ``zawdie_absorption``, stated before its run.

The same calculation is made on the paper's own digitised day profile, with the field of the 10 LT case at the heights of the
profile, as a diagnostic that decides no outcome.
"""

from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Any

import numpy as np

from tss.constants import C_LIGHT, gyrofrequency, plasma_frequency
from tss.studies import StudyInputMissing, StudyResult, register_study
from tss.studies.zawdie_absorption import (
    CASES,
    D_TOP_KM,
    E_TOP_KM,
    F_HZ,
    FINE_STEP_KM,
    LAT_DEG,
    LON_DEG,
    NEPER_TO_DB,
    PAPER,
    PAPER_DAY_NE,
    PAPER_DAY_NU,
    PAPER_DAY_TOP_KM,
    PAPER_NE_DEX,
    PAPER_NU_FRACTION,
    PRIMARY,
    ROUGH,
    classify,
    collisions,
    peak_db,
    read_profile,
    reflection_km,
    request_for,
    segment_db,
)

#: The folder of the pinned field-free study, whose profile files this study reads.
DEFAULT_PROFILE_DIR = "data/reference/wp8_zawdie_absorption"


#: Peaks are searched below this distance under the cutoff: within it the vertical-incidence index goes to its turning point
#: and the dB per kilometre rises without a bound that a grid can resolve (the integral over it converges).
TURN_KM = 5.0


def integration_grid(bottom_km: float, top_km: float) -> np.ndarray:
    """A 0.05 km grid with extra points that cluster geometrically toward the cutoff, where the index changes fastest."""
    uniform = np.arange(bottom_km, top_km, FINE_STEP_KM)
    near = top_km - np.logspace(-6.0, 0.5, 120)
    grid = np.concatenate([uniform, near[near > bottom_km], [top_km]])
    return np.unique(grid)


def x_mode_db_per_km(
    h_km: np.ndarray, ne: np.ndarray, nu: np.ndarray, b_t: np.ndarray, theta_rad: np.ndarray, f_hz: float = F_HZ
) -> np.ndarray:
    """One-way X-mode absorption in dB per kilometre at each height, complete collisional Appleton-Hartree index."""
    from tss.l1_propagation.magnetoionic import appleton_hartree

    n = appleton_hartree(f_hz, plasma_frequency(ne), gyrofrequency(b_t), theta_rad, nu, "X")
    kappa_np_m = (2.0 * math.pi * f_hz / C_LIGHT) * np.maximum(-np.imag(n), 0.0)
    return np.nan_to_num(kappa_np_m * 1000.0 * NEPER_TO_DB, nan=0.0)


def field_angle_rad(b_ned: np.ndarray) -> np.ndarray:
    """Angle between the field and the vertical, from the north, east and down components."""
    b_ned = np.asarray(b_ned, dtype=float)
    total = np.sqrt(np.sum(b_ned**2, axis=0))
    return np.arccos(np.clip(np.abs(b_ned[2]) / total, 0.0, 1.0))


def analyse_x_with_field(p: dict[str, np.ndarray], b_ned: np.ndarray) -> dict[str, Any]:
    """The X wave's reflection height, one-way and round-trip dB, peaks and shares, with the field."""
    h = p["alt_km"]
    ne = np.where(np.isfinite(p["ne_m3"]) & (p["ne_m3"] > 0), p["ne_m3"], 0.0)
    nu_ei, nu_en = collisions(p)
    nu = nu_ei + nu_en
    b_t = np.sqrt(np.sum(np.asarray(b_ned, dtype=float) ** 2, axis=0))
    theta = field_angle_rad(b_ned)
    f_h = gyrofrequency(b_t)
    out: dict[str, Any] = {k: math.nan for k in (
        "x_reflection_km", "x_one_way_db", "share_d", "share_e", "share_f", "d_peak_db_per_km", "d_peak_km",
        "e_peak_db_per_km", "e_peak_km", "f_peak_db_per_km", "f_peak_km")}
    out["max_fp_mhz"] = float(plasma_frequency(ne.max()) / 1e6)
    top = reflection_km(h, ne, F_HZ, f_h)
    out["x_reflection_km"] = top
    if not math.isfinite(top):
        return out
    fine = integration_grid(h[0], top)
    db_km = x_mode_db_per_km(fine, np.interp(fine, h, ne), np.interp(fine, h, nu), np.interp(fine, h, b_t),
                             np.interp(fine, h, theta))
    total = float(np.trapezoid(db_km, fine))
    out["x_one_way_db"] = total
    out["height_km"], out["one_way_db_per_km"] = fine, db_km
    if total > 0:
        out["share_d"] = segment_db(fine, db_km, fine[0], D_TOP_KM) / total
        out["share_e"] = segment_db(fine, db_km, D_TOP_KM, E_TOP_KM) / total
        out["share_f"] = segment_db(fine, db_km, E_TOP_KM, top) / total
    out["d_peak_db_per_km"], out["d_peak_km"] = peak_db(fine, db_km, fine[0], min(D_TOP_KM, top - TURN_KM))
    out["e_peak_db_per_km"], out["e_peak_km"] = peak_db(fine, db_km, 80.0, min(130.0, top - TURN_KM))
    out["f_peak_db_per_km"], out["f_peak_km"] = peak_db(fine, db_km, E_TOP_KM, top - TURN_KM)
    return out


def paper_profile_with_field(b_ned_fn: Any) -> dict[str, Any]:
    """The X-mode absorption with the field on the paper's own day density and collision frequency (Figs. 1 and 2)."""
    h = np.unique(np.concatenate([np.arange(PAPER_DAY_NE[0][0], PAPER_DAY_TOP_KM, FINE_STEP_KM), [PAPER_DAY_TOP_KM]]))
    ne0 = 10.0 ** np.interp(h, *np.array(PAPER_DAY_NE).T) * 1.0e6
    hn, vn = np.array(PAPER_DAY_NU).T
    nu0 = np.exp(np.interp(h, hn, np.log(vn)))
    b_ned = np.asarray(b_ned_fn(h), dtype=float)
    b_t = np.sqrt(np.sum(b_ned**2, axis=0))
    theta = field_angle_rad(b_ned)

    f_h = gyrofrequency(b_t)

    def one_way(ne_scale: float, nu_scale: float) -> tuple[float, float, float]:
        ne = ne0 * ne_scale
        k = x_mode_db_per_km(h, ne, nu0 * nu_scale, b_t, theta)
        # a scaled profile that reaches the X cutoff below the paper's height is integrated to its own cutoff, since the
        # wave does not exist above it; one that does not reach it is integrated to the paper's height
        top = reflection_km(h, ne, F_HZ, f_h)
        keep = h <= (top if math.isfinite(top) else h[-1])
        e = keep & (h >= 80.0) & (h <= 130.0)
        return float(np.trapezoid(k[keep], h[keep])), float(k[e].max()), float(h[e][int(np.argmax(k[e]))])

    mid = one_way(1.0, 1.0)
    low = one_way(10.0**-PAPER_NE_DEX, 1.0 - PAPER_NU_FRACTION)
    high = one_way(10.0**PAPER_NE_DEX, 1.0 + PAPER_NU_FRACTION)
    return {
        "round_trip_db": 2.0 * mid[0], "round_trip_db_low": 2.0 * low[0], "round_trip_db_high": 2.0 * high[0],
        "e_peak_db_per_km": mid[1], "e_peak_db_per_km_low": low[1], "e_peak_db_per_km_high": high[1], "e_peak_km": mid[2],
        "paper_round_trip_db": PAPER["day"]["total_db"][0], "paper_e_peak_db_per_km": PAPER["day"]["e_peak_db_per_km"][0],
        "ratio_total": PAPER["day"]["total_db"][0] / (2.0 * mid[0]), "ratio_e_peak": PAPER["day"]["e_peak_db_per_km"][0] / mid[1],
        "top_km": PAPER_DAY_TOP_KM, "field_t_at_100km": float(np.interp(100.0, h, b_t)),
        "field_angle_deg_at_100km": float(np.degrees(np.interp(100.0, h, theta))),
    }


@register_study(
    "zawdie_absorption_field",
    description="Zawdie et al. (2017) 5 MHz absorption with the geomagnetic field, beside the field-free result",
    work_packages=["WP8"],
    claims=["C1"],
    status="implemented",
    requirements=["INS-10"],
)
def run(out_dir: Path, *, config: dict[str, Any], manifest: Any) -> StudyResult:
    from tss.config import repo_root
    from tss.l0_ionosphere.geomag import field_ned_t

    opts = dict(config.get("zawdie_absorption_field", {}) or {})
    root = repo_root()
    pdir = Path(opts.get("profile_dir") or root / DEFAULT_PROFILE_DIR)
    req = request_for()
    paths = {c[0]: pdir / f"zawdie_profile_{req['tag']}_{c[0]}.csv" for c in CASES}
    missing = [n for n, p in paths.items() if not p.is_file()]
    if missing:
        raise StudyInputMissing(f"{len(missing)} of {len(paths)} profile files for tag {req['tag']} are not in {pdir}.  "
                                "They come from the pinned study zawdie_absorption (data/reference/wp8_zawdie_absorption).")
    pinned = pdir / "zawdie_absorption.json"
    field_free = json.loads(pinned.read_text(encoding="utf-8")) if pinned.is_file() else {}
    if pinned.is_file():
        manifest.add_input(pinned, role="field-free result of the pinned study")

    out_dir.mkdir(parents=True, exist_ok=True)
    outputs: list[Path] = []
    results: dict[str, dict[str, Any]] = {}
    provenance: dict[str, Any] = {}
    epochs: dict[str, str] = {}
    for name, path in paths.items():
        prof = read_profile(path)
        y, mo, d, hh, mi = next(c[1:6] for c in CASES if c[0] == name)
        epochs[name] = f"{y:04d}-{mo:02d}-{d:02d}T{hh:02d}:{mi:02d}:00Z"
        b_ned, provenance = field_ned_t(LAT_DEG, LON_DEG, prof["alt_km"] * 1e3, epochs[name], prefer="igrf")
        results[name] = analyse_x_with_field(prof, np.asarray(b_ned, dtype=float))
        manifest.add_input(path, role=f"IRI-2020 and NRLMSISE-00 profile, {name}")
        a_ = results[name]
        if "height_km" in a_:
            rows = ["height_km,one_way_db_per_km"] + [f"{h:.3f},{v:.6e}" for h, v in zip(a_["height_km"][::20], a_["one_way_db_per_km"][::20], strict=True)]
            pp = out_dir / f"zawdie_absorption_field_profile_{name}.csv"
            pp.write_text("\n".join(rows) + "\n", encoding="utf-8")
            outputs.append(pp)

    def spec(a: dict[str, Any]):
        return (
            ("total_db", "total (round trip)", 2.0 * a["x_one_way_db"], "factor", "dB"),
            ("reflection_km", "reflection height", a["x_reflection_km"], "km", "km"),
            ("d_peak_db_per_km", "D peak", a["d_peak_db_per_km"], "factor", "dB/km"),
            ("d_peak_km", "D peak height", a["d_peak_km"], "km", "km"),
            ("e_peak_db_per_km", "E peak", a["e_peak_db_per_km"], "factor", "dB/km"),
            ("e_peak_km", "E peak height", a["e_peak_km"], "km", "km"),
            ("f_peak_db_per_km", "F peak", a["f_peak_db_per_km"], "factor", "dB/km"),
            ("f_peak_km", "F peak height", a["f_peak_km"], "km", "km"),
            ("share_d", "D share", a["share_d"], "share", ""),
            ("share_e", "E share", a["share_e"], "share", ""),
            ("share_f", "F share", a["share_f"], "share", ""),
        )

    ff_rows = {(r["period"], r["item"]): r for r in field_free.get("rows", [])}
    items: list[dict[str, Any]] = []
    for period, paper in PAPER.items():
        a = results[PRIMARY[period]]
        for key, label, value, kind, unit in spec(a):
            if key not in paper:
                continue
            rough = (period, key) in ROUGH
            name = f"{period} {label}" + (" (rough reading)" if rough else "")
            ff = ff_rows.get((period, name), {})
            items.append({
                "case": PRIMARY[period], "period": period, "item": name, "unit": unit,
                "paper": paper[key][0], "reading_uncertainty": paper[key][1], "tss_with_field": value,
                "tss_field_free": ff.get("tss"), "outcome_with_field": classify(value, paper[key], kind),
                "outcome_field_free": ff.get("outcome"),
                "note": "" if math.isfinite(a["x_reflection_km"]) else
                f"the 5 MHz X wave does not reach its cutoff: the layer peaks at {a['max_fp_mhz']:.2f} MHz",
            })

    sweep = []
    ff_sweep = {r["case"]: r for r in field_free.get("sweep", [])}
    for name in paths:
        a = results[name]
        sweep.append({
            "case": name, "hour_lt": int(name[1:3]), "max_fp_mhz": a["max_fp_mhz"], "x_reflection_km": a["x_reflection_km"],
            "round_trip_db_with_field": 2.0 * a["x_one_way_db"],
            "round_trip_db_field_free_o": ff_sweep.get(name, {}).get("round_trip_db"),
            "round_trip_db_field_free_to_x_cutoff": ff_sweep.get(name, {}).get("round_trip_db_to_x_cutoff"),
        })

    day_epoch = epochs[PRIMARY["day"]]
    diag = paper_profile_with_field(lambda h_km: field_ned_t(LAT_DEG, LON_DEG, np.asarray(h_km) * 1e3, day_epoch, prefer="igrf")[0])
    ff_diag = field_free.get("diagnostic_paper_profile", {})
    result = {"rows": items, "sweep": sweep, "diagnostic_paper_profile_with_field": diag,
              "diagnostic_paper_profile_field_free": ff_diag, "primary": PRIMARY, "field": provenance,
              "profile_dir": str(pdir), "request": req}
    jp = out_dir / "zawdie_absorption_field.json"
    jp.write_text(json.dumps(result, indent=1, default=float) + "\n", encoding="utf-8")
    outputs.append(jp)

    lines = ["| item | paper | tss with field | outcome with field | tss field-free | outcome field-free |", "|---|---|---|---|---|---|"]
    for it in items:
        ff = it["tss_field_free"]
        lines.append(f"| {it['item']} | {it['paper']:g} +/- {it['reading_uncertainty']:g} {it['unit']} | {it['tss_with_field']:.3g} {it['unit']} | "
                     f"{it['outcome_with_field']} | {'-' if ff is None else format(ff, '.3g')} | {it['outcome_field_free'] or '-'} |")
    lines += ["", "Sweep over the local hour (decides nothing; the hours of Fig. 1 are not stated):", "",
              "| LT | peak fp MHz | X reflection km | round trip dB with field | dB field-free to the O cutoff | dB field-free to the X cutoff |",
              "|---|---|---|---|---|---|"]
    for r in sweep:
        fmt = lambda v: "-" if v is None or not math.isfinite(v) else f"{v:.1f}"  # noqa: E731
        lines.append(f"| {r['hour_lt']:02d} | {r['max_fp_mhz']:.2f} | {fmt(r['x_reflection_km'])} | {fmt(r['round_trip_db_with_field'])} | "
                     f"{fmt(r['round_trip_db_field_free_o'])} | {fmt(r['round_trip_db_field_free_to_x_cutoff'])} |")
    lines += ["", "Diagnostic, decides no outcome: the X-mode absorption with the field on the paper's own day profile to its reflection height of "
              f"{diag['top_km']:.0f} km gives {diag['round_trip_db']:.1f} dB round trip (band {diag['round_trip_db_low']:.1f} to "
              f"{diag['round_trip_db_high']:.1f} dB) and an E peak of {diag['e_peak_db_per_km']:.2f} dB/km at {diag['e_peak_km']:.0f} km "
              f"(band {diag['e_peak_db_per_km_low']:.2f} to {diag['e_peak_db_per_km_high']:.2f}), against {diag['paper_round_trip_db']:g} dB and "
              f"{diag['paper_e_peak_db_per_km']:g} dB/km in the paper.  Field-free the same profile gave "
              f"{ff_diag.get('round_trip_db', float('nan')):.1f} dB (band {ff_diag.get('round_trip_db_low', float('nan')):.1f} to "
              f"{ff_diag.get('round_trip_db_high', float('nan')):.1f} dB).  The field is {diag['field_t_at_100km'] * 1e6:.1f} uT at 100 km, "
              f"{diag['field_angle_deg_at_100km']:.0f} deg from the vertical."]
    n_ok = sum(it["outcome_with_field"] == "reproduced" for it in items)
    n_ff = sum(it["outcome_field_free"] == "reproduced" for it in items)
    summary = (f"{n_ok} of {len(items)} items reproduced with the field at the primary hours (day 10 LT, night 04 LT), against {n_ff} "
               "field-free.  Complete collisional Appleton-Hartree X wave, vertical wave normal, IRI-2020 and NRLMSISE-00 profiles of "
               "the pinned study, collision frequency electron-ion plus electron-neutral, integrated from 65 km to the collisionless "
               "X cutoff.  The paper's values are readings by eye of Fig. 1.\n\n" + "\n".join(lines))
    metrics = {"items": len(items), "reproduced": n_ok, "reproduced_field_free": n_ff,
               "differs_cause_not_isolated": sum(it["outcome_with_field"] == "differs, cause not isolated" for it in items),
               "not_reproduced": sum(it["outcome_with_field"] == "not reproduced" for it in items)}
    return StudyResult(outputs=outputs, summary=summary, metrics=metrics)
