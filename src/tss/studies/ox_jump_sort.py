"""Layer: studies
WP: WP6
Claims: C2
Status: partial
Requirements: SCI-01

What the jumps of the tracked O trace are on the ISIS ionograms, and how much an O/X fix can gain (step 1 of 23 December 2026).

Many of the tracks in the radar census jump between two traces that run a few tens of kilometres apart.  This study sorts every
jump of the tracked O path (:mod:`tss.l3_signal.ox_jumps`) into ``ox`` (the two echoes fit one density profile and the onboard
field), ``two_echoes`` (a hop between the two echoes of a column that the one-profile test does not decide), ``multiple``,
``other_echo`` (a coherent echo of its own) and ``clutter``, and counts them.

TWO SETS
--------
``topist``
    The ISIS-2 passes that have a TOPIST scaled profile (the 46 of ``wp6_f4_stage_b``).  TOPIST scales an X trace as well as an
    O trace, so each jump can be checked against it: does the path leave one TOPIST trace and land on the other?  This is the
    design set: the classifier is tuned here.  TOPIST is a hand scaling, not truth.
``radar``
    The 170 radar-coincident ionograms of ``isr_echo_census`` (hand-read echo ends, by Claude on 23 December 2026, not by Andrew).
    It is the fair test and is scored only as a result, never tuned on.

THE GAIN
--------
For the TOPIST passes, every TOPIST O sample is looked up in the tracked O path: found (within one cell), on the X trace (the
tracked sample is within one cell of TOPIST's X trace there), or missed.  ``on_x_share`` is the most an O/X fix can add to
the found share if the fix did nothing else.  For the radar set there is no scaled X trace, so the same share is estimated from
the tracked path and the second echo of each column (:func:`tss.l3_signal.ox_jumps.pair_summary`) where the one-profile test
says which echo is O.

The tracker is the census tracker (the ISIS adapter with the four F4 switches and the peak stop; every one off by default).
Outputs: ``jumps.csv`` (one row per jump), ``passes.csv`` (one per ionogram), ``summary.json``.

``tss study ox_jump_sort --strict`` (``--set ox_jump_sort.radar_data_dir=<folder of *.os2bin>``; the TOPIST cache is
``spdf_topist``).
"""

from __future__ import annotations

import csv
import math
import os
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from typing import Any

import numpy as np

from tss.studies import StudyInputMissing, StudyResult, register_study
from tss.studies import wp6_scaled_f2 as sf
from tss.studies.isr_echo_census import TRACKER, read_cases

F_MIN_HZ = 1.8e6
"""The lowest frequency a jump is counted at: below it the path is in the plasma resonances and the start of the trace."""
CELL_M = 15.0e3
ECHO_MARGIN = 1.02
"""A jump is in the echo when its lower frequency is not above the top of the echo by more than 2 %."""
TRUTH_TOL_KM = 30.0

DEFAULTS: dict[str, Any] = {
    "sets": ["topist", "radar"],
    "cases": "config/studies/isr_echo_census_cases.csv",
    "radar_data_dir": None,
    "topist_dir": None,
    "os2_dir": None,
    "min_quality": 2,
    "max_passes": sf.MAX_PASSES,
    "tracker": {},
    "workers": None,
}


def _on(f_t: np.ndarray, r_t: np.ndarray, f_mhz: float, r_km: float, tol_km: float = TRUTH_TOL_KM) -> bool:
    """Whether a point lies within ``tol_km`` of a hand-scaled trace, interpolated at its frequency."""
    if f_t.size < 2 or f_mhz < f_t.min() * 0.98 or f_mhz > f_t.max() * 1.02:
        return False
    o = np.argsort(f_t)
    return bool(abs(float(np.interp(f_mhz, f_t[o], r_t[o])) - r_km) <= tol_km)


def truth_kind(f_o: Any, r_o: Any, f_x: Any, r_x: Any, jump: Any) -> str:
    """Where a jump goes, against TOPIST's two traces: ``o_x`` (leaves one and lands on the other), ``same`` (both ends on one
    trace), ``one_end`` (one end on a trace), ``neither``."""
    fa, fb = jump.freq_a_hz / 1e6, jump.freq_b_hz / 1e6
    ra, rb = jump.range_a_m / 1e3, jump.range_b_m / 1e3

    def side(f: float, r: float) -> str:
        o, x = _on(f_o, r_o, f, r), _on(f_x, r_x, f, r)
        return "B" if o and x else ("O" if o else ("X" if x else "?"))

    a, b = side(fa, ra), side(fb, rb)
    if {a, b} == {"O", "X"}:
        return "o_x"
    if a == b and a != "?":
        return "same"
    return "one_end" if (a != "?") != (b != "?") else "neither"


def topist_shares(freq_hz: Any, tracked_m: Any, f_t_mhz: Any, r_t_km: Any, f_x_mhz: Any, r_x_km: Any, *,
                  cell_m: float = CELL_M) -> dict[str, float]:
    """Of TOPIST's O samples: the share with a tracked O within a cell (``found``), the share whose tracked sample is instead on
    TOPIST's X trace (``on_x``) and the rest (``missed``)."""
    freq = np.asarray(freq_hz, dtype=float)
    tr = np.asarray(tracked_m, dtype=float)
    f_t = np.asarray(f_t_mhz, dtype=float)
    r_t = np.asarray(r_t_km, dtype=float)
    idx = sf.nearest_line(freq, f_t * 1e6)
    n = int(f_t.size)
    found = on_x = 0
    fx, rx = np.asarray(f_x_mhz, dtype=float), np.asarray(r_x_km, dtype=float)
    for k in range(n):
        if idx[k] < 0 or not math.isfinite(tr[idx[k], 0]):
            continue
        r = tr[idx[k], 0] / 1e3
        if abs(r - r_t[k]) <= cell_m / 1e3:
            found += 1
        elif _on(fx, rx, float(f_t[k]), r, cell_m / 1e3):
            on_x += 1
    return {"n_topist_o": float(n), "found": found / n if n else float("nan"), "on_x": on_x / n if n else float("nan"),
            "missed": (n - found - on_x) / n if n else float("nan")}


def _job(job: dict[str, Any]) -> dict[str, Any]:
    """One ionogram: the jumps, the pair summary and, for a TOPIST pass, the truth columns."""
    from tss.data import isis_os2
    from tss.l3_signal import ox_jumps as oj
    from tss.l3_signal.isis_tracking import columns_from_ionogram, track_ionogram

    out: dict[str, Any] = {"set": job["set"], "case": job["case"], "error": "", "jumps": [], "pass": {}}
    try:
        ion = isis_os2.read_os2(job["os2"])
        spectra = columns_from_ionogram(ion)[0]
        if not spectra:      # a file with no frequency values (the census class ``no_frequencies``): nothing to track
            out["skipped"] = "no_frequencies"
            return out
        res = track_ionogram(ion, ion.dipole_field, **{**TRACKER, **job["tracker"]})
        f_img, r_img, img = oj.image_from_spectra(spectra)
        f, r = np.asarray(res.freq_hz, dtype=float), np.asarray(res.range_m[:, 0], dtype=float)
        f_start = float(res.info["priors"]["f_n_hz"])
        common = {"power_db": img, "image_freq_hz": f_img, "image_range_m": r_img, "f_start_hz": f_start,
                  "h_sat_m": float(ion.alt_km) * 1e3, "fld": ion.dipole_field, "f_min_hz": F_MIN_HZ}
        jumps = oj.classify_jumps(f, r, **common)
        pair = oj.pair_summary(f, r, **common)
        top_mhz = float(job.get("echo_top_mhz", float("nan")))
        truth = job.get("truth")
        for j in jumps:
            in_echo = bool(math.isfinite(top_mhz) and j.freq_a_hz / 1e6 <= ECHO_MARGIN * top_mhz)
            row = {"set": job["set"], "case": job["case"], "freq_a_mhz": round(j.freq_a_hz / 1e6, 4),
                   "freq_b_mhz": round(j.freq_b_hz / 1e6, 4), "range_a_km": round(j.range_a_m / 1e3, 1),
                   "range_b_km": round(j.range_b_m / 1e3, 1), "step_km": round(j.step_m / 1e3, 1), "label": j.label,
                   "in_echo": in_echo, "spans_gap": j.spans_gap, "o_is": j.evidence.get("o_is", 0.0),
                   "lands_on_second_echo": j.evidence.get("lands_on_second_echo", 0.0),
                   "res_lower_is_o_km": round(j.evidence.get("res_lower_is_o_m", float("nan")) / 1e3, 1),
                   "res_upper_is_o_km": round(j.evidence.get("res_upper_is_o_m", float("nan")) / 1e3, 1),
                   "truth": ""}
            if truth is not None:
                row["truth"] = truth_kind(truth["f_o"], truth["r_o"], truth["f_x"], truth["r_x"], j)
            out["jumps"].append(row)
        n_in = [j for j in out["jumps"] if j["in_echo"]]
        counts = Counter(j["label"] for j in n_in)
        p = {"set": job["set"], "case": job["case"], "echo_top_mhz": top_mhz, "n_tracked": int(np.isfinite(r).sum()),
             "n_jumps": len(out["jumps"]), "n_jumps_in_echo": len(n_in),
             **{f"in_echo_{lab}": counts.get(lab, 0) for lab in oj.LABELS}, "o_is": pair["o_is"], "n_both": pair["n_both"],
             "on_x_share_estimated": pair["on_x_share"], "res_lower_is_o_km": pair["res_lower_is_o_m"] / 1e3,
             "res_upper_is_o_km": pair["res_upper_is_o_m"] / 1e3}
        if truth is not None:
            p.update({f"topist_{k}": v for k, v in
                      topist_shares(res.freq_hz, res.range_m, truth["f_o"], truth["r_o"], truth["f_x"], truth["r_x"]).items()})
        out["pass"] = p
    except Exception as exc:  # noqa: BLE001 - a pass the tracker cannot take is a result
        out["error"] = f"{type(exc).__name__}: {str(exc)[:160]}"
    return out


def _median(x: Any) -> float:
    v = [float(a) for a in x if a is not None and math.isfinite(float(a))]
    return float(np.median(v)) if v else float("nan")


def summarise(jump_rows: list[dict[str, Any]], pass_rows: list[dict[str, Any]]) -> dict[str, Any]:
    """The counts, by set, over the jumps in the echo (and over all jumps for reference), and the gain."""
    from tss.l3_signal import ox_jumps as oj

    out: dict[str, Any] = {}
    for name in sorted({r["set"] for r in pass_rows}):
        passes = [r for r in pass_rows if r["set"] == name]
        jumps = [r for r in jump_rows if r["set"] == name]
        inside = [j for j in jumps if j["in_echo"]]
        with_fit = [p for p in passes if p["o_is"] != 0.0 and math.isfinite(p["on_x_share_estimated"])]
        block: dict[str, Any] = {
            "n_passes": len(passes), "n_jumps": len(jumps), "n_jumps_in_echo": len(inside),
            "labels_in_echo": {lab: sum(j["label"] == lab for j in inside) for lab in oj.LABELS},
            "labels_all": {lab: sum(j["label"] == lab for j in jumps) for lab in oj.LABELS},
            "passes_with_a_jump_in_echo": sum(p["n_jumps_in_echo"] > 0 for p in passes),
            "passes_with_ox_jump": sum(p["in_echo_ox"] > 0 for p in passes),
            "jumps_in_echo_spanning_a_gap": sum(j["spans_gap"] for j in inside),
            "passes_o_identified": len(with_fit),
            "on_x_share_estimated_median": _median(p["on_x_share_estimated"] for p in with_fit),
            "on_x_share_estimated_mean": float(np.mean([p["on_x_share_estimated"] for p in with_fit])) if with_fit else float("nan"),
            "passes_over_20pct_on_x": sum(p["on_x_share_estimated"] > 0.2 for p in with_fit),
        }
        if name == "topist":
            block["truth_by_label_in_echo"] = {
                t: {lab: sum(j["truth"] == t and j["label"] == lab for j in inside) for lab in oj.LABELS}
                for t in ("o_x", "same", "one_end", "neither")}
            block["found_median"] = _median(p["topist_found"] for p in passes)
            block["found_mean"] = float(np.nanmean([p["topist_found"] for p in passes])) if passes else float("nan")
            block["on_x_median"] = _median(p["topist_on_x"] for p in passes)
            block["on_x_mean"] = float(np.nanmean([p["topist_on_x"] for p in passes])) if passes else float("nan")
            block["passes_over_10pct_on_x"] = sum(p["topist_on_x"] > 0.1 for p in passes)
            block["passes_over_20pct_on_x"] = sum(p["topist_on_x"] > 0.2 for p in passes)
        out[name] = block
    return out


def _text(m: dict[str, Any]) -> str:
    lines = []
    for name, b in m.items():
        lab = b["labels_in_echo"]
        lines += [f"**{name}**: {b['n_passes']} ionograms, {b['n_jumps']} jumps, {b['n_jumps_in_echo']} within the echo "
                  f"({b['passes_with_a_jump_in_echo']} ionograms have one).",
                  "  in the echo: " + ", ".join(f"{k} {v}" for k, v in lab.items()) + f"; {b['jumps_in_echo_spanning_a_gap']} span a gap."]
        if name == "topist":
            lines.append(f"  TOPIST O samples: found {100 * b['found_mean']:.1f} % (median {100 * b['found_median']:.1f} %), "
                         f"tracked on TOPIST's X trace instead {100 * b['on_x_mean']:.1f} % (median {100 * b['on_x_median']:.1f} %); "
                         f"{b['passes_over_20pct_on_x']} passes have more than 20 % there.")
        else:
            lines.append(f"  O identified by the one-profile test on {b['passes_o_identified']} ionograms; there the tracked "
                         f"path is on the other echo in {100 * b['on_x_share_estimated_mean']:.1f} % of the columns that have two "
                         f"(median {100 * b['on_x_share_estimated_median']:.1f} %), over 20 % on {b['passes_over_20pct_on_x']}.")
    lines += ["", "TOPIST is a hand scaling and the echo ends of the radar set are Claude's reading of 23 December 2026, not Andrew's; "
              "the labels are a classifier's, checked against TOPIST only on the design set."]
    return "\n".join(lines)


def _write_csv(path: Path, rows: list[dict[str, Any]]) -> None:
    cols = list(dict.fromkeys(k for r in rows for k in r))
    with path.open("w", encoding="utf-8", newline="") as fh:
        wr = csv.DictWriter(fh, fieldnames=cols)
        wr.writeheader()
        wr.writerows(rows)


@register_study(
    "ox_jump_sort",
    description="WP6: what the jumps of the tracked O trace are on the ISIS ionograms (O/X, a second echo, another echo, clutter) and what an O/X fix can gain",
    work_packages=["WP6"],
    claims=["C2"],
    status="partial",
    requirements=["SCI-01"],
)
def run(out_dir: Path, *, config: dict[str, Any], manifest: Any) -> StudyResult:
    from tss.config import repo_root
    from tss.data import cache
    from tss.data import spdf_topist as tp
    from tss.studies.jobs import write_json

    opts = {**DEFAULTS, **dict(config.get("ox_jump_sort", {}) or {})}
    jobs: list[dict[str, Any]] = []
    tracker = dict(opts["tracker"] or {})
    if "topist" in opts["sets"]:
        data_dir = Path(opts["topist_dir"]) if opts["topist_dir"] else cache.source_dir("spdf_topist") / "files"
        os2_dir = Path(opts["os2_dir"]) if opts["os2_dir"] else cache.source_dir("spdf_topist") / "os2"
        files = sorted(data_dir.glob("*.asc"))
        if not files:
            raise StudyInputMissing(f"no TOPIST files in {data_dir}; fetch them with scripts/fetch_topist_sample.py")
        chosen = [p for p in files if sf.selectable(tp.read_topist(p), min_quality=int(opts["min_quality"]))[0]]
        cap = int(opts["max_passes"])
        if len(chosen) > cap:      # the same even thinning as wp6_scaled_f2 and wp6_f4_stage_b
            pick = np.unique(np.round(np.linspace(0, len(chosen) - 1, cap)).astype(int))
            chosen = [chosen[i] for i in pick]
        for p in chosen:
            have = [os2_dir / n for n in tp.os2_names(p.name) if (os2_dir / n).exists()]
            if not have:
                continue
            rec = tp.read_topist(p)
            f_o, r_o = rec.o_trace_mhz_km
            f_x, r_x = rec.x_trace_mhz_km
            top = max(float(f_o.max()) if f_o.size else 0.0, float(f_x.max()) if f_x.size else 0.0)
            manifest.add_input(p, role="TOPIST scaled ISIS-2 profile (SPDF)")
            manifest.add_input(have[0], role="ISIS-2 OS2 ionogram (SPDF)")
            jobs.append({"set": "topist", "case": p.name, "os2": str(have[0]), "tracker": tracker, "echo_top_mhz": top,
                         "truth": {"f_o": f_o, "r_o": r_o, "f_x": f_x, "r_x": r_x}})
    if "radar" in opts["sets"]:
        cases_path = Path(opts["cases"])
        cases_path = cases_path if cases_path.is_absolute() else repo_root() / cases_path
        cases = read_cases(cases_path)
        data_dir = Path(opts["radar_data_dir"]) if opts["radar_data_dir"] else cache.source_dir("spdf_isis_os2") / "files"
        found = {p.name: p for p in sorted(data_dir.rglob("*.os2bin"))}
        missing = [c["file"] for c in cases if c["file"] not in found]
        if missing:
            raise StudyInputMissing(f"{len(missing)} of {len(cases)} OS2 files are not under {data_dir} (first: {missing[0]}); "
                                    "fetch them with scripts/fetch_isis_os2_cases.py")
        manifest.add_input(cases_path, role="case list and hand-read echo ends")
        for c in cases:
            manifest.add_input(found[c["file"]], role="ISIS OS2 ionogram (SPDF)")
            if manifest.inputs[-1]["sha256"] != c["sha256"]:
                raise ValueError(f"{c['file']} is not the file the echo end was read from (sha256 differs)")
            top = float(c["echo_end_mhz"]) if c["echo_end_mhz"] else float("nan")
            jobs.append({"set": "radar", "case": c["file"], "os2": str(found[c["file"]]), "tracker": tracker,
                         "echo_top_mhz": top})
    if not jobs:
        raise StudyInputMissing("no ionograms to sort")
    manifest.seeds = dict(getattr(manifest, "seeds", {}) or {})

    workers = max(1, min(int(opts["workers"] or max((os.cpu_count() or 2) - 2, 1)), len(jobs)))
    if workers == 1:
        results = [_job(j) for j in jobs]
    else:
        with ProcessPoolExecutor(max_workers=workers) as ex:
            results = list(ex.map(_job, jobs, chunksize=1))
    failed = [r for r in results if r["error"]]
    skipped = [r for r in results if r.get("skipped")]
    good = [r for r in results if not r["error"] and not r.get("skipped")]
    jump_rows = [j for r in good for j in r["jumps"]]
    pass_rows = [r["pass"] for r in good]
    metrics = summarise(jump_rows, pass_rows)
    metrics["n_failed"] = len(failed)
    metrics["n_no_frequencies"] = len(skipped)
    p_jumps, p_pass, p_json = out_dir / "jumps.csv", out_dir / "passes.csv", out_dir / "summary.json"
    _write_csv(p_jumps, jump_rows or [{"set": ""}])
    _write_csv(p_pass, pass_rows or [{"set": ""}])
    write_json(p_json, {"options": {k: v for k, v in opts.items()}, "tracker": TRACKER, "metrics": metrics,
                        "errors": [{"case": r["case"], "error": r["error"]} for r in failed]})
    flat = {f"{s}/{k}": v for s, b in metrics.items() if isinstance(b, dict) for k, v in b.items() if isinstance(v, (int, float))}
    flat["n_failed"] = len(failed)
    flat["n_no_frequencies"] = len(skipped)
    return StudyResult(outputs=[p_jumps, p_pass, p_json], summary=_text({k: v for k, v in metrics.items() if isinstance(v, dict)}) + "\n",
                       metrics=flat)
