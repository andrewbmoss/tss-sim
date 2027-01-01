"""Layer: scripts
WP: WP7
Claims: C2
Status: exploratory
Requirements: SCI-01

One-change experiments on chosen scenes of the pinned WP7 sweep: what moves hmF2 when one thing is changed (1 January 2027).

Each scene is run once through the chain with the settings of ``wp7_p3_sweep_defaults2`` (so the base row is the pinned row), and the L4
step and the peak step are then replayed on a modified copy of the tracker's ionogram, one change at a time:

=========  ====================================================================================================================
``base``   the run as pinned (checked against the stored row by the caller)
``cut``    the O trace cut above the true foF2 (oracle) and the cusp refitted: takes away any trace beyond the cusp
``fo``     the peak step given the true foF2 in place of the cusp fit's (oracle), trace as tracked
``cutfo``  both: what is left is the extrapolation and the heights of the valid part of the trace
``nopr``   no foF2 prior in the peak fit (the cusp and the ground foF2 withheld)
``ground`` the foF2 of the ground echo tried first (``fo_source="ground"``, an existing option)
``nfit12`` the lowest 12 points in the peak fit (the value of the pinned peak results of November, an existing option)
``rgate``  observable rule, no truth: the O trace cut from the first sample whose range exceeds the spacecraft altitude
``rgate100`` the same with the limit 100 km below the spacecraft altitude
=========  ====================================================================================================================

Nothing is written to any default or pinned result.  The replays reuse the run's own tiers and settings, so ``base`` reproduces the
pinned row exactly; a replay differs from the chain only where the ionogram is modified.  ``cut`` cannot restore a sample that the
tracker's own cusp step had already removed, so where the tracker's cusp foF2 was below the true one the cut leaves the trace as it was.
"""

from __future__ import annotations

import dataclasses
from concurrent.futures import ProcessPoolExecutor, as_completed
from typing import Any

import numpy as np

import hmf2_miss_rerun as rr

KEEP = ("hmf2_est_m", "hmf2_error_m", "nmf2_est", "nmf2_error_fractional", "hmf2_sigma_m", "fit_sigma_hmf2_m", "fo_used_hz", "fo_cusp_hz",
        "fo_ground_hz", "fit_at_bound", "peak_source", "peak_status", "gap_m", "chi2_per_dof", "lowest_retrieved_alt_m", "n_levels",
        "scale_height_m")
Q_STOPPED, Q_REJECTED = 128, 64


def _cut_o(ion: Any, cut_hz: float) -> Any:
    """``ion`` with the O samples above ``cut_hz`` removed and the cusp refitted as the tracker does (``track_traces``)."""
    from tss.l3_signal.tracker import cusp_fit

    f = np.asarray(ion.freq_hz, float)
    rng = np.array(ion.virtual_range_m, float, copy=True)
    fl = dict(ion.flags or {})
    q = np.array(fl["sample_quality"], float, copy=True)
    tr = dict(fl.get("tracker") or {})
    s = tr.get("settings") or {}
    m = np.isfinite(rng[:, 0]) & (f > cut_hz)
    rng[m, 0] = np.nan
    q[m, 0] = q[m, 0].astype(int) | (Q_STOPPED | Q_REJECTED)
    ok = np.isfinite(rng[:, 0])
    cusp = None
    if np.count_nonzero(ok) >= int(s.get("cusp_min_samples", 4)):
        cusp = cusp_fit(f[ok], rng[ok, 0], fo_hint_hz=(tr.get("ground") or {}).get("fo_from_ground_hz"))
        if cusp is not None:
            idx = np.flatnonzero(ok)
            idx = idx[np.argsort(f[idx])]
            for j in idx:
                if f[j] >= cusp["fo_hz"] or j in idx[idx.size - cusp["n_dropped"]:]:
                    rng[j, 0] = np.nan
    tr["cusp"] = cusp
    fl["tracker"] = tr
    fl["sample_quality"] = q
    return dataclasses.replace(ion, virtual_range_m=rng, flags=fl)


def _range_gate_hz(ion: Any, limit_m: float) -> float | None:
    """Frequency just below the first (lowest-frequency) O sample whose range exceeds ``limit_m``; None if no sample does (observable rule)."""
    f = np.asarray(ion.freq_hz, float)
    r = np.asarray(ion.virtual_range_m, float)[:, 0]
    bad = np.isfinite(r) & (r > limit_m)
    return float(f[bad].min()) - 1.0 if bad.any() else None


def _with_fo(ion: Any, fo_hz: float | None, *, drop_ground: bool = False) -> Any:
    """``ion`` with the cusp's foF2 set to ``fo_hz`` (or with no foF2 at all when ``fo_hz`` is None and ``drop_ground``)."""
    fl = dict(ion.flags or {})
    tr = dict(fl.get("tracker") or {})
    cusp = tr.get("cusp")
    if fo_hz is None:
        tr["cusp"] = None
        if drop_ground:
            tr["ground"] = {**dict(tr.get("ground") or {}), "fo_from_ground_hz": None}
    else:
        tr["cusp"] = {**dict(cusp or {"rms_m": 0.0, "n": 0, "n_dropped": 0, "a_m": float("nan"), "b_m": float("nan")}), "fo_hz": float(fo_hz)}
    fl["tracker"] = tr
    return dataclasses.replace(ion, flags=fl)


def _replay(res: Any, ion2: Any, platform: Any, sweep: Any, peak_kw: dict[str, Any], rid: str, meta: dict[str, Any], l1: Any) -> dict[str, Any]:
    from tss.l4_retrieval.error_budget import with_uncertainty
    from tss.l4_retrieval.peak import attach_peak
    from tss.studies import wp6_campaign as wc

    l4 = wc._S["shared"]["l4"]
    ret = l4.invert(ion2, platform)
    unc = dict(wc._S["unc"])
    unc.pop("enabled", None)
    try:
        ret = with_uncertainty(ret, ion2, platform, l4=l4, **{"k_f_hz_per_s": sweep.k_f_hz_per_s, "direction": sweep.direction, **unc})
    except ValueError as exc:
        ret = dataclasses.replace(ret, flags={**dict(ret.flags or {}), "uncertainty_error": str(exc)})
    ret = attach_peak(ret, ion2, **peak_kw)
    res2 = dataclasses.replace(res, ionogram=ion2, retrieved=ret)
    row = wc.collect(res2, rid, meta, l1, platform)["run"]
    out = {k: row.get(k) for k in KEEP}
    out["n_o"] = int(np.count_nonzero(np.isfinite(np.asarray(ion2.virtual_range_m)[:, 0])))
    return out


def run_scene_experiments(job: tuple[str, int]) -> dict[str, Any]:
    """The base run of one scene, then the replays listed in the module docstring."""
    import io
    import time
    from dataclasses import replace as _r

    from tss.pipeline import Pipeline
    from tss.studies import build_instrument, campaign_grids, platform_for, sweep_from_config
    from tss.studies import wp6_campaign as wc
    from tss.studies.trade_scenes import replay_tier

    cell, k = job
    config, conf = wc._S["config"], wc._S["conf"]
    sweep, _ = sweep_from_config(config, io.StringIO())
    alt_m, freq_hz = campaign_grids(config)
    sc = wc._S["scenes"]
    l0, epoch = replay_tier(sc, k), sc.epoch[k]
    platform = _r(platform_for(conf, epoch), lat_deg=float(sc.lat_deg[k]), lon_deg=float(sc.lon_deg[k]), epoch=epoch)
    meta = {"set": "iri", "case": f"scene_{k}", "seed": k + 1, "clutter": "on", "lat_deg": float(sc.lat_deg[k]), "lon_deg": float(sc.lon_deg[k]),
            "epoch": epoch, "index": k, "quality_index": -1, "scene_band": int(sc.band[k]), "scene_weight": float(sc.weight[k]),
            "scene_fn_sat_hz": float(sc.fn_sat_hz[k])}
    tiers = {**wc._S["shared"], "l0": l0, "l2": build_instrument(config["tiers"]["l2"], config, conf)}
    peak0 = dict(wc._S["opts"]["peak"])
    t0 = time.perf_counter()
    res = Pipeline(tiers, seed=k + 1, keep_intermediates=True, uncertainty=wc._S["unc"], peak=peak0, clutter=wc._S["clutter"]["on"]).run_configuration(
        str(wc._S["opts"]["configuration"]), platform=platform, sweep=sweep, freq_hz=freq_hz, alt_m=alt_m, epoch=epoch)
    rid = f"scene:{k}:{k + 1}:on"
    base = wc.collect(res, rid, meta, tiers["l1"], platform)["run"]
    fo_true = float(base.get("fo_true_hz", float("nan")))
    peak_kw = {kk: v for kk, v in peak0.items() if kk != "enabled"}
    ion = res.ionogram
    out: dict[str, Any] = {"cell": cell, "index": k, "base": {kk: base.get(kk) for kk in KEEP}, "fo_true_hz": fo_true,
                           "wall_s": 0.0, "exp": {}}
    tr = (ion.flags or {}).get("tracker") or {}
    out["cusp"] = {kk: v for kk, v in (tr.get("cusp") or {}).items()} if tr.get("cusp") else None
    out["ground_fo_hz"] = (tr.get("ground") or {}).get("fo_from_ground_hz")
    out["priors"] = {kk: v for kk, v in (tr.get("priors") or {}).items() if np.isscalar(v)}
    if np.isfinite(fo_true):
        ion_cut = _cut_o(ion, fo_true)
        specs = {
            "cut": (ion_cut, peak_kw),
            "fo": (_with_fo(ion, fo_true), peak_kw),
            "cutfo": (_with_fo(ion_cut, fo_true), peak_kw),
            "nopr": (_with_fo(ion, None, drop_ground=True), peak_kw),
            "ground": (ion, {**peak_kw, "fo_source": "ground"}),
            "nfit12": (ion, {**peak_kw, "n_fit": 12}),
        }
        for name, margin in (("rgate", 0.0), ("rgate100", 100e3)):
            gate = _range_gate_hz(ion, platform.alt_m - margin)
            specs[name] = (_cut_o(ion, gate) if gate is not None else ion, peak_kw)
        for name, (i2, kw) in specs.items():
            try:
                out["exp"][name] = _replay(res, i2, platform, sweep, kw, rid, meta, tiers["l1"])
            except Exception as exc:  # noqa: BLE001  (reported, not dropped)
                out["exp"][name] = {"error": f"{type(exc).__name__}: {str(exc)[:160]}"}
    out["wall_s"] = time.perf_counter() - t0
    return out


def run_experiments(jobs: list[tuple[str, int]], *, workers: int = 8, log: Any = None) -> list[dict[str, Any]]:
    res: list[dict[str, Any]] = []
    for cell in sorted({c for c, _ in jobs}):
        ks = [kk for c, kk in jobs if c == cell]
        with ProcessPoolExecutor(max_workers=max(1, min(workers, len(ks))), initializer=rr._init, initargs=(cell, None, None)) as ex:
            futs = [ex.submit(run_scene_experiments, (cell, kk)) for kk in ks]
            for f in as_completed(futs):
                res.append(f.result())
                if log:
                    log(f"{cell} {res[-1]['index']} done ({len(res)}/{len(jobs)})")
    return res
