"""Retuning the peak step for the Jackson lamina law, with the default law given exactly the same retuning.  Exploratory.

    python scripts/lamina_law_peak_retune.py split  --rows <study 1 rows csv> --out results/peak_retune_split.json
    python scripts/lamina_law_peak_retune.py chain  --workers 8 [--limit N]       # one chain run per record, both laws' profiles stored
    python scripts/lamina_law_peak_retune.py tune                                  # settings chosen on T (and the Chapman guard), written to a file
    python scripts/lamina_law_peak_retune.py judge                                 # J, and Chapman seeds 11 to 15, with the selected settings
    python scripts/lamina_law_peak_retune.py real                                  # real traces (needs the selected settings)

The protocol is ``peak_retune_protocol_2026-12-24.md`` (written before any run): the 36 settings (n_fit 4, 6, 8, 10, 12, 16; model
chapman or parabolic; fo_step_factor 0.25, 0.5, 1.0), the same selection rule for both laws on the tuning half T only (score =
median |hmF2 error| / 20 km + median |NmF2 error| / 0.15 against the GROUND peak, ties within 0.01 to the setting nearest the
baseline, a guard on the exact Chapman profiles of seeds 6 to 10), and the judging on the other half J.  The echoes are SIMULATED
from the scene; the chain is run once per record and the peak step is applied to the stored profiles.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import io
import itertools
import json
import math
import pickle
import sys
from concurrent.futures import ProcessPoolExecutor
from dataclasses import replace
from pathlib import Path
from typing import Any

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))

RES = Path("results")
STORE = RES / "peak_retune_store"
SPLIT = RES / "peak_retune_split.json"
SELECTED = RES / "peak_retune_selected.json"
SEED = 20261230
N_FIT = (4, 6, 8, 10, 12, 16)
MODELS = ("chapman", "parabolic")
FO_STEP = (0.25, 0.5, 1.0)
BASE = ("chapman", 8, 0.5)                      # (model, n_fit, fo_step_factor): the current default
SETTINGS = [(m, n, f) for n, m, f in itertools.product(N_FIT, MODELS, FO_STEP)]
LAWS = ("linear_f", "jackson")
CHAPMAN_TUNE, CHAPMAN_CHECK = (6, 7, 8, 9, 10), (11, 12, 13, 14, 15)
HM_MAX_KM = 1000.0
N_BOOT = 2000
HM_SCALE_KM, NM_SCALE = 20.0, 0.15
TIE, GUARD = 0.01, 1.5


def sid(s: tuple[str, int, float]) -> str:
    return f"{s[0]}/n{s[1]}/f{s[2]:g}"


def changed(s: tuple[str, int, float]) -> int:
    return sum(a != b for a, b in zip(s, BASE, strict=True))


def f_(v: Any) -> float:
    try:
        return float(v) if v not in (None, "") else math.nan
    except (TypeError, ValueError):
        return math.nan


# -- the split --------------------------------------------------------------------------------------


def cmd_split(ns: argparse.Namespace) -> int:
    from lamina_law_ground_report import passes

    rows = [r for r in csv.DictReader(open(ns.rows, encoding="utf-8")) if not r.get("error")]
    recs = {int(r["index"]): r for r in rows}
    by = {(int(r["index"]), r["clutter"], r["law"]) for r in rows}
    keep = sorted(i for i, r in recs.items()
                  if math.isfinite(f_(r["ground_hmf2_km"])) and f_(r["ground_hmf2_km"]) <= HM_MAX_KM
                  and all((i, c, law) in by for c in ("on", "off") for law in LAWS))
    pas = passes({i: recs[i]["epoch"] for i in recs})
    anchored = {i for i in keep if recs[i]["ground_anchored"] == "True"}
    pass_ids = sorted({pas[i] for i in keep})
    anch_pass = sorted({pas[i] for i in anchored})
    other_pass = [p for p in pass_ids if p not in set(anch_pass)]
    rng = np.random.default_rng(SEED)
    to_t: set[int] = set()
    for stratum in (anch_pass, other_pass):               # the passes with an anchored record, and the rest, are halved separately
        order = list(rng.permutation(stratum))
        to_t |= {int(p) for p in order[: (len(order) + 1) // 2]}
    T = [i for i in keep if pas[i] in to_t]
    J = [i for i in keep if pas[i] not in to_t]
    out = {"what": "split by pass of the ground-peak runs of study 1 into a tuning half T and a judging half J",
           "seed": SEED, "rule": "passes with an anchored record and the other passes are each permuted with default_rng(20261230) and the first "
                                 "ceil(n/2) of each go to T",
           "records_kept": len(keep), "passes": len(pass_ids), "anchored_records": len(anchored),
           "T": T, "J": J, "pass_of": {str(i): int(pas[i]) for i in keep}, "anchored": sorted(anchored),
           "epoch": {str(i): recs[i]["epoch"] for i in keep},
           "ground_hmf2_km": {str(i): f_(recs[i]["ground_hmf2_km"]) for i in keep},
           "ground_fof2_mhz": {str(i): f_(recs[i]["ground_fof2_mhz"]) for i in keep}}
    SPLIT.parent.mkdir(parents=True, exist_ok=True)
    SPLIT.write_text(json.dumps(out, indent=1), encoding="utf-8")
    ta, ja = len(set(T) & anchored), len(set(J) & anchored)
    print(f"{len(keep)} records, {len(pass_ids)} passes; T {len(T)} records on {len({pas[i] for i in T})} passes ({ta} anchored); "
          f"J {len(J)} records on {len({pas[i] for i in J})} passes ({ja} anchored)")
    print("sha256", hashlib.sha256(SPLIT.read_bytes()).hexdigest()[:16])
    return 0


# -- the chain --------------------------------------------------------------------------------------


def _init(config: dict[str, Any], ground_path: str) -> None:
    import os

    for name in ("OMP_NUM_THREADS", "MKL_NUM_THREADS", "OPENBLAS_NUM_THREADS", "NUMEXPR_NUM_THREADS"):
        os.environ.setdefault(name, "1")
    from tss.studies import isis1_retrieval as iso
    from tss.studies import wp6_campaign as wc

    iso._init(config, [4, 5, 6, 7, 8, 9], None)
    wc.apply_ground_peaks(iso._STATE["records"], wc.load_ground_peaks(ground_path))
    wc._init(config, {**wc.DEFAULTS, "isis_sample": 0, "isis_indices": None, "uncertainty": {}})


def work(job: tuple[str, Any, int, str]) -> dict[str, Any]:
    kind, key, seed, clutter = job
    from tss.l5_assessment.scoring import _truth_peak
    from tss.pipeline import Pipeline, build_tiers
    from tss.studies import build_instrument, campaign_grids, platform_for, sweep_from_config
    from tss.studies import isis1_retrieval as iso
    from tss.studies import wp4_campaign as w
    from tss.studies import wp6_campaign as wc
    from tss.studies.wp4_dispersion import MeasuredTopside

    rid = f"{kind}:{key}:{seed}:{clutter}"
    path = STORE / (rid.replace(":", "_") + ".pkl")
    if path.exists():
        return {"run_id": rid, "error": "", "cached": True}
    try:
        if kind == "isis":
            st = iso._STATE
            config, prof, conf = st["config"], st["records"][int(key)], st["conf"]
            l0 = MeasuredTopside(prof)
            ep = prof.epoch.strftime("%Y-%m-%dT%H:%M:%SZ")
            pl = replace(platform_for(conf, ep), alt_m=float(prof.sat_alt_km) * 1e3, lat_deg=float(prof.lat_deg),
                         lon_deg=float(prof.lon_deg), epoch=ep)
            shared, clutter_cfg, configuration = st["shared"], st["clutter"][clutter], st["configuration"]
            tiers = {**shared, "l0": l0, "l2": build_instrument(config["tiers"]["l2"], config, conf)}
            meta = {"ground_fof2_mhz": prof.extra.get("fof2_ground_mhz"), "ground_hmf2_km": prof.extra.get("hmf2_ground_km"),
                    "ground_anchored": bool(l0.ground_anchored), "epoch": ep}
        else:
            config, conf = wc._S["config"], wc._S["conf"]
            lat, lt, *_ = w.PROFILES[key]
            ep = wc.EPOCH
            pl = replace(platform_for(conf, ep), lat_deg=float(lat), lon_deg=float(w._lon_for_local_time(lt)))
            tiers = {**wc._S["shared"], "l0": w._l0_for(key), "l2": build_instrument(config["tiers"]["l2"], config, conf)}
            clutter_cfg, configuration = wc._S["clutter"][clutter], str(wc._S["opts"]["configuration"])
            meta = {"epoch": ep}
        kwargs: dict[str, Any] = {"seed": int(seed), "keep_intermediates": True}
        if clutter_cfg is not None:
            kwargs["clutter"] = clutter_cfg
        sweep, _ = sweep_from_config(config, io.StringIO())
        alt_m, freq_hz = campaign_grids(config)
        res = Pipeline(tiers, **kwargs).run_configuration(configuration, platform=pl, sweep=sweep, freq_hz=freq_hz,
                                                          alt_m=alt_m, epoch=ep)
        spec = config["tiers"]["l4"]
        spec = {"name": spec} if isinstance(spec, str) else dict(spec)
        l4_j = build_tiers({"l4": {**spec, "lamina_law": "jackson"}})["l4"]
        hm_t, nm_t = _truth_peak(res.truth)
        profiles = {"linear_f": res.retrieved, "jackson": l4_j.invert(res.ionogram, pl)}
        again = build_tiers({"l4": {**spec, "lamina_law": "linear_f"}})["l4"].invert(res.ionogram, pl)
        same = bool(np.allclose(np.asarray(again.alt_m), np.asarray(res.retrieved.alt_m)))
        with open(path, "wb") as fh:
            pickle.dump({"run_id": rid, "kind": kind, "key": key, "seed": seed, "clutter": clutter, "meta": meta, "ion": res.ionogram,
                         "profiles": profiles, "hm_true_m": hm_t, "nm_true": nm_t, "same_default": same}, fh, protocol=4)
        return {"run_id": rid, "error": "", "same_default": same}
    except Exception as exc:  # noqa: BLE001
        return {"run_id": rid, "error": f"{type(exc).__name__}: {str(exc)[:160]}"}


def cmd_chain(ns: argparse.Namespace) -> int:
    from tss.studies import base_config
    from tss.studies import wp4_campaign as w

    sp = json.loads(SPLIT.read_text(encoding="utf-8"))
    recs = sp["T"] + sp["J"]
    if ns.limit:
        recs = recs[:: max(1, len(recs) // int(ns.limit))][: int(ns.limit)]
    jobs = [("isis", int(i), int(i) + 1, c) for i in recs for c in ("on", "off")]          # seed index + 1, as in study 1
    if not ns.limit:
        jobs += [("chapman", str(p), int(s), c) for p in w.PROFILES for s in CHAPMAN_TUNE + CHAPMAN_CHECK for c in ("on", "off")]
    STORE.mkdir(parents=True, exist_ok=True)
    config = base_config([])
    print(f"{len(jobs)} chain runs, {ns.workers} workers", flush=True)
    bad = 0
    with ProcessPoolExecutor(max_workers=int(ns.workers), initializer=_init, initargs=(config, str(ns.ground_peaks))) as ex:
        for k, out in enumerate(ex.map(work, jobs, chunksize=1)):
            if out["error"]:
                bad += 1
                print("ERROR", out, flush=True)
            if k % 50 == 0:
                print(k, flush=True)
    print(f"done: {len(jobs)} runs, {bad} errors")
    return 0


# -- applying the peak step to stored profiles ---------------------------------------------------------


def _estimate(profile: Any, ion: Any, s: tuple[str, int, float]) -> dict[str, Any]:
    from tss.l4_retrieval.peak import attach_peak

    try:
        pk = attach_peak(profile, ion, model=s[0], n_fit=int(s[1]), fo_step_factor=float(s[2]))
        est = (pk.flags or {}).get("peak") or {}
        return {"hm_m": est.get("hmf2_m"), "nm": est.get("nmf2"), "status": str((est.get("flags") or {}).get("status", ""))}
    except Exception as exc:  # noqa: BLE001
        return {"hm_m": None, "nm": None, "status": f"error {type(exc).__name__}"}


def apply_job(arg: tuple[str, list[tuple[str, int, float]]]) -> list[dict[str, Any]]:
    path, settings = arg
    d = pickle.load(open(path, "rb"))
    rows = []
    for law in LAWS:
        for s in settings:
            e = _estimate(d["profiles"][law], d["ion"], s)
            rows.append({"run_id": d["run_id"], "law": law, "setting": sid(s), "hm_est_m": e["hm_m"], "nm_est": e["nm"], "status": e["status"]})
    return rows


def run_apply(paths: list[Path], settings: list[tuple[str, int, float]], workers: int) -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = []
    with ProcessPoolExecutor(max_workers=workers) as ex:
        for r in ex.map(apply_job, [(str(p), settings) for p in paths], chunksize=4):
            out += r
    return out


def store_path(kind: str, key: Any, seed: int, clutter: str) -> Path:
    return STORE / f"{kind}_{key}_{seed}_{clutter}.pkl"


def truths() -> dict[str, dict[str, float]]:
    """Reference peak of every stored run: the ground peak for ISIS-1 records, the exact (scene) peak for Chapman."""
    sp = json.loads(SPLIT.read_text(encoding="utf-8"))
    ref: dict[str, dict[str, float]] = {}
    for p in sorted(STORE.glob("*.pkl")):
        d = pickle.load(open(p, "rb"))
        if d["kind"] == "isis":
            i = str(d["key"])
            hm = f_(sp["ground_hmf2_km"][i]) * 1e3
            nm = (f_(sp["ground_fof2_mhz"][i]) * 1e6) ** 2 / 80.6
            part = "T" if int(i) in set(sp["T"]) else "J"
            ref[d["run_id"]] = {"hm": hm, "nm": nm, "part": part, "index": int(i), "clutter": d["clutter"],
                                "pass": sp["pass_of"][i], "anchored": int(i) in set(sp["anchored"])}
        else:
            part = "chapman_tune" if int(d["seed"]) in CHAPMAN_TUNE else "chapman_check"
            ref[d["run_id"]] = {"hm": d["hm_true_m"], "nm": d["nm_true"], "part": part, "index": -1, "clutter": d["clutter"],
                                "pass": -1, "anchored": True}
    return ref


def errors(rows: list[dict[str, Any]], ref: dict[str, dict[str, float]]) -> list[dict[str, Any]]:
    out = []
    for r in rows:
        t = ref[r["run_id"]]
        hm, nm = f_(r["hm_est_m"]), f_(r["nm_est"])
        out.append({**r, **{k: t[k] for k in ("part", "index", "clutter", "pass", "anchored")},
                    "hm_err_km": (hm - t["hm"]) / 1e3 if math.isfinite(hm) else math.nan,
                    "nm_err": nm / t["nm"] - 1.0 if math.isfinite(nm) else math.nan})
    return out


def write_csv(path: Path, rows: list[dict[str, Any]]) -> None:
    keys: list[str] = []
    for r in rows:
        keys += [k for k in r if k not in keys]
    with open(path, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=keys)
        w.writeheader()
        w.writerows(rows)


def med_abs(v: list[float]) -> float:
    a = np.asarray([x for x in v if math.isfinite(x)], float)
    return float(np.median(np.abs(a))) if a.size else math.nan


# -- the tuning (T only) -----------------------------------------------------------------------------------


def cmd_tune(ns: argparse.Namespace) -> int:
    ref = truths()
    sel_paths = [STORE / (rid.replace(":", "_") + ".pkl") for rid, t in ref.items() if t["part"] in ("T", "chapman_tune")]
    print(f"{len(sel_paths)} stored runs (T and Chapman seeds 6 to 10) x 2 laws x {len(SETTINGS)} settings", flush=True)
    rows = errors(run_apply(sel_paths, SETTINGS, ns.workers), ref)
    write_csv(RES / "peak_retune_tune_rows.csv", rows)
    chosen: dict[str, Any] = {}
    table: dict[str, list[dict[str, Any]]] = {}
    for law in LAWS:
        score_rows = []
        for s in SETTINGS:
            tr = [r for r in rows if r["law"] == law and r["setting"] == sid(s) and r["part"] == "T"]
            ch = [r for r in rows if r["law"] == law and r["setting"] == sid(s) and r["part"] == "chapman_tune"]
            hm, nm = med_abs([r["hm_err_km"] for r in tr]), med_abs([r["nm_err"] for r in tr])
            score_rows.append({"setting": sid(s), "s": s, "hm_km": hm, "nm_pct": 100 * nm, "score": hm / HM_SCALE_KM + nm / NM_SCALE,
                               "chapman_hm_km": med_abs([r["hm_err_km"] for r in ch]), "n": sum(1 for r in tr if math.isfinite(r["hm_err_km"]))})
        base = next(x for x in score_rows if x["s"] == BASE)
        for x in score_rows:
            x["guard_ok"] = x["chapman_hm_km"] <= GUARD * base["chapman_hm_km"]
        ok = [x for x in score_rows if x["guard_ok"]]
        best = min(x["score"] for x in ok)
        tied = [x for x in ok if x["score"] <= best + TIE]
        pick = min(tied, key=lambda x: (changed(x["s"]), x["score"]))
        chosen[law] = {"setting": pick["setting"], "model": pick["s"][0], "n_fit": pick["s"][1], "fo_step_factor": pick["s"][2],
                       "score": pick["score"], "baseline_score": base["score"], "tied_with": [x["setting"] for x in tied],
                       "n_guard_excluded": sum(1 for x in score_rows if not x["guard_ok"])}
        table[law] = score_rows
    SELECTED.write_text(json.dumps({"rule": "see peak_retune_protocol_2026-12-24.md; tuned on T only", "baseline": sid(BASE),
                                    "selected": chosen}, indent=1), encoding="utf-8")
    print("sha256 of the selected settings", hashlib.sha256(SELECTED.read_bytes()).hexdigest()[:16])
    print(json.dumps(chosen, indent=1))
    lines = ["| Setting | " + " | ".join(f"{law}: score | hmF2 km | NmF2 % | Chapman hmF2 km | guard" for law in LAWS) + " |",
             "|---|" + "---|" * (5 * len(LAWS))]
    for k, s in enumerate(SETTINGS):
        cells = []
        for law in LAWS:
            x = table[law][k]
            cells.append(f"{x['score']:.3f} | {x['hm_km']:.2f} | {x['nm_pct']:.1f} | {x['chapman_hm_km']:.2f} | {'ok' if x['guard_ok'] else 'EXCLUDED'}")
        lines.append(f"| {sid(s)} | " + " | ".join(cells) + " |")
    (RES / "peak_retune_tune_table.md").write_text("\n".join(lines), encoding="utf-8")
    print("\n".join(lines))
    return 0


# -- the judging (J only) -----------------------------------------------------------------------------------


def boot_paired(a: list[float], b: list[float], pas: list[int]) -> tuple[float, float, float]:
    """Median of (b - a) paired by run, and its 95 % interval over passes resampled with replacement."""
    a_, b_, p = np.asarray(a, float), np.asarray(b, float), np.asarray(pas)
    ok = np.isfinite(a_) & np.isfinite(b_)
    d, p = (b_ - a_)[ok], p[ok]
    if not d.size:
        return math.nan, math.nan, math.nan
    ids = np.unique(p)
    groups = [d[p == i] for i in ids]
    rng = np.random.default_rng(1)
    meds = np.empty(N_BOOT)
    for k in range(N_BOOT):
        pick = rng.integers(0, len(ids), len(ids))
        meds[k] = np.median(np.concatenate([groups[j] for j in pick]))
    lo, hi = np.percentile(meds, [2.5, 97.5])
    return float(np.median(d)), float(lo), float(hi)


def pick_vals(rows: list[dict[str, Any]], law: str, setting: str, key: str, cond: Any = None) -> dict[tuple[int, str], float]:
    return {(r["index"], r["clutter"]): (abs(r[key]) if math.isfinite(r[key]) else math.nan) for r in rows
            if r["law"] == law and r["setting"] == setting and (cond is None or cond(r))}


def cmd_judge(ns: argparse.Namespace) -> int:
    sel = json.loads(SELECTED.read_text(encoding="utf-8"))["selected"]
    base = sid(BASE)
    use = {law: sorted({base, sel[law]["setting"]}) for law in LAWS}
    sets_needed = [s for s in SETTINGS if sid(s) in {x for v in use.values() for x in v}]
    ref = truths()
    paths = [STORE / (rid.replace(":", "_") + ".pkl") for rid, t in ref.items() if t["part"] in ("J", "chapman_check")]
    print(f"{len(paths)} stored runs (J and Chapman seeds 11 to 15), settings {[sid(s) for s in sets_needed]}", flush=True)
    rows = [r for r in errors(run_apply(paths, sets_needed, ns.workers), ref) if r["setting"] in use[r["law"]]]
    write_csv(RES / "peak_retune_judge_rows.csv", rows)
    jr = [r for r in rows if r["part"] == "J"]
    print(f"\nSelected settings: default law {sel['linear_f']['setting']}, jackson {sel['jackson']['setting']} (baseline {base}).\n")

    def block(title: str, cond: Any) -> bool:
        sub = [r for r in jr if cond(r)]
        keys = sorted({(r["index"], r["clutter"]) for r in sub})
        pas = [sub[[(r["index"], r["clutter"]) for r in sub].index(k)]["pass"] for k in keys]
        npass = len(set(pas))
        d = {(law, st): pick_vals(sub, law, st, "hm_err_km") for law in LAWS for st in use[law]}
        n = {(law, st): pick_vals(sub, law, st, "nm_err") for law in LAWS for st in use[law]}

        def v(dd: dict, law: str, st: str) -> list[float]:
            return [dd[(law, st)].get(k, math.nan) for k in keys]

        dt, jt = sel["linear_f"]["setting"], sel["jackson"]["setting"]
        print(f"### {title}: {len(keys)} runs, {len({k[0] for k in keys})} records, {npass} passes\n")
        print("| Law | setting | median abs hmF2 error (km) | median abs NmF2 error (%) |\n|---|---|---|---|")
        for law in LAWS:
            for st in use[law]:
                print(f"| {law} | {st}{' (selected)' if st == sel[law]['setting'] else ''} | {np.nanmedian(v(d, law, st)):.2f} | "
                      f"{100 * np.nanmedian(v(n, law, st)):.2f} |")
        print("\n| Comparison | hmF2: paired median change (km) [95 % over passes] | NmF2: paired median change (points) [95 %] | "
              "difference of medians: hmF2 km / NmF2 points |\n|---|---|---|---|")
        ok = {}
        for name, (la, sa), (lb, sb) in (
            ("jackson tuned less default tuned (the test)", ("linear_f", dt), ("jackson", jt)),
            ("jackson baseline less default baseline (study 1 on this half)", ("linear_f", base), ("jackson", base)),
            ("jackson tuned less default baseline (extra: retuning jackson only)", ("linear_f", base), ("jackson", jt)),
            ("default: tuned less baseline (what retuning gained, negative = better)", ("linear_f", base), ("linear_f", dt)),
            ("jackson: tuned less baseline (what retuning gained)", ("jackson", base), ("jackson", jt)),
        ):
            a_h, b_h = v(d, la, sa), v(d, lb, sb)
            a_n, b_n = [100 * x for x in v(n, la, sa)], [100 * x for x in v(n, lb, sb)]
            mh, lh, hh = boot_paired(a_h, b_h, pas)
            mn, ln, hn = boot_paired(a_n, b_n, pas)
            dm_h = float(np.nanmedian(b_h) - np.nanmedian(a_h))
            dm_n = float(np.nanmedian(b_n) - np.nanmedian(a_n))
            ok[name] = (mh, lh, hh, dm_h, dm_n)
            print(f"| {name} | {mh:+.2f} [{lh:+.2f}, {hh:+.2f}] | {mn:+.2f} [{ln:+.2f}, {hn:+.2f}] | {dm_h:+.2f} / {dm_n:+.2f} |")
        t = ok["jackson tuned less default tuned (the test)"]
        c1 = t[2] <= 2.0
        c2 = t[4] <= 1.0
        dg, jg = ok["default: tuned less baseline (what retuning gained, negative = better)"], ok["jackson: tuned less baseline (what retuning gained)"]
        c3 = dg[3] <= 1.0 and dg[4] <= 1.0 and jg[3] <= 1.0 and jg[4] <= 1.0
        print(f"\nMarks: 1 (hmF2 upper end <= +2 km): {t[2]:+.2f} km: {'met' if c1 else 'NOT met'}; 2 (NmF2 median not more than 1 point worse): "
              f"{t[4]:+.2f} points: {'met' if c2 else 'NOT met'}; 3 (no overfitting, each law's tuned setting not worse than its baseline by more than "
              f"1 km and 1 point): default {dg[3]:+.2f} km / {dg[4]:+.2f} points, jackson {jg[3]:+.2f} km / {jg[4]:+.2f} points: {'met' if c3 else 'NOT met'}.\n")
        return c1 and c2 and c3

    r_all = block("All of J", lambda r: True)
    r_anc = block("Anchored runs of J", lambda r: r["anchored"])
    print(f"VERDICT: jackson holds up with a retuned peak step: {'YES' if r_all and r_anc else 'NO'} (all of J: {'met' if r_all else 'not met'}, "
          f"anchored J: {'met' if r_anc else 'not met'}).\n")

    cr = [r for r in rows if r["part"] == "chapman_check"]
    print("### Chapman profiles with exact peaks, seeds 11 to 15 (not used for choosing)\n")
    print("| Law | setting | runs | median abs hmF2 error (km) | median abs NmF2 error (%) |\n|---|---|---|---|---|")
    for law in LAWS:
        for st in use[law]:
            sub = [r for r in cr if r["law"] == law and r["setting"] == st]
            print(f"| {law} | {st}{' (selected)' if st == sel[law]['setting'] else ''} | {len(sub)} | {med_abs([r['hm_err_km'] for r in sub]):.2f} | "
                  f"{100 * med_abs([r['nm_err'] for r in sub]):.2f} |")
    return 0


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("split")
    s.add_argument("--rows", default="results/lamina_law_ground_rows.csv")
    s.set_defaults(fn=cmd_split)
    c = sub.add_parser("chain")
    c.add_argument("--workers", type=int, default=8)
    c.add_argument("--ground-peaks", default="results/ground_peaks.json")
    c.add_argument("--limit", type=int, default=0)
    c.set_defaults(fn=cmd_chain)
    for name, fn in (("tune", cmd_tune), ("judge", cmd_judge)):
        t = sub.add_parser(name)
        t.add_argument("--workers", type=int, default=8)
        t.set_defaults(fn=fn)
    ns = ap.parse_args(argv)
    return int(ns.fn(ns))


if __name__ == "__main__":
    sys.exit(main())
