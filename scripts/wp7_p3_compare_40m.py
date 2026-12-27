"""Layer: scripts
WP: WP7
Claims: C2, C3
Status: implemented
Requirements: SCI-05, SCI-07, SCI-23

The 40 m rerun (start_support on) against the stored sweep: per cell, the share of scenes starting more than 20 % below f_N,
the SCI-05 and SCI-07 shares at threshold, the labels, and the closing cells by altitude and antenna.

Usage: python scripts/wp7_p3_compare_40m.py NEW_DIR [OLD_DIR]  (OLD_DIR defaults to data/reference/wp7_p3_sweep).
"""

import collections
import csv
import sys

import numpy as np

new_dir = sys.argv[1]
old_dir = sys.argv[2] if len(sys.argv) > 2 else "data/reference/wp7_p3_sweep"


def load(d, name):
    return list(csv.DictReader(open(f"{d}/{name}", encoding="utf-8")))


def fl(x):
    try:
        return float(x)
    except (TypeError, ValueError):
        return float("nan")


cn = {r["cell"]: r for r in load(new_dir, "trade_space_cells.csv")}
co = {r["cell"]: r for r in load(old_dir, "trade_space_cells.csv")}
rn = load(new_dir, "trade_space_runs.csv")
ro = {(r["configuration"], r["run_id"]): r for r in load(old_dir, "trade_space_runs.csv")}

print(
    "per cell: start low (>20 % below f_N, scene-weighted), SCI-05 / SCI-07 share at threshold, label"
)
print(
    f"{'cell':<30} {'start low':>13} | {'SCI-05 share':>13} | {'SCI-07 share':>13} | label old > new"
)
changed_total = 0


def low(r):
    f0, fn = fl(r["f0_hz"]), fl(r["scene_fn_sat_hz"])
    return (fn > 1.0e6) and np.isfinite(f0) and f0 < 0.8 * fn


for c in sorted(cn):
    if c not in co:
        continue
    rows = [
        (r, ro[(c, r["run_id"])]) for r in rn if r["configuration"] == c and (c, r["run_id"]) in ro
    ]
    w = np.array([fl(r["scene_weight"]) for r, _ in rows])
    w = np.where(np.isfinite(w), w, 1.0)
    ln = np.array([low(r) for r, _ in rows])
    lo = np.array([low(o) for _, o in rows])
    chg = sum(1 for r, o in rows if r["sci07_m"] != o["sci07_m"] or r["sci05"] != o["sci05"])
    changed_total += chg
    s5 = f"{fl(co[c]['sci05_share_threshold']):.3f} > {fl(cn[c]['sci05_share_threshold']):.3f}"
    s7 = f"{fl(co[c]['sci07_share_threshold']):.3f} > {fl(cn[c]['sci07_share_threshold']):.3f}"
    print(
        f"{c:<30} {100 * np.average(lo, weights=w):5.1f} > {100 * np.average(ln, weights=w):5.1f}% | {s5} | {s7} | "
        f"{co[c]['label']} > {cn[c]['label']}   ({chg} of {len(rows)} runs changed)"
    )


# closing cells
def closes(label):
    return label.startswith("closes")


print()
print(
    "crossed cells that close at threshold or goal, by altitude and antenna (old pin -> with the 16 40 m cells replaced)"
)
allc = {c: r for c, r in co.items() if r["slice"] in ("False", "false", "", "0")}
tab = collections.defaultdict(lambda: [0, 0, 0])
for c, r in allc.items():
    key = (int(r["altitude_km"]), int(r["antenna_length_m"]))
    new = cn.get(c, r)
    tab[key][2] += 1
    tab[key][0] += closes(r["label"])
    tab[key][1] += closes(new["label"])
for k in sorted(tab):
    print(f" {k[0]:4d} km {k[1]:2d} m: {tab[k][0]} > {tab[k][1]} of {tab[k][2]}")
print(
    f" all crossed cells: {sum(v[0] for v in tab.values())} > {sum(v[1] for v in tab.values())} of {sum(v[2] for v in tab.values())}"
)
print("runs changed in the 16 cells:", changed_total)
