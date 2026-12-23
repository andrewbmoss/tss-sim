"""How well defined is the scene's peak that hmF2 is scored against?  (a diagnostic for ``lamina_law_hmf2_diag.py``)

    python scripts/lamina_law_hmf2_scene.py results/lamina_law_hmf2_rows.csv [more rows files]

``MeasuredTopside`` completes an ISIS-1 profile below its lowest recorded point with an alpha-Chapman cap whose peak is IRI's
(``hmf2_iri_km``, pushed up to at most 30 km under the lowest point) and whose density is ``max(1.15 n_low, foF2_IRI^2 / 80.6)``.
When the second term is the smaller the cap rises only 15 % from the lowest recorded density to the peak, a flat top, and the
altitude of its maximum on the 5 km grid is not well determined.  This prints, per record, the width of the scene's top (the
height range within 5 % of the scene's NmF2) and the hmF2 errors of both laws and of the oracle by tertile of that width.
"""

from __future__ import annotations

import csv
import sys
from dataclasses import replace  # noqa: F401  (kept for parity with the diag script)

import numpy as np


def main(argv: list[str]) -> int:
    from tss.studies import isis1_retrieval as iso
    from tss.studies.wp4_dispersion import MeasuredTopside

    recs = iso.select_records([4, 5, 6, 7, 8, 9], None)
    rows = []
    for f in argv:
        with open(f, encoding="utf-8") as fh:
            rows += [r for r in csv.DictReader(fh) if not r.get("error")]
    by = {(r["index"], r["clutter"], r["law"]): r for r in rows}
    keys = sorted({(i, c) for (i, c, _l) in by if (i, c, "linear_f") in by and (i, c, "jackson") in by})
    alt = np.arange(9.0e4, 2.0e6 + 1.0, 5.0e3)
    info: dict[str, dict[str, float]] = {}
    for i in sorted({k[0] for k in keys}):
        p = recs[int(i)]
        sc = MeasuredTopside(p)
        st = sc.state_at(float(p.lat_deg), float(p.lon_deg), p.epoch.strftime("%Y-%m-%dT%H:%M:%SZ"), alt)
        ne = np.asarray(st.ne, dtype=float)
        k = int(np.argmax(ne))
        top = np.flatnonzero(ne >= 0.95 * ne[k])
        ex = dict(getattr(p, "extra", {}) or {})
        fo = float(ex.get("fof2_iri_mhz", 0.0) or 0.0) * 1e6
        n_low = float(np.exp(sc.ln[0]))
        info[i] = {"width_km": (alt[top.max()] - alt[top.min()]) / 1e3 + 5.0, "floor": float(1.15 * n_low >= fo**2 / 80.6),
                   "rise": float(ne[k] / n_low - 1.0), "hm_km": alt[k] / 1e3, "h_low_km": sc.h_low / 1e3}
    w = np.array([info[k[0]]["width_km"] for k in keys])
    fl = np.array([info[k[0]]["floor"] for k in keys])
    rise = np.array([info[k[0]]["rise"] for k in keys])

    def g(law: str, tag: str) -> np.ndarray:
        out = []
        for k in keys:
            try:
                out.append(float(by[(*k, law)][f"hmf2_err_{tag}_m"]))
            except (ValueError, KeyError):
                out.append(np.nan)
        return np.array(out)

    d, j, od = g("linear_f", "full"), g("jackson", "full"), g("linear_f", "oracle")
    print(f"{len(keys)} runs of {len(set(k[0] for k in keys))} records.  The cap's density is the 1.15 n_low floor (flat top) in {np.mean(fl) * 100:.0f} % of runs; "
          f"the rise from the lowest recorded density to the scene's NmF2 has median {np.median(rise) * 100:.0f} % (quartiles {np.percentile(rise, 25) * 100:.0f} to {np.percentile(rise, 75) * 100:.0f} %).")
    print(f"Width of the scene's top (within 5 % of its NmF2), km: median {np.median(w):.0f}, quartiles {np.percentile(w, 25):.0f} to {np.percentile(w, 75):.0f}.\n")
    print("| Width of the scene's top | runs | default full | jackson full | oracle | jackson less default (median of paired |err|) |")
    print("|---|---|---|---|---|---|")
    e = np.percentile(w, [0, 33.3, 66.7, 100])
    for a, b in zip(e[:-1], e[1:], strict=True):
        m = (w >= a) & (w <= b)
        ad = lambda v, m=m: f"{np.nanmedian(np.abs(v[m])) / 1e3:.1f}"  # noqa: E731
        dj = np.nanmedian((np.abs(j) - np.abs(d))[m]) / 1e3
        print(f"| {a:.0f} to {b:.0f} km | {int(m.sum())} | {ad(d)} | {ad(j)} | {ad(od)} | {dj:+.1f} |")
    print("\n| Cap density | runs | default full | jackson full | oracle |")
    print("|---|---|---|---|---|")
    for lab, m in (("floor 1.15 n_low (flat top)", fl == 1.0), ("IRI foF2 (a real peak)", fl == 0.0)):
        ad = lambda v, m=m: f"{np.nanmedian(np.abs(v[m])) / 1e3:.1f}"  # noqa: E731
        print(f"| {lab} | {int(m.sum())} | {ad(d)} | {ad(j)} | {ad(od)} |")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
