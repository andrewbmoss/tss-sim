"""Layer: scripts
WP: WP6
Claims: C2
Status: exploratory

Why TOPIST's scaled O and X traces disagree with one profile.

Exploratory, not strict, not citable.  For each ISIS-2 ionogram of the radar-coincidence set that passes ``wp6_scaled_f2.selectable`` the virtual
range of every scaled O and X sample is computed from TOPIST's own profile (the profile TOPIST fitted, with TOPIST's gyrofrequency and field angle),
through the forward model of :mod:`tss.l4_retrieval.whole_fit`.  The residual ``observed - predicted`` is kept per sample with the quantities that
each candidate cause should leave a pattern in:

* an error in our X forward model (the cut-off, the group index, the field at each height): a residual that depends on ``Y = f_H / f`` at the
  reflection, on the field angle and on the dip, with the same sign across ionograms, and in X only;
* a difference in scaling (TOPIST's pixel to range and frequency, or what it scaled): a residual that is random between ionograms, varies with
  the trace quality, and has both signs;
* a tilt or an off-vertical path: the observed range exceeds the predicted one by a factor (``obs = a * pred`` with ``a > 1``), in both modes together,
  and grows with the range;
* an instrument range offset: a constant ``obs = pred + b`` independent of frequency and range, with ``b`` different for O and X.

For each ionogram and mode ``obs = a * pred + b`` is fitted by least squares with 3 MAD clipping; the pooled table gives the distribution of
``a``, ``b`` and of the median residual, and the rank correlation of each with latitude, dip, field angle, gyrofrequency at the satellite, satellite height, solar
zenith angle, and (per sample) with ``Y``, depth below the satellite and ``f / foF2``.

``python scripts/ox_disagree.py --storage C:/Users/Andrew/mcp_code_executor/storage --out results/ox_disagree``
"""

from __future__ import annotations

import argparse
import json
import sys
import warnings
from multiprocessing import Pool
from pathlib import Path
from typing import Any

import numpy as np


def robust_line(x: np.ndarray, y: np.ndarray) -> tuple[float, float, int]:
    """``y = a x + b`` by least squares with 3 MAD clipping; returns ``a``, ``b`` and the number of samples kept."""
    keep = np.ones(x.size, dtype=bool)
    a, b = 1.0, 0.0
    for _ in range(3):
        if keep.sum() < 6 or np.ptp(x[keep]) < 1e-9:
            break
        a, b = np.polyfit(x[keep], y[keep], 1)
        r = y - (a * x + b)
        s = 1.4826 * float(np.median(np.abs(r[keep] - np.median(r[keep])))) + 1e-9
        keep = np.abs(r - np.median(r[keep])) < 3.0 * s
    return float(a), float(b), int(keep.sum())


def one(job: tuple[str, str]) -> dict[str, Any]:
    storage, name = job
    warnings.filterwarnings("ignore")
    from tss.constants import density_from_plasma_frequency as dn
    from tss.data import spdf_topist as tp
    from tss.l4_retrieval.whole_fit import forward_range_profile_m
    from tss.studies import wp6_scaled_f2 as w

    rec = tp.read_topist(str(Path(storage) / "topist_isr" / name))
    out: dict[str, Any] = {"name": name, "error": ""}
    ok, why = w.selectable(rec)
    if not ok:
        out["error"] = f"not selectable: {why}"
        return out
    try:
        fld = rec.dipole_field
        h_sat = rec.sat_alt_km * 1e3
        fgrid = np.linspace(rec.f_n_mhz * 1.0005, rec.fm_mhz * 0.9999, 800)
        h = rec.profile_height_km(fgrid) * 1e3
        o = np.argsort(h)
        hs, ns = h[o], np.asarray(dn(fgrid * 1e6))[o]

        def ne_t(hh):
            return np.interp(hh, hs, ns, left=ns[0], right=ns[-1])

        out.update(lat=rec.lat_deg, gm_lat=rec.gm_lat_deg, dip=rec.dip_deg, gyro_mhz=rec.gyro_mhz, sat_km=rec.sat_alt_km, zenith=rec.zenith_deg,
                   lmt=rec.lmt_hour, quality=rec.quality, fm=rec.fm_mhz, fs=rec.f_n_mhz, sunspot=rec.sunspot,
                   theta_deg=float(np.degrees(np.ravel(fld(np.array([h_sat]))[1])[0])))
        samples: dict[str, list[list[float]]] = {}
        for mode, (f_mhz, r_km) in (("O", rec.o_trace_mhz_km), ("X", rec.x_trace_mhz_km)):
            f = f_mhz * 1e6
            pred = forward_range_profile_m(f, mode, ne_t, float(hs[0]), h_sat, fld) / 1e3
            fin = np.isfinite(pred)
            rows = []
            for fi, ri, pi in zip(f[fin], r_km[fin], pred[fin], strict=True):
                # reflection height by the profile, for Y and the depth
                fh_sat = float(np.ravel(fld(np.array([h_sat]))[0])[0])
                if mode == "O":
                    fn = fi
                else:
                    fn = float(np.sqrt(max(fi * (fi - fh_sat), 0.0)))
                    for _ in range(4):
                        hr0 = float(rec.profile_height_km(np.clip(fn / 1e6, rec.f_n_mhz, rec.fm_mhz))) * 1e3
                        fh = float(np.ravel(fld(np.array([hr0]))[0])[0])
                        fn = float(np.sqrt(max(fi * (fi - fh), 0.0)))
                hr = float(rec.profile_height_km(np.clip(fn / 1e6, rec.f_n_mhz, rec.fm_mhz))) * 1e3
                fh_r = float(np.ravel(fld(np.array([hr]))[0])[0])
                rows.append([fi / 1e6, float(ri), float(pi), fh_r / fi, (h_sat - hr) / 1e3, fi / (rec.fm_mhz * 1e6)])
            samples[mode] = rows
            arr = np.array(rows) if rows else np.zeros((0, 6))
            out[f"{mode}_n"] = int(arr.shape[0])
            if arr.shape[0] >= 8:
                a, b, k = robust_line(arr[:, 2], arr[:, 1])
                res = arr[:, 1] - arr[:, 2]
                out.update({f"{mode}_a": a, f"{mode}_b_km": b, f"{mode}_kept": k, f"{mode}_med_resid_km": float(np.median(res)),
                            f"{mode}_med_abs_resid_km": float(np.median(np.abs(res))), f"{mode}_ratio": float(np.median(arr[:, 1] / arr[:, 2]))})
        out["samples"] = samples
    except Exception as exc:
        out["error"] = f"{type(exc).__name__}: {str(exc)[:120]}"
    return out


def rank_corr(x: np.ndarray, y: np.ndarray) -> float:
    k = np.isfinite(x) & np.isfinite(y)
    if k.sum() < 5:
        return float("nan")
    rx = np.argsort(np.argsort(x[k]))
    ry = np.argsort(np.argsort(y[k]))
    return float(np.corrcoef(rx, ry)[0, 1])


def pct(v: Any, q: tuple[int, ...] = (10, 50, 90)) -> str:
    a = np.array([x for x in v if x is not None and np.isfinite(x)], float)
    return "n/a" if a.size == 0 else " / ".join(f"{np.percentile(a, p):7.2f}" for p in q) + f"  (n {a.size})"


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--storage", required=True, type=Path)
    ap.add_argument("--out", required=True, type=Path)
    ap.add_argument("--workers", type=int, default=4)
    a = ap.parse_args()
    names = sorted({h["topist"] for h in json.load(open(a.storage / "topist_isr_index.json"))})
    with Pool(a.workers) as pool:
        res = pool.map(one, [(str(a.storage), n) for n in names], chunksize=1)
    a.out.mkdir(parents=True, exist_ok=True)
    json.dump(res, open(a.out / "ox_disagree.json", "w"), default=str)
    good = [r for r in res if not r["error"]]
    L = [f"{len(good)} ionograms of {len(res)} (selectable, with a TOPIST profile); residual = observed - predicted from TOPIST's profile, km",
         "10th / 50th / 90th percentile over ionograms:"]
    for m in ("O", "X"):
        L.append(f"  {m}: median residual {pct([r.get(f'{m}_med_resid_km') for r in good])}")
        L.append(f"  {m}: median |residual| {pct([r.get(f'{m}_med_abs_resid_km') for r in good])}")
        L.append(f"  {m}: slope a (obs = a pred + b) {pct([r.get(f'{m}_a') for r in good])}")
        L.append(f"  {m}: offset b, km {pct([r.get(f'{m}_b_km') for r in good])}")
        L.append(f"  {m}: median obs/pred {pct([r.get(f'{m}_ratio') for r in good])}")
    both = [r for r in good if "O_a" in r and "X_a" in r]
    L.append(f"X minus O (n {len(both)}): median residual {pct([r['X_med_resid_km'] - r['O_med_resid_km'] for r in both])}; slope {pct([r['X_a'] - r['O_a'] for r in both])}; offset {pct([r['X_b_km'] - r['O_b_km'] for r in both])}")
    L.append("Rank correlation of the per-ionogram median residual with:")
    meta = ("lat", "gm_lat", "dip", "theta_deg", "gyro_mhz", "sat_km", "zenith", "lmt", "quality", "fm")
    for m in ("O", "X"):
        L.append("  " + m + ": " + ", ".join(f"{k} {rank_corr(np.array([r.get(k, np.nan) for r in good], float), np.array([r.get(f'{m}_med_resid_km', np.nan) for r in good], float)):+.2f}" for k in meta))
    L.append("Per-sample rank correlation of the residual with (pooled, X then O):")
    for m in ("X", "O"):
        rows = np.array([s for r in good for s in r["samples"].get(m, [])], float)
        if rows.size:
            res = rows[:, 1] - rows[:, 2]
            L.append(f"  {m} (n {rows.shape[0]}): Y=fH/f {rank_corr(rows[:, 3], res):+.2f}, depth below satellite {rank_corr(rows[:, 4], res):+.2f}, f/foF2 {rank_corr(rows[:, 5], res):+.2f}, "
                     f"predicted range {rank_corr(rows[:, 2], res):+.2f}")
            for lo, hi in ((0, 0.2), (0.2, 0.4), (0.4, 0.7), (0.7, 5.0)):
                s = (rows[:, 3] >= lo) & (rows[:, 3] < hi)
                if s.sum() >= 10:
                    L.append(f"      Y in [{lo:.1f}, {hi:.1f}): n {int(s.sum()):5d} median residual {np.median(res[s]):+7.1f} km, median obs/pred {np.median(rows[s, 1] / rows[s, 2]):.3f}")
            for lo, hi in ((0, 200), (200, 400), (400, 700), (700, 2000)):
                s = (rows[:, 4] >= lo) & (rows[:, 4] < hi)
                if s.sum() >= 10:
                    L.append(f"      depth in [{lo}, {hi}) km: n {int(s.sum()):5d} median residual {np.median(res[s]):+7.1f} km, median obs/pred {np.median(rows[s, 1] / rows[s, 2]):.3f}")
    (a.out / "ox_disagree.txt").write_text("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    sys.exit(main())
