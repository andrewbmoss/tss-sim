"""HF absorption on a vertical 5 MHz path against Fig. 1 of Zawdie et al. (2017).

Layer:        study
WP:           WP8
Claims:       C1
Status:       implemented
Requirements: INS-10

The V3 replication of Zawdie et al. (2017, Radio Science 52, 767-783).  The paper computes HF absorption by ray tracing from the ground through
IRI-2016 and NRLMSISE-00, with the full Appleton-Hartree index and the collision frequency

    nu = nu_ei + nu_en,    nu_ei = 54.5 n_e[cm^-3] / Te^1.5,    nu_en from Schunk and Nagy, Eqs. (23)-(28).

Its Fig. 1 gives the attenuation along a 5 MHz extraordinary-mode vertical path at 28 N, 0 E on 14 March
2010, by day and by night.  The paper's values here are readings by eye from the page image, with the reading
uncertainty stated beside them.  The hours of Fig. 1 are not stated in the paper.  The study takes 10 LT (10 UT
at 0 E, the hour of the paper's Figs. 3, 5 and 6) for the day and 04 LT (the hour of Fig. 7) for the night, and
runs 12 LT and 22 LT as sensitivities.

WHAT IS COMPARED, AND WHAT IS NOT
The study uses the absorption coefficient of the tss L1 tier, ``(omega/c)|Im n|`` for a collisional
plasma without a magnetic field, integrated along the vertical from the bottom of the IRI profile (65 km) to the
reflection height.  The paper's wave is the extraordinary mode in the Earth's field.  Leaving the field out
(Andrew, 24 December 2026) has two effects, and the study reports the first and not the second:

1. The X-mode cutoff is at ``f_p^2 = f (f - f_H)`` and not at ``f_p = f``, so the X wave turns lower.  The study
   reports the integral to both cutoffs, with |B| from ``tss.l0_ionosphere.geomag`` (the model is recorded).
2. The field changes the absorption coefficient itself, through ``f -> f +/- f_L`` in the nondeviative term.  This
   is not included, and the size of the difference it makes is not isolated by this study.

The collision frequency is run both ways: electron-ion alone (the tss default) and electron-ion plus
electron-neutral (the option ``tss.constants.electron_neutral_collision_frequency``, off by default).  The
outcome against the paper uses the second, which is the paper's own collision frequency.

THE RULE, STATED BEFORE THE RUN
An item is ``reproduced`` when tss is within the reading uncertainty of the paper's value.  It is
``differs, cause not isolated`` when it is outside that uncertainty but within a factor of 1.5 of the paper's
value (dB and dB/km), within 15 km (heights) or within 20 percentage points (shares).  Beyond that it is
``not reproduced``.  A difference is never called explained here: no run isolates a cause.

RUNNING
-------
The IRI-2020 and NRLMSISE-00 profiles come from PHaRLAP on the machine that has it::

    tss study zawdie_absorption --set zawdie_absorption.generate=true --out results/zawdie_absorption
"""

from __future__ import annotations

import hashlib
import json
import math
import shutil
import subprocess
from pathlib import Path
from typing import Any

import numpy as np

from tss.constants import (
    collision_frequency,
    electron_neutral_collision_frequency,
    gyrofrequency,
)
from tss.studies import StudyInputMissing, StudyResult, register_study

LAT_DEG = 28.0
LON_DEG = 0.0
F_HZ = 5.0e6
START_KM = 65.0
STEP_KM = 1.0
COUNT = 536          # 65 to 600 km
FINE_STEP_KM = 0.05
NEPER_TO_DB = 8.685889638

#: (name, year, month, day, hour UT, minute UT, role).  At 0 E, local time is UT.
CASES = (
    ("day_10lt", 2010, 3, 14, 10, 0, "the paper's day"),
    ("night_04lt", 2010, 3, 14, 4, 0, "the paper's night"),
    ("day_12lt", 2010, 3, 14, 12, 0, "sensitivity"),
    ("night_22lt", 2010, 3, 14, 22, 0, "sensitivity"),
)

#: Readings of Fig. 1 by eye from the page image: (value, reading uncertainty).  The hours of the figure are
#: not stated in the paper.  Whether the totals and the per-kilometre curves are one way or round trip is to
#: be confirmed against the paper (PAPER_TWO_WAY below).
PAPER = {
    "day_10lt": {
        "total_db": (44.5, 2.0), "reflection_km": (175.0, 5.0),
        "e_peak_db_per_km": (1.0, 0.1), "e_peak_km": (95.0, 5.0),
        "f_peak_db_per_km": (1.6, 0.1), "f_peak_km": (178.0, 5.0),
        "share_d": (0.30, 0.10), "share_e": (0.60, 0.10), "share_f": (0.10, 0.10),
    },
    "night_04lt": {
        "total_db": (2.3, 0.5), "reflection_km": (260.0, 5.0),
    },
}
#: ``True`` when the paper's totals and per-km values are round trip, ``False`` when one way, ``None`` until
#: it is confirmed from the paper.  With ``None`` the paper-facing items are reported as ``not compared``.
PAPER_TWO_WAY: bool | None = None
#: Region boundaries for the shares, km.  The paper does not give them.
D_TOP_KM = 90.0
E_TOP_KM = 150.0

#: The factor, km and share margins of the rule above.
FACTOR = 1.5
HEIGHT_KM = 15.0
SHARE = 0.20


def request_for(tag_seed: str = "") -> dict[str, Any]:
    pts = [{"name": n, "year": y, "month": mo, "day": d, "hour_ut": h, "minute_ut": mi, "lat_deg": LAT_DEG,
            "lon_deg": LON_DEG} for (n, y, mo, d, h, mi, _) in CASES]
    body = {"points": pts, "alt_km": {"start": START_KM, "step": STEP_KM, "count": COUNT}, "r12": -1}
    tag = hashlib.sha256(json.dumps(body, sort_keys=True).encode()).hexdigest()[:8]
    return {"tag": tag, **body}


def read_profile(path: Path) -> dict[str, np.ndarray]:
    raw = np.genfromtxt(path, delimiter=",", names=True)
    return {name: np.asarray(raw[name], dtype=float) for name in raw.dtype.names}


def collisions(p: dict[str, np.ndarray]) -> tuple[np.ndarray, np.ndarray]:
    """(nu_ei, nu_en) in s^-1 on the profile's grid.  Te falls back to the neutral temperature where IRI gives none."""
    te = np.where(np.isfinite(p["te_k"]) & (p["te_k"] > 0), p["te_k"], p["tn_iri_k"])
    ne = np.where(np.isfinite(p["ne_m3"]) & (p["ne_m3"] > 0), p["ne_m3"], 0.0)
    nu_ei = collision_frequency(ne, te)
    nu_en = electron_neutral_collision_frequency(te, p["n_n2_cm3"], p["n_o2_cm3"], p["n_o_cm3"],
                                                 p["n_he_cm3"], p["n_h_cm3"])
    return np.asarray(nu_ei, dtype=float), np.asarray(nu_en, dtype=float)


def reflection_km(h_km: np.ndarray, ne: np.ndarray, f_hz: float, f_h_hz: np.ndarray | None = None) -> float:
    """First height at which the cutoff is reached coming up from the bottom, linear in ne between grid points."""
    from tss.constants import plasma_frequency

    fp2 = plasma_frequency(ne) ** 2
    target = f_hz**2 if f_h_hz is None else f_hz * (f_hz - f_h_hz)
    above = np.nonzero(fp2 >= target)[0]
    if above.size == 0:
        return math.nan
    i = int(above[0])
    if i == 0:
        return float(h_km[0])
    t0 = target[i - 1] if isinstance(target, np.ndarray) else target
    t1 = target[i] if isinstance(target, np.ndarray) else target
    # fp2 is linear in ne, so interpolate the difference fp2 - target
    d0, d1 = fp2[i - 1] - t0, fp2[i] - t1
    frac = d0 / (d0 - d1) if d1 != d0 else 0.0
    return float(h_km[i - 1] + frac * (h_km[i] - h_km[i - 1]))


def absorption_profile(h_km: np.ndarray, ne: np.ndarray, nu: np.ndarray, f_hz: float, top_km: float) -> tuple[np.ndarray, np.ndarray, float]:
    """(fine height km, one-way dB/km, one-way total dB) from the bottom to ``top_km``, on a 0.05 km grid."""
    from tss.l1_propagation.absorption import absorption_coefficient

    fine = np.arange(h_km[0], top_km + 1e-9, FINE_STEP_KM)
    ne_f = np.interp(fine, h_km, ne)
    nu_f = np.interp(fine, h_km, nu)
    kappa_np_m = absorption_coefficient(f_hz, ne_f, nu_f)
    db_per_km = kappa_np_m * 1000.0 * NEPER_TO_DB
    total = float(np.trapezoid(db_per_km, fine))
    return fine, db_per_km, total


def _segment(fine: np.ndarray, db_per_km: np.ndarray, lo_km: float, hi_km: float) -> float:
    """One-way dB between two heights."""
    cum = np.concatenate([[0.0], np.cumsum(0.5 * (db_per_km[1:] + db_per_km[:-1]) * np.diff(fine))])
    return float(np.interp(hi_km, fine, cum) - np.interp(lo_km, fine, cum))


def analyse(p: dict[str, np.ndarray], b_t: np.ndarray, *, with_en: bool) -> dict[str, Any]:
    h = p["alt_km"]
    ne = np.where(np.isfinite(p["ne_m3"]) & (p["ne_m3"] > 0), p["ne_m3"], 0.0)
    nu_ei, nu_en = collisions(p)
    nu = nu_ei + (nu_en if with_en else 0.0)
    f_h = gyrofrequency(b_t)
    out: dict[str, Any] = {}
    for label, f_h_arg in (("o", None), ("x", f_h)):
        top = reflection_km(h, ne, F_HZ, f_h_arg)
        out[f"{label}_reflection_km"] = top
        if not math.isfinite(top):
            out[f"{label}_one_way_db"] = math.nan
            continue
        fine, dbkm, total = absorption_profile(h, ne, nu, F_HZ, top)
        out[f"{label}_one_way_db"] = total
        if label == "o":
            out["height_km"], out["one_way_db_per_km"] = fine, dbkm
            out["share_d"] = _segment(fine, dbkm, fine[0], D_TOP_KM) / total if total > 0 else math.nan
            out["share_e"] = _segment(fine, dbkm, D_TOP_KM, E_TOP_KM) / total if total > 0 else math.nan
            out["share_f"] = _segment(fine, dbkm, E_TOP_KM, top) / total if total > 0 else math.nan
            e = (fine >= 80.0) & (fine <= 130.0)
            out["e_peak_one_way_db_per_km"] = float(dbkm[e].max()) if e.any() else math.nan
            out["e_peak_km"] = float(fine[e][int(np.argmax(dbkm[e]))]) if e.any() else math.nan
            ff = (fine >= E_TOP_KM) & (fine <= top)
            out["f_peak_one_way_db_per_km"] = float(dbkm[ff].max()) if ff.any() else math.nan
            out["f_peak_km"] = float(fine[ff][int(np.argmax(dbkm[ff]))]) if ff.any() else math.nan
    return out


def classify(value: float, paper: tuple[float, float], kind: str) -> str:
    ref, tol = paper
    if not math.isfinite(value):
        return "not reproduced"
    if abs(value - ref) <= tol:
        return "reproduced"
    if kind == "factor":
        near = ref / FACTOR <= value <= ref * FACTOR
    elif kind == "km":
        near = abs(value - ref) <= HEIGHT_KM
    else:
        near = abs(value - ref) <= SHARE
    return "differs, cause not isolated" if near else "not reproduced"


def _matlab_exe() -> str | None:
    from tss.data.local_models import matlab_executable

    return matlab_executable()


def _quote(text: Any) -> str:
    return str(text).replace("'", "''")


def _generate(req: dict[str, Any], bridge: Path, root: Path) -> None:
    exe = _matlab_exe()
    if exe is None:
        raise RuntimeError("no MATLAB found: put 'matlab' on PATH or set TSS_MATLAB")
    py = bridge / "python"
    py.mkdir(parents=True, exist_ok=True)
    request_path = (py / f"zawdie_request_{req['tag']}.json").resolve()
    request_path.write_text(json.dumps(req, indent=1) + "\n", encoding="utf-8")
    out = (bridge / "matlab").resolve()
    cmd = (f"addpath('{_quote(root / 'matlab')}'); startup_tss; "
           f"tss_zawdie_profiles('{_quote(request_path)}', '{_quote(out)}');")
    proc = subprocess.run([exe, "-batch", cmd], capture_output=True, text=True, timeout=600, cwd=str(root), check=False)
    if proc.returncode != 0:
        raise RuntimeError(f"MATLAB exited {proc.returncode} running tss_zawdie_profiles.\n{proc.stdout}\n{proc.stderr}")


@register_study(
    "zawdie_absorption",
    description="5 MHz vertical HF absorption, IRI-2020 and NRLMSISE-00, against Fig. 1 of Zawdie et al. (2017)",
    work_packages=["WP8"],
    claims=["C1"],
    status="implemented",
    requirements=["INS-10"],
)
def run(out_dir: Path, *, config: dict[str, Any], manifest: Any) -> StudyResult:
    from tss.config import repo_root
    from tss.l0_ionosphere.geomag import field_ned_t

    opts = dict(config.get("zawdie_absorption", {}) or {})
    generate = str(opts.get("generate", "false")).lower() in ("1", "true", "yes")
    root = repo_root()
    bridge = Path(opts.get("bridge_dir") or root / "data" / "bridge")
    req = request_for()
    paths = {c[0]: bridge / "matlab" / f"zawdie_profile_{req['tag']}_{c[0]}.csv" for c in CASES}
    if generate and not all(p.is_file() for p in paths.values()):
        _generate(req, bridge, root)
    missing = [n for n, p in paths.items() if not p.is_file()]
    if missing:
        (bridge / "python").mkdir(parents=True, exist_ok=True)
        rp = bridge / "python" / f"zawdie_request_{req['tag']}.json"
        rp.write_text(json.dumps(req, indent=1) + "\n", encoding="utf-8")
        raise StudyInputMissing(
            f"{len(missing)} of {len(paths)} IRI and MSIS profile files are not in {bridge / 'matlab'}.  The request was written to "
            f"{rp}.  Make them on the machine with MATLAB and PHaRLAP, for example:\n"
            f"    matlab -batch \"addpath('matlab'); startup_tss; tss_zawdie_profiles('{rp}', '{bridge / 'matlab'}')\"\n"
            "or run this study again with --set zawdie_absorption.generate=true."
        )

    out_dir.mkdir(parents=True, exist_ok=True)
    outputs: list[Path] = []
    results: dict[str, dict[str, Any]] = {}
    field_provenance: dict[str, Any] = {}
    for name, path in paths.items():
        prof = read_profile(path)
        y, mo, d, hh, mi = next(c[1:6] for c in CASES if c[0] == name)
        epoch = f"{y:04d}-{mo:02d}-{d:02d}T{hh:02d}:{mi:02d}:00Z"
        b_ned, field_provenance = field_ned_t(LAT_DEG, LON_DEG, prof["alt_km"] * 1e3, epoch)
        b_t = np.sqrt(np.sum(np.asarray(b_ned, dtype=float) ** 2, axis=0))
        res = {"with_en": analyse(prof, b_t, with_en=True), "ei_only": analyse(prof, b_t, with_en=False)}
        res["b_t_at_100km"] = float(np.interp(100.0, prof["alt_km"], b_t))
        res["nu_en_over_nu_ei_at_100km"] = float(np.interp(100.0, prof["alt_km"], collisions(prof)[1] / np.maximum(collisions(prof)[0], 1e-30)))
        results[name] = res
        manifest.add_input(path, role=f"IRI-2020 and NRLMSISE-00 profile, {name}")
        if not (out_dir / path.name).is_file():
            shutil.copy2(path, out_dir / path.name)
            outputs.append(out_dir / path.name)
        for suffix in (".json",):
            side = path.with_name(f"zawdie_profile_{req['tag']}{suffix}")
            if side.is_file() and not (out_dir / side.name).is_file():
                shutil.copy2(side, out_dir / side.name)
                outputs.append(out_dir / side.name)
        # per-km profile for plots and reading
        a = res["with_en"]
        rows = ["height_km,one_way_db_per_km"] + [f"{h:.3f},{v:.6e}" for h, v in zip(a["height_km"][::20], a["one_way_db_per_km"][::20], strict=True)]
        pp = out_dir / f"zawdie_absorption_profile_{name}.csv"
        pp.write_text("\n".join(rows) + "\n", encoding="utf-8")
        outputs.append(pp)

    scale = 1.0 if PAPER_TWO_WAY is False else 2.0
    items: list[dict[str, Any]] = []
    for case, paper in PAPER.items():
        a = results[case]["with_en"]
        mapping = (
            ("total_db", "total", a["o_one_way_db"] * scale, "factor", "dB"),
            ("reflection_km", "reflection height", a["o_reflection_km"], "km", "km"),
            ("e_peak_db_per_km", "E peak", a.get("e_peak_one_way_db_per_km", math.nan) * scale, "factor", "dB/km"),
            ("e_peak_km", "E peak height", a.get("e_peak_km", math.nan), "km", "km"),
            ("f_peak_db_per_km", "F peak", a.get("f_peak_one_way_db_per_km", math.nan) * scale, "factor", "dB/km"),
            ("f_peak_km", "F peak height", a.get("f_peak_km", math.nan), "km", "km"),
            ("share_d", "D share", a.get("share_d", math.nan), "share", ""),
            ("share_e", "E share", a.get("share_e", math.nan), "share", ""),
            ("share_f", "F share", a.get("share_f", math.nan), "share", ""),
        )
        for key, label, value, kind, unit in mapping:
            if key not in paper:
                continue
            convention_dependent = key in ("total_db", "e_peak_db_per_km", "f_peak_db_per_km")
            outcome = "not compared" if (convention_dependent and PAPER_TWO_WAY is None) else classify(value, paper[key], kind)
            items.append({"case": case, "item": label, "unit": unit, "paper": paper[key][0], "reading_uncertainty": paper[key][1],
                          "tss": value, "outcome": outcome,
                          "tss_ei_only": results[case]["ei_only"]["o_one_way_db"] * scale if key == "total_db" else None,
                          "tss_x_cutoff": results[case]["with_en"]["x_one_way_db"] * scale if key == "total_db" else
                          (results[case]["with_en"]["x_reflection_km"] if key == "reflection_km" else None)})
    result = {"epoch_note": "hours of Fig. 1 not stated; 10 LT and 04 LT assumed", "paper_two_way": PAPER_TWO_WAY, "rows": items,
              "cases": {k: {kk: (vv if not isinstance(vv, dict) else {a: b for a, b in vv.items() if not isinstance(b, np.ndarray)})
                            for kk, vv in v.items()} for k, v in results.items()},
              "field": field_provenance, "request": req}
    jp = out_dir / "zawdie_absorption.json"
    jp.write_text(json.dumps(result, indent=1, default=float) + "\n", encoding="utf-8")
    outputs.append(jp)

    lines = ["| case | item | paper | tss | outcome |", "|---|---|---|---|---|"]
    for it in items:
        lines.append(f"| {it['case']} | {it['item']} | {it['paper']:g} +/- {it['reading_uncertainty']:g} {it['unit']} | {it['tss']:.3g} {it['unit']} | {it['outcome']} |")
    n_ok = sum(it["outcome"] == "reproduced" for it in items)
    if PAPER_TWO_WAY is None:
        conv = "; ".join(f"{c}: one way {results[c]['with_en']['o_one_way_db']:.2f} dB, round trip {2 * results[c]['with_en']['o_one_way_db']:.2f} dB"
                         for c in PAPER)
        lines += ["", f"The paper's convention (one way or round trip) is not confirmed, so the dB items are not compared.  {conv}."]
    n_cmp = sum(it["outcome"] != "not compared" for it in items)
    summary = (f"{n_ok} of {n_cmp} compared items reproduced.  Field-free absorption coefficient and X-mode cutoff from |B| only; "
               "the paper's wave is the extraordinary mode in the Earth's field.  The paper's values are readings by eye of Fig. 1, "
               "and its hours are assumed.\n\n" + "\n".join(lines))
    metrics = {"items": len(items), "compared": n_cmp, "reproduced": n_ok,
               "differs_cause_not_isolated": sum(it["outcome"] == "differs, cause not isolated" for it in items),
               "not_reproduced": sum(it["outcome"] == "not reproduced" for it in items)}
    return StudyResult(outputs=outputs, summary=summary, metrics=metrics)
