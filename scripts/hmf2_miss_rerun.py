"""Layer: scripts
WP: WP7
Claims: C2
Status: exploratory
Requirements: SCI-01

Rerun chosen scenes of the pinned WP7 sweep through the chain, with a tracker or peak option changed, and keep the intermediates.

Used by ``scripts/hmf2_miss_diagnosis.py`` (the hmF2-miss note of 1 January 2027).  Nothing here changes a default or a pinned result: a
trial option is passed for one call only, and a run with no option reproduces the pinned run of the same scene (the check is in the note).
The scene sets, seeds, clutter and settings are those of ``wp7_p3_sweep_defaults2`` (``trade_space.full``, 10 m and every antenna alike).

    from hmf2_miss_rerun import rerun
    out = rerun([("wp7_a1_700km_10m_o2_max", 88), ...], tracker={"trace_end": True}, peak={"enabled": True}, workers=4)

Each result is a dict with the run row (``run``), the ionogram samples (``freq_hz``, ``range_m``, ``snr_db``, ``quality``), the tracker's
cusp and ground records, the retrieved profile and the peak record.
"""

from __future__ import annotations

import re
from concurrent.futures import ProcessPoolExecutor, as_completed
from dataclasses import replace
from pathlib import Path
from typing import Any

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
PIN = ROOT / "data" / "reference" / "wp7_p3_sweep_defaults2"
_W: dict[str, Any] = {}


def _cell_parts(cell: str) -> tuple[int, int, str, str]:
    m = re.match(r"wp7_a1_(\d+)km_(\d+)m_(o\d)_(min|max)$", cell)
    if not m:
        raise ValueError(cell)
    return int(m.group(1)), int(m.group(2)), m.group(3), m.group(4)


def _config(tracker: dict[str, Any] | None, peak: dict[str, Any] | None, extra: dict[str, Any] | None) -> dict[str, Any]:
    from tss.config import load_campaign
    from tss.studies.trade_space import with_tracker

    cfg = load_campaign("trade_space").config
    cfg = with_tracker(cfg, tracker)
    return cfg


def _init(cell: str, tracker: dict[str, Any] | None, peak: dict[str, Any] | None, cusp_max_trim: int | None = None) -> None:
    if cusp_max_trim:
        # an exploratory trial: the tracker's cusp fit may leave out more trailing samples (default 3).  Patched in this worker only.
        import functools

        from tss.l3_signal import tracker as tk

        tk.cusp_fit = functools.partial(getattr(tk.cusp_fit, "func", tk.cusp_fit), max_trim=int(cusp_max_trim))
    from tss.l4_retrieval.lateral_offset import DEFAULT_TILT_DEG
    from tss.studies import wp6_budget as wb
    from tss.studies import wp6_campaign as wc

    alt, ant, orb, sol = _cell_parts(cell)
    cfg = _config(tracker, peak, None)
    unc = {**wb.UNCERTAINTY, "lateral_tilt_deg": DEFAULT_TILT_DEG}
    pk = {"enabled": True, **dict(peak or {})}
    opts = {**wc.DEFAULTS, "configuration": f"wp7_a1_{alt}km_{ant}m_{orb}", "isis_sample": 0, "profiles": [], "seeds": [1],
            "clutter": ["on"], "uncertainty": unc, "keep_assessment": True, "peak": pk,
            "scene_file": str(PIN / "scene_sets" / f"{orb}_{alt}km_{sol}.npz"), "scene_indices": [0],
            "levels_hook": "tss.studies.wp6_budget:extra_levels"}
    wc._init(cfg, opts)
    _W["cell"] = cell


def run_scene(job: tuple[str, int]) -> dict[str, Any]:
    """One scene through the chain; the pinned run's settings, plus the trial options given to :func:`rerun`."""
    import io
    import time

    from tss.pipeline import Pipeline
    from tss.studies import build_instrument, campaign_grids, platform_for, sweep_from_config
    from tss.studies import wp6_campaign as wc
    from tss.studies.trade_scenes import replay_tier

    cell, k = job
    if _W.get("cell") != cell:
        raise RuntimeError("worker initialised for another cell")
    config, conf = wc._S["config"], wc._S["conf"]
    sweep, _ = sweep_from_config(config, io.StringIO())
    alt_m, freq_hz = campaign_grids(config)
    sc = wc._S["scenes"]
    l0, epoch = replay_tier(sc, k), sc.epoch[k]
    platform = replace(platform_for(conf, epoch), lat_deg=float(sc.lat_deg[k]), lon_deg=float(sc.lon_deg[k]), epoch=epoch)
    meta = {"set": "iri", "case": f"scene_{k}", "seed": k + 1, "clutter": "on", "lat_deg": float(sc.lat_deg[k]),
            "lon_deg": float(sc.lon_deg[k]), "epoch": epoch, "index": k, "quality_index": -1, "scene_band": int(sc.band[k]),
            "scene_weight": float(sc.weight[k]), "scene_fn_sat_hz": float(sc.fn_sat_hz[k])}
    tiers = {**wc._S["shared"], "l0": l0, "l2": build_instrument(config["tiers"]["l2"], config, conf)}
    kwargs: dict[str, Any] = {"seed": k + 1, "keep_intermediates": True, "uncertainty": wc._S["unc"], "peak": dict(wc._S["opts"]["peak"]),
                              "clutter": wc._S["clutter"]["on"]}
    t0 = time.perf_counter()
    res = Pipeline(tiers, **kwargs).run_configuration(
        str(wc._S["opts"]["configuration"]), platform=platform, sweep=sweep, freq_hz=freq_hz, alt_m=alt_m, epoch=epoch)
    out = wc.collect(res, f"scene:{k}:{k + 1}:on", meta, tiers["l1"], platform)
    from tss.l5_assessment.scoring import truth_echo_cells

    ion, prof = res.ionogram, res.retrieved
    cells = truth_echo_cells(res.echoes)
    fl = dict(ion.flags or {})
    tr = dict(fl.get("tracker") or {})
    pf = dict(prof.flags or {})
    return {
        "cell": cell, "index": k, "run": out["run"], "levels": out["levels"], "wall_s": time.perf_counter() - t0,
        "freq_hz": np.asarray(ion.freq_hz, float), "range_m": np.asarray(ion.virtual_range_m, float),
        "snr_db": np.asarray(ion.snr_db, float), "quality": np.asarray(fl.get("sample_quality", np.zeros(len(ion.freq_hz))), float),
        "mode": [str(m) for m in (fl.get("sample_mode") or [])],
        "tracker": {k2: tr[k2] for k2 in ("cusp", "ground", "priors", "echo_run", "ox_gap", "trace_end", "settings") if k2 in tr},
        "peak": dict(pf.get("peak") or {}),
        "ret_alt_m": np.asarray(prof.alt_m, float), "ret_ne": np.asarray(prof.ne, float),
        "truth_alt_m": np.asarray(res.truth.alt_m, float), "truth_ne": np.asarray(res.truth.ne, float),
        "echo_freq_hz": np.asarray(cells["freq_hz"], float), "echo_range_m": np.asarray(cells["range_m"], float),
        "echo_mode": [str(m) for m in cells["mode"]],
        "ion_flag_keys": sorted(fl.keys()), "prof_flag_keys": sorted(pf.keys()),
    }


def rerun(jobs: list[tuple[str, int]], *, tracker: dict[str, Any] | None = None, peak: dict[str, Any] | None = None,
          cusp_max_trim: int | None = None, workers: int = 4) -> list[dict[str, Any]]:
    """The scenes ``jobs`` (cell name, scene index) through the chain, cell by cell; ``tracker`` and ``peak`` are trial options."""
    out: list[dict[str, Any]] = []
    for cell in sorted({c for c, _ in jobs}):
        ks = [k for c, k in jobs if c == cell]
        with ProcessPoolExecutor(max_workers=max(1, min(workers, len(ks))), initializer=_init, initargs=(cell, tracker, peak, cusp_max_trim)) as ex:
            futs = [ex.submit(run_scene, (cell, k)) for k in ks]
            for f in as_completed(futs):
                out.append(f.result())
    return out
