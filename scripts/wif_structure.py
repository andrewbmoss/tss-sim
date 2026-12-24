"""Layer: scripts
WP: WP6
Claims: C2
Status: exploratory
Requirements: SCI-01

Does the whole-ionogram checker flag a correct layered result when the structure is real?

Exploratory, not strict, not citable.  The scenes are those of ``wif_scenes.py`` (ISIS-1 measured topside profiles with a Chapman cap, so
the peak is known) with, between the peak and the spacecraft, one of the cases below.  Traces are made from the scene by the forward model of
:mod:`tss.l4_retrieval.whole_fit` (O to 0.95 of foF2, X to 0.94 of foF2 in plasma frequency, 5 km of range noise), so the physics is not tested,
only what the checker does with a given trace.  The layered result is the production chain on the O trace alone (lamination from the true
spacecraft density, then ``complete_to_peak``), so it recovers real structure in the O trace and is wrong only where the trace is.

Cases (``--cases``):

``smooth``       the scene as it is (control).
``ledge_small``  ln n_e raised by 0.2 (reduced where needed so that n_e stays monotonic; ``amp_used`` records it) in a Gaussian of height sigma 0.25 H (H the local scale height) centred where n_e = 0.25 NmF2 (plasma frequency 0.5 foF2).
``ledge_large``  the same with 0.4 and 0.4 H.
``depl_small``, ``depl_large``  the same with the sign reversed (a depletion that keeps n_e monotonic, so every height still has one echo).
``tilt``         every range (O and X) scaled by 1/cos(15 deg), as for a tilted layer seen from the satellite (horizontal gradients).
``oblique``      the O trace between 0.55 and 0.70 of foF2 replaced by 1.15 times its range, a stray oblique echo that the tracker followed.
``oxswap``       the O trace between 0.55 and 0.70 of foF2 replaced by the X range at the same frequency, the tracker on the wrong mode.

The first five are real structure (the layered result is right).  ``oblique`` and ``oxswap`` are tracker faults (the layered result is wrong).
``tilt`` is neither: both methods are biased, a horizontally layered ionosphere being assumed.  The question is the verdict of
:func:`~tss.l4_retrieval.whole_fit.compare_with_layered` on each, and whether a cross-mode check separates the two.  That check,
``x_resid_km`` (median) and ``x_resid_p90_km`` (90th percentile) are the absolute difference between the X trace and the X trace the layered profile predicts.  A correct layered profile
predicts the X trace (the structure is in both), a wrong O trace does not.

foF2 prior: ``--fo-prior`` is the fractional error of the prior on the scene's foF2 (default +0.03, the tracker cusp read a little high, as in
``wif_scenes.py``); ``whole_free`` runs with no prior, which is what flight has when the tracker finds no cusp.  The prior is the scene's own
foF2 with an error, so ``whole`` is optimistic.

Set ``TSS_ISIS_NE`` to ``Dissertation/ISISValidation/isis1_ne.asc``.

``python scripts/wif_structure.py --out results/wif_structure --n 12``
"""

from __future__ import annotations

import argparse
import json
import math
import sys
import warnings
from multiprocessing import Pool
from pathlib import Path
from typing import Any

import numpy as np

SIGMA_M = 5.0e3
X_REACH = 0.94
O_REACH = 0.95
SEG = (0.55, 0.70)
CENTRE = 0.25  # structure centred where n_e = 0.25 NmF2, f_N = 0.5 foF2 (inside the median reach of the O trace; nearer the peak the gradient changes too fast to keep n_e monotonic)
CASES = ("smooth", "ledge_small", "depl_small", "ledge_large", "depl_large", "tilt", "oblique", "oxswap")
REAL = ("ledge_small", "depl_small", "ledge_large", "depl_large")
FAULT = ("oblique", "oxswap")
STRUCT = {"ledge_small": (0.2, 0.25), "depl_small": (-0.2, 0.25), "ledge_large": (0.4, 0.4), "depl_large": (-0.4, 0.4)}


def dipole_field(lat_deg: float):
    re_km, b0 = 6371.0, 3.12e-5
    lam = math.radians(min(abs(lat_deg), 80.0))
    theta = math.pi / 2 - abs(math.atan(2 * math.tan(lam)))

    def fld(alt_m: Any):
        alt = np.asarray(alt_m, float) / 1e3
        b = b0 * (re_km / (re_km + alt)) ** 3 * math.sqrt(1 + 3 * math.sin(lam) ** 2)
        return 1.6021766e-19 * b / (2 * math.pi * 9.1093837e-31), np.full(alt.shape, theta)

    return fld


def add_structure(hh: np.ndarray, ne: np.ndarray, hm: float, nm: float, amp: float, sig_h: float) -> tuple[np.ndarray, float]:
    """ln n_e plus a Gaussian bump centred where n_e = 0.25 NmF2 (plasma frequency 0.5 foF2), height sigma ``sig_h`` scale heights.

    The amplitude is reduced by steps of 15 per cent until n_e still falls with height everywhere above the peak, so that every height has one
    echo.  Returns the profile and the amplitude used (the full ``amp`` when no reduction was needed).
    """
    up = hh >= hm
    ln = np.log(np.maximum(ne, 1e3))
    k = int(np.argmin(np.where(up, np.abs(ne - CENTRE * nm), np.inf)))
    h0 = hh[k]
    dl = np.gradient(ln, hh)
    scale_h = -1.0 / min(dl[k], -1e-9)
    shape = np.where(up, np.exp(-0.5 * ((hh - h0) / (sig_h * scale_h)) ** 2), 0.0)
    for _ in range(40):
        ne2 = np.exp(ln + amp * shape)
        if np.all(np.diff(ne2[up]) <= 0.0):
            return ne2, amp
        amp *= 0.85
    return ne, 0.0


def one(job: tuple[int, int, str, float]) -> dict[str, Any]:
    n_scenes, idx, case, fo_err = job
    warnings.filterwarnings("ignore")
    from tss.constants import plasma_frequency
    from tss.interfaces import Ionogram, PlatformState
    from tss.l4_retrieval import MagnetoionicLaminationRetrieval, complete_to_peak
    from tss.l4_retrieval import whole_fit as wf
    from tss.l4_retrieval.cross_mode import cross_mode_check
    from tss.studies import wp4_dispersion as wd

    p = wd.isis_scenes(n_scenes, seed=3)[idx]
    sc = wd.MeasuredTopside(p)
    fld = dipole_field(float(p.lat_deg))
    h_sat = float(p.sat_alt_km) * 1e3
    ep = "2000-01-01T00:00:00Z"
    hh = np.linspace(sc.cap.hmf2_m, h_sat + 50e3, 6000)
    ne = np.asarray(sc.state_at(0.0, 0.0, ep, hh).ne, float)
    nm, hm = float(sc.cap.nmf2), float(sc.cap.hmf2_m)
    fo = float(plasma_frequency(nm))
    out: dict[str, Any] = {"scene": idx, "case": case, "hm_true_km": hm / 1e3, "nm_true": nm, "sat_km": h_sat / 1e3, "lat_deg": float(p.lat_deg)}
    if case in STRUCT:
        ne, used = add_structure(hh, ne, hm, nm, *STRUCT[case])
        out["amp_used"] = used
        out["amp_asked"] = STRUCT[case][0]
        if used == 0.0:
            out["skipped"] = "no monotonic structure found"
            return out

    def ne_of_h(a: Any) -> Any:
        return np.interp(a, hh, ne, left=nm, right=ne[-1])

    f0 = float(plasma_frequency(float(ne_of_h(h_sat))))
    f = np.arange(max(f0 * 1.01, 0.3e6), fo * 1.2, 0.01 * fo)
    ro = wf.forward_range_profile_m(f, "O", ne_of_h, hm, h_sat, fld)
    rx = wf.forward_range_profile_m(f, "X", ne_of_h, hm, h_sat, fld)
    rng = np.random.default_rng(idx * 13 + CASES.index(case))
    fh_m = float(np.asarray(fld(np.array([hm]))[0]).ravel()[0])
    fx_cut = 0.5 * (fh_m + math.sqrt(fh_m**2 + 4 * (X_REACH * fo) ** 2))
    if case == "tilt":
        ro, rx = ro / math.cos(math.radians(15.0)), rx / math.cos(math.radians(15.0))
    ro_t = np.where(f <= O_REACH * fo, ro, np.nan)
    seg = (f >= SEG[0] * fo) & (f <= SEG[1] * fo)
    if case == "oblique":
        ro_t = np.where(seg, ro_t * 1.15, ro_t)
    elif case == "oxswap":
        ro_t = np.where(seg & np.isfinite(rx), rx, ro_t)
    vr = np.stack([ro_t + rng.normal(0, SIGMA_M, f.size), np.where(f <= fx_cut, rx, np.nan) + rng.normal(0, SIGMA_M, f.size)], axis=1)
    flags = {"range_sigma_m": np.full(f.size, SIGMA_M),
             "tracker": {"priors": {"f_n_hz": f0}, "cusp": {"fo_hz": fo * (1 + fo_err), "a_m": 0.0, "b_m": 0.0, "rms_m": 0.0, "n": 0, "n_dropped": 0}}}
    ion = Ionogram(freq_hz=f, virtual_range_m=vr, snr_db=np.full(vr.shape, np.nan), modes=("O", "X"), flags=flags)
    ion_o = Ionogram(freq_hz=f, virtual_range_m=vr[:, :1], snr_db=np.full((f.size, 1), np.nan), modes=("O",), flags=flags)
    plat = PlatformState(alt_m=h_sat, lat_deg=float(p.lat_deg), lon_deg=float(p.lon_deg), epoch=ep)
    prof = est = None
    try:
        prof = MagnetoionicLaminationRetrieval(field=fld).invert(ion_o, plat)
        done, est = complete_to_peak(prof, ion_o)
        out.update(layered_hm_km=est.hmf2_m / 1e3, layered_nm=est.nmf2)
        alt = np.asarray(prof.alt_m, float)
        nel = np.asarray(prof.ne, float)
        ok = np.isfinite(alt) & np.isfinite(nel) & (nel > 0) & (nel < nm)
        htrue = np.interp(nel[ok], ne[::-1], hh[::-1])
        out["levels_n"] = int(ok.sum())
        out["levels_err_km"] = float(np.median(np.abs(alt[ok] - htrue)) / 1e3) if ok.any() else float("nan")
        # the X trace the layered profile predicts
        ad = np.asarray(done.alt_m, float)
        nd = np.asarray(done.ne, float)
        fin = np.isfinite(ad) & np.isfinite(nd) & (nd > 0)
        o = np.argsort(ad[fin])
        a_s, n_s = ad[fin][o], nd[fin][o]
        if a_s.size > 3 and math.isfinite(est.hmf2_m):
            n_mono = np.minimum.accumulate(n_s)
            xp = wf.forward_range_profile_m(f, "X", lambda a: np.interp(a, a_s, n_mono), max(est.hmf2_m, a_s[0]), min(h_sat, a_s[-1]), fld)
            m = np.isfinite(xp) & np.isfinite(vr[:, 1])
            dx = np.abs(xp[m] - vr[m, 1]) / 1e3
            cm = cross_mode_check(ion, prof, plat, fld)
            out.update(cm_verdict=cm.verdict, cm_reason=cm.reason, cm_n=cm.n_compared, cm_median_km=cm.median_abs_km, cm_p90_km=cm.p90_abs_km,
                       cm_bands=len(cm.bands))
            out["x_resid_km"] = float(np.median(dx)) if m.sum() >= 5 else float("nan")
            out["x_resid_p90_km"] = float(np.percentile(dx, 90)) if m.sum() >= 5 else float("nan")
            out["x_resid_n"] = int(m.sum())
    except (ValueError, FloatingPointError, np.linalg.LinAlgError, IndexError) as exc:
        out["layered_error"] = repr(exc)[:120]
    for lab, kw in (("whole", {}), ("whole_free", {"fo_prior": False})):
        try:
            r = wf.fit_whole_ionogram(ion, plat, fld, **kw)
            out.update({f"{lab}_hm_km": r.hmf2_m / 1e3, f"{lab}_nm": r.nmf2, f"{lab}_sigma_km": r.hmf2_sigma_m / 1e3,
                        f"{lab}_chi2": r.flags.get("chi2_per_dof"), f"{lab}_ambiguous": r.flags.get("ambiguous")})
            if prof is not None and est is not None:
                cmp = wf.compare_with_layered(r, prof, est)
                out.update({f"{lab}_verdict": cmp["verdict"], f"{lab}_n_flagged": cmp.get("n_flagged"), f"{lab}_n_levels": cmp.get("n_levels"),
                            f"{lab}_max_dh_km": cmp.get("max_abs_dh_km"), f"{lab}_median_dh_km": cmp.get("median_dh_km")})
        except (ValueError, FloatingPointError, np.linalg.LinAlgError) as exc:
            out[f"{lab}_error"] = repr(exc)[:120]
    return out


def _med(v: list[float]) -> float:
    a = np.array([x for x in v if x is not None and np.isfinite(x)], float)
    return float(np.median(a)) if a.size else float("nan")


def report(res: list[dict[str, Any]]) -> list[str]:
    lines: list[str] = []
    nsk = sum(1 for r in res if "skipped" in r)
    if nsk:
        lines.append(f"{nsk} runs skipped (no monotonic structure found)")
    res = [r for r in res if "skipped" not in r]
    for lab in ("whole", "whole_free"):
        lines.append(f"Checker run '{lab}' ({'foF2 prior from the scene, +3 % error' if lab == 'whole' else 'no foF2 prior'})")
        lines.append(f"  {'case':12s} {'n':>3s} {'layered levels km':>18s} {'layered hmF2 km':>16s} {'whole hmF2 km':>14s} {'chi2':>6s} "
                     f"{'X resid km':>10s}  verdicts (agree/differ/fit_poor/no_fit)  flagged levels")
        for c in CASES:
            rr = [r for r in res if r["case"] == c]
            if not rr:
                continue
            ver = [r.get(f"{lab}_verdict", "no_fit") for r in rr]
            cnt = "/".join(str(ver.count(v)) for v in ("agree", "differ", "fit_poor", "no_fit"))
            fl = [r.get(f"{lab}_n_flagged") / r[f"{lab}_n_levels"] for r in rr if r.get(f"{lab}_n_levels")]
            lines.append(
                f"  {c:12s} {len(rr):3d} {_med([r.get('levels_err_km') for r in rr]):18.1f} "
                f"{_med([abs(r['layered_hm_km'] - r['hm_true_km']) for r in rr if 'layered_hm_km' in r]):16.1f} "
                f"{_med([abs(r[f'{lab}_hm_km'] - r['hm_true_km']) for r in rr if f'{lab}_hm_km' in r]):14.1f} "
                f"{_med([r.get(f'{lab}_chi2') for r in rr]):6.2f} {_med([r.get('x_resid_km') for r in rr]):10.1f}  {cnt:>12s}"
                f"   {np.mean(fl) * 100 if fl else float('nan'):4.0f} %")
    lines.append("Cross-mode test (tss.l4_retrieval.cross_mode): the X trace the O-only layered profile predicts against the observed one.")
    lines.append(f"  {'case':12s} {'n':>3s} {'consistent':>10s} {'inconsistent':>12s} {'cannot_check':>12s}  median diff km  p90 diff km")
    for c in CASES:
        rr = [r for r in res if r["case"] == c and "cm_verdict" in r]
        if not rr:
            continue
        v = [r["cm_verdict"] for r in rr]
        lines.append(f"  {c:12s} {len(rr):3d} {v.count('consistent'):10d} {v.count('inconsistent'):12d} {v.count('cannot_check'):12d}  "
                     f"{_med([r['cm_median_km'] for r in rr]):14.1f}  {_med([r['cm_p90_km'] for r in rr]):11.1f}")
    lines.append("Signals per case (share of runs).  chi2: the checker's own fit is poor (chi2 per dof over 8).  X: the X trace is not predicted by the layered")
    lines.append("profile (90th percentile of the difference over 15 km).  Real structure should show chi2 but not X; a tracker fault should show X.")
    for lab in ("whole", "whole_free"):
        lines.append(f"  run '{lab}'")
        for c in CASES:
            rr = [r for r in res if r["case"] == c and f"{lab}_chi2" in r and r.get("x_resid_p90_km") is not None]
            if not rr:
                continue
            ch = np.array([(r[f"{lab}_chi2"] or 0.0) > 8.0 for r in rr])
            xx = np.array([np.isfinite(r["x_resid_p90_km"]) and r["x_resid_p90_km"] > 15.0 for r in rr])
            amp = _med([r.get("amp_used") for r in rr]) if c in STRUCT else float("nan")
            lines.append(f"    {c:12s} n {len(rr):3d}  chi2 {np.mean(ch) * 100:3.0f} %  X {np.mean(xx) * 100:3.0f} %  chi2 only {np.mean(ch & ~xx) * 100:3.0f} %  "
                         f"X only {np.mean(~ch & xx) * 100:3.0f} %  both {np.mean(ch & xx) * 100:3.0f} %  neither {np.mean(~ch & ~xx) * 100:3.0f} %"
                         + (f"   median amplitude used {amp:.2f}" if c in STRUCT else ""))
    return lines


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--out", required=True, type=Path)
    ap.add_argument("--n", type=int, default=12, help="scenes")
    ap.add_argument("--cases", nargs="+", default=list(CASES))
    ap.add_argument("--fo-prior", type=float, default=0.03)
    ap.add_argument("--workers", type=int, default=4)
    a = ap.parse_args()
    jobs = [(a.n, i, c, a.fo_prior) for i in range(a.n) for c in a.cases]
    with Pool(a.workers) as pool:
        res = pool.map(one, jobs, chunksize=1)
    a.out.mkdir(parents=True, exist_ok=True)
    json.dump(res, open(a.out / "wif_structure.json", "w"), indent=1)
    txt = report(res)
    (a.out / "wif_structure.txt").write_text("\n".join(txt) + "\n")
    print("\n".join(txt))


if __name__ == "__main__":
    sys.exit(main())
