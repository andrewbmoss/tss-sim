"""Study 2 of the Jackson lamina law, the TOPIST-only sets: every selectable TOPIST pass of a directory through the
``as_scaled`` stage of :mod:`tss.studies.wp6_scaled_f2` with both laws.  Exploratory, not citable.

    python scripts/lamina_law_topist_sets.py --dir <TOPIST files> --out <csv> [--workers 4]

Rows: per file and law, the height difference to TOPIST's own profile at the same plasma frequency (median, median absolute),
hmF2 and NmF2 against TOPIST's scaled foF2/hmF2.  TOPIST's profile is itself a fit to the trace, not a truth.  The selection
rule is the study's own (:func:`tss.studies.wp6_scaled_f2.selectable`), which looks at TOPIST's file only.
"""

from __future__ import annotations

import argparse
import csv
import math
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from typing import Any

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))


def work(job: tuple[str, str]) -> dict[str, Any]:
    from lamina_law_isr_study import run_one

    path, law = job
    base = {"file": Path(path).name, "law": law, "error": ""}
    try:
        r = run_one(Path(path), law)
        rec = r["rec"]
        d = r["dh_topist"]
        base.update(year=rec.year, doy=rec.doy, lat_deg=rec.lat_deg, quality=rec.quality, n_levels=int(r["alt_km"].size),
                    dh_n=int(d.size), dh_median_km=float(np.median(d)) if d.size else math.nan,
                    dh_abs_median_km=float(np.median(np.abs(d))) if d.size else math.nan,
                    hm_km=r["hm"], hm_topist_km=r["hm_topist"], nm=r["nm"], nm_topist=r["nm_topist"])
    except Exception as exc:  # noqa: BLE001
        base["error"] = f"{type(exc).__name__}: {str(exc)[:120]}"
    return base


def main(argv: list[str]) -> int:
    from tss.data import spdf_topist as tp
    from tss.studies.wp6_scaled_f2 import selectable

    ap = argparse.ArgumentParser()
    ap.add_argument("--dir", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--workers", type=int, default=4)
    a = ap.parse_args(argv)
    files = []
    for p in sorted(a.dir.glob("*topist_avg_bin.asc")):
        try:
            ok, _ = selectable(tp.read_topist(p))
        except Exception:  # noqa: BLE001
            continue
        if ok:
            files.append(p)
    jobs = [(str(p), law) for p in files for law in ("linear_f", "jackson")]
    print(f"{len(files)} selectable files, {len(jobs)} runs", flush=True)
    with ProcessPoolExecutor(max_workers=a.workers) as ex:
        rows = list(ex.map(work, jobs, chunksize=2))
    keys: list[str] = []
    for r in rows:
        keys += [k for k in r if k not in keys]
    with open(a.out, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=keys)
        w.writeheader()
        w.writerows(rows)
    print(f"wrote {a.out}: {len(rows)} rows, {sum(1 for r in rows if r['error'])} errors")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
