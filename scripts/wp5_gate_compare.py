#!/usr/bin/env python3
"""The ``wp5_route_one`` blocks rerun with the following gate, beside the reference.

    python scripts/wp5_gate_compare.py OUT_DIR [--reference DIR] [--rerun DIR]

Reads ``data/reference/wp5_route_one`` (the fixed gate) and the rerun blocks under
``data/reference/wp5_gate_follow`` (``scenes``, ``orbit``, ``mc_no_fading``,
``mc_tau_0p5``: the same jobs and seeds, so every echo has its pair).  Nothing is
simulated.  Writes one CSV per table and ``tables.md``; the committed copy is
``data/reference/wp5_gate_follow/comparison``.

``paired``      Per block: echo rows, and how many differ in each column the
                decision rests on (they should not).
``noise_free``  The noise-free scenes by group and estimator, both gates.
``m3``          The M3 scoring table (``scripts/wp5_route_one_tables.py``) for the
                rerun fading times, both gates.
``orbit``       Each orbit case, both gates.
``budget``      The two budget points at 10 dB, both gates.
"""

from __future__ import annotations

import argparse
import importlib.util
import math
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
BLOCKS = {"scenes": ("scenes", None), "orbit": ("orbit", None), "mc_no_fading": ("monte_carlo", "none"),
          "mc_tau_0p5": ("monte_carlo", "0.5")}
DECIDED = ("detected", "formed", "echo_class", "slope_ratio", "peak_contrast", "far_power_over_noise",
           "edge_power_over_noise")
KEY = ("scene_id", "level_db", "tau_c_s", "h_assumed_km", "seed", "estimator", "echo_id", "facet_echo")


def _tables_script() -> Any:
    path = ROOT / "scripts" / "wp5_route_one_tables.py"
    spec = importlib.util.spec_from_file_location("wp5_route_one_tables", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


T = _tables_script()


def _block(rows: list[dict[str, str]], block: str, tau: str | None) -> list[dict[str, str]]:
    return [r for r in rows if r["block"] == block and (tau is None or T._tau(r) == tau)]


def paired(name: str, old: list[dict[str, str]], new: list[dict[str, str]]) -> dict[str, Any]:
    """Pair the rows of two runs of the same jobs; count the decisions that differ."""
    a = {tuple(r[k] for k in KEY): r for r in old}
    b = {tuple(r[k] for k in KEY): r for r in new}
    if set(a) != set(b) or len(a) != len(old) or len(b) != len(new):
        raise ValueError(f"{name}: the two runs do not hold the same echoes")
    return {"block": name, "rows": len(a), **{f"differ_{c}": sum(a[k][c] != b[k][c] for k in a) for c in DECIDED}}


def noise_free(old: list[dict[str, str]], new: list[dict[str, str]]) -> list[dict[str, Any]]:
    out = []
    for gate, rows in (("fixed", old), ("follow", new)):
        for row in T.noise_free(rows):
            tilted = [r for r in rows if r["group"] == row["group"] == "B_tilted" and r["facet_echo"] == "True"
                      and r["estimator"] == row["estimator"] and r["formed"] == "True"]
            gap = [abs(float(r["err_mps"]) - float(r["bias_mps"])) for r in tilted]
            allowed = [0.01 * abs(float(r["bias_mps"])) for r in tilted]
            out.append({"gate": gate, **row,
                        "tilt_max_gap_mps": max(gap) if gap else math.nan,
                        "tilt_within_1pct": sum(g <= a for g, a in zip(gap, allowed, strict=True)) if gap else 0,
                        "tilt_within_1pct_or_1mps": sum(g <= max(a, 1.0) for g, a in zip(gap, allowed, strict=True))
                        if gap else 0})
    return sorted(out, key=lambda r: (r["group"], T.ESTIMATORS.index(r["estimator"]), r["gate"]))


def m3(old: tuple[list, list], new: tuple[list, list]) -> list[dict[str, Any]]:
    out = []
    a, b = (T.pooled(e, s) for e, s in (old, new))
    for gate, table in (("fixed", a), ("follow", b)):
        for row, full in zip(T.m3(table), sorted(table, key=lambda r: (
                T.TAUS.index(r["tau_c_s"]), T.LEVELS.index(r["level_db"]), T.M3_ORDER.index(r["estimator"]))),
                             strict=True):
            out.append({"gate": gate, **row, "robust_over_bound": full["robust_over_bound"],
                        "scenes_ranged": full["scenes_ranged"], "scenes_rms_within": full["scenes_rms_within"]})
    return sorted(out, key=lambda r: (T.TAUS.index(r["tau_c_s"]), T.LEVELS.index(r["level_db"]),
                                      T.M3_ORDER.index(r["estimator"]), r["gate"]))


def orbit(old: list[dict[str, str]], new: list[dict[str, str]]) -> list[dict[str, Any]]:
    out = []
    by_case = {gate: {(s["scene_id"], s["level_db"], s["estimator"], s["h_assumed_km"]): s for s in rows
                      if s["block"] == "orbit"} for gate, rows in (("fixed", old), ("follow", new))}
    for case in by_case["fixed"]:
        line: dict[str, Any] = dict(zip(("scene_id", "level_db", "estimator", "h_assumed_km"), case, strict=True))
        for gate, rows in by_case.items():
            s = rows[case]
            line.update({f"formed_{gate}": int(s["formed"]), f"rms_mps_{gate}": float(s["rms_mps"]),
                         f"bias_mps_{gate}": float(s["bias_mps"])})
        out.append(line)
    return out


def budget(old: list[dict[str, str]], new: list[dict[str, str]]) -> list[dict[str, Any]]:
    out = []
    for scene in ("E_plasma_5MHz_P500km_v25", "E_plasma_10MHz_P500km_v25"):
        for tau in ("none", "0.5"):
            for est in T.M3_ORDER:
                line: dict[str, Any] = {"scene_id": scene, "tau_c_s": tau, "estimator": est}
                for gate, rows in (("fixed", old), ("follow", new)):
                    (s,) = [r for r in rows if r["block"] == "monte_carlo" and r["scene_id"] == scene
                            and r["level_db"] == "10.0" and T._tau(r) == tau and r["estimator"] == est]
                    line.update({f"formed_{gate}": int(s["formed"]), f"rms_mps_{gate}": float(s["rms_mps"])})
                out.append(line)
    return out


def main(argv: list[str] | None = None) -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("out", type=Path)
    ap.add_argument("--reference", type=Path, default=ROOT / "data" / "reference" / "wp5_route_one")
    ap.add_argument("--rerun", type=Path, default=ROOT / "data" / "reference" / "wp5_gate_follow")
    a = ap.parse_args(argv)
    ref_echo = T._read(a.reference / "wp5_route_one_echoes.csv.gz")
    ref_sum = T._read(a.reference / "wp5_route_one_summary.csv")
    old_e: dict[str, list] = {}
    new_e: dict[str, list] = {}
    new_s: list[dict[str, str]] = []
    pairs = []
    for name, (block, tau) in BLOCKS.items():
        old_e[name] = _block(ref_echo, block, tau)
        new_e[name] = _block(T._read(a.rerun / name / "wp5_route_one_echoes.csv.gz"), block, tau)
        new_s += _block(T._read(a.rerun / name / "wp5_route_one_summary.csv"), block, tau)
        pairs.append(paired(name, old_e[name], new_e[name]))
    taus = [tau for _, tau in BLOCKS.values() if tau]
    old_mc = (old_e["mc_no_fading"] + old_e["mc_tau_0p5"],
              [s for s in ref_sum if s["block"] == "monte_carlo" and T._tau(s) in taus])
    new_mc = (new_e["mc_no_fading"] + new_e["mc_tau_0p5"], [s for s in new_s if s["block"] == "monte_carlo"])
    tables = {
        "paired": pairs, "noise_free": noise_free(old_e["scenes"], new_e["scenes"]), "m3": m3(old_mc, new_mc),
        "orbit": orbit(ref_sum, new_s), "budget": budget(ref_sum, new_s),
    }
    a.out.mkdir(parents=True, exist_ok=True)
    lines = ["# The following gate beside the reference run", "",
             "Made by `scripts/wp5_gate_compare.py`, which defines every table.", ""]
    for name, table in tables.items():
        lines += T._write(a.out, name, table)
    (a.out / "tables.md").write_text("\n".join(lines), encoding="utf-8", newline="\n")
    print(f"{len(tables)} tables written to {a.out}")


if __name__ == "__main__":
    main()
