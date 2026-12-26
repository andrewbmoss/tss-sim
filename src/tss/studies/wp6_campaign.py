"""Layer: studies
WP: WP6
Claims: C2
Status: implemented
Requirements: SCI-05, SCI-07, SCI-18

WP6 Phase 1b harness: the cases the calibration, the bias table and the
coverage score are built on, run through the whole chain with the intermediates
they need kept.

CASES
-----
* **Chapman**: the six ``wp4_campaign`` profiles by five seeds, clutter on and
  off (60 runs), exactly the runs of ``data/reference/wp6_default_m2_chapman_*``
  (``wp4_m2_chapman_*`` with the tracker's ``preset: legacy``).
* **ISIS-1**: the 400-record development sample (``sample_seed`` 20261105, as in
  WP4 Phase 6), clutter on and off (800 runs), each record at its own position
  and epoch with the Chapman cap below its lowest scaled height.
* **Exponential**: the ``field_inversion`` topside at 5 to 90 degrees from the
  vertical, the exact ordinary trace by quadrature, at the A1-like 4 % steps of
  ``wp6_uncertainty``.  No chain: these are the exact-trace cases of the bias
  table.

Every chain run has the uncertainty switch on (``error_budget.with_uncertainty``
at its defaults: the tracker's range sigma at scale 1, the starting value at half
a step).  The switch changes no score: the Chapman rows reproduce the M2
reference and the ISIS-1 rows its ISIS-1 rows of the same records, and the
summary says by how much they differ (it should be nothing).  The reference is
named by ``m2_reference``: ``wp5_rebaseline_m2`` (default, the re-baselined simulator), ``wp6_default_m2`` (``uh_start`` on, before it), ``trk_m2`` (the tracker fixes, before it) or
``wp4_m2`` (before them, for ``preset: legacy``).

WHAT IS KEPT
------------
``wp6_campaign_runs.csv``
    One row per run: the case, the seed, the clutter, the starting value the
    inversion used (``f0_hz``, its source and the tracker's method), the true plasma
    frequency at the spacecraft (``fn_sat_true_hz``), the scores of the chain
    (SCI-05, SCI-07 and, for ISIS-1, over the measured span) and the run time.
``wp6_campaign_samples.csv.gz``
    One row per sounding frequency of every run: the truth O virtual range at it
    (``truth_range_m``, NaN where the truth returned no echo), the tracker's O
    range, SNR, quality bits, range sigma and labelling confidence.  This is
    what the range-sigma calibration reads.
``wp6_campaign_levels.csv.gz``
    One row per retrieved point: altitude, density, plasma frequency, the height
    sigma and its range and starting-value terms, the truth altitude at the
    same density and the height error.  This is what the coverage score reads.
``wp6_campaign_exponential.csv``
    The exact exponential traces.

RUNNING
-------
``tss study wp6_campaign --out results/wp6_campaign --strict`` (about 15 minutes
on 17 workers; ``wp6_campaign.workers``).  Options in the ``wp6_campaign``
block: ``profiles``, ``seeds``, ``clutter`` (``["on", "off"]``),
``isis_sample`` (400, ``0`` for none), ``isis_sample_seed``, ``isis_indices``,
``theta_deg``, ``workers``, ``uncertainty`` (the keyword arguments of
``with_uncertainty``), ``levels_hook`` (``"module:function"``, extra per-level
columns from a run's own objects; ``wp6_coverage`` uses it).
"""

from __future__ import annotations

import csv
import gzip
import io
import json
import math
import os
import time
from concurrent.futures import ProcessPoolExecutor, as_completed
from dataclasses import replace
from pathlib import Path
from typing import Any

import numpy as np

from tss.studies import StudyResult, register_study

EPOCH = "2026-01-01T12:00:00Z"
CHAPMAN_SEEDS = (1, 2, 3, 4, 5)
"""The noise seeds of ``wp4_campaign`` (``DEFAULT_SEEDS``)."""
ISIS_SAMPLE = 400
ISIS_SAMPLE_SEED = 20261105
"""The development sample of WP4 Phase 6: a seeded draw of 400 record indices (``numpy.random.default_rng`` with this seed)."""
ISIS_NOISE_SEED_OFFSET = 1
"""The noise seed of an ISIS-1 record is its index plus this, as in ``isis1_retrieval``."""

DEFAULTS: dict[str, Any] = {
    "profiles": None, "seeds": list(CHAPMAN_SEEDS), "clutter": ["on", "off"],
    "isis_sample": ISIS_SAMPLE, "isis_sample_seed": ISIS_SAMPLE_SEED, "isis_indices": None,
    "theta_deg": None, "workers": None, "configuration": "leo_500km_single",
    "uncertainty": {}, "levels_hook": None, "m2_reference": "wp5_rebaseline_m2", "peak": None,
    "scene_file": None, "scene_indices": None,
}

_S: dict[str, Any] = {}


# -- the cases -----------------------------------------------------------------------


def isis_sample_indices(n_records: int, sample: int, seed: int) -> list[int]:
    """The record indices of the development sample, sorted (the draw of ``isis1_retrieval``)."""
    if not sample:
        return []
    g = np.random.default_rng(int(seed))
    return sorted(int(i) for i in g.choice(n_records, min(int(sample), n_records), replace=False))


def job_list(opts: dict[str, Any], n_isis_records: int) -> list[tuple[Any, ...]]:
    """Every chain run, as ``(kind, key, seed, clutter)``; the ISIS-1 ones first (they are the long ones)."""
    from tss.studies import wp4_campaign as w

    jobs: list[tuple[Any, ...]] = []
    idx = (sorted(int(i) for i in opts["isis_indices"]) if opts.get("isis_indices")
           else isis_sample_indices(n_isis_records, int(opts["isis_sample"] or 0), int(opts["isis_sample_seed"])))
    for i in idx:
        for c in opts["clutter"]:
            jobs.append(("isis", int(i), int(i) + ISIS_NOISE_SEED_OFFSET, str(c)))
    # WP7: the stored IRI scenes of ``trade_scenes`` (``scene_file``), each with its own noise seed (its index plus one)
    for i in (opts.get("scene_indices") or []):
        for c in opts["clutter"]:
            jobs.append(("scene", int(i), int(i) + ISIS_NOISE_SEED_OFFSET, str(c)))
    for p in ([] if opts.get("scene_file") else (opts["profiles"] or list(w.PROFILES))):
        for s in opts["seeds"]:
            for c in opts["clutter"]:
                jobs.append(("chapman", str(p), int(s), str(c)))
    return jobs


def run_id(job: tuple[Any, ...]) -> str:
    kind, key, seed, clutter = job
    return f"{kind}:{key}:{seed}:{clutter}"


# -- one run -------------------------------------------------------------------------


def _init(config: dict[str, Any], opts: dict[str, Any]) -> None:
    for name in ("OMP_NUM_THREADS", "MKL_NUM_THREADS", "OPENBLAS_NUM_THREADS", "NUMEXPR_NUM_THREADS"):
        os.environ.setdefault(name, "1")
    from tss.config import load_yaml, resolve_path
    from tss.pipeline import build_tiers
    from tss.studies import isis1_retrieval as iso
    from tss.studies import wp4_campaign as w

    _S["config"], _S["opts"] = config, opts
    tiers = dict(config["tiers"])
    _S["shared"] = build_tiers({k: v for k, v in tiers.items() if k not in ("l0", "l2")})
    _S["clutter"] = {"on": w._clutter_for(config, "on"), "off": None}
    _S["conf"] = load_yaml(resolve_path(str(opts["configuration"]), subdir="configurations"))
    _S["records"] = iso.select_records([4, 5, 6, 7, 8, 9]) if opts["isis_sample"] or opts["isis_indices"] else []
    _S["unc"] = {"enabled": True, **dict(opts.get("uncertainty") or {})}
    if opts.get("scene_file"):
        from tss.studies.trade_scenes import SceneSet

        _S["scenes"] = SceneSet.load(str(opts["scene_file"]))


def _col(flags: dict[str, Any], key: str, n: int, *, negative_is_nan: bool = False) -> np.ndarray:
    raw = flags.get(key)
    if raw is None:
        return np.full(n, np.nan)
    a = np.asarray(raw, dtype=float)
    a = a[:, 0] if a.ndim == 2 else a
    if negative_is_nan:
        a = np.where(a >= 0.0, a, np.nan)
    return a if a.shape == (n,) else np.full(n, np.nan)


def collect(res: Any, rid: str, meta: dict[str, Any], l1: Any, platform: Any) -> dict[str, Any]:
    """The run row and the sample and level arrays of one chain run."""
    from tss.constants import plasma_frequency
    from tss.l5_assessment.scoring import truth_altitude_at_density_m, truth_echo_cells

    ion, prof, truth = res.ionogram, res.retrieved, res.truth
    fl = dict(ion.flags or {})
    f = np.asarray(ion.freq_hz, dtype=float)
    n = f.size
    vr = np.asarray(ion.virtual_range_m, dtype=float)
    r_o = vr[:, 0] if vr.ndim == 2 else vr
    snr = np.asarray(ion.snr_db, dtype=float)
    snr_o = snr[:, 0] if snr.ndim == 2 else snr
    quality = _col(fl, "sample_quality", n)
    sigma = _col(fl, "range_sigma_m", n, negative_is_nan=True)
    conf = _col(fl, "label_confidence", n, negative_is_nan=True)
    cells = truth_echo_cells(res.echoes)
    t_range = np.full(n, np.nan)
    for fc, rc, mc in zip(cells["freq_hz"], cells["range_m"], cells["mode"], strict=True):
        if str(mc) == "O":
            k = int(np.argmin(np.abs(f - fc)))
            if abs(f[k] - fc) <= 1.0:
                t_range[k] = float(rc)
    samples = {"freq_hz": f, "truth_range_m": t_range, "track_range_m": r_o, "snr_db": snr_o,
               "quality": quality, "sigma_m": sigma, "confidence": conf}

    pf = dict(prof.flags or {})
    unc = dict(pf.get("uncertainty") or {})
    alt = np.asarray(prof.alt_m, dtype=float)
    ne = np.asarray(prof.ne, dtype=float)
    terms = unc.get("sigma_terms_m") or {}
    nan_n = np.full(alt.shape, np.nan)
    t_alt = truth_altitude_at_density_m(prof, truth) if alt.size else nan_n
    with np.errstate(invalid="ignore"):
        pfreq = plasma_frequency(np.where(ne > 0.0, ne, np.nan)) if alt.size else nan_n
    levels = {
        "alt_m": alt, "ne": ne, "plasma_freq_hz": pfreq,
        "alt_sigma_m": np.asarray(prof.alt_sigma_m, dtype=float) if prof.alt_sigma_m is not None else nan_n,
        "sigma_range_m": np.asarray(terms.get("range", nan_n), dtype=float),
        "sigma_f0_m": np.asarray(terms.get("f0", nan_n), dtype=float),
        "ne_sigma": np.asarray(prof.ne_sigma, dtype=float) if prof.ne_sigma is not None else nan_n,
        "truth_alt_m": t_alt, "height_error_m": alt - t_alt,
    }
    pri = dict((fl.get("tracker") or {}).get("priors") or {})
    req = res.assessment.requirements if res.assessment is not None else {}

    def ach(r: str) -> float:
        try:
            return float((req.get(r) or {}).get("achieved"))
        except (TypeError, ValueError):
            return float("nan")

    row = {
        "run_id": rid, **meta,
        "fn_sat_true_hz": float(l1.plasma_frequency_at(truth, platform.alt_m)),
        "f0_hz": float(pf.get("start_plasma_hz", float("nan"))), "f0_source": str(pf.get("starting_value", "")),
        "step_hz": _step_at(f, float(pf.get("start_plasma_hz", float("nan")))),
        "f0_method": str(pri.get("f_n_method")), "f0_prior_hz": float(pri["f_n_hz"]) if pri.get("f_n_hz") is not None else float("nan"),
        "f0_sigma_hz": float(unc.get("f0_sigma_hz", float("nan"))),
        "no_trace": bool(pf.get("no_trace", False)), "uncertainty_error": str(pf.get("uncertainty_error", "")),
        "n_traced": int(np.count_nonzero(np.isfinite(r_o))), "n_levels": int(alt.size),
        "sci05": ach("SCI-05"), "sci07_m": ach("SCI-07"), "ins10_db": ach("INS-10"),
        "run_s": float(sum(res.timing_s.values())),
    }
    if _S.get("opts", {}).get("keep_assessment") and res.assessment is not None:
        # WP7: the L5 verdict, achieved value, margin and threshold of every requirement, as JSON (off by default)
        row["assessment"] = json.dumps({
            rid: {k: rec.get(k) for k in ("verdict", "achieved", "margin", "threshold")}
            for rid, rec in res.assessment.requirements.items()}, default=_json_default)
    out = {"run": row, "samples": samples, "levels": levels}
    pk = _S.get("opts", {}).get("peak")
    if pk and pk.get("enabled"):
        # WP6 Phase 2: the peak estimate's row and the inputs it was made from (``wp6_peak``)
        from tss.studies import wp6_peak as wpk

        row.update(wpk.peak_row(res))
        out["peak_inputs"] = wpk.peak_inputs(res, rid)
    return out


def _json_default(v: Any) -> Any:
    """numpy scalars and arrays in an assessment record."""
    if isinstance(v, np.generic):
        return v.item()
    if isinstance(v, np.ndarray):
        return v.tolist()
    return str(v)


def _step_at(grid_hz: np.ndarray, f_hz: float) -> float:
    """The frequency step of the sweep across ``f_hz`` (the unit of the starting value's error)."""
    g = np.unique(np.asarray(grid_hz, dtype=float))
    g = g[np.isfinite(g)]
    if g.size < 2 or not np.isfinite(f_hz):
        return float("nan")
    i = int(np.searchsorted(g, float(f_hz)))
    lo, hi = max(i - 1, 0), min(i, g.size - 1)
    if hi == lo:
        hi = min(lo + 1, g.size - 1)
    return float(g[hi] - g[lo])


def run_job(job: tuple[Any, ...]) -> dict[str, Any]:
    """One chain run, in a worker."""
    from tss.pipeline import Pipeline
    from tss.studies import build_instrument, campaign_grids, platform_for, sweep_from_config
    from tss.studies import wp4_campaign as w

    kind, key, seed, clutter = job
    config, conf = _S["config"], _S["conf"]
    sweep, _ = sweep_from_config(config, io.StringIO())
    alt_m, freq_hz = campaign_grids(config)
    rid = run_id(job)
    t0 = time.perf_counter()
    c0 = time.process_time()
    try:
        if kind == "scene":
            from tss.studies.trade_scenes import replay_tier

            sc = _S["scenes"]
            k = int(key)
            l0, epoch = replay_tier(sc, k), sc.epoch[k]
            platform = replace(platform_for(conf, epoch), lat_deg=float(sc.lat_deg[k]), lon_deg=float(sc.lon_deg[k]), epoch=epoch)
            meta = {"set": "iri", "case": f"scene_{k}", "seed": int(seed), "clutter": clutter, "lat_deg": float(sc.lat_deg[k]),
                    "lon_deg": float(sc.lon_deg[k]), "epoch": epoch, "index": k, "quality_index": -1,
                    "scene_band": int(sc.band[k]), "scene_weight": float(sc.weight[k]),
                    "scene_fn_sat_hz": float(sc.fn_sat_hz[k])}
        elif kind == "chapman":
            lat, lt, *_ = w.PROFILES[key]
            platform = replace(platform_for(conf, EPOCH), lat_deg=float(lat), lon_deg=w._lon_for_local_time(lt))
            l0, epoch = w._l0_for(key), EPOCH
            meta = {"set": "chapman", "case": key, "seed": int(seed), "clutter": clutter, "lat_deg": float(lat),
                    "lon_deg": float(platform.lon_deg), "epoch": epoch, "index": -1, "quality_index": -1}
        else:
            from tss.studies.wp4_dispersion import MeasuredTopside

            prof = _S["records"][int(key)]
            l0, epoch = MeasuredTopside(prof), prof.epoch.strftime("%Y-%m-%dT%H:%M:%SZ")
            platform = replace(platform_for(conf, epoch), alt_m=float(prof.sat_alt_km) * 1e3,
                               lat_deg=float(prof.lat_deg), lon_deg=float(prof.lon_deg), epoch=epoch)
            meta = {"set": "isis1", "case": f"isis_{int(key)}", "seed": int(seed), "clutter": clutter,
                    "lat_deg": float(prof.lat_deg), "lon_deg": float(prof.lon_deg), "epoch": epoch,
                    "index": int(key), "quality_index": int(prof.quality)}
        tiers = {**_S["shared"], "l0": l0, "l2": build_instrument(config["tiers"]["l2"], config, conf)}
        kwargs: dict[str, Any] = {"seed": int(seed), "keep_intermediates": True, "uncertainty": _S["unc"]}
        if (_S["opts"].get("peak") or {}).get("enabled"):
            kwargs["peak"] = dict(_S["opts"]["peak"])
        if _S["clutter"][clutter] is not None:
            kwargs["clutter"] = _S["clutter"][clutter]
        res = Pipeline(tiers, **kwargs).run_configuration(
            str(_S["opts"]["configuration"]), platform=platform, sweep=sweep, freq_hz=freq_hz, alt_m=alt_m, epoch=epoch)
        out = collect(res, rid, meta, tiers["l1"], platform)
        hook = _S["opts"].get("levels_hook")
        if hook and out["levels"] is not None:
            # extra per-level columns from the run's own objects: "module:function", called with
            # (result, tiers, platform) and returning a name -> array mapping of the profile's length
            import importlib

            mod, _, fn = str(hook).partition(":")
            out["levels"].update(getattr(importlib.import_module(mod), fn)(res, tiers, platform))
        if kind == "isis":
            from tss.studies import isis1_retrieval as iso

            s05, s07 = iso.span_scores(res.retrieved, res.truth, float(np.min(prof.alt_km)) * 1e3,
                                       float(prof.sat_alt_km) * 1e3)
            out["run"].update({"sci05_span": s05, "sci07_span_m": s07, "stratum": iso.stratum(prof),
                               "fn_band": iso.fn_band(float(prof.plasma_freq_sat_mhz)),
                               "fn_sat_isis_mhz": float(prof.plasma_freq_sat_mhz), "sat_alt_km": float(prof.sat_alt_km)})
        out["run"]["error"] = ""
        out["run"]["wall_s"] = time.perf_counter() - t0
        out["run"]["cpu_s"] = time.process_time() - c0
        return out
    except Exception as exc:  # noqa: BLE001  (a failed run is reported, not dropped)
        return {"run": {"run_id": rid, "set": kind, "case": str(key), "seed": int(seed), "clutter": clutter,
                        "error": f"{type(exc).__name__}: {str(exc)[:200]}", "wall_s": time.perf_counter() - t0},
                "samples": None, "levels": None}


# -- the exponential cases -----------------------------------------------------------


def exponential_rows(thetas: list[float]) -> list[dict[str, Any]]:
    from tss.studies import wp6_uncertainty as wu

    rows = []
    for th in thetas:
        c = wu.exponential_case(float(th))
        for k, (f, r) in enumerate(zip(c["freq_hz"], c["range_m"], strict=True)):
            rows.append({"case": c["label"], "theta_deg": float(th), "k": k, "freq_hz": float(f), "range_m": float(r),
                         "f0_true_hz": float(c["f0_true_hz"]), "h_s_m": float(c["h_s_m"])})
    return rows


# -- the output ----------------------------------------------------------------------


def _write_gz(path: Path, header: list[str], rows: Any) -> None:
    """A gzip CSV with no timestamp in its header, so the same rows give the same bytes."""
    with open(path, "wb") as raw, gzip.GzipFile(filename="", mode="wb", fileobj=raw, mtime=0) as gz:
        text = io.TextIOWrapper(gz, encoding="utf-8", newline="")
        wr = csv.writer(text)
        wr.writerow(header)
        for r in rows:
            wr.writerow(r)
        text.flush()
        text.detach()


def read_gz(path: Path) -> list[dict[str, str]]:
    with gzip.open(path, "rt", encoding="utf-8", newline="") as fh:
        return list(csv.DictReader(fh))


def write_outputs(out_dir: Path, results: list[dict[str, Any]]) -> list[Path]:
    runs = [r["run"] for r in results]
    cols = sorted({k for r in runs for k in r}, key=lambda k: (k != "run_id", k))
    p_runs = out_dir / "wp6_campaign_runs.csv"
    with p_runs.open("w", encoding="utf-8", newline="") as fh:
        wr = csv.DictWriter(fh, fieldnames=cols)
        wr.writeheader()
        wr.writerows(runs)
    s_cols = ["freq_hz", "truth_range_m", "track_range_m", "snr_db", "quality", "sigma_m", "confidence"]
    l_cols = ["alt_m", "ne", "plasma_freq_hz", "alt_sigma_m", "sigma_range_m", "sigma_f0_m", "ne_sigma",
              "truth_alt_m", "height_error_m"]
    first = next((r["levels"] for r in results if r["levels"] is not None), {})
    l_cols += sorted(k for k in first if k not in l_cols)    # columns a levels_hook added

    def rows_of(kind: str, names: list[str]):
        for r in results:
            blk = r[kind]
            if blk is None:
                continue
            n = len(blk[names[0]])
            for k in range(n):
                yield [r["run"]["run_id"], k, *(repr(float(blk[c][k])) for c in names)]

    p_s = out_dir / "wp6_campaign_samples.csv.gz"
    _write_gz(p_s, ["run_id", "k", *s_cols], rows_of("samples", s_cols))
    p_l = out_dir / "wp6_campaign_levels.csv.gz"
    _write_gz(p_l, ["run_id", "level", *l_cols], rows_of("levels", l_cols))
    return [p_runs, p_s, p_l]


def _median(v: list[float]) -> float:
    a = np.asarray([x for x in v if x is not None and math.isfinite(x)], dtype=float)
    return float(np.median(a)) if a.size else float("nan")


def summarise(results: list[dict[str, Any]], opts: dict[str, Any], wall_s: float, workers: int,
              reference_root: Path | None) -> tuple[str, dict[str, Any]]:
    runs = [r["run"] for r in results]
    bad = [r for r in runs if r.get("error")]
    lines = [f"{len(runs)} chain runs ({len(bad)} failed) on {workers} workers, {wall_s / 60:.1f} min wall, "
             f"{sum(float(r.get('wall_s', 0.0)) for r in runs) / 3600:.2f} CPU h; uncertainty switch on.", ""]
    metrics: dict[str, Any] = {"n_runs": len(runs), "n_failed": len(bad), "wall_s": wall_s}
    lines += ["| Set | Clutter | Runs | SCI-05 median | SCI-07 km median | f0 source (onboard / lowest_trace / other) | no trace | "
              "traced samples, median | levels, median |", "|---|---|---|---|---|---|---|---|---|"]
    for s in ("chapman", "isis1"):
        for c in opts["clutter"]:
            rs = [r for r in runs if r.get("set") == s and r.get("clutter") == c and not r.get("error")]
            if not rs:
                continue
            src = [r.get("f0_source", "") for r in rs]
            lines.append(
                f"| {s} | {c} | {len(rs)} | {_median([r['sci05'] for r in rs]):.4f} | "
                f"{_median([r['sci07_m'] for r in rs]) / 1e3:.2f} | "
                f"{src.count('onboard')} / {src.count('lowest_trace')} / {len(src) - src.count('onboard') - src.count('lowest_trace')}"
                f" | {sum(bool(r.get('no_trace')) for r in rs)} | {_median([r['n_traced'] for r in rs]):.0f} | "
                f"{_median([r['n_levels'] for r in rs]):.0f} |")
            metrics[f"{s}_{c}"] = {"n": len(rs), "sci05_median": _median([r["sci05"] for r in rs]),
                                   "sci07_median_m": _median([r["sci07_m"] for r in rs])}
    # the switch changes no score: compare with the references of the M2 campaign
    if reference_root is not None:
        m2 = str(opts.get("m2_reference") or "wp5_rebaseline_m2")
        diffs: dict[str, Any] = {}
        for c in opts["clutter"]:
            ref = reference_root / f"{m2}_chapman_{c}" / "wp4_campaign_runs.csv"
            if ref.exists():
                with ref.open(encoding="utf-8", newline="") as fh:
                    old = {(r["profile"], int(r["seed"])): float(r["sci05"]) for r in csv.DictReader(fh)}
                d = [abs(r["sci05"] - old[(r["case"], r["seed"])]) for r in runs
                     if r.get("set") == "chapman" and r.get("clutter") == c and (r["case"], r["seed"]) in old
                     and not r.get("error")]
                diffs[f"chapman_{c}"] = {"n": len(d), "max_abs_sci05_difference": float(max(d)) if d else float("nan")}
        ref = reference_root / f"{m2}_isis1" / "isis1_retrieval_records.csv"
        if ref.exists():
            with ref.open(encoding="utf-8", newline="") as fh:
                old_i = {(int(r["index"]), r["clutter"]): float(r["sci05_span"]) for r in csv.DictReader(fh)}
            d = [abs(r["sci05_span"] - old_i[(r["index"], r["clutter"])]) for r in runs
                 if r.get("set") == "isis1" and (r["index"], r["clutter"]) in old_i and not r.get("error")
                 and math.isfinite(r.get("sci05_span", float("nan")))]
            diffs["isis1"] = {"n": len(d), "max_abs_sci05_span_difference": float(max(d)) if d else float("nan")}
        if diffs:
            lines += ["", f"Against the {m2} references (the uncertainty switch must change no score; the Chapman "
                      "reference csv holds six decimals, so differences up to 5e-7 are its rounding): "
                      + "; ".join(f"{k}: {v['n']} runs, largest difference "
                                  f"{list(v.values())[1]:.3g}" for k, v in diffs.items()) + "."]
            metrics["against_m2"] = diffs
    if bad:
        lines += ["", f"Failed runs: {len(bad)}; first: {bad[0]['run_id']}: {bad[0]['error']}"]
    return "\n".join(lines) + "\n", metrics


@register_study(
    "wp6_campaign",
    description="WP6 Phase 1b harness: Chapman, ISIS-1 sample and exponential cases with calibration intermediates kept",
    work_packages=["WP6"],
    claims=["C2"],
    status="implemented",
    requirements=["SCI-05", "SCI-07", "SCI-18"],
)
def run(out_dir: Path, *, config: dict[str, Any], manifest: Any) -> StudyResult:
    opts = {**DEFAULTS, **dict(config.get("wp6_campaign", {}) or {})}
    manifest.seeds = {**dict(getattr(manifest, "seeds", {}) or {}), "chapman_noise": list(opts["seeds"]),
                      "isis_sample": int(opts["isis_sample_seed"]), "isis_noise_offset": ISIS_NOISE_SEED_OFFSET}
    from tss.config import repo_root

    t0 = time.perf_counter()
    workers = int(opts["workers"] or max((os.cpu_count() or 2) - 2, 1))
    _init(config, opts)
    jobs = job_list(opts, len(_S["records"]))
    workers = max(1, min(workers, len(jobs)))
    results: dict[str, dict[str, Any]] = {}
    if workers <= 1:
        for j in jobs:
            results[run_id(j)] = run_job(j)
    else:
        with ProcessPoolExecutor(max_workers=workers, initializer=_init, initargs=(config, opts)) as ex:
            futs = {ex.submit(run_job, j): j for j in jobs}
            for fut in as_completed(futs):
                results[run_id(futs[fut])] = fut.result()
    ordered = [results[run_id(j)] for j in sorted(jobs, key=lambda j: (j[0] != "chapman", str(j[1]).zfill(8), j[2], j[3]))]
    outputs = write_outputs(out_dir, ordered)

    thetas = list(opts["theta_deg"] or [5.0, 10.0, 30.0, 50.0, 70.0, 90.0])
    ex_rows = exponential_rows(thetas)
    p_ex = out_dir / "wp6_campaign_exponential.csv"
    with p_ex.open("w", encoding="utf-8", newline="") as fh:
        wr = csv.DictWriter(fh, fieldnames=list(ex_rows[0]))
        wr.writeheader()
        wr.writerows(ex_rows)
    outputs.append(p_ex)

    ref_root = repo_root() / "data" / "reference"
    text, metrics = summarise(ordered, opts, time.perf_counter() - t0, workers, ref_root if ref_root.exists() else None)
    p_json = out_dir / "wp6_campaign.json"
    p_json.write_text(json.dumps({"options": opts, "metrics": metrics}, indent=2, default=str), encoding="utf-8")
    outputs.append(p_json)
    # A run that raised is a hole in the result, not a data point (code review C-M05).
    return StudyResult(outputs=outputs, summary=text, metrics=metrics,
                       exit_code=1 if metrics["n_failed"] else 0)
