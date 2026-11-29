#!/usr/bin/env python3
"""Derived tables of the ``wp5_route_one`` reference run.

    python scripts/wp5_route_one_tables.py OUT_DIR [--reference DIR] [--budget CSV]

Reads ``data/reference/wp5_route_one`` (the echo and summary files) and, for the
budget comparison, ``route_one_budget.csv`` of ``data/reference/route_one_credit``,
whose shared-reference total it compares against.  The committed analyses of
``wp5_route_one`` and ``wp5_route_one_follow`` were made against the total with no
cancellation; ``--budget data/reference/wp5_baseline/wp5_campaign_budget.csv``
makes them again.
Nothing is simulated.  Writes one CSV per table and ``tables.md``.  The committed
copy is ``data/reference/wp5_route_one/analysis``; the test suite checks that the
script still makes it.  A few seconds.

Every table counts the facet's echo only, except ``checks``.  "Formed" means a
drift was formed; errors are over formed echoes.

``m3``          The table M3 is scored from, per condition (fading time and level):
                ``joint_fading`` is scored, ``pinned`` and ``joint`` are listed as
                comparators.  RMS drift error over the matching bound (the
                Rayleigh-fading bound under fading) with, beside it, the share of
                errors beyond 3 bounds (``outlier_pct``) and the RMS over the bound
                of the errors within 3 bounds (``rms_over_bound_inliers``, the
                outlier-free spread, low by construction), and the availability
                (``formed_pct``).  Columns as in ``pooled``.
``noise_free``  The noise-free scenes by group and estimator.
``tilt``        Tilted facets: error against the predicted tilt bias.
``pooled``      Monte Carlo, the scenes pooled at each level, fading time and
                estimator.  ``rms_over_bound`` is the RMS of every error divided by
                its own scene's Cramer-Rao bound; ``robust_over_bound`` is 1.4826
                times the median absolute value of the same ratios taken about each
                scene's median error; outliers are beyond 3 bounds.  The m/s ranges
                and the counts of scenes within 1.2 bounds take only scenes with at
                least 20 drifts formed (``scenes_ranged``).  The bound has no
                oscillator term.
``budget``      The two budget points at 10 dB against TV Table c3r1budget: its
                total, and its overflight and Doppler terms alone (no oscillator,
                ephemeris or range scale).  From a budget with shared-reference
                totals the columns of the total, the oscillator term and the
                ratio carry ``_shared`` and hold those; from an older one they
                hold the figures with no cancellation.
``oscillator``  RMS and robust spread with the oscillator at the INS-26 threshold
                over the same at the goal, per scene (independent noise draws).
``halo``        Drift error by halo strength and length.
``halo_measures``  Medians of the recorded rough-patch measures, formed echoes.
``halo_cuts``   Share of formed echoes a cut on each measure rejects.  The cut is
                set to lose 5 % of the formed clean facets
                (``loses_5_of_clean``) or to keep 95 % of the formed K = 10 echoes
                of both lengths (``keeps_95_of_K10``).  Echoes without the
                measure are left out of the share and counted as blank.
``orbit``       The prior's scale height on the orbit scenes.
``link_snr``    The measured drift-mode SNR per sweep at the link budget.
``checks``      Row and trial counts, SNR against the stated levels, other echoes.
"""

from __future__ import annotations

import argparse
import csv
import gzip
import math
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
ESTIMATORS = ("pinned", "joint", "joint_fading")
LEVELS = ("0.0", "5.0", "10.0", "15.0", "20.0", "link")
TAUS = ("none", "0.1", "0.5", "1.0")
HALO_CASES = (("none", "nan"), ("K10", "2.0"), ("K10", "4.0"), ("K3", "2.0"), ("K3", "4.0"), ("K0", "2.0"))
#: Recorded measure: whether a low value is the suspect side.
MEASURES = (("peak_contrast", True), ("far_power_over_noise", False), ("edge_power_over_noise", False))
MIN_FORMED = 20

Rows = Sequence[Mapping[str, str]]
Table = list[dict[str, Any]]


def _rms(values: np.ndarray) -> float:
    return float(np.sqrt(np.mean(values**2))) if values.size else math.nan


def _robust(values: np.ndarray) -> float:
    return float(1.4826 * np.median(np.abs(values - np.median(values)))) if values.size else math.nan


def _pct(mask: np.ndarray) -> float:
    return float(100.0 * np.mean(mask)) if mask.size else math.nan


def _median(values: np.ndarray) -> float:
    v = values[np.isfinite(values)]
    return float(np.median(v)) if v.size else math.nan


def _span(values: list[float]) -> tuple[float, float]:
    v = [x for x in values if math.isfinite(x)]
    return (min(v), max(v)) if v else (math.nan, math.nan)


def _column(rows: Rows, name: str) -> np.ndarray:
    return np.array([float(r[name]) for r in rows], dtype=float)


def _errors(rows: Rows) -> np.ndarray:
    return _column([r for r in rows if r["formed"] == "True"], "err_mps")


def _groups(rows: Rows, *keys: str) -> dict[tuple[str, ...], list[Mapping[str, str]]]:
    out: dict[tuple[str, ...], list[Mapping[str, str]]] = {}
    for r in rows:
        out.setdefault(tuple(r[k] for k in keys), []).append(r)
    return out


def _facet(rows: Rows, block: str) -> list[Mapping[str, str]]:
    return [r for r in rows if r["block"] == block and r["facet_echo"] == "True"]


def _tau(row: Mapping[str, str]) -> str:
    return "none" if row["tau_c_s"] in ("nan", "none") else str(float(row["tau_c_s"]))


def noise_free(echoes: Rows) -> Table:
    out = []
    for (group, est), rows in _groups(_facet(echoes, "scenes"), "group", "estimator").items():
        err = np.abs(_errors(rows))
        out.append({"group": group, "estimator": est, "scenes": len(rows), "formed": err.size,
                    "within_1mps": int(np.sum(err < 1.0)), "max_abs_err_mps": float(err.max()) if err.size else math.nan,
                    "classed_extended": sum(r["echo_class"] == "extended" for r in rows)})
    return out


def tilt(echoes: Rows) -> Table:
    tilted = [r for r in _facet(echoes, "scenes") if r["group"] == "B_tilted" and r["formed"] == "True"]
    out = []
    for (est,), rows in _groups(tilted, "estimator").items():
        err, bias = _column(rows, "err_mps"), _column(rows, "bias_mps")
        ratio = err[bias != 0] / bias[bias != 0]
        out.append({"estimator": est, "scenes": len(rows), "within_1pct": int(np.sum(np.abs(ratio - 1) <= 0.01)),
                    "ratio_min": float(ratio.min()), "ratio_max": float(ratio.max()),
                    "max_abs_err_minus_bias_mps": float(np.max(np.abs(err - bias)))})
    return out


def pooled(echoes: Rows, summary: Rows, *, min_formed: int = MIN_FORMED) -> Table:
    by_case: dict[tuple[str, str, str], list[Mapping[str, str]]] = {}
    for r in _facet(echoes, "monte_carlo"):
        by_case.setdefault((r["level_db"], _tau(r), r["estimator"]), []).append(r)
    groups: dict[tuple[str, str, str], list[Mapping[str, str]]] = {}
    for s in summary:
        if s["block"] == "monte_carlo":
            groups.setdefault((s["level_db"], _tau(s), s["estimator"]), []).append(s)
    order = sorted(groups, key=lambda k: (TAUS.index(k[1]), LEVELS.index(k[0]), ESTIMATORS.index(k[2])))
    out = []
    for level, tau, est in order:
        scenes = groups[(level, tau, est)]
        rows = by_case[(level, tau, est)]
        z, centred = [], []
        for s in scenes:
            err = _errors([r for r in rows if r["scene_id"] == s["scene_id"]])
            if err.size:
                bound = float(s["bound_mps"])
                z.extend(err / bound)
                centred.extend((err - np.median(err)) / bound)
        z_all, c_all = np.array(z), np.array(centred)
        ranged = [s for s in scenes if int(s["formed"]) >= min_formed]
        rms_lo, rms_hi = _span([float(s["rms_mps"]) for s in ranged])
        rob_lo, rob_hi = _span([float(s["robust_mps"]) for s in ranged])
        sigma = _span([float(s["sigma_median_mps"]) / float(s["robust_mps"]) for s in ranged
                       if float(s["robust_mps"]) > 0])
        out.append({
            "tau_c_s": tau, "level_db": level, "estimator": est, "scenes": len(scenes), "echoes": len(rows),
            "detected_pct": _pct(np.array([r["detected"] == "True" for r in rows])),
            "formed_pct": _pct(np.array([r["formed"] == "True" for r in rows])),
            "rms_over_bound": _rms(z_all),
            "robust_over_bound": float(1.4826 * np.median(np.abs(c_all))) if c_all.size else math.nan,
            "outlier_pct": _pct(np.abs(z_all) > 3.0),
            "rms_over_bound_inliers": _rms(z_all[np.abs(z_all) <= 3.0]),
            "scenes_ranged": len(ranged),
            "scenes_rms_within": sum(float(s["rms_mps"]) <= 1.2 * float(s["bound_mps"]) for s in ranged),
            "scenes_robust_within": sum(float(s["robust_mps"]) <= 1.2 * float(s["bound_mps"]) for s in ranged),
            "rms_min_mps": rms_lo, "rms_max_mps": rms_hi, "robust_min_mps": rob_lo, "robust_max_mps": rob_hi,
            "sigma_over_robust_min": sigma[0], "sigma_over_robust_max": sigma[1],
        })
    return out


#: The estimator M3 is scored on, then its comparators.
M3_ORDER = ("joint_fading", "pinned", "joint")


def m3(pooled_table: Table) -> Table:
    columns = ("echoes", "formed_pct", "rms_over_bound", "outlier_pct", "rms_over_bound_inliers")
    at = {(r["tau_c_s"], r["level_db"], r["estimator"]): r for r in pooled_table}
    out = []
    for tau, level in dict.fromkeys((r["tau_c_s"], r["level_db"]) for r in pooled_table):
        for est in M3_ORDER:
            row = at[(tau, level, est)]
            out.append({"tau_c_s": tau, "level_db": level, "estimator": est,
                        "role": "scored" if est == M3_ORDER[0] else "comparator",
                        **{c: row[c] for c in columns}})
    return out


def budget(summary: Rows, baseline: Rows) -> Table:
    out = []
    suffix = "_shared" if "total_shared_mps" in baseline[0] else ""
    range_key = "p_km" if "p_km" in baseline[0] else "p_group_km"
    for f_mhz, scene in ((5.0, "E_plasma_5MHz_P500km_v25"), (10.0, "E_plasma_10MHz_P500km_v25")):
        for fading, tau in ((0, "none"), (1, "0.5")):
            (b,) = [r for r in baseline if float(r["f_mhz"]) == f_mhz and float(r[range_key]) == 500.0
                    and int(float(r["fading"])) == fading]
            total = float(b[f"total{suffix}_mps"])
            simple = math.hypot(float(b["overflight_mps"]), float(b["doppler_mps"]))
            for est in ESTIMATORS:
                (s,) = [r for r in summary if r["block"] == "monte_carlo" and r["scene_id"] == scene
                        and r["level_db"] == "10.0" and _tau(r) == tau and r["estimator"] == est]
                rms = float(s["rms_mps"])
                out.append({"f_mhz": f_mhz, "p_km": 500, "tau_c_s": tau, "estimator": est, "formed": int(s["formed"]),
                            "n": int(s["n"]), "rms_mps": rms, f"tv_total{suffix}_mps": total,
                            f"tv_oscillator{suffix}_mps": float(b[f"oscillator{suffix}_mps"]),
                            "tv_overflight_doppler_mps": simple, f"rms_over_tv_total{suffix}": rms / total,
                            "rms_over_tv_overflight_doppler": rms / simple})
    return out


def oscillator(summary: Rows) -> Table:
    threshold = {(s["scene_id"], s["level_db"], s["estimator"]): s for s in summary
                 if s["block"] == "monte_carlo" and _tau(s) == "none"}
    goal = [s for s in summary if s["block"] == "oscillator"]
    out = []
    for (level, est), rows in _groups(goal, "level_db", "estimator").items():
        pairs = [(threshold[(s["scene_id"], level, est)], s) for s in rows]
        rms = [float(t["rms_mps"]) / float(g["rms_mps"]) for t, g in pairs]
        robust = [float(t["robust_mps"]) / float(g["robust_mps"]) for t, g in pairs]
        out.append({"level_db": level, "estimator": est, "scenes": len(pairs),
                    "rms_ratio_median": float(np.median(rms)), "rms_ratio_min": min(rms), "rms_ratio_max": max(rms),
                    "robust_ratio_median": float(np.median(robust)),
                    "formed_threshold": sum(int(t["formed"]) for t, _ in pairs),
                    "formed_goal": sum(int(g["formed"]) for _, g in pairs)})
    return out


def _halo_rows(echoes: Rows, level: str, case: tuple[str, str], est: str) -> list[Mapping[str, str]]:
    return [r for r in _facet(echoes, "halo") if r["level_db"] == level and (r["halo"], r["halo_ratio"]) == case
            and r["estimator"] == est]


def halo(echoes: Rows) -> Table:
    out = []
    for level in ("10.0", "20.0"):
        for case in HALO_CASES:
            for est in ESTIMATORS:
                rows = _halo_rows(echoes, level, case, est)
                err = _errors(rows)
                out.append({"level_db": level, "halo": case[0], "halo_ratio": case[1], "estimator": est,
                            "n": len(rows), "detected": sum(r["detected"] == "True" for r in rows),
                            "formed": err.size,
                            "median_abs_err_mps": float(np.median(np.abs(err))) if err.size else math.nan,
                            "rms_mps": _rms(err), "robust_mps": _robust(err),
                            "bias_mps": float(err.mean()) if err.size else math.nan,
                            "over_10mps_pct": _pct(np.abs(err) > 10.0), "over_50mps_pct": _pct(np.abs(err) > 50.0)})
    return out


def _formed_measure(echoes: Rows, level: str, case: tuple[str, str], name: str) -> np.ndarray:
    # The measures do not depend on the estimator: take the pinned rows.
    return _column([r for r in _halo_rows(echoes, level, case, "pinned") if r["formed"] == "True"], name)


def halo_measures(echoes: Rows) -> Table:
    out = []
    for level in ("10.0", "20.0"):
        for case in HALO_CASES:
            for name, _ in MEASURES:
                v = _formed_measure(echoes, level, case, name)
                ok = v[np.isfinite(v)]
                out.append({"level_db": level, "halo": case[0], "halo_ratio": case[1], "measure": name,
                            "formed": v.size, "blank": int(v.size - ok.size), "median": _median(v),
                            "p10": float(np.percentile(ok, 10)) if ok.size else math.nan,
                            "p90": float(np.percentile(ok, 90)) if ok.size else math.nan})
    return out


def cut_share(reference: np.ndarray, values: np.ndarray, *, low_is_bad: bool) -> tuple[float, float]:
    """The cut that rejects 5 % of ``reference`` and the % of ``values`` it rejects."""
    ref = reference[np.isfinite(reference)]
    threshold = float(np.percentile(ref, 5 if low_is_bad else 95))
    v = values[np.isfinite(values)]
    return threshold, _pct(v < threshold if low_is_bad else v > threshold)


def halo_cuts(echoes: Rows) -> Table:
    rules = (("loses_5_of_clean", (("none", "nan"),)), ("keeps_95_of_K10", (("K10", "2.0"), ("K10", "4.0"))))
    out = []
    for level in ("10.0", "20.0"):
        for rule, set_by in rules:
            for name, low_is_bad in MEASURES:
                reference = np.concatenate([_formed_measure(echoes, level, c, name) for c in set_by])
                for strength in ("none", "K10", "K3", "K0"):
                    cases = [c for c in HALO_CASES if c[0] == strength]
                    for case in cases:
                        v = _formed_measure(echoes, level, case, name)
                        threshold, share = cut_share(reference, v, low_is_bad=low_is_bad)
                        out.append({"level_db": level, "rule": rule, "measure": name, "halo": case[0],
                                    "halo_ratio": case[1], "threshold": threshold, "formed": v.size,
                                    "blank": int(np.sum(~np.isfinite(v))), "rejected_pct": share})
                    if len(cases) > 1:
                        v = np.concatenate([_formed_measure(echoes, level, c, name) for c in cases])
                        threshold, share = cut_share(reference, v, low_is_bad=low_is_bad)
                        out.append({"level_db": level, "rule": rule, "measure": name, "halo": strength,
                                    "halo_ratio": "both", "threshold": threshold, "formed": v.size,
                                    "blank": int(np.sum(~np.isfinite(v))), "rejected_pct": share})
    return out


def orbit(summary: Rows) -> Table:
    rows = [s for s in summary if s["block"] == "orbit"]
    out = []
    for (scene, level, est), group in _groups(rows, "scene_id", "level_db", "estimator").items():
        at = {s["h_assumed_km"]: s for s in group}
        line: dict[str, Any] = {"scene_id": scene, "level_db": level, "estimator": est}
        for h in ("100.0", "200.0", "300.0"):
            name = f"h{float(h):.0f}km"
            line[f"formed_{name}"] = int(at[h]["formed"])
            line[f"rms_mps_{name}"] = float(at[h]["rms_mps"])
            line[f"bias_mps_{name}"] = float(at[h]["bias_mps"])
        line["max_rms_change_mps"] = max(abs(float(at[h]["rms_mps"]) - float(at["200.0"]["rms_mps"]))
                                         for h in ("100.0", "300.0"))
        out.append(line)
    return out


def link_snr(summary: Rows) -> Table:
    return [{"scene_id": s["scene_id"], "snr_db_per_sweep": float(s["snr_db_median"])} for s in summary
            if s["block"] == "monte_carlo" and s["level_db"] == "link" and _tau(s) == "none"
            and s["estimator"] == "pinned"]


def checks(echoes: Rows) -> Table:
    random = [r for r in echoes if r["facet_echo"] == "True" and r["block"] != "scenes"]
    case = ("block", "scene_id", "level_db", "tau_c_s", "halo", "halo_ratio", "h_assumed_km", "estimator")
    seeds = [len({r["seed"] for r in rows}) for rows in _groups(random, *case).values()]
    off = [abs(float(r["snr_db"]) - float(r["level_db"])) for r in random
           if r["level_db"] not in ("link", "none") and r["tau_c_s"] == "nan" and r["snr_db"] != "nan"]
    key = (*case[:-1], "seed", "echo_id")
    others = [r for r in echoes if r["facet_echo"] != "True"]
    values = {
        "rows": len(echoes), "cases": len(seeds), "trials_per_case_min": min(seeds),
        "trials_per_case_max": max(seeds), "max_snr_offset_from_level_db": f"{max(off):.3f}",
        "other_echoes": len(_groups(others, *key)),
        "other_echoes_with_a_drift": len(_groups([r for r in others if r["formed"] == "True"], *key)),
    }
    return [{"check": name, "value": value} for name, value in values.items()]


def _text(value: Any) -> str:
    if isinstance(value, (float, np.floating)):
        return "nan" if math.isnan(value) else f"{float(value):.6g}"
    return str(value)


def _write(out: Path, name: str, table: Table) -> list[str]:
    columns = list(table[0])
    with open(out / f"{name}.csv", "w", newline="", encoding="utf-8") as fh:
        writer = csv.writer(fh, lineterminator="\n")
        writer.writerow(columns)
        writer.writerows([_text(row[c]) for c in columns] for row in table)
    lines = [f"## {name}", "", "| " + " | ".join(columns) + " |", "|" + "---|" * len(columns)]
    lines += ["| " + " | ".join(_text(row[c]) for c in columns) + " |" for row in table]
    return [*lines, ""]


def _read(path: Path) -> list[dict[str, str]]:
    opener = gzip.open if path.suffix == ".gz" else open
    with opener(path, "rt", newline="", encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


def main(argv: list[str] | None = None) -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("out", type=Path)
    ap.add_argument("--reference", type=Path, default=ROOT / "data" / "reference" / "wp5_route_one")
    ap.add_argument("--budget", type=Path,
                    default=ROOT / "data" / "reference" / "route_one_credit" / "route_one_budget.csv")
    a = ap.parse_args(argv)
    echoes = _read(a.reference / "wp5_route_one_echoes.csv.gz")
    summary = _read(a.reference / "wp5_route_one_summary.csv")
    baseline = _read(a.budget)
    by_condition = pooled(echoes, summary)
    tables = {
        "m3": m3(by_condition), "noise_free": noise_free(echoes), "tilt": tilt(echoes), "pooled": by_condition,
        "budget": budget(summary, baseline), "oscillator": oscillator(summary), "halo": halo(echoes),
        "halo_measures": halo_measures(echoes), "halo_cuts": halo_cuts(echoes), "orbit": orbit(summary),
        "link_snr": link_snr(summary), "checks": checks(echoes),
    }
    a.out.mkdir(parents=True, exist_ok=True)
    lines = ["# wp5_route_one: derived tables", "",
             "Made by `scripts/wp5_route_one_tables.py`, which defines every column.", ""]
    for name, table in tables.items():
        lines += _write(a.out, name, table)
    (a.out / "tables.md").write_text("\n".join(lines), encoding="utf-8", newline="\n")
    print(f"{len(tables)} tables written to {a.out}")


if __name__ == "__main__":
    main()
