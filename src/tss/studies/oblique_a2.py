"""Layer: studies
WP: WP2, WP10
Claims: C2
Status: implemented (A2 of the oblique-echo plan; the bubble wall's echo, field-free ordinary mode)
Requirements: SCI-25, INS-16

Oblique echoes A2: the wall echo of ``tss.l1_propagation.offvertical`` against PHaRLAP
==================================================================================

A1 gives the echo of a planar bubble wall in closed form, with the density along the ray at the spacecraft's value
plus the wall.  This study traces the same wall with PHaRLAP's ``raytrace_3d`` through a three-dimensional grid whose
density is the L0 profile times the wall's step, so it keeps the vertical gradient that A1 neglects, and homes on the
ray that returns to the spacecraft (``matlab/tss/tss_offvertical_fan.m``).  The two are compared at the V2 agreement rule
(Andrew, 24 December 2026): the one-way group range agrees if it is within one range cell or its equivalent frequency
shift is within one A1 step.  The two must also agree on whether there is an echo.

WHAT IS RUN
-----------
Chapman profiles of ``wp4_campaign`` (the same six as ``oblique_a3`` unless ``profiles`` says otherwise), the spacecraft
at 500 km, a vertical wall east of the spacecraft at 20, 50, 100 or 200 km (``distances_km``) with a density ratio of 3,
10 or 100 and a scale length of 10 km.  Frequencies are 24 values across A1's echo band, one below it and one above it, so
that the edges are tested.

``uniform_profile=true`` is the control: the density is the spacecraft's at every height, so PHaRLAP has no vertical gradient and
the difference from A1 that remains is the curved Earth and the tracer.

WHAT IS NOT
-----------
No field and no collisions (the ordinary mode of a cold plasma), so group path only and no absorption; a planar wall;
a curved Earth in PHaRLAP against a flat one in A1 (a horizontal ray 50 km out sits 0.2 km above a straight line, 12.5 km
at 400 km).  The wall is a plane of constant longitude, so D is its distance at the spacecraft's height; it is farther
above and nearer below.  The ray's launch elevation is recorded and converted to an angle from the nadir, to compare with the arrival
angle A1 assigns (90 deg for a vertical wall).

HOW IT RUNS
-----------
The study writes the requests to ``data/bridge/python`` and needs the ray files in ``data/bridge/matlab``.  With
``--set oblique_a2.generate=true`` it traces them itself with ``matlab -batch`` (PHaRLAP and MATLAB on the machine);
otherwise it raises StudyInputMissing with the command.  Tracing is about 0.1 ms per ray, so the run is minutes.
"""

from __future__ import annotations

import dataclasses
import hashlib
import json
import math
import shutil
import subprocess
from pathlib import Path
from typing import Any

import numpy as np

from tss.constants import C_LIGHT
from tss.studies import StudyInputMissing, StudyResult, register_study

PLATFORM_ALT_KM = 500.0
SCALE_LENGTH_KM = 10.0
DISTANCES_KM = (20.0, 50.0, 100.0, 200.0)
RATIOS = (3.0, 10.0, 100.0)
N_BAND = 24
EL_MIN_DEG, EL_MAX_DEG, EL_STEP_DEG = -30.0, 10.0, 0.2
TOL = (1e-7, 0.01, 10.0)
GRID_STEP_KM = 5.0
HEADROOM_KM = 400.0
BEYOND_KM = 300.0
RANGE_CELL_KM = 1.0
CELL_KNEE_MHZ = 3.0
LON_DEG = 0.0
DEFAULTS: dict[str, Any] = {"profiles": ["mid_day_max", "mid_night_min", "high_night"], "distances_km": list(DISTANCES_KM),
                            "ratios": list(RATIOS), "generate": False, "bridge_dir": None,
                            "uniform_profile": False, "n_band": N_BAND}


def cell_km(freq_mhz: float) -> float:
    """The range cell of the A1 stepped sweep: 1.0 km from 3 MHz up, 3 MHz / f below it."""
    return max(RANGE_CELL_KM, CELL_KNEE_MHZ / float(freq_mhz))


def step_khz(freq_mhz: float) -> float:
    """The A1 frequency step, INS-02: min(0.05 f, 150 kHz)."""
    return min(0.05 * float(freq_mhz) * 1e3, 150.0)


def band_frequencies_mhz(f_n_mhz: float, ratio: float, n: int = N_BAND) -> np.ndarray:
    """One value below the echo band, ``n`` across it and one above it (the band is f_N to sqrt(ratio) f_N)."""
    top = math.sqrt(float(ratio))
    inner = np.linspace(1.02, top * 0.98, n)
    return f_n_mhz * np.concatenate([[0.9], inner, [top * 1.05]])


def structure_id(profile: str, distance_km: float, ratio: float) -> str:
    return f"{profile}_d{distance_km:g}_r{ratio:g}"


def agreement(a1_km: float, ph_km: float, freq_mhz: float, slope_km_per_hz: float) -> dict[str, Any]:
    """The V2 agreement rule for one frequency.  NaN means no echo."""
    ea, ep = math.isfinite(a1_km), math.isfinite(ph_km)
    out: dict[str, Any] = {"both": ea and ep, "only_a1": ea and not ep, "only_pharlap": ep and not ea, "neither": not (ea or ep),
                           "diff_km": math.nan, "within_cell": False, "eq_shift_khz": math.nan, "agrees": False}
    if ea and ep:
        d = ph_km - a1_km
        eq = abs(d / slope_km_per_hz) / 1e3 if math.isfinite(slope_km_per_hz) and slope_km_per_hz != 0 else math.nan
        within = abs(d) <= cell_km(freq_mhz)
        out.update(diff_km=d, within_cell=bool(within), eq_shift_khz=eq,
                   agrees=bool(within or (math.isfinite(eq) and eq <= step_khz(freq_mhz))))
    elif not (ea or ep):
        out["agrees"] = True
    return out


def _slope(freq_hz: np.ndarray, rng_km: np.ndarray) -> np.ndarray:
    ok = np.isfinite(rng_km)
    out = np.full(rng_km.shape, np.nan)
    if ok.sum() >= 3:
        out[ok] = np.gradient(rng_km[ok], freq_hz[ok])
    return out


def build_request(profile: str, structs: list[dict[str, Any]], freqs_mhz: list[float], state, lat_deg: float) -> tuple[dict, str]:
    """The request (without its tag) and the profile CSV text."""
    alt_km = np.asarray(state.alt_m, dtype=float) / 1e3
    ne = np.asarray(state.ne, dtype=float)
    csv = "alt_km,ne_m3\n" + "".join(f"{a:.4f},{n:.6e}\n" for a, n in zip(alt_km, ne, strict=True))
    req = {"profile": profile, "lat_deg": lat_deg, "lon_deg": LON_DEG, "platform_alt_km": PLATFORM_ALT_KM,
           "freq_mhz": [round(float(f), 6) for f in freqs_mhz], "tol": list(TOL), "el_min_deg": EL_MIN_DEG,
           "el_max_deg": EL_MAX_DEG, "el_step_deg": EL_STEP_DEG, "grid_step_km": GRID_STEP_KM,
           "headroom_km": HEADROOM_KM, "beyond_km": BEYOND_KM, "structures": structs}
    tag = hashlib.sha256((json.dumps(req, sort_keys=True) + csv).encode()).hexdigest()[:8]
    req = {**req, "tag": tag, "profile_file": f"offvertical_fan_profile_{tag}.csv"}
    return req, csv


def read_fan(path: Path) -> list[dict[str, Any]]:
    import csv as _csv

    with path.open(encoding="utf-8") as fh:
        rows = list(_csv.DictReader(fh))
    out = []
    for r in rows:
        out.append({"structure_id": r["structure_id"], "freq_mhz": float(r["freq_mhz"]), "status": int(float(r["status"])),
                    "el_deg": float(r["el_deg"]), "one_way_km": float(r["one_way_km"]), "east_turn_km": float(r["east_turn_km"]),
                    "miss_km": float(r["miss_km"]), "n_rays": int(float(r["n_rays"])), "n_roots": int(float(r["n_roots"]))})
    return out


def compare(profile: str, state, platform, struct: dict[str, Any], fan_rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """One row per frequency: A1's wall echo against the PHaRLAP one for one structure."""
    from tss.l1_propagation import offvertical as ov

    freqs = np.array([r["freq_mhz"] for r in fan_rows]) * 1e6
    wall = ov.BubbleWall(distance_m=struct["distance_km"] * 1e3, scale_length_m=struct["scale_length_km"] * 1e3,
                         density_ratio=struct["ratio"])
    e = ov.off_vertical_echoes(state, platform, freqs, structure=wall)
    a1 = np.full(freqs.size, np.nan)
    a1_aoa = np.full(freqs.size, np.nan)
    for f, d, aoa in zip(np.asarray(e.freq_hz), np.asarray(e.group_delay_s), np.asarray(e.aoa_deg), strict=True):
        k = int(np.argmin(np.abs(freqs - f)))
        if abs(freqs[k] - f) < 1.0 and math.isfinite(d):
            a1[k] = 0.5 * C_LIGHT * float(d) / 1e3
            a1_aoa[k] = float(aoa)
    slope = _slope(freqs, a1)
    rows = []
    for k, fr in enumerate(fan_rows):
        ph = fr["one_way_km"] if fr["status"] == 0 else math.nan
        ag = agreement(float(a1[k]), float(ph), fr["freq_mhz"], float(slope[k]))
        rows.append({"structure_id": struct["id"], "profile": profile, "distance_km": struct["distance_km"],
                     "ratio": struct["ratio"], "freq_mhz": fr["freq_mhz"], "a1_range_km": float(a1[k]),
                     "pharlap_range_km": float(ph), "pharlap_status": fr["status"], "cell_km": cell_km(fr["freq_mhz"]),
                     "step_khz": step_khz(fr["freq_mhz"]), "pharlap_el_deg": fr["el_deg"],
                     "pharlap_aoa_from_nadir_deg": 90.0 + fr["el_deg"] if fr["status"] == 0 else math.nan,
                     "a1_aoa_deg": float(a1_aoa[k]), "east_turn_km": fr["east_turn_km"], "n_roots": fr["n_roots"], **ag})
    return rows


def _pct(x: float) -> str:
    return f"{100 * x:.0f} %" if math.isfinite(x) else "n/a"


def summarise(rows: list[dict[str, Any]]) -> dict[str, Any]:
    both = [r for r in rows if r["both"]]
    d = np.array([abs(r["diff_km"]) for r in both]) if both else np.array([])
    rel = np.array([r["diff_km"] / r["a1_range_km"] for r in both]) if both else np.array([])
    out: dict[str, Any] = {
        "n": len(rows), "both": len(both), "only_a1": sum(r["only_a1"] for r in rows),
        "only_pharlap": sum(r["only_pharlap"] for r in rows), "neither": sum(r["neither"] for r in rows),
        "agree_of_both": float(np.mean([r["agrees"] for r in both])) if both else math.nan,
        "within_cell_of_both": float(np.mean([r["within_cell"] for r in both])) if both else math.nan,
        "median_abs_diff_km": float(np.median(d)) if d.size else math.nan,
        "p95_abs_diff_km": float(np.percentile(d, 95)) if d.size else math.nan,
        "max_abs_diff_km": float(d.max()) if d.size else math.nan,
        "median_signed_relative": float(np.median(rel)) if rel.size else math.nan,
        "median_pharlap_aoa_from_nadir_deg": float(np.median([r["pharlap_aoa_from_nadir_deg"] for r in both]))
        if both else math.nan,
    }
    out["by_distance"] = {f"{x:g} km": _block([r for r in rows if r["distance_km"] == x])
                          for x in sorted({r["distance_km"] for r in rows})}
    out["by_ratio"] = {f"{x:g}": _block([r for r in rows if r["ratio"] == x]) for x in sorted({r["ratio"] for r in rows})}
    return out


def _block(rs: list[dict[str, Any]]) -> dict[str, Any]:
    both = [r for r in rs if r["both"]]
    rel = [r["diff_km"] / r["a1_range_km"] for r in both]
    return {"n": len(rs), "both": len(both), "only_a1": sum(r["only_a1"] for r in rs),
            "only_pharlap": sum(r["only_pharlap"] for r in rs),
            "agree_of_both": float(np.mean([r["agrees"] for r in both])) if both else math.nan,
            "median_signed_relative": float(np.median(rel)) if rel else math.nan,
            "median_abs_diff_km": float(np.median([abs(r["diff_km"]) for r in both])) if both else math.nan}


def _text(res: dict[str, Any]) -> str:
    s = res["summary"]
    lines = ["# oblique_a2: the wall echo of A1 against PHaRLAP", "",
             f"{s['n']} structure-frequency rows.  Echo in both: {s['both']}; only in A1: {s['only_a1']}; only in PHaRLAP: "
             f"{s['only_pharlap']}; neither: {s['neither']}.  Agreement rule (one range cell or one A1 frequency step) holds in "
             f"{_pct(s['agree_of_both'])} of the rows with an echo in both, within one cell in {_pct(s['within_cell_of_both'])}.", "",
             f"One-way group range, PHaRLAP minus A1: median |difference| {s['median_abs_diff_km']:.2f} km, 95th percentile "
             f"{s['p95_abs_diff_km']:.2f} km, largest {s['max_abs_diff_km']:.2f} km, median signed relative difference "
             f"{100 * s['median_signed_relative']:.1f} %.  Median launch angle of the homing ray from the nadir "
             f"{s['median_pharlap_aoa_from_nadir_deg']:.1f} deg (A1 assigns 90 deg).", "",
             "| Wall distance | rows | echo in both | only A1 | only PHaRLAP | agree | median abs diff (km) | median signed relative |",
             "|---|---|---|---|---|---|---|---|"]
    for k, b in s["by_distance"].items():
        lines.append(f"| {k} | {b['n']} | {b['both']} | {b['only_a1']} | {b['only_pharlap']} | {_pct(b['agree_of_both'])} | "
                     f"{b['median_abs_diff_km']:.2f} | {100 * b['median_signed_relative']:.1f} % |")
    lines += ["", "| N_out / N_in | rows | echo in both | only A1 | only PHaRLAP | agree | median abs diff (km) | median signed relative |",
              "|---|---|---|---|---|---|---|---|"]
    for k, b in s["by_ratio"].items():
        lines.append(f"| {k} | {b['n']} | {b['both']} | {b['only_a1']} | {b['only_pharlap']} | {_pct(b['agree_of_both'])} | "
                     f"{b['median_abs_diff_km']:.2f} | {100 * b['median_signed_relative']:.1f} % |")
    return "\n".join(lines) + "\n"


def _jobs(opts: dict[str, Any]) -> list[dict[str, Any]]:
    from tss.studies import wp4_campaign as w

    jobs = []
    for p in opts["profiles"]:
        lat = float(w.PROFILES[p][0])
        state = w._l0_for(p).state_at(lat, LON_DEG, w.EPOCH, np.arange(100e3, 1000e3 + 1.0, 5e3))
        if opts.get("uniform_profile"):
            # The control: the density at every height is the spacecraft's, so there is no vertical gradient to bend the rays
            # and the only differences left between A1 and PHaRLAP are the curved Earth and the tracer itself.
            n_sat = float(np.interp(PLATFORM_ALT_KM * 1e3, np.asarray(state.alt_m), np.asarray(state.ne)))
            state = dataclasses.replace(state, ne=np.full_like(np.asarray(state.ne, dtype=float), n_sat))
        from tss.interfaces import PlatformState

        platform = PlatformState(alt_m=PLATFORM_ALT_KM * 1e3, lat_deg=lat, lon_deg=LON_DEG, epoch=w.EPOCH)
        from tss.l1_propagation.base import plasma_frequency_at

        f_n_mhz = float(plasma_frequency_at(state, PLATFORM_ALT_KM * 1e3)) / 1e6
        for ratio in opts["ratios"]:
            freqs = band_frequencies_mhz(f_n_mhz, ratio, int(opts.get("n_band", N_BAND)))
            structs = [{"id": structure_id(p, d, ratio), "distance_km": float(d), "scale_length_km": SCALE_LENGTH_KM,
                        "ratio": float(ratio)} for d in opts["distances_km"]]
            req, csv = build_request(p, structs, list(freqs), state, lat)
            jobs.append({"profile": p, "ratio": float(ratio), "state": state, "platform": platform, "structs": structs,
                         "request": req, "csv": csv})
    return jobs


def run(out_dir: Path, *, config: dict[str, Any], manifest: Any) -> StudyResult:
    from tss.config import repo_root

    opts = {**DEFAULTS, **dict(config.get("oblique_a2", {}) or {})}
    for key in ("profiles", "distances_km", "ratios"):
        v = opts[key]
        opts[key] = v if isinstance(v, list) else [v]
    bridge = Path(opts["bridge_dir"] or repo_root() / "data" / "bridge")
    generate = str(opts["generate"]).lower() in ("1", "true", "yes")
    jobs = _jobs(opts)
    py, mt = bridge / "python", bridge / "matlab"
    py.mkdir(parents=True, exist_ok=True)
    missing = []
    for j in jobs:
        tag = j["request"]["tag"]
        (py / j["request"]["profile_file"]).write_text(j["csv"], encoding="utf-8", newline="\n")
        (py / f"offvertical_fan_request_{tag}.json").write_text(json.dumps(j["request"], indent=2) + "\n", encoding="utf-8")
        if not (mt / f"offvertical_fan_{tag}.csv").is_file():
            missing.append(j)
    if missing and generate:
        from tss.data.local_models import matlab_executable

        exe = matlab_executable()
        if exe is None:
            raise RuntimeError("no MATLAB found: put 'matlab' on PATH or set TSS_MATLAB")
        root = repo_root()
        q = lambda p: str(p.resolve()).replace("'", "''")  # noqa: E731
        cmd = f"addpath('{q(root / 'matlab')}'); startup_tss; " + " ".join(
            f"tss_offvertical_fan('{q(py / ('offvertical_fan_request_' + j['request']['tag'] + '.json'))}', '{q(mt)}');"
            for j in missing)
        proc = subprocess.run([exe, "-batch", cmd], capture_output=True, text=True, cwd=str(root), check=False)
        if proc.returncode != 0:
            raise RuntimeError(f"MATLAB exited {proc.returncode} running tss_offvertical_fan.\n{proc.stdout}\n{proc.stderr}")
        missing = [j for j in jobs if not (mt / f"offvertical_fan_{j['request']['tag']}.csv").is_file()]
    if missing:
        tag = missing[0]["request"]["tag"]
        raise StudyInputMissing(
            f"{len(missing)} of {len(jobs)} fan files are not in {mt}.  The requests are in {py}.  Trace them on the machine with "
            f"MATLAB and PHaRLAP, for example the first:\n    matlab -batch \"startup_tss; tss_offvertical_fan("
            f"'{py / ('offvertical_fan_request_' + tag + '.json')}')\"\nor run again with --set oblique_a2.generate=true.")
    rows: list[dict[str, Any]] = []
    out_dir.mkdir(parents=True, exist_ok=True)
    for j in jobs:
        tag = j["request"]["tag"]
        fan = read_fan(mt / f"offvertical_fan_{tag}.csv")
        manifest.add_input(mt / f"offvertical_fan_{tag}.csv", role=f"PHaRLAP fan, {j['profile']}, ratio {j['ratio']:g}")
        for src in (mt / f"offvertical_fan_{tag}.csv", mt / f"offvertical_fan_{tag}.json",
                    py / f"offvertical_fan_request_{tag}.json", py / j["request"]["profile_file"]):
            if src.is_file() and not (out_dir / src.name).is_file():
                shutil.copy2(src, out_dir / src.name)
        for s in j["structs"]:
            rows += compare(j["profile"], j["state"], j["platform"], s, [r for r in fan if r["structure_id"] == s["id"]])
    res = {"summary": summarise(rows),
           "options": {k: opts[k] for k in ("profiles", "distances_km", "ratios", "uniform_profile", "n_band")}}
    cols = list(rows[0])
    csv_path = out_dir / "oblique_a2_rows.csv"
    csv_path.write_text(",".join(cols) + "\n" + "".join(
        ",".join(f"{r[c]:.6g}" if isinstance(r[c], float) else str(r[c]) for c in cols) + "\n" for r in rows), encoding="utf-8")
    js = out_dir / "oblique_a2.json"
    js.write_text(json.dumps(res, indent=2, default=str), encoding="utf-8")
    s = res["summary"]
    copied = sorted(p for p in out_dir.glob("offvertical_fan_*") if p.is_file())
    return StudyResult(outputs=[csv_path, js, *copied], summary=_text(res),
                       metrics={"agree_of_both": s["agree_of_both"], "median_abs_diff_km": s["median_abs_diff_km"],
                                "only_a1": s["only_a1"], "only_pharlap": s["only_pharlap"]})


register_study(
    "oblique_a2",
    description="Oblique echoes A2: the wall echo of A1 against a PHaRLAP fan, at the V2 agreement rule",
    work_packages=["WP2", "WP10"],
    claims=["C2"],
    status="implemented",
    requirements=["SCI-25", "INS-16"],
)(run)
