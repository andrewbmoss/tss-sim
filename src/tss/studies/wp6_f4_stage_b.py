"""Layer: studies
WP: WP6
Claims: C2
Status: implemented
Requirements: SCI-05, SCI-07

F4, Stage B, closed: the WP4 tracker through the ISIS-2 adapter on the ionograms that have a TOPIST scaled profile, scored
against TOPIST's O trace and its foF2, one block of numbers for each setting of the switches F4 added.

WHAT IT IS
----------
The scoring of ``scripts/wp6_f4_diagnose.py`` (exploratory) as a pinned study, so that the numbers of the Technical Volume
come from a committed tree and a manifest.  The passes are those of ``wp6_scaled_f2`` (the same selection rule and cap) whose
OS2 ionogram is in the cache of ``spdf_topist`` (46 at the time of writing).  Each pass is tracked once per row of
:data:`ROWS`, and :func:`exit_lines` scores each row against the lines Andrew set for F4.

THE EXIT LINES
--------------
Set by Andrew on 22 December 2026 (the 50 percent line stays), with the f_N line redefined on 23 December 2026:

``found_median``
    At least 50 % of TOPIST's O samples have a tracked O sample within one 15 km cell, at the median pass.
``found_q25``
    The same, at least 25 % at the lower quartile pass.
``above_top``
    At most 20 % of the tracked O samples lie above TOPIST's top O frequency (by more than 2 %), at the median pass.
``start``
    The tracker's lowest O frequency (its start) is within 10 % of TOPIST's first O sample, in at least 60 % of passes.
    This replaces the line on TOPIST's f_N: TOPIST's first O sample is a median 1.33 times its f_N, so a start taken from
    the trace cannot be within 10 % of f_N (``docs/tracker.md``).  The old f_N line is still reported (``fn_old``).
``fof2``
    The cusp foF2 is within 15 % of TOPIST's in at least 60 % of the passes that have a fit.

TOPIST is not truth: it is a hand scaling.  The lines say how close the tracker is to it.

RUNNING
-------
``tss study wp6_f4_stage_b --out data/reference/wp6_f4_stage_b --strict``; the settings are ``wp6_f4_stage_b.data_dir``,
``os2_dir``, ``rows`` (names from :data:`ROWS`; default all) and ``workers``.
"""

from __future__ import annotations

import csv
import hashlib
import json
import math
import os
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from typing import Any

import numpy as np

from tss.studies import StudyResult, register_study
from tss.studies import wp6_scaled_f2 as sf

CELL_M = 15.0e3
"""The ISIS-2 range cell, the tolerance of a found sample."""
ABOVE_TOP_MARGIN = 1.02
"""A tracked O sample is above TOPIST's top when its frequency exceeds TOPIST's top O frequency by more than 2 %."""

TRACE_END: dict[str, Any] = {"trace_end": True, "trace_end_max_cut": 0.15}
SWITCHES: dict[str, dict[str, Any]] = {
    "xo_order": {"xo_order": "predicted"},
    "streak_bridge": {"streak_bridge": True},
    "moving_trace": {"fn_prior": "moving_trace"},
}
ROWS: dict[str, dict[str, Any]] = {
    "as_built": {},
    "xo_order": SWITCHES["xo_order"],
    "streak_bridge": SWITCHES["streak_bridge"],
    "moving_trace": SWITCHES["moving_trace"],
    "xo_bridge": {**SWITCHES["xo_order"], **SWITCHES["streak_bridge"]},
    "xo_bridge_moving": {**SWITCHES["xo_order"], **SWITCHES["streak_bridge"], **SWITCHES["moving_trace"]},
    "trace_end": dict(TRACE_END),
    "xo_bridge_moving_trace_end": {**SWITCHES["xo_order"], **SWITCHES["streak_bridge"], **SWITCHES["moving_trace"], **TRACE_END},
}
"""The rows: the tracker as built (``ISIS_SETTINGS`` and ``wp6_scaled_f2.TRACKER_SETTINGS``, every F4 switch off), each switch
alone, the three start and order switches together, the stop rule (``trace_end``) alone, and everything on."""

#: line name -> (statistic, direction, threshold)
LINES: dict[str, tuple[str, str, float]] = {
    "found_median": ("median found share of TOPIST's O samples", ">=", 0.50),
    "found_q25": ("lower-quartile found share", ">=", 0.25),
    "above_top": ("median share of tracked O above TOPIST's top", "<=", 0.20),
    "start": ("passes with the tracker's first O within 10 % of TOPIST's first O", ">=", 0.60),
    "fof2": ("passes with a fit whose cusp foF2 is within 15 % of TOPIST's", ">=", 0.60),
}

DEFAULTS: dict[str, Any] = {"data_dir": None, "os2_dir": None, "min_quality": 2, "max_passes": sf.MAX_PASSES, "rows": list(ROWS), "workers": 0}


def score_traces(freq_hz: Any, tracked_m: Any, f_topist_mhz: Any, r_topist_km: Any, *, cell_m: float = CELL_M) -> dict[str, Any]:
    """One pass: how the tracked O trace lies on TOPIST's O trace.

    ``tracked_m`` is (n, 2) on the scan lines ``freq_hz``, column 0 the tracker's O.  Returns the share of TOPIST's O samples
    with a tracked O within ``cell_m`` at the same line (``found_o``), the share of tracked O samples above TOPIST's top
    frequency by more than 2 % (``above_top``), and the tracker's first O sample against TOPIST's (``first_o_ratio``)."""
    freq = np.asarray(freq_hz, dtype=float)
    tr = np.asarray(tracked_m, dtype=float)
    f_t = np.asarray(f_topist_mhz, dtype=float)
    r_t = np.asarray(r_topist_km, dtype=float)
    n_t = int(f_t.size)
    idx = sf.nearest_line(freq, f_t * 1e6)
    have = idx >= 0
    d_o = np.where(have, tr[np.maximum(idx, 0), 0] / 1e3 - r_t, np.nan)
    found = np.isfinite(d_o) & (np.abs(d_o) <= cell_m / 1e3)
    o_ok = np.isfinite(tr[:, 0])
    n_o = int(o_ok.sum())
    above = o_ok & (freq / 1e6 > f_t.max() * ABOVE_TOP_MARGIN)
    first_o = float(freq[o_ok].min() / 1e6) if n_o else float("nan")
    ratio = first_o / float(f_t.min()) if n_o else float("nan")
    return {"n_topist_o": n_t, "n_tracked_o": n_o, "found_o": float(found.sum() / n_t) if n_t else float("nan"),
            "found_none": bool(found.sum() == 0), "above_top": float(above.sum() / n_o) if n_o else float("nan"),
            "tracker_first_o_mhz": first_o, "topist_first_o_mhz": float(f_t.min()), "first_o_ratio": ratio,
            "first_o_within_10pct": bool(math.isfinite(ratio) and abs(ratio - 1.0) <= 0.10)}


def _quantile(x: Any, q: float) -> float:
    v = np.asarray([a for a in x if a is not None and math.isfinite(float(a))], dtype=float)
    return float(np.quantile(v, q)) if v.size else float("nan")


def exit_lines(rows: list[dict[str, Any]]) -> dict[str, Any]:
    """The five lines, and the old f_N line, over the rows of one setting (errors are dropped and counted).

    Each entry of ``lines`` is ``{"value", "threshold", "direction", "met"}``; ``value`` is a share (0 to 1)."""
    ok = [r for r in rows if not r.get("error")]
    found = [r["found_o"] for r in ok]
    fits = [r for r in ok if math.isfinite(r.get("fof2_cusp_ratio", float("nan")))]
    vals = {
        "found_median": _quantile(found, 0.5),
        "found_q25": _quantile(found, 0.25),
        "above_top": _quantile([r["above_top"] for r in ok], 0.5),
        "start": float(np.mean([r["first_o_within_10pct"] for r in ok])) if ok else float("nan"),
        "fof2": float(np.mean([abs(r["fof2_cusp_ratio"] - 1.0) <= 0.15 for r in fits])) if fits else float("nan"),
    }
    lines: dict[str, Any] = {}
    for k, (what, direction, thr) in LINES.items():
        v = vals[k]
        met = bool(math.isfinite(v) and (v >= thr if direction == ">=" else v <= thr))
        lines[k] = {"what": what, "value": v, "threshold": thr, "direction": direction, "met": met}
    return {"n_passes": len(rows), "n_failed": len(rows) - len(ok), "n_with_fit": len(fits),
            "found_mean": float(np.mean(found)) if found else float("nan"), "n_found_none": int(sum(r["found_none"] for r in ok)),
            "fn_old": float(np.mean([bool(r["f_n_within_10pct"]) for r in ok])) if ok else float("nan"),
            "n_lines_met": int(sum(v["met"] for v in lines.values())), "lines": lines}


def track_row(args: tuple[str, str, str]) -> dict[str, Any]:
    """One pass tracked under one row; a failure is a row with ``error``."""
    topist_path, os2_path, row_name = args
    from tss.data import isis_os2
    from tss.data import spdf_topist as tp
    from tss.l3_signal.isis_tracking import track_ionogram

    rec = tp.read_topist(topist_path)
    row: dict[str, Any] = {"file": Path(topist_path).name, "row": row_name, "ionogram": Path(os2_path).name, **sf.classify(rec),
                           "quality": rec.quality, "f_n_topist_mhz": rec.f_n_mhz, "fof2_topist_mhz": rec.fof2_mhz, "error": ""}
    try:
        ion = isis_os2.read_os2(os2_path)
        res = track_ionogram(ion, ion.dipole_field, **{**sf.TRACKER_SETTINGS, **ROWS[row_name]})
    except Exception as exc:  # noqa: BLE001 - a pass the tracker cannot take is a result
        row["error"] = f"{type(exc).__name__}: {str(exc)[:160]}"
        return row
    f_t, r_t = rec.o_trace_mhz_km
    row.update(score_traces(res.freq_hz, res.range_m, f_t, r_t))
    pri = res.info["priors"]
    f_n = float(pri["f_n_hz"]) / 1e6
    cusp = res.info.get("cusp") or {}
    row["f_n_tracker_mhz"] = f_n
    row["f_n_method"] = str(pri.get("f_n_method"))
    row["f_n_ratio"] = f_n / rec.f_n_mhz if rec.f_n_mhz > 0 else float("nan")
    row["f_n_within_10pct"] = bool(abs(row["f_n_ratio"] - 1.0) <= 0.10)
    row["fof2_cusp_mhz"] = cusp.get("fo_hz", float("nan")) / 1e6
    row["fof2_cusp_ratio"] = row["fof2_cusp_mhz"] / rec.fof2_mhz if rec.fof2_mhz > 0 else float("nan")
    return row


def _sha256(p: Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def _write_csv(path: Path, rows: list[dict[str, Any]], first: tuple[str, ...]) -> None:
    cols = sorted({k for r in rows for k in r}, key=lambda k: (k not in first, first.index(k) if k in first else 0, k))
    with path.open("w", encoding="utf-8", newline="") as fh:
        wr = csv.DictWriter(fh, fieldnames=cols)
        wr.writeheader()
        wr.writerows(rows)


def _pct(x: float) -> str:
    return "n/a" if not math.isfinite(x) else f"{100.0 * x:.1f} %"


@register_study(
    "wp6_f4_stage_b",
    description="WP6, F4: the tracker on ISIS-2 ionograms against TOPIST's O trace, one row per setting of the F4 switches, scored on the exit lines",
    work_packages=["WP6"],
    claims=["C2"],
    status="implemented",
    requirements=["SCI-05", "SCI-07"],
)
def run(out_dir: Path, *, config: dict[str, Any], manifest: Any) -> StudyResult:
    from tss.data import cache
    from tss.data import spdf_topist as tp

    t0 = time.perf_counter()
    opts = {**DEFAULTS, **dict(config.get("wp6_f4_stage_b", {}) or {})}
    data_dir = Path(opts["data_dir"]) if opts["data_dir"] else cache.source_dir("spdf_topist") / "files"
    os2_dir = Path(opts["os2_dir"]) if opts["os2_dir"] else cache.source_dir("spdf_topist") / "os2"
    files = sorted(data_dir.glob("*.asc"))
    if not files:
        raise FileNotFoundError(f"no TOPIST files in {data_dir}; fetch them with scripts/fetch_topist_sample.py")
    chosen = [p for p in files if sf.selectable(tp.read_topist(p), min_quality=int(opts["min_quality"]))[0]]
    cap = int(opts["max_passes"])
    if len(chosen) > cap:      # the same even thinning as wp6_scaled_f2, so the passes are its passes
        pick = np.unique(np.round(np.linspace(0, len(chosen) - 1, cap)).astype(int))
        chosen = [chosen[i] for i in pick]
    passes: list[tuple[Path, Path]] = []
    sel_rows: list[dict[str, Any]] = []
    for p in chosen:
        have = [os2_dir / n for n in tp.os2_names(p.name) if (os2_dir / n).exists()]
        sel_rows.append({"file": p.name, "sha256": _sha256(p), "os2": have[0].name if have else "", "used": bool(have)})
        if have:
            passes.append((p, have[0]))
            manifest.add_input(p, role="TOPIST scaled ISIS-2 profile (SPDF)")
            manifest.add_input(have[0], role="ISIS-2 OS2 ionogram (SPDF)")
    if not passes:
        raise FileNotFoundError(f"no OS2 ionograms for the selected passes in {os2_dir}")
    manifest.seeds = dict(getattr(manifest, "seeds", {}) or {})

    names = [r for r in opts["rows"] if r in ROWS]
    jobs = [(str(t), str(o), r) for r in names for t, o in passes]
    workers = max(1, min(int(opts["workers"] or max((os.cpu_count() or 2) - 2, 1)), len(jobs)))
    if workers == 1:
        results = [track_row(j) for j in jobs]
    else:
        with ProcessPoolExecutor(max_workers=workers) as ex:
            results = list(ex.map(track_row, jobs, chunksize=1))
    rows = sorted(results, key=lambda r: (names.index(r["row"]), r["file"]))
    scored = {n: exit_lines([r for r in rows if r["row"] == n]) for n in names}

    p_sel, p_pass, p_json = out_dir / "wp6_f4_selection.csv", out_dir / "wp6_f4_passes.csv", out_dir / "wp6_f4_stage_b.json"
    _write_csv(p_sel, sel_rows, first=("file",))
    _write_csv(p_pass, rows, first=("file", "row"))
    p_json.write_text(json.dumps({"options": opts, "rows": {n: ROWS[n] for n in names}, "tracker_settings": sf.TRACKER_SETTINGS,
                                  "lines": {k: {"what": v[0], "direction": v[1], "threshold": v[2]} for k, v in LINES.items()},
                                  "scores": scored}, indent=2, default=str), encoding="utf-8")

    lines = [f"{len(passes)} passes tracked under {len(names)} rows ({len(jobs)} runs, {workers} workers, {(time.perf_counter() - t0) / 60:.1f} min).  "
             "Each line is a share of passes or of samples, scored against TOPIST's hand scaling (not truth).  Lines: "
             + "; ".join(f"{k} {v[1]} {100 * v[2]:.0f} %" for k, v in LINES.items()) + ".", "",
             "| Row | " + " | ".join(LINES) + " | found, mean | no sample found | f_N old line | lines met |",
             "|---|" + "---|" * (len(LINES) + 4)]
    for n in names:
        s = scored[n]
        cells = [f"{_pct(s['lines'][k]['value'])}{'' if s['lines'][k]['met'] else ' ✗'}" for k in LINES]
        lines.append(f"| {n} | " + " | ".join(cells) + f" | {_pct(s['found_mean'])} | {s['n_found_none']} of {s['n_passes']} | {_pct(s['fn_old'])} | {s['n_lines_met']} of {len(LINES)} |")
    lines += ["", "✗ marks a line that is not met.  The cusp foF2 line is over the passes that have a fit (counts in the JSON)."]
    metrics = {f"{n}/{k}": v["value"] for n in names for k, v in scored[n]["lines"].items()}
    metrics.update({f"{n}/lines_met": scored[n]["n_lines_met"] for n in names})
    return StudyResult(outputs=[p_sel, p_pass, p_json], summary="\n".join(lines) + "\n", metrics=metrics)
