"""Study 1 of the Jackson lamina law: peak height and NmF2 against the GROUND ionosonde's peak.  Exploratory, not citable.

    python scripts/lamina_law_ground_diag.py run --out results/lamina_law_ground_rows.csv --workers 10 [--limit N]

The 440 ISIS-1 records of ``wp6_peak_ground440``; those with a ground peak (``--ground-peaks``, by record index) get the
ground-anchored scene (``MeasuredTopside``: cap peak = the ground foF2/hmF2).  For each (record, clutter) the chain is run once,
the profile is made with the default law and with ``jackson`` (the same ionogram), the F2 peak step is applied to each and to the
oracle (true heights at the retrieved densities).  Rows carry the estimates, the scene's peak and the ground values; the scoring
against the ground is in ``lamina_law_ground_report.py``.  Uncertainty off.  The echoes are SIMULATED from the scene.
"""

from __future__ import annotations

import argparse
import csv
import io
import json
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


_GROUND: dict[str, Any] = {"path": None}


def _init(config: dict[str, Any], ground_path: str | None = None) -> None:
    _GROUND["path"] = ground_path
    from tss.studies import isis1_retrieval as iso

    iso._init(config, [4, 5, 6, 7, 8, 9], None)
    from tss.studies.wp6_campaign import apply_ground_peaks, load_ground_peaks

    if _GROUND["path"]:
        apply_ground_peaks(iso._STATE["records"], load_ground_peaks(_GROUND["path"]))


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
    base = {"index": index, "clutter": clutter, "error": "", "epoch": prof.epoch.strftime("%Y-%m-%dT%H:%M:%SZ"),
            "ground_fof2_mhz": prof.extra.get("fof2_ground_mhz"), "ground_hmf2_km": prof.extra.get("hmf2_ground_km"),
            "iri_hmf2_km": prof.extra.get("hmf2_iri_km"), "iri_fof2_mhz": prof.extra.get("fof2_iri_mhz")}
    try:
        l0 = MeasuredTopside(prof)
        base.update(ground_anchored=bool(l0.ground_anchored), h_low_m=float(l0.alt[0]))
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
                            f"hmf2_est_{tag}_m": est.get("hmf2_m"), f"nmf2_est_{tag}": est.get("nmf2"), f"peak_status_{tag}": str((est.get("flags") or {}).get("status", ""))})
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
    idx = [int(i) for i in json.loads(Path(ns.indices).read_text(encoding="utf-8"))]
    if ns.limit:
        idx = idx[:: max(1, len(idx) // int(ns.limit))][: int(ns.limit)]
    jobs = [(i, c) for i in idx for c in ("on", "off")]
    print(f"{len(idx)} records, {len(jobs)} chain runs, {ns.workers} workers", flush=True)
    rows: list[dict[str, Any]] = []
    with ProcessPoolExecutor(max_workers=int(ns.workers), initializer=_init, initargs=(config, str(ns.ground_peaks))) as ex:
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


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("run")
    r.add_argument("--out", required=True)
    r.add_argument("--indices", default="results/ground440_indices.json")
    r.add_argument("--ground-peaks", default="results/ground_peaks.json")
    r.add_argument("--workers", type=int, default=8)
    r.add_argument("--limit", type=int, default=0, help="a reduced case: about this many records")
    r.set_defaults(fn=cmd_run)
    ns = ap.parse_args(argv)
    return int(ns.fn(ns))


if __name__ == "__main__":
    sys.exit(main())
