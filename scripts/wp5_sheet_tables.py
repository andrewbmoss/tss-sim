#!/usr/bin/env python3
"""Derived tables of the ``wp5_sheet`` reference run.

    python scripts/wp5_sheet_tables.py OUT_DIR [--reference DIR]

Reads ``data/reference/wp5_sheet/wp5_sheet_rows.csv.gz``.  Nothing is simulated.  The committed copy is
``data/reference/wp5_sheet/analysis``; the test suite checks that the script still makes it.  A few seconds.

``grid_by_heading``  Noise free, free space, per dip and heading from the magnetic meridian: sheets accepted
                     by the branch of 21 (7 rotations about B), the largest error with the rotation given, and
                     the largest difference of the error with the rotation assumed zero from its closed form
                     (``phi_error_mps``), over the accepted sheets where that error is under 100 m/s.
``phi_sweep``        Dip 10 degrees: for each heading and rotation, the error with the rotation assumed zero
                     beside the closed form, and the error with it given.  The headline of decision D3.
``availability``     The sheets at dip 10 degrees with the rotation given (``given``) or assumed zero
                     (``assume``), pooled over their headings and rotations, per SNR per sweep and fading time:
                     sequences, those the branch accepted at its own tolerance and at the wider band, the
                     spread and the RMS of the error of the accepted ones, and the sequences route one read
                     as a compact facet instead.
``igrf``             The error of the field model's heading and dip, pooled over the sequences in which both the
                     ``given`` and the ``igrf`` read were accepted: the mean change of the error against the
                     ``given`` read of the same sequence, and the change per degree.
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


def read_rows(folder: Path) -> list[dict]:
    """The rows of ``wp5_sheet_rows.csv.gz``, typed."""
    with gzip.open(folder / "wp5_sheet_rows.csv.gz", "rt", newline="", encoding="utf-8") as fh:
        rows = list(csv.DictReader(fh))
    for r in rows:
        for name in ("seed", ):
            r[name] = int(r[name])
        for name in ("dip_deg", "heading_deg", "phi_deg", "tau_c_s", "igrf_heading_err_deg", "igrf_dip_err_deg",
                     "slope_ratio", "predicted_ratio", "truth_mps", "drift_mps", "err_mps", "predicted_err_mps"):
            r[name] = float(r[name]) if r[name] not in ("", "nan") else math.nan
        r["accepted"] = r["accepted"] == "True"
        r["accepted_wide"] = r["accepted_wide"] == "True"
    return rows


def _max_abs(values: list[float]) -> float:
    v = [abs(x) for x in values if math.isfinite(x)]
    return max(v) if v else math.nan


def grid_by_heading(rows: list[dict]) -> list[dict]:
    out = []
    grid = [r for r in rows if r["block"] == "grid"]
    for dip in sorted({r["dip_deg"] for r in grid}):
        for heading in sorted({r["heading_deg"] for r in grid}):
            given = [r for r in grid if r["dip_deg"] == dip and r["heading_deg"] == heading and r["treatment"] == "given"]
            assume = [r for r in grid if r["dip_deg"] == dip and r["heading_deg"] == heading
                      and r["treatment"] == "assume" and r["accepted"] and abs(r["predicted_err_mps"]) < 100.0]
            acc = [r for r in given if r["accepted"]]
            out.append({
                "dip_deg": dip, "heading_deg": heading, "sheets": len(given), "accepted": len(acc),
                "given_max_abs_err_mps": _max_abs([r["err_mps"] for r in acc]),
                "assume_max_abs_diff_mps": _max_abs([r["err_mps"] - r["predicted_err_mps"] for r in assume]),
            })
    return out


def phi_sweep(rows: list[dict], dip: float = 10.0) -> list[dict]:
    grid = [r for r in rows if r["block"] == "grid" and r["dip_deg"] == dip]
    out = []
    for heading in sorted({r["heading_deg"] for r in grid}):
        for phi in sorted({r["phi_deg"] for r in grid}):
            a = [r for r in grid if r["heading_deg"] == heading and r["phi_deg"] == phi and r["treatment"] == "assume"]
            g = [r for r in grid if r["heading_deg"] == heading and r["phi_deg"] == phi and r["treatment"] == "given"]
            if not (a and g):
                continue
            out.append({
                "heading_deg": heading, "phi_deg": phi, "accepted": a[0]["accepted"],
                "assume_err_mps": a[0]["err_mps"] if a[0]["accepted"] else math.nan,
                "closed_form_mps": a[0]["predicted_err_mps"],
                "given_err_mps": g[0]["err_mps"] if g[0]["accepted"] else math.nan,
            })
    return out


def availability(rows: list[dict]) -> list[dict]:
    rob = [r for r in rows if r["block"] == "robust" and r["dip_deg"] == 10.0 and r["treatment"] in ("given", "assume")]
    out = []
    for treatment in ("given", "assume"):
        keys = sorted({(r["level_db"], "none" if math.isnan(r["tau_c_s"]) else r["tau_c_s"]) for r in rob},
                      key=lambda k: (str(k[0]) == "link", float(k[0]) if k[0] != "link" else 0.0, str(k[1])))
        for level, tau in keys:
            sel = [r for r in rob if r["treatment"] == treatment and r["level_db"] == level
                   and ("none" if math.isnan(r["tau_c_s"]) else r["tau_c_s"]) == tau]
            acc = np.array([r["err_mps"] for r in sel if r["accepted"] and math.isfinite(r["err_mps"])], dtype=float)
            out.append({
                "treatment": treatment, "level_db": level, "tau_c_s": tau, "sequences": len(sel),
                "accepted": int(acc.size), "accepted_wide": sum(r["accepted_wide"] for r in sel),
                "err_rms_mps": float(np.sqrt(np.mean(acc**2))) if acc.size else math.nan,
                "err_sd_mps": float(np.std(acc)) if acc.size > 1 else math.nan,
                "read_as_compact": sum(r["echo_class"] == "compact_facet" for r in sel),
            })
    return out


def igrf(rows: list[dict]) -> list[dict]:
    rob = [r for r in rows if r["block"] == "robust"]
    base = {(r["key"], r["seed"], r["level_db"], r["tau_c_s"] if not math.isnan(r["tau_c_s"]) else -1.0): r
            for r in rob if r["treatment"] == "given"}
    pairs: dict[tuple, list[float]] = {}
    for r in rob:
        if r["treatment"] != "igrf" or not r["accepted"]:
            continue
        b = base.get((r["key"], r["seed"], r["level_db"], r["tau_c_s"] if not math.isnan(r["tau_c_s"]) else -1.0))
        if b is None or not b["accepted"]:
            continue
        pairs.setdefault((r["igrf_heading_err_deg"], r["igrf_dip_err_deg"]), []).append(r["err_mps"] - b["err_mps"])
    out = []
    for (dh, dd), v in sorted(pairs.items()):
        x = dh if dh else dd
        out.append({"heading_err_deg": dh, "dip_err_deg": dd, "pairs": len(v), "mean_change_mps": float(np.mean(v)),
                    "change_per_deg_mps": float(np.mean(v)) / x if x else math.nan})
    return out


def _write(path: Path, rows: list[dict]) -> None:
    with open(path, "w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=list(rows[0]) if rows else ["empty"])
        writer.writeheader()
        writer.writerows(rows)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[1])
    ap.add_argument("out_dir")
    ap.add_argument("--reference", default=str(ROOT / "data" / "reference" / "wp5_sheet"))
    args = ap.parse_args(argv)
    out = Path(args.out_dir)
    out.mkdir(parents=True, exist_ok=True)
    rows = read_rows(Path(args.reference))
    for name, fn in (("grid_by_heading", grid_by_heading), ("phi_sweep", phi_sweep), ("availability", availability),
                     ("igrf", igrf)):
        _write(out / f"{name}.csv", fn(rows))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
