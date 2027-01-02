"""Layer: scripts
WP: WP7
Claims: C2
Status: exploratory
Requirements: SCI-01

Summary table of the chain-level trials of ``hmf2_miss_trials`` (1 January 2027).

    python scripts/hmf2_miss_trialtable.py [--data data/exploratory/hmf2_misses]

Per trial: the scenes that missed by over 50 km in the pin (median and RMS of the new error, how many are under 20 km and under 50 km), the
controls (scenes with a good pinned result) made worse or better by over 10 km, and the RMS over all in-band scenes of each altitude when the
misses are taken as run and the rest is estimated from the controls.  Writes ``trial_table.md``.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--data", type=Path, default=Path("data/exploratory/hmf2_misses"))
    a = ap.parse_args(argv)
    from hmf2_miss_common import load
    from hmf2_miss_figures import _pop_rms

    d = load()
    d = d[d.ok].reset_index(drop=True)
    pin = d.set_index(["cell", "index"])
    rows = []
    for p in sorted(a.data.glob("trial_*.csv")):
        if p.name == "trial_table.md":
            continue
        t = pd.read_csv(p)
        name = p.stem[len("trial_"):]
        t = t.set_index(["cell", "index"])
        old = pin.hm_err_km.reindex(t.index)
        new = t.hmf2_error_m / 1e3
        big = (t.role == "miss") & (old.abs() > 50)
        ctl = t.role == "control"
        nb = new[big].abs()
        rows.append({
            "trial": name, "misses_n": int(big.sum()), "median_abs_km": nb.median(), "rms_km": float(np.sqrt((nb**2).mean())),
            "under20": int((nb < 20).sum()), "under50": int((nb < 50).sum()),
            "ctl_worse10": int(((new[ctl].abs() - old[ctl].abs()) > 10).sum()), "ctl_better10": int(((old[ctl].abs() - new[ctl].abs()) > 10).sum()),
            "ctl_n": int(ctl.sum()), "ctl_nan": int(new[ctl].isna().sum()),
            "rms500": _pop_rms(t.reset_index(), None, d, 500), "rms700": _pop_rms(t.reset_index(), None, d, 700),
        })
    base = {"rms500": _pop_rms(None, None, d, 500), "rms700": _pop_rms(None, None, d, 700)}
    out = pd.DataFrame(rows)
    lines = ["| trial | misses (over 50 km in the pin) | median abs error (km) | RMS (km) | under 20 km | under 50 km | controls worse by over 10 km | controls better by over 10 km | RMS 500 km (km) | RMS 700 km (km) |",
             "|---|---|---|---|---|---|---|---|---|---|",
             f"| pinned | {int(len(out) and out.misses_n.iloc[0])} | | | 0 | 0 | 0 | 0 | {base['rms500']:.1f} | {base['rms700']:.1f} |"]
    for _, r in out.iterrows():
        lines.append(f"| {r.trial} | {r.misses_n} | {r.median_abs_km:.1f} | {r.rms_km:.1f} | {r.under20} | {r.under50} | {r.ctl_worse10} of {r.ctl_n} | "
                     f"{r.ctl_better10} of {r.ctl_n} | {r.rms500:.1f} | {r.rms700:.1f} |")
    text = "\n".join(lines)
    (a.data / "trial_table.md").write_text(text + "\n", encoding="utf-8")
    print(text)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
