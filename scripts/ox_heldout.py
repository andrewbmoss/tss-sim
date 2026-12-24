"""Score ox_pair and the pass-level decision on the second TOPIST sample (passes not used to design either).

    python scripts/ox_heldout.py --out runs/ox_heldout

The second sample is ``candidates_b.json`` (``scripts/fetch_topist_sample.py candidates2``): 32 runs of 5 consecutive listing entries
(22 s apart at Ottawa), chosen from the listing by position before any file was read.  Its TOPIST files are in
``spdf_topist/files_b``, their ionograms in ``spdf_topist/os2_b``.  The first sample (the 46 passes the methods were designed on) is
not touched.  A file is a *scored pass* when it passes the same quality filter as the first sample (``min_quality=2``) and has an
ionogram; the other ionograms of its run are tracked too, because the pass-level decision pools over them.

Three trackings of every ionogram, all with the census tracker settings: ``base`` (``ox_pair`` off), ``pair`` (``ox_pair`` on), and
``pooled`` (``ox_pass.track_runs``: the pair decision pooled over each run).  The score is the one of ``ox_jump_sort``: of TOPIST's
O samples, the share with a tracked O within a cell (``found``) and the share whose tracked sample is on TOPIST's X trace
(``on_x``).  No threshold or setting is chosen here.
"""

from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path

import numpy as np

from tss.data import cache, isis_os2
from tss.data import spdf_topist as tp
from tss.l3_signal import ox_pass
from tss.l3_signal.isis_tracking import track_ionogram
from tss.studies import wp6_scaled_f2 as sf
from tss.studies.isr_echo_census import TRACKER
from tss.studies.ox_jump_sort import topist_shares


def load(min_quality: int = 2, sample: str = "b") -> tuple[list[dict], list[str]]:
    d = cache.source_dir(tp.SOURCE)
    cand = json.loads((d / ("candidates_b.json" if sample == "b" else "candidates.json")).read_text())
    files_dir, os2_dir = d / ("files_b" if sample == "b" else "files"), d / ("os2_b" if sample == "b" else "os2")
    rows: list[dict] = []
    notes: list[str] = []
    for k, (_stn, _y, _m, name) in enumerate(cand):
        run = k // 5
        have = [os2_dir / n for n in tp.os2_names(name) if (os2_dir / n).exists()]
        row = {"name": name, "run": run, "os2": str(have[0]) if have else "", "scored": False}
        try:
            rec = tp.read_topist(files_dir / name)
            row["scored"] = bool(sf.selectable(rec, min_quality=min_quality)[0]) and bool(have)
            if row["scored"]:
                row["rec"] = rec
        except Exception as exc:  # noqa: BLE001 - a file the reader cannot take is counted, not hidden
            notes.append(f"{name}: {type(exc).__name__}: {str(exc)[:80]}")
        rows.append(row)
    return rows, notes


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", required=True)
    ap.add_argument("--sample", choices=("a", "b"), default="b", help="a: the 46 design passes, b: the second sample (default)")
    a = ap.parse_args(argv)
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    rows, notes = load(sample=a.sample)
    use = [r for r in rows if r["os2"]]
    ions = [isis_os2.read_os2(r["os2"]) for r in use]
    base = [track_ionogram(i, i.dipole_field, **TRACKER) for i in ions]
    pair = [track_ionogram(i, i.dipole_field, **{**TRACKER, "ox_pair": True}) for i in ions]
    pooled, runs = ox_pass.track_runs(ions, max_gap_s=ox_pass.MAX_GAP_S, **TRACKER)
    swap = [track_ionogram(i, i.dipole_field, **{**TRACKER, "ox_pair": True, "ox_pair_swap": True}) for i in ions]
    pooled_swap, _runs_swap = ox_pass.track_runs(ions, max_gap_s=ox_pass.MAX_GAP_S, **{**TRACKER, "ox_pair_swap": True})
    res_rows = []
    for k, r in enumerate(use):
        if not r["scored"]:
            continue
        rec = r["rec"]
        f_o, r_o = rec.o_trace_mhz_km
        f_x, r_x = rec.x_trace_mhz_km
        one = {"name": r["name"], "run": r["run"], "n_topist_o": int(f_o.size)}
        for tag, res in (("base", base[k]), ("pair", pair[k]), ("pooled", pooled[k]), ("swap", swap[k]), ("pooled_swap", pooled_swap[k])):
            sh = topist_shares(res.freq_hz, res.range_m, f_o, r_o, f_x, r_x)
            one[f"{tag}_found"] = sh["found"]
            one[f"{tag}_on_x"] = sh["on_x"]
        one["pair_decision"] = str(pair[k].info.get("ox_pair", {}).get("decision"))
        one["swapped_o"] = int(swap[k].info.get("ox_pair", {}).get("swapped_o", 0))
        one["swap_decision"] = str(swap[k].info.get("ox_pair", {}).get("decision"))
        one["pooled_decision"] = str(pooled[k].info.get("ox_pair", {}).get("decision"))
        res_rows.append(one)
    (out / "passes.json").write_text(json.dumps(res_rows, indent=1), encoding="utf-8")
    (out / "runs.json").write_text(json.dumps(runs, indent=1, default=str), encoding="utf-8")
    summ = summarise(rows, use, res_rows, runs, notes)
    (out / "summary.json").write_text(json.dumps(summ, indent=1), encoding="utf-8")
    print(json.dumps(summ, indent=1))
    return 0


def _stat(x: list[float]) -> dict[str, float]:
    v = np.asarray([a for a in x if math.isfinite(a)], dtype=float)
    return {"n": int(v.size), "mean": float(v.mean()) if v.size else float("nan"), "median": float(np.median(v)) if v.size else float("nan"),
            "q25": float(np.percentile(v, 25)) if v.size else float("nan")}


def _boot(d: list[float], n: int = 4000, seed: int = 1) -> list[float]:
    v = np.asarray(d, dtype=float)
    if v.size == 0:
        return [float("nan")] * 2
    g = np.random.default_rng(seed)
    m = [float(g.choice(v, v.size).mean()) for _ in range(n)]
    return [float(np.percentile(m, 2.5)), float(np.percentile(m, 97.5))]


def summarise(rows: list[dict], use: list[dict], res: list[dict], runs: list[dict], notes: list[str]) -> dict:
    s: dict = {"n_listed": len(rows), "n_with_ionogram": len(use), "n_scored_passes": len(res), "unreadable_topist": notes}
    for tag in ("base", "pair", "pooled", "swap", "pooled_swap"):
        s[tag] = {"found": _stat([r[f"{tag}_found"] for r in res]), "on_x": _stat([r[f"{tag}_on_x"] for r in res])}
    for a, b in (("pair", "base"), ("pooled", "base"), ("pooled", "pair"), ("swap", "base"), ("pooled_swap", "base"), ("pooled_swap", "swap")):
        d = [r[f"{a}_found"] - r[f"{b}_found"] for r in res]
        s[f"{a}_minus_{b}"] = {"mean": float(np.mean(d)) if d else float("nan"), "ci95": _boot(d),
                              "better": sum(x > 0.02 for x in d), "worse": sum(x < -0.02 for x in d), "same": sum(abs(x) <= 0.02 for x in d)}
    dec = [r for r in res if r["pair_decision"] not in ("kept_undecided", "kept_single_echo", "None")]
    s["pair_decided_passes"] = len(dec)
    s["pair_decided"] = {"base": _stat([r["base_found"] for r in dec]), "pair": _stat([r["pair_found"] for r in dec])}
    s["pair_undecided"] = {"base": _stat([r["base_found"] for r in res if r not in dec]), "pair": _stat([r["pair_found"] for r in res if r not in dec])}
    pdec = [r for r in res if r["pooled_decision"] not in ("kept_undecided", "kept_single_echo", "None")]
    s["pooled_decided_passes"] = len(pdec)
    s["pooled_decided"] = {"base": _stat([r["base_found"] for r in pdec]), "pooled": _stat([r["pooled_found"] for r in pdec])}
    sd = [r for r in res if r["swapped_o"] > 0]
    s["swap_changed_passes"] = len(sd)
    s["swap_changed"] = {"base": _stat([r["base_found"] for r in sd]), "swap": _stat([r["swap_found"] for r in sd])}
    s["swap_changed_on_x"] = {"base": _stat([r["base_on_x"] for r in sd]), "swap": _stat([r["swap_on_x"] for r in sd])}
    s["run_sizes"] = sorted(len(r["members"]) for r in runs)
    s["runs_deciding"] = sum(r.get("o_lower") is not None for r in runs)
    return s


if __name__ == "__main__":
    sys.exit(main())
