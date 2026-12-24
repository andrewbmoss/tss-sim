"""Layer: scripts
WP: WP6
Claims: C2
Status: exploratory

Which O profile does TOPIST's X trace support: TOPIST's, ours with the field, or ours without?

Exploratory, not strict, not citable.  For each ISIS-2 ionogram of the radar-coincidence set that passes ``wp6_scaled_f2.selectable``, three profiles
are built from the same scaled O trace: (A) TOPIST's own profile, (B) the magnetoionic lamination of the O trace (the layered retrieval), and (C) the
field-free lamination of the O trace.  The virtual range of each scaled X sample is predicted from each profile through the X forward model of
:mod:`tss.l4_retrieval.whole_fit` (TOPIST's gyrofrequency and field angle), on the X samples whose reflection level lies inside the measured part of
profile B (the samples the cross-mode test compares).  The profile with the smallest X residual is the one the X trace supports.  The O residual of the
profiles A and B under the magnetoionic O forward model is kept too.

``python scripts/ox_profiles.py --storage C:/Users/Andrew/mcp_code_executor/storage --out results/ox_profiles``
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


def one(job: tuple[str, str]) -> dict[str, Any]:
    storage, name = job
    warnings.filterwarnings("ignore")
    from tss.constants import density_from_plasma_frequency as dn
    from tss.data import spdf_topist as tp
    from tss.l4_retrieval import lamination as lam
    from tss.l4_retrieval.cross_mode import _profile_ne_of_h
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
        ion = w.build_ionogram(rec)
        plat = w.platform_for(rec)
        h_sat = plat.alt_m
        o_only = type(ion)(freq_hz=ion.freq_hz, virtual_range_m=np.asarray(ion.virtual_range_m)[:, :1], snr_db=np.full((ion.freq_hz.size, 1), np.nan),
                           modes=("O",), flags=ion.flags)
        prof_b = lam.LaminationRetrieval(field=fld, magnetoionic=True).invert(o_only, plat)
        prof_c = lam.LaminationRetrieval(field=fld, magnetoionic=False).invert(o_only, plat)
        fgrid = np.linspace(rec.f_n_mhz * 1.0005, rec.fm_mhz * 0.9999, 800)
        h = rec.profile_height_km(fgrid) * 1e3
        o = np.argsort(h)
        hs, ns = h[o], np.asarray(dn(fgrid * 1e6))[o]

        def ne_a(hh):
            return np.interp(hh, hs, ns, left=ns[0], right=ns[-1])

        built_b = _profile_ne_of_h(prof_b, h_sat)
        built_c = _profile_ne_of_h(prof_c, h_sat)
        if built_b is None or built_c is None:
            out["error"] = "profile too short"
            return out
        ne_b, hlow_b, nfirst_b = built_b
        ne_c, hlow_c, _ = built_c
        fx, rx = rec.x_trace_mhz_km
        fx = fx * 1e6
        fh = np.asarray(fld(np.full(fx.shape, hlow_b))[0], float).reshape(fx.shape)
        level = dn(np.sqrt(np.maximum(fx * (fx - fh), 0.0)))
        use = (level < 0.98 * float(ne_b(np.array([hlow_b]))[0])) & (level > nfirst_b)
        out["n_x_used"] = int(use.sum())
        if use.sum() < 8:
            out["error"] = "too few X samples inside the measured levels"
            return out
        for lab, ne_f, hl in (("A", ne_a, float(hs[0])), ("B", ne_b, hlow_b), ("C", ne_c, hlow_c)):
            pred = forward_range_profile_m(fx[use], "X", ne_f, hl, h_sat, fld) / 1e3
            res = rx[use] - pred
            fin = np.isfinite(res)
            out[f"X_{lab}_n"] = int(fin.sum())
            out[f"X_{lab}_med_abs_km"] = float(np.median(np.abs(res[fin]))) if fin.any() else float("nan")
            out[f"X_{lab}_med_km"] = float(np.median(res[fin])) if fin.any() else float("nan")
        # D, E: a smooth fit to the O trace alone, with the field (D) and with none (E)
        from tss.l4_retrieval.whole_fit import fit_whole_ionogram

        def fld0(alt_m):
            fh_, th_ = fld(alt_m)
            return np.zeros_like(np.asarray(fh_, float)), th_

        for lab, fl in (("D", fld), ("E", fld0)):
            fit = fit_whole_ionogram(ion, plat, fl, modes=("O",))
            if fit.status != "fitted":
                out[f"X_{lab}_med_abs_km"] = float("nan")
                continue
            pred = forward_range_profile_m(fx[use], "X", fit.density, fit.hmf2_m, h_sat, fld) / 1e3
            res = rx[use] - pred
            fin = np.isfinite(res)
            out[f"X_{lab}_med_abs_km"] = float(np.median(np.abs(res[fin]))) if fin.any() else float("nan")
            out[f"X_{lab}_med_km"] = float(np.median(res[fin])) if fin.any() else float("nan")
        fo, ro = rec.o_trace_mhz_km
        for lab, ne_f, hl in (("A", ne_a, float(hs[0])), ("B", ne_b, hlow_b)):
            pred = forward_range_profile_m(fo * 1e6, "O", ne_f, hl, h_sat, fld) / 1e3
            res = ro - pred
            fin = np.isfinite(res)
            out[f"O_{lab}_med_abs_km"] = float(np.median(np.abs(res[fin]))) if fin.any() else float("nan")
            out[f"O_{lab}_med_km"] = float(np.median(res[fin])) if fin.any() else float("nan")
        # heights of profiles A, B, C at the first and the lowest measured level
        for lab, ne_f in (("A", ne_a), ("B", ne_b), ("C", ne_c)):
            hh = np.linspace(hlow_b, h_sat, 4000)
            nn = ne_f(hh)
            out[f"h_at_mid_{lab}_km"] = float(np.interp(0.5 * (nfirst_b + float(ne_b(np.array([hlow_b]))[0])), nn[::-1], hh[::-1]) / 1e3)
    except Exception as exc:
        out["error"] = f"{type(exc).__name__}: {str(exc)[:120]}"
    return out


def pct(v: Any) -> str:
    a = np.array([x for x in v if x is not None and np.isfinite(x)], float)
    return "n/a" if a.size == 0 else " / ".join(f"{np.percentile(a, p):7.1f}" for p in (10, 50, 90)) + f"  (n {a.size})"


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--storage", required=True, type=Path)
    ap.add_argument("--out", required=True, type=Path)
    ap.add_argument("--workers", type=int, default=3)
    a = ap.parse_args()
    names = sorted({h["topist"] for h in json.load(open(a.storage / "topist_isr_index.json"))})
    with Pool(a.workers) as pool:
        res = pool.map(one, [(str(a.storage), n) for n in names], chunksize=1)
    a.out.mkdir(parents=True, exist_ok=True)
    json.dump(res, open(a.out / "ox_profiles.json", "w"), default=str)
    g = [r for r in res if not r["error"]]
    L = [f"{len(g)} ionograms of {len(res)}; X residual (observed - predicted, km) on the X samples inside the measured levels of profile B, 10th / 50th / 90th percentile over ionograms",
         "  A TOPIST profile, B our magnetoionic lamination of the O trace, C our field-free lamination of the O trace"]
    L.append("  D smooth fit to the O trace alone (our form, with the field), E the same with no field in the fit (X predicted with the field in both)")
    for lab in "ABCDE":
        L.append(f"  X profile {lab}: median |residual| {pct([r.get(f'X_{lab}_med_abs_km') for r in g])}   median signed {pct([r.get(f'X_{lab}_med_km') for r in g])}")
    gg = [r for r in g if all(np.isfinite(r.get(f"X_{k}_med_abs_km", np.nan)) for k in "ABCDE")]
    best = [min("ABCDE", key=lambda k: r[f"X_{k}_med_abs_km"]) for r in gg]
    L.append(f"  best profile for the X trace, by ionogram (n {len(gg)}): " + ", ".join(f"{k} {best.count(k)}" for k in "ABCDE"))
    for lab in "AB":
        L.append(f"  O residual, profile {lab}, magnetoionic O forward model: median |residual| {pct([r.get(f'O_{lab}_med_abs_km') for r in g])}   median signed {pct([r.get(f'O_{lab}_med_km') for r in g])}")
    for x, y in (("B", "A"), ("C", "A"), ("C", "B")):
        L.append(f"  height at the middle measured level, {x} minus {y}, km: {pct([r[f'h_at_mid_{x}_km'] - r[f'h_at_mid_{y}_km'] for r in g])}")
    (a.out / "ox_profiles.txt").write_text("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    sys.exit(main())
