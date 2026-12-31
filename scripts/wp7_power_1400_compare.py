"""Layer: scripts
WP: WP7
Claims: C2
Status: implemented
Requirements: INS-14, INS-10, SCI-05, SCI-07

The 1400 km power survey against the 1 W rows of ``wp7_p3_sweep_defaults2``: one row per cell and power with the SCI-05 and SCI-07 shares at
threshold, their Wilson 95 per cent bounds, whether the cell closes, the wrong starts (start ``f0_hz`` below 0.8 or above 1.1 of the true plasma
frequency), the runs with no trace, the INS-10 share at 10 dB and the median INS-10, each beside the paired 1 W value.  Usage::

    python scripts/wp7_power_1400_compare.py data/reference/wp7_p3_power_1400km

The survey folder is read and ``cells_vs_defaults2.csv`` is written in it.  Nothing else is touched.
"""

from __future__ import annotations

import ast
import csv
import sys
from pathlib import Path

import numpy as np
import pandas as pd

REF = Path("data/reference/wp7_p3_sweep_defaults2")


def _lower(s: str) -> float:
    return float(ast.literal_eval(s)[0])


def _upper(s: str) -> float:
    return float(ast.literal_eval(s)[1])


def run_stats(runs: pd.DataFrame) -> dict[str, float]:
    """Wrong starts, runs with no trace, the INS-10 share at 10 dB (of all runs of the cell) and the median INS-10, over the runs given."""
    f0, fn = pd.to_numeric(runs["f0_hz"], errors="coerce"), pd.to_numeric(runs["fn_sat_true_hz"], errors="coerce")
    ratio = f0 / fn
    ins = pd.to_numeric(runs["ins10_db"], errors="coerce")
    return {"runs": int(len(runs)), "wrong_starts": int(((ratio < 0.8) | (ratio > 1.1)).sum()),
            "no_trace": int(runs["no_trace"].astype(str).str.lower().isin(["true", "1"]).sum()),
            "ins10_share_10db": float((ins >= 10.0).sum() / max(int(ins.notna().sum()), 1)),
            "ins10_median_db": float(np.nanmedian(ins)) if ins.notna().any() else float("nan")}


def compare(pin: Path, ref: Path = REF) -> list[dict[str, object]]:
    cells = pd.read_csv(pin / "trade_space_cells.csv").set_index("cell")
    cells1 = pd.read_csv(ref / "trade_space_cells.csv").set_index("cell")
    runs = pd.read_csv(pin / "trade_space_runs.csv", low_memory=False)
    runs1 = pd.read_csv(ref / "trade_space_runs.csv", low_memory=False)
    recs = pd.read_csv(pin / "trade_space_records.csv", low_memory=False)
    recs1 = pd.read_csv(ref / "trade_space_records.csv", low_memory=False)
    rows: list[dict[str, object]] = []
    for cell in cells.index:
        base = cell.rsplit("_p", 1)[0]
        c, c1 = cells.loc[cell], cells1.loc[base]
        row: dict[str, object] = {"cell": cell, "paired_with": base, "antenna_m": int(c["antenna_length_m"]), "power_w": float(c["power_w"]),
                                  "scenes": int(c["scenes"]), "in_band_coverage": float(c["coverage"])}
        for tag, cc, rr, rec in (("1w", c1, runs1[runs1.configuration == base], recs1[recs1.cell == base]),
                                 ("new", c, runs[runs.configuration == cell], recs[recs.cell == cell])):
            for key in ("sci05", "sci07"):
                row[f"{key}_share_{tag}"] = float(cc[f"{key}_share_threshold"])
                row[f"{key}_lo_{tag}"], row[f"{key}_hi_{tag}"] = _lower(cc[f"{key}_ci_threshold"]), _upper(cc[f"{key}_ci_threshold"])
            row[f"closes_{tag}"] = str(cc["label"]).startswith("closes")
            row[f"binding_{tag}"] = cc["binding"]
            st = run_stats(rr)
            for k, v in st.items():
                row[f"{k}_{tag}"] = v
            ins = rec[rec.requirement == "INS-10"]
            row[f"ins10_share_threshold_records_{tag}"] = float(ins["share_threshold"].iloc[0]) if len(ins) else float("nan")
        for k in ("sci05_share", "sci07_share", "ins10_median_db", "ins10_share_10db"):
            row[f"d_{k}"] = float(row[f"{k}_new"]) - float(row[f"{k}_1w"])
        rows.append(row)
    return rows


def main(argv: list[str]) -> int:
    pin = Path(argv[1]) if len(argv) > 1 else Path("data/reference/wp7_p3_power_1400km")
    rows = compare(pin)
    with (pin / "cells_vs_defaults2.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    print(f"{len(rows)} rows written to {pin / 'cells_vs_defaults2.csv'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
