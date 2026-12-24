"""Layer: scripts
WP: WP6
Claims: C2
Status: exploratory
Requirements: SCI-01

The foF2 ceiling test: how much would the peak height improve if the peak fit were given the radar's foF2 in place of the tracker's own?

Exploratory, not strict, not citable.  The ionograms and radar profiles are the 126 ISIS ionograms near an incoherent scatter radar of
``wif_radar_tracker.py`` (the PC copies in ``--storage``; none of it is in git).  Each ionogram is tracked once (the F4 switches and the
peak stop of ``isr_echo_census``, ``ox_pair`` off), and the layered retrieval is run O only and with the X trace (``use_x``).  The peak is
then fitted by ``complete_to_peak`` (``n_fit`` 8) four ways, which differ only in the foF2 prior:

* ``cusp``: the tracker's own foF2, as it is now;
* ``radar``: the radar's foF2 (from its NmF2), the ceiling, which is not available in flight;
* ``radar-10`` and ``radar+10``: the radar's foF2 moved by -10 and +10 per cent, to show how fast the gain is lost with foF2 error;
* ``none``: no foF2 (the density is fitted as well);
* ``fixed_b``: NmF2 held at the radar value (the prior's sigma set to 1e-6 of foF2), so the fit can only move hmF2 and the scale height, with the
  fit's own upper bound on NmF2 (4 times the highest level of the window, that is foF2 at most 2 times the highest level);
* ``fixed``: ``fixed_b`` with that bound lifted (``nm_max_factor`` 1000);
* ``fixed_cut``: ``fixed`` with every retrieved level above the radar NmF2 removed from the profile before the fit.

In ``cusp`` and ``radar`` the foF2 is only a prior on ln NmF2 (sigma twice the sum in quadrature of half a grid step and 0.5 per cent of foF2),
entered as one more residual, and NmF2 is bounded below by the highest level of the fitted window, so the tracked heights can overrule it.

The inversion itself always sees the tracker's own cusp (the X stop of ``use_x`` depends on it), so only the peak fit changes.  Two
baselines are scored: a constant hmF2 (the median radar hmF2 of the other passes) and the NmF2 of the tracker's foF2 alone
(no peak fit).  Groups: ``reaches`` is the class of the pinned census (``data/reference/isr_echo_census``: the visible
echo reaches 0.85 of the radar foF2, which uses the radar's answer and is not available in flight), ``rest`` is every other ionogram.

Scores follow ``wif_radar_tracker.py``: the median over the ionograms of each pass, then the median over passes; the interval is the 5th
to 95th percentile of the pass-resampled median.  An hmF2 at or below the fit floor (101 km) is counted as a failed fit and shown
separately.

``python scripts/fof2_ceiling.py run --storage C:/Users/Andrew/mcp_code_executor/storage --out results/fof2_ceiling [--limit 4]``
``python scripts/fof2_ceiling.py report --out results/fof2_ceiling --census data/reference/isr_echo_census/census.csv``
"""

from __future__ import annotations

import argparse
import copy
import csv
import dataclasses
import datetime
import json
import sys
import time
import warnings
from multiprocessing import Pool
from pathlib import Path
from typing import Any

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import wif_radar_tracker as wrt  # noqa: E402

FLOOR_KM = 101.0
"""A fitted hmF2 at or below this is the fit's lower bound, not an estimate."""
PRIORS: dict[str, float | None] = {"cusp": 1.0, "radar": 1.0, "radar-10": 0.9, "radar+10": 1.1, "none": None, "fixed_b": 1.0, "fixed": 1.0, "fixed_cut": 1.0}
"""The foF2 given to the peak fit, as a multiple of the radar foF2 (``cusp`` is the tracker's own, ``none`` is no foF2)."""


def _with_fo(ig: Any, fo_hz: float | None, drop: bool) -> Any:
    """A copy of ``ig`` whose cusp foF2 is ``fo_hz`` (the ground estimate removed so that the two cannot disagree), or with neither."""
    flags = copy.deepcopy(dict(ig.flags or {}))
    tr = dict(flags.get("tracker") or {})
    tr.pop("ground", None)
    if drop:
        tr.pop("cusp", None)
    else:
        tr["cusp"] = {"fo_hz": float(fo_hz), "rms_m": None}
    flags["tracker"] = tr
    return type(ig)(freq_hz=ig.freq_hz, virtual_range_m=ig.virtual_range_m, snr_db=ig.snr_db, modes=ig.modes, flags=flags)


def one(job: tuple[str, str, float, float]) -> dict[str, Any]:
    path, key, fo_radar_hz, nm_radar = job
    warnings.filterwarnings("ignore")
    t0 = time.time()
    out: dict[str, Any] = {"path": path, "key": key, "error": "", "fo_radar_mhz": fo_radar_hz / 1e6}
    try:
        from tss.constants import plasma_frequency
        from tss.data import isis_os2
        from tss.interfaces import Ionogram, PlatformState
        from tss.l3_signal.ionogram import _jsonable
        from tss.l3_signal.isis_tracking import track_ionogram
        from tss.l4_retrieval import LaminationRetrieval, complete_to_peak

        ion = isis_os2.read_os2(path)
        res = track_ionogram(ion, ion.dipole_field, **wrt.F4)
        g = Ionogram(freq_hz=res.freq_hz, virtual_range_m=np.asarray(res.range_m, float), snr_db=np.asarray(res.snr_db, float), modes=("O", "X"),
                     flags={"range_sigma_m": np.where(np.isfinite(res.sigma_m), res.sigma_m, -1.0).tolist(), "tracker": _jsonable(res.info),
                            "sample_quality": np.asarray(res.quality, int).tolist()})
        year = ion.year if ion.year > 1900 else 1900 + ion.year
        ep = (datetime.datetime(year, 1, 1) + datetime.timedelta(days=ion.doy - 1, hours=ion.hour, minutes=ion.minute, seconds=ion.second)).strftime("%Y-%m-%dT%H:%M:%SZ")
        plat = PlatformState(alt_m=ion.alt_km * 1e3, lat_deg=ion.lat_deg, lon_deg=ion.lon_deg, epoch=ep)
        cusp = res.info.get("cusp") or {}
        out["cusp_mhz"] = cusp.get("fo_hz", float("nan")) / 1e6 if cusp else float("nan")
        out["n_o"] = int(np.isfinite(res.range_m[:, 0]).sum())
        out["n_x"] = int(np.isfinite(res.range_m[:, 1]).sum())
        fits = {name: _with_fo(g, mult * fo_radar_hz if mult is not None else None, drop=mult is None) for name, mult in PRIORS.items() if name != "cusp"}
        fits["cusp"] = g
        hard = {"fo_step_factor": 1e-6, "fo_floor_frac": 1e-6}
        wide = {"nm_max_factor": 1000.0}
        extra = {"fixed_b": hard, "fixed": {**hard, **wide}, "fixed_cut": {**hard, **wide}}
        for use_x in (False, True):
            tag = "OX" if use_x else "O"
            l4 = LaminationRetrieval(magnetoionic=True, field=ion.dipole_field, use_x=use_x)
            prof = l4.invert(g, plat)
            if prof.flags.get("no_trace"):
                out[f"{tag}_error"] = "no_trace"
                continue
            pf = np.asarray(plasma_frequency(np.asarray(prof.ne, float)), float) / 1e6
            out[f"{tag}_top_frac"] = float(np.nanmax(pf) / (fo_radar_hz / 1e6)) if pf.size else float("nan")
            low = np.argsort(np.asarray(prof.alt_m, float))[:8]
            out[f"{tag}_window_top_frac"] = float(np.nanmax(pf[low]) / (fo_radar_hz / 1e6)) if pf.size else float("nan")
            out[f"{tag}_n_above"] = int(np.sum(np.asarray(prof.ne, float) > nm_radar))
            ne_cut = np.where(np.asarray(prof.ne, float) > nm_radar, np.nan, np.asarray(prof.ne, float))
            prof_cut = dataclasses.replace(prof, ne=ne_cut)
            for name, fg in fits.items():
                try:
                    pr = prof_cut if name == "fixed_cut" else prof
                    _, est = complete_to_peak(pr, fg, n_fit=8, **extra.get(name, {}))
                    out[f"{tag}_{name}_bound"] = bool(est.flags.get("fit_at_bound"))
                    out[f"{tag}_{name}_gap_hp"] = float(est.flags.get("gap_scale_heights", float("nan")))
                    out[f"{tag}_{name}_hm_km"] = float(est.hmf2_m) / 1e3
                    out[f"{tag}_{name}_nm"] = float(est.nmf2)
                    out[f"{tag}_{name}_src"] = est.source
                except Exception as exc:  # a failed fit is a row without hm
                    out[f"{tag}_{name}_error"] = repr(exc)[:100]
    except Exception as exc:
        out["error"] = f"{type(exc).__name__}: {str(exc)[:150]}"
    out["seconds"] = round(time.time() - t0, 1)
    return out


def cmd_run(a: argparse.Namespace) -> None:
    from tss.constants import plasma_frequency

    pts = wrt.radar_points(a.storage)
    cases, seen = [], set()
    for sat in ("isis1", "isis2"):
        for c in json.load(open(a.storage / f"{sat}_os2_index.json")):
            if c.get("swept") == "True" and float(c["distance_km"]) <= 500.0 and (sat, c["os2"]) not in seen:
                seen.add((sat, c["os2"]))
                cases.append((sat, c))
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
        rp = wrt.radar_profile(pts.get(c["radar"], []), t)
        if rp is None:
            continue
        path = str(a.storage / f"{sat}_os2" / c["os2"])
        meta[path] = {"sat": sat, "file": c["os2"], "radar": c["radar"], "distance_km": float(c["distance_km"]), "pass": pid[t],
                      "radar_hm_km": rp["hmf2_km"], "radar_nm": rp["nmf2"]}
        jobs.append((path, c["os2"], float(plasma_frequency(rp["nmf2"])), float(rp["nmf2"])))
    print(f"{len(jobs)} ionograms on {a.workers} workers", flush=True)
    rows = []
    with Pool(a.workers) as pool:
        for k, o in enumerate(pool.imap_unordered(one, jobs, chunksize=1), 1):
            o.update(meta[o["path"]])
            rows.append(o)
            if k % 10 == 0 or k == len(jobs):
                print(k, "of", len(jobs), flush=True)
    a.out.mkdir(parents=True, exist_ok=True)
    json.dump(rows, open(a.out / "fof2_ceiling.json", "w"), indent=1)
    print("errors:", sum(1 for r in rows if r["error"]))


def _pass_median(vals: list[tuple[int, float]]) -> float:
    by: dict[int, list[float]] = {}
    for p, v in vals:
        by.setdefault(p, []).append(v)
    return float(np.median([np.median(v) for v in by.values()])) if by else float("nan")


def _boot(vals: list[tuple[int, float]], n: int = 2000, seed: int = 1) -> tuple[float, float, float]:
    by: dict[int, list[float]] = {}
    for p, v in vals:
        by.setdefault(p, []).append(v)
    if not by:
        return (float("nan"),) * 3
    ps = list(by)
    rs = np.random.default_rng(seed)
    est = []
    for _ in range(n):
        pick = rs.integers(0, len(ps), len(ps))
        est.append(np.median([np.median(by[ps[k]]) for k in pick]))
    return _pass_median(vals), float(np.percentile(est, 5)), float(np.percentile(est, 95))


def cmd_report(a: argparse.Namespace) -> None:
    allrows = [r for r in json.load(open(a.out / "fof2_ceiling.json")) if not r["error"]]
    # as in wif_radar_tracker.py: the ionograms where the O-only chain with the tracker's own foF2 gives a peak estimate
    rows = [r for r in allrows if np.isfinite(r.get("O_cusp_hm_km", np.nan)) and np.isfinite(r.get("O_cusp_nm", np.nan))]
    cls = {}
    if a.census and Path(a.census).exists():
        cls = {x["file"]: x["data_class"] for x in csv.DictReader(open(a.census))}
    for r in rows:
        r["group"] = "reaches" if cls.get(r["file"]) == "reaches" else "rest"
    # leave-one-pass-out constant hmF2 guess
    by_pass: dict[int, list[float]] = {}
    for r in rows:
        by_pass.setdefault(r["pass"], []).append(r["radar_hm_km"])
    pass_med = {p: float(np.median(v)) for p, v in by_pass.items()}
    for r in rows:
        others = [v for p, v in pass_med.items() if p != r["pass"]]
        r["const_hm_km"] = float(np.median(others))
    lines = [f"{len(allrows)} ionograms run, {len(rows)} with a peak estimate from the O-only chain and the tracker's foF2 (scored here)",
             f"{len(rows)} ionograms, {len(by_pass)} passes; groups: reaches {sum(r['group'] == 'reaches' for r in rows)}, rest {sum(r['group'] == 'rest' for r in rows)}"]
    lines.append("Scores: median over each pass, then over passes; [5th, 95th] percentile of the pass-resampled median.  'fail' counts hmF2 at or below the 101 km floor.")
    for gname in ("all", "reaches", "rest"):
        g = [r for r in rows if gname == "all" or r["group"] == gname]
        lines.append(f"\n== {gname}: {len(g)} ionograms, {len({r['pass'] for r in g})} passes ==")
        fo_err = [(r["pass"], r["cusp_mhz"] / r["fo_radar_mhz"] - 1) for r in g if np.isfinite(r["cusp_mhz"])]
        if fo_err:
            lines.append(f"tracker foF2 against radar foF2: signed {_pass_median(fo_err) * 100:+.1f} %, absolute {_pass_median([(p, abs(v)) for p, v in fo_err]) * 100:.1f} %, within 15 %: {np.mean([abs(v) < .15 for _, v in fo_err]) * 100:.0f} % of {len(fo_err)}")
        c = [(r["pass"], abs(r["const_hm_km"] - r["radar_hm_km"])) for r in g]
        b = _boot(c)
        lines.append(f"baseline constant hmF2 (median of the other passes): abs {b[0]:.1f} km [{b[1]:.1f}, {b[2]:.1f}]")
        e = [(r["pass"], abs((r["cusp_mhz"] / r["fo_radar_mhz"]) ** 2 - 1) * 100) for r in g if np.isfinite(r["cusp_mhz"])]
        lines.append(f"baseline NmF2 from the tracker's foF2 alone: abs {_pass_median(e):.1f} % (n {len(e)})")
        lines.append(f"{'inversion':9s} {'foF2 prior':9s} {'fit/n':>7s} {'hmF2 abs km':>24s} {'hmF2 signed km':>16s} {'NmF2 abs %':>22s} {'NmF2 signed %':>14s} {'hm<60 km':>9s}")
        for tag in ("O", "OX"):
            for name in PRIORS:
                ok = [r for r in g if np.isfinite(r.get(f"{tag}_{name}_hm_km", np.nan))]
                fit = [r for r in ok if r[f"{tag}_{name}_hm_km"] > FLOOR_KM]
                if not ok:
                    lines.append(f"{tag:9s} {name:9s} no estimates")
                    continue
                ea = [(r["pass"], abs(r[f"{tag}_{name}_hm_km"] - r["radar_hm_km"])) for r in ok]
                es = [(r["pass"], r[f"{tag}_{name}_hm_km"] - r["radar_hm_km"]) for r in ok]
                na = [(r["pass"], abs(r[f"{tag}_{name}_nm"] / r["radar_nm"] - 1) * 100) for r in ok]
                ns = [(r["pass"], (r[f"{tag}_{name}_nm"] / r["radar_nm"] - 1) * 100) for r in ok]
                ba, bn = _boot(ea), _boot(na)
                w60 = np.mean([v < 60 for _, v in ea]) * 100
                lines.append(f"{tag:9s} {name:9s} {len(fit):3d}/{len(ok):<3d} {ba[0]:7.1f} [{ba[1]:6.1f}, {ba[2]:6.1f}] {_pass_median(es):+16.1f} {bn[0]:7.1f} [{bn[1]:5.1f}, {bn[2]:5.1f}] {_pass_median(ns):+14.1f} {w60:8.0f}%")
        # paired change from the tracker's foF2 to the radar's, on the same ionograms
        for tag in ("O", "OX"):
            for nm_ in ("radar", "fixed_b", "fixed", "fixed_cut"):
                d = [(r["pass"], abs(r[f"{tag}_{nm_}_hm_km"] - r["radar_hm_km"]) - abs(r[f"{tag}_cusp_hm_km"] - r["radar_hm_km"]))
                     for r in g if np.isfinite(r.get(f"{tag}_{nm_}_hm_km", np.nan)) and np.isfinite(r.get(f"{tag}_cusp_hm_km", np.nan))]
                if d:
                    bd = _boot(d)
                    lines.append(f"paired {tag}: |hmF2 error| change from cusp foF2 to {nm_} {bd[0]:+.1f} km [{bd[1]:+.1f}, {bd[2]:+.1f}] (closer on {sum(v < 0 for _, v in d)} of {len(d)})")
            cc = [(r["pass"], abs(r[f"{tag}_fixed_cut_hm_km"] - r["radar_hm_km"]) - abs(r["const_hm_km"] - r["radar_hm_km"]))
                  for r in g if np.isfinite(r.get(f"{tag}_fixed_cut_hm_km", np.nan))]
            if cc:
                bc = _boot(cc)
                lines.append(f"paired {tag}: fixed_cut against the constant guess {bc[0]:+.1f} km [{bc[1]:+.1f}, {bc[2]:+.1f}] (fit closer on {sum(v < 0 for _, v in cc)} of {len(cc)})")
    # does the ceiling beat the constant?
    g = rows
    for tag in ("O", "OX"):
        d = [(r["pass"], abs(r[f"{tag}_radar_hm_km"] - r["radar_hm_km"]) - abs(r["const_hm_km"] - r["radar_hm_km"]))
             for r in g if np.isfinite(r.get(f"{tag}_radar_hm_km", np.nan))]
        if d:
            bd = _boot(d)
            lines.append(f"\npaired {tag}, radar foF2 against the constant hmF2 guess (all): {bd[0]:+.1f} km [{bd[1]:+.1f}, {bd[2]:+.1f}] (peak fit closer on {sum(v < 0 for _, v in d)} of {len(d)})")
    lines.append("\n== O only, fixed_cut, by the highest retrieved level over the radar foF2 (all groups) ==")
    lines.append(f"{'top frac':>10s} {'n':>4s} {'passes':>6s} {'hmF2 abs km':>24s} {'signed':>8s} {'constant abs km':>16s} {'gap > 1 Hp':>10s} {'at bound':>9s}")
    for lo_, hi_ in ((0, 0.5), (0.5, 0.7), (0.7, 0.85), (0.85, 0.97), (0.97, 9)):
        sel = [r for r in rows if lo_ <= r.get("O_top_frac", np.nan) < hi_ and np.isfinite(r.get("O_fixed_cut_hm_km", np.nan))]
        if not sel:
            continue
        ba = _boot([(r["pass"], abs(r["O_fixed_cut_hm_km"] - r["radar_hm_km"])) for r in sel])
        sg = _pass_median([(r["pass"], r["O_fixed_cut_hm_km"] - r["radar_hm_km"]) for r in sel])
        cb = _pass_median([(r["pass"], abs(r["const_hm_km"] - r["radar_hm_km"])) for r in sel])
        lines.append(f"{lo_:4.2f}-{min(hi_, 1.5):4.2f} {len(sel):4d} {len({r['pass'] for r in sel}):6d} {ba[0]:7.1f} [{ba[1]:6.1f}, {ba[2]:6.1f}] {sg:+8.1f} {cb:16.1f} {np.mean([r['O_fixed_cut_gap_hp'] > 1 for r in sel]) * 100:9.0f}% {np.mean([r['O_fixed_cut_bound'] for r in sel]) * 100:8.0f}%")
    na = [r for r in rows if np.isfinite(r.get("O_window_top_frac", np.nan))]
    lines.append(f"\nionograms whose lowest-8 window holds a level above the radar foF2: {sum(r['O_window_top_frac'] > 1 for r in na)} of {len(na)} (reaches {sum(r['O_window_top_frac'] > 1 for r in na if r['group'] == 'reaches')} of {sum(r['group'] == 'reaches' for r in na)}); "
                 f"with any retrieved level above it: {sum(r['O_n_above'] > 0 for r in na)} of {len(na)}")
    txt = "\n".join(lines)
    (a.out / "fof2_ceiling.txt").write_text(txt + "\n")
    print(txt)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("run")
    r.add_argument("--storage", required=True, type=Path)
    r.add_argument("--out", required=True, type=Path)
    r.add_argument("--limit", type=int, default=0)
    r.add_argument("--workers", type=int, default=4)
    p = sub.add_parser("report")
    p.add_argument("--out", required=True, type=Path)
    p.add_argument("--census", default="data/reference/isr_echo_census/census.csv")
    a = ap.parse_args()
    cmd_run(a) if a.cmd == "run" else cmd_report(a)


if __name__ == "__main__":
    main()
