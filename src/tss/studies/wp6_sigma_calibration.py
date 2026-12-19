"""Layer: studies
WP: WP6
Claims: C2
Status: implemented
Requirements: INS-05, SCI-18

WP6 Phase 1b, step 2: the calibration of the tracker's range sigma (plan 4.4, D2 B).

The harness (``wp6_campaign``) keeps, for every sounding frequency of every run,
the tracker's O range, its per-sample sigma, its quality bits and SNR, and the
truth O virtual range at that frequency.  The residual of a sample is the
tracker's range less the truth.  This study asks three things of those
residuals.

1. **A scale per class.**  A class is a quality group and an SNR band
   (:mod:`tss.l4_retrieval.range_sigma`).  The standardised residual is
   ``(residual - bias) / sigma`` with ``bias`` the median residual of the
   quality group, and the scale of a class is the robust standard deviation of
   that (1.4826 times the median absolute deviation), so that the calibrated
   sigma, ``scale * sigma``, is the sigma the bulk of the residuals have.  The
   tails (a cusp, a mislabelled trace) are not Gaussian and are reported as the
   fraction beyond three calibrated sigma, not folded into the scale.
   A class with fewer than ``min_n`` samples takes its group's scale, and a group
   with fewer takes the global one.
2. **A bias per group**: the median residual, metres, which is the leading edge
   and dispersion smear of the bias table, not a variance.
3. **Correlation along the trace**: the lag-1 correlation of the standardised
   residuals of consecutive traced samples of one run.  The plan sets 0.3 as the
   level above which the range covariance needs a band; if the correlation is
   above it the table carries ``rho`` and ``range_covariance_m2`` builds
   ``sigma_i sigma_j rho^|i-j|``.

The table is fitted on every run of the input (Chapman and ISIS-1, clutter on
and off, pooled: the instrument cannot know which it is in).  The fit is checked
by fitting on one set and applying to the other: the share of residuals within one
and two calibrated sigma, which should be 0.68 and 0.95 for normal ones.

INPUT AND RUNNING
-----------------
``tss study wp6_sigma_calibration --out results/wp6_sigma_calibration --strict``
reads ``wp6_sigma_calibration.input`` (default ``data/reference/wp5_rebaseline_campaign``,
the harness with the tracker fixes on; ``wp6_baseline`` is the one before them).
Writes ``range_sigma.yaml``, the table that goes to ``config/uncertainty/``;
options ``min_n`` (50) and ``rho_threshold`` (0.3).
"""

from __future__ import annotations

import csv
import json
import math
from pathlib import Path
from typing import Any

import numpy as np

from tss.l4_retrieval import range_sigma as rs
from tss.studies import StudyResult, register_study

DEFAULTS: dict[str, Any] = {"input": "data/reference/wp5_rebaseline_campaign", "min_n": 50, "rho_threshold": 0.3}
MAD_TO_SIGMA = 1.4826
OUTLIER_SIGMA = 3.0
Z_BINS = np.arange(-30.0, 30.0 + 1.0, 1.0)


def robust_sigma(x: np.ndarray) -> float:
    """1.4826 times the median absolute deviation about the median."""
    x = np.asarray(x, dtype=float)
    x = x[np.isfinite(x)]
    if x.size == 0:
        return float("nan")
    return float(MAD_TO_SIGMA * np.median(np.abs(x - np.median(x))))


def read_samples(folder: Path) -> dict[str, np.ndarray]:
    """The residual table from a ``wp6_campaign`` output folder: one entry per traced sample with a truth."""
    from tss.studies.wp6_campaign import read_gz

    with (folder / "wp6_campaign_runs.csv").open(encoding="utf-8", newline="") as fh:
        runs = {r["run_id"]: r for r in csv.DictReader(fh)}
    cols: dict[str, list[Any]] = {k: [] for k in ("run", "k", "set", "clutter", "quality", "snr", "sigma", "resid", "freq")}
    for r in read_gz(folder / "wp6_campaign_samples.csv.gz"):
        t, o = float(r["truth_range_m"]), float(r["track_range_m"])
        if not (math.isfinite(t) and math.isfinite(o)):
            continue
        meta = runs[r["run_id"]]
        cols["run"].append(r["run_id"])
        cols["k"].append(int(r["k"]))
        cols["set"].append(meta["set"])
        cols["clutter"].append(meta["clutter"])
        cols["quality"].append(float(r["quality"]))
        cols["snr"].append(float(r["snr_db"]))
        cols["sigma"].append(float(r["sigma_m"]))
        cols["resid"].append(o - t)
        cols["freq"].append(float(r["freq_hz"]))
    return {k: np.asarray(v) for k, v in cols.items()}


def lag_pairs(s: dict[str, np.ndarray], z: np.ndarray, lag: int = 1) -> tuple[np.ndarray, np.ndarray]:
    """Pairs ``(z_k, z_{k+lag})`` of the same run whose sample indices differ by ``lag``."""
    index = {(r, int(k)): i for i, (r, k) in enumerate(zip(s["run"], s["k"], strict=True))}
    a, b = [], []
    for (r, k), i in index.items():
        j = index.get((r, k + lag))
        if j is not None and math.isfinite(z[i]) and math.isfinite(z[j]):
            a.append(z[i])
            b.append(z[j])
    return np.asarray(a, dtype=float), np.asarray(b, dtype=float)


def _corr(a: np.ndarray, b: np.ndarray, clip: float = 6.0) -> float:
    """Correlation of the pairs inside ``clip`` calibrated sigma, so that a few gross errors do not decide it."""
    ok = (np.abs(a) < clip) & (np.abs(b) < clip)
    if np.count_nonzero(ok) < 10:
        return float("nan")
    return float(np.corrcoef(a[ok], b[ok])[0, 1])


def _classes(s: dict[str, np.ndarray]) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    group = np.array([rs.quality_group(q) for q in s["quality"]])
    band = np.array([rs.snr_band(v) for v in s["snr"]])
    key = np.array([f"{g}|{b}" for g, b in zip(group, band, strict=True)])
    return group, band, key


def fit(s: dict[str, np.ndarray], *, min_n: int = 50, rho_threshold: float = 0.3) -> tuple[rs.RangeCalibration, dict[str, Any]]:
    """The calibration table and the tables behind it."""
    group, _, key = _classes(s)
    resid, sigma = s["resid"], s["sigma"]
    ok = np.isfinite(resid) & np.isfinite(sigma) & (sigma > 0.0)
    bias_group: dict[str, float] = {}
    for g in sorted(set(group[ok])):
        sel = ok & (group == g)
        if np.count_nonzero(sel) >= min_n:
            bias_group[str(g)] = float(np.median(resid[sel]))
    all_bias = float(np.median(resid[ok]))
    bias = np.array([bias_group.get(str(g), all_bias) for g in group])
    z = np.where(ok, (resid - bias) / np.where(sigma > 0, sigma, np.nan), np.nan)

    scale_global = robust_sigma(z[ok])
    scale_group = {str(g): robust_sigma(z[ok & (group == g)]) for g in sorted(set(group[ok]))
                   if np.count_nonzero(ok & (group == g)) >= min_n}
    scale_class = {str(k): robust_sigma(z[ok & (key == k)]) for k in sorted(set(key[ok]))
                   if np.count_nonzero(ok & (key == k)) >= min_n}
    cal0 = rs.RangeCalibration(scale_by_class=scale_class, scale_by_group=scale_group, scale_global=scale_global,
                               bias_by_group=bias_group)
    scale = cal0.scales(s["quality"], s["snr"])
    zc = z / scale   # standardised by the calibrated sigma

    def block(sel: np.ndarray) -> dict[str, Any]:
        v = zc[sel & ok]
        raw = z[sel & ok]
        return {"n": int(np.count_nonzero(sel & ok)), "bias_m": float(np.median(resid[sel & ok])),
                "scale": robust_sigma(raw), "rms_z": float(np.sqrt(np.mean(raw**2))) if raw.size else float("nan"),
                "median_sigma_m": float(np.median(sigma[sel & ok])) if raw.size else float("nan"),
                "calibrated_sigma_m": float(np.median(sigma[sel & ok]) * robust_sigma(raw)) if raw.size else float("nan"),
                "outlier_fraction": float(np.mean(np.abs(v) > OUTLIER_SIGMA)) if v.size else float("nan"),
                "within_1": float(np.mean(np.abs(v) <= 1.0)) if v.size else float("nan")}

    tables: dict[str, Any] = {"global": block(np.ones(z.size, dtype=bool)),
                              "by_group": {g: block(group == g) for g in sorted(set(group[ok]))},
                              "by_class": {k: block(key == k) for k in sorted(set(key[ok]))},
                              "by_set_clutter": {f"{a}/{c}": block((s["set"] == a) & (s["clutter"] == c))
                                                 for a in sorted(set(s["set"])) for c in sorted(set(s["clutter"]))}}
    lag: dict[str, float] = {}
    a1, b1 = lag_pairs(s, zc, 1)
    lag["all"] = _corr(a1, b1)
    a2, b2 = lag_pairs(s, zc, 2)
    lag["lag2"] = _corr(a2, b2)
    for a in sorted(set(s["set"])):
        for c in sorted(set(s["clutter"])):
            sel = (s["set"] == a) & (s["clutter"] == c)
            sub = {k: v[sel] for k, v in s.items()}
            x, y = lag_pairs(sub, zc[sel], 1)
            lag[f"{a}/{c}"] = _corr(x, y)
    needed = bool(math.isfinite(lag["all"]) and lag["all"] > rho_threshold)
    rho = float(lag["all"]) if needed else 0.0
    tables["lag1"] = lag
    tables["rho_needed"] = needed
    tables["rho_threshold"] = rho_threshold
    cal = rs.RangeCalibration(scale_by_class=scale_class, scale_by_group=scale_group, scale_global=scale_global,
                              bias_by_group=bias_group, rho=rho, provenance={})
    return cal, tables


def coverage(s: dict[str, np.ndarray], cal: rs.RangeCalibration) -> dict[str, float]:
    """The share of residuals within one and two calibrated sigma of their group's median residual."""
    group = np.array([rs.quality_group(q) for q in s["quality"]])
    all_bias = float(np.median(s["resid"]))
    bias = np.array([cal.bias_by_group.get(g, all_bias) for g in group])
    sig = s["sigma"] * cal.scales(s["quality"], s["snr"])
    z = (s["resid"] - bias) / sig
    z = z[np.isfinite(z)]
    return {"n": int(z.size), "within_1_sigma": float(np.mean(np.abs(z) <= 1.0)),
            "within_2_sigma": float(np.mean(np.abs(z) <= 2.0)), "within_3_sigma": float(np.mean(np.abs(z) <= 3.0))}


def _subset(s: dict[str, np.ndarray], sel: np.ndarray) -> dict[str, np.ndarray]:
    return {k: v[sel] for k, v in s.items()}


def cross_matrix(s: dict[str, np.ndarray], *, min_n: int = 50, rho_threshold: float = 0.3) -> dict[str, Any]:
    """Fit on each variant (all, one set, one clutter state) and apply it to each set-and-clutter cell.

    The share of residuals within one, two and three calibrated sigma for each pair.  This is how far
    the table depends on what it was fitted on, and so on what the coverage score can claim.
    """
    cells = {f"{a}/{c}": (s["set"] == a) & (s["clutter"] == c)
             for a in sorted(set(s["set"])) for c in sorted(set(s["clutter"]))}
    variants = {"pooled": np.ones(s["set"].size, dtype=bool)}
    for a in sorted(set(s["set"])):
        variants[a] = s["set"] == a
    for c in sorted(set(s["clutter"])):
        variants[f"clutter_{c}"] = s["clutter"] == c
    out: dict[str, Any] = {"cells": sorted(cells), "variants": {}}
    for name, sel in variants.items():
        cal, _ = fit(_subset(s, sel), min_n=min_n, rho_threshold=rho_threshold)
        out["variants"][name] = {cell: coverage(_subset(s, m), cal) for cell, m in cells.items() if np.count_nonzero(m) >= min_n}
    return out


def histogram_rows(s: dict[str, np.ndarray]) -> list[dict[str, Any]]:
    """Counts of the uncalibrated standardised residual (about the group median) by quality group."""
    group = np.array([rs.quality_group(q) for q in s["quality"]])
    rows = []
    for g in sorted(set(group)):
        sel = group == g
        if np.count_nonzero(sel) < 50:
            continue
        med = float(np.median(s["resid"][sel]))
        z = np.clip((s["resid"][sel] - med) / s["sigma"][sel], Z_BINS[0], Z_BINS[-1] - 1e-9)
        cnt, _ = np.histogram(z, bins=Z_BINS)
        rows += [{"group": g, "z_lo": float(lo), "z_hi": float(hi), "count": int(c)}
                 for lo, hi, c in zip(Z_BINS[:-1], Z_BINS[1:], cnt, strict=True)]
    return rows


def _fmt(x: float, nd: int = 2) -> str:
    return "nan" if not math.isfinite(x) else f"{x:.{nd}f}"


def summarise(tables: dict[str, Any], cross: dict[str, Any], opts: dict[str, Any], n_total: int,
              matrix: dict[str, Any] | None = None) -> str:
    g = tables["global"]
    lines = [
        f"{n_total} traced samples with a truth range, from `{opts['input']}`.  The tracker's sigma is a formula; "
        f"the residual against the truth virtual range has a robust sigma of {_fmt(g['scale'], 1)} times it overall "
        f"(median tracker sigma {_fmt(g['median_sigma_m'], 0)} m, calibrated {_fmt(g['calibrated_sigma_m'], 0)} m), "
        f"and a median residual of {_fmt(g['bias_m'], 0)} m.",
        "",
        "By quality group (the highest tracker bit set); scale is the robust sigma of the residual about the group's "
        "median, in units of the tracker's sigma; the outlier share is the fraction beyond three calibrated sigma:",
        "",
        "| Group | Samples | Median residual (m) | Scale | Calibrated sigma (m) | RMS in tracker sigma | Outliers beyond 3 sigma |",
        "|---|---|---|---|---|---|---|",
    ]
    for k, v in tables["by_group"].items():
        lines.append(f"| {k} | {v['n']} | {_fmt(v['bias_m'], 0)} | {_fmt(v['scale'], 1)} | {_fmt(v['calibrated_sigma_m'], 0)} | "
                     f"{_fmt(v['rms_z'], 1)} | {100 * v['outlier_fraction']:.1f} % |")
    lines += ["", "By SNR band, within each class that has samples enough for a scale of its own:", "",
              "| Class | Samples | Scale | Calibrated sigma (m) | Outliers |", "|---|---|---|---|---|"]
    for k, v in tables["by_class"].items():
        if v["n"] >= opts["min_n"]:
            lines.append(f"| {k} | {v['n']} | {_fmt(v['scale'], 1)} | {_fmt(v['calibrated_sigma_m'], 0)} | "
                         f"{100 * v['outlier_fraction']:.1f} % |")
    lines += ["", "By set and clutter:", "", "| Set / clutter | Samples | Median residual (m) | Scale | Outliers |", "|---|---|---|---|---|"]
    for k, v in tables["by_set_clutter"].items():
        lines.append(f"| {k} | {v['n']} | {_fmt(v['bias_m'], 0)} | {_fmt(v['scale'], 1)} | {100 * v['outlier_fraction']:.1f} % |")
    lag = tables["lag1"]
    lines += ["", f"**Lag-1 correlation** of the standardised residuals of consecutive traced samples: {_fmt(lag['all'], 2)} "
              f"(lag 2: {_fmt(lag['lag2'], 2)}); by set and clutter: "
              + ", ".join(f"{k} {_fmt(v, 2)}" for k, v in lag.items() if "/" in k)
              + f".  The plan's threshold is {tables['rho_threshold']}: "
              + ("**above it, so the covariance carries a band** (rho written to the table)." if tables["rho_needed"]
                 else "below it, so the covariance stays diagonal (rho is 0 in the table).")]
    lines += ["", "Fitted on one set and applied to the other (share of residuals within one and two calibrated sigma; "
              "normal ones give 0.68 and 0.95):", "", "| Fit on | Applied to | Samples | Within 1 sigma | Within 2 sigma | Within 3 sigma |",
              "|---|---|---|---|---|---|"]
    for k, v in cross.items():
        a, b = k.split("->")
        lines.append(f"| {a} | {b} | {v['n']} | {_fmt(v['within_1_sigma'])} | {_fmt(v['within_2_sigma'])} | {_fmt(v['within_3_sigma'])} |")
    if matrix:
        cells = matrix["cells"]
        lines += ["", "The table depends on what it was fitted on.  Share of residuals within one calibrated sigma (two in brackets) "
                  "for a table fitted on each variant (rows) and applied to each set and clutter state (columns); normal ones "
                  "give 0.68 (0.95):", "", "| Fitted on | " + " | ".join(cells) + " |", "|---|" + "---|" * len(cells)]
        for name, row in matrix["variants"].items():
            lines.append(f"| {name} | " + " | ".join(
                f"{row[c]['within_1_sigma']:.2f} ({row[c]['within_2_sigma']:.2f})" if c in row else "-" for c in cells) + " |")
    return "\n".join(lines) + "\n"


@register_study(
    "wp6_sigma_calibration",
    description="WP6 Phase 1b: calibrate the tracker's range sigma against the truth virtual range",
    work_packages=["WP6"],
    claims=["C2"],
    status="implemented",
    requirements=["INS-05", "SCI-18"],
)
def run(out_dir: Path, *, config: dict[str, Any], manifest: Any) -> StudyResult:
    from tss.config import repo_root

    opts = {**DEFAULTS, **dict(config.get("wp6_sigma_calibration", {}) or {})}
    folder = Path(opts["input"])
    if not folder.is_absolute():
        folder = repo_root() / folder
    s = read_samples(folder)
    cal, tables = fit(s, min_n=int(opts["min_n"]), rho_threshold=float(opts["rho_threshold"]))
    prov = {"study": "wp6_sigma_calibration", "input": str(opts["input"]), "min_n": int(opts["min_n"]),
            "samples": int(s["resid"].size), "git_commit": str(getattr(manifest, "git", {}).get("commit", ""))}
    cal = rs.RangeCalibration(cal.scale_by_class, cal.scale_by_group, cal.scale_global, cal.bias_by_group, cal.rho, prov)
    cross: dict[str, Any] = {}
    sets = sorted(set(s["set"]))
    for a in sets:
        sub = {k: v[s["set"] == a] for k, v in s.items()}
        cal_a, _ = fit(sub, min_n=int(opts["min_n"]), rho_threshold=float(opts["rho_threshold"]))
        for b in sets:
            sel_b = {k: v[s["set"] == b] for k, v in s.items()}
            cross[f"{a}->{b}"] = coverage(sel_b, cal_a)
    cross["pooled->pooled"] = coverage(s, cal)
    matrix = cross_matrix(s, min_n=int(opts["min_n"]), rho_threshold=float(opts["rho_threshold"]))

    p_yaml = out_dir / "range_sigma.yaml"
    rs.write_calibration(cal, p_yaml)
    p_json = out_dir / "wp6_sigma_calibration.json"
    p_json.write_text(json.dumps({"options": opts, "tables": tables, "cross": cross, "matrix": matrix, "table": {
        "scale_global": cal.scale_global, "scale_by_group": cal.scale_by_group, "scale_by_class": cal.scale_by_class,
        "bias_by_group": cal.bias_by_group, "rho": cal.rho}}, indent=2, default=str), encoding="utf-8")
    p_hist = out_dir / "wp6_sigma_calibration_hist.csv"
    hist = histogram_rows(s)
    with p_hist.open("w", encoding="utf-8", newline="") as fh:
        wr = csv.DictWriter(fh, fieldnames=["group", "z_lo", "z_hi", "count"])
        wr.writeheader()
        wr.writerows(hist)
    p_cls = out_dir / "wp6_sigma_calibration_classes.csv"
    with p_cls.open("w", encoding="utf-8", newline="") as fh:
        keys = ["n", "bias_m", "scale", "rms_z", "median_sigma_m", "calibrated_sigma_m", "outlier_fraction", "within_1"]
        wr = csv.writer(fh)
        wr.writerow(["level", "class", *keys])
        for lvl in ("by_group", "by_class", "by_set_clutter"):
            for k, v in tables[lvl].items():
                wr.writerow([lvl, k, *(repr(v[x]) for x in keys)])
    metrics = {"n_samples": int(s["resid"].size), "scale_global": cal.scale_global, "rho": cal.rho,
               "rho_needed": tables["rho_needed"], "lag1": tables["lag1"]["all"],
               "scale_by_group": cal.scale_by_group, "bias_by_group": cal.bias_by_group,
               "pooled_within_1_sigma": cross["pooled->pooled"]["within_1_sigma"]}
    return StudyResult(outputs=[p_yaml, p_json, p_hist, p_cls], summary=summarise(tables, cross, opts, int(s["resid"].size), matrix),
                       metrics=metrics)
