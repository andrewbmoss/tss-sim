"""The false alarm rate of the depletion screen on ISIS-1.

Layer: scripts
WP: WP5
Claims: C2
Status: implemented
Requirements: SCI-05, SCI-07, SCI-09

Every ISIS-1 record is simulated as a single N(h) with no depletion in it, so every flag the screen raises here is a
false alarm on a measured profile shape.  Each record is run once through the chain with the frozen tracker, the
re-baseline simulator and ``ionogram_doppler: correct`` (the configuration of ``relaxed060_low`` in
``score_tracker_candidates.py``), with the screen off.  The screen is then applied to that run's own ionogram and
profile, on the second reading as :class:`tss.pipeline.Pipeline` applies it, and on the tracker's trace for comparison.
One run therefore gives the scores with the screen off and on.

Fixed before the full run:

* The false alarm rate is the share flagged by the second reading among the runs that yield a profile, over all records
  and both clutter settings.  Each clutter setting is reported beside it.
* The plan's condition for turning the screen on is that this rate is not above 5 %.
* Intervals are 95 %, from a bootstrap over records, since the two clutter settings of a record are not independent.

    python scripts/score_depletion_isis.py run results/depletion_isis --sample 150
    python scripts/score_depletion_isis.py run results/depletion_isis
    python scripts/score_depletion_isis.py report results/depletion_isis

``run`` resumes from the rows already written.
"""

from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import math
import os
import subprocess
import time
import warnings
from collections.abc import Callable, Mapping, Sequence
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path
from typing import Any

import numpy as np

REPO = Path(__file__).resolve().parents[1]
CANDIDATE = "relaxed060_low"
PINNED = REPO / "data" / "reference" / "wp5_tracker_choice_full_relaxed060_low" / "relaxed060_low.jsonl.gz"
CLUTTER = ("on", "off")
PASSING = ("goal", "threshold")
FA_LIMIT = 0.05
SAMPLE_SEED = 1
BOOTSTRAP = 4000

_tracker_script: Any = None


def tracker_script() -> Any:
    """``score_tracker_candidates``, for the configuration and the worker state the tracker was scored with."""
    global _tracker_script
    if _tracker_script is None:
        spec = importlib.util.spec_from_file_location("score_tracker_candidates", REPO / "scripts" / "score_tracker_candidates.py")
        _tracker_script = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(_tracker_script)
    return _tracker_script


# -- the runs (in workers) -----------------------------------------------------


def screen_row(res: Any, l3: Any, platform: Any, h_low_m: float, sat_alt_m: float, prof: Any) -> dict[str, Any]:
    """What the screen does to one run: flags, levels withheld and the span scores of what is left."""
    from tss.l3_signal import second_reading
    from tss.l4_retrieval.depletion import screen_depletion
    from tss.studies import isis1_retrieval as s

    profile, ionogram = res.retrieved, res.ionogram
    flags = profile.flags or {}
    has_profile = not flags.get("no_trace") and np.size(profile.alt_m) > 0
    out: dict[str, Any] = {"has_profile": bool(has_profile), "levels": int(np.size(profile.alt_m))}
    screened = {"trace": screen_depletion(profile, ionogram)}
    if flags.get("no_trace"):
        screened["second"] = screen_depletion(profile, ionogram)
    else:
        reading = second_reading.second_reading(l3, res.signal, platform, ionogram, f0_hz=flags.get("start_plasma_hz"))
        screened["second"] = screen_depletion(profile, ionogram, reading=reading, **second_reading.load_model()["signatures"])
    for who, got in screened.items():
        record = (got.flags or {}).get("depletion") or {}
        _, reach = s.span_measures(got, prof)
        s05, s07 = s.span_scores(got, res.truth, h_low_m, sat_alt_m)
        out.update({f"{who}_flagged": bool(record.get("detected")),
                    f"{who}_signatures": "+".join(record.get("signatures", [])),
                    f"{who}_withheld": int(record.get("withheld_levels", 0)),
                    f"{who}_span_reached": reach,
                    f"{who}_sci05_span": s05, f"{who}_sci05_span_verdict": s.verdict(s05, s.SCI05),
                    f"{who}_sci07_span_m": s07, f"{who}_sci07_span_verdict": s.verdict(s07, s.SCI07_M)})
    return out


def run_job(job: tuple[int, str]) -> dict[str, Any]:
    """One record and clutter setting: the chain with the screen off, then the screen on its output."""
    warnings.filterwarnings("ignore", category=RuntimeWarning)
    from tss.pipeline import Pipeline
    from tss.studies import isis1_retrieval as s

    index, clutter = job
    s._STATE.clear()
    s._STATE.update(tracker_script()._isis_state(CANDIDATE))
    caught: dict[str, Any] = {}
    plain = Pipeline.run_configuration

    def keeping(self: Any, *args: Any, **kwargs: Any) -> Any:
        caught["l3"], caught["platform"] = self.tiers["l3"], kwargs["platform"]
        caught["res"] = plain(self, *args, **kwargs)
        return caught["res"]

    Pipeline.run_configuration = keeping
    try:
        row = s.run_record(index, clutter)
    finally:
        Pipeline.run_configuration = plain
    prof = s._STATE["records"][index]
    row["lt_hour"] = (getattr(prof, "extra", {}) or {}).get("lt_hour")
    if not row.get("error"):
        try:
            row.update(screen_row(caught["res"], caught["l3"], caught["platform"], row["h_low_km"] * 1e3,
                                  row["sat_alt_km"] * 1e3, prof))
        except Exception as exc:  # noqa: BLE001  (a run that fails is reported, not dropped)
            row["error"] = f"screen: {type(exc).__name__}: {str(exc)[:200]}"
    keep = {k: v for k, v in row.items() if isinstance(v, (bool, int, float, str))}
    return {"job": [index, clutter], "row": keep}


def provenance() -> dict[str, Any]:
    def git(*args: str) -> str:
        return subprocess.run(["git", *args], cwd=REPO, capture_output=True, text=True, check=True).stdout.strip()

    reader = (REPO / "config" / "depletion" / "reader.json").read_bytes().replace(b"\r\n", b"\n")
    config = tracker_script().candidate_config("wp6_default_m2_isis1", CANDIDATE)
    return {"commit": git("rev-parse", "HEAD"), "dirty": bool(git("status", "--porcelain")),
            "reader_sha256": hashlib.sha256(reader).hexdigest(), "config": config}


def run(out: Path, workers: int, sample: int | None) -> None:
    from tss.studies import isis1_retrieval as s

    n = len(s.select_records(tracker_script().QUALITIES, None))
    if not n:
        raise SystemExit("no ISIS-1 records: set TSS_ISIS_NE")
    indices = list(range(n)) if not sample else sorted(int(i) for i in np.random.default_rng(SAMPLE_SEED).choice(n, sample, replace=False))
    out.mkdir(parents=True, exist_ok=True)
    manifest = out / "manifest.json"
    now = provenance()
    if manifest.exists():
        if json.loads(manifest.read_text(encoding="utf-8"))["commit"] != now["commit"]:
            raise SystemExit("this folder was started from another commit")
    else:
        manifest.write_text(json.dumps(now, indent=1) + "\n", encoding="utf-8", newline="\n")
    path = out / "rows.jsonl"
    done = {tuple(json.loads(line)["job"]) for line in path.read_text(encoding="utf-8").splitlines()} if path.exists() else set()
    jobs = [(i, c) for i in indices for c in CLUTTER if (i, c) not in done]
    t0 = time.perf_counter()
    print(f"{time.ctime()} {len(jobs)} runs to do, {len(done)} already written, {workers} workers", flush=True)
    with open(path, "a", encoding="utf-8") as fh, ProcessPoolExecutor(max_workers=workers) as ex:
        for k, fut in enumerate(as_completed([ex.submit(run_job, j) for j in jobs]), 1):
            fh.write(json.dumps(fut.result()) + "\n")
            fh.flush()
            if k % 500 == 0:
                print(f"{time.ctime()} {k}/{len(jobs)} after {(time.perf_counter() - t0) / 60:.1f} min", flush=True)
    print(f"{time.ctime()} {len(jobs)} runs in {(time.perf_counter() - t0) / 60:.1f} min", flush=True)


# -- the report ----------------------------------------------------------------


def rate(rows: Sequence[Mapping[str, Any]], hit: Callable[[Mapping[str, Any]], bool]) -> dict[str, Any]:
    """The share of ``rows`` for which ``hit`` holds, with a 95 % interval from a bootstrap over records."""
    by: dict[int, list[int]] = {}
    for r in rows:
        k = by.setdefault(int(r["index"]), [0, 0])
        k[0] += bool(hit(r))
        k[1] += 1
    if not by:
        return {"k": 0, "n": 0, "records": 0, "rate": math.nan, "lo": math.nan, "hi": math.nan}
    counts = np.array(list(by.values()), dtype=float)
    k, n = counts.sum(0)
    rng = np.random.default_rng(0)
    shares = np.empty(BOOTSTRAP)
    for b in range(BOOTSTRAP):
        got = counts[rng.integers(0, len(counts), len(counts))].sum(0)
        shares[b] = got[0] / got[1]
    lo, hi = np.percentile(shares, [2.5, 97.5])
    return {"k": int(k), "n": int(n), "records": len(by), "rate": float(k / n), "lo": float(lo), "hi": float(hi)}


def groups(rows: Sequence[Mapping[str, Any]]) -> list[tuple[str, list[Mapping[str, Any]]]]:
    """All runs, then the runs by clutter, latitude, day or night, solar activity and f_N at the spacecraft."""
    out: list[tuple[str, list[Mapping[str, Any]]]] = [("all", list(rows))]
    out += [(f"clutter {c}", [r for r in rows if r["clutter"] == c]) for c in CLUTTER]
    for part, names in ((0, ("low", "mid", "high")), (1, ("day", "night")), (2, ("high_sun", "low_sun"))):
        labels = {"low": "low latitude", "mid": "mid latitude", "high": "high latitude", "high_sun": "high solar activity",
                  "low_sun": "low solar activity"}
        out += [(labels.get(x, x), [r for r in rows if str(r["stratum"]).split("/")[part] == x]) for x in names]
    bands = sorted({str(r.get("fn_band")) for r in rows if r.get("fn_band")}, key=lambda b: float(b.strip(">= ").split("-")[0].split()[0]))
    out += [(f"f_N {b}", [r for r in rows if str(r.get("fn_band")) == b]) for b in bands]
    return out


def passes(row: Mapping[str, Any], who: str = "") -> bool:
    p = f"{who}_" if who else ""
    return row.get(f"{p}sci05_span_verdict") in PASSING and row.get(f"{p}sci07_span_verdict") in PASSING


def against_pinned(rows: Mapping[tuple, Mapping[str, Any]]) -> dict[str, int]:
    """How many of the screen-off scores equal the pinned run of the same tracker, exactly."""
    import gzip

    same = differ = 0
    keys = ("sci05_span", "sci07_span_m", "span_reached", "sci05_span_verdict", "sci07_span_verdict")
    with gzip.open(PINNED, "rt", encoding="utf-8") as fh:
        for rec in map(json.loads, fh):
            if rec["job"][1] != "isis":
                continue
            got = rows.get((int(rec["job"][2]), rec["job"][3]))
            if got is None:
                continue
            ok = all(got.get(k) == rec["row"].get(k) or (isinstance(got.get(k), float) and math.isnan(got[k])
                     and isinstance(rec["row"].get(k), float) and math.isnan(rec["row"][k])) for k in keys)
            same += ok
            differ += not ok
    return {"same": same, "differ": differ}


def report(out: Path) -> str:
    path = out / "rows.jsonl"
    recs = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]
    keyed = {(int(r["job"][0]), r["job"][1]): r["row"] for r in recs}
    rows = [r for r in keyed.values() if not r.get("error")]
    with_profile = [r for r in rows if r["has_profile"]]

    def cell(x: Mapping[str, Any]) -> str:
        return f"{100 * x['rate']:.1f} % ({100 * x['lo']:.1f} to {100 * x['hi']:.1f})" if x["n"] else "no runs"

    lines = ["# False alarms of the depletion screen on ISIS-1", "",
             f"{len(keyed)} runs, {len(keyed) - len(rows)} with an error, {len(rows) - len(with_profile)} without a profile.", ""]
    chk = against_pinned(keyed)
    lines += [f"Screen off, against the pinned run of the frozen tracker: {chk['same']} runs identical in their span "
              f"scores, {chk['differ']} different.", "", "## False alarm rate", "",
              "| Runs with a profile | runs | second reading | tracker's trace |", "|---|---|---|---|"]
    for name, rs in groups(with_profile):
        second = rate(rs, lambda r: r["second_flagged"])
        trace = rate(rs, lambda r: r["trace_flagged"])
        lines.append(f"| {name} | {second['n']} | {cell(second)} | {cell(trace)} |")
    head = rate(with_profile, lambda r: r["second_flagged"])
    if head["n"]:
        side = "not above" if head["rate"] <= FA_LIMIT else "above"
        lines += ["", f"The rate is {100 * head['rate']:.2f} % ({head['k']} of {head['n']}), {side} the 5 % of the plan."]
    signatures: dict[str, int] = {}
    for r in with_profile:
        if r["second_flagged"]:
            signatures[r["second_signatures"]] = signatures.get(r["second_signatures"], 0) + 1
    if signatures:
        lines += ["", "Signatures of the second reading's flags: "
                  + ", ".join(f"{k} {v}" for k, v in sorted(signatures.items(), key=lambda kv: -kv[1])) + "."]
    lines += ["", "## SCI-05 and SCI-07 over the measured span, screen off and on", "",
              "| | screen off | second reading | tracker's trace |", "|---|---|---|---|"]
    for label, keep in (("SCI-05 passes", "sci05"), ("SCI-07 passes", "sci07"), ("both pass", None)):
        cells = []
        for who in ("", "second", "trace"):
            p = f"{who}_" if who else ""
            if keep:
                cells.append(sum(r.get(f"{p}{keep}_span_verdict") in PASSING for r in rows))
            else:
                cells.append(sum(passes(r, who) for r in rows))
        lines.append(f"| {label} | {cells[0]} | {cells[1]} | {cells[2]} |")
    flagged = [r for r in with_profile if r["second_flagged"]]
    lines += ["", f"Of the {len(flagged)} runs the second reading flags, {sum(passes(r) for r in flagged)} pass both with "
              f"the screen off and {sum(passes(r, 'second') for r in flagged)} with it on.", ""]
    text = "\n".join(lines)
    (out / "summary.md").write_text(text, encoding="utf-8", newline="\n")
    return text


def main(argv: list[str] | None = None) -> None:
    for name in ("OMP_NUM_THREADS", "MKL_NUM_THREADS", "OPENBLAS_NUM_THREADS"):
        os.environ.setdefault(name, "1")
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("stage", choices=("run", "report"))
    ap.add_argument("out", type=Path)
    ap.add_argument("--workers", type=int, default=max((os.cpu_count() or 2) - 2, 1))
    ap.add_argument("--sample", type=int, default=None, help="a random sample of records, for the timing trial")
    a = ap.parse_args(argv)
    if a.stage == "run":
        run(a.out, a.workers, a.sample)
    print(report(a.out))


if __name__ == "__main__":
    main()
