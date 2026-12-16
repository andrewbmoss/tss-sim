"""Layer: studies
WP: WP6
Claims: C2
Status: implemented
Requirements: SCI-05, SCI-07

WP6 follow-on: the ``start_fix`` preset and the clutter ``row_jitter`` on ISIS-1 records the rule never saw.

WHY
---
The held-out runs of the 860-run development sample (``wp6_start_fix``) hold none that start much too high, so they can
only show that the preset does no harm.  Here the records are taken from outside that sample, where the problem can
occur: drawn at random, by a fixed seed, from those whose archive f_N at the spacecraft is below ``below_mhz``.  They
are chosen before any run, never by how a run turns out.

THE RUNS
--------
Each record once with clutter on, in four variants: ``off`` (``uh_start`` false, the tracker before 12 December 2026),
``start_fix`` (``uh_start`` true, now the default),
``jitter`` (``clutter.plasma_resonances.row_jitter = 1``) and ``both``.  The noise seed is the campaign's for the
record.  The measures are those of ``wp6_start_fix``.

RUNNING
-------
``tss study wp6_start_unseen --out results/wp6_start_unseen --strict``; 800 chain runs, about 20 minutes on 18
workers.  Options under ``wp6_start_unseen``: ``n`` (200), ``below_mhz`` (1.2), ``seed`` (20261212),
``earlier_seeds`` (``[20261211]``: the draws whose records this one leaves out; ``[]`` for none), ``workers``.

The first draw (seed 20261211) was used to refine the rule (``wp6_start_unseen_first``); the default draw is the second,
of records neither the rule nor its refinement has seen.
"""

from __future__ import annotations

import json
import os
from collections.abc import Sequence
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path
from typing import Any

import numpy as np

from tss.studies import StudyResult, register_study

N_RECORDS = 200
BELOW_MHZ = 1.2
SEED = 20261212
EARLIER_SEEDS: tuple[int, ...] = (20261211,)
QUALITIES: tuple[int, ...] = (4, 5, 6, 7, 8, 9)
GROUP = "isis1, unseen records"


def unseen_indices(fn_mhz: Sequence[float], *, sample: set[int], below_mhz: float, n: int, seed: int) -> list[int]:
    """``n`` records at random, sorted, from those outside ``sample`` with f_N below ``below_mhz``."""
    pool = [i for i, f in enumerate(fn_mhz) if i not in sample and f < below_mhz]
    if len(pool) <= n:
        return pool
    pick = np.random.default_rng(seed).choice(len(pool), size=n, replace=False)
    return sorted(pool[int(k)] for k in pick)


def taken_records(fn_mhz: Sequence[float], *, sample: set[int], below_mhz: float, n: int,
                  earlier_seeds: Sequence[int]) -> set[int]:
    """``sample`` and the records of the earlier draws, which a later draw must not use again."""
    taken = set(sample)
    for seed in earlier_seeds:
        taken |= set(unseen_indices(fn_mhz, sample=sample, below_mhz=below_mhz, n=n, seed=int(seed)))
    return taken


def variant_config(config: dict[str, Any], variant: str) -> dict[str, Any]:
    """The config with the variant's switches on; ``config`` is not modified."""
    from tss.config import apply_simulator_preset

    # The pinned runs used the simulator as it was: no echo Doppler in the samples, and row jitter only where the
    # variant asks for it.
    out = apply_simulator_preset(config, "legacy")
    l3 = out["tiers"].get("l3") or "baseline"
    l3 = {"name": l3} if isinstance(l3, str) else dict(l3)
    # ``uh_start`` is on by default since 12 December 2026, so each variant says which it is, on the tracker of before
    # the freeze of 15 December.
    l3["tracker"] = {"preset": "pre_freeze", **dict(l3.get("tracker") or {}), "uh_start": variant in ("start_fix", "both")}
    out["tiers"]["l3"] = l3
    if variant in ("jitter", "both"):
        out["clutter"].setdefault("plasma_resonances", {})["row_jitter"] = 1.0
    return out


def _init(config: dict[str, Any], opts: dict[str, Any]) -> None:
    from tss.studies import wp6_campaign as wc

    wc._init(config, opts)


def _run(job: tuple[Any, ...]) -> dict[str, Any]:
    from tss.studies import wp6_campaign as wc

    run = wc.run_job(job)["run"]
    keys = ("run_id", "set", "clutter", "index", "f0_hz", "f0_method", "fn_sat_true_hz", "sci05_span", "sci07_span_m", "error")
    return {k: run.get(k) for k in keys}


@register_study(
    "wp6_start_unseen",
    description="WP6 follow-on: start_fix and the resonance row jitter on ISIS-1 records outside the development sample",
    work_packages=["WP6"],
    claims=["C2"],
    status="implemented",
    requirements=["SCI-05", "SCI-07"],
)
def run(out_dir: Path, *, config: dict[str, Any], manifest: Any) -> StudyResult:
    from tss.studies import isis1_retrieval as iso
    from tss.studies import wp6_campaign as wc
    from tss.studies import wp6_late_start as ls
    from tss.studies import wp6_start_fix as sf
    from tss.studies.wp6_field_error import as_list

    opts = dict(config.get("wp6_start_unseen", {}) or {})
    n = int(opts.get("n") or N_RECORDS)
    below = float(opts.get("below_mhz") or BELOW_MHZ)
    seed = int(opts.get("seed") or SEED)
    records = iso.select_records(list(QUALITIES))
    sample = set(wc.isis_sample_indices(len(records), wc.ISIS_SAMPLE, wc.ISIS_SAMPLE_SEED))
    fn = [float(r.plasma_freq_sat_mhz) for r in records]
    earlier = [int(x) for x in as_list(opts["earlier_seeds"])] if "earlier_seeds" in opts else list(EARLIER_SEEDS)
    taken = taken_records(fn, sample=sample, below_mhz=below, n=n, earlier_seeds=earlier)
    indices = unseen_indices(fn, sample=taken, below_mhz=below, n=n, seed=seed)
    wopts = {**wc.DEFAULTS, "isis_indices": indices, "clutter": ["on"], "seeds": [1], "profiles": None}
    jobs = [j for j in wc.job_list(wopts, 0) if j[0] == "isis"]
    workers = int(opts.get("workers") or max((os.cpu_count() or 2) - 2, 1))
    manifest.seeds = {**dict(getattr(manifest, "seeds", {}) or {}), "record_draw": seed, "earlier_draws": earlier,
                      "isis_noise_offset": wc.ISIS_NOISE_SEED_OFFSET}
    runs: dict[str, dict[str, dict[str, Any]]] = {}
    for v in sf.VARIANTS:
        runs[v] = {}
        with ProcessPoolExecutor(max_workers=workers, initializer=_init, initargs=(variant_config(config, v), wopts)) as ex:
            futs = {ex.submit(_run, job): wc.run_id(job) for job in jobs}
            for fut in as_completed(futs):
                runs[v][futs[fut]] = fut.result()

    ids = sorted(runs["off"])
    errors = [f"{v} {i}: {runs[v][i]['error']}" for v in sf.VARIANTS for i in ids if runs[v][i].get("error")]
    text, metrics = sf.report(runs, {GROUP: ids})
    out_dir.mkdir(parents=True, exist_ok=True)
    p_runs, p_json, p_fig = (out_dir / "wp6_start_unseen_runs.csv", out_dir / "wp6_start_unseen.json",
                             out_dir / "wp6_start_unseen.png")
    ls.write_rows(p_runs, [{"variant": v, **runs[v][i]} for v in sf.VARIANTS for i in ids])
    sf.figure(p_fig, runs, ids)
    p_json.write_text(json.dumps({"metrics": metrics, "indices": indices, "below_mhz": below, "seed": seed,
                                  "errors": errors}, indent=1) + "\n", encoding="utf-8")
    summary = "\n".join([
        f"{len(ids)} ISIS-1 records outside the development sample, drawn by seed {seed} from those with an archive f_N "
        f"below {below:g} MHz, clutter on, in four variants (module docstring).", "", text, "",
        "`wp6_start_unseen.png`: start used over true f_N against true f_N, and SCI-05 with each switch against SCI-05 off.",
        "", ("Runs with an error: " + "; ".join(errors[:20])) if errors else "No run failed.", ""])
    return StudyResult(outputs=[p_runs, p_json, p_fig], summary=summary, metrics=metrics)
