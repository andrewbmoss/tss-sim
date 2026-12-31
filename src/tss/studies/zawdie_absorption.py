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
uncertainty stated beside them.  The caption and text of Fig. 1 give only the date and the words daytime and
nighttime.  The plot of the paper's Fig. 2 is titled 14 March 2010 at 10 LT, so the day is most likely 10 LT, and
the hour of the night is not stated anywhere.  The study takes 10 LT (10 UT at 0 E, the hour of the paper's Figs. 5 and 6)
for the day and 04 LT (the hour of its Fig. 7) for the night, fixed before the run.  It also runs every second
hour of the day, as a sensitivity table that does not decide any outcome: a match found at some other hour
would be a fit of an unstated hour, and is reported as that.

The paper's right-hand panels give the attenuation against altitude, up through the layer and back down.  Its
final value, 45 dB by day and 2.3 dB by night, is the round trip, and the value at the turning point is half of
it.  The middle panels give dB per kilometre of the one-way profile.  The study compares round-trip totals and
one-way peaks.  The paper's D, E and F boundaries are dashed lines at about 60, 90 and 150 km.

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
    plasma_frequency,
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

#: (name, year, month, day, hour UT, minute UT).  At 0 E, local time is UT.  Every second hour is run.
CASES = tuple((f"h{h:02d}lt", 2010, 3, 14, h, 0) for h in range(0, 24, 2))
#: The two hours fixed before the run for the paper's day and night.
PRIMARY = {"day": "h10lt", "night": "h04lt"}

#: Readings of Fig. 1 by eye from the page image: (value, reading uncertainty).  Totals are round trip, the final
#: value of the attenuation curve.  Peaks are dB per kilometre of the one-way profile.  Shares are from the text
#: of the paper (pp. 768-769).  "Rough" readings are marked in the item name.
PAPER = {
    "day": {
        "total_db": (44.7, 1.0), "reflection_km": (178.0, 4.0),
        "d_peak_db_per_km": (0.29, 0.1), "d_peak_km": (72.0, 5.0),
        "e_peak_db_per_km": (1.0, 0.05), "e_peak_km": (95.0, 3.0),
        "f_peak_db_per_km": (1.65, 0.1), "f_peak_km": (178.0, 4.0),
        "share_d": (0.30, 0.10), "share_e": (0.60, 0.10), "share_f": (0.10, 0.10),
    },
    "night": {
        "total_db": (2.3, 0.05), "reflection_km": (262.0, 5.0),
        "f_peak_db_per_km": (1.5, 0.2), "f_peak_km": (262.0, 5.0),
        "share_d": (0.15, 0.10), "share_e": (0.15, 0.10), "share_f": (0.70, 0.10),
    },
}
ROUGH = {("day", "d_peak_db_per_km"), ("day", "d_peak_km"), ("night", "f_peak_db_per_km"), ("night", "f_peak_km")}
#: Readings of the paper's own day profile, for the diagnostic that runs the tss absorption on it.  Fig. 1 left
#: column (day): height km, log10 of the electron density in cm^-3, read at the pixel positions of the curve
#: (+/- 0.04 to 0.15 in log10, steep stretches the larger).  Fig. 2 (a 10 N, 0 E, 10 LT profile on the same date,
#: so not the 28 N of Fig. 1): the Schunk and Nagy total collision frequency in s^-1 (+/- 25 percent).
PAPER_DAY_NE = (
    (65.0, 2.2), (70.0, 2.63), (80.0, 3.09), (90.0, 4.27), (95.0, 4.85), (100.0, 5.05), (110.0, 5.12), (120.0, 5.15),
    (130.0, 5.17), (140.0, 5.22), (150.0, 5.26), (160.0, 5.30), (170.0, 5.34), (178.0, 5.38), (200.0, 5.50),
    (250.0, 5.79), (300.0, 6.05),
)
PAPER_DAY_NU = ((60.0, 3.7e7), (70.0, 8.7e6), (80.0, 2.0e6), (90.0, 3.6e5), (100.0, 6.4e4), (120.0, 4.7e3),
                (150.0, 1.06e3), (200.0, 4.4e2))
#: The paper's own X-mode reflection height, from Fig. 1, where its density reaches 10^5.38 cm^-3.
PAPER_DAY_TOP_KM = 178.0
#: The band of the diagnostic: density 0.1 in log10 and collision frequency 25 percent, the readings' uncertainty.
PAPER_NE_DEX = 0.1
PAPER_NU_FRACTION = 0.25

#: Region boundaries for the shares, km.  The paper does not give them.
D_TOP_KM = 90.0   # the dashed lines of Fig. 1 are at about 60, 90 and 150 km
E_TOP_KM = 150.0

#: The factor, km and share margins of the rule above.
FACTOR = 1.5
HEIGHT_KM = 15.0
SHARE = 0.20


def request_for() -> dict[str, Any]:
    pts = [{"name": n, "year": y, "month": mo, "day": d, "hour_ut": h, "minute_ut": mi, "lat_deg": LAT_DEG,
            "lon_deg": LON_DEG} for (n, y, mo, d, h, mi) in CASES]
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


def segment_db(fine: np.ndarray, db_per_km: np.ndarray, lo_km: float, hi_km: float) -> float:
    """One-way dB between two heights."""
    cum = np.concatenate([[0.0], np.cumsum(0.5 * (db_per_km[1:] + db_per_km[:-1]) * np.diff(fine))])
    return float(np.interp(hi_km, fine, cum) - np.interp(lo_km, fine, cum))


_NAN_KEYS = ("o_reflection_km", "o_one_way_db", "x_reflection_km", "x_one_way_db", "share_d", "share_e", "share_f",
             "d_peak_db_per_km", "d_peak_km", "e_peak_db_per_km", "e_peak_km", "f_peak_db_per_km", "f_peak_km")


def peak_db(fine: np.ndarray, db_per_km: np.ndarray, lo_km: float, hi_km: float) -> tuple[float, float]:
    m = (fine >= lo_km) & (fine <= hi_km)
    if not m.any():
        return math.nan, math.nan
    i = int(np.argmax(db_per_km[m]))
    return float(db_per_km[m][i]), float(fine[m][i])


def analyse(p: dict[str, np.ndarray], b_t: np.ndarray, *, with_en: bool) -> dict[str, Any]:
    """One-way dB, reflection heights and the shares and peaks of the one-way profile for the O and X cutoffs.

    A wave that does not reach its cutoff has NaN for everything that depends on it, and ``max_fp_mhz`` says how
    close the layer came.  The dB per kilometre peaks are one way.
    """
    h = p["alt_km"]
    ne = np.where(np.isfinite(p["ne_m3"]) & (p["ne_m3"] > 0), p["ne_m3"], 0.0)
    nu_ei, nu_en = collisions(p)
    nu = nu_ei + (nu_en if with_en else 0.0)
    f_h = gyrofrequency(b_t)
    out: dict[str, Any] = dict.fromkeys(_NAN_KEYS, math.nan)
    out["max_fp_mhz"] = float(plasma_frequency(ne.max()) / 1e6)
    for label, f_h_arg in (("o", None), ("x", f_h)):
        top = reflection_km(h, ne, F_HZ, f_h_arg)
        out[f"{label}_reflection_km"] = top
        if not math.isfinite(top):
            continue
        fine, dbkm, total = absorption_profile(h, ne, nu, F_HZ, top)
        out[f"{label}_one_way_db"] = total
        if label == "o":
            out["height_km"], out["one_way_db_per_km"] = fine, dbkm
            if total > 0:
                out["share_d"] = segment_db(fine, dbkm, fine[0], D_TOP_KM) / total
                out["share_e"] = segment_db(fine, dbkm, D_TOP_KM, E_TOP_KM) / total
                out["share_f"] = segment_db(fine, dbkm, E_TOP_KM, top) / total
            out["d_peak_db_per_km"], out["d_peak_km"] = peak_db(fine, dbkm, fine[0], D_TOP_KM)
            out["e_peak_db_per_km"], out["e_peak_km"] = peak_db(fine, dbkm, 80.0, 130.0)
            out["f_peak_db_per_km"], out["f_peak_km"] = peak_db(fine, dbkm, E_TOP_KM, top)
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


def paper_profile_diagnostic() -> dict[str, Any]:
    """The tss field-free absorption on the paper's own day profile and collision readings (Figs. 1 and 2).

    This separates the profile from the method.  It is a diagnostic and decides no outcome: the profile and the
    collision frequency are readings of two plots, the collision frequency is for 10 N and not 28 N, and the
    integral runs to the paper's own reflection height with the field-free coefficient.  The band is the
    reading uncertainty (0.1 dex in density, 25 percent in collision frequency) taken at its two ends.
    """
    h = np.arange(PAPER_DAY_NE[0][0], PAPER_DAY_TOP_KM + 1e-9, FINE_STEP_KM)
    ne0 = 10.0 ** np.interp(h, *np.array(PAPER_DAY_NE).T) * 1.0e6
    hn, vn = np.array(PAPER_DAY_NU).T
    nu0 = np.exp(np.interp(h, hn, np.log(vn)))
    from tss.l1_propagation.absorption import absorption_coefficient

    def one_way(ne_scale: float, nu_scale: float) -> tuple[float, float, float]:
        k = absorption_coefficient(F_HZ, ne0 * ne_scale, nu0 * nu_scale) * 1000.0 * NEPER_TO_DB
        e = (h >= 80.0) & (h <= 130.0)
        return float(np.trapezoid(k, h)), float(k[e].max()), float(h[e][int(np.argmax(k[e]))])

    mid = one_way(1.0, 1.0)
    low = one_way(10.0**-PAPER_NE_DEX, 1.0 - PAPER_NU_FRACTION)
    high = one_way(10.0**PAPER_NE_DEX, 1.0 + PAPER_NU_FRACTION)
    return {
        "round_trip_db": 2.0 * mid[0], "round_trip_db_low": 2.0 * low[0], "round_trip_db_high": 2.0 * high[0],
        "e_peak_db_per_km": mid[1], "e_peak_db_per_km_low": low[1], "e_peak_db_per_km_high": high[1], "e_peak_km": mid[2],
        "paper_round_trip_db": PAPER["day"]["total_db"][0], "paper_e_peak_db_per_km": PAPER["day"]["e_peak_db_per_km"][0],
        "ratio_total": PAPER["day"]["total_db"][0] / (2.0 * mid[0]), "ratio_e_peak": PAPER["day"]["e_peak_db_per_km"][0] / mid[1],
        "top_km": PAPER_DAY_TOP_KM,
    }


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
    sidecar = bridge / "matlab" / f"zawdie_profile_{req['tag']}.json"
    for name, path in paths.items():
        prof = read_profile(path)
        y, mo, d, hh, mi = next(c[1:6] for c in CASES if c[0] == name)
        epoch = f"{y:04d}-{mo:02d}-{d:02d}T{hh:02d}:{mi:02d}:00Z"
        b_ned, field_provenance = field_ned_t(LAT_DEG, LON_DEG, prof["alt_km"] * 1e3, epoch)
        b_t = np.sqrt(np.sum(np.asarray(b_ned, dtype=float) ** 2, axis=0))
        nu_ei, nu_en = collisions(prof)
        results[name] = {
            "with_en": analyse(prof, b_t, with_en=True), "ei_only": analyse(prof, b_t, with_en=False),
            "b_t_at_100km": float(np.interp(100.0, prof["alt_km"], b_t)),
            "nu_en_over_nu_ei_at_100km": float(np.interp(100.0, prof["alt_km"], nu_en / np.maximum(nu_ei, 1e-30))),
        }
        manifest.add_input(path, role=f"IRI-2020 and NRLMSISE-00 profile, {name}")
        if not (out_dir / path.name).is_file():
            shutil.copy2(path, out_dir / path.name)
            outputs.append(out_dir / path.name)
        a_ = results[name]["with_en"]
        if "height_km" in a_:
            rows = ["height_km,one_way_db_per_km"] + [f"{h:.3f},{v:.6e}" for h, v in zip(a_["height_km"][::20], a_["one_way_db_per_km"][::20], strict=True)]
            pp = out_dir / f"zawdie_absorption_profile_{name}.csv"
            pp.write_text("\n".join(rows) + "\n", encoding="utf-8")
            outputs.append(pp)
    if sidecar.is_file():
        manifest.add_input(sidecar, role="IRI and MSIS export sidecar")
        if not (out_dir / sidecar.name).is_file():
            shutil.copy2(sidecar, out_dir / sidecar.name)
            outputs.append(out_dir / sidecar.name)

    # (key, label, tss value from the primary hour, rule kind, unit)
    def spec(a: dict[str, Any]):
        return (
            ("total_db", "total (round trip)", 2.0 * a["o_one_way_db"], "factor", "dB"),
            ("reflection_km", "reflection height", a["o_reflection_km"], "km", "km"),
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

    items: list[dict[str, Any]] = []
    for period, paper in PAPER.items():
        case = PRIMARY[period]
        a = results[case]["with_en"]
        ei = results[case]["ei_only"]
        for key, label, value, kind, unit in spec(a):
            if key not in paper:
                continue
            rough = (period, key) in ROUGH
            ei_value = {k: v for k, _, v, _, _ in spec(ei)}[key]
            items.append({
                "case": case, "period": period, "item": f"{period} {label}" + (" (rough reading)" if rough else ""), "unit": unit,
                "paper": paper[key][0], "reading_uncertainty": paper[key][1], "tss": value, "tss_ei_only": ei_value,
                "tss_to_x_cutoff": (2.0 * a["x_one_way_db"] if key == "total_db" else a["x_reflection_km"] if key == "reflection_km" else None),
                "outcome": classify(value, paper[key], kind),
                "note": ("the 5 MHz O wave does not reach its cutoff: the layer peaks at "
                         f"{a['max_fp_mhz']:.2f} MHz") if not math.isfinite(a["o_reflection_km"]) else "",
            })

    sweep = []
    for name in paths:
        a = results[name]["with_en"]
        sweep.append({
            "case": name, "hour_lt": int(name[1:3]), "max_fp_mhz": a["max_fp_mhz"], "o_reflection_km": a["o_reflection_km"],
            "x_reflection_km": a["x_reflection_km"], "round_trip_db": 2.0 * a["o_one_way_db"],
            "round_trip_db_ei_only": 2.0 * results[name]["ei_only"]["o_one_way_db"],
            "round_trip_db_to_x_cutoff": 2.0 * a["x_one_way_db"],
        })
    diagnostic = paper_profile_diagnostic()
    result = {"diagnostic_paper_profile": diagnostic, "hours_note": "the hours of Fig. 1 are not stated; the primary hours were fixed before the run (10 LT, 04 LT), the sweep is a sensitivity",
              "primary": PRIMARY, "rows": items, "sweep": sweep,
              "cases": {k: {kk: (vv if not isinstance(vv, dict) else {a_: b_ for a_, b_ in vv.items() if not isinstance(b_, np.ndarray)})
                            for kk, vv in v.items()} for k, v in results.items()},
              "field": field_provenance, "request": req}
    jp = out_dir / "zawdie_absorption.json"
    jp.write_text(json.dumps(result, indent=1, default=float) + "\n", encoding="utf-8")
    outputs.append(jp)

    lines = ["| item | paper | tss | outcome |", "|---|---|---|---|"]
    for it in items:
        lines.append(f"| {it['item']} | {it['paper']:g} +/- {it['reading_uncertainty']:g} {it['unit']} | {it['tss']:.3g} {it['unit']} | {it['outcome']} |")
    lines += ["", "Sweep over the local hour (not used for any outcome; the hours of Fig. 1 are not stated):", "",
              "| LT | peak fp MHz | O reflection km | X reflection km | round trip dB | dB, electron-ion only | dB, to the X cutoff |", "|---|---|---|---|---|---|---|"]
    for r in sweep:
        lines.append(f"| {r['hour_lt']:02d} | {r['max_fp_mhz']:.2f} | {r['o_reflection_km']:.0f} | {r['x_reflection_km']:.0f} | "
                     f"{r['round_trip_db']:.1f} | {r['round_trip_db_ei_only']:.1f} | {r['round_trip_db_to_x_cutoff']:.1f} |")
    d = diagnostic
    lines += ["", "Diagnostic, decides no outcome: the tss field-free absorption on the paper's own day profile (Fig. 1 density, "
              "Fig. 2 collision frequency, both read from the plots) to its reflection height of "
              f"{d['top_km']:.0f} km gives {d['round_trip_db']:.1f} dB round trip (band {d['round_trip_db_low']:.1f} to "
              f"{d['round_trip_db_high']:.1f} dB) and an E peak of {d['e_peak_db_per_km']:.2f} dB/km at {d['e_peak_km']:.0f} km "
              f"(band {d['e_peak_db_per_km_low']:.2f} to {d['e_peak_db_per_km_high']:.2f}), against {d['paper_round_trip_db']:g} dB and "
              f"{d['paper_e_peak_db_per_km']:g} dB/km in the paper.  The ratios are {d['ratio_total']:.2f} and {d['ratio_e_peak']:.2f}."]
    n_ok = sum(it["outcome"] == "reproduced" for it in items)
    summary = (f"{n_ok} of {len(items)} items reproduced at the primary hours (day 10 LT, night 04 LT).  Field-free absorption "
               "coefficient with the electron-ion and electron-neutral collision frequency, integrated from 65 km to the O cutoff; "
               "the X-mode cutoff height is reported beside it.  The paper's wave is the extraordinary mode in the Earth's field, "
               "and the field's effect on the coefficient is not included.  The paper's values are readings by eye of Fig. 1.\n\n"
               + "\n".join(lines))
    metrics = {"items": len(items), "reproduced": n_ok,
               "differs_cause_not_isolated": sum(it["outcome"] == "differs, cause not isolated" for it in items),
               "not_reproduced": sum(it["outcome"] == "not reproduced" for it in items)}
    return StudyResult(outputs=outputs, summary=summary, metrics=metrics)
