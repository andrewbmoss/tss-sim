"""Study 1 of the Jackson lamina law: the tables.  Exploratory, not citable.

    python scripts/lamina_law_ground_report.py results/lamina_law_ground_rows.csv

Reads the rows of ``lamina_law_ground_diag.py`` and scores the retrieved hmF2 and NmF2 of both laws against the ground
ionosonde's peak (hmF2 from the ground, NmF2 = foF2^2 / 80.6, the scene's own convention) and against the scene's peak, on all
runs with a ground peak (the 7 records with an impossible ground hmF2, above 1000 km, are dropped) and on the runs whose scene
peak IS the ground peak (``ground_anchored``).  Passes: records of one satellite pass (gaps under 20 minutes).  The bootstrap
resamples passes (2000 draws, seed 1) and the statistic is the median over the pooled runs of the paired change of the
absolute error, jackson less default.  The pre-set criterion: the upper end of the 95 % interval of that change in hmF2 at most
+2 km (the first mark, +5 km, is shown too) and the median absolute NmF2 error not more than 1 percentage point worse.
"""

from __future__ import annotations

import csv
import math
import sys
from datetime import datetime, timedelta

import numpy as np

HM_MAX_KM = 1000.0
N_BOOT = 2000


def _f(v: str | None) -> float:
    try:
        return float(v) if v not in (None, "") else float("nan")
    except ValueError:
        return float("nan")


def passes(epochs: dict[int, str]) -> dict[int, int]:
    """Pass number of each record: consecutive records (by time) less than 20 minutes apart are one pass."""
    ts = sorted((datetime.strptime(e, "%Y-%m-%dT%H:%M:%SZ"), i) for i, e in epochs.items())
    out, k, last = {}, 0, None
    for t, i in ts:
        if last is not None and t - last > timedelta(minutes=20):
            k += 1
        out[i] = k
        last = t
    return out


def boot_median(vals: list[float], pas: list[int], rng_seed: int = 1) -> tuple[float, float, float]:
    """Median of vals, and the 95 % interval of it over passes resampled with replacement."""
    v = np.asarray(vals, float)
    p = np.asarray(pas)
    ok = np.isfinite(v)
    v, p = v[ok], p[ok]
    if not v.size:
        return float("nan"), float("nan"), float("nan")
    ids = np.unique(p)
    groups = [v[p == i] for i in ids]
    rng = np.random.default_rng(rng_seed)
    meds = np.empty(N_BOOT)
    for b in range(N_BOOT):
        pick = rng.integers(0, len(groups), len(groups))
        meds[b] = np.median(np.concatenate([groups[j] for j in pick]))
    lo, hi = np.percentile(meds, [2.5, 97.5])
    return float(np.median(v)), float(lo), float(hi)


def boot_diff_of_medians(a: list[float], b: list[float], pas: list[int]) -> tuple[float, float, float]:
    """median(b) - median(a), with a 95 % interval over passes (a, b paired by run)."""
    a_, b_, p = np.asarray(a, float), np.asarray(b, float), np.asarray(pas)
    ok = np.isfinite(a_) & np.isfinite(b_)
    a_, b_, p = a_[ok], b_[ok], p[ok]
    ids = np.unique(p)
    ga = [a_[p == i] for i in ids]
    gb = [b_[p == i] for i in ids]
    rng = np.random.default_rng(1)
    d = np.empty(N_BOOT)
    for k in range(N_BOOT):
        pick = rng.integers(0, len(ids), len(ids))
        d[k] = np.median(np.concatenate([gb[j] for j in pick])) - np.median(np.concatenate([ga[j] for j in pick]))
    lo, hi = np.percentile(d, [2.5, 97.5])
    return float(np.median(b_) - np.median(a_)), float(lo), float(hi)


def q(v: list[float], scale: float = 1.0, nd: int = 1) -> str:
    a = np.asarray([x for x in v if math.isfinite(x)], float) / scale
    if not a.size:
        return "n/a"
    q1, m, q3 = np.percentile(a, [25, 50, 75])
    return f"{m:.{nd}f} ({q1:.{nd}f} to {q3:.{nd}f})"


def main(argv: list[str]) -> int:
    path = argv[1]
    with open(path, encoding="utf-8") as fh:
        rows = [r for r in csv.DictReader(fh) if not r.get("error")]
    allrows = len(rows)
    recs = {int(r["index"]): r for r in rows}
    pas_of = passes({i: r["epoch"] for i, r in recs.items()})
    by = {(int(r["index"]), r["clutter"], r["law"]): r for r in rows}
    keys = sorted({(i, c) for (i, c, _l) in by if (i, c, "linear_f") in by and (i, c, "jackson") in by})
    n_noground = sum(1 for (i, c) in keys if not math.isfinite(_f(recs[i]["ground_hmf2_km"])))
    n_bad = sum(1 for (i, c) in keys if _f(recs[i]["ground_hmf2_km"]) > HM_MAX_KM)
    keys_g = [(i, c) for (i, c) in keys if math.isfinite(_f(recs[i]["ground_hmf2_km"])) and _f(recs[i]["ground_hmf2_km"]) <= HM_MAX_KM]
    print(f"{allrows} rows; {len(keys)} (record, clutter) runs with both laws; {n_noground} without a ground peak, "
          f"{n_bad} with an impossible ground hmF2 (above {HM_MAX_KM:.0f} km): {len(keys_g)} runs scored on {len({i for i, _ in keys_g})} records.\n")

    def g(i: int, c: str, law: str, k: str) -> float:
        return _f(by[(i, c, law)].get(k))

    def ground_hm(i: int) -> float:
        return _f(recs[i]["ground_hmf2_km"]) * 1e3

    def ground_nm(i: int) -> float:
        return (_f(recs[i]["ground_fof2_mhz"]) * 1e6) ** 2 / 80.6

    def hm_err(i: int, c: str, law: str, tag: str = "full") -> float:
        return g(i, c, law, f"hmf2_est_{tag}_m") - ground_hm(i)

    def nm_err(i: int, c: str, law: str, tag: str = "full") -> float:
        return g(i, c, law, f"nmf2_est_{tag}") / ground_nm(i) - 1.0

    anchored = {i for i in recs if recs[i]["ground_anchored"] == "True"}
    sets = {
        "all with a ground peak": keys_g,
        "anchored (scene peak = ground peak)": [k for k in keys_g if k[0] in anchored],
    }
    sets["all, clutter on"] = [k for k in keys_g if k[1] == "on"]
    sets["all, clutter off"] = [k for k in keys_g if k[1] == "off"]
    sets["anchored, clutter on"] = [k for k in sets["anchored (scene peak = ground peak)"] if k[1] == "on"]
    sets["anchored, clutter off"] = [k for k in sets["anchored (scene peak = ground peak)"] if k[1] == "off"]

    print("Records and passes:\n")
    print("| Set | runs | records | passes |\n|---|---|---|---|")
    for name, ks in sets.items():
        print(f"| {name} | {len(ks)} | {len({i for i, _ in ks})} | {len({pas_of[i] for i, _ in ks})} |")

    print("\n## hmF2 against the GROUND peak (km, estimate less ground; median (quartiles))\n")
    print("| Set | default signed | jackson signed | default median abs | jackson median abs | oracle median abs |"
          " paired change of abs error, median [95 % interval over passes] | mean change | better / worse (>0.5 km) |")
    print("|---|---|---|---|---|---|---|---|---|")
    verdict = {}
    for name, ks in sets.items():
        d = [hm_err(i, c, "linear_f") for i, c in ks]
        j = [hm_err(i, c, "jackson") for i, c in ks]
        o = [hm_err(i, c, "linear_f", "oracle") for i, c in ks]
        ch = [abs(b) - abs(a) for a, b in zip(d, j, strict=True)]
        pp = [pas_of[i] for i, _ in ks]
        med, lo, hi = boot_median([x / 1e3 for x in ch], pp)
        verdict[name] = (med, lo, hi)
        fin = [x for x in ch if math.isfinite(x)]
        bt = sum(1 for x in fin if x < -500)
        wr = sum(1 for x in fin if x > 500)
        print(f"| {name} | {q(d, 1e3)} | {q(j, 1e3)} | {np.nanmedian(np.abs(d)) / 1e3:.1f} | {np.nanmedian(np.abs(j)) / 1e3:.1f} | "
              f"{np.nanmedian(np.abs(o)) / 1e3:.1f} | {med:+.2f} [{lo:+.2f}, {hi:+.2f}] | {np.nanmean(fin) / 1e3:+.2f} | {bt} / {wr} |")
    print(f"\nRuns without a peak estimate (either law): "
          f"{sum(1 for (i, c) in keys_g if not (math.isfinite(hm_err(i, c, 'linear_f')) and math.isfinite(hm_err(i, c, 'jackson'))))}.")

    print("\n## NmF2 against the GROUND (fractional error x 100 %, estimate / ground - 1)\n")
    print("| Set | default signed | jackson signed | default median abs | jackson median abs | jackson less default (points) [95 % interval] |")
    print("|---|---|---|---|---|---|")
    nverdict = {}
    for name, ks in sets.items():
        d = [nm_err(i, c, "linear_f") * 100 for i, c in ks]
        j = [nm_err(i, c, "jackson") * 100 for i, c in ks]
        pp = [pas_of[i] for i, _ in ks]
        dm, lo, hi = boot_diff_of_medians([abs(x) for x in d], [abs(x) for x in j], pp)
        nverdict[name] = dm
        print(f"| {name} | {q(d)} | {q(j)} | {np.nanmedian(np.abs(d)):.1f} | {np.nanmedian(np.abs(j)):.1f} | {dm:+.2f} [{lo:+.2f}, {hi:+.2f}] |")

    print("\n## NmF2: the oracle, and the same runs scored against the SCENE's NmF2 (fractional error x 100 %)\n")
    print("| Set | vs ground: default / jackson / oracle median abs | vs scene: default / jackson / oracle median abs | paired change vs scene, jackson less default (points) [95 % interval] | oracle signed vs ground |")
    print("|---|---|---|---|---|")
    for name, ks in sets.items():
        gd = [abs(nm_err(i, c, "linear_f")) * 100 for i, c in ks]
        gj = [abs(nm_err(i, c, "jackson")) * 100 for i, c in ks]
        go = [abs(nm_err(i, c, "linear_f", "oracle")) * 100 for i, c in ks]
        so = {t: [abs(g(i, c, law, f"nmf2_err_{t}")) * 100 for i, c in ks] for law, t in (("linear_f", "full"), ("jackson", "full"), ("linear_f", "oracle"))}
        sd = [abs(g(i, c, "linear_f", "nmf2_err_full")) * 100 for i, c in ks]
        sj = [abs(g(i, c, "jackson", "nmf2_err_full")) * 100 for i, c in ks]
        sor = [abs(g(i, c, "linear_f", "nmf2_err_oracle")) * 100 for i, c in ks]
        dm, lo, hi = boot_diff_of_medians(sd, sj, [pas_of[i] for i, _ in ks])
        sg = [nm_err(i, c, "linear_f", "oracle") * 100 for i, c in ks]
        print(f"| {name} | {np.nanmedian(gd):.1f} / {np.nanmedian(gj):.1f} / {np.nanmedian(go):.1f} | {np.nanmedian(sd):.1f} / {np.nanmedian(sj):.1f} / {np.nanmedian(sor):.1f} | "
              f"{dm:+.2f} [{lo:+.2f}, {hi:+.2f}] | {q(sg)} |")
    del so

    print("\n## Criterion (set before the run): upper end of the 95 % interval of the paired hmF2 change <= +2 km (first mark +5 km); "
          "median abs NmF2 error not more than 1 point worse\n")
    print("| Set | hmF2 change, median [interval] | upper end <= +2 km | <= +5 km | NmF2 change (points) | <= 1 | no real loss (+2 km mark) |")
    print("|---|---|---|---|---|---|---|")
    for name in sets:
        med, lo, hi = verdict[name]
        dn = nverdict[name]
        print(f"| {name} | {med:+.2f} [{lo:+.2f}, {hi:+.2f}] | {'yes' if hi <= 2 else 'NO'} | {'yes' if hi <= 5 else 'NO'} | "
              f"{dn:+.2f} | {'yes' if dn <= 1 else 'NO'} | {'PASS' if hi <= 2 and dn <= 1 else 'FAIL'} |")

    print("\n## The same runs scored against the SCENE's peak (hmF2 km, and the oracle)\n")
    print("| Set | default signed | jackson signed | oracle signed | default median abs | jackson median abs | oracle median abs |"
          " paired change vs scene, median [interval] |")
    print("|---|---|---|---|---|---|---|---|")
    for name, ks in sets.items():
        d = [g(i, c, "linear_f", "hmf2_err_full_m") for i, c in ks]
        j = [g(i, c, "jackson", "hmf2_err_full_m") for i, c in ks]
        o = [g(i, c, "linear_f", "hmf2_err_oracle_m") for i, c in ks]
        ch = [(abs(b) - abs(a)) / 1e3 for a, b in zip(d, j, strict=True)]
        med, lo, hi = boot_median(ch, [pas_of[i] for i, _ in ks])
        print(f"| {name} | {q(d, 1e3)} | {q(j, 1e3)} | {q(o, 1e3)} | {np.nanmedian(np.abs(d)) / 1e3:.1f} | {np.nanmedian(np.abs(j)) / 1e3:.1f} | "
              f"{np.nanmedian(np.abs(o)) / 1e3:.1f} | {med:+.2f} [{lo:+.2f}, {hi:+.2f}] |")

    print("\n## How far the scene's peak is from the ground peak (km, scene less ground), and the share anchored\n")
    for name in ("all with a ground peak", "anchored (scene peak = ground peak)"):
        ks = sets[name]
        dd = [(g(i, c, "linear_f", "hm_true_m") - ground_hm(i)) for i, c in ks if c == "on"]
        print(f"* {name}: {q(dd, 1e3)} km (scene on a 5 km grid); anchored records {len({i for i, _ in ks} & anchored)} of "
              f"{len({i for i, _ in ks})}")
    # the scene's NmF2 against the ground's
    dn = [(g(i, c, "linear_f", "nm_true") / ground_nm(i) - 1) * 100 for i, c in sets["all with a ground peak"] if c == "on"]
    print(f"* scene NmF2 less ground NmF2 (%): {q(dn)}")

    print("\n## The retrieval's part against the ground: |error| of the full estimate less |error| of the oracle, per run (km)\n")
    for name in ("all with a ground peak", "anchored (scene peak = ground peak)"):
        ks = sets[name]
        for law in ("linear_f", "jackson"):
            v = [(abs(hm_err(i, c, law)) - abs(hm_err(i, c, law, "oracle"))) / 1e3 for i, c in ks]
            print(f"* {name}, {law}: median {np.nanmedian(v):+.2f}, mean {np.nanmean(v):+.2f}, quartiles {q(v)}")

    print("\n## Shift of the lowest 8 levels (jackson less default), km, and which way hmF2 moved\n")
    sh = [g(i, c, "jackson", "low_shift_median_m") for i, c in keys_g]
    print(f"* shift: {q(sh, 1e3)}; down in {sum(1 for x in sh if x < 0)} of {sum(1 for x in sh if math.isfinite(x))} runs")
    below = [(i, c) for i, c in keys_g if math.isfinite(hm_err(i, c, 'linear_f')) and hm_err(i, c, 'linear_f') < 0]
    above = [(i, c) for i, c in keys_g if math.isfinite(hm_err(i, c, 'linear_f')) and hm_err(i, c, 'linear_f') >= 0]
    for name, ks in (("default estimate below the ground peak", below), ("default estimate at or above the ground peak", above)):
        ch = [(abs(hm_err(i, c, "jackson")) - abs(hm_err(i, c, "linear_f"))) / 1e3 for i, c in ks]
        mv = [(hm_err(i, c, "jackson") - hm_err(i, c, "linear_f")) / 1e3 for i, c in ks]
        fin = [x for x in ch if math.isfinite(x)]
        print(f"* {name}: {len(ks)} runs, hmF2 moves {np.nanmedian(mv):+.2f} km, |error| larger in {sum(1 for x in fin if x > .5)}, smaller in {sum(1 for x in fin if x < -.5)}, "
              f"median change {np.nanmedian(ch):+.2f} km")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
