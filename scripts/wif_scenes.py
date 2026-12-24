"""Layer: scripts
WP: WP6
Claims: C2
Status: exploratory
Requirements: SCI-01

The whole-ionogram fit against the layered retrieval on scenes whose peak is known.

Exploratory, not strict, not citable.  Each scene is one ISIS-1 measured topside profile completed below by the Chapman cap of
``wp4_dispersion.MeasuredTopside``, so the scene's peak (hmF2, NmF2) is its own and known exactly.  Traces are made from the scene by the
magnetoionic forward model of :mod:`tss.l4_retrieval.whole_fit` (O and X, 5 km of range noise), with the O trace stopping at a fraction
of foF2 (``--reach``) and the X trace stopping at 0.94 of foF2 in plasma frequency, as on the radar-coincident ISIS-2 ionograms.  foF2 enters as a prior
3 per cent above the scene's.  The field is a centred dipole at the profile's latitude (a stand-in: the aim is the form of the fit, not a
particular field).

Two things are stated plainly.  The traces come from the same forward model the fit uses, so the physics is not tested, only the profile form
and the fit.  And the scene's cap is a Chapman layer, which favours the Chapman form over the Chebyshev one.  The layered retrieval is the
production chain (``MagnetoionicLaminationRetrieval`` from the true spacecraft density, then ``complete_to_peak``) on the O trace alone.

Set ``TSS_ISIS_NE`` to the ISIS-1 profile file (``Dissertation/ISISValidation/isis1_ne.asc``).

``python scripts/wif_scenes.py --out results/wif_scenes --n 60``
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
FO_PRIOR_ERR = 0.03


def dipole_field(lat_deg: float):
    re_km, b0 = 6371.0, 3.12e-5
    lam = math.radians(min(abs(lat_deg), 80.0))
    theta = math.pi / 2 - abs(math.atan(2 * math.tan(lam)))

    def fld(alt_m: Any):
        alt = np.asarray(alt_m, float) / 1e3
        b = b0 * (re_km / (re_km + alt)) ** 3 * math.sqrt(1 + 3 * math.sin(lam) ** 2)
        return 1.6021766e-19 * b / (2 * math.pi * 9.1093837e-31), np.full(alt.shape, theta)

    return fld


def one(job: tuple[int, int, float]) -> dict[str, Any]:
    n_scenes, idx, reach_o = job
    warnings.filterwarnings("ignore")
    from tss.constants import plasma_frequency
    from tss.interfaces import Ionogram, PlatformState
    from tss.l4_retrieval import MagnetoionicLaminationRetrieval, complete_to_peak
    from tss.l4_retrieval import whole_fit as wf
    from tss.studies import wp4_dispersion as wd

    p = wd.isis_scenes(n_scenes, seed=3)[idx]
    sc = wd.MeasuredTopside(p)
    fld = dipole_field(float(p.lat_deg))
    h_sat = float(p.sat_alt_km) * 1e3
    ep = "2000-01-01T00:00:00Z"
    hh = np.linspace(sc.cap.hmf2_m, h_sat + 50e3, 4000)
    ne = np.asarray(sc.state_at(0.0, 0.0, ep, hh).ne, float)
    nm, hm = float(sc.cap.nmf2), float(sc.cap.hmf2_m)
    fo = float(plasma_frequency(nm))

    def ne_of_h(a: Any) -> Any:
        return np.interp(a, hh, ne, left=nm, right=ne[-1])

    f0 = float(plasma_frequency(float(ne_of_h(h_sat))))
    f = np.arange(max(f0 * 1.01, 0.3e6), fo * 1.2, 0.01 * fo)
    ro = wf.forward_range_profile_m(f, "O", ne_of_h, hm, h_sat, fld)
    rx = wf.forward_range_profile_m(f, "X", ne_of_h, hm, h_sat, fld)
    rng = np.random.default_rng(idx * 7 + int(reach_o * 100))
    fh_m = float(np.asarray(fld(np.array([hm]))[0]).ravel()[0])
    fx_cut = 0.5 * (fh_m + math.sqrt(fh_m**2 + 4 * (X_REACH * fo) ** 2))
    vr = np.stack([np.where(f <= reach_o * fo, ro, np.nan) + rng.normal(0, SIGMA_M, f.size),
                   np.where(f <= fx_cut, rx, np.nan) + rng.normal(0, SIGMA_M, f.size)], axis=1)
    flags = {"range_sigma_m": np.full(f.size, SIGMA_M),
             "tracker": {"priors": {"f_n_hz": f0}, "cusp": {"fo_hz": fo * (1 + FO_PRIOR_ERR), "a_m": 0.0, "b_m": 0.0, "rms_m": 0.0, "n": 0, "n_dropped": 0}}}
    ion = Ionogram(freq_hz=f, virtual_range_m=vr, snr_db=np.full(vr.shape, np.nan), modes=("O", "X"), flags=flags)
    plat = PlatformState(alt_m=h_sat, lat_deg=float(p.lat_deg), lon_deg=float(p.lon_deg), epoch=ep)
    out: dict[str, Any] = {"scene": idx, "reach_o": reach_o, "hm_true_km": hm / 1e3, "nm_true": nm, "sat_km": h_sat / 1e3, "lat_deg": float(p.lat_deg)}
    ion_o = Ionogram(freq_hz=f, virtual_range_m=vr[:, :1], snr_db=np.full((f.size, 1), np.nan), modes=("O",), flags=flags)
    try:
        prof = MagnetoionicLaminationRetrieval(field=fld).invert(ion_o, plat)
        _, est = complete_to_peak(prof, ion_o)
        out.update(layered_hm_km=est.hmf2_m / 1e3, layered_nm=est.nmf2)
    except (ValueError, FloatingPointError, np.linalg.LinAlgError) as exc:
        out["layered_error"] = repr(exc)[:100]
    for lab, kw in (("whole", {}), ("whole_free", {"fo_prior": False}), ("whole_o", {"modes": ("O",)})):
        try:
            r = wf.fit_whole_ionogram(ion, plat, fld, **kw)
            out.update({f"{lab}_hm_km": r.hmf2_m / 1e3, f"{lab}_nm": r.nmf2, f"{lab}_sigma_km": r.hmf2_sigma_m / 1e3,
                        f"{lab}_chi2": r.flags.get("chi2_per_dof"), f"{lab}_ambiguous": r.flags.get("ambiguous")})
        except (ValueError, FloatingPointError, np.linalg.LinAlgError) as exc:
            out[f"{lab}_error"] = repr(exc)[:100]
    return out


def report(res: list[dict[str, Any]]) -> list[str]:
    lines = []
    for ro in sorted({r["reach_o"] for r in res}):
        rr = [r for r in res if r["reach_o"] == ro]
        lines.append(f"O trace to {ro:.2f} of foF2, X trace to {X_REACH} ({len({r['scene'] for r in rr})} scenes)")
        for lab, hk, nk in (("layered, O only", "layered_hm_km", "layered_nm"), ("whole fit, O and X", "whole_hm_km", "whole_nm"),
                            ("whole fit, O only", "whole_o_hm_km", "whole_o_nm"), ("whole fit, O and X, no foF2 prior", "whole_free_hm_km", "whole_free_nm")):
            d = np.array([r[hk] - r["hm_true_km"] for r in rr if np.isfinite(r.get(hk, np.nan))])
            dn = np.array([r[nk] / r["nm_true"] - 1 for r in rr if np.isfinite(r.get(nk, np.nan))])
            lines.append(f"  {lab:36s} n {d.size:3d}  hmF2 abs {np.median(np.abs(d)):5.1f} km (90th {np.percentile(np.abs(d), 90):5.1f}) signed {np.median(d):+6.1f}"
                         f"  NmF2 abs {np.median(np.abs(dn)) * 100:5.1f} %  within 20 km {np.mean(np.abs(d) <= 20) * 100:3.0f} %")
        z = np.array([abs(r["whole_hm_km"] - r["hm_true_km"]) / r["whole_sigma_km"] for r in rr if r.get("whole_sigma_km", 0) and np.isfinite(r["whole_sigma_km"])])
        lines.append(f"  whole-fit hmF2 sigma coverage: {np.mean(z <= 1) * 100:.0f} % within 1 sigma, {np.mean(z <= 2) * 100:.0f} % within 2 sigma (n {z.size})")
    both = [r for r in res if np.isfinite(r.get("layered_hm_km", np.nan)) and np.isfinite(r.get("whole_hm_km", np.nan))]
    lines.append("Flagging a layered peak by |whole fit - layered| over a tolerance (layered wrong by more than 60 km):")
    bad = np.array([abs(r["layered_hm_km"] - r["hm_true_km"]) > 60 for r in both])
    for tol in (30, 50, 70, 100):
        flag = np.array([abs(r["whole_hm_km"] - r["layered_hm_km"]) > tol for r in both])
        lines.append(f"  tolerance {tol:3d} km: sensitivity {np.mean(flag[bad]) * 100:3.0f} %, false alarm {np.mean(flag[~bad]) * 100:3.0f} %, {int(flag.sum())} of {len(both)} flagged")
    return lines


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--out", required=True, type=Path)
    ap.add_argument("--n", type=int, default=60)
    ap.add_argument("--reach", type=float, nargs="+", default=[0.5, 0.95])
    ap.add_argument("--workers", type=int, default=6)
    a = ap.parse_args()
    jobs = [(a.n, i, r) for i in range(a.n) for r in a.reach]
    with Pool(a.workers) as pool:
        res = pool.map(one, jobs, chunksize=1)
    a.out.mkdir(parents=True, exist_ok=True)
    json.dump(res, open(a.out / "wif_scenes.json", "w"), indent=1)
    txt = report(res)
    (a.out / "wif_scenes.txt").write_text("\n".join(txt) + "\n")
    print("\n".join(txt))


if __name__ == "__main__":
    sys.exit(main())
