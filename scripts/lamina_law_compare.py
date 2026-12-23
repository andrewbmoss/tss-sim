"""Compare two ``isis1_retrieval`` runs that differ only in the lamina law, record by record.

    python scripts/lamina_law_compare.py results/lamina_law_default results/lamina_law_jackson [--pinned DIR]

Each folder holds ``isis1_retrieval_records.csv`` (run with ``--set tiers.l4.lamina_law=...`` and
``isis1_retrieval.peak=true``).  The two are paired on (index, clutter).  Prints markdown tables: the share
at threshold or better for SCI-05 and SCI-07 (measured span, the gate, and the full profile), the median and
rms of the height error, hmF2 and NmF2 errors where scored, refused runs and non-positive laminae, and the
paired verdict per run (better, worse, equal at 5 %), overall and by the size of the first lamina
(first sounding frequency over the starting value).  ``--pinned`` checks the default run against a pinned
``isis1_retrieval_records.csv`` of the same records (the default law must reproduce it).
"""

from __future__ import annotations

import argparse
import csv
import math
import sys
from pathlib import Path

import numpy as np

SCI05_THR, SCI07_THR_M = 0.15, 20.0e3
TOL = 0.05


def load(folder: Path) -> dict[tuple[int, str], dict[str, str]]:
    with open(folder / "isis1_retrieval_records.csv", encoding="utf-8") as fh:
        return {(int(r["index"]), r["clutter"]): r for r in csv.DictReader(fh)}


def num(r: dict[str, str], k: str) -> float:
    try:
        v = float(r.get(k, "nan"))
    except (TypeError, ValueError):
        return float("nan")
    return v


def share(vals: list[float], thr: float) -> float:
    a = np.asarray(vals, dtype=float)
    return float(np.count_nonzero(np.isfinite(a) & (a <= thr)) / a.size) if a.size else float("nan")


def med(v: list[float]) -> float:
    a = np.asarray(v, dtype=float)
    a = a[np.isfinite(a)]
    return float(np.median(a)) if a.size else float("nan")


def rms(v: list[float]) -> float:
    a = np.asarray(v, dtype=float)
    a = a[np.isfinite(a)]
    return float(np.sqrt(np.mean(a**2))) if a.size else float("nan")


def f(x: float, nd: int = 3, scale: float = 1.0) -> str:
    return "nan" if x is None or not math.isfinite(x) else f"{x / scale:.{nd}f}"


def summary(rows: list[dict[str, str]]) -> dict[str, float]:
    ok = [r for r in rows if not r["error"]]
    g = lambda k: [num(r, k) for r in ok]  # noqa: E731
    out = {
        "n": len(rows), "refused": len(rows) - len(ok),
        "nonpos_runs": sum(1 for r in ok if (num(r, "n_nonpositive_laminae") or 0) > 0),
        "sci05_span_share": share([num(r, "sci05_span") for r in rows if not r["error"]], SCI05_THR),
        "sci07_span_share": share([num(r, "sci07_span_m") for r in rows if not r["error"]], SCI07_THR_M),
        "sci05_full_share": share(g("sci05"), SCI05_THR), "sci07_full_share": share(g("sci07_m"), SCI07_THR_M),
        "sci05_span_med": med(g("sci05_span")), "sci07_span_med": med(g("sci07_span_m")), "sci07_span_rms": rms(g("sci07_span_m")),
        "sci07_full_med": med(g("sci07_m")), "span_ne_err_med": med(g("span_ne_err")),
        "hmf2_med_abs": med([abs(x) for x in g("hmf2_error_m")]), "hmf2_med": med(g("hmf2_error_m")),
        "hmf2_rms": rms(g("hmf2_error_m")),
        "nmf2_med_abs": med([abs(x) for x in g("nmf2_error_frac")]), "nmf2_med": med(g("nmf2_error_frac")),
        "nmf2_rms": rms(g("nmf2_error_frac")),
        "n_peak": sum(1 for r in ok if math.isfinite(num(r, "hmf2_error_m"))),
    }
    return out


def table(a: dict[str, float], b: dict[str, float]) -> list[str]:
    rows = [("runs (refused)", f"{a['n']} ({a['refused']})", f"{b['n']} ({b['refused']})"),
            ("runs with a non-positive lamina", a["nonpos_runs"], b["nonpos_runs"]),
            ("SCI-05 span, at threshold or better", f(a["sci05_span_share"] * 100, 1) + " %", f(b["sci05_span_share"] * 100, 1) + " %"),
            ("SCI-07 span, at threshold or better", f(a["sci07_span_share"] * 100, 1) + " %", f(b["sci07_span_share"] * 100, 1) + " %"),
            ("SCI-05 full, at threshold or better", f(a["sci05_full_share"] * 100, 1) + " %", f(b["sci05_full_share"] * 100, 1) + " %"),
            ("SCI-07 full, at threshold or better", f(a["sci07_full_share"] * 100, 1) + " %", f(b["sci07_full_share"] * 100, 1) + " %"),
            ("SCI-05 span median", f(a["sci05_span_med"]), f(b["sci05_span_med"])),
            ("height error span, median (km)", f(a["sci07_span_med"], 2, 1e3), f(b["sci07_span_med"], 2, 1e3)),
            ("height error span, rms over runs (km)", f(a["sci07_span_rms"], 2, 1e3), f(b["sci07_span_rms"], 2, 1e3)),
            ("height error full, median (km)", f(a["sci07_full_med"], 2, 1e3), f(b["sci07_full_med"], 2, 1e3)),
            ("span N_e error, median", f(a["span_ne_err_med"]), f(b["span_ne_err_med"])),
            (f"hmF2 error, median abs (km), n={a['n_peak']}/{b['n_peak']}", f(a["hmf2_med_abs"], 1, 1e3), f(b["hmf2_med_abs"], 1, 1e3)),
            ("hmF2 error, median signed (km)", f(a["hmf2_med"], 1, 1e3), f(b["hmf2_med"], 1, 1e3)),
            ("NmF2 error, median abs", f(a["nmf2_med_abs"]), f(b["nmf2_med_abs"])),
            ("NmF2 error, median signed", f(a["nmf2_med"]), f(b["nmf2_med"]))]
    out = ["| Measure | default (linear_f) | jackson |", "|---|---|---|"]
    out += [f"| {n} | {x} | {y} |" for n, x, y in rows]
    return out


def paired(keys: list[tuple[int, str]], A: dict, B: dict, key: str) -> tuple[int, int, int]:
    better = worse = equal = 0
    for k in keys:
        x, y = num(A[k], key), num(B[k], key)
        if not (math.isfinite(x) and math.isfinite(y)):
            continue
        scale = max(abs(x), 1e-12)
        if y < x - TOL * scale:
            better += 1
        elif y > x + TOL * scale:
            worse += 1
        else:
            equal += 1
    return better, worse, equal


BOOT_DRAWS, BOOT_SEED = 2000, 1
BIG_ERROR_M = 5.0e3


def _hit(r: dict[str, str], key: str, thr: float) -> int:
    """1 when the run is scored at threshold or better; a refused run or one with no score counts against."""
    if r["error"]:
        return 0
    v = num(r, key)
    return int(math.isfinite(v) and v <= thr)


def heldout_criteria(A: dict, B: dict, keys: list[tuple[int, str]]) -> list[str]:
    """The four criteria fixed before the held-out run (2026-12-23).  Do not change them.

    1. SCI-05 and SCI-07 span shares at threshold or better each higher with jackson, the paired bootstrap 95 % interval
       over records (both clutter runs of a record resampled together, pooled shares, 2000 draws, seed 1) excluding zero.
    2. The 90th percentile of the span height error (SCI-07 span) is not larger with jackson.
    3. Runs better by more than 5 km are at least as many as runs worse by more than 5 km (SCI-07 span height error).
    4. No refused runs (either law) and the runs with a non-positive lamina are not more numerous with jackson.
    """
    recs = sorted({k[0] for k in keys})
    by_rec = {i: [k for k in keys if k[0] == i] for i in recs}
    rng = np.random.default_rng(BOOT_SEED)
    out = ["### The four held-out criteria", ""]
    res: dict[str, bool] = {}
    rows = []
    for rid, key, thr in (("SCI-05", "sci05_span", SCI05_THR), ("SCI-07", "sci07_span_m", SCI07_THR_M)):
        da = np.array([sum(_hit(A[k], key, thr) for k in by_rec[i]) for i in recs], dtype=float)
        db = np.array([sum(_hit(B[k], key, thr) for k in by_rec[i]) for i in recs], dtype=float)
        n = np.array([len(by_rec[i]) for i in recs], dtype=float)
        pa, pb = da.sum() / n.sum(), db.sum() / n.sum()
        draws = rng.integers(0, len(recs), size=(BOOT_DRAWS, len(recs)))
        diff = (db[draws].sum(axis=1) - da[draws].sum(axis=1)) / n[draws].sum(axis=1)
        lo, hi = np.percentile(diff, [2.5, 97.5])
        rows.append((rid, pa, pb, pb - pa, lo, hi))
        res[f"1 {rid}"] = bool(pb > pa and lo > 0.0)
    out += ["| Share at threshold or better (span, both clutter settings pooled) | default | jackson | difference | 95 % interval | higher, interval excludes 0 |",
            "|---|---|---|---|---|---|"]
    for rid, pa, pb, d, lo, hi in rows:
        out.append(f"| {rid} | {pa * 100:.1f} % | {pb * 100:.1f} % | {d * 100:+.2f} points | {lo * 100:+.2f} to {hi * 100:+.2f} | "
                   f"{'pass' if res['1 ' + rid] else 'fail'} |")
    # per clutter, for information
    for c in sorted({k[1] for k in keys}):
        ks = [k for k in keys if k[1] == c]
        d5 = (np.mean([_hit(B[k], "sci05_span", SCI05_THR) for k in ks]) - np.mean([_hit(A[k], "sci05_span", SCI05_THR) for k in ks])) * 100
        d7 = (np.mean([_hit(B[k], "sci07_span_m", SCI07_THR_M) for k in ks]) - np.mean([_hit(A[k], "sci07_span_m", SCI07_THR_M) for k in ks])) * 100
        out.append(f"| (clutter {c}, for information) | | | SCI-05 {d5:+.2f}, SCI-07 {d7:+.2f} points | | |")
    ea = np.array([num(A[k], "sci07_span_m") for k in keys if not A[k]["error"]])
    eb = np.array([num(B[k], "sci07_span_m") for k in keys if not B[k]["error"]])
    p90a, p90b = np.nanpercentile(ea, 90), np.nanpercentile(eb, 90)
    res["2"] = bool(p90b <= p90a)
    better = worse = 0
    for k in keys:
        x, y = num(A[k], "sci07_span_m"), num(B[k], "sci07_span_m")
        if math.isfinite(x) and math.isfinite(y):
            better += int(y < x - BIG_ERROR_M)
            worse += int(y > x + BIG_ERROR_M)
    res["3"] = bool(better >= worse)
    refa = sum(1 for k in keys if A[k]["error"])
    refb = sum(1 for k in keys if B[k]["error"])
    npa = sum(1 for k in keys if not A[k]["error"] and (num(A[k], "n_nonpositive_laminae") or 0) > 0)
    npb = sum(1 for k in keys if not B[k]["error"] and (num(B[k], "n_nonpositive_laminae") or 0) > 0)
    res["4"] = bool(refa == 0 and refb == 0 and npb <= npa)
    out += ["", "| Criterion | default | jackson | pass |", "|---|---|---|---|",
            f"| 2. p90 of the span height error not larger | {p90a / 1e3:.2f} km | {p90b / 1e3:.2f} km | {'pass' if res['2'] else 'fail'} |",
            f"| 3. runs better by > 5 km at least as many as worse by > 5 km | better {better} | worse {worse} | {'pass' if res['3'] else 'fail'} |",
            f"| 4. no refused runs; non-positive laminae not more numerous | refused {refa}, runs with one {npa} | refused {refb}, runs with one {npb} | {'pass' if res['4'] else 'fail'} |",
            "", f"Sub-tests met: {sum(res.values())} of {len(res)} (criterion 1 is two sub-tests, SCI-05 and SCI-07): "
            + ", ".join(f"{k} {'pass' if v else 'fail'}" for k, v in res.items()),
            f"All four: {'yes' if all(res.values()) else 'no'}"]
    sig_worse = [r for r in rows if r[5] < 0.0]
    out.append(f"A share lower with jackson with the interval below zero: {'yes (' + ', '.join(r[0] for r in sig_worse) + ')' if sig_worse else 'no'}")
    return out


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("default", type=Path)
    ap.add_argument("other", type=Path)
    ap.add_argument("--pinned", type=Path, default=None)
    ap.add_argument("--criteria", action="store_true",
                    help="also score the four pre-registered held-out criteria (bootstrap over records, 2000 draws, seed 1)")
    ns = ap.parse_args(argv)
    A, B = load(ns.default), load(ns.other)
    keys = sorted(set(A) & set(B))
    out: list[str] = [f"Paired on {len(keys)} (record, clutter) runs; second folder's law: "
                      f"{sorted({r.get('lamina_law', '?') for r in B.values()})}", ""]
    if ns.pinned is not None:
        P = load(ns.pinned)
        com = [k for k in keys if k in P and not A[k]["error"]]
        d05 = [abs(num(A[k], "sci05") - num(P[k], "sci05")) for k in com]
        d07 = [abs(num(A[k], "sci07_m") - num(P[k], "sci07_m")) for k in com]
        same = sum(1 for a, b in zip(d05, d07, strict=True) if a < 1e-6 and b < 1e-3)
        out += [f"Default run against the pinned records ({len(com)} common runs): {same} identical SCI-05 and SCI-07, "
                f"max |dSCI-05| {max(d05):.2e}, max |dSCI-07| {max(d07):.2e} m.", ""]
    for clutter in sorted({k[1] for k in keys}) + ["both"]:
        ks = [k for k in keys if clutter == "both" or k[1] == clutter]
        out += [f"### Clutter {clutter} ({len(ks)} runs)", ""]
        out += table(summary([A[k] for k in ks]), summary([B[k] for k in ks]))
        out += ["", "Paired per run (better / worse / equal at 5 %), jackson against default:", "",
                "| Measure | better | worse | equal |", "|---|---|---|---|"]
        for lab, key in (("SCI-07 span height error", "sci07_span_m"), ("SCI-05 span", "sci05_span"),
                         ("|hmF2 error|", "abs_hmf2"), ("|NmF2 error|", "abs_nmf2")):
            if key.startswith("abs_"):
                src = "hmf2_error_m" if key == "abs_hmf2" else "nmf2_error_frac"
                A2 = {k: {**A[k], key: str(abs(num(A[k], src)))} for k in ks}
                B2 = {k: {**B[k], key: str(abs(num(B[k], src)))} for k in ks}
                bw = paired(ks, A2, B2, key)
            else:
                bw = paired(ks, A, B, key)
            out.append(f"| {lab} | {bw[0]} | {bw[1]} | {bw[2]} |")
        out.append("")
    # by the size of the first lamina (first sounding frequency over the starting value), clutter on
    ratio = {k: num(A[k], "first_trace_mhz") / num(A[k], "start_plasma_mhz") for k in keys}
    bins = [(1.0, 1.05), (1.05, 1.15), (1.15, 1.3), (1.3, 99.0)]
    out += ["### By the first lamina: first sounding frequency over the starting value (both clutter settings)", "",
            "| f1 / f0 | runs | SCI-07 span median default (km) | jackson (km) | SCI-07 span share default | jackson | "
            "better / worse / equal (SCI-07 span) |", "|---|---|---|---|---|---|---|"]
    for lo, hi in bins:
        ks = [k for k in keys if lo <= ratio[k] < hi and not A[k]["error"] and not B[k]["error"]]
        if not ks:
            continue
        a, b = summary([A[k] for k in ks]), summary([B[k] for k in ks])
        bw = paired(ks, A, B, "sci07_span_m")
        lab = f"{lo:g} to {hi:g}" if hi < 99 else f">= {lo:g}"
        out.append(f"| {lab} | {len(ks)} | {f(a['sci07_span_med'], 2, 1e3)} | {f(b['sci07_span_med'], 2, 1e3)} | "
                   f"{f(a['sci07_span_share'] * 100, 1)} % | {f(b['sci07_span_share'] * 100, 1)} % | {bw[0]} / {bw[1]} / {bw[2]} |")
    if ns.criteria:
        out += [""] + heldout_criteria(A, B, keys)
    print("\n".join(out))
    return 0


if __name__ == "__main__":
    sys.exit(main())
