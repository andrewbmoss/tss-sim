"""WP6: the X trace in the layered retrieval, on ISIS-2 ionograms that coincide with an incoherent scatter radar run.

    python scripts/x_trace_radar.py topist  --selection SEL.json --topist-dir DIR [--out DIR]
    python scripts/x_trace_radar.py tracker --selection SEL.json --topist-dir DIR --os2-dir DIR [--workers 4] [--out DIR]

``SEL.json`` lists the cases: for each, ``name`` (the TOPIST file), ``radar.hmf2_km`` and ``radar.nmf2`` (m^-3) of the
radar profile (28 ionograms on 7 passes, 22 to 23 December 2026).  None of these inputs is in git (the radar profiles and the
TOPIST and OS2 files are on Andrew's PC, ``mcp_code_executor\\storage``).

* ``topist``: TOPIST's own O and X traces, which are correctly labelled, inverted by ``LaminationRetrieval`` with and without
  ``use_x``, the peak fitted by ``complete_to_peak`` (``n_fit`` 8) with TOPIST's foF2 as the prior, and hmF2 and NmF2 scored
  against the radar.  Agreement with TOPIST's own profile at the same plasma frequency is printed as well; it is agreement and
  not truth.
* ``tracker``: our tracker (the settings of ``isr_echo_census``, with ``ox_pair`` off and on) on the OS2 ionogram, then the same
  inversion and scoring from the tracker's O and X columns and its own cusp foF2.  Also printed: how much of each tracker
  column lies within 45 km of TOPIST's O and of TOPIST's X trace, which is what says whether the labels are right.

Exploratory.  The cases are the TOPIST passes with a radar coincidence, TOPIST is an automatic scaler and not truth, and
nothing here is a dissertation result.  The numbers and their limits are in ``docs/error-budget.md`` (last section).
"""

from __future__ import annotations

import argparse
import glob
import json
import math
import os
import warnings
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from typing import Any

import numpy as np

TRACKER = {"fn_prior": "moving_trace", "streak_bridge": True, "xo_order": "predicted", "ground_min_frac_hsat": 9.0,
           "peak_stop": True}
"""The tracker of ``isr_echo_census``: the F4 switches and the peak stop."""
TOL_KM = 45.0
FLOOR_KM = 101.0
"""A fitted hmF2 at or below this is the fit's lower bound, not an estimate."""


def _near_share(f_mhz: np.ndarray, r_km: np.ndarray, tf: np.ndarray, tr: np.ndarray) -> float:
    ok = np.isfinite(r_km)
    if not ok.any() or tf.size < 2:
        return float("nan")
    o = np.argsort(tf)
    ref = np.interp(f_mhz[ok], tf[o], tr[o], left=np.nan, right=np.nan)
    good = np.isfinite(ref)
    return float(np.mean(np.abs(r_km[ok][good] - ref[good]) <= TOL_KM)) if good.any() else float("nan")


def _invert_and_fit(l4: Any, ig: Any, plat: Any, fit_ig: Any, fo: float) -> dict[str, Any]:
    from tss.constants import plasma_frequency
    from tss.l4_retrieval import complete_to_peak

    d: dict[str, Any] = {}
    try:
        prof = l4.invert(ig, plat)
        if prof.flags.get("no_trace"):
            return {"error": "no_trace"}
        lv = np.asarray(plasma_frequency(np.asarray(prof.ne)))[1:] / 1e6
        d.update(n=int(lv.size), top_frac=float(lv.max() / fo), x_lam=int(prof.flags.get("x_laminae", 0)),
                 nonpos=int(prof.flags.get("n_nonpositive_laminae", 0)), _lv=lv, _alt=np.asarray(prof.alt_m)[1:])
        _, est = complete_to_peak(prof, fit_ig, n_fit=8)
        d.update(hm=float(est.hmf2_m) / 1e3, nm=float(est.nmf2))
    except Exception as e:  # a failed fit is a row without hm
        d["error"] = repr(e)[:160]
    return d


def _topist_job(args: tuple[dict[str, Any], str]) -> list[dict[str, Any]]:
    warnings.filterwarnings("ignore")
    from tss.data import spdf_topist as tp
    from tss.l4_retrieval import LaminationRetrieval
    from tss.studies import wp6_scaled_f2 as w

    case, path = args
    rec = tp.read_topist(path)
    plat = w.platform_for(rec)
    fo = float(rec.fm_mhz)
    out = []
    for use_x in (False, True):
        ig = w.build_ionogram(rec, fo_prior=True)
        l4 = LaminationRetrieval(magnetoionic=True, field=rec.dipole_field, start_plasma_hz=rec.f_n_mhz * 1e6, use_x=use_x)
        d = _invert_and_fit(l4, ig, plat, ig, fo)
        row = {"name": case["name"][:15], "variant": "OX" if use_x else "O", "radar_hm": case["radar"]["hmf2_km"],
               "radar_nm": case["radar"]["nmf2"], **{k: v for k, v in d.items() if not k.startswith("_")}}
        if "_lv" in d:
            ok = (d["_lv"] < fo * 0.999) & (d["_lv"] > rec.f_n_mhz)
            if ok.any():
                row["rms_vs_topist_km"] = float(np.sqrt(np.mean(((d["_alt"][ok] - rec.profile_height_km(d["_lv"][ok]) * 1e3) / 1e3) ** 2)))
        out.append(row)
    return out


def _tracker_job(args: tuple[dict[str, Any], str, str]) -> list[dict[str, Any]]:
    warnings.filterwarnings("ignore")
    from tss.constants import plasma_frequency
    from tss.data import isis_os2
    from tss.data import spdf_topist as tp
    from tss.interfaces import Ionogram, PlatformState
    from tss.l3_signal.isis_tracking import track_ionogram
    from tss.l4_retrieval import LaminationRetrieval

    case, os2_path, topist_path = args
    ion = isis_os2.read_os2(os2_path)
    rec = tp.read_topist(topist_path)
    tfo, tro = rec.o_trace_mhz_km
    tfx, trx = rec.x_trace_mhz_km
    plat = PlatformState(alt_m=float(ion.alt_km) * 1e3, lat_deg=float(ion.lat_deg), lon_deg=float(ion.lon_deg),
                         epoch="2026-01-01T00:00:00Z")
    fo_radar = float(plasma_frequency(case["radar"]["nmf2"])) / 1e6
    out = []
    for pair in (False, True):
        res = track_ionogram(ion, ion.dipole_field, **TRACKER, ox_pair=pair)
        f = np.asarray(res.freq_hz, dtype=float)
        rng = np.asarray(res.range_m, dtype=float)
        info = dict(res.info or {})
        cusp = info.get("cusp")
        below = f / 1e6 <= 0.97 * fo_radar
        lab = {}
        for col, nm in ((0, "O"), (1, "X")):
            rr = np.where(below, rng[:, col], np.nan) / 1e3
            lab[f"{nm}_on_O"] = _near_share(f / 1e6, rr, tfo, tro)
            lab[f"{nm}_on_X"] = _near_share(f / 1e6, rr, tfx, trx)
        ig = Ionogram(freq_hz=f, virtual_range_m=rng, snr_db=np.asarray(res.snr_db, dtype=float), modes=("O", "X"),
                      flags={"tracker": info})
        for use_x in (False, True):
            l4 = LaminationRetrieval(magnetoionic=True, field=ion.dipole_field, use_x=use_x)
            d = _invert_and_fit(l4, ig, plat, ig, fo_radar)
            out.append({"name": case["name"][:15], "ox_pair": pair, "variant": "OX" if use_x else "O",
                        "radar_hm": case["radar"]["hmf2_km"], "radar_nm": case["radar"]["nmf2"], "fo_radar_mhz": fo_radar,
                        "fo_cusp_mhz": float(cusp["fo_hz"]) / 1e6 if cusp else float("nan"), **lab,
                        **{k: v for k, v in d.items() if not k.startswith("_")}})
    return out


def _stats(rows: list[dict[str, Any]], names: list[str]) -> str:
    e = np.array([r["hm"] - r["radar_hm"] for r in rows if r["name"] in names])
    nm = np.array([r["nm"] / r["radar_nm"] - 1.0 for r in rows if r["name"] in names])
    return (f"n={e.size:2d}  hmF2 signed {np.median(e):+7.1f} km, abs median {np.median(np.abs(e)):6.1f}, p90 {np.percentile(np.abs(e), 90):6.1f}"
            f"  |  NmF2 signed {100 * np.median(nm):+6.1f} %, abs median {100 * np.median(np.abs(nm)):5.1f} %")


def _fitted(r: dict[str, Any]) -> bool:
    return "hm" in r and math.isfinite(r["hm"]) and r["hm"] > FLOOR_KM


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("mode", choices=("topist", "tracker"))
    ap.add_argument("--selection", required=True)
    ap.add_argument("--topist-dir", required=True)
    ap.add_argument("--os2-dir", default=None)
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--out", default=None)
    a = ap.parse_args()
    cases = json.load(open(a.selection))
    tdir = Path(a.topist_dir)
    if a.mode == "topist":
        jobs = [(c, str(tdir / c["name"])) for c in cases]
        fn: Any = _topist_job
    else:
        if not a.os2_dir:
            raise SystemExit("tracker mode needs --os2-dir")
        files = {os.path.basename(p)[:14]: p for p in glob.glob(os.path.join(a.os2_dir, "**", "*.os2bin"), recursive=True)}
        jobs = [(c, files[c["name"][:14]], str(tdir / c["name"])) for c in cases]
        fn = _tracker_job
    with ProcessPoolExecutor(max_workers=max(1, a.workers)) as ex:
        rows = [r for part in ex.map(fn, jobs) for r in part]
    if a.out:
        Path(a.out).mkdir(parents=True, exist_ok=True)
        json.dump(rows, open(Path(a.out) / f"x_trace_radar_{a.mode}.json", "w"))
    names_all = sorted({r["name"] for r in rows})
    groups = [("", rows)] if a.mode == "topist" else [(f"ox_pair={p}: ", [r for r in rows if r["ox_pair"] == p]) for p in (False, True)]
    for label, grp in groups:
        if a.mode == "tracker":
            for nm in ("O", "X"):
                for ref in ("O", "X"):
                    v = [r[f"{nm}_on_{ref}"] for r in grp if r["variant"] == "O" and math.isfinite(r[f"{nm}_on_{ref}"])]
                    print(f"{label}tracker {nm} column within {TOL_KM:.0f} km of TOPIST's {ref} trace: median share {np.median(v):.2f}")
        for v in ("O", "OX"):
            sel = [r for r in grp if r["variant"] == v and _fitted(r)]
            print(f"{label}{v:2s} fitted {len(sel):2d} of {len(names_all)} | " + (_stats(sel, [r['name'] for r in sel]) if sel else ""))
        both = [n for n in names_all
                if all(any(r["name"] == n and r["variant"] == v and _fitted(r) for r in grp) for v in ("O", "OX"))]
        if both:
            print(f"{label}paired, both fitted ({len(both)}):")
            for v in ("O", "OX"):
                print(f"    {v:2s} " + _stats([r for r in grp if r["variant"] == v], both))
            diff = [abs(next(r for r in grp if r["name"] == n and r["variant"] == "OX")["hm"] - next(r for r in grp if r["name"] == n and r["variant"] == "OX")["radar_hm"])
                    - abs(next(r for r in grp if r["name"] == n and r["variant"] == "O")["hm"] - next(r for r in grp if r["name"] == n and r["variant"] == "O")["radar_hm"])
                    for n in both]
            print(f"    OX closer to the radar hmF2 than O on {sum(d < 0 for d in diff)} of {len(diff)}, median change in |error| {np.median(diff):+.1f} km")
        if a.mode == "topist":
            rms = [r["rms_vs_topist_km"] for r in grp if "rms_vs_topist_km" in r]
            print("rms against TOPIST's own profile, O then OX medians:",
                  [round(float(np.median([r["rms_vs_topist_km"] for r in grp if r["variant"] == v and "rms_vs_topist_km" in r])), 1) for v in ("O", "OX")], f"(n={len(rms) // 2})")


if __name__ == "__main__":
    main()
