"""Study 2 of the Jackson lamina law: the TOPIST-scaled ISIS-2 ionograms that coincide with ISR runs.  Exploratory, not citable.

    python scripts/lamina_law_isr_study.py --topist <dir of TOPIST files> --isr <dir of ISR txt> --index <topist_isr_index.json> \\
        --isr-index <isr_data_index.json> [--isr-index <isr_data_index2.json>] --names <csv with a "name" column> --out results/...

For each ionogram (TOPIST file) the study of :mod:`tss.studies.wp6_scaled_f2`, stage A ``as_scaled`` (TOPIST's own O trace, TOPIST's foF2
as the cusp, uncertainty off), is run with the default lamina law and with ``jackson``.  Reference 1 is TOPIST's own profile and
foF2/hmF2 (a fit, not a truth).  Reference 2 is the incoherent-scatter radar profile of the same experiment nearest in time to the
ionogram: the radar's peak (hmF2 and NmF2 at its highest density) and, for the profile level, the radar's height at each of our
retrieved densities over the radar's topside (above its peak).  Statistic per ionogram and per pass; paired change = jackson less
default in absolute error; bootstrap over passes (2000 draws, seed 1).
"""

from __future__ import annotations

import argparse
import csv
import json
import math
import sys
from datetime import datetime
from pathlib import Path
from typing import Any

import numpy as np

MAX_DT_S = 900.0


def read_isr(path: Path) -> dict[str, dict[str, np.ndarray]]:
    """Profiles of one ISR file by time stamp: height (km) and Ne (m^-3), finite points only, sorted by height."""
    out: dict[str, list[tuple[float, float]]] = {}
    with open(path, encoding="utf-8") as fh:
        for ln in fh:
            p = ln.split()
            if len(p) < 10 or p[9] == "nan":
                continue
            t = f"{int(p[0]):04d}-{int(p[1]):02d}-{int(p[2]):02d}T{int(p[3]):02d}:{int(p[4]):02d}:{int(p[5]):02d}"
            out.setdefault(t, []).append((float(p[6]), float(p[9])))
    res = {}
    for t, v in out.items():
        a = np.array(sorted(set(v)))
        res[t] = {"h_km": a[:, 0], "ne": a[:, 1]}
    return res


def radar_profile(t_ion: datetime, files: list[Path]) -> dict[str, Any] | None:
    """The radar profile nearest in time with a peak that has points on both sides, across the experiment's files."""
    best: tuple[float, dict[str, Any]] | None = None
    for f in files:
        for ts, pr in read_isr(f).items():
            h, ne = pr["h_km"], pr["ne"]
            if h.size < 6:
                continue
            k = int(np.argmax(ne))
            if k < 2 or k > h.size - 3:                      # the peak must have two points on each side
                continue
            dt = abs((datetime.strptime(ts, "%Y-%m-%dT%H:%M:%S") - t_ion).total_seconds())
            if dt <= MAX_DT_S and (best is None or dt < best[0]):
                best = (dt, {"file": f.name, "time": ts, "dt_s": dt, "h_km": h, "ne": ne, "hmf2_km": float(h[k]), "nmf2": float(ne[k]),
                             "n_points": int(h.size)})
    return None if best is None else best[1]


def radar_height_at(profile: dict[str, Any], ne_query: np.ndarray) -> np.ndarray:
    """The radar's height (km) at each density over its topside (above its peak); NaN outside the densities it covers."""
    h, ne = profile["h_km"], profile["ne"]
    k = int(np.argmax(ne))
    ht, nt = h[k:], ne[k:]
    ln = np.minimum.accumulate(np.log(nt))                      # a topside that does not rise
    x = -ln
    keep = np.concatenate(([True], np.diff(x) > 0.0))
    ht, x = ht[keep], x[keep]
    q = -np.log(np.maximum(ne_query, 1.0))
    out = np.interp(q, x, ht)
    out[(q < x[0]) | (q > x[-1])] = np.nan
    return out


def run_one(path: Path, law: str, fo_prior: bool = True, peak_kw: dict[str, Any] | None = None) -> dict[str, Any]:
    from tss.constants import density_from_plasma_frequency, plasma_frequency
    from tss.data import spdf_topist as tp
    from tss.l4_retrieval import MagnetoionicLaminationRetrieval, complete_to_peak
    from tss.studies.wp6_scaled_f2 import build_ionogram, platform_for

    rec = tp.read_topist(path)
    ion = build_ionogram(rec, fo_prior=fo_prior)
    plat = platform_for(rec)
    prof = MagnetoionicLaminationRetrieval(field=rec.dipole_field, lamina_law=law).invert(ion, plat)
    _, est = complete_to_peak(prof, ion, **(peak_kw or {}))
    f_t, h_t = rec.true_height_mhz_km
    fn = np.asarray(plasma_frequency(np.asarray(prof.ne, float))) / 1e6
    alt = np.asarray(prof.alt_m, float) / 1e3
    inside = (fn >= f_t[0]) & (fn <= f_t[-1]) & np.isfinite(alt)
    dh_topist = alt[inside] - np.interp(fn[inside], f_t, h_t)
    return {"rec": rec, "prof": prof, "est": est, "alt_km": alt, "ne": np.asarray(prof.ne, float), "dh_topist": dh_topist,
            "hm": est.hmf2_m / 1e3 if math.isfinite(est.hmf2_m) else float("nan"), "nm": est.nmf2,
            "nm_topist": float(density_from_plasma_frequency(rec.fof2_mhz * 1e6)), "hm_topist": float(rec.hmf2_km)}


def bootstrap_median(vals: list[float], groups: list[str]) -> tuple[float, float, float]:
    v, g = np.asarray(vals, float), np.asarray(groups)
    ok = np.isfinite(v)
    v, g = v[ok], g[ok]
    if not v.size:
        return float("nan"), float("nan"), float("nan")
    ids = np.unique(g)
    parts = [v[g == i] for i in ids]
    rng = np.random.default_rng(1)
    meds = np.array([np.median(np.concatenate([parts[j] for j in rng.integers(0, len(parts), len(parts))])) for _ in range(2000)])
    lo, hi = np.percentile(meds, [2.5, 97.5])
    return float(np.median(v)), float(lo), float(hi)


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--topist", type=Path, required=True)
    ap.add_argument("--isr", type=Path, required=True)
    ap.add_argument("--index", type=Path, required=True)
    ap.add_argument("--isr-index", type=Path, action="append", required=True)
    ap.add_argument("--names", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--variant", default="as_scaled", choices=["as_scaled", "free_fo"])
    a = ap.parse_args(argv)
    idx = {x["topist"].split("_")[0]: x for x in json.loads(a.index.read_text(encoding="utf-8"))}
    isr_idx = [y for p in a.isr_index for y in json.loads(p.read_text(encoding="utf-8"))]
    with open(a.names, encoding="utf-8") as fh:
        other = {}
        for r in csv.DictReader(fh):
            other[r["name"]] = r
    names = sorted(other)
    rows: list[dict[str, Any]] = []
    prof_rows: list[dict[str, Any]] = []
    for n in names:
        x = idx[n]
        tfile = next(a.topist.glob(f"{n}_*.asc"))
        t_ion = datetime.strptime(x["time_utc"][:19], "%Y-%m-%dT%H:%M:%S")
        files = sorted({a.isr / y["out"] for y in isr_idx if y["sat"] == "isis2" and y["exp"] == x["experiment_id"]
                        if (a.isr / y["out"]).exists()})
        rp = radar_profile(t_ion, files)
        pas = f"{x['time_utc'][:10]} {x['radar']}"
        res = {law: run_one(tfile, law, fo_prior=a.variant == "as_scaled") for law in ("linear_f", "jackson")}
        base = {"name": n, "pass": pas, "radar": x["radar"], "distance_km": float(x["distance_km"]), "t_ion": x["time_utc"][:19],
                "radar_file": rp["file"] if rp else "", "radar_dt_s": rp["dt_s"] if rp else float("nan"),
                "radar_hmf2_km": rp["hmf2_km"] if rp else float("nan"), "radar_nmf2": rp["nmf2"] if rp else float("nan"),
                "radar_n_points": rp["n_points"] if rp else 0,
                "radar_spacing_km": float(np.median(np.diff(rp["h_km"]))) if rp else float("nan"),
                "law_shift_median_km": float(np.median(res["jackson"]["alt_km"] - res["linear_f"]["alt_km"]))
                if res["jackson"]["alt_km"].shape == res["linear_f"]["alt_km"].shape else float("nan"),
                "other_thread_rhm_km": float(other[n]["rhm"]) if n in other and other[n].get("rhm") else float("nan"),
                "other_thread_rnm": float(other[n]["rnm"]) if n in other and other[n].get("rnm") else float("nan"),
                "hm_topist_km": res["linear_f"]["hm_topist"], "nm_topist": res["linear_f"]["nm_topist"]}
        for law, r in res.items():
            row = {**base, "law": law, "hm_km": r["hm"], "nm": r["nm"], "n_levels": int(r["alt_km"].size),
                   "dh_topist_median_km": float(np.median(r["dh_topist"])) if r["dh_topist"].size else float("nan"),
                   "dh_topist_abs_median_km": float(np.median(np.abs(r["dh_topist"]))) if r["dh_topist"].size else float("nan"),
                   "dh_topist_n": int(r["dh_topist"].size)}
            if rp:
                hr = radar_height_at(rp, r["ne"])
                d = r["alt_km"] - hr
                ok = np.isfinite(d)
                row.update(dh_radar_n=int(ok.sum()), dh_radar_median_km=float(np.median(d[ok])) if ok.any() else float("nan"),
                           dh_radar_abs_median_km=float(np.median(np.abs(d[ok]))) if ok.any() else float("nan"))
                for k, (alt, hd) in enumerate(zip(r["alt_km"], hr, strict=True)):
                    if math.isfinite(hd):
                        prof_rows.append({"name": n, "law": law, "pass": pas, "level": k, "alt_km": float(alt), "radar_h_km": float(hd)})
            rows.append(row)
    keys: list[str] = []
    for r in rows:
        keys += [k for k in r if k not in keys]
    a.out.parent.mkdir(parents=True, exist_ok=True)
    with open(a.out, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=keys)
        w.writeheader()
        w.writerows(rows)
    with open(a.out.with_name(a.out.stem + "_levels.csv"), "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=["name", "law", "pass", "level", "alt_km", "radar_h_km"])
        w.writeheader()
        w.writerows(prof_rows)
    print(f"wrote {a.out}: {len(rows)} rows, {len(names)} ionograms, radar profile found for {sum(1 for r in rows if r['radar_file'])}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
