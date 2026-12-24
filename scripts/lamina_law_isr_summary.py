"""Study 2 of the Jackson lamina law: the tables.  Exploratory, not citable.

    python scripts/lamina_law_isr_summary.py --isr results/lamina_law_isr_rows.csv [--sets name=csv ...]

``--isr``: rows of ``lamina_law_isr_study.py`` (the ISR-coincident ionograms: TOPIST's profile and scaled peak, and the radar's).
``--sets``: rows of ``lamina_law_topist_sets.py`` (TOPIST only, on more passes), each as ``label=path``.
The paired change is jackson less default in the absolute error of an ionogram; the interval is a bootstrap over passes (2000 draws,
seed 1) of the median over ionograms.
"""

from __future__ import annotations

import argparse
import csv
import math
import sys

import numpy as np


def f(v: str | None) -> float:
    try:
        return float(v) if v not in (None, "") else math.nan
    except ValueError:
        return math.nan


def boot(vals: list[float], groups: list[str]) -> tuple[float, float, float, int]:
    v, g = np.asarray(vals, float), np.asarray(groups)
    ok = np.isfinite(v)
    v, g = v[ok], g[ok]
    if not v.size:
        return math.nan, math.nan, math.nan, 0
    ids = np.unique(g)
    parts = [v[g == i] for i in ids]
    rng = np.random.default_rng(1)
    meds = np.array([np.median(np.concatenate([parts[j] for j in rng.integers(0, len(parts), len(parts))])) for _ in range(2000)])
    lo, hi = np.percentile(meds, [2.5, 97.5])
    return float(np.median(v)), float(lo), float(hi), len(ids)


def cell(d: list[float], j: list[float], groups: list[str]) -> str:
    ch = [b - a for a, b in zip(d, j, strict=True)]
    m, lo, hi, np_ = boot(ch, groups)
    dd = np.asarray([x for x, y in zip(d, j, strict=True) if math.isfinite(x) and math.isfinite(y)])
    jj = np.asarray([y for x, y in zip(d, j, strict=True) if math.isfinite(x) and math.isfinite(y)])
    if not dd.size:
        return "n/a"
    bt = int(np.sum(np.asarray(ch)[np.isfinite(ch)] < -0.5))
    wr = int(np.sum(np.asarray(ch)[np.isfinite(ch)] > 0.5))
    return f"{np.median(dd):.1f} / {np.median(jj):.1f} | {m:+.2f} [{lo:+.2f}, {hi:+.2f}] | {dd.size} ({np_} passes) | {bt} / {wr}"


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--isr", required=True)
    ap.add_argument("--sets", nargs="*", default=[])
    a = ap.parse_args(argv)
    rows = list(csv.DictReader(open(a.isr, encoding="utf-8")))
    by = {(r["name"], r["law"]): r for r in rows}
    names = sorted({r["name"] for r in rows})
    pas = [by[(n, "linear_f")]["pass"] for n in names]

    def col(k: str, law: str) -> list[float]:
        return [f(by[(n, law)].get(k)) for n in names]

    print(f"{len(names)} ionograms on {len(set(pas))} passes (date, radar): " + "; ".join(sorted(set(pas))))
    dist = [f(by[(n, 'linear_f')]['distance_km']) for n in names]
    dt = [f(by[(n, 'linear_f')]['radar_dt_s']) for n in names]
    sp = [f(by[(n, 'linear_f')]['radar_spacing_km']) for n in names]
    print(f"Satellite to radar distance: median {np.nanmedian(dist):.0f} km (range {np.nanmin(dist):.0f} to {np.nanmax(dist):.0f}); "
          f"radar profile nearest in time: median {np.nanmedian(dt):.0f} s (max {np.nanmax(dt):.0f} s); radar height spacing: median {np.nanmedian(sp):.1f} km.")
    sh = [f(by[(n, 'jackson')]['law_shift_median_km']) for n in names]
    print(f"The law's own effect on the retrieved heights at the same density (jackson less default, median over an ionogram's levels): "
          f"median {np.nanmedian(sh):.2f} km, quartiles {np.nanpercentile(sh, 25):.2f} to {np.nanpercentile(sh, 75):.2f} km.\n")

    print("| Quantity (km or %) | median abs error default / jackson | paired change (jackson less default), median [95 % interval over passes] | ionograms | better / worse (>0.5) |")
    print("|---|---|---|---|---|")
    d = col("dh_topist_abs_median_km", "linear_f")
    j = col("dh_topist_abs_median_km", "jackson")
    print(f"| profile height vs TOPIST's profile at the same plasma frequency (median |dh| per ionogram) | {cell(d, j, pas)} |")
    d = [abs(x - y) for x, y in zip(col("hm_km", "linear_f"), col("hm_topist_km", "linear_f"), strict=True)]
    j = [abs(x - y) for x, y in zip(col("hm_km", "jackson"), col("hm_topist_km", "jackson"), strict=True)]
    print(f"| hmF2 vs TOPIST's scaled hmF2 | {cell(d, j, pas)} |")
    d = [abs(x / y - 1) * 100 for x, y in zip(col("nm", "linear_f"), col("nm_topist", "linear_f"), strict=True)]
    j = [abs(x / y - 1) * 100 for x, y in zip(col("nm", "jackson"), col("nm_topist", "jackson"), strict=True)]
    print(f"| NmF2 vs TOPIST's scaled foF2 (%) | {cell(d, j, pas)} |")
    rhm = col("radar_hmf2_km", "linear_f")
    d = [abs(x - y) for x, y in zip(col("hm_km", "linear_f"), rhm, strict=True)]
    j = [abs(x - y) for x, y in zip(col("hm_km", "jackson"), rhm, strict=True)]
    print(f"| hmF2 vs the radar's peak height | {cell(d, j, pas)} |")
    rnm = col("radar_nmf2", "linear_f")
    d = [abs(x / y - 1) * 100 for x, y in zip(col("nm", "linear_f"), rnm, strict=True)]
    j = [abs(x / y - 1) * 100 for x, y in zip(col("nm", "jackson"), rnm, strict=True)]
    print(f"| NmF2 vs the radar's peak density (%) | {cell(d, j, pas)} |")
    n_ok = [f(by[(n, 'linear_f')].get('dh_radar_n')) for n in names]
    d = [x if (math.isfinite(k) and k >= 3) else math.nan for x, k in zip(col("dh_radar_abs_median_km", "linear_f"), n_ok, strict=True)]
    j = [x if (math.isfinite(k) and k >= 3) else math.nan for x, k in zip(col("dh_radar_abs_median_km", "jackson"), n_ok, strict=True)]
    print(f"| retrieved height at matched density vs the radar's topside (above its peak; ionograms with >= 3 levels in range) | {cell(d, j, pas)} |")

    print("\nPer ionogram (km; hmF2 ours default / jackson, TOPIST's, the radar's; median |dh| to TOPIST's profile default / jackson; "
          "median |dh| to the radar's topside default / jackson (levels)):\n")
    print("| ionogram | pass | dist km | hmF2 d / j | TOPIST | radar | |dh| TOPIST d / j | |dh| radar d / j (n) |")
    print("|---|---|---|---|---|---|---|---|")
    for n in names:
        r, q = by[(n, "linear_f")], by[(n, "jackson")]
        print(f"| {n} | {r['pass']} | {f(r['distance_km']):.0f} | {f(r['hm_km']):.0f} / {f(q['hm_km']):.0f} | {f(r['hm_topist_km']):.0f} | "
              f"{f(r['radar_hmf2_km']):.0f} | {f(r['dh_topist_abs_median_km']):.1f} / {f(q['dh_topist_abs_median_km']):.1f} | "
              f"{f(r['dh_radar_abs_median_km']):.1f} / {f(q['dh_radar_abs_median_km']):.1f} ({r.get('dh_radar_n', '0')}) |")

    for spec in a.sets:
        label, path = spec.split("=", 1)
        sr = [r for r in csv.DictReader(open(path, encoding="utf-8")) if not r["error"]]
        sb = {(r["file"], r["law"]): r for r in sr}
        fl = sorted({r["file"] for r in sr if (r["file"], "linear_f") in sb and (r["file"], "jackson") in sb})
        pp = [f"{sb[(x, 'linear_f')]['year']}-{sb[(x, 'linear_f')]['doy']}-{x.split('_')[1]}" for x in fl]
        print(f"\n## {label}: {len(fl)} TOPIST passes (selected by the study's own rule), {len(set(pp))} groups (year, day, station)\n")
        print("| Quantity | median abs error default / jackson | paired change, median [95 % interval over groups] | passes | better / worse |")
        print("|---|---|---|---|---|")
        d = [f(sb[(x, "linear_f")]["dh_abs_median_km"]) for x in fl]
        j = [f(sb[(x, "jackson")]["dh_abs_median_km"]) for x in fl]
        print(f"| profile height vs TOPIST's at the same plasma frequency (median |dh| per pass) | {cell(d, j, pp)} |")
        d = [abs(f(sb[(x, "linear_f")]["hm_km"]) - f(sb[(x, "linear_f")]["hm_topist_km"])) for x in fl]
        j = [abs(f(sb[(x, "jackson")]["hm_km"]) - f(sb[(x, "jackson")]["hm_topist_km"])) for x in fl]
        print(f"| hmF2 vs TOPIST's | {cell(d, j, pp)} |")
        d = [abs(f(sb[(x, "linear_f")]["nm"]) / f(sb[(x, "linear_f")]["nm_topist"]) - 1) * 100 for x in fl]
        j = [abs(f(sb[(x, "jackson")]["nm"]) / f(sb[(x, "jackson")]["nm_topist"]) - 1) * 100 for x in fl]
        print(f"| NmF2 vs TOPIST's (%) | {cell(d, j, pp)} |")
        sg = [f(sb[(x, "linear_f")]["dh_median_km"]) for x in fl]
        sj = [f(sb[(x, "jackson")]["dh_median_km"]) for x in fl]
        print(f"\nSigned median height difference to TOPIST's profile (ours less TOPIST's): default {np.nanmedian(sg):.1f} km, jackson {np.nanmedian(sj):.1f} km.")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
