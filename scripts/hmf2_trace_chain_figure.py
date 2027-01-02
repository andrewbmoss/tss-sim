"""Layer: scripts
WP: WP7
Claims: C2
Status: exploratory
Requirements: SCI-01

Figure for the chain test of ``cusp_end`` (2 January 2027): hmF2 error before and after on the fresh draw, and the RMS before and after by altitude.

    python scripts/hmf2_trace_chain_figure.py
"""

from __future__ import annotations

import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent))
from hmf2_miss_common import wrms  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
D = ROOT / "data" / "exploratory" / "hmf2_misses"


def main() -> int:
    fig, ax = plt.subplots(1, 3, figsize=(15.5, 4.8), gridspec_kw={"width_ratios": [1.1, 1.1, 1.0]})
    for k, (name, title) in enumerate((("fresh", "fresh draw (1579 scenes, not used to design the rule)"), ("pinned", "pinned sweep (789 scenes)"))):
        d = pd.read_csv(D / f"chain_{name}_cusp_end.csv", low_memory=False)
        old = d.old_hmf2_error_m / 1e3
        new = pd.to_numeric(d.new_hmf2_error_m, errors="coerce") / 1e3
        a = ax[k]
        lim = 320
        a.plot([-lim, lim], [-lim, lim], color="0.6", lw=0.8)
        a.axhspan(-50, 50, color="0.93", zorder=0)
        miss = old.abs() > 50
        moved = (new - old).abs() > 1
        a.scatter(old[~moved], new[~moved], s=6, color="0.55", label="unchanged")
        a.scatter(old[moved & ((new.abs() - old.abs()) < -10)], new[moved & ((new.abs() - old.abs()) < -10)], s=12, color="tab:green", label="better by over 10 km")
        a.scatter(old[moved & ((new.abs() - old.abs()) > 10)], new[moved & ((new.abs() - old.abs()) > 10)], s=14, color="tab:red", label="worse by over 10 km")
        a.scatter(old[moved & ((new.abs() - old.abs()).abs() <= 10)], new[moved & ((new.abs() - old.abs()).abs() <= 10)], s=8, color="tab:blue", label="within 10 km")
        a.set_xlim(-lim, 120)
        a.set_ylim(-lim, 150)
        a.set_xlabel("hmF2 error, current tracker (km)")
        a.set_ylabel("hmF2 error, with cusp_end (km)")
        a.set_title(title, fontsize=10)
        if k == 0:
            a.legend(loc="lower right", fontsize=8, frameon=True)
        a.text(0.03, 0.97, f"misses over 50 km: {int(miss.sum())} to {int((new.abs() > 50).sum())}\nover 100 km: {int((old.abs() > 100).sum())} to {int((new.abs() > 100).sum())}",
               transform=a.transAxes, va="top", fontsize=8.5)
    a = ax[2]
    d = pd.read_csv(D / "chain_fresh_cusp_end.csv", low_memory=False)
    d["new"] = pd.to_numeric(d.new_hmf2_error_m, errors="coerce") / 1e3
    d["old"] = d.old_hmf2_error_m / 1e3
    x = np.arange(2)
    w = 0.26
    vals = {"current tracker": [], "cusp_end": [], "cusp_end and flagged profiles left out": []}
    flag = d.new_peak_unreliable.astype(str).eq("True")
    for alt in (500, 700):
        g = d[d.alt_km == alt]
        f = flag[g.index]
        vals["current tracker"].append(wrms(g.old.to_numpy(), g.w.to_numpy()))
        vals["cusp_end"].append(wrms(g.new.to_numpy(), g.w.to_numpy()))
        vals["cusp_end and flagged profiles left out"].append(wrms(g.new[~f].to_numpy(), g.w[~f].to_numpy()))
    for i, (lab, v) in enumerate(vals.items()):
        b = a.bar(x + (i - 1) * w, v, w, label=lab, color=["0.6", "tab:green", "tab:blue"][i])
        for xx, vv in zip(x + (i - 1) * w, v, strict=True):
            a.text(xx, vv + 1, f"{vv:.0f}", ha="center", fontsize=8.5)
        del b
    a.set_xticks(x, ["500 km", "700 km"])
    a.set_ylabel("hmF2 RMS error (km), fresh draw")
    a.set_title("RMS error", fontsize=10)
    a.legend(fontsize=8, loc="upper left")
    a.set_ylim(0, 95)
    fig.tight_layout()
    out = ROOT / "docs" / "figures" / "hmf2_misses_cusp_end.png"
    fig.savefig(out, dpi=150)
    print(f"wrote {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
