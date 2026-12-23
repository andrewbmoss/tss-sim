"""Figure for study 1 of the Jackson lamina law: the paired change of the hmF2 error against the ground peak, and the median
absolute errors of both laws and the oracle.  python scripts/lamina_law_ground_fig.py results/lamina_law_ground_rows.csv results/fig.png"""
from __future__ import annotations

import csv
import math
import sys

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402


def f(v):
    try:
        return float(v)
    except (TypeError, ValueError):
        return math.nan


rows = [r for r in csv.DictReader(open(sys.argv[1], encoding="utf-8")) if not r.get("error")]
by = {(int(r["index"]), r["clutter"], r["law"]): r for r in rows}
keys = sorted({(i, c) for (i, c, _l) in by if (i, c, "linear_f") in by and (i, c, "jackson") in by})
sets = {"all with a ground peak": [], "anchored": []}
for i, c in keys:
    r = by[(i, c, "linear_f")]
    hg = f(r["ground_hmf2_km"])
    if not (math.isfinite(hg) and hg <= 1000):
        continue
    sets["all with a ground peak"].append((i, c))
    if r["ground_anchored"] == "True":
        sets["anchored"].append((i, c))
fig, ax = plt.subplots(1, 3, figsize=(13, 4.2))
cols = {"all with a ground peak": "#4c72b0", "anchored": "#dd8452"}
for name, ks in sets.items():
    ch = []
    for i, c in ks:
        hg = f(by[(i, c, "linear_f")]["ground_hmf2_km"]) * 1e3
        a, b = f(by[(i, c, "linear_f")]["hmf2_est_full_m"]), f(by[(i, c, "jackson")]["hmf2_est_full_m"])
        ch.append((abs(b - hg) - abs(a - hg)) / 1e3)
    ch = np.array([x for x in ch if math.isfinite(x)])
    ax[0].hist(np.clip(ch, -30, 30), bins=np.arange(-30, 30.1, 1.5), alpha=0.6, color=cols[name], label=f"{name} (n={ch.size}, median {np.median(ch):+.2f} km)")
ax[0].axvline(0, color="k", lw=0.8)
ax[0].set_xlabel("jackson less default, |hmF2 error vs ground| (km, clipped at ±30)")
ax[0].set_ylabel("runs")
ax[0].legend(fontsize=7)
ax[0].set_title("hmF2: change per run")
for k, ks in enumerate(sets.values()):
    for j, (lab, law, tag) in enumerate((("default", "linear_f", "full"), ("jackson", "jackson", "full"), ("oracle", "linear_f", "oracle"))):
        hm = np.nanmedian([abs(f(by[(i, c, law)][f"hmf2_est_{tag}_m"]) - f(by[(i, c, law)]["ground_hmf2_km"]) * 1e3) / 1e3 for i, c in ks])
        nm = np.nanmedian([abs(f(by[(i, c, law)][f"nmf2_est_{tag}"]) / ((f(by[(i, c, law)]["ground_fof2_mhz"]) * 1e6) ** 2 / 80.6) - 1) * 100 for i, c in ks])
        ax[1].bar(k * 4 + j, hm, color=["#4c72b0", "#c44e52", "#8c8c8c"][j], label=lab if k == 0 else None)
        ax[2].bar(k * 4 + j, nm, color=["#4c72b0", "#c44e52", "#8c8c8c"][j], label=lab if k == 0 else None)
        ax[1].text(k * 4 + j, hm + 0.5, f"{hm:.1f}", ha="center", fontsize=7)
        ax[2].text(k * 4 + j, nm + 0.3, f"{nm:.1f}", ha="center", fontsize=7)
for a_, t, y in ((ax[1], "median |hmF2 error| vs ground (km)", "km"), (ax[2], "median |NmF2 error| vs ground (%)", "%")):
    a_.set_xticks([1, 5])
    a_.set_xticklabels(["all with a ground peak", "anchored"])
    a_.set_title(t)
    a_.set_ylabel(y)
ax[1].legend(fontsize=7)
fig.suptitle("Study 1: both lamina laws and the oracle against the ground ionosonde peak (simulated echoes)", fontsize=9)
fig.tight_layout()
fig.savefig(sys.argv[2], dpi=140)
print("wrote", sys.argv[2])
