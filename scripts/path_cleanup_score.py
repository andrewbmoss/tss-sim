"""Layer: scripts
WP: WP6
Claims: C2
Status: exploratory
Requirements: SCI-01

Score the tracked O and X paths on the radar-coincident ISIS ionograms, and the layered peak that follows from them.

Exploratory, not strict, not citable.  The ionograms and radar profiles are the PC copies of the SCI-01 test thread (``--storage``), the same
126 ionograms as ``scripts/wif_radar_tracker.py`` (``--max-km`` 500, swept, one per file).  The radar peak is the log-quadratic fit of that
script (25 km bins, 150 to 600 km, 15 minutes either side).  No TOPIST value is used.

For each ionogram and variant (a set of tracker settings, below) this saves the paths (``<name>.<variant>.npz``) and a row of scores:

* ``frac_above``: the share of tracked O samples above the radar foF2 (above ``1.0``, and ``1.1`` times it).  An O echo cannot lie above
  foF2, so these samples are off the echo whatever the image shows.  The share below the radar foF2 says nothing about whether a sample
  is on the echo; it is the other measure below that does.
* ``top_ratio``: the highest tracked O frequency over the radar foF2.
* ``cusp_err_km``: of the tracked O samples between 0.9 and 1.0 times the radar foF2, the median range minus the range of the radar peak
  (satellite height minus hmF2).  The O echo near foF2 has a range of about that, plus the delay in the topside ionosphere.
* the layered chain's hmF2 and NmF2 against the radar, as in ``wif_radar_tracker.py``.

``python scripts/path_cleanup_score.py --storage C:/Users/Andrew/mcp_code_executor/storage --out ../runs/path_a --variant f4 pair``
``python scripts/path_cleanup_score.py --summarise ../runs/path_a``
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

sys.path.insert(0, str(Path(__file__).resolve().parent))

F4: dict[str, Any] = {"fn_prior": "moving_trace", "streak_bridge": True, "xo_order": "predicted", "ground_min_frac_hsat": 9.0, "peak_stop": True}
PAIR: dict[str, Any] = {**F4, "ox_pair": True, "ox_pair_keep": True}
VARIANTS: dict[str, dict[str, Any]] = {"default": {}, "f4": F4, "pair": PAIR}


def foF2_mhz(nmf2_m3: float) -> float:
    return 8.98 * math.sqrt(nmf2_m3) / 1e6


def cases(storage: Path, max_km: float = 500.0, sats: tuple[str, ...] = ("isis1", "isis2")) -> list[dict[str, Any]]:
    import wif_radar_tracker as w

    pts = w.radar_points(storage)
    out, seen = [], set()
    for sat in sats:
        for c in json.load(open(storage / f"{sat}_os2_index.json")):
            if c.get("swept") == "True" and float(c["distance_km"]) <= max_km and (sat, c["os2"]) not in seen:
                seen.add((sat, c["os2"]))
                out.append({"sat": sat, **c})
    times = sorted({datetime.datetime.fromisoformat(c["time_utc"][:19]) for c in out})
    pid, n, last = {}, 0, None
    for t in times:
        if last is None or (t - last).total_seconds() > 1200:
            n += 1
        pid[t] = n
        last = t
    for c in out:
        t = datetime.datetime.fromisoformat(c["time_utc"][:19])
        rp = w.radar_profile(pts.get(c["radar"], []), t)
        c["pass"] = pid[t]
        c["rp"] = rp
        c["path"] = str(storage / f"{c['sat']}_os2" / c["os2"])
        hit = sorted((storage / "topist_isr").glob(f"{c['os2'][:14]}_*")) if (storage / "topist_isr").is_dir() else []
        c["topist"] = str(hit[0]) if hit else ""
    return out


def path_scores(freq_hz: np.ndarray, range_m: np.ndarray, rp: dict[str, Any] | None, h_sat_km: float) -> dict[str, Any]:
    o = np.isfinite(range_m[:, 0])
    x = np.isfinite(range_m[:, 1])
    out: dict[str, Any] = {"n_o": int(o.sum()), "n_x": int(x.sum())}
    if rp is None:
        return out
    fo = foF2_mhz(rp["nmf2"])
    f = freq_hz / 1e6
    out["fo_radar_mhz"] = fo
    if o.any():
        out["top_ratio"] = float(f[o].max() / fo)
        out["above_1.0"] = float(np.mean(f[o] > fo))
        out["above_1.1"] = float(np.mean(f[o] > 1.1 * fo))
        out["above_1.25"] = float(np.mean(f[o] > 1.25 * fo))
        sel = o & (f >= 0.9 * fo) & (f <= fo)
        out["n_near_top"] = int(sel.sum())
        if sel.any():
            out["cusp_err_km"] = float(np.median(range_m[sel, 0]) / 1e3 - (h_sat_km - rp["hmf2_km"]))
    return out


def vs_topist(freq_hz: np.ndarray, range_m: np.ndarray, rec: Any, tol_km: float = 45.0) -> dict[str, Any]:
    """Each tracked sample of each column against TOPIST's O and X traces (interpolated at its frequency).

    ``<col>_on_o``, ``<col>_on_x`` (within ``tol_km`` of that trace), ``<col>_above`` (above the top of TOPIST's O trace, or of its X trace for
    the X column), ``<col>_none`` (in the frequency range of the trace but off both, or below its start); as counts.
    """
    tfo, tro = rec.o_trace_mhz_km
    tfx, trx = rec.x_trace_mhz_km
    f = freq_hz / 1e6
    out: dict[str, Any] = {"top_o_mhz": float(np.max(tfo)) if len(tfo) else float("nan")}
    for k, nm in ((0, "o"), (1, "x")):
        m = np.isfinite(range_m[:, k])
        r = range_m[m, k] / 1e3
        fm = f[m]
        on_o = np.zeros(m.sum(), bool)
        on_x = np.zeros(m.sum(), bool)
        for tf, tr, on in ((tfo, tro, on_o), (tfx, trx, on_x)):
            if len(tf) > 1:
                o = np.argsort(tf)
                inside = (fm >= tf.min()) & (fm <= tf.max())
                on[inside] = np.abs(np.interp(fm[inside], tf[o], tr[o]) - r[inside]) <= tol_km
        top = (np.max(tfo) if nm == "o" else (np.max(tfx) if len(tfx) else np.max(tfo))) if len(tfo) else np.inf
        above = fm > top
        out.update({f"{nm}_n": int(m.sum()), f"{nm}_on_o": int(on_o.sum()), f"{nm}_on_x": int((on_x & ~on_o).sum()),
                    f"{nm}_above": int((above & ~on_o & ~on_x).sum()),
                    f"{nm}_none": int((~above & ~on_o & ~on_x).sum())})
    # TOPIST's own samples found by the tracked O and X column
    for tf, tr, nm in ((tfo, tro, "to"), (tfx, trx, "tx")):
        n = len(tf)
        hit_own = hit_other = 0
        for fq, rq in zip(tf, tr, strict=True):
            for k in (0, 1):
                m = np.isfinite(range_m[:, k]) & (np.abs(f - fq) <= 0.5 * np.median(np.diff(np.sort(f))) + 1e-9)
                if m.any() and np.min(np.abs(range_m[m, k] / 1e3 - rq)) <= tol_km:
                    if k == (0 if nm == "to" else 1):
                        hit_own += 1
                    else:
                        hit_other += 1
        out.update({f"{nm}_n": n, f"{nm}_found": hit_own, f"{nm}_on_other_col": hit_other})
    return out


def layered_scores(ion: Any, freq_hz: np.ndarray, range_m: np.ndarray, snr_db: np.ndarray, sigma_m: np.ndarray, quality: np.ndarray,
                   info: dict[str, Any], sigma: bool = False, use_x: bool = False, n_fit: int | None = None) -> dict[str, Any]:
    """The layered chain (O inversion, or O and X with ``use_x``; peak step, ``n_fit`` points) on the given paths: hmF2 (km) and NmF2 (m^-3).

    The foF2 prior is ``info["cusp"]``.
    """
    from tss.interfaces import Ionogram, PlatformState
    from tss.l3_signal.ionogram import _jsonable
    from tss.l4_retrieval import (
        LaminationRetrieval,
        MagnetoionicLaminationRetrieval,
        complete_to_peak,
        with_uncertainty,
    )

    out: dict[str, Any] = {}
    g = Ionogram(freq_hz=freq_hz, virtual_range_m=np.asarray(range_m, float), snr_db=np.asarray(snr_db, float), modes=("O", "X"),
                 flags={"range_sigma_m": np.where(np.isfinite(sigma_m), sigma_m, -1.0).tolist(), "tracker": _jsonable(info),
                        "sample_quality": np.asarray(quality, int).tolist()})
    year = ion.year if ion.year > 1900 else 1900 + ion.year
    ep = (datetime.datetime(year, 1, 1) + datetime.timedelta(days=ion.doy - 1, hours=ion.hour, minutes=ion.minute,
                                                             seconds=ion.second)).strftime("%Y-%m-%dT%H:%M:%SZ")
    plat = PlatformState(alt_m=ion.alt_km * 1e3, lat_deg=ion.lat_deg, lon_deg=ion.lon_deg, epoch=ep)
    l4 = (LaminationRetrieval(magnetoionic=True, field=ion.dipole_field, use_x=True) if use_x
          else MagnetoionicLaminationRetrieval(field=ion.dipole_field))
    prof = l4.invert(g, plat)
    if sigma:
        try:
            prof = with_uncertainty(prof, g, plat, l4=l4)
        except Exception as exc:  # the peak step works without the sigma
            out["sigma_error"] = type(exc).__name__
    _, est = complete_to_peak(prof, g, **({} if n_fit is None else {"n_fit": n_fit}))
    out["layered_hm_km"] = est.hmf2_m / 1e3 if math.isfinite(est.hmf2_m) else float("nan")
    out["layered_nm"] = float(est.nmf2)
    return out


def one(job: tuple[dict[str, Any], str, dict[str, Any], str, bool, bool]) -> dict[str, Any]:
    c, name, settings, outdir, layered, sigma = job
    warnings.filterwarnings("ignore")
    t0 = time.time()
    row: dict[str, Any] = {"file": c["os2"], "sat": c["sat"], "pass": c["pass"], "variant": name, "error": "",
                           "radar_hm_km": None if c["rp"] is None else c["rp"]["hmf2_km"],
                           "radar_nm": None if c["rp"] is None else c["rp"]["nmf2"], "distance_km": float(c["distance_km"])}
    try:
        from tss.data import isis_os2
        from tss.l3_signal.ionogram import _jsonable
        from tss.l3_signal.isis_tracking import track_ionogram

        ion = isis_os2.read_os2(c["path"])
        res = track_ionogram(ion, ion.dipole_field, **settings)
        np.savez_compressed(Path(outdir) / f"{c['os2']}.{name}.npz", freq_hz=res.freq_hz, range_m=res.range_m, snr_db=res.snr_db,
                            sigma_m=res.sigma_m, quality=res.quality, info=json.dumps(_jsonable(res.info)))
        row["h_sat_km"] = float(ion.alt_km)
        row.update(path_scores(res.freq_hz, res.range_m, c["rp"], float(ion.alt_km)))
        if c.get("topist"):
            from tss.data import spdf_topist as tp

            row["topist"] = vs_topist(res.freq_hz, res.range_m, tp.read_topist(c["topist"]))
        cusp = res.info.get("cusp") or {}
        row["cusp_mhz"] = cusp.get("fo_hz", float("nan")) / 1e6 if cusp else float("nan")
        if layered and row["n_o"] > 0:
            row.update(layered_scores(ion, res.freq_hz, res.range_m, res.snr_db, res.sigma_m, res.quality, res.info, sigma))
    except Exception as exc:
        row["error"] = f"{type(exc).__name__}: {str(exc)[:150]}"
    row["seconds"] = round(time.time() - t0, 1)
    return row


def med(v: Any) -> float:
    a = np.array([x for x in v if x is not None and np.isfinite(x)], float)
    return float(np.median(a)) if a.size else float("nan")


def summarise(rows: list[dict[str, Any]], bad_km: float = 60.0) -> list[str]:
    lines = []
    for var in sorted({r["variant"] for r in rows}):
        rr = [r for r in rows if r["variant"] == var and not r["error"] and r.get("radar_hm_km") is not None]
        lines.append(f"Variant {var}: {len(rr)} ionograms with a radar peak, {len({r['pass'] for r in rr})} passes, "
                     f"{sum(1 for r in rows if r['variant'] == var and r['error'])} errors")
        has = [r for r in rr if r.get("n_o", 0) > 0]
        lines.append(f"  with a tracked O path: {len(has)}; O samples per ionogram, median {med(r['n_o'] for r in has):.0f}")
        for k in ("top_ratio", "above_1.0", "above_1.1", "above_1.25", "cusp_err_km"):
            v = [r.get(k, np.nan) for r in has]
            a = np.array([x for x in v if np.isfinite(x)], float)
            if a.size:
                lines.append(f"  {k:11s} n {a.size:3d}  median {np.median(a):7.2f}  quartiles {np.percentile(a, 25):7.2f} {np.percentile(a, 75):7.2f}")
        pooled_n = sum(r["n_o"] for r in has)
        for k in ("above_1.0", "above_1.1"):
            lines.append(f"  pooled share of O samples {k.replace('above_', 'above ')} x foF2: "
                         f"{sum(r[k] * r['n_o'] for r in has if k in r) / max(pooled_n, 1):.3f}")
        lay = [r for r in rr if np.isfinite(r.get("layered_hm_km", np.nan))]
        if lay:
            by: dict[int, list[tuple[float, float, float]]] = collections.defaultdict(list)
            for r in lay:
                by[r["pass"]].append((abs(r["layered_hm_km"] - r["radar_hm_km"]), abs(r["layered_nm"] / r["radar_nm"] - 1), r["layered_hm_km"] - r["radar_hm_km"]))
            p = np.array([[med(x[i] for x in v) for i in range(3)] for v in by.values()])
            lines.append(f"  layered peak: n {len(lay)} passes {len(by)}  hmF2 abs {np.nanmedian(p[:, 0]):.1f} km (signed {np.nanmedian(p[:, 2]):+.1f})  "
                         f"NmF2 abs {np.nanmedian(p[:, 1]) * 100:.1f} %  over {bad_km:.0f} km on {sum(abs(r['layered_hm_km'] - r['radar_hm_km']) > bad_km for r in lay)}")
    return lines


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--storage", type=Path, default=Path("C:/Users/Andrew/mcp_code_executor/storage"))
    ap.add_argument("--out", type=Path)
    ap.add_argument("--variant", nargs="+", default=["pair"])
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--no-layered", action="store_true")
    ap.add_argument("--sigma", action="store_true", help="with_uncertainty before the peak step, as the production chain (slow)")
    ap.add_argument("--summarise", type=Path)
    a = ap.parse_args()
    if a.summarise:
        rows = json.load(open(a.summarise / "rows.json"))
        print("\n".join(summarise(rows)))
        return
    cs = cases(a.storage)
    if a.limit:
        cs = cs[: a.limit]
    a.out.mkdir(parents=True, exist_ok=True)
    jobs = [(c, v, VARIANTS[v], str(a.out), not a.no_layered, a.sigma) for c in cs for v in a.variant]
    print(f"{len(jobs)} runs on {a.workers} workers", flush=True)
    rows = []
    with Pool(a.workers) as pool:
        for k, r in enumerate(pool.imap_unordered(one, jobs, chunksize=1), 1):
            rows.append(r)
            if k % 20 == 0 or k == len(jobs):
                print(k, "of", len(jobs), flush=True)
    json.dump(rows, open(a.out / "rows.json", "w"), indent=1)
    txt = summarise(rows)
    (a.out / "summary.txt").write_text("\n".join(txt) + "\n")
    print("\n".join(txt))


if __name__ == "__main__":
    sys.exit(main())
