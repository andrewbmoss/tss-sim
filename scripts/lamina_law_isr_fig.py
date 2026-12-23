"""Figure for study 2: per-pass median |height difference to TOPIST's profile|, default (x) against jackson (y), three sets.
python scripts/lamina_law_isr_fig.py out.png isr_rows.csv fresh.csv dev.csv"""
from __future__ import annotations

import csv
import sys

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

out, isr, fresh, dev = sys.argv[1:5]
fig, ax = plt.subplots(figsize=(5.6, 5.2))


def load(path, key_name, key_val):
    r = [x for x in csv.DictReader(open(path, encoding="utf-8")) if not x.get("error")]
    d = {x[key_name]: float(x[key_val]) for x in r if x["law"] == "linear_f"}
    j = {x[key_name]: float(x[key_val]) for x in r if x["law"] == "jackson"}
    ks = sorted(set(d) & set(j))
    return [d[k] for k in ks], [j[k] for k in ks]


for path, kn, kv, lab, c in ((dev, "file", "dh_abs_median_km", "development passes (46)", "#8c8c8c"),
                             (fresh, "file", "dh_abs_median_km", "fresh passes (49)", "#4c72b0"),
                             (isr, "name", "dh_topist_abs_median_km", "ISR-coincident (28)", "#c44e52")):
    x, y = load(path, kn, kv)
    ax.scatter(x, y, s=16, alpha=0.7, color=c, label=lab)
ax.plot([0.5, 400], [0.5, 400], "k", lw=0.8)
ax.set_xscale("log")
ax.set_yscale("log")
ax.set_xlabel("default law: median |height - TOPIST's| per ionogram (km)")
ax.set_ylabel("jackson law (km)")
ax.set_title("Below the line = jackson closer to TOPIST's profile", fontsize=9)
ax.legend(fontsize=8)
fig.tight_layout()
fig.savefig(out, dpi=140)
print("wrote", out)
