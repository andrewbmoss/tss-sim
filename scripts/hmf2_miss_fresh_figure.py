"""Layer: scripts
WP: WP7
Claims: C2
Status: exploratory
Requirements: SCI-01

Figure of the fresh-draw test of the fixed hmF2-miss flags and of the link re-scoring with the flagged profiles left out (1 January 2027).

    python scripts/hmf2_miss_fresh_figure.py [--data data/exploratory/hmf2_misses] [--out docs/figures]

Left: each rule's share of the misses over 50 km caught against the share of good scenes it throws away, on the fresh draw (filled) and on the pinned
scenes where the rules were fitted (open).  Right: the RMS error of the skywave metrics at 2000 km as a share of the IRI reference's, for all
peaks, for the reported-sigma gate and for the flags (fresh pool; 500 and 700 km).  Exploratory.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--data", type=Path, default=Path("data/exploratory/hmf2_misses"))
    ap.add_argument("--out", type=Path, default=Path("docs/figures"))
    a = ap.parse_args(argv)
    from tss.figures import style

    style.use()
    import matplotlib.pyplot as plt

    fig, ax = plt.subplots(1, 3, figsize=(15, 4.6), gridspec_kw={"width_ratios": [1.0, 1.15, 1.15]})
    colours = {"bound": "#eb6834", "cusp_rms": "#2a78d6", "combined": "#2a9d6f"}
    a0 = ax[0]
    for tag, fill in (("fresh", True), ("pinned", False)):
        t = pd.read_csv(a.data / f"{tag}_score.csv")
        t = t[(t.miss_km == 50.0) & (t.alt_km.astype(str) == "both")]
        for _, r in t.iterrows():
            fam = r.rule.split("@")[0]
            a0.scatter(100 * r.discarded, 100 * r.caught, s=70, marker="o" if r.rule.endswith("@20") or fam == "bound" else "s",
                       facecolor=colours[fam] if fill else "none", edgecolor=colours[fam], linewidth=1.5, zorder=3)
            if fill:
                a0.annotate(r.rule.replace("_", " "), (100 * r.discarded, 100 * r.caught), textcoords="offset points", xytext=(6, -10 if fam == "bound" else 4), fontsize=7.5)
    a0.set_xlabel("good scenes thrown away (%)")
    a0.set_ylabel("misses over 50 km caught (%)")
    a0.set_title("Fixed rules: fresh draw (filled), pinned (open)", fontsize=10)
    a0.set_xlim(-1, 25)
    a0.set_ylim(0, 105)
    style.grid(a0)
    j = json.loads((a.data / "link_gate_fresh.json").read_text(encoding="utf-8"))["summary"]["by_scenario"]
    names = [("nogate", "all peaks"), ("sigma20", "sigma at most 20 km"), ("cusp_rms@20", "cusp rms flag, 20 %"), ("combined@10", "combined flag, 10 %"), ("combined@20", "combined flag, 20 %")]
    cols = ["#8a8983", "#e8a33d", "#2a78d6", "#7fc5a6", "#2a9d6f"]
    for k, (a1, alt) in enumerate(zip(ax[1:], (500, 700), strict=True)):
        ref = j["reference"]["2000"]
        metrics = [("muf_pct", "MUF"), ("skip_km", "skip"), ("reg_el_km", "registration\n(elevation)"), ("plan_km", "pointing")]
        w = 0.16
        for i, ((g, lab), c) in enumerate(zip(names, cols, strict=True)):
            v = [100 * j[f"sim_{alt}:10|{g}"]["2000"][m]["rms"] / ref[m]["rms"] for m, _ in metrics]
            a1.bar(np.arange(len(metrics)) + (i - 2) * w, v, w, color=c, label=lab, zorder=3)
        a1.axhline(100, c="k", lw=0.8)
        a1.set_xticks(range(len(metrics)))
        a1.set_xticklabels([m[1] for m in metrics], fontsize=8.5)
        a1.set_ylabel("RMS error as % of the IRI reference's")
        a1.set_title(f"2000 km path, update from a {alt} km sounder (fresh pool)", fontsize=10)
        style.grid(a1, "y")
        if k == 0:
            handles, labels = a1.get_legend_handles_labels()
    fig.tight_layout(rect=(0, 0.07, 1, 1))
    fig.legend(handles, labels, loc="lower center", ncol=5, fontsize=8.5, frameon=False)
    a.out.mkdir(parents=True, exist_ok=True)
    style.savefig(fig, a.out / "hmf2_misses_fresh.png")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
