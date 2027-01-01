"""Pooled summary over radars from the per-pair CSVs written by score_pairs.py (protocol Section 6).

Usage: pool_sites.py <ref_dir> [window]   -> writes <ref_dir>/summary_pooled.md
Bootstrap over radar-days, 2000 draws, seed 20270101, as in the protocol.
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

RADARS = [("jicamarca", "Jicamarca (equatorial)"), ("ao", "Arecibo (low latitude)"), ("mlh", "Millstone Hill (mid-latitude)")]
LN = float(np.log(1.2))


def ci(df, f, n=2000, seed=20270101):
    rng = np.random.default_rng(seed)
    days = df["key"].unique()
    groups = {d: g for d, g in df.groupby("key")}
    vals = []
    for _ in range(n):
        pick = rng.choice(days, len(days))
        s = pd.concat([groups[d] for d in pick])
        vals.append(f(s))
    return f(df), np.nanpercentile(vals, 2.5), np.nanpercentile(vals, 97.5)


def fmt(t, pct=True):
    k = 100.0 if pct else 1.0
    return f"{k*t[0]:.0f} % ({k*t[1]:.0f} to {k*t[2]:.0f})" if pct else f"{t[0]:.1f} ({t[1]:.1f} to {t[2]:.1f})"


def main(ref: str, window: str = "primary") -> None:
    ref_p = Path(ref)
    frames = []
    for code, _ in RADARS:
        d = pd.read_csv(ref_p / f"pairs_{code}_{window}.csv")
        d["radar"] = code
        d["key"] = code + "_" + d["day"].astype(str)
        frames.append(d)
    allp = pd.concat(frames, ignore_index=True)
    allp["topok"] = allp["rms_ln"] <= LN
    allp["good"] = allp["good_peak"].astype(bool)
    L = [f"# Pooled over radars, {window} window\n"]
    L.append("| radar | pairs | days | within 10 km | within 20 km | within 40 km | median dh (km) | good peak | topside under 20 %, all | good peak | bad peak |\n|---|---|---|---|---|---|---|---|---|---|---|")
    groups = [(name, allp[allp.radar == c]) for c, name in RADARS] + [("All three", allp)]
    for name, d in groups:
        row = [name, str(len(d)), str(d.key.nunique())]
        for lim in (10, 20, 40):
            row.append(fmt(ci(d, lambda s, lim=lim: float((s.dh_km.abs() <= lim).mean()))))
        row.append(f"{d.dh_km.median():+.0f}")
        row.append(fmt(ci(d, lambda s: float(s.good.mean()))))
        row.append(fmt(ci(d, lambda s: float(s.topok.mean()))))
        g, b = d[d.good], d[~d.good]
        row.append(fmt(ci(g, lambda s: float(s.topok.mean()))) if len(g) >= 30 else f"n={len(g)}")
        row.append(fmt(ci(b, lambda s: float(s.topok.mean()))) if len(b) >= 30 else f"n={len(b)}")
        L.append("| " + " | ".join(row) + " |")
    L.append("\nRMS dh by radar (km): " + ", ".join(f"{name.split(' (')[0]} {np.sqrt((d.dh_km**2).mean()):.0f}" for name, d in groups))
    L.append("\nShare with an RMS topside error under 20 % (RMS of ln ratio at most ln 1.2), per 30 km of height above the higher peak, as in the protocol.")
    (ref_p / "summary_pooled.md").write_text("\n".join(L) + "\n", encoding="utf8")
    print("\n".join(L))


if __name__ == "__main__":
    main(*sys.argv[1:3])
