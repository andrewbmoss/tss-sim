"""Layer: scripts
WP: WP7
Claims: C2
Status: exploratory
Requirements: SCI-05, SCI-07

The 40 m against 20 m comparison of the WP7 sweep, scene by scene, from the stored runs (no chain is run).

It joins ``data/reference/wp7_p3_sweep`` (5, 10, 20 m) with ``wp7_p3_sweep_40m_startrule`` (40 m) on the same scenes and
prints, by altitude and antenna length: the share of scenes whose start (``f0_hz`` over the true plasma frequency at the
spacecraft) is below 0.8 or above 1.1 of it, the SCI-07 failure share for each kind of start, and how the wrong starts
nest from one antenna to the next.  The start methods of the wrong starts are listed for 900 and 1400 km.

    python scripts/wp7_40m_diagnosis.py [data/reference]

Exploratory: it is not a pinned study, and every figure it prints is a share of 100 scenes per cell (400 per altitude).
"""

from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd

PATTERN = r"wp7_a1_(\d+)km_(\d+)m_(o\d)_(min|max)$"
SCI07_THRESHOLD_M = 20.0e3
LOW, HIGH = 0.8, 1.1


def load(ref: Path) -> pd.DataFrame:
    """The 5, 10 and 20 m runs of the sweep and the 40 m runs of the rerun, with the start relative to f_N."""
    parts = []
    for folder, keep in (("wp7_p3_sweep", lambda a: a != 40), ("wp7_p3_sweep_40m_startrule", lambda a: a == 40)):
        df = pd.read_csv(ref / folder / "trade_space_runs.csv", low_memory=False)
        m = df.configuration.str.extract(PATTERN)
        df = df[m[0].notna()].copy()
        m = m[m[0].notna()]
        df["alt"], df["ant"], df["cls"], df["sol"] = m[0].astype(int), m[1].astype(int), m[2], m[3]
        parts.append(df[df.ant.map(keep)])
    full = pd.concat(parts)
    full["rel"] = full.f0_hz / full.fn_sat_true_hz
    full["wrong"] = (full.rel < LOW) | (full.rel > HIGH)
    full["fail7"] = ~(full.sci07_m <= SCI07_THRESHOLD_M)
    return full


def main(argv: list[str] | None = None) -> int:
    ref = Path((argv or sys.argv[1:] or ["data/reference"])[0])
    full = load(ref)
    print("alt  ant  n   low   high  SCI-07 fail: all  low  high  right-start")
    for alt in (500, 700, 900, 1400):
        for ant in (5, 10, 20, 40):
            s = full[(full.alt == alt) & (full.ant == ant)]
            lo, hi = s.rel < LOW, s.rel > HIGH
            ok = ~(lo | hi)
            print(f"{alt:4d} {ant:3d} {len(s):4d} {lo.mean():.3f} {hi.mean():.3f}  {s.fail7.mean():.3f}  "
                  f"{s[lo].fail7.mean():.2f} {s[hi].fail7.mean():.2f} {s[ok].fail7.mean():.3f}")
    key = ["alt", "cls", "sol", "index"]
    print("\nWrong starts nest: share of the scenes with a wrong start at one antenna that are wrong at another")
    for alt in (900, 1400):
        w40 = full[(full.ant == 40) & (full.alt == alt)].set_index(key[1:])
        bad = w40[w40.wrong].index
        shares = {}
        for ant in (5, 10, 20):
            other = full[(full.ant == ant) & (full.alt == alt)].set_index(key[1:])
            shares[ant] = round(float(other.loc[bad].wrong.mean()), 2)
        print(f"{alt} km: {len(bad)} wrong starts at 40 m; also wrong at 5/10/20 m: {shares}")
    print("\nStart method of the wrong starts (wrong / all) at 900 and 1400 km, by antenna")
    for alt in (900, 1400):
        t = full[full.alt == alt]
        print(alt, t.groupby(["f0_method", "ant"]).wrong.agg(["sum", "size"]).unstack().fillna(0).astype(int).to_string())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
