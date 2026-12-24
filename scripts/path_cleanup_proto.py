"""Layer: scripts
WP: WP6
Claims: C2
Status: exploratory
Requirements: SCI-01

Clean-up rules tried on saved tracker paths, with the layered chain rerun on the cleaned paths (no tracker rerun).

Exploratory, not strict, not citable.  Reads the paths ``scripts/path_cleanup_score.py`` saved (``<name>.<variant>.npz``), applies a rule to the
O and X columns, refits the cusp as the tracker does (:func:`tss.l3_signal.tracker.cusp_fit`, with the ground foF2 as the hint), reruns the
layered chain, and scores hmF2 and NmF2 against the radar.  ``none`` is the control: the same refit with nothing removed.

Rules (the ``oracle`` ones use TOPIST's traces and exist only to say how much a perfect clean-up could give; they are not in-flight rules):

``none``
    nothing removed.
``oracle_off``
    O and X samples inside the frequency span of TOPIST's O or X trace but more than 45 km from both traces are removed.
``oracle_all``
    every sample not within 45 km of TOPIST's O or X trace is removed (also those above and below the traces).
``oracle_label``
    as ``oracle_all``, and each kept sample goes to the column of the trace it is on.

``python scripts/path_cleanup_proto.py ../runs/pc_d --variant pair --rules none oracle_off oracle_all oracle_label --set topist``
"""

from __future__ import annotations

import argparse
import collections
import json
import sys
import warnings
from multiprocessing import Pool
from pathlib import Path
from typing import Any

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))

TOL_KM = 45.0


def _on(f: np.ndarray, r_km: np.ndarray, tf: np.ndarray, tr: np.ndarray, tol: float = TOL_KM) -> np.ndarray:
    out = np.zeros(f.size, bool)
    if len(tf) > 1:
        o = np.argsort(tf)
        inside = (f >= tf.min()) & (f <= tf.max())
        out[inside] = np.abs(np.interp(f[inside], tf[o], tr[o]) - r_km[inside]) <= tol
    return out


def _runs(idx: np.ndarray, gap: int) -> list[np.ndarray]:
    """Index arrays of the runs of ``idx`` (column numbers, sorted) with no jump of more than ``gap`` columns."""
    if idx.size == 0:
        return []
    return np.split(idx, np.flatnonzero(np.diff(idx) > gap) + 1)


def blind_rule(rule: str, f_mhz: np.ndarray, rng: np.ndarray, snr: np.ndarray, info: dict[str, Any]) -> np.ndarray:
    """One in-flight rule (no TOPIST); ``rule`` names it, with parameters after colons: ``hampel:21:150``, ``snr:10``, ``frag:4:10``, ``xpred:100``."""
    from scipy.ndimage import median_filter

    name, *par = rule.split(":")
    new = rng.copy()
    for k in (0, 1):
        idx = np.flatnonzero(np.isfinite(new[:, k]))
        idx = idx[np.argsort(f_mhz[idx])]
        if idx.size == 0:
            continue
        if name == "hampel":
            win, tol = int(par[0]), float(par[1])
            if idx.size >= win:
                r = new[idx, k] / 1e3
                bad = np.abs(r - median_filter(r, size=win, mode="nearest")) > tol
                new[idx[bad], k] = np.nan
        elif name == "snr":
            bad = ~(snr[idx, k] >= float(par[0]))
            new[idx[bad], k] = np.nan
        elif name == "frag":
            gap, minlen = int(par[0]), int(par[1])
            for run in _runs(idx, gap):
                if run.size < minlen:
                    new[run, k] = np.nan
        elif name == "xpred" and k == 1:
            xp = np.array([np.nan if v is None else v for v in info.get("x_pred_km", [])], float)
            if xp.size == f_mhz.size:
                bad = np.isfinite(xp[idx]) & (np.abs(new[idx, k] / 1e3 - xp[idx]) > float(par[0]))
                new[idx[bad], k] = np.nan
        elif name not in ("hampel", "snr", "frag", "xpred"):
            raise ValueError(rule)
    return new


def apply_rule(rule: str, f_mhz: np.ndarray, rng: np.ndarray, rec: Any, opts: dict[str, Any]) -> np.ndarray:
    new = rng.copy()
    if rule == "none":
        return new
    if "+" in rule or rule.split(":")[0] in ("hampel", "snr", "frag", "xpred"):
        for part in rule.split("+"):
            new = blind_rule(part, f_mhz, new, opts["snr"], opts["info"])
        return new
    if rec is not None and rule.startswith("oracle"):
        tfo, tro = rec.o_trace_mhz_km
        tfx, trx = rec.x_trace_mhz_km
        span = [(t.min(), t.max()) for t in (tfo, tfx) if len(t)]
        lo, hi = min(a for a, _ in span), max(b for _, b in span)
        for k in (0, 1):
            m = np.isfinite(rng[:, k])
            r = rng[m, k] / 1e3
            fm = f_mhz[m]
            keep = _on(fm, r, tfo, tro) | _on(fm, r, tfx, trx)
            if rule == "oracle_off":
                keep |= (fm < lo) | (fm > hi)
            if rule == "oracle_label":
                on_o, on_x = _on(fm, r, tfo, tro), _on(fm, r, tfx, trx)
                new[m, k] = np.nan
                for kk, on in ((0, on_o), (1, on_x & ~on_o)):
                    idx = np.flatnonzero(m)[on]
                    new[idx, kk] = rng[idx, k]
                continue
            idx = np.flatnonzero(m)[~keep]
            new[idx, k] = np.nan
        return new
    raise ValueError(rule)


def _job(job: tuple[dict[str, Any], str, str, list[str], dict[str, Any]]) -> list[dict[str, Any]]:
    c, run, variant, rules, opt = job
    warnings.filterwarnings("ignore")
    from path_cleanup_score import layered_scores
    from tss.data import isis_os2
    from tss.l3_signal.tracker import cusp_fit

    d = np.load(Path(run) / f"{c['os2']}.{variant}.npz", allow_pickle=False)
    f, rng = d["freq_hz"], d["range_m"]
    info = json.loads(str(d["info"]))
    ion = isis_os2.read_os2(c["path"])
    rec = None
    if c.get("topist"):
        from tss.data import spdf_topist as tp

        rec = tp.read_topist(c["topist"])
    out = []
    for rule in rules:
        row: dict[str, Any] = {"file": c["os2"], "pass": c["pass"], "rule": rule, "radar_hm_km": c["rp"]["hmf2_km"], "radar_nm": c["rp"]["nmf2"],
                               "topist": bool(rec is not None and len(rec.o_trace_mhz_km[0]) >= 40)}
        try:
            new = apply_rule(rule, f / 1e6, rng, rec, {"snr": d["snr_db"], "info": info})
            if rec is not None and len(rec.o_trace_mhz_km[0]) >= 40:
                tfo, tro = rec.o_trace_mhz_km
                tfx, trx = rec.x_trace_mhz_km
                for k, nm in ((0, "o"), (1, "x")):
                    m = np.isfinite(new[:, k])
                    fm, r = f[m] / 1e6, new[m, k] / 1e3
                    ins = ((fm >= tfo.min()) & (fm <= tfo.max())) | ((fm >= (tfx.min() if len(tfx) else 1e9)) & (fm <= (tfx.max() if len(tfx) else -1)))
                    hit = _on(fm, r, tfo, tro) | _on(fm, r, tfx, trx)
                    row[f"{nm}_in_span"] = int(ins.sum())
                    row[f"{nm}_on_trace"] = int((hit & ins).sum())
            row["n_o"] = int(np.isfinite(new[:, 0]).sum())
            row["n_x"] = int(np.isfinite(new[:, 1]).sum())
            ok = np.isfinite(new[:, 0])
            inf = dict(info)
            fo_g = (info.get("ground") or {}).get("fo_from_ground_hz")
            inf["cusp"] = cusp_fit(f[ok], new[ok, 0], fo_hint_hz=fo_g) if ok.sum() >= 4 else None
            if opt["fo"] != "cusp" and rec is not None:
                fo = float(rec.fm_mhz) * 1e6 if opt["fo"] == "topist" else 8.98 * float(np.sqrt(c["rp"]["nmf2"]))
                inf["cusp"] = {**(inf["cusp"] or {"rms_m": 0.0, "n": 0, "n_dropped": 0}), "fo_hz": fo}
            if row["n_o"] > 0:
                row.update(layered_scores(ion, f, new, d["snr_db"], d["sigma_m"], d["quality"], inf, use_x=opt["use_x"], n_fit=opt["n_fit"]))
        except Exception as exc:
            row["error"] = f"{type(exc).__name__}: {str(exc)[:120]}"
        out.append(row)
    return out


def report(rows: list[dict[str, Any]], rules: list[str]) -> list[str]:
    lines = []
    base = {r["file"]: r for r in rows if r["rule"] == "none" and np.isfinite(r.get("layered_hm_km", np.nan))}
    for subset, sel in (("all with a radar peak", lambda r: True), ("with a TOPIST O trace (28)", lambda r: r["topist"])):
        lines.append(f"-- {subset}")
        for rule in rules:
            rr = [r for r in rows if r["rule"] == rule and sel(r) and np.isfinite(r.get("layered_hm_km", np.nan))]
            by: dict[int, list[float]] = collections.defaultdict(list)
            for r in rr:
                by[r["pass"]].append(abs(r["layered_hm_km"] - r["radar_hm_km"]))
            pm = float(np.median([np.median(v) for v in by.values()])) if by else float("nan")
            nm = np.median([abs(r["layered_nm"] / r["radar_nm"] - 1) for r in rr]) * 100 if rr else float("nan")
            both = [(abs(r["layered_hm_km"] - r["radar_hm_km"]), abs(base[r["file"]]["layered_hm_km"] - r["radar_hm_km"])) for r in rr if r["file"] in base]
            dlt = np.array([a - b for a, b in both])
            lines.append(f"  {rule:14s} n {len(rr):3d}  hmF2 abs, pass median {pm:6.1f} km  ionogram median {np.median([a for a, _ in both]) if both else float('nan'):6.1f}  "
                         f"NmF2 abs {nm:5.1f} %  vs none: better by >5 km on {int((dlt < -5).sum()):3d}, worse on {int((dlt > 5).sum()):3d}, median change {np.median(dlt) if dlt.size else float('nan'):+6.1f} km")
    for rule in rules:
        rr = [r for r in rows if r["rule"] == rule and "o_in_span" in r]
        if rr:
            lines.append(f"  precision {rule:30s} O: kept in TOPIST's span {sum(r['o_in_span'] for r in rr):5d}, on a TOPIST trace "
                         f"{sum(r['o_on_trace'] for r in rr) / max(sum(r['o_in_span'] for r in rr), 1):.3f};  X: {sum(r['x_in_span'] for r in rr):5d}, "
                         f"{sum(r['x_on_trace'] for r in rr) / max(sum(r['x_in_span'] for r in rr), 1):.3f}")
    return lines


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("run", type=Path)
    ap.add_argument("--variant", default="pair")
    ap.add_argument("--rules", nargs="+", default=["none"])
    ap.add_argument("--set", default="all", choices=["all", "topist"])
    ap.add_argument("--storage", type=Path, default=Path("C:/Users/Andrew/mcp_code_executor/storage"))
    ap.add_argument("--workers", type=int, default=6)
    ap.add_argument("--use-x", action="store_true", help="invert O and X together")
    ap.add_argument("--fo", default="cusp", choices=["cusp", "topist", "radar"], help="foF2 prior: the refit cusp, TOPIST's foF2, or the radar's (ceiling only)")
    ap.add_argument("--n-fit", type=int, default=0, help="points of the peak fit (0: the chain's default; the X thread uses 8)")
    a = ap.parse_args()
    from path_cleanup_score import cases

    cs = [c for c in cases(a.storage) if c["rp"] is not None and (Path(a.run) / f"{c['os2']}.{a.variant}.npz").exists()]
    if a.set == "topist":
        cs = [c for c in cs if c["topist"]]
    with Pool(a.workers) as pool:
        res = pool.map(_job, [(c, str(a.run), a.variant, a.rules, {"use_x": a.use_x, "fo": a.fo, "n_fit": a.n_fit or None}) for c in cs], chunksize=1)
    rows = [r for rr in res for r in rr]
    errs = [r["error"] for r in rows if r.get("error")]
    if errs:
        print(len(errs), "errors, e.g.", errs[0])
    print("\n".join(report(rows, a.rules)))


if __name__ == "__main__":
    sys.exit(main())
