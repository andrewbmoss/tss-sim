"""WP6: does a better X label help the layered inversion?  Reruns of ``x_trace_radar.py tracker`` with the O/X pairing repairs.

    python scripts/x_trace_labels.py run  --selection SEL.json --topist-dir DIR --os2-dir DIR --out DIR [--workers 4]
    python scripts/x_trace_labels.py merge --selection SEL.json --topist-dir DIR --os2-dir DIR --out DIR

``run`` tracks each of the radar-coincident ISIS-2 ionograms (the settings of ``isr_echo_census``) three ways, with the O/X pairing
off (``off``), on (``pair``) and on with ``ox_pair_keep`` (``keep``, branch ``claude/ox-pair-repair``).  Each tracking is inverted with
the layered retrieval, O only and O+X (``use_x``, the X stop at the tracker's own cusp), the peak is fitted by ``complete_to_peak``
(``n_fit`` 8) with the tracker's cusp foF2 as the prior, and hmF2 and NmF2 are scored against the radar.  The same is done with a
ceiling case (branch ``claude/ox-handoff``): the O column is ended at TOPIST's top O frequency times ``cut`` (1.0 is the ceiling,
0.9 and 1.1 show how much the exact end matters) and every tracked O sample above it is handed to X.  That uses TOPIST's answer and
is not available in flight.

``merge`` asks how far apart O and X should be near the end of TOPIST's O trace.  The O profile is inverted, the X virtual range it
implies (:func:`tss.l3_signal.tracker.predict_x_range_m`, which is the forward model of ``tss.l1_propagation.lamination_ox`` for a
known profile) is compared with the O range at the same frequency, and the separation is set against the range cell of the ionogram.

The intervals are 90 % pass-bootstrap intervals of the median (7 passes, the ionograms of one pass resampled together).
Exploratory.  TOPIST is an automatic scaler, not truth, the radar is up to 500 km from the satellite, and nothing here is a
dissertation result.  None of the inputs is in git.
"""

from __future__ import annotations

import argparse
import glob
import json
import os
import sys
import warnings
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from typing import Any

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import x_trace_radar as xr  # noqa: E402

CUTS = (0.9, 1.0, 1.1)
"""The end of O as a multiple of TOPIST's top O frequency."""
HAND_MARGIN = 1.02
"""``ox_handoff_study.py oracle`` ends the O path at TOPIST's top times this; ``cut`` multiplies it."""


def _hand(f: np.ndarray, rng: np.ndarray, top_hz: float, cut: float) -> np.ndarray:
    """O column ended at ``cut`` times TOPIST's top O frequency (times 1.02); the tracked O samples above it become X samples."""
    above = f > top_hz * HAND_MARGIN * cut
    hand = above & np.isfinite(rng[:, 0])
    new = rng.copy()
    new[hand, 1] = rng[hand, 0]
    new[above, 0] = np.nan
    return new


def _job(args: tuple[dict[str, Any], str, str]) -> list[dict[str, Any]]:
    warnings.filterwarnings("ignore")
    from tss.constants import plasma_frequency
    from tss.data import isis_os2
    from tss.data import spdf_topist as tp
    from tss.interfaces import Ionogram, PlatformState
    from tss.l3_signal.isis_tracking import track_ionogram
    from tss.l4_retrieval import LaminationRetrieval

    case, os2_path, topist_path = args
    ion = isis_os2.read_os2(os2_path)
    rec = tp.read_topist(topist_path)
    tfo, tro = rec.o_trace_mhz_km
    tfx, trx = rec.x_trace_mhz_km
    top_hz = float(np.max(tfo)) * 1e6
    plat = PlatformState(alt_m=float(ion.alt_km) * 1e3, lat_deg=float(ion.lat_deg), lon_deg=float(ion.lon_deg),
                         epoch="2026-01-01T00:00:00Z")
    fo_radar = float(plasma_frequency(case["radar"]["nmf2"])) / 1e6
    tracks = {"off": {}, "pair": {"ox_pair": True}, "keep": {"ox_pair": True, "ox_pair_keep": True}}
    out: list[dict[str, Any]] = []
    for tname, extra in tracks.items():
        res = track_ionogram(ion, ion.dipole_field, **xr.TRACKER, **extra)
        f = np.asarray(res.freq_hz, dtype=float)
        info = dict(res.info or {})
        cusp = info.get("cusp")
        fo_cusp = float(cusp["fo_hz"]) / 1e6 if cusp else float("nan")
        rng0 = np.asarray(res.range_m, dtype=float)
        snr = np.asarray(res.snr_db, dtype=float)
        variants = [("", rng0)]
        if tname in ("off", "keep"):
            variants += [(f"hand{c:g}", _hand(f, rng0, top_hz, c)) for c in CUTS]
        for vname, rng in variants:
            below = f / 1e6 <= 0.97 * fo_radar
            lab = {}
            for col, nm in ((0, "O"), (1, "X")):
                rr = np.where(below, rng[:, col], np.nan) / 1e3
                lab[f"{nm}_on_O"] = xr._near_share(f / 1e6, rr, tfo, tro)
                lab[f"{nm}_on_X"] = xr._near_share(f / 1e6, rr, tfx, trx)
            ig = Ionogram(freq_hz=f, virtual_range_m=rng, snr_db=snr, modes=("O", "X"), flags={"tracker": info})
            for use_x in (False, True):
                l4 = LaminationRetrieval(magnetoionic=True, field=ion.dipole_field, use_x=use_x)
                d = xr._invert_and_fit(l4, ig, plat, ig, fo_radar)
                out.append({"name": case["name"][:15], "pass": case["name"][:7], "track": tname, "hand": vname,
                            "variant": "OX" if use_x else "O", "radar_hm": case["radar"]["hmf2_km"],
                            "radar_nm": case["radar"]["nmf2"], "fo_radar_mhz": fo_radar, "fo_cusp_mhz": fo_cusp,
                            "top_o_mhz": top_hz / 1e6, **lab, **{k: v for k, v in d.items() if not k.startswith("_")}})
    return out


def _boot(vals: list[float], passes: list[str], stat: Any = np.median, n: int = 2000, seed: int = 1) -> tuple[float, float, float]:
    """The statistic and its 90 % interval with the passes resampled (all ionograms of a pass together)."""
    v = np.asarray(vals, dtype=float)
    p = np.asarray(passes)
    up = sorted(set(passes))
    if v.size == 0:
        return float("nan"), float("nan"), float("nan")
    rs = np.random.default_rng(seed)
    groups = [v[p == u] for u in up]
    est = []
    for _ in range(n):
        pick = rs.integers(0, len(up), len(up))
        est.append(stat(np.concatenate([groups[k] for k in pick])))
    return float(stat(v)), float(np.percentile(est, 5)), float(np.percentile(est, 95))


def _fmt(t: tuple[float, float, float], unit: str = "", d: int = 1) -> str:
    return f"{t[0]:+.{d}f} [{t[1]:+.{d}f}, {t[2]:+.{d}f}]{unit}"


def _table(rows: list[dict[str, Any]], title: str) -> None:
    keys = []
    for r in rows:
        k = (r["track"], r["hand"], r["variant"])
        if k not in keys:
            keys.append(k)
    n_all = len({r["name"] for r in rows})
    print(f"\n{title}  (hm: fitted above the {xr.FLOOR_KM:.0f} km floor; signed and absolute against the radar, median [90 % interval over passes])")
    print(f"{'tracking':8s} {'handoff':8s} {'use':3s} {'fit':>7s}  {'hmF2 signed km':>24s} {'hmF2 abs km':>22s}  {'NmF2 signed %':>24s} {'NmF2 abs %':>22s}"
          f"  {'O on O':>6s} {'X on X':>6s} {'X on O':>6s}")
    for tr, hd, v in keys:
        sel = [r for r in rows if (r["track"], r["hand"], r["variant"]) == (tr, hd, v) and xr._fitted(r)]
        if not sel:
            print(f"{tr:8s} {hd or '-':8s} {v:3s} {0:3d}/{n_all}")
            continue
        e = [r["hm"] - r["radar_hm"] for r in sel]
        nm = [100 * (r["nm"] / r["radar_nm"] - 1) for r in sel]
        ps = [r["pass"] for r in sel]
        sh = {k: np.nanmedian([r.get(k, np.nan) for r in sel]) for k in ("O_on_O", "X_on_X", "X_on_O")}
        print(f"{tr:8s} {hd or '-':8s} {v:3s} {len(sel):3d}/{n_all:<3d} {_fmt(_boot(e, ps)):>24s} {_fmt(_boot(np.abs(e).tolist(), ps), '', 1):>22s}  "
              f"{_fmt(_boot(nm, ps)):>24s} {_fmt(_boot(np.abs(nm).tolist(), ps)):>22s}  {sh['O_on_O']:6.2f} {sh['X_on_X']:6.2f} {sh['X_on_O']:6.2f}")


def _paired(rows: list[dict[str, Any]], track: str, hand: str) -> str:
    """Change of |hmF2 error| from O to O+X on the ionograms where both fitted."""
    d, ps = [], []
    for n in sorted({r["name"] for r in rows}):
        a = [r for r in rows if r["name"] == n and r["track"] == track and r["hand"] == hand]
        o = next((r for r in a if r["variant"] == "O"), None)
        x = next((r for r in a if r["variant"] == "OX"), None)
        if o and x and xr._fitted(o) and xr._fitted(x):
            d.append(abs(x["hm"] - x["radar_hm"]) - abs(o["hm"] - o["radar_hm"]))
            ps.append(o["pass"])
    if not d:
        return "no pairs"
    return f"{track}/{hand or '-'}: OX closer on {sum(v < 0 for v in d)} of {len(d)}, change in |error| {_fmt(_boot(d, ps), ' km')}"


def _merge_job(args: tuple[dict[str, Any], str, str]) -> dict[str, Any]:
    """TOPIST's own X trace minus its O trace at the same frequency, by fraction of the radar's foF2 (where both exist)."""
    warnings.filterwarnings("ignore")
    from tss.constants import plasma_frequency
    from tss.data import isis_os2
    from tss.data import spdf_topist as tp

    case, os2_path, topist_path = args
    ion = isis_os2.read_os2(os2_path)
    rec = tp.read_topist(topist_path)
    fo, ro = rec.o_trace_mhz_km
    fx, rx = rec.x_trace_mhz_km
    o, x = np.argsort(fo), np.argsort(fx)
    fo, ro, fx, rx = fo[o], ro[o], fx[x], rx[x]
    fo_radar = float(plasma_frequency(case["radar"]["nmf2"])) / 1e6
    frac = np.arange(0.30, 0.951, 0.05)
    fq = frac * fo_radar
    inside = (fq >= max(fo.min(), fx.min())) & (fq <= min(fo.max(), fx.max()))
    d = np.where(inside, np.interp(fq, fx, rx) - np.interp(fq, fo, ro), np.nan)
    return {"name": case["name"][:15], "pass": case["name"][:7], "cell_km": float(np.median(np.diff(np.asarray(ion.range_km, dtype=float)))),
            "top_o_frac": float(fo.max() / fo_radar), "top_x_frac": float(fx.max() / fo_radar), "frac": frac.tolist(), "x_minus_o_km": d.tolist()}


def _synthetic_separation() -> None:
    """The same quantity on the synthetic scenes of ``x_trace_check.py``: exact group ranges, no tracker, no noise."""
    import itertools

    import x_trace_check as c

    fr = np.array([0.3, 0.4, 0.5, 0.53, 0.6, 0.7, 0.8, 0.9, 0.94])
    print("\nSynthetic scenes (exact group ranges), O range minus X range in km at f / foF2:")
    print(" " * 26 + "".join(f"{v:7.2f}" for v in fr))
    for fo, hm, h0 in itertools.product((6e6, 9e6), (280e3, 360e3), (50e3, 80e3)):
        s = c.Scene(fo_hz=fo, hm_m=hm, h0_m=h0, field=c.make_field())
        ro, rx = s.group_range_m(fr * fo, "O"), s.group_range_m(fr * fo, "X")
        print(f"foF2 {fo / 1e6:2.0f} hm {hm / 1e3:3.0f} H {h0 / 1e3:3.0f} km  " + "".join(f"{(a - b) / 1e3:7.1f}" for a, b in zip(ro, rx, strict=True)))


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("mode", choices=("run", "merge", "report"))
    ap.add_argument("--selection", required=True)
    ap.add_argument("--topist-dir", required=True)
    ap.add_argument("--os2-dir", default=None)
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    cases = json.load(open(a.selection))
    tdir = Path(a.topist_dir)
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    if a.mode == "report":
        rows = json.load(open(out / "x_trace_labels.json"))
    else:
        files = {os.path.basename(p)[:14]: p for p in glob.glob(os.path.join(a.os2_dir, "**", "*.os2bin"), recursive=True)}
        jobs = [(c, files[c["name"][:14]], str(tdir / c["name"])) for c in cases]
        with ProcessPoolExecutor(max_workers=max(1, a.workers)) as ex:
            if a.mode == "run":
                rows = [r for part in ex.map(_job, jobs) for r in part]
                json.dump(rows, open(out / "x_trace_labels.json", "w"))
            else:
                mrows = list(ex.map(_merge_job, jobs))
                json.dump(mrows, open(out / "x_trace_merge.json", "w"))
                cell = np.median([m["cell_km"] for m in mrows])
                print(f"range cell {cell:.0f} km.  TOPIST's top O frequency is {100 * np.median([m['top_o_frac'] for m in mrows]):.0f} % of the radar's foF2"
                      f" (median) and its top X frequency {100 * np.median([m['top_x_frac'] for m in mrows]):.0f} %")
                print("TOPIST's X range minus its O range at the same frequency, by f / radar foF2 (median, 10 to 90 %, share within one range cell, n):")
                for i, fr_ in enumerate(mrows[0]["frac"]):
                    v = np.array([m["x_minus_o_km"][i] for m in mrows], dtype=float)
                    v = v[np.isfinite(v)]
                    if v.size >= 5:
                        print(f"  {fr_:.2f}: {np.median(v):7.1f} km ({np.percentile(v, 10):7.1f} to {np.percentile(v, 90):7.1f}), {100 * np.mean(np.abs(v) <= cell):3.0f} %, n={v.size}")
                _synthetic_separation()
                return
    _table([r for r in rows if r["hand"] == ""], "Tracker columns as tracked")
    _table([r for r in rows if r["hand"] != "" and r["variant"] in ("O", "OX")], "Ceiling case: O ended at TOPIST's top O frequency, samples above handed to X")
    print()
    for tr in ("off", "pair", "keep"):
        print(_paired(rows, tr, ""))
    for tr in ("off", "keep"):
        for c in CUTS:
            print(_paired(rows, tr, f"hand{c:g}"))
    ok = [r for r in rows if r["track"] == "keep" and r["hand"] == "" and r["variant"] == "O"]
    ref = [r for r in rows if r["track"] == "off" and r["hand"] == "" and r["variant"] == "O"]
    print(f"\nFits at or below the {xr.FLOOR_KM:.0f} km floor or failed, O only: off {sum(not xr._fitted(r) for r in ref)}, keep {sum(not xr._fitted(r) for r in ok)} of {len(ref)}")


if __name__ == "__main__":
    main()
