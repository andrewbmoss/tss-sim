"""Score the re-baseline's tracker candidates and apply the rule fixed before the runs.

Layer: scripts
WP: WP5
Claims: C2
Status: exploratory scoring; the pinned run follows the freeze
Requirements: SCI-05, SCI-07

The candidates, the rule and the screening are those of section 3.1 of the Dissertation's
``Plans/WP5_rebaseline_plan.md``, written before any candidate was run.  Every candidate runs on the new simulator
(``simulator_preset: rebaseline``) with ``ionogram_doppler: correct``; the depletion screen and uncertainty are off.
The configurations are those of the pinned M2 folders, which are read and not written.

    python scripts/score_tracker_candidates.py screen results/tracker_choice
    python scripts/score_tracker_candidates.py full results/tracker_choice --candidates unchanged,per_gap
    python scripts/score_tracker_candidates.py report results/tracker_choice

``screen`` runs every candidate on the 60 Chapman runs and on 200 ISIS-1 records (seed 1), clutter on and off
(about 8 min a candidate on 18 workers).  ``full`` runs the named candidates on all 7,790 records (about 4.1 h each).
Both resume from the rows already written.

The second round (larger rise limits, section 8.1 of the plan) adds ``--second``: ``screen`` then runs
``relaxed070_low``, ``relaxed080_low`` and ``unbounded_low`` only, and ``report`` applies the second round's choice.
The comparators (``unchanged``, ``unchanged_low``, ``relaxed060_low``) are the rows of the first round, copied into the
new folder.
"""

from __future__ import annotations

import argparse
import copy
import csv
import json
import math
import os
import sys
import time
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path

import numpy as np

REPO = Path(__file__).resolve().parents[1]
QUALITIES = [4, 5, 6, 7, 8, 9]
SAMPLE, SAMPLE_SEED = 200, 1
MOST_SURVIVORS = 4
PASSING = ("goal", "threshold")


def _candidates() -> dict[str, dict]:
    base = {"unchanged": {}}
    for f in (0.40, 0.45, 0.50, 0.60):
        base[f"relaxed{round(100 * f):03d}"] = {"rise_relaxed": True, "up_frac_relaxed": f}
    base["per_gap"] = {"rise_per_gap": True}
    base["guarded"] = {"rise_per_gap": True, "rise_per_gap_most": 2}
    base["both"] = {"rise_relaxed": True, "up_frac_relaxed": 0.45, "rise_per_gap": True}
    return {**base, **{f"{name}_low": {**tracker, "preset": "low_start"} for name, tracker in base.items()}}


CANDIDATES = _candidates()
FIRST_ROUND = list(CANDIDATES)

# The second round (15 December 2026, section 8.1 of the plan): larger rise limits, declared before it ran.  The two
# fractions are the grid; ``unbounded_low`` has no rise limit at all (a rise of the whole 1.05 Mm search range in one
# step) and is a bound on what the limit can give.  The scoring is that of the first round, but the comparator of the
# screening is ``unchanged_low`` and at most two go on.
ROUND_TWO = {
    "relaxed070_low": {"rise_relaxed": True, "up_frac_relaxed": 0.70, "preset": "low_start"},
    "relaxed080_low": {"rise_relaxed": True, "up_frac_relaxed": 0.80, "preset": "low_start"},
    "unbounded_low": {"up_max_m": 1.05e6, "up_cap_m": 1.05e6, "preset": "low_start"},
}
CANDIDATES.update(ROUND_TWO)
MOST_SURVIVORS_SECOND = 2
SECOND_PICK_AMONG = [*ROUND_TWO, "relaxed060_low"]
SECOND_EDGE = ("relaxed080_low", "unbounded_low")


def candidate_config(folder: str, name: str) -> dict:
    """The configuration of a pinned folder, on the new simulator, with the candidate's tracker."""
    from tss.config import apply_simulator_preset

    cfg = json.loads((REPO / "data" / "reference" / folder / "manifest.json").read_text(encoding="utf-8"))["config"]
    cfg = apply_simulator_preset(cfg, "rebaseline")
    l3 = cfg["tiers"].get("l3") or "baseline"
    l3 = {"name": l3} if isinstance(l3, str) else copy.deepcopy(dict(l3))
    l3["ionogram_doppler"] = "correct"
    # The candidates are stated against the tracker of before the freeze of 15 December 2026, so those without a
    # preset of their own name it.
    l3["tracker"] = {"preset": "pre_freeze", **dict(l3.get("tracker") or {}), **CANDIDATES[name]}
    cfg["tiers"] = {**cfg["tiers"], "l3": l3}
    cfg.get("isis1_retrieval", {}).pop("checkpoint", None)
    return cfg


# -- the runs (in workers) -----------------------------------------------------

_STATES: dict[str, dict] = {}
_RECORDS: list = []


def _isis_state(name: str) -> dict:
    """``isis1_retrieval``'s worker state for a candidate; the records are read once."""
    from tss.config import load_yaml, resolve_path
    from tss.pipeline import build_tiers
    from tss.studies import isis1_retrieval as s
    from tss.studies import wp4_campaign as w

    if name not in _STATES:
        if not _RECORDS:
            _RECORDS.extend(s.select_records(QUALITIES, None))
        cfg = candidate_config("wp6_default_m2_isis1", name)
        opts = {**s.DEFAULTS, **dict(cfg.get("isis1_retrieval", {}) or {})}
        conf = str(opts["configuration"])
        _STATES[name] = {"config": cfg, "records": _RECORDS, "configuration": conf,
                         "shared": build_tiers({k: v for k, v in cfg["tiers"].items() if k not in ("l0", "l2")}),
                         "clutter": {"on": w._clutter_for(cfg, "on"), "off": None},
                         "conf": load_yaml(resolve_path(conf, subdir="configurations"))}
    return _STATES[name]


def run_job(job: tuple) -> dict:
    """``(name, "isis", index, clutter)`` or ``(name, "chapman", profile, seed, clutter)``."""
    name, kind = job[0], job[1]
    if kind == "isis":
        from tss.studies import isis1_retrieval as s

        s._STATE.clear()
        s._STATE.update(_isis_state(name))
        row = s.run_record(job[2], job[3])
    else:
        from tss.pipeline import build_tiers
        from tss.studies import wp4_campaign as w

        profile, seed, clutter = job[2:]
        cfg = candidate_config(f"wp6_default_m2_chapman_{clutter}", name)
        shared = build_tiers({k: v for k, v in cfg["tiers"].items() if k not in ("l0", "l2")})
        try:
            row = w.run_one(profile, seed, config=cfg, configuration="leo_500km_single",
                            clutter=w._clutter_for(cfg, clutter), shared=shared)
        except Exception as exc:  # noqa: BLE001  (a run that fails is reported, not dropped)
            row = {"error": f"{type(exc).__name__}: {str(exc)[:200]}"}
    keep = {k: v for k, v in row.items() if isinstance(v, (bool, int, float, str))}
    return {"job": list(job), "row": keep}


def chapman_runs() -> list[tuple[str, int, str]]:
    out = []
    for clutter in ("on", "off"):
        path = REPO / "data" / "reference" / f"wp6_default_m2_chapman_{clutter}" / "wp4_campaign_runs.csv"
        with open(path, encoding="utf-8") as fh:
            out += [(r["profile"], int(r["seed"]), clutter) for r in csv.DictReader(fh)]
    return out


def record_indices(stage: str) -> list[int]:
    from tss.studies import isis1_retrieval as s

    n = len(s.select_records(QUALITIES, None))
    if stage == "full":
        return list(range(n))
    rng = np.random.default_rng(SAMPLE_SEED)
    return sorted(int(i) for i in rng.choice(n, min(SAMPLE, n), replace=False))


def run_stage(stage: str, out: Path, names: list[str], workers: int, records: list[int] | None = None) -> None:
    indices = record_indices(stage) if records is None else records
    for name in names:
        path = out / stage / f"{name}.jsonl"
        path.parent.mkdir(parents=True, exist_ok=True)
        done = {tuple(json.loads(line)["job"]) for line in path.read_text(encoding="utf-8").splitlines()} \
            if path.exists() else set()
        jobs = [(name, "chapman", *run) for run in chapman_runs()]
        jobs += [(name, "isis", i, c) for i in indices for c in ("on", "off")]
        jobs = [j for j in jobs if j not in done]
        t0 = time.perf_counter()
        with open(path, "a", encoding="utf-8") as fh, ProcessPoolExecutor(max_workers=workers) as ex:
            for n, fut in enumerate(as_completed([ex.submit(run_job, j) for j in jobs]), 1):
                fh.write(json.dumps(fut.result()) + "\n")
                fh.flush()
                if n % 500 == 0:
                    print(f"{name}: {n}/{len(jobs)} after {(time.perf_counter() - t0) / 60:.1f} min", flush=True)
        print(f"{name}: {len(jobs)} runs in {(time.perf_counter() - t0) / 60:.1f} min", flush=True)


# -- the rule ------------------------------------------------------------------

def _rows(path: Path) -> dict[tuple, dict]:
    out = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        rec = json.loads(line)
        out[tuple(rec["job"][1:])] = rec["row"]
    return out


def chapman_violations(rows: dict, unchanged: dict) -> list[str]:
    """Rule (a): runs where SCI-05 or SCI-07 passed with the unchanged tracker and does not with the candidate."""
    bad = []
    for key, base in unchanged.items():
        if key[0] != "chapman":
            continue
        row = rows.get(key, {})
        for k in ("sci05_verdict", "sci07_verdict"):
            if base.get(k) in PASSING and row.get(k) not in PASSING:
                bad.append(f"{key[1]} seed {key[2]} clutter {key[3]}: {k[:5]} {base.get(k)} -> {row.get(k)}")
    return bad


def simulator_moves(unchanged: dict) -> list[str]:
    """Pinned Chapman passes that the new simulator alone (the unchanged tracker) loses; reported, not part of (a)."""
    pinned = {}
    for clutter in ("on", "off"):
        path = REPO / "data" / "reference" / f"wp6_default_m2_chapman_{clutter}" / "wp4_campaign_runs.csv"
        with open(path, encoding="utf-8") as fh:
            for r in csv.DictReader(fh):
                pinned[("chapman", r["profile"], int(r["seed"]), clutter)] = r
    return chapman_violations(unchanged, pinned)


def isis_passes(row: dict) -> bool:
    return row.get("sci05_span_verdict") in PASSING and row.get("sci07_span_verdict") in PASSING


def _reach(row: dict) -> float:
    v = float(row.get("span_reached", 0.0) or 0.0)
    return v if math.isfinite(v) else 0.0


def score(rows: dict, unchanged: dict) -> dict:
    """Rule (b) and (c), over the ISIS-1 runs of ``unchanged``."""
    keys = [k for k in unchanged if k[0] == "isis"]
    missing = sum(k not in rows for k in keys)
    lost = sum(max(0.0, _reach(unchanged[k]) - _reach(rows.get(k, {})))
               * (float(unchanged[k]["sat_alt_km"]) - float(unchanged[k]["h_low_km"])) for k in keys)
    return {"runs": len(keys), "missing": missing, "passes": sum(isis_passes(rows.get(k, {})) for k in keys),
            "errors": sum(bool(rows.get(k, {}).get("error")) for k in keys), "lost_km": lost,
            "violations": chapman_violations(rows, unchanged)}


def order(scores: dict[str, dict], among: list[str] | None = None) -> list[str]:
    """The candidates that meet (a), most passes first, then the smaller loss; ``among`` limits who is ranked."""
    ok = [n for n, s in scores.items() if not s["violations"] and not s["missing"] and (among is None or n in among)]
    return sorted(ok, key=lambda n: (-scores[n]["passes"], scores[n]["lost_km"]))


def survivors(scores: dict[str, dict], second: bool = False) -> list[str]:
    """Those that go from the screening sample to all of ISIS-1 (the unchanged tracker runs there anyway).

    First round: no fewer sample passes than the unchanged tracker, at most four.  Second round: only the new
    candidates, no fewer than ``unchanged_low`` (the sample cannot resolve differences of a few runs, so it guards
    against a clearly worse candidate and nothing more), at most two.
    """
    if second:
        floor = scores["unchanged_low"]["passes"]
        return [n for n in order(scores, list(ROUND_TWO)) if scores[n]["passes"] >= floor][:MOST_SURVIVORS_SECOND]
    floor = scores["unchanged"]["passes"]
    return [n for n in order(scores) if n != "unchanged" and scores[n]["passes"] >= floor][:MOST_SURVIVORS]


def report(out: Path, second: bool = False) -> str:
    lines = []
    for stage in ("screen", "full"):
        folder = out / stage
        if not (folder / "unchanged.jsonl").exists():
            continue
        unchanged = _rows(folder / "unchanged.jsonl")
        scores = {p.stem: score(_rows(p), unchanged) for p in sorted(folder.glob("*.jsonl"))}
        lines += [f"## {stage}", "", "| candidate | ISIS-1 runs passing both | of | errors | missing | coverage lost (km) "
                  "| Chapman verdicts lost |", "|---|---|---|---|---|---|---|"]
        for n, s in sorted(scores.items(), key=lambda kv: (-kv[1]["passes"], kv[1]["lost_km"])):
            lines.append(f"| {n} | {s['passes']} | {s['runs']} | {s['errors']} | {s['missing']} | {s['lost_km']:.0f} "
                         f"| {len(s['violations'])} |")
        lines.append("")
        moved = simulator_moves(unchanged)
        lines.append(f"Pinned Chapman verdicts the new simulator alone loses: {len(moved)}"
                     + (": " + "; ".join(moved[:8]) if moved else ""))
        lines.append("")
        for n, s in scores.items():
            if s["violations"]:
                lines.append(f"* {n}: " + "; ".join(s["violations"][:8]) + ("; ..." if len(s["violations"]) > 8 else ""))
        if stage == "screen":
            lines += ["", f"Go on to all of ISIS-1: {', '.join(survivors(scores, second)) or 'none'}", ""]
        elif second:
            ranked = order(scores, SECOND_PICK_AMONG)
            pick = ranked[0] if ranked else "none"
            lines += ["", f"By the rule, among the new candidates and relaxed060_low: {pick}", ""]
            if pick in SECOND_EDGE:
                lines += [f"The best sits at the edge of the new range ({pick}).  The range was not extended.", ""]
        else:
            lines += ["", f"By the rule: {order(scores)[0] if order(scores) else 'none'}", ""]
    text = "\n".join(lines) + "\n"
    (out / "choice.md").write_text(text, encoding="utf-8", newline="\n")
    return text


def main(argv: list[str] | None = None) -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("stage", choices=("screen", "full", "report"))
    ap.add_argument("out", type=Path)
    ap.add_argument("--candidates", default="", help="comma separated; screen takes all by default")
    ap.add_argument("--workers", type=int, default=max((os.cpu_count() or 2) - 2, 1))
    ap.add_argument("--records", default="", help="comma separated record indices, for a quick check")
    ap.add_argument("--second", action="store_true", help="the second round: its candidates and its choice")
    a = ap.parse_args(argv)
    if a.stage != "report":
        every = list(ROUND_TWO) if a.second else FIRST_ROUND
        names = [n for n in a.candidates.split(",") if n] or (every if a.stage == "screen" else [])
        unknown = [n for n in names if n not in CANDIDATES]
        if unknown or not names:
            sys.exit(f"name candidates from: {', '.join(CANDIDATES)}" + (f" (not {unknown})" if unknown else ""))
        if "unchanged" in names:
            names = ["unchanged", *[n for n in names if n != "unchanged"]]
        records = [int(i) for i in a.records.split(",") if i] or None
        run_stage(a.stage, a.out, names, a.workers, records)
    print(report(a.out, a.second))


if __name__ == "__main__":
    main()
