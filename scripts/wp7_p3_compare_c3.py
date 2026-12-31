"""Layer: scripts
WP: WP7
Claims: C3
Status: implemented
Requirements: SCI-23

The C3 checks side by side: 500 km 5 m (pin), 900 km 5 m (pin), 900 km 10 m and 20 m.  Walls: entry edge and pair
drift; route two: the vertical drift error.

Usage: python scripts/wp7_p3_compare_c3.py [ROOT_NEW=results] [ROOT_REF=data/reference].
"""

import json
import os
import sys

new_root = sys.argv[1] if len(sys.argv) > 1 else "results"
ref_root = sys.argv[2] if len(sys.argv) > 2 else "data/reference"
COLS = [
    ("500 km 5 m (pin)", f"{ref_root}/wp6_startdefaults_walls", f"{ref_root}/wp6_startdefaults_route_two"),
    (
        "900 km 5 m (pin)",
        f"{ref_root}/wp7_p3_c3_walls_900km",
        f"{ref_root}/wp7_p3_c3_route_two_900km",
    ),
    (
        "900 km 10 m",
        f"{new_root}/wp7_p3_c3_walls_900km_10m",
        f"{new_root}/wp7_p3_c3_route_two_900km_10m",
    ),
    (
        "900 km 20 m",
        f"{new_root}/wp7_p3_c3_walls_900km_20m",
        f"{new_root}/wp7_p3_c3_route_two_900km_20m",
    ),
]
WIDTH = 58


def load(folder, name):
    path = f"{folder}/{name}"
    if not os.path.exists(path):
        return None
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)


def row(label, cells):
    print(f"{label:<22}" + "".join(f"{c:<{WIDTH}}" for c in cells))


def pick(table, **want):
    """Rows of ``table`` whose fields equal ``want`` (``dt_*`` keys match to a tolerance)."""
    out = []
    for x in table:
        ok = True
        for k, v in want.items():
            if k.startswith("dt_"):
                ok = ok and abs(x[k] - v) < (0.06 if k == "dt_min" else 0.5)
            else:
                ok = ok and x[k] == v
        if ok:
            out.append(x)
    return out


walls = [load(w, "wp5_route_two_walls.json") for _, w, _ in COLS]
route = [load(r, "wp5_route_two.json") for _, _, r in COLS]
row("", [c[0] for c in COLS])

print("DEPLETION WALLS, eq_evening_max, trace screen: edge error of one pass (km)")
for rule in ("first", "two", "change", "blind"):
    cells = []
    for w in walls:
        p = (
            pick(w["summary"]["passes"], profile="eq_evening_max", config="trace", rule=rule)
            if w
            else []
        )
        cells.append(
            f"found {p[0]['found']:.2f} bias {p[0]['bias_m'] / 1e3:6.1f} robust {p[0]['robust_m'] / 1e3:5.1f}"
            f" p95 {p[0]['p95_abs_m'] / 1e3:5.0f}"
            if p
            else "-"
        )
    row(f"rule {rule}", cells)

print("\nWALLS: drift of a rigid pair, trace screen, rule change (m/s): std and robust scatter")
for dt in (4.4, 8.7, 10.0):
    cells = []
    for w in walls:
        want = {
            "profile": "eq_evening_max",
            "config": "trace",
            "rule": "change",
            "kind": "rigid",
            "dt_min": dt,
        }
        p = pick(w["summary"]["pairs"], **want) if w else []
        cells.append(
            f"both {p[0]['both_found']:.2f} std {p[0]['std_mps']:5.0f} robust {p[0]['robust_mps']:5.0f}"
            if p
            else "-"
        )
    row(f"dt {dt} min", cells)

print("\nROUTE TWO: shift case, tracker start: n, coverage, median |error| and 95th (m/s)")
dts = sorted({x["dt_s"] for r in route if r for x in r["summary"]["pairs"] if x["case"] == "shift"})
for dt in dts:
    cells = []
    for r in route:
        p = pick(r["summary"]["pairs"], case="shift", start="tracker", dt_s=dt) if r else []
        cells.append(
            f"n {p[0]['n']:4d} cov {p[0]['coverage']:.3f} med {p[0]['median_abs_mps']:5.1f}"
            f" p95 {p[0]['p95_abs_mps']:6.1f}"
            if p
            else "-"
        )
    row(f"dt {dt:.0f} s", cells)
counts = [
    (c[0], (r or {}).get("n_passes"), len((r or {}).get("errors") or []))
    for c, r in zip(COLS, route, strict=True)
]
print("\npasses and failures:", counts)
