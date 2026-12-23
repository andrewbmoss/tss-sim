"""Why is hmF2 worse with the Jackson lamina law on ISIS-1?  A diagnostic, not a study.

    python scripts/lamina_law_hmf2_diag.py run --out results/lamina_law_hmf2_rows.csv [--every 2] [--offset 0] [--workers 16]
    python scripts/lamina_law_hmf2_diag.py report results/lamina_law_hmf2_rows.csv

For each held-out record (``results/lamina_law_heldout_indices.json``, every ``--every``-th) and clutter setting the chain is run
once (the tracker does not depend on the lamina law), the retrieved profile is made with the default law (the chain's own) and
with ``jackson`` (the same ionogram, the same tier, only ``lamina_law`` changed), and the F2 peak step of
:func:`tss.l4_retrieval.peak.attach_peak` at its defaults is applied to each.  Scored against the scene's peak
(:func:`tss.l5_assessment.scoring.peak_metrics`).  Two more estimates per law:

* **oracle levels**: the same peak step, the same ionogram (cusp foF2) and the same sigmas, but the heights of the retrieved
  levels replaced by the TRUE heights at the levels' densities.  What is left of the hmF2 error is the estimator's shape and
  the way the scene is built; nothing the retrieval does can remove it.  The retrieval's own part is the full error less the oracle's.
* the heights of the lowest 8 retrieved levels (the window of the peak fit, ``n_fit`` 8) against the true heights, and the shift
  jackson makes to them against the default.

Uncertainty is off, as in the held-out run (the peak step then takes the random covariance of the lamination).
"""

from __future__ import annotations

import argparse
import csv
import io
import json
import math
import sys
from concurrent.futures import ProcessPoolExecutor
from dataclasses import replace
from pathlib import Path
from typing import Any

import numpy as np

N_LOW = 8


def _true_alt_at(truth: Any, ne: np.ndarray) -> np.ndarray:
    """Height of the scene's topside at each density (above its peak), by interpolation of ln N_e on the 5 km grid."""
    a = np.asarray(truth.alt_m, dtype=float)
    n = np.asarray(truth.ne, dtype=float)
    k = int(np.argmax(n))
    a, n = a[k:], n[k:]
    ln = np.log(np.maximum.accumulate(n[::-1])[::-1] * 1.0)   # keep it non-increasing upward
    ln = np.minimum.accumulate(np.log(n))
    # np.interp wants an increasing x: use -ln n, which increases with height
    x = -ln
    keep = np.concatenate(([True], np.diff(x) > 0.0))
    return np.interp(-np.log(np.maximum(ne, 1.0)), x[keep], a[keep])


def _init(config: dict[str, Any]) -> None:
    from tss.studies import isis1_retrieval as iso

    iso._init(config, [4, 5, 6, 7, 8, 9], None)


def work(job: tuple[int, str]) -> list[dict[str, Any]]:
    index, clutter = job
    from tss.l4_retrieval.peak import attach_peak
    from tss.l5_assessment.scoring import _truth_peak, peak_metrics
    from tss.pipeline import Pipeline, build_tiers
    from tss.studies import build_instrument, campaign_grids, platform_for, sweep_from_config
    from tss.studies import isis1_retrieval as iso
    from tss.studies.wp4_dispersion import MeasuredTopside

    st = iso._STATE
    config, prof = st["config"], st["records"][index]
    base = {"index": index, "clutter": clutter, "error": ""}
    try:
        l0 = MeasuredTopside(prof)
        ep = prof.epoch.strftime("%Y-%m-%dT%H:%M:%SZ")
        conf = st["conf"]
        pl = replace(platform_for(conf, ep), alt_m=float(prof.sat_alt_km) * 1e3, lat_deg=float(prof.lat_deg),
                     lon_deg=float(prof.lon_deg), epoch=ep)
        sweep, _ = sweep_from_config(config, io.StringIO())
        alt_m, freq_hz = campaign_grids(config)
        tiers = {**st["shared"], "l0": l0, "l2": build_instrument(config["tiers"]["l2"], config, conf)}
        kwargs: dict[str, Any] = {"seed": int(index) + 1, "keep_intermediates": True}
        if st["clutter"][clutter] is not None:
            kwargs["clutter"] = st["clutter"][clutter]
        res = Pipeline(tiers, **kwargs).run_configuration(st["configuration"], platform=pl, sweep=sweep, freq_hz=freq_hz,
                                                          alt_m=alt_m, epoch=ep)
        ion, truth = res.ionogram, res.truth
        hm_t, nm_t = _truth_peak(truth)
        f0 = float((res.retrieved.flags or {}).get("start_plasma_hz", float("nan")))
        f = np.asarray(ion.freq_hz, dtype=float)
        r0 = np.asarray(ion.virtual_range_m, dtype=float)[:, 0]
        ok = np.isfinite(r0) & (f > f0)
        ratio = float(f[ok].min() / f0) if np.any(ok) and f0 > 0 else float("nan")
        spec = config["tiers"]["l4"]
        spec = {"name": spec} if isinstance(spec, str) else dict(spec)
        l4_j = build_tiers({"l4": {**spec, "lamina_law": "jackson"}})["l4"]
        profiles = {"linear_f": res.retrieved, "jackson": l4_j.invert(ion, pl)}
        # the default re-made here must be the chain's own
        again = build_tiers({"l4": {**spec, "lamina_law": "linear_f"}})["l4"].invert(ion, pl)
        same_default = bool(np.allclose(np.asarray(again.alt_m), np.asarray(res.retrieved.alt_m)))
        rows, low = [], {}
        for law, p in profiles.items():
            row = {**base, "law": law, "f1_over_f0": ratio, "hm_true_m": hm_t, "nm_true": nm_t, "same_default": same_default}
            if (p.flags or {}).get("no_trace") or np.asarray(p.alt_m).size < 4:
                row["error"] = "no trace"
                rows.append(row)
                continue
            a, n = np.asarray(p.alt_m, float), np.asarray(p.ne, float)
            order = np.argsort(-n)[:N_LOW]                      # the lowest levels: the highest densities
            true_a = _true_alt_at(truth, n)
            low[law] = (n[order], a[order])
            row.update(n_levels=int(a.size), n_nonpositive=int((p.flags or {}).get("n_nonpositive_laminae") or 0),
                       low_err_median_m=float(np.median(a[order] - true_a[order])),
                       low_alt_min_m=float(a.min()), gap_m=float(max(a.min() - hm_t, 0.0)))
            for tag, prof2 in (("full", p), ("oracle", replace(p, alt_m=true_a))):
                pk = attach_peak(prof2, ion)
                m = peak_metrics(pk, truth)
                est = (pk.flags or {}).get("peak") or {}
                row.update({f"hmf2_err_{tag}_m": m.get("hmf2_error_m"), f"nmf2_err_{tag}": m.get("nmf2_error_fractional"),
                            f"hmf2_est_{tag}_m": est.get("hmf2_m"), f"peak_status_{tag}": str((est.get("flags") or {}).get("status", ""))})
            rows.append(row)
        if "linear_f" in low and "jackson" in low:
            nd, ad = low["linear_f"]
            nj, aj = low["jackson"]
            if np.allclose(nd, nj):
                for r in rows:
                    if r.get("law") == "jackson":
                        r["low_shift_median_m"] = float(np.median(aj - ad))
        return rows
    except Exception as exc:  # noqa: BLE001  (a record that fails is reported, not dropped)
        return [{**base, "law": "?", "error": f"{type(exc).__name__}: {str(exc)[:160]}"}]


def cmd_run(ns: argparse.Namespace) -> int:
    from tss.studies import base_config

    config = base_config([])
    idx = json.loads(Path(ns.indices).read_text(encoding="utf-8"))["indices"][int(ns.offset):: int(ns.every)]
    jobs = [(int(i), c) for i in idx for c in ("on", "off")]
    print(f"{len(idx)} records, {len(jobs)} chain runs, {ns.workers} workers", flush=True)
    rows: list[dict[str, Any]] = []
    with ProcessPoolExecutor(max_workers=int(ns.workers), initializer=_init, initargs=(config,)) as ex:
        for k, out in enumerate(ex.map(work, jobs, chunksize=1)):
            rows += out
            if k % 50 == 0:
                print(k, flush=True)
    keys: list[str] = []
    for r in rows:
        keys += [k for k in r if k not in keys]
    out_path = Path(ns.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    with open(out_path, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=keys)
        w.writeheader()
        w.writerows(rows)
    print(f"wrote {out_path}: {len(rows)} rows, {sum(1 for r in rows if r.get('error'))} with an error")
    return 0


def _f(r: dict[str, str], k: str) -> float:
    try:
        return float(r.get(k, "nan"))
    except (TypeError, ValueError):
        return float("nan")


def _q(v: list[float]) -> str:
    a = np.asarray([x for x in v if math.isfinite(x)], dtype=float)
    if not a.size:
        return "nan"
    q1, m, q3 = np.percentile(a, [25, 50, 75])
    return f"{m / 1e3:.1f} ({q1 / 1e3:.1f} to {q3 / 1e3:.1f}) n={a.size}"


def cmd_report(ns: argparse.Namespace) -> int:
    with open(ns.rows, encoding="utf-8") as fh:
        rows = [r for r in csv.DictReader(fh) if not r.get("error")]
    for extra in ns.more:
        with open(extra, encoding="utf-8") as fh:
            rows += [r for r in csv.DictReader(fh) if not r.get("error")]
    by: dict[tuple[str, str, str], dict[str, str]] = {(r["index"], r["clutter"], r["law"]): r for r in rows}
    keys = sorted({(i, c) for (i, c, _l) in by if (i, c, "linear_f") in by and (i, c, "jackson") in by})
    bins = [("f1/f0 < 1.05", 0.0, 1.05), ("1.05 to 1.15", 1.05, 1.15), (">= 1.15", 1.15, 99.0)]

    def sel(c: str | None, lo: float = 0.0, hi: float = 99.0) -> list[tuple[str, str]]:
        return [k for k in keys if (c is None or k[1] == c) and lo <= _f(by[(*k, "linear_f")], "f1_over_f0") < hi]

    out = [f"{len(keys)} (record, clutter) runs with both laws; sanity: default re-made equals the chain's own in "
           f"{sum(1 for k in keys if by[(*k, 'linear_f')]['same_default'] == 'True')} of them", ""]
    out += ["Signed hmF2 error (km), median (quartiles), estimate less the scene's peak; the paired change is jackson less default per run.", "",
            "| Group | runs | default | jackson | paired change | better / worse (|err|) |", "|---|---|---|---|---|---|"]
    groups = [("all", sel(None)), ("clutter on", sel("on")), ("clutter off", sel("off"))]
    groups += [(f"{n}", sel(None, lo, hi)) for n, lo, hi in bins]
    for name, ks in groups:
        d = [_f(by[(*k, "linear_f")], "hmf2_err_full_m") for k in ks]
        j = [_f(by[(*k, "jackson")], "hmf2_err_full_m") for k in ks]
        ch = [b - a for a, b in zip(d, j, strict=True)]
        bt = sum(1 for a, b in zip(d, j, strict=True) if math.isfinite(a) and math.isfinite(b) and abs(b) < abs(a) - 500.0)
        wr = sum(1 for a, b in zip(d, j, strict=True) if math.isfinite(a) and math.isfinite(b) and abs(b) > abs(a) + 500.0)
        out.append(f"| {name} | {len(ks)} | {_q(d)} | {_q(j)} | {_q(ch)} | {bt} / {wr} |")
    out += ["", "Oracle levels (true heights at the retrieved densities, same peak step), signed hmF2 error (km) against the scene's peak:", "",
            "| Group | default full | default oracle | jackson full | jackson oracle | retrieval's part, default (full less oracle) | jackson |",
            "|---|---|---|---|---|---|---|"]
    for name, ks in groups:
        cols = {}
        for law in ("linear_f", "jackson"):
            cols[law, "full"] = [_f(by[(*k, law)], "hmf2_err_full_m") for k in ks]
            cols[law, "oracle"] = [_f(by[(*k, law)], "hmf2_err_oracle_m") for k in ks]
        part_d = [a - b for a, b in zip(cols["linear_f", "full"], cols["linear_f", "oracle"], strict=True)]
        part_j = [a - b for a, b in zip(cols["jackson", "full"], cols["jackson", "oracle"], strict=True)]
        out.append(f"| {name} | {_q(cols['linear_f', 'full'])} | {_q(cols['linear_f', 'oracle'])} | {_q(cols['jackson', 'full'])} | "
                   f"{_q(cols['jackson', 'oracle'])} | {_q(part_d)} | {_q(part_j)} |")
    out += ["", "Median absolute hmF2 error (km): full / oracle, and the retrieval's part (full less oracle, in absolute terms of the medians):", "",
            "| Group | default full | default oracle | jackson full | jackson oracle |", "|---|---|---|---|---|"]
    for name, ks in groups:
        def ma(law: str, tag: str, ks: list[tuple[str, str]] = ks) -> str:
            v = [abs(_f(by[(*k, law)], f"hmf2_err_{tag}_m")) for k in ks]
            v = [x for x in v if math.isfinite(x)]
            return f"{np.median(v) / 1e3:.1f}" if v else "nan"
        out.append(f"| {name} | {ma('linear_f', 'full')} | {ma('linear_f', 'oracle')} | {ma('jackson', 'full')} | {ma('jackson', 'oracle')} |")
    out += ["", "Heights of the lowest 8 retrieved levels (the peak fit's window), retrieved less true height at the same density (km):", "",
            "| Group | default | jackson | shift made by jackson (jackson less default) |", "|---|---|---|---|"]
    for name, ks in groups:
        e_d = [_f(by[(*k, "linear_f")], "low_err_median_m") for k in ks]
        e_j = [_f(by[(*k, "jackson")], "low_err_median_m") for k in ks]
        sh = [_f(by[(*k, "jackson")], "low_shift_median_m") for k in ks]
        out.append(f"| {name} | {_q(e_d)} | {_q(e_j)} | {_q(sh)} |")
    # does the sign of the shift explain the sign of the hmF2 change?
    sh = np.array([_f(by[(*k, "jackson")], "low_shift_median_m") for k in keys])
    ch = np.array([_f(by[(*k, "jackson")], "hmf2_err_full_m") - _f(by[(*k, "linear_f")], "hmf2_err_full_m") for k in keys])
    m = np.isfinite(sh) & np.isfinite(ch)
    out += ["", f"Shift of the lowest 8 levels against the change of hmF2 per run: n={int(m.sum())}, correlation "
            f"{np.corrcoef(sh[m], ch[m])[0, 1]:.2f}; same sign in {int(np.count_nonzero(np.sign(sh[m]) == np.sign(ch[m])))} runs "
            f"({np.count_nonzero(np.sign(sh[m]) == np.sign(ch[m])) / m.sum() * 100:.0f} %); "
            f"shift < 0 (levels lower) in {int(np.count_nonzero(sh[m] < 0))}, > 0 in {int(np.count_nonzero(sh[m] > 0))}."]
    # does the sign of the shift explain the worse |error|?  it depends on which side of the scene's peak the default estimate is
    dd = np.array([_f(by[(*k, "linear_f")], "hmf2_err_full_m") for k in keys])
    jj = np.array([_f(by[(*k, "jackson")], "hmf2_err_full_m") for k in keys])
    oo = np.array([_f(by[(*k, "linear_f")], "hmf2_err_oracle_m") for k in keys])
    mm = np.isfinite(dd) & np.isfinite(jj)
    out += ["", "By the side of the scene's peak the default estimate falls on (signed error, estimate less scene's peak):", "",
            "| Default estimate | runs | jackson moves hmF2 by (median km) | |error| larger with jackson | smaller with jackson | median change of |error| (km) |",
            "|---|---|---|---|---|---|"]
    for lab, sel in (("below the peak (error < 0)", mm & (dd < 0)), ("above the peak (error >= 0)", mm & (dd >= 0))):
        ch2 = (jj - dd)[sel]
        da = (np.abs(jj) - np.abs(dd))[sel]
        out.append(f"| {lab} | {int(sel.sum())} | {np.median(ch2) / 1e3:+.1f} | {int(np.sum(da > 500.0))} | {int(np.sum(da < -500.0))} | {np.median(da) / 1e3:+.2f} |")
    pa = (np.abs(dd) - np.abs(oo))[mm]
    pj = (np.abs(jj) - np.abs(oo))[mm]
    out += ["", "Per run, the retrieval's own part of the absolute error, |full| less |oracle| (km; negative where the retrieved heights land nearer the scene's peak than the true heights do):", "",
            "| | median | mean | quartiles |", "|---|---|---|---|",
            f"| default | {np.median(pa) / 1e3:+.1f} | {np.mean(pa) / 1e3:+.1f} | {np.percentile(pa, 25) / 1e3:+.1f} to {np.percentile(pa, 75) / 1e3:+.1f} |",
            f"| jackson | {np.median(pj) / 1e3:+.1f} | {np.mean(pj) / 1e3:+.1f} | {np.percentile(pj, 25) / 1e3:+.1f} to {np.percentile(pj, 75) / 1e3:+.1f} |",
            "", f"The oracle error is the same for both laws in {int(np.sum(np.array([_f(by[(*k, 'linear_f')], 'hmf2_err_oracle_m') == _f(by[(*k, 'jackson')], 'hmf2_err_oracle_m') for k in keys])))} of {len(keys)} runs "
            f"(the oracle takes the true height at each retrieved density, and the densities are the sounding frequencies', the same for both laws).",
            f"Median |error| over all runs: default {np.nanmedian(np.abs(dd)) / 1e3:.1f} km, jackson {np.nanmedian(np.abs(jj)) / 1e3:.1f} km, oracle {np.nanmedian(np.abs(oo)) / 1e3:.1f} km; "
            f"mean |error|: {np.nanmean(np.abs(dd)) / 1e3:.1f}, {np.nanmean(np.abs(jj)) / 1e3:.1f}, {np.nanmean(np.abs(oo)) / 1e3:.1f} km."]
    # by the gap (how far the lowest retrieved level is above the scene's peak)
    gaps = np.array([_f(by[(*k, "linear_f")], "gap_m") for k in keys])
    out += ["", "By the gap of the default profile (lowest retrieved level above the scene's peak), median absolute hmF2 error (km):", "",
            "| Gap | runs | default full | jackson full | default oracle | jackson oracle |", "|---|---|---|---|---|---|"]
    edges = np.nanpercentile(gaps, [0, 33.3, 66.7, 100])
    for a, b in zip(edges[:-1], edges[1:], strict=True):
        ks = [k for k, g in zip(keys, gaps, strict=True) if a <= g <= b]
        vals = {}
        for law in ("linear_f", "jackson"):
            for tag in ("full", "oracle"):
                v = [abs(_f(by[(*k, law)], f"hmf2_err_{tag}_m")) for k in ks]
                v = [x for x in v if math.isfinite(x)]
                vals[law, tag] = f"{np.median(v) / 1e3:.1f}" if v else "nan"
        out.append(f"| {a / 1e3:.0f} to {b / 1e3:.0f} km | {len(ks)} | {vals['linear_f', 'full']} | {vals['jackson', 'full']} | "
                   f"{vals['linear_f', 'oracle']} | {vals['jackson', 'oracle']} |")
    # the scene: is its peak IRI's own, or pushed up to 30 km under the lowest recorded point?
    held = Path(ns.heldout)
    if held.exists():
        with open(held, encoding="utf-8") as fh:
            hl = {(r["index"], r["clutter"]): _f(r, "h_low_km") for r in csv.DictReader(fh)}
        clip = {k: abs(_f(by[(*k, "linear_f")], "hm_true_m") - (hl[k] - 30.0) * 1e3) <= 5.0e3 for k in keys if k in hl}
        out += ["", "Is the scene's peak IRI's own (the recorded profile's lowest point is more than 30 km above it) or pushed up to 30 km "
                "under that point (`hmF2 = min(IRI hmF2, h_low - 30 km)` in `MeasuredTopside`)?  Detected as the scene's peak within 5 km of h_low - 30 km:", "",
                "| Scene peak | runs | default full | jackson full | default oracle | jackson oracle | paired change (jackson less default) |",
                "|---|---|---|---|---|---|---|"]
        for lab, want in (("pushed up under the recorded profile", True), ("IRI's own", False)):
            ks = [k for k in keys if k in clip and clip[k] == want]
            cols = {(law, tag): [_f(by[(*k, law)], f"hmf2_err_{tag}_m") for k in ks] for law in ("linear_f", "jackson") for tag in ("full", "oracle")}
            ch = [b - a for a, b in zip(cols["linear_f", "full"], cols["jackson", "full"], strict=True)]
            out.append(f"| {lab} | {len(ks)} | {_q(cols['linear_f', 'full'])} | {_q(cols['jackson', 'full'])} | {_q(cols['linear_f', 'oracle'])} | "
                       f"{_q(cols['jackson', 'oracle'])} | {_q(ch)} |")
        hh = np.array([hl[k] for k in keys if k in hl])
        out += ["", f"Lowest recorded point of the profile, h_low (km): median {np.median(hh):.0f}, quartiles {np.percentile(hh, 25):.0f} to {np.percentile(hh, 75):.0f}."]
    print("\n".join(out))
    return 0


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("run")
    r.add_argument("--out", required=True)
    r.add_argument("--indices", default="results/lamina_law_heldout_indices.json")
    r.add_argument("--every", type=int, default=2)
    r.add_argument("--offset", type=int, default=0, help="start at this position of the indices (1 with --every 2 is the other half)")
    r.add_argument("--workers", type=int, default=16)
    r.set_defaults(fn=cmd_run)
    p = sub.add_parser("report")
    p.add_argument("rows")
    p.add_argument("more", nargs="*", help="more row files (the other half of the records)")
    p.add_argument("--heldout", default="results/lamina_law_heldout_default/isis1_retrieval_records.csv")
    p.set_defaults(fn=cmd_report)
    ns = ap.parse_args(argv)
    return int(ns.fn(ns))


if __name__ == "__main__":
    sys.exit(main())
