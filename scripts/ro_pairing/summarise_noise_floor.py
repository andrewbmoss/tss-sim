"""Summarise radar_noise_floor.py output: radar noise by site and local-time class, and the topside agreement with it removed.

Usage: summarise_noise_floor.py <ref_dir>   (reads noise_<radar>.csv, writes summary_noise_floor.md)
The adjusted topside error is sqrt(max(rms_ln^2 - sigma^2, 0)), sigma being the radar noise of the mean profile.
Both noise estimates are upper bounds (they include real variation), so the adjusted share is an upper bound on the
agreement of the occultation with the radar without random radar noise; radar systematic error is not removed.
Bootstrap over days, 2000 draws, seed 20270101.
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

LN = float(np.log(1.2))
RADARS = [("jicamarca", "Jicamarca"), ("ao", "Arecibo"), ("mlh", "Millstone Hill")]


def lt_class(h):
    return "day 08-16" if 8 <= h < 16 else "dusk 16-20" if 16 <= h < 20 else "night 20-05" if (h >= 20 or h < 5) else "dawn 05-08"


def boot_ci(df, f, n=2000):
    rng = np.random.default_rng(20270101)
    groups = {d: g for d, g in df.groupby("day")}
    days = list(groups)
    v = [f(pd.concat([groups[d] for d in rng.choice(days, len(days))])) for _ in range(n)]
    return f(df), np.nanpercentile(v, 2.5), np.nanpercentile(v, 97.5)


def pct(t):
    return f"{100*t[0]:.0f} % ({100*t[1]:.0f} to {100*t[2]:.0f})"


def main(ref):
    ref = Path(ref)
    frames = []
    for c, name in RADARS:
        d = pd.read_csv(ref / f"noise_{c}.csv")
        d["site"] = name
        d["cls"] = d.lt_h.map(lt_class)
        frames.append(d)
    allp = pd.concat(frames, ignore_index=True)
    # one sigma per pair: the smaller of the two upper bounds, so that real variation is removed as far as the data allow
    allp["sigma"] = allp[["sigma_split", "sigma_smooth"]].min(axis=1)
    allp["adj"] = np.sqrt(np.maximum(allp.rms_ln ** 2 - allp.sigma.fillna(0) ** 2, 0.0))
    L = ["# Radar noise floor of the topside comparison (primary window, check added after scoring)\n"]
    L.append("Noise is the random error of the radar mean profile in ln Ne over the comparison heights (1 ln unit is about a factor 2.7, 0.182 ln is 20 %).  `split` is the alternate-half estimate, `smooth` the scatter about a quadratic, `quoted` the Madrigal DNE propagated as in the pair builder.  Medians with the 16th to 84th percentile of pairs.\n")
    L.append("| site | local time | pairs | split (ln) | smooth (ln) | quoted (ln) | median topside Ne (m-3) | pairs with noise above 0.182 ln |\n|---|---|---|---|---|---|---|---|")
    def q(x):
        x = x.dropna()
        return f"{x.median():.2f} ({x.quantile(.16):.2f} to {x.quantile(.84):.2f})" if len(x) else "n/a"
    for name in [n for _, n in RADARS] + ["All"]:
        sub = allp if name == "All" else allp[allp.site == name]
        for cls in ["all", "day 08-16", "dusk 16-20", "night 20-05", "dawn 05-08"]:
            s = sub if cls == "all" else sub[sub.cls == cls]
            if len(s) < 20:
                continue
            frac = float((s.sigma > LN).sum()) / max(int(s.sigma.notna().sum()), 1)
            L.append(f"| {name} | {cls} | {len(s)} | {q(s.sigma_split)} | {q(s.sigma_smooth)} | {q(s.sigma_quoted)} | {s.median_ne_topside.median():.1e} | {100*frac:.0f} % |")
    L.append("\nShare of pairs with a topside RMS ln error under 20 % (0.182 ln), measured and with the radar noise removed in quadrature (bootstrap over days, 2.5th to 97.5th percentile):\n")
    L.append("| site | local time | pairs | measured | radar noise removed (upper bound) | pairs where noise alone exceeds the level |\n|---|---|---|---|---|---|")
    for name in [n for _, n in RADARS] + ["All"]:
        sub = allp if name == "All" else allp[allp.site == name]
        for cls in ["all", "day 08-16", "night 20-05"]:
            s = sub if cls == "all" else sub[sub.cls == cls]
            if len(s) < 30 or s.day.nunique() < 10:
                continue
            m = boot_ci(s, lambda x: float((x.rms_ln <= LN).mean()))
            a = boot_ci(s, lambda x: float((x.adj <= LN).mean()))
            above = float((s.sigma > LN).mean())
            L.append(f"| {name} | {cls} | {len(s)} | {pct(m)} | {pct(a)} | {100*above:.0f} % |")
    L.append("\nMedian topside RMS ln error, measured and with the noise removed, and the share of the squared error that the noise accounts for (median over pairs of sigma^2 / rms_ln^2, capped at 1):\n")
    L.append("| site | local time | measured rms (ln) | adjusted rms (ln) | noise share of squared error |\n|---|---|---|---|---|")
    for name in [n for _, n in RADARS] + ["All"]:
        sub = allp if name == "All" else allp[allp.site == name]
        for cls in ["all", "day 08-16", "night 20-05"]:
            s = sub if cls == "all" else sub[sub.cls == cls]
            if len(s) < 30:
                continue
            share = np.minimum((s.sigma.fillna(0) ** 2) / (s.rms_ln ** 2), 1.0)
            L.append(f"| {name} | {cls} | {s.rms_ln.median():.2f} | {s.adj.median():.2f} | {100*share.median():.0f} % |")
    (ref / "summary_noise_floor.md").write_text("\n".join(L) + "\n", encoding="utf8")
    print("\n".join(L))


if __name__ == "__main__":
    main(sys.argv[1])
