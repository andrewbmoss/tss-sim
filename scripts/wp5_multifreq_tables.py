#!/usr/bin/env python3
"""Derived tables of the ``wp5_multifreq`` reference run.

    python scripts/wp5_multifreq_tables.py OUT_DIR [--reference DIR]

Reads ``data/reference/wp5_multifreq`` (the band rows and the fits) and writes ``lever_factors.csv``.
Nothing is simulated.  The committed copy is ``data/reference/wp5_multifreq/analysis``; the test suite
checks that the script still makes it.  A few seconds.

``lever_factors``  Per facet, fading mode, level and estimator, over the sets in which all three bands
formed a drift: the random error of one band (``sigma_one_band_mps``, the root mean square over the bands
of their spread across the sets, so the tilt bias of the 1 degree facet, the same in every set, is
left out), the spread of the fitted drift (``w_sd_mps``) and of the tilt (``tilt_sd_deg``), and their
ratio, ``factor_w_measured``.  Beside it ``factor_w_predicted`` is the factor of equal independent errors
for the bands simulated (``route_one_multifreq``'s calculation with the lowest band at 1.034 f_Nf).  Fully
correlated errors are not amplified (factor 1).  The mean error of the fit (``w_bias_mps``) is listed
for the bias that the one-band bias law leaves.
"""

from __future__ import annotations

import argparse
import csv
import gzip
import math
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from tss.l3_signal.novel.multifreq_lever import lever_g  # noqa: E402
from tss.studies import wp5_multifreq as M  # noqa: E402

F_NSAT_HZ = 1.5e6


def _num(x: str) -> float:
    return float(x) if x not in ("", "nan") else math.nan


def read_reference(folder: Path) -> tuple[list[dict], list[dict]]:
    """The facet echo rows of every band and the fit rows of the reference run, typed."""
    with gzip.open(folder / "wp5_multifreq_bands.csv.gz", "rt", newline="", encoding="utf-8") as fh:
        bands = [r for r in csv.DictReader(fh) if r["facet_echo"] == "True"]
    for r in bands:
        r["formed"] = r["formed"] == "True"
        r["facet_echo"] = True
        for name in ("f_nf_mhz", "enhancement", "tilt_deg", "band", "seed", "err_mps", "drift_mps", "f_mhz"):
            r[name] = _num(r[name])
        r["band"], r["seed"] = int(r["band"]), int(r["seed"])
    with gzip.open(folder / "fits.csv.gz", "rt", newline="", encoding="utf-8") as fh:
        fits = list(csv.DictReader(fh))
    for r in fits:
        for name in ("f_nf_mhz", "enhancement", "tilt_deg", "w_err_mps", "tilt_err_deg"):
            r[name] = _num(r[name])
        r["bands"], r["seed"] = int(r["bands"]), int(r["seed"])
    return bands, fits


def lever_factors(bands: list[dict], fits: list[dict], s: M.Settings, *, min_sets: int = 10) -> list[dict]:
    """The table of the module docstring."""
    key = ("estimator", "f_nf_mhz", "enhancement", "tilt_deg", "fading", "level_db")
    by_fit: dict[tuple, list[dict]] = {}
    for f in fits:
        if f["bands"] == 3:
            by_fit.setdefault(tuple(f[k] if k != "level_db" else str(f[k]) for k in key), []).append(f)
    by_band: dict[tuple, dict[int, dict[int, float]]] = {}
    for r in bands:
        if r["formed"]:
            k = tuple(r[n] if n != "level_db" else str(r[n]) for n in key)
            by_band.setdefault(k, {}).setdefault(int(r["band"]), {})[int(r["seed"])] = float(r["err_mps"])
    out = []
    for k, sel in sorted(by_fit.items(), key=lambda kv: tuple(map(str, kv[0]))):
        if len(sel) < min_sets:
            continue
        seeds = [f["seed"] for f in sel]
        sds = []
        for b in range(3):
            v = np.array([by_band[k][b][sd] for sd in seeds if sd in by_band[k].get(b, {})], dtype=float)
            sds.append(float(np.std(v)) if v.size > 1 else math.nan)
        sigma1 = float(np.sqrt(np.nanmean(np.square(sds))))
        w = np.array([f["w_err_mps"] for f in sel], dtype=float)
        t = np.array([f["tilt_err_deg"] for f in sel], dtype=float)
        ratios = np.array(M.band_ratios(float(k[2]), s))
        pred = M.predicted_factors(lever_g(ratios * k[1] * 1e6, k[1] * 1e6, F_NSAT_HZ))
        out.append({
            "estimator": k[0], "f_nf_mhz": k[1], "enhancement": k[2], "tilt_deg": k[3], "fading": k[4],
            "level_db": k[5], "sets": len(sel), "sigma_one_band_mps": sigma1, "w_sd_mps": float(np.std(w)),
            "tilt_sd_deg": float(np.std(t)), "w_bias_mps": float(np.mean(w)),
            "factor_w_measured": float(np.std(w)) / sigma1 if sigma1 > 0 else math.nan,
            "factor_w_predicted": pred["amp_w"], "factor_b_predicted": pred["amp_b"],
        })
    return out


def _write(path: Path, rows: list[dict]) -> None:
    with open(path, "w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=list(rows[0]) if rows else ["empty"])
        writer.writeheader()
        writer.writerows(rows)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[1])
    ap.add_argument("out_dir")
    ap.add_argument("--reference", default=str(ROOT / "data" / "reference" / "wp5_multifreq"))
    args = ap.parse_args(argv)
    out = Path(args.out_dir)
    out.mkdir(parents=True, exist_ok=True)
    bands, fits = read_reference(Path(args.reference))
    _write(out / "lever_factors.csv", lever_factors(bands, fits, M.settings({})))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
