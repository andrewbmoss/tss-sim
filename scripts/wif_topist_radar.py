"""Layer: scripts
WP: WP6
Claims: C2
Status: exploratory
Requirements: SCI-01

The whole-ionogram fit on ISIS-2 ionograms that have a TOPIST scaled O and X trace and an incoherent scatter radar peak.

Exploratory, not strict, not citable.  The 57 radar-coincident ISIS-2 ionograms and their radar profiles were found and downloaded by
the SCI-01 test thread (``Plans/retrieval_test_datasets_2026-12-21.md`` in the Dissertation repository); this script reads the PC copies.

What it computes, for each ionogram that passes ``wp6_scaled_f2.selectable`` and has a radar peak (28 of 57, 7 passes):

* the reach of the O trace and of the X trace, as fractions of TOPIST's foF2 (the X trace is converted to plasma frequency by
  ``f_N = sqrt(f (f - f_H))``, with ``f_H`` at the height of TOPIST's profile);
* the peak fit of :mod:`tss.l4_retrieval.peak` applied to TOPIST's own profile cut at those reaches (what the layered peak step could
  do with the profile known exactly up to the cut);
* the layered retrieval of the scaled O trace (``wp6_scaled_f2.run_pass``, ``as_scaled``);
* the whole-ionogram fit (O and X, O only, with and without the foF2 prior, 6 coefficients, one family).

Scores are taken within each pass first (the median over its ionograms) and then across passes, as in the radar test.  The radar peak is
that of the 15-minute window of the radar file (log-quadratic through 25 km bins, 150 to 600 km), so it is itself good to about 25 km.

``python scripts/wif_topist_radar.py --storage C:/Users/Andrew/mcp_code_executor/storage --out results/wif_topist_radar``
"""

from __future__ import annotations

import argparse
import collections
import datetime
import json
import math
import sys
import warnings
from multiprocessing import Pool
from pathlib import Path
from typing import Any

import numpy as np

NAMES = "YEAR MONTH DAY HOUR MIN SEC GDALT GDLAT GLON NE NEL DNE EL1 AZ1".split()
VARIANTS: dict[str, dict[str, Any]] = {
    "OX_fo": {},
    "OX_fo_n6": {"n_coef": 6},
    "OX_fo_chebonly": {"families": ("chebyshev",)},
    "O_fo": {"modes": ("O",)},
    "OX_free": {"fo_prior": False},
    "O_free": {"modes": ("O",), "fo_prior": False},
}


def _num(x: str) -> float | None:
    try:
        v = float(x)
    except ValueError:
        return None
    return v if math.isfinite(v) else None


def radar_points(storage: Path) -> dict[str, list[tuple[datetime.datetime, float, float]]]:
    pts: dict[str, set] = collections.defaultdict(set)
    for e in json.load(open(storage / "isr_data_index2.json")):
        for line in open(storage / "isr_data" / e["out"], encoding="utf-8"):
            p = line.split()
            if len(p) != len(NAMES):
                continue
            d = dict(zip(NAMES, (_num(x) for x in p), strict=True))
            ne = d["NE"] if d["NE"] and d["NE"] > 0 else (10 ** d["NEL"] if d["NEL"] and 7 < d["NEL"] < 14 else None)
            if ne is None or d["GDALT"] is None:
                continue
            if d["EL1"] is not None and d["EL1"] < 45:
                continue
            if d["DNE"] is not None and d["DNE"] >= 0.5 * ne:
                continue
            t = datetime.datetime(int(d["YEAR"]), int(d["MONTH"]), int(d["DAY"]), int(d["HOUR"]), int(d["MIN"]), int(d["SEC"]))
            pts[e["radar"]].add((t, d["GDALT"], ne))
    return {k: sorted(v) for k, v in pts.items()}


def radar_peak(points: list, t: datetime.datetime) -> dict[str, float] | None:
    s = [(a, n) for (tt, a, n) in points if abs((tt - t).total_seconds()) <= 900 and 150 <= a <= 600]
    b: dict[int, list[float]] = collections.defaultdict(list)
    for a, n in s:
        b[int(a // 25)].append(n)
    keys = sorted(b)
    if len(keys) < 3:
        return None
    z = [k * 25 + 12.5 for k in keys]
    lg = [math.log(float(np.median(b[k]))) for k in keys]
    i = int(np.argmax(lg))
    if i == 0 or i == len(lg) - 1:
        return None
    a, bb, c = np.polyfit(z[i - 1:i + 2], lg[i - 1:i + 2], 2)
    if not a < 0:
        return None
    h = min(max(-bb / (2 * a), z[i - 1]), z[i + 1])
    return {"hmf2_km": float(h), "nmf2": float(math.exp(a * h * h + bb * h + c))}


def x_reach_mhz(rec: Any) -> float:
    fx, _ = rec.x_trace_mhz_km
    if fx.size == 0:
        return float("nan")
    fn = fx.copy()
    for _ in range(6):
        h = rec.profile_height_km(np.clip(fn, rec.fm_mhz * 1e-3, rec.fm_mhz)) * 1e3
        fh = rec.dipole_field(h)[0] / 1e6
        fn = np.sqrt(np.maximum(fx * (fx - fh), 0.0))
    return float(min(fn.max(), rec.fm_mhz))


def cut_fit_km(rec: Any, f_cut_mhz: float) -> float | None:
    """The layered peak step on TOPIST's profile known exactly up to ``f_cut_mhz``."""
    from tss.constants import density_from_plasma_frequency
    from tss.interfaces import DensityProfile
    from tss.l4_retrieval import complete_to_peak
    from tss.studies import wp6_scaled_f2 as w

    g = rec.freq_mhz
    f = g[(g >= rec.f_n_mhz) & (g <= min(f_cut_mhz, rec.fm_mhz * 0.9999))]
    if f.size < 5:
        return None
    h = rec.profile_height_km(f) * 1e3
    o = np.argsort(h)
    prof = DensityProfile(alt_m=h[o], ne=np.asarray(density_from_plasma_frequency(f * 1e6))[o], flags={"alt_sigma_total_m": [5000.0] * f.size})
    try:
        _, est = complete_to_peak(prof, w.build_ionogram(rec))
    except (ValueError, FloatingPointError, np.linalg.LinAlgError):
        return None
    return est.hmf2_m / 1e3 if np.isfinite(est.hmf2_m) else None


def one(job: tuple[str, str, str]) -> dict[str, Any]:
    storage, name, var = job
    from tss.data import spdf_topist as tp
    from tss.l4_retrieval.whole_fit import fit_whole_ionogram
    from tss.studies import wp6_scaled_f2 as w

    warnings.filterwarnings("ignore")
    rec = tp.read_topist(str(Path(storage) / "topist_isr" / name))
    out: dict[str, Any] = {"name": name, "var": var}
    if var == "reach":
        f_o = float(rec.o_trace_mhz_km[0].max())
        f_x = x_reach_mhz(rec)
        out.update(reach_o=f_o / rec.fm_mhz, reach_x=f_x / rec.fm_mhz, cut_o=cut_fit_km(rec, f_o), cut_x=cut_fit_km(rec, f_x))
        return out
    if var == "layered":
        row = w.run_pass(Path(storage) / "topist_isr" / name, variant="as_scaled")
        out.update(hm=row["hmf2_ours_km"], nm=row["nmf2_ours"], error=row["error"])
        return out
    fit = fit_whole_ionogram(w.build_ionogram(rec), w.platform_for(rec), rec.dipole_field, **VARIANTS[var])
    f = fit.flags
    out.update(status=fit.status, hm=fit.hmf2_m / 1e3, nm=fit.nmf2, sigma=fit.hmf2_sigma_m / 1e3, chi2=f.get("chi2_per_dof"),
               ambiguous=f.get("ambiguous"), spread=f.get("model_spread_hmf2_m", 0.0) / 1e3,
               x_resid_km=(f.get("per_mode", {}).get("X") or {}).get("median_abs_resid_km"))
    return out


def pass_ids(times: list[datetime.datetime]) -> dict[datetime.datetime, int]:
    pid: dict[datetime.datetime, int] = {}
    n, last = 0, None
    for t in sorted(set(times)):
        if last is None or (t - last).total_seconds() > 1200:
            n += 1
        pid[t] = n
        last = t
    return pid


def summarise(cases: list[dict[str, Any]], vals: dict[str, tuple[float, float]]) -> dict[str, float]:
    """Pass-median absolute and signed error of hmF2 and NmF2 against the radar, and the case-level absolute hmF2 error."""
    by: dict[int, list[tuple[float, float]]] = collections.defaultdict(list)
    case_abs = []
    for c in cases:
        if c["name"] not in vals:
            continue
        hm, nm = vals[c["name"]]
        if not (math.isfinite(hm) and math.isfinite(nm)):
            continue
        by[c["pass"]].append((hm - c["radar"]["hmf2_km"], nm / c["radar"]["nmf2"] - 1.0))
        case_abs.append(abs(hm - c["radar"]["hmf2_km"]))
    d = np.array([np.median(np.array(v)[:, 0]) for v in by.values()])
    dn = np.array([np.median(np.abs(np.array(v)[:, 1])) for v in by.values()])
    return {"cases": len(case_abs), "passes": len(by), "hmf2_pass_abs_km": float(np.median(np.abs(d))), "hmf2_pass_signed_km": float(np.median(d)),
            "hmf2_case_abs_km": float(np.median(case_abs)), "nmf2_pass_abs_frac": float(np.median(dn))}


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--storage", required=True, type=Path)
    ap.add_argument("--out", required=True, type=Path)
    ap.add_argument("--workers", type=int, default=6)
    a = ap.parse_args()
    from tss.constants import density_from_plasma_frequency
    from tss.data import spdf_topist as tp
    from tss.studies import wp6_scaled_f2 as w

    warnings.filterwarnings("ignore")
    pts = radar_points(a.storage)
    cases = []
    for h in json.load(open(a.storage / "topist_isr_index.json")):
        t = datetime.datetime.fromisoformat(h["time_utc"][:19])
        rec = tp.read_topist(str(a.storage / "topist_isr" / h["topist"]))
        ok, _ = w.selectable(rec)
        rp = radar_peak(pts.get(h["radar"], []), t)
        if ok and rp:
            cases.append({"name": h["topist"], "t": t.isoformat(), "radar": rp, "radar_name": h["radar"], "hm_topist": rec.hmf2_km,
                          "nm_topist": float(density_from_plasma_frequency(rec.fof2_mhz * 1e6))})
    pid = pass_ids([datetime.datetime.fromisoformat(c["t"]) for c in cases])
    for c in cases:
        c["pass"] = pid[datetime.datetime.fromisoformat(c["t"])]
    jobs = [(str(a.storage), c["name"], v) for c in cases for v in ["reach", "layered", *VARIANTS]]
    with Pool(a.workers) as pool:
        res = pool.map(one, jobs, chunksize=1)
    by_var: dict[str, dict[str, dict[str, Any]]] = collections.defaultdict(dict)
    for r in res:
        by_var[r["var"]][r["name"]] = r
    table = {"TOPIST's own values": summarise(cases, {c["name"]: (c["hm_topist"], c["nm_topist"]) for c in cases}),
             "layered retrieval of the scaled O trace": summarise(cases, {n: (r["hm"], r["nm"]) for n, r in by_var["layered"].items() if not r["error"]})}
    for v in VARIANTS:
        table[f"whole fit {v}"] = summarise(cases, {n: (r["hm"], r["nm"]) for n, r in by_var[v].items() if r["status"] == "fitted"})
    for key, label in (("cut_o", "layered peak step on TOPIST's profile cut at the O reach"), ("cut_x", "layered peak step on TOPIST's profile cut at the X reach")):
        table[label] = summarise(cases, {n: (r[key], c["nm_topist"]) for c in cases for n, r in [(c["name"], by_var["reach"][c["name"]])] if r[key] is not None})
    reach = {"reach_o_median": float(np.median([r["reach_o"] for r in by_var["reach"].values()])),
             "reach_x_median": float(np.nanmedian([r["reach_x"] for r in by_var["reach"].values()]))}
    # the constant guess: every pass given the median radar hmF2 of the other passes
    per_pass = collections.defaultdict(list)
    for c in cases:
        per_pass[c["pass"]].append(c["radar"]["hmf2_km"])
    med = {p: float(np.median(v)) for p, v in per_pass.items()}
    loo = [abs(med[p] - float(np.median([med[q] for q in med if q != p]))) for p in med]
    table["constant guess (other passes' median hmF2), leave one pass out"] = {"passes": len(med), "hmf2_pass_abs_km": float(np.median(loo))}
    a.out.mkdir(parents=True, exist_ok=True)
    json.dump({"cases": cases, "results": res, "table": table, "reach": reach}, open(a.out / "wif_topist_radar.json", "w"), indent=1, default=str)
    print(json.dumps({"reach": reach}, indent=1))
    for k, v in table.items():
        print(f"{k:72s}", {kk: (round(vv, 3) if isinstance(vv, float) else vv) for kk, vv in v.items()})


if __name__ == "__main__":
    sys.exit(main())
