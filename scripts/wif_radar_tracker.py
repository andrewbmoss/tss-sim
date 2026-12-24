"""Layer: scripts
WP: WP6
Claims: C2
Status: exploratory
Requirements: SCI-01

The whole-ionogram checker on tracker output, for ISIS ionograms that coincide with an incoherent scatter radar run.

Exploratory, not strict, not citable.  The ionograms and the radar profiles were found and downloaded by the SCI-01 test thread
(``Plans/retrieval_test_datasets_2026-12-21.md``); this script reads the PC copies (``--storage``: ``isis1_os2_index.json``,
``isis2_os2_index.json``, ``isr_data_index2.json``, ``isis1_os2/``, ``isis2_os2/``, ``isr_data/``).  The radar peak is the log-quadratic fit
of ``score_isr.py`` of the same thread (25 km bins, 150 to 600 km, 15 minutes either side of the ionogram).

For each ionogram, the tracker (ISIS adapter; ``--arm default`` is the tracker as it is, ``--arm f4`` adds the four F4 switches and the peak stop
of the ``isr_echo_census`` study) gives the O and X paths.  The layered chain (``MagnetoionicLaminationRetrieval``, ``with_uncertainty``,
``complete_to_peak``) uses the O path, as in production.  The whole-ionogram checker uses the O and X paths, with the tracker's cusp foF2 as
the prior (``whole``, what the onboard chain would have) and with no foF2 prior (``whole_free``).  No TOPIST value is used anywhere.

Scores, as in the radar test: within each pass first (median over its ionograms; passes split at 1200 s), then the median over passes.

* peak: ``hmF2`` (km) and ``NmF2`` (per cent) of the layered chain and of the checker against the radar peak;
* levels: for each retrieved level of the layered profile that falls inside the radar profile's altitude range, ``ln (n_e retrieved / n_e radar)``
  at that altitude, and the same for the checker's profile (the levels are the measured part of the profile, above the peak);
* checker as a detector: whether the verdict is ``differ`` (or ``fit_poor``) on the ionograms where the layered peak is more than
  ``--bad-km`` from the radar peak.

``python scripts/wif_radar_tracker.py --storage C:/Users/Andrew/mcp_code_executor/storage --out results/wif_radar_tracker --arm f4 --limit 4``
"""

from __future__ import annotations

import argparse
import collections
import datetime
import json
import math
import sys
import time
import warnings
from multiprocessing import Pool
from pathlib import Path
from typing import Any

import numpy as np

NAMES = "YEAR MONTH DAY HOUR MIN SEC GDALT GDLAT GLON NE NEL DNE EL1 AZ1".split()
F4 = {"fn_prior": "moving_trace", "streak_bridge": True, "xo_order": "predicted", "ground_min_frac_hsat": 9.0, "peak_stop": True}
# ``f4_pair``: the census settings (F4) plus the O/X pairing with the unreached columns kept (branch claude/ox-pair-repair, d947865)
ARMS: dict[str, dict[str, Any]] = {"default": {}, "f4": F4, "f4_pair": {**F4, "ox_pair": True, "ox_pair_keep": True}}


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


def radar_profile(points: list, t: datetime.datetime) -> dict[str, Any] | None:
    """Binned median profile (25 km) in the window, and the peak of the log-quadratic fit through the bins around the maximum (150 to 600 km)."""
    s = [(a, n) for (tt, a, n) in points if abs((tt - t).total_seconds()) <= 900]
    b: dict[int, list[float]] = collections.defaultdict(list)
    for a, n in s:
        b[int(a // 25)].append(n)
    keys = sorted(b)
    if len(keys) < 3:
        return None
    zall = np.array([k * 25 + 12.5 for k in keys])
    lall = np.array([math.log(float(np.median(b[k]))) for k in keys])
    sel = (zall >= 150) & (zall <= 600)
    if sel.sum() < 3:
        return None
    z, ln = zall[sel], lall[sel]
    i = int(np.argmax(ln))
    if i == 0 or i == len(ln) - 1:
        return None
    a, bb, c = np.polyfit(z[i - 1:i + 2], ln[i - 1:i + 2], 2)
    if not a < 0:
        return None
    h = min(max(-bb / (2 * a), z[i - 1]), z[i + 1])
    return {"hmf2_km": float(h), "nmf2": float(math.exp(a * h * h + bb * h + c)), "alt_km": zall.tolist(), "ln_ne": lall.tolist()}


def level_error(alt_m: np.ndarray, ne: np.ndarray, rp: dict[str, Any]) -> tuple[float, int]:
    """Median |ln(ne / radar ne)| at the levels inside the radar profile, above its peak."""
    za, zl = np.array(rp["alt_km"]), np.array(rp["ln_ne"])
    ok = np.isfinite(alt_m) & np.isfinite(ne) & (ne > 0) & (alt_m / 1e3 > rp["hmf2_km"]) & (alt_m / 1e3 >= za.min()) & (alt_m / 1e3 <= za.max())
    if ok.sum() < 3:
        return float("nan"), int(ok.sum())
    d = np.log(ne[ok]) - np.interp(alt_m[ok] / 1e3, za, zl)
    return float(np.median(np.abs(d))), int(ok.sum())


def one(job: tuple[str, str, str, dict[str, Any] | None, bool, float]) -> dict[str, Any]:
    path, arm, key, rp, skip_whole, diff_km = job
    warnings.filterwarnings("ignore")
    t0 = time.time()
    out: dict[str, Any] = {"path": path, "arm": arm, "key": key, "error": ""}
    try:
        from tss.data import isis_os2
        from tss.interfaces import Ionogram, PlatformState
        from tss.l3_signal.ionogram import _jsonable
        from tss.l3_signal.isis_tracking import track_ionogram
        from tss.l4_retrieval import (
            MagnetoionicLaminationRetrieval,
            complete_to_peak,
            with_uncertainty,
        )
        from tss.l4_retrieval import whole_fit as wf
        from tss.l4_retrieval.cross_mode import cross_mode_check

        ion = isis_os2.read_os2(path)
        res = track_ionogram(ion, ion.dipole_field, **ARMS[arm])
        g = Ionogram(freq_hz=res.freq_hz, virtual_range_m=np.asarray(res.range_m, float), snr_db=np.asarray(res.snr_db, float), modes=("O", "X"),
                     flags={"range_sigma_m": np.where(np.isfinite(res.sigma_m), res.sigma_m, -1.0).tolist(), "tracker": _jsonable(res.info),
                            "sample_quality": np.asarray(res.quality, int).tolist()})
        year = ion.year if ion.year > 1900 else 1900 + ion.year
        ep = (datetime.datetime(year, 1, 1) + datetime.timedelta(days=ion.doy - 1, hours=ion.hour, minutes=ion.minute, seconds=ion.second)).strftime("%Y-%m-%dT%H:%M:%SZ")
        plat = PlatformState(alt_m=ion.alt_km * 1e3, lat_deg=ion.lat_deg, lon_deg=ion.lon_deg, epoch=ep)
        out["n_o"] = int(np.isfinite(res.range_m[:, 0]).sum())
        out["n_x"] = int(np.isfinite(res.range_m[:, 1]).sum())
        cusp = res.info.get("cusp") or {}
        out["cusp_mhz"] = cusp.get("fo_hz", float("nan")) / 1e6 if cusp else float("nan")
        l4 = MagnetoionicLaminationRetrieval(field=ion.dipole_field)
        prof = l4.invert(g, plat)
        try:
            prof = with_uncertainty(prof, g, plat, l4=l4)
        except Exception as exc:  # the checker works without the sigma
            out["sigma_error"] = type(exc).__name__
        _, est = complete_to_peak(prof, g)
        out["n_prof"] = int(np.asarray(prof.alt_m).size)
        out["layered_hm_km"] = est.hmf2_m / 1e3 if math.isfinite(est.hmf2_m) else float("nan")
        out["layered_nm"] = float(est.nmf2)
        alt, ne = np.asarray(prof.alt_m, float), np.asarray(prof.ne, float)
        if rp:
            out["layered_level_err"], out["levels_n"] = level_error(alt, ne, rp)
        cm = cross_mode_check(g, prof, plat, ion.dipole_field, diff_km=diff_km)
        out.update(cm_verdict=cm.verdict, cm_reason=cm.reason, cm_n=cm.n_compared, cm_median_km=cm.median_abs_km, cm_p90_km=cm.p90_abs_km,
                   cm_scatter=cm.scatter_frac, cm_bands=len(cm.bands))
        for lab, kw in ((("whole", {}), ("whole_free", {"fo_prior": False})) if not skip_whole else ()):
            try:
                r = wf.fit_whole_ionogram(g, plat, ion.dipole_field, **kw)
                out.update({f"{lab}_status": r.status, f"{lab}_hm_km": r.hmf2_m / 1e3, f"{lab}_nm": r.nmf2, f"{lab}_chi2": r.flags.get("chi2_per_dof"),
                            f"{lab}_ambiguous": r.flags.get("ambiguous"), f"{lab}_sigma_km": r.hmf2_sigma_m / 1e3,
                            f"{lab}_per_mode": r.flags.get("per_mode")})
                if r.status == "fitted":
                    cmp = wf.compare_with_layered(r, prof, est)
                    out.update({f"{lab}_verdict": cmp["verdict"], f"{lab}_n_flagged": cmp.get("n_flagged"), f"{lab}_n_levels": cmp.get("n_levels"),
                                f"{lab}_max_dh_km": cmp.get("max_abs_dh_km"), f"{lab}_median_dh_km": cmp.get("median_dh_km"),
                                f"{lab}_peak_dh_km": cmp.get("peak_dh_km")})
                    if rp:
                        zz = np.linspace(float(np.min(alt)), float(np.max(alt)), 120)
                        out[f"{lab}_level_err"], _ = level_error(zz, r.density(zz), rp)
                else:
                    out[f"{lab}_verdict"] = "no_fit"
                    out[f"{lab}_reason"] = str(r.flags.get("reason", ""))[:80]
            except (ValueError, FloatingPointError, np.linalg.LinAlgError) as exc:
                out[f"{lab}_error"] = repr(exc)[:100]
    except Exception as exc:
        out["error"] = f"{type(exc).__name__}: {str(exc)[:150]}"
    out["seconds"] = round(time.time() - t0, 1)
    return out


def med(v: Any) -> float:
    a = np.array([x for x in v if x is not None and np.isfinite(x)], float)
    return float(np.median(a)) if a.size else float("nan")


def report(rows: list[dict[str, Any]], bad_km: float, maxdist: float) -> list[str]:
    lines: list[str] = []
    for arm in sorted({r["arm"] for r in rows}):
        rr = [r for r in rows if r["arm"] == arm and r.get("radar") and r["distance_km"] <= maxdist and not r["error"]
              and np.isfinite(r.get("layered_hm_km", np.nan)) and np.isfinite(r.get("layered_nm", np.nan))]
        lines.append(f"Arm {arm}: {len(rr)} ionograms with a radar peak within {maxdist:.0f} km and a layered estimate "
                     f"({len({r['pass'] for r in rr})} passes); errors {sum(1 for r in rows if r['arm'] == arm and r['error'])}")
        for lab in ("layered", "whole", "whole_free"):
            by: dict[int, list[tuple[float, float, float, float]]] = collections.defaultdict(list)
            for r in rr:
                if not np.isfinite(r.get(f"{lab}_hm_km", np.nan)):
                    continue
                by[r["pass"]].append((abs(r[f"{lab}_hm_km"] - r["radar"]["hmf2_km"]), abs(r[f"{lab}_nm"] / r["radar"]["nmf2"] - 1.0),
                                      r[f"{lab}_hm_km"] - r["radar"]["hmf2_km"], r.get(f"{lab}_level_err", np.nan)))
            if not by:
                lines.append(f"  {lab:11s} no estimates")
                continue
            p = np.array([[med([x[i] for x in v]) for i in range(4)] for v in by.values()])
            n = sum(len(v) for v in by.values())
            lines.append(f"  {lab:11s} n {n:3d} passes {len(by):2d}  hmF2 abs {np.nanmedian(p[:, 0]):6.1f} km (signed {np.nanmedian(p[:, 2]):+6.1f})  "
                         f"NmF2 abs {np.nanmedian(p[:, 1]) * 100:5.1f} %  level error |ln ne ratio| {np.nanmedian(p[:, 3]):5.2f}")
        for lab in ("whole", "whole_free"):
            ver = collections.Counter(r.get(f"{lab}_verdict", "none") for r in rr)
            lines.append(f"  verdicts '{lab}': " + ", ".join(f"{k} {v}" for k, v in sorted(ver.items())))
            bad = np.array([abs(r["layered_hm_km"] - r["radar"]["hmf2_km"]) > bad_km for r in rr])
            for what in (("differ",), ("differ", "fit_poor")):
                flag = np.array([r.get(f"{lab}_verdict") in what for r in rr])
                if bad.any() and (~bad).any():
                    lines.append(f"    layered peak wrong by over {bad_km:.0f} km on {int(bad.sum())} of {len(rr)}; flagged as {'/'.join(what)}: "
                                 f"{np.mean(flag[bad]) * 100:3.0f} % of the wrong, {np.mean(flag[~bad]) * 100:3.0f} % of the others")
            fl = [r[f"{lab}_n_flagged"] / r[f"{lab}_n_levels"] for r in rr if r.get(f"{lab}_n_levels")]
            lines.append(f"    share of levels flagged: median {np.median(fl) * 100 if fl else float('nan'):.0f} %, mean {np.mean(fl) * 100 if fl else float('nan'):.0f} %")
            pk = [abs(r[f"{lab}_peak_dh_km"]) for r in rr if np.isfinite(r.get(f"{lab}_peak_dh_km", np.nan))]
            lines.append(f"    |whole - layered| hmF2: median {np.median(pk) if pk else float('nan'):.0f} km")
        cmv = [r for r in rr if r.get("cm_verdict")]
        if cmv:
            lines.append("  cross-mode test (the X path against the X path the O-only layered profile predicts), with the layered peak error vs radar:")
            for v in ("consistent", "inconsistent", "cannot_check"):
                s = [r for r in cmv if r["cm_verdict"] == v]
                if s:
                    he = [abs(r["layered_hm_km"] - r["radar"]["hmf2_km"]) for r in s]
                    lines.append(f"    {v:13s} {len(s):3d}  layered hmF2 error median {np.median(he):5.0f} km, over {bad_km:.0f} km on {sum(h > bad_km for h in he):3d}")
            reasons = collections.Counter(r["cm_reason"][:48] for r in cmv if r["cm_verdict"] == "cannot_check")
            lines += [f"      cannot_check: {k} ({v})" for k, v in reasons.most_common(4)]
        if rr:
            lines.append(f"  X samples tracked: median {med(r.get('n_x') for r in rr):.0f}, O samples: median {med(r.get('n_o') for r in rr):.0f}")
    return lines


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--storage", required=True, type=Path)
    ap.add_argument("--out", required=True, type=Path)
    ap.add_argument("--arm", nargs="+", default=["f4"], choices=list(ARMS))
    ap.add_argument("--sat", nargs="+", default=["isis1", "isis2"])
    ap.add_argument("--max-km", type=float, default=500.0, help="largest radar distance (km)")
    ap.add_argument("--bad-km", type=float, default=60.0)
    ap.add_argument("--skip-whole", action="store_true", help="only the layered chain and the cross-mode test")
    ap.add_argument("--diff-km", type=float, default=15.0, help="cross-mode test: difference that makes an X sample off")
    ap.add_argument("--keys", type=Path, help="text file of OS2 file names to run, one per line")
    ap.add_argument("--limit", type=int, default=0, help="only the first N ionograms (smoke)")
    ap.add_argument("--workers", type=int, default=4)
    a = ap.parse_args()
    pts = radar_points(a.storage)
    cases, seen = [], set()
    for sat in a.sat:
        for c in json.load(open(a.storage / f"{sat}_os2_index.json")):
            if c.get("swept") == "True" and float(c["distance_km"]) <= a.max_km and (sat, c["os2"]) not in seen:
                seen.add((sat, c["os2"]))  # an ionogram near two radars is scored once, with the first
                cases.append((sat, c))
    if a.keys:
        wanted = set(a.keys.read_text().split())
        cases = [(sat, c) for sat, c in cases if c["os2"] in wanted]
    if a.limit:
        cases = cases[:a.limit]
    times = sorted({datetime.datetime.fromisoformat(c["time_utc"][:19]) for _, c in cases})
    pid: dict[datetime.datetime, int] = {}
    n, last = 0, None
    for t in times:
        if last is None or (t - last).total_seconds() > 1200:
            n += 1
        pid[t] = n
        last = t
    meta, jobs = {}, []
    for sat, c in cases:
        t = datetime.datetime.fromisoformat(c["time_utc"][:19])
        rp = radar_profile(pts.get(c["radar"], []), t)
        path = str(a.storage / f"{sat}_os2" / c["os2"])
        meta[path] = {"sat": sat, "file": c["os2"], "radar": c["radar"], "distance_km": float(c["distance_km"]), "pass": pid[t],
                      "radar_peak": None if rp is None else {k: rp[k] for k in ("hmf2_km", "nmf2")}}
        jobs += [(path, arm, c["os2"], rp, a.skip_whole, a.diff_km) for arm in a.arm]
    print(f"{len(jobs)} runs on {a.workers} workers", flush=True)
    rows = []
    with Pool(a.workers) as pool:
        for k, o in enumerate(pool.imap_unordered(one, jobs, chunksize=1), 1):
            m = meta[o["path"]]
            o.update({"sat": m["sat"], "distance_km": m["distance_km"], "pass": m["pass"], "radar": m["radar_peak"]})
            rows.append(o)
            if k % 10 == 0 or k == len(jobs):
                print(k, "of", len(jobs), flush=True)
    a.out.mkdir(parents=True, exist_ok=True)
    json.dump(rows, open(a.out / "wif_radar_tracker.json", "w"), indent=1)
    txt = report(rows, a.bad_km, a.max_km)
    (a.out / "wif_radar_tracker.txt").write_text("\n".join(txt) + "\n")
    print("\n".join(txt))


if __name__ == "__main__":
    sys.exit(main())
