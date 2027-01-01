"""Layer: scripts
WP: WP2, WP7
Claims: C2
Status: exploratory
Requirements: SCI-01

The skywave scoring of ``topside_bottomside_link_sim`` again, with the flagged profiles left out (1 January 2027).

    python scripts/hmf2_miss_link_gate.py --scenes data/exploratory/hmf2_misses/fresh_scenes.csv --tag fresh --out data/exploratory/hmf2_misses

The truths, the references, the oracle and the random draws are those of ``topside_bottomside_link_sim`` (same seed, ``n_pairs`` 3): each truth
gets three (foF2, hmF2) error pairs from each configuration's pool.  The pool here is the scene table of ``hmf2_miss_fresh_score.py`` (the fresh
draw, or the pinned sweep).  A pair whose scene is flagged by a rule is not used: the truth keeps the reference ionosphere, as the existing
reported-sigma gate does.  Scenarios per configuration: no gate, the reported hmF2 sigma at most 20 km (the existing gate), and the five
fixed flag rules.  Only the gate differs between scenarios, so they are paired.  Needs MATLAB and PHaRLAP for the update profiles (about 2 minutes).
Nothing is written to a pin.  Outputs: ``link_gate_<tag>.json`` and ``link_gate_<tag>.md`` in ``--out``.
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))

RULES = ["bound", "cusp_rms@10", "cusp_rms@20", "combined@10", "combined@20"]
RANGES = [1000.0, 2000.0, 3000.0]
SEED = 20261231
N_PAIRS = 3


def pool_of(sc: pd.DataFrame, alt: int) -> dict[str, Any]:
    s = sc[sc.alt_km == alt].reset_index(drop=True)
    w = s.w.to_numpy(float)
    return {"weight": w / w.sum(), "delivered": np.ones(len(s), bool), "dfof2_pct": 100.0 * s.fo_err_frac.to_numpy(float),
            "dhmf2_km": s.hm_err_km.to_numpy(float), "sigma_km": s.hmf2_sigma_m.to_numpy(float) / 1e3, "n_scenes": len(s),
            "flag": {r: s[r].to_numpy(bool) for r in RULES}}


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--scenes", type=Path, required=True)
    ap.add_argument("--tag", required=True)
    ap.add_argument("--out", type=Path, default=Path("data/exploratory/hmf2_misses"))
    ap.add_argument("--workers", type=int, default=6)
    ap.add_argument("--generate", action="store_true", help="make the IRI profiles with MATLAB (needed the first time)")
    a = ap.parse_args(argv)
    from tss.config import repo_root
    from tss.studies.topside_bottomside_link import (
        METRICS,
        read_mat,
        read_rows,
        run_matlab,
        score_task,
        write_rows,
    )
    from tss.studies.topside_bottomside_link_sim import summarise

    root = repo_root()
    pin = root / "data" / "reference" / "topside_bottomside_link"
    bridge = root / "data" / "bridge"
    (bridge / "python").mkdir(parents=True, exist_ok=True)
    (bridge / "matlab").mkdir(parents=True, exist_ok=True)
    sc = pd.read_csv(a.scenes)
    pools = {f"{alt}:10": pool_of(sc, alt) for alt in (500, 700)}
    t0 = time.time()
    truths = read_rows(pin / "link_truths.csv")
    tid = {int(t["truth_id"]) for t in truths}
    cases = np.loadtxt(pin / "link_cases.csv", delimiter=",", skiprows=1)
    header = (pin / "link_cases.csv").read_text(encoding="utf-8").splitlines()[0]
    by_id = {int(r[0]): r for r in cases}
    rng = np.random.default_rng(SEED)
    rows_b = [by_id[i] for i in sorted(tid)]
    meta: dict[int, dict[str, Any]] = {}
    nid = 10_000_000
    for i in sorted(tid):
        t = by_id[i]
        for c, pool in pools.items():
            for k in range(N_PAIRS):
                j = int(rng.choice(pool["weight"].size, p=pool["weight"]))
                nid += 1
                row = t.copy()
                row[0] = nid
                fo_t, hm_t = float(t[9]), float(t[10])
                row[9] = float(np.clip(fo_t * (1.0 + pool["dfof2_pct"][j] / 100.0), 1.0, 30.0))
                row[10] = float(np.clip(hm_t + pool["dhmf2_km"][j], 150.0, 700.0))
                row[11:] = np.nan
                row[13:16] = (0, 0, 0)
                rows_b.append(row)
                meta[nid] = {"truth_id": i, "config": c, "pair": k, "delivered": True, "dfof2_pct": float(pool["dfof2_pct"][j]),
                             "dhmf2_km": float(pool["dhmf2_km"][j]), "sigma_km": float(pool["sigma_km"][j]),
                             **{f"flag_{r}": bool(pool["flag"][r][j]) for r in RULES}}
    tag = f"tbl_gate_{a.tag}_{SEED}_{len(tid)}_{N_PAIRS}"
    cases_b = bridge / "python" / f"{tag}_cases.csv"
    np.savetxt(cases_b, np.array(rows_b, dtype=float), delimiter=",", header=header, comments="", fmt="%.10g")
    mat_b = bridge / "matlab" / f"{tag}_cases.mat"
    run_matlab(cases_b, mat_b, generate=a.generate, root=root)
    prof = read_mat(mat_b)
    if np.any(prof["extra"][:, 5] == 1):
        raise RuntimeError(f"{int((prof['extra'][:, 5] == 1).sum())} case profiles failed in IRI")
    ne_of = {int(i): prof["ne"][k] for k, i in enumerate(prof["id"])}
    alt = prof["alt"]
    by_truth: dict[int, list[int]] = {}
    for i, m in meta.items():
        by_truth.setdefault(m["truth_id"], []).append(i)
    tasks = [({"truth_id": t_id}, alt, ne_of[t_id], [(f"u{u}", ne_of[u]) for u in ups], RANGES, 0.85) for t_id, ups in by_truth.items()]
    with ProcessPoolExecutor(max_workers=max(1, a.workers)) as ex:
        scored = [r for part in ex.map(score_task, tasks, chunksize=4) for r in part]
    pin_rows = read_rows(pin / "link_rows.csv")
    keep = {"reference", "upd_f0_h0"}
    base_rows = [r for r in pin_rows if r["scenario"] in keep and int(r["truth_id"]) in tid]
    ref_by = {(int(r["truth_id"]), r["range_km"]): r for r in base_rows if r["scenario"] == "reference"}
    got = {(int(r["scenario"][1:]), r["range_km"]): r for r in scored}
    gates = {"nogate": lambda m: True, "sigma20": lambda m: m["sigma_km"] <= 20.0, **{r: (lambda m, r=r: not m[f"flag_{r}"]) for r in RULES}}
    derived = []
    for u, m in meta.items():
        for d in RANGES:
            ref = ref_by.get((m["truth_id"], d))
            if ref is None:
                continue
            for g, ok in gates.items():
                use = ok(m) and (u, d) in got
                derived.append({**(got[(u, d)] if use else ref), "scenario": f"sim_{m['config']}|{g}"})
    rows = [{k: r[k] for k in ("truth_id", "scenario", "range_km", *METRICS, "miss_el", "miss_delay", "miss_plan")} for r in [*base_rows, *derived]]
    write_rows(a.out / f"link_gate_{a.tag}_rows.csv", rows, list(rows[0]))
    summ = summarise(rows, [], {}, RANGES)
    kept = {c: {g: float(np.mean([gates[g](m) for m in meta.values() if m["config"] == c])) for g in gates} for c in pools}
    (a.out / f"link_gate_{a.tag}.json").write_text(json.dumps({"summary": summ, "unflagged_share": kept, "seconds": time.time() - t0}, indent=1, default=str), encoding="utf-8")
    lines = [f"# link re-scoring with the flagged profiles left out ({a.tag}; simulated)", ""]
    for d in (1000, 2000, 3000):
        lines += [f"RMS error at {d} km (a flagged or gated-out profile leaves the reference ionosphere):", "",
                  "| scenario | share of profiles used | MUF % | skip km | registration (elevation) km | registration (delay) km | pointing km |", "|---|---|---|---|---|---|---|"]
        for s in ["reference", *[x for x in sorted(summ["by_scenario"]) if x != "reference"]]:
            if s not in summ["by_scenario"]:
                continue
            b = summ["by_scenario"][s][f"{d}"]
            c, g = (s[4:].split("|") + [""])[:2] if s.startswith("sim_") else ("", "")
            used = f"{kept[c][g]:.2f}" if c in kept and g in kept[c] else ""
            lines.append(f"| {s} | {used} | {b['muf_pct']['rms']:.1f} | {b['skip_km']['rms']:.0f} | {b['reg_el_km']['rms']:.0f} | {b['reg_delay_km']['rms']:.0f} | {b['plan_km']['rms']:.0f} |")
        lines.append("")
    (a.out / f"link_gate_{a.tag}.md").write_text("\n".join(lines), encoding="utf-8")
    print("\n".join(lines))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
