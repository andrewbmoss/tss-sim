"""Step B: score the pairs built by build_pairs.py, following docs/ro-radar-pairing-protocol.md.

Usage: score_pairs.py <root> <radar> <out_dir>
Reads <root>/pairs_<radar>_{tight,primary,wide}.pkl and <root>/indices.csv, writes
<out_dir>/pairs_<radar>_<window>.csv and a markdown summary <out_dir>/summary_<radar>.md.
Uncertainties are bootstrap over days (2000 draws, seed 20270101), never over pairs.
"""
from __future__ import annotations

import csv
import pickle
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).parent))
from ro_metrics import compare  # noqa: E402

RNG = np.random.default_rng(20270101)
NB = 2000
HEIGHTS = (350, 400, 450, 500, 600)
LN_LIMIT = float(np.log(1.2))


def load_indices(root: Path):
    f107, kp = {}, {}
    p = root / "indices.csv"
    if p.exists():
        for r in csv.DictReader(open(p)):
            k = (int(r["year"]), int(r["month"]), int(r["day"]), int(r["hour"]))
            f107[k] = float(r["f107"])
            kp[k] = float(r["kp"])
    return f107, kp


def rows_for(pairs, f107, kp, site_lon):
    out = []
    for q in pairs:
        ok = np.isfinite(q["rad_ne"])
        r = compare(q["ro_alt"], q["ro_ne"], q["rad_alt"][ok], q["rad_ne"][ok])
        t = q["ro_time"]
        key = (t.year, t.month, t.day, t.hour)
        lt = (t.hour + t.minute / 60.0 + q["ro_lon"] / 15.0) % 24.0
        # radar peak error from the quoted density error at the grid point nearest the fitted peak
        e = np.nan
        if np.isfinite(r["hmf2_rad"]):
            i = int(np.argmin(np.abs(q["rad_alt"] - r["hmf2_rad"])))
            if np.isfinite(q["rad_err"][i]) and np.isfinite(q["rad_ne"][i]):
                e = 100.0 * q["rad_err"][i] / q["rad_ne"][i]
        r.update({"mission": q["mission"], "day": t.date().isoformat(), "time": t.isoformat(), "lt_h": lt,
                  "dist_km": q["dist_km"], "dt_min": q["dt_min"], "n_int": q["n_int"], "az": q["azimuth_deg"],
                  "f107": f107.get(key, np.nan), "kp": kp.get(key, np.nan), "rad_err_pct": e,
                  "ro_file": q["ro_file"]})
        out.append(r)
    return out


def boot(values_by_day, stat, n=NB):
    """Bootstrap over days.  values_by_day: dict day -> array of per-pair values (or tuples)."""
    days = list(values_by_day)
    if len(days) < 2:
        return (np.nan, np.nan)
    res = []
    for _ in range(n):
        pick = RNG.integers(0, len(days), len(days))
        arr = np.concatenate([values_by_day[days[i]] for i in pick])
        res.append(stat(arr))
    return tuple(np.nanpercentile(res, [16, 84]))


def share(rows, key, lim):
    v = np.array([abs(r[key]) for r in rows if np.isfinite(r[key])])
    return (v <= lim).mean() if len(v) else np.nan, len(v)


def share_ci(rows, key, lim):
    by = {}
    for r in rows:
        if np.isfinite(r[key]):
            by.setdefault(r["day"], []).append(abs(r[key]) <= lim)
    by = {k: np.array(v, float) for k, v in by.items()}
    return boot(by, np.mean)


def fmt_ci(x, ci, pct=True):
    s = 100 if pct else 1
    return f"{s * x:.0f} % ({s * ci[0]:.0f} to {s * ci[1]:.0f})" if pct else f"{x:.2f} ({ci[0]:.2f} to {ci[1]:.2f})"


def ok_stratum(rows):
    return len(rows) >= 30 and len({r["day"] for r in rows}) >= 10


def topside_ok(rows, which="ln"):
    """Share of pairs whose topside error is under 20 % (clarification 4)."""
    if which == "ln":
        v = [abs(r["rms_ln"]) <= LN_LIMIT for r in rows if np.isfinite(r["rms_ln"])]
    else:
        v = [abs(r["top450_pct"]) <= 20.0 for r in rows if np.isfinite(r["top450_pct"])]
    return (float(np.mean(v)) if v else np.nan), len(v)


def topside_ok_ci(rows, which="ln"):
    by = {}
    for r in rows:
        x = abs(r["rms_ln"]) <= LN_LIMIT if which == "ln" and np.isfinite(r["rms_ln"]) else \
            (abs(r["top450_pct"]) <= 20.0 if which != "ln" and np.isfinite(r["top450_pct"]) else None)
        if x is not None:
            by.setdefault(r["day"], []).append(float(x))
    by = {k: np.array(v) for k, v in by.items()}
    return boot(by, np.mean)


def percentiles(rows, key, ps=(5, 16, 50, 84, 95)):
    v = np.array([r[key] for r in rows if np.isfinite(r[key])])
    return np.percentile(v, ps) if len(v) else np.full(len(ps), np.nan)


def separation_fit(rows, key):
    """d^2 = s0^2 + a dist^2 + b dt^2, non-negative least squares on pair squared differences."""
    from scipy.optimize import nnls

    v = [(r[key], r["dist_km"], r["dt_min"], r["day"]) for r in rows if np.isfinite(r[key])]
    if len(v) < 20:
        return None
    d2 = np.array([x[0] ** 2 for x in v])
    A = np.array([[1.0, (x[1] / 500.0) ** 2, (x[2] / 30.0) ** 2] for x in v])
    coef, _ = nnls(A, d2)
    days = sorted({x[3] for x in v})
    idx_by_day = {d: np.array([i for i, x in enumerate(v) if x[3] == d]) for d in days}
    s0 = []
    for _ in range(NB):
        pick = RNG.integers(0, len(days), len(days))
        ii = np.concatenate([idx_by_day[days[i]] for i in pick])
        c, _ = nnls(A[ii], d2[ii])
        s0.append(np.sqrt(c[0]))
    lo, hi = np.percentile(s0, [16, 84])
    return {"s0": float(np.sqrt(coef[0])), "s0_ci": (float(lo), float(hi)),
            "a500": float(np.sqrt(coef[1])), "b30": float(np.sqrt(coef[2])), "n": len(v),
            "rms_all": float(np.sqrt(d2.mean()))}


def main(root, radar, out_dir):
    root, out_dir = Path(root), Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    f107, kp = load_indices(root)
    L = []
    allrows = {}
    for w in ("tight", "primary", "wide"):
        p = root / f"pairs_{radar}_{w}.pkl"
        pairs = pickle.loads(p.read_bytes())
        rows = rows_for(pairs, f107, kp, None)
        allrows[w] = rows
        with open(out_dir / f"pairs_{radar}_{w}.csv", "w", newline="") as fh:
            keys = [k for k in rows[0] if k != "ro_file"] if rows else []
            wr = csv.writer(fh)
            wr.writerow(keys)
            for r in rows:
                wr.writerow([r[k] for k in keys])
    L.append(f"# Results: {radar}, occultation against radar\n")
    L.append("## 1. Counts\n")
    L.append("| window | mission | pairs | occultation profiles | days |\n|---|---|---|---|---|")
    for w in ("tight", "primary", "wide"):
        for m in ("cosmic1", "cosmic2", "both"):
            sub = [r for r in allrows[w] if m == "both" or r["mission"] == m]
            L.append(f"| {w} | {m} | {len(sub)} | {len({r['ro_file'] for r in sub})} | {len({r['day'] for r in sub})} |")
    prim = allrows["primary"]
    L.append("\n## 2. Peak height and density (primary window)\n")
    L.append("| group | pairs | within 10 km | within 20 km | within 40 km | dh median, 16 to 84 % (km) | dh 5 to 95 % (km) | dN median, 16 to 84 % (%) |\n|---|---|---|---|---|---|---|---|")
    for name, sub in (("all", prim), ("COSMIC-1", [r for r in prim if r["mission"] == "cosmic1"]),
                      ("COSMIC-2", [r for r in prim if r["mission"] == "cosmic2"])):
        if not sub:
            continue
        cells = []
        for lim in (10, 20, 40):
            s, n = share(sub, "dh_km", lim)
            cells.append(fmt_ci(s, share_ci(sub, "dh_km", lim)))
        pdh = percentiles(sub, "dh_km")
        pdn = percentiles(sub, "dN_pct")
        L.append(f"| {name} | {len(sub)} | {cells[0]} | {cells[1]} | {cells[2]} | {pdh[2]:+.0f}, {pdh[1]:+.0f} to {pdh[3]:+.0f} | {pdh[0]:+.0f} to {pdh[4]:+.0f} | {pdn[2]:+.0f}, {pdn[1]:+.0f} to {pdn[3]:+.0f} |")
    L.append("\nBy window, all pairs:\n")
    L.append("| window | pairs | within 20 km | RMS dh (km) | median abs dh (km) | RMS dN (%) | median RMS ln topside |\n|---|---|---|---|---|---|---|")
    for w in ("tight", "primary", "wide"):
        sub = allrows[w]
        if not sub:
            continue
        dh = np.array([r["dh_km"] for r in sub if np.isfinite(r["dh_km"])])
        dn = np.array([r["dN_pct"] for r in sub if np.isfinite(r["dN_pct"])])
        s20, _ = share(sub, "dh_km", 20)
        L.append(f"| {w} | {len(sub)} | {100*s20:.0f} % {fmt_ci(s20, share_ci(sub, 'dh_km', 20)).split(' ', 2)[2]} | {np.sqrt(np.mean(dh**2)):.0f} | {np.median(np.abs(dh)):.0f} | {np.sqrt(np.mean(dn**2)):.0f} | {np.nanmedian([r['rms_ln'] for r in sub]):.2f} |")
    L.append("\n## 3. Topside error by peak class (primary window)\n")
    good = [r for r in prim if r["good_peak"] is True]
    bad = [r for r in prim if r["good_peak"] is False]
    L.append("| class | pairs | topside RMS ln error under 20 % | error at 450 km within 20 % | median error at 350 / 450 / 600 km (%) | median RMS ln | median scale-height error (km) |\n|---|---|---|---|---|---|---|")
    for name, sub in (("all pairs", prim), ("good peak (|dh| <= 20 km and |dN| <= 20 %)", good), ("bad peak", bad)):
        if not sub:
            L.append(f"| {name} | 0 | | | | | |")
            continue
        s, n = topside_ok(sub, "ln")
        s2, n2 = topside_ok(sub, "450")
        ci = topside_ok_ci(sub, "ln")
        ci2 = topside_ok_ci(sub, "450")
        med = [np.nanmedian([r[f"top{h}_pct"] for r in sub]) for h in (350, 450, 600)]
        L.append(f"| {name} | {len(sub)} (n={n}) | {fmt_ci(s, ci)} | {fmt_ci(s2, ci2)} | {med[0]:+.0f} / {med[1]:+.0f} / {med[2]:+.0f} | {np.nanmedian([r['rms_ln'] for r in sub]):.2f} | {np.nanmedian([r['dH_km'] for r in sub]):+.0f} |")
    L.append("\n## 4. Strata (primary window; shown only with at least 30 pairs on at least 10 days)\n")
    L.append("| stratum | pairs | days | within 20 km | good peak | topside under 20 % | median dh (km) |\n|---|---|---|---|---|---|---|")

    def add(name, sub):
        if not sub:
            return
        if not ok_stratum(sub):
            L.append(f"| {name} | {len(sub)} | {len({r['day'] for r in sub})} | too few | | | |")
            return
        s, _ = share(sub, "dh_km", 20)
        gp = np.mean([r["good_peak"] is True for r in sub])
        t, _ = topside_ok(sub, "ln")
        L.append(f"| {name} | {len(sub)} | {len({r['day'] for r in sub})} | {100*s:.0f} % | {100*gp:.0f} % | {100*t:.0f} % | {np.nanmedian([r['dh_km'] for r in sub]):+.0f} |")

    for m in ("cosmic1", "cosmic2"):
        add(f"mission {m}", [r for r in prim if r["mission"] == m])
    for nm, a, b in (("dawn 05 to 08", 5, 8), ("day 08 to 16", 8, 16), ("dusk 16 to 20", 16, 20)):
        add(f"local time {nm}", [r for r in prim if a <= r["lt_h"] < b])
    add("local time night 20 to 05", [r for r in prim if r["lt_h"] >= 20 or r["lt_h"] < 5])
    fv = np.array([r["f107"] for r in prim if np.isfinite(r["f107"])])
    if len(fv) >= 30:
        t1, t2 = np.percentile(fv, [33.3, 66.7])
        add(f"F10.7 low (< {t1:.0f} sfu)", [r for r in prim if r["f107"] < t1])
        add(f"F10.7 middle ({t1:.0f} to {t2:.0f} sfu)", [r for r in prim if t1 <= r["f107"] < t2])
        add(f"F10.7 high (>= {t2:.0f} sfu)", [r for r in prim if r["f107"] >= t2])
    for a0 in range(-180, 180, 30):
        add(f"azimuth {a0} to {a0+30} deg", [r for r in prim if a0 <= r["az"] < a0 + 30])
    add("storm (Kp >= 5 in the hour)", [r for r in prim if r["kp"] >= 5])
    L.append("\n## 5. Radar error and separation\n")
    re = [r["rad_err_pct"] for r in prim if np.isfinite(r["rad_err_pct"])]
    L.append(f"Quoted radar density error at the peak (primary window): median {np.median(re):.1f} %, 16 to 84 % {np.percentile(re,16):.1f} to {np.percentile(re,84):.1f} %.\n" if re else "No quoted radar error at the peak.\n")
    for key, unit in (("dh_km", "km"), ("dN_pct", "%"), ("rms_ln", "ln")):
        f = separation_fit(allrows["wide"], key)
        if f:
            L.append(f"- {key}: RMS over the wide window {f['rms_all']:.2f} {unit} (n={f['n']}); fitted s0 = {f['s0']:.2f} {unit} (16 to 84 %: {f['s0_ci'][0]:.2f} to {f['s0_ci'][1]:.2f}); distance term at 500 km {f['a500']:.2f} {unit}; time term at 30 min {f['b30']:.2f} {unit}.")
    (out_dir / f"summary_{radar}.md").write_text("\n".join(L) + "\n", encoding="utf8")
    print("\n".join(L))


if __name__ == "__main__":
    main(*sys.argv[1:4])
