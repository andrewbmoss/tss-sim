"""Layer: scripts
WP: WP7
Claims: C2
Status: exploratory
Requirements: SCI-01

Tables for the chain test of ``cusp_end`` (2 January 2027): errors before and after, scenes fixed and harmed, and the peak flag on the new tracker.

    python scripts/hmf2_trace_chain_report.py --chain pinned=data/exploratory/hmf2_misses/chain_pinned_cusp_end.csv \\
        --chain fresh=data/exploratory/hmf2_misses/chain_fresh_cusp_end.csv --out data/exploratory/hmf2_misses/chain_report.md

"Before" is the stored pinned row of the same scene (a rerun with no change reproduces it exactly).  Weighted by the scene weights.  Exploratory.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from hmf2_miss_common import wrms  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
PINS = {"pinned": ROOT / "data" / "reference" / "wp7_p3_sweep_defaults2", "fresh": ROOT / "data" / "reference" / "wp7_p3_flag_fresh"}
RULES = ROOT / "data" / "exploratory" / "hmf2_misses" / "flag_rules_frozen.json"


def wmed(x: np.ndarray, w: np.ndarray) -> float:
    o = np.argsort(x)
    c = np.cumsum(w[o]) / w.sum()
    return float(x[o][min(np.searchsorted(c, 0.5), x.size - 1)])


def boot_rms(x: np.ndarray, w: np.ndarray, n: int = 1000, seed: int = 5) -> tuple[float, float]:
    rng = np.random.default_rng(seed)
    v = [wrms(x[i], w[i]) for i in (rng.integers(0, x.size, x.size) for _ in range(n))]
    return float(np.percentile(v, 2.5)), float(np.percentile(v, 97.5))


def old_flags(which: str) -> pd.DataFrame:
    from hmf2_miss_fresh_score import flagged_table

    rules = json.loads(RULES.read_text(encoding="utf-8"))
    runs = pd.read_csv(PINS[which] / "trade_space_runs.csv", low_memory=False)
    L = pd.read_csv(PINS[which] / "trade_space_levels.csv.gz", usecols=["cell", "run_id", "plasma_freq_hz"], low_memory=False)
    d = flagged_table(runs, L, rules)
    return d[["cell", "index", "combined@10"]].rename(columns={"combined@10": "old_flag"})


def load(which: str, path: Path) -> pd.DataFrame:
    d = pd.read_csv(path, low_memory=False)
    d["old_err_km"] = d.old_hmf2_error_m / 1e3
    d["new_err_km"] = pd.to_numeric(d.new_hmf2_error_m, errors="coerce") / 1e3
    d["old_fo"] = np.sqrt(1 + d.old_nmf2_error_fractional) - 1
    d["new_fo"] = np.sqrt(1 + pd.to_numeric(d.new_nmf2_error_fractional, errors="coerce")) - 1
    d["new_flag"] = d.new_peak_unreliable.astype(str).eq("True")
    d = d.merge(old_flags(which), on=["cell", "index"], how="left")
    d["half"] = np.where(d["index"] % 2 == 0, "A", "B")
    return d


def tables(d: pd.DataFrame, title: str) -> str:
    out = [f"## {title}: {len(d)} scenes (miss = |hmF2 error| over 50 km on the stored row)\n"]
    miss = d.old_err_km.abs() > 50
    big = d.old_err_km.abs() > 100
    rows = []
    for alt, g in [(500, d[d.alt_km == 500]), (700, d[d.alt_km == 700]), ("both", d)]:
        w = g.w.to_numpy()
        ok = g.new_err_km.notna().to_numpy()
        for tag, e in (("before", g.old_err_km.to_numpy()), ("after", g.new_err_km.to_numpy())):
            m = ok & np.isfinite(e)
            lo, hi = boot_rms(e[m], w[m])
            fo = (g.old_fo if tag == "before" else g.new_fo).to_numpy()[m]
            rows.append(f"| {alt} | {tag} | {int(m.sum())} | {wrms(e[m], w[m]):.1f} ({lo:.1f} to {hi:.1f}) | {wmed(np.abs(e[m]), w[m]):.2f} | "
                        f"{int((np.abs(e[m]) > 50).sum())} | {int((np.abs(e[m]) > 100).sum())} | {wrms(fo[np.isfinite(fo)], w[m][np.isfinite(fo)]) * 100:.2f} |")
    out.append("| altitude km | | scenes | hmF2 RMS km (95 % bootstrap) | median abs km | over 50 km | over 100 km | foF2 RMS % |\n|---|---|---|---|---|---|---|---|")
    out += rows
    dd = (d.new_err_km.abs() - d.old_err_km.abs())
    worse = (~miss) & (dd > 10)
    out.append("\nScenes fixed and harmed:\n")
    fixed50 = miss & (d.new_err_km.abs() < 50)
    out.append(f"* misses over 50 km brought under 50 km: {int(fixed50.sum())} of {int(miss.sum())}; under 20 km: {int((miss & (d.new_err_km.abs() < 20)).sum())}")
    out.append(f"* misses over 100 km brought under 50 km: {int((big & (d.new_err_km.abs() < 50)).sum())} of {int(big.sum())}")
    out.append(f"* misses made worse by over 10 km in absolute error: {int((miss & (dd > 10)).sum())}")
    gd = ~miss
    out.append(f"* good scenes ({int(gd.sum())}): unchanged (within 1 km) {int((gd & (dd.abs() < 1)).sum())}, better by over 10 km {int((gd & (dd < -10)).sum())}, "
               f"worse by over 10 km {int((gd & (dd > 10)).sum())}, by over 20 km {int((gd & (dd > 20)).sum())}, by over 50 km {int((gd & (dd > 50)).sum())}, "
               f"turned into a miss (over 50 km) {int((gd & (d.new_err_km.abs() > 50)).sum())}")
    if worse.any():
        x = dd[worse]
        out.append(f"* good scenes worse by over 10 km: median worsening {x.median():.0f} km, largest {x.max():.0f} km")
    lost = d.new_err_km.isna()
    out.append(f"* scenes with no peak estimate after the change: {int(lost.sum())} (before: 0)")
    out.append("\nBy half (tuning half A = even index, held-out half B = odd index):\n")
    out.append("| half | misses | fixed under 50 km | good | worse by over 10 km | RMS before | RMS after |\n|---|---|---|---|---|---|---|")
    for h, g in d.groupby("half"):
        mm = g.old_err_km.abs() > 50
        ddh = g.new_err_km.abs() - g.old_err_km.abs()
        w = g.w.to_numpy()
        m = g.new_err_km.notna().to_numpy()
        out.append(f"| {h} | {int(mm.sum())} | {int((mm & (g.new_err_km.abs() < 50)).sum())} | {int((~mm).sum())} | {int(((~mm) & (ddh > 10)).sum())} | "
                   f"{wrms(g.old_err_km.to_numpy()[m], w[m]):.1f} | {wrms(g.new_err_km.to_numpy()[m], w[m]):.1f} |")
    out.append("\nThe peak flag (combined rule, 10 % budget), before the change on the old tracker and after it on the new one (flag computed in the chain):\n")
    out.append("| altitude km | tracker | flagged | misses caught | good thrown away | hmF2 RMS of kept km | share kept |\n|---|---|---|---|---|---|---|")
    for alt, g in [(500, d[d.alt_km == 500]), (700, d[d.alt_km == 700]), ("both", d)]:
        for tag, ecol, fcol in (("old", "old_err_km", "old_flag"), ("new", "new_err_km", "new_flag")):
            m = g[ecol].notna() & g[fcol].notna()
            gg = g[m]
            e = gg[ecol].to_numpy()
            w = gg.w.to_numpy()
            fl = gg[fcol].astype(bool).to_numpy()
            ms = np.abs(e) > 50
            caught = w[ms & fl].sum() / max(w[ms].sum(), 1e-12)
            lost_ = w[~ms & fl].sum() / max(w[~ms].sum(), 1e-12)
            keep = ~fl
            out.append(f"| {alt} | {tag} | {w[fl].sum() / w.sum() * 100:.1f} % | {caught * 100:.1f} % of {int(ms.sum())} | {lost_ * 100:.1f} % | "
                       f"{wrms(e[keep], w[keep]):.1f} | {w[keep].sum() / w.sum() * 100:.1f} % |")
    return "\n".join(out) + "\n"


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--chain", action="append", required=True, help="name=path of a chain CSV (pinned or fresh)")
    ap.add_argument("--out", type=Path, required=True)
    a = ap.parse_args(argv)
    text = ["# cusp_end, chain test\n"]
    for item in a.chain:
        name, p = item.split("=", 1)
        text.append(tables(load(name, Path(p)), name))
    a.out.write_text("\n".join(text), encoding="utf-8")
    print(f"wrote {a.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
