"""Layer: scripts
WP: WP6
Claims: C2
Status: exploratory

The cross-mode test on TOPIST's scaled O and X traces.

Exploratory, not strict, not citable.  For every ISIS-2 ionogram of the radar-coincidence set that passes ``wp6_scaled_f2.selectable`` (read from
``--storage``/``topist_isr``), the O trace TOPIST scaled is inverted alone (``MagnetoionicLaminationRetrieval``, no X) and
:func:`tss.l4_retrieval.cross_mode.cross_mode_check` compares the X trace TOPIST scaled with the one the profile predicts.  TOPIST's traces are
inconsistent with one profile by tens of kilometres (O 42 km, X 26 km on the forward round trip), so a share of ``inconsistent`` is expected here
and is a statement about the scaled traces.  The result is also split by whether the X trace reaches the measured profile.

``python scripts/cross_mode_topist.py --storage C:/Users/Andrew/mcp_code_executor/storage --out results/cross_mode_topist``
"""

from __future__ import annotations

import argparse
import collections
import json
import sys
import warnings
from multiprocessing import Pool
from pathlib import Path
from typing import Any

import numpy as np


def one(job: tuple[str, str, float]) -> dict[str, Any]:
    storage, name, diff_km = job
    warnings.filterwarnings("ignore")
    from tss.data import spdf_topist as tp
    from tss.l4_retrieval import MagnetoionicLaminationRetrieval
    from tss.l4_retrieval.cross_mode import cross_mode_check
    from tss.studies import wp6_scaled_f2 as w

    rec = tp.read_topist(str(Path(storage) / "topist_isr" / name))
    out: dict[str, Any] = {"name": name, "error": ""}
    ok, why = w.selectable(rec)
    if not ok:
        out["error"] = f"not selectable: {why}"
        return out
    try:
        ion = w.build_ionogram(rec)
        plat = w.platform_for(rec)
        labels = [str(m).upper() for m in ion.modes]
        o_only = type(ion)(freq_hz=ion.freq_hz, virtual_range_m=np.asarray(ion.virtual_range_m)[:, [labels.index("O")]],
                           snr_db=np.full((np.asarray(ion.freq_hz).size, 1), np.nan), modes=("O",), flags=ion.flags)
        prof = MagnetoionicLaminationRetrieval(field=rec.dipole_field).invert(o_only, plat)
        cm = cross_mode_check(ion, prof, plat, rec.dipole_field, diff_km=diff_km)
        out.update(verdict=cm.verdict, reason=cm.reason, n_x=cm.n_x, n_compared=cm.n_compared, median_km=cm.median_abs_km, p90_km=cm.p90_abs_km,
                   scatter=cm.scatter_frac, bands=cm.bands)
    except Exception as exc:
        out["error"] = f"{type(exc).__name__}: {str(exc)[:120]}"
    return out


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--storage", required=True, type=Path)
    ap.add_argument("--out", required=True, type=Path)
    ap.add_argument("--diff-km", type=float, default=15.0, help="difference that makes an X sample off (default 15)")
    ap.add_argument("--workers", type=int, default=4)
    a = ap.parse_args()
    names = sorted({h["topist"] for h in json.load(open(a.storage / "topist_isr_index.json"))})
    with Pool(a.workers) as pool:
        res = pool.map(one, [(str(a.storage), n, a.diff_km) for n in names], chunksize=1)
    a.out.mkdir(parents=True, exist_ok=True)
    json.dump(res, open(a.out / "cross_mode_topist.json", "w"), indent=1, default=str)
    ok = [r for r in res if not r["error"]]
    cnt = collections.Counter(r["verdict"] for r in ok)
    lines = [f"{len(res)} TOPIST ionograms, {len(ok)} checked, {len(res) - len(ok)} not (errors or not selectable)",
             "verdicts: " + ", ".join(f"{k} {v}" for k, v in sorted(cnt.items()))]
    for v in ("consistent", "inconsistent"):
        s = [r for r in ok if r["verdict"] == v]
        if s:
            lines.append(f"  {v}: median difference {np.median([r['median_km'] for r in s]):.1f} km, 90th percentile {np.median([r['p90_km'] for r in s]):.1f} km, "
                         f"samples compared median {np.median([r['n_compared'] for r in s]):.0f}")
    reasons = collections.Counter(r["reason"][:60] for r in ok if r["verdict"] == "cannot_check")
    lines += [f"  cannot_check because: {k} ({v})" for k, v in reasons.most_common()]
    (a.out / "cross_mode_topist.txt").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))


if __name__ == "__main__":
    sys.exit(main())
