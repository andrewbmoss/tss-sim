"""Layer: scripts
WP: WP7
Claims: C2, C3
Status: implemented
Requirements: SCI-02, SCI-05, SCI-07, SCI-15, SCI-23

The WP7 P3 runs, one after the other, resumable, with the PC kept awake.

Stages, each a ``tss study ... --strict`` run into its own folder under ``results/``:

``sweep``   the full trade sweep (``trade_space``, mode ``full``): 8,760 chain runs, about 4 to 5 hours on 18 workers.
``walls``   the C3 check at 900 km, depletion walls: the 40 equatorial evening cases, ``wp7_a1_900km_5m``.
``route``   the C3 check at 900 km, route two: the first 10 seeds of the 30 of the pin, ``wp7_a1_900km_5m``.

Added on 27 December 2026, after ``start_support`` became the tracker default:

``s40``     the 16 crossed 40 m cells of the sweep (100 scenes each, the scene sets of ``data/reference/wp7_p3_sweep``), with the
            start support on: 1,600 chain runs, about 45 minutes on 18 workers, into ``wp7_p3_sweep_40m_startrule``.
``s40_start``  the same 16 cells with ``ring_zero`` and ``start_agree`` on (``trade_space.full.tracker``), into
            ``wp7_p3_sweep_40m_startfinder``; every other setting is that of ``s40``.
Added on 29 December 2026, after ``ring_zero``, ``start_agree`` and ``start_support_floor=False`` became the tracker defaults:

``s40_defaults``   the 16 cells again with the defaults (no tracker option set), into ``wp7_p3_sweep_40m_startdefaults``.
``route5_defaults``   route two at 900 km, 5 m (the 5 m pin ran with the start rule off), into ``wp7_p3_c3_route_two_900km_5m_defaults``.

Added on 31 December 2026, the sky-noise sensitivity of the WP7 grid (Hartz 1969 against the L2 default, 2.4 dB more sky near 1 MHz):

``sky_offset``      the 32 crossed cells at 700 and 900 km, 100 scenes each on the stored scene sets of ``wp7_p3_sweep`` (paired with
            ``wp7_p3_sweep_defaults2``), with ``trade_space.full.sky_offset_db=2.4``: about 3,200 runs, 1.4 h on 18 workers, into
            ``wp7_p3_sky_plus2p4db``.
``sky_offset_400``  the 17 borderline cells again at 400 scenes (``refine_borderline``) with the same offset, into ``wp7_p3_sky_plus2p4db_400``.

Added on 31 December 2026, the 1400 km power survey (INS-14 stays at 1 W; this is a survey):

``power_1400``      ``wp7_a1_1400km_{5,10,20}m_o1_min`` at 2, 5 and 10 W (``trade_space.full.power_w``), 100 scenes each on the stored scene sets of
            ``wp7_p3_sweep`` (paired with the 1 W rows of ``wp7_p3_sweep_defaults2``): 9 cells, 900 runs, into ``wp7_p3_power_1400km``.

Added on 30 December 2026, after ``ring_partner`` became a tracker default (the 5 m start loss of the 29 December defaults):

``sweep_defaults2``   the whole sweep again on the stored scene sets, into ``wp7_p3_sweep_defaults2``.
``route5_defaults2``, ``route10_defaults2``, ``route20_defaults2``   route two at 900 km again, into ``wp7_p3_c3_route_two_900km_<m>m_defaults2``.

``walls10``, ``route10``, ``walls20``, ``route20``   the C3 checks at 900 km with the 10 m and the 20 m antenna
            (``wp7_a1_900km_10m``, ``wp7_a1_900km_20m``): walls about 21 minutes and route two about 38 minutes each.

    python scripts/wp7_p3_run.py                    # sweep, walls and route, in that order
    python scripts/wp7_p3_run.py --stages s40,walls10,route10,walls20,route20
    python scripts/wp7_p3_run.py --stages walls     # one of them

Added on 27 December 2026, diagnostics of the larger scatter at 900 km (not pins of the chain as it flies):

``walls5_defaults``, ``walls10_defaults``, ``walls20_defaults``, ``route10_defaults``, ``route20_defaults``   the C3 checks again with the defaults of 29 December 2026,
   each into a new folder with the suffix ``_defaults`` (``route5_defaults`` is above)
``walls5_rule``, ``route5_rule``   the 5 m C3 check at 900 km again, with the start rule on (default), into
            ``wp7_p3_c3_*_900km_5m_rule``: removes the start confound from the 5 m row.
``walls10_truth``   the walls run at 10 m, 40 cases, noise-free, in which ``second`` screens the true O trace.
``route5_truth``, ``route10_truth``, ``route20_truth``, ``route500_truth``   route two, noise-free passes inverting the
            true O and X ranges (900 km at 5, 10 and 20 m; 500 km at 5 m), one noisy seed because the study needs one.
    python scripts/wp7_p3_run.py --workers 16       # fewer workers when the PC is busy

Added on 2 January 2027, to put every result of the whitepaper at one design point (the 10 m antenna, 1 W, the A1 sweep, the defaults frozen
at gate M4) and to add the drift check at 700 km:

``dp_walls500``, ``dp_walls700``, ``dp_walls900``, ``dp_route500``, ``dp_route700``, ``dp_route900``   the C3 checks of ``walls10`` and ``route10``
            (40 eq_evening_max cases, seeds 1 to 10) at 500, 700 and 900 km with the 10 m antenna (``wp7_a1_<km>km_10m``), into ``dp_c3_*_<km>km_10m``.
``dp_isis1``   the 7,790 ISIS-1 records through the chain with the 10 m antenna, clutter on, into ``dp_isis1_10m`` (the Ne file is taken from
            ``Dissertation/ISISValidation`` unless ``TSS_ISIS_NE`` is set).

Added later on 2 January 2027, the checks of the alignment plan that Andrew approved (items 2 to 5):

``dp_exit500``, ``dp_exit700``, ``dp_exit900``   both edges of the depletion (``wp5_route_two_walls_exit``, the mean of entry and exit), 40 cases,
            10 m antenna, into ``dp_c3_walls_exit_<km>km_10m``: one estimator across altitudes.
``dp_peak``   the F2 peak step (``wp6_peak``) on the 400-record ISIS-1 sample and the Chapman set, 10 m antenna at 700 km, clutter on, into ``dp_peak_10m``.
``dp_power``  the eight crossed 10 m cells at 500 and 700 km again at 0.25 and 0.5 W on the stored scene sets, into ``dp_power_10m`` (paired with the 1 W rows).
``dp_topside_iri2001``, ``dp_topside_iri2001c``   the same eight cells on scene sets drawn with the IRI-2001 and IRI-2001 corrected topside options, into
            ``dp_topside_<key>_10m``: does closure rest on one topside model.

``dp_closure``  the eight crossed 10 m cells of the design range again at 1 W on the stored scene sets, into ``dp_closure_10m`` (paired with the
            rows of ``wp7_p3_sweep_defaults2``: same scenes and seeds).
``fx_<stage>``   any ``dp_`` stage above with the tracker's ``cusp_end`` switch on (``docs/hmf2-misses.md``, section 7), into the folder of
            the stage with ``_fix`` added (``fx_dp_walls700`` into ``dp_c3_walls_700km_10m_fix``).  The default stays off: the folders without
            ``_fix`` are the frozen tracker.  The switch is set by ``--set tiers.l3=...`` (``trade_space.full.tracker`` for the sweeps), so it is
            written to the manifest of the run.

FAILURES.  ``--retries N`` runs a stage that stopped again, up to N more times, each time from what it kept (same worker count, so the
checkpoint is still read).  ``--keep-going`` goes on to the next stage when a stage is still failing after its retries; the queue then ends
with exit code 1 and lists the stages that failed.  Without it a failed stage stops the queue, as before.

RESUMING.  Run the same command again.  A stage that finished (its folder holds ``DONE``) is skipped.  A stage that stopped
(reboot, closed session, error) carries on from what it kept: the sweep from ``cells_done``, the walls study from
``checkpoint.jsonl``, route two from ``checkpoint.pkl``.  A checkpoint is read only by the commit and settings that wrote it,
so do not edit the tree between a stop and the resume.  Each folder holds ``RUN_STATE.md`` with the command, the start time and
this note.

KEEP-AWAKE.  The process asks Windows not to sleep while it runs (``SetThreadExecutionState``, system required).  It sets nothing
permanent: the request ends with the process.  The display may still turn off.

The runs start from a clean committed tree (``--strict``), and write under ``results/``, which git ignores.  Pin a finished run by
copying its folder to ``data/reference/`` in a commit of its own.
"""

from __future__ import annotations

import argparse
import ctypes
import json
import os
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / "results"
ES_CONTINUOUS, ES_SYSTEM_REQUIRED = 0x80000000, 0x00000001
CONFIGURATION_900 = "wp7_a1_900km_5m"
ROUTE_SEEDS = list(range(1, 11))
SCENE_DIR = "data/reference/wp7_p3_sweep/scene_sets"
SKY_OFFSET_DB = 2.4
START_FINDER = {"ring_zero": True, "start_agree": True}


def cells_40m() -> list[str]:
    """The 16 crossed 40 m cells of the sweep."""
    return [f"wp7_a1_{h}km_40m_{c}_{sol}" for h in (500, 700, 900, 1400) for c in ("o1", "o2") for sol in ("min", "max")]


POWER_1400_W = (2.0, 5.0, 10.0)


def cells_power_1400() -> list[str]:
    """The crossed cells of the 1400 km power survey: 5, 10 and 20 m, O1, solar minimum, at 1 W (they are run at POWER_1400_W)."""
    return [f"wp7_a1_1400km_{m}m_o1_min" for m in (5, 10, 20)]


def cells_sky() -> list[str]:
    """The 32 crossed cells at 700 and 900 km (four antennas, O1 and O2, solar minimum and maximum)."""
    return [f"wp7_a1_{h}km_{m}m_{c}_{sol}" for h in (700, 900) for m in (5, 10, 20, 40) for c in ("o1", "o2") for sol in ("min", "max")]


def cells_borderline(pin: str = "data/reference/wp7_p3_sweep_defaults2") -> list[str]:
    """The crossed cells at 500 to 900 km that the refinement run draws more scenes for (30 Dec 2026): those that close at threshold with a Wilson
    95 per cent lower bound below 0.95 on SCI-05 or SCI-07 (12 in ``wp7_p3_sweep_defaults2``), and those that do not close with either share at
    threshold at 0.92 or more (5)."""
    import csv

    with open(ROOT / pin / "trade_space_cells.csv", newline="", encoding="utf-8") as fh:
        rows = [r for r in csv.DictReader(fh) if r["slice"] == "False" and int(r["altitude_km"]) <= 900]

    def lower(text: str) -> float:
        return float(text.strip("[] ").split(",")[0])

    out = []
    for r in rows:
        if r["label"].startswith("closes"):
            keep = min(lower(r["sci05_ci_threshold"]), lower(r["sci07_ci_threshold"])) < 0.95
        else:
            keep = max(float(r["sci05_share_threshold"]), float(r["sci07_share_threshold"])) >= 0.92
        if keep:
            out.append(r["cell"])
    return out


def cells_design_point() -> list[str]:
    """The eight crossed 10 m cells of the design range (500 and 700 km; O1 and O2; solar minimum and maximum)."""
    return [f"wp7_a1_{h}km_10m_{c}_{sol}" for h in (500, 700) for c in ("o1", "o2") for sol in ("min", "max")]


def c3_command(kind: str, workers: int, configuration: str, tag: str, folder: str | None = None) -> tuple[str, list[str]]:
    """The folder name and arguments of the walls or the route-two check of ``configuration``.  ``folder`` names the output folder
    when it is not the 900 km one of ``tag``."""
    if kind == "walls":
        out = folder or f"wp7_p3_c3_walls_900km{tag}"
        return out, ["study", "wp5_route_two_walls", "--out", f"results/{out}", "--strict",
                     "--set", f'wp5_route_two_walls.configuration="{configuration}"',
                     "--set", 'wp5_route_two_walls.profiles=["eq_evening_max"]',
                     "--set", "wp5_route_two_walls.seeds=40", "--set", "wp5_route_two_walls.headline_seeds=40",
                     "--set", f"wp5_route_two_walls.processes={workers}",
                     "--set", f'wp5_route_two_walls.checkpoint="results/{out}/checkpoint.jsonl"']
    out = folder or f"wp7_p3_c3_route_two_900km{tag}"
    return out, ["study", "wp5_route_two", "--out", f"results/{out}", "--strict",
                 "--set", f'wp5_route_two.configuration="{configuration}"',
                 "--set", f"wp5_route_two.seeds={json.dumps(ROUTE_SEEDS)}",
                 "--set", f"wp5_route_two.workers={workers}",
                 "--set", f'wp5_route_two.checkpoint="results/{out}/checkpoint.pkl"']


DP_ALTITUDES_KM = (500, 700, 900)
#: The ISIS-1 retrieval at the design antenna: the configuration supplies the 10 m antenna, the records their own altitudes.
DP_ISIS1_CONFIGURATION = "wp7_a1_700km_10m"
DP_POWER_W = (0.25, 0.5)


def dp_command(stage: str, workers: int) -> tuple[str, list[str]] | None:
    """The design-point stages (2 January 2027): every C3 check and the ISIS-1 retrieval at the 10 m antenna, on the current defaults.

    ``dp_walls<km>`` and ``dp_route<km>`` are the 900 km checks of ``walls10`` and ``route10`` (40 eq_evening_max cases; seeds 1 to 10)
    at 500, 700 and 900 km, each into ``dp_c3_*_<km>km_10m``.  ``dp_isis1`` is the ISIS-1 retrieval of 7,790 records, clutter on, at 10 m,
    into ``dp_isis1_10m``.  ``None`` if ``stage`` is not one of them."""
    for kind, prefix in (("walls", "dp_walls"), ("route", "dp_route")):
        for km in DP_ALTITUDES_KM:
            if stage == f"{prefix}{km}":
                name = "walls" if kind == "walls" else "route_two"
                return c3_command(kind, workers, f"wp7_a1_{km}km_10m", "", folder=f"dp_c3_{name}_{km}km_10m")
    if stage == "dp_isis1":
        out = "dp_isis1_10m"
        return out, ["study", "isis1_retrieval", "--out", f"results/{out}", "--strict",
                     "--set", f'isis1_retrieval.configuration="{DP_ISIS1_CONFIGURATION}"',
                     "--set", 'isis1_retrieval.clutter=["on"]',
                     "--set", f"isis1_retrieval.workers={workers}",
                     "--set", f'isis1_retrieval.checkpoint="results/{out}/checkpoint.jsonl"']
    for km in DP_ALTITUDES_KM:
        if stage == f"dp_exit{km}":     # both edges of the depletion, the mean of entry and exit (the estimator of the 500 km pin)
            out = f"dp_c3_walls_exit_{km}km_10m"
            return out, ["study", "wp5_route_two_walls_exit", "--out", f"results/{out}", "--strict",
                         "--set", f'wp5_route_two_walls_exit.configuration="wp7_a1_{km}km_10m"',
                         "--set", 'wp5_route_two_walls_exit.profiles=["eq_evening_max"]',
                         "--set", "wp5_route_two_walls_exit.seeds=40", "--set", "wp5_route_two_walls_exit.headline_seeds=40",
                         "--set", f"wp5_route_two_walls_exit.processes={workers}",
                         "--set", f'wp5_route_two_walls_exit.checkpoint="results/{out}/checkpoint.jsonl"']
    if stage == "dp_peak":              # the F2 peak step on the 400 ISIS-1 records and the Chapman set, 10 m, clutter on
        out = "dp_peak_10m"
        return out, ["study", "wp6_peak", "--out", f"results/{out}", "--strict",
                     "--set", f'wp6_campaign.configuration="{DP_ISIS1_CONFIGURATION}"',
                     "--set", 'wp6_campaign.clutter=["on"]', "--set", f"wp6_campaign.workers={workers}"]
    tss_cells = json.dumps(cells_design_point())
    if stage == "dp_closure":           # the design-range closure again at 1 W, the same scene sets and seeds as defaults2
        out = "dp_closure_10m"
        return out, ["study", "trade_space", "--out", f"results/{out}", "--strict",
                     "--set", 'trade_space.mode="full"', "--set", f"trade_space.full.workers={workers}",
                     "--set", f"trade_space.full.only={tss_cells}",
                     "--set", f'trade_space.full.scene_dir="{SCENE_DIR}"']
    if stage == "dp_power":             # 0.25 and 0.5 W on the eight cells, paired with the 1 W rows of defaults2 (same scenes and seeds)
        out = "dp_power_10m"
        return out, ["study", "trade_space", "--out", f"results/{out}", "--strict",
                     "--set", 'trade_space.mode="full"', "--set", f"trade_space.full.workers={workers}",
                     "--set", f"trade_space.full.only={tss_cells}",
                     "--set", f"trade_space.full.power_w={json.dumps(list(DP_POWER_W))}",
                     "--set", f'trade_space.full.scene_dir="{SCENE_DIR}"']
    for key, topside in (("iri2001", "IRI-2001"), ("iri2001c", "IRI-2001 corrected")):
        if stage == f"dp_topside_{key}":  # new scene sets drawn on another topside (PHaRLAP IRI-2020 option); same seed and allocation
            out = f"dp_topside_{key}_10m"
            return out, ["study", "trade_space", "--out", f"results/{out}", "--strict",
                         "--set", 'trade_space.mode="full"', "--set", f"trade_space.full.workers={workers}",
                         "--set", f"trade_space.full.only={tss_cells}",
                         "--set", f'trade_space.full.topside="{topside}"']
    return None


def walls_truth_command(workers: int, configuration: str, tag: str) -> tuple[str, list[str]]:
    """The noise-free walls run in which ``second`` screens the TRUE O trace (a diagnostic, not a pin of the chain)."""
    out = f"wp7_p3_diag_walls_900km{tag}_truth"
    return out, ["study", "wp5_route_two_walls", "--out", f"results/{out}", "--strict",
                 "--set", f'wp5_route_two_walls.configuration="{configuration}"',
                 "--set", 'wp5_route_two_walls.profiles=["eq_evening_max"]',
                 "--set", "wp5_route_two_walls.seeds=40", "--set", "wp5_route_two_walls.headline_seeds=40",
                 "--set", "wp5_route_two_walls.noise=false", "--set", 'wp5_route_two_walls.reading="truth"',
                 "--set", f"wp5_route_two_walls.processes={workers}",
                 "--set", f'wp5_route_two_walls.checkpoint="results/{out}/checkpoint.jsonl"']


def route_truth_command(workers: int, configuration: str, tag: str) -> tuple[str, list[str]]:
    """Route two with the noise-free passes inverting the TRUE O and X ranges (one noisy seed: the study needs one)."""
    out = f"wp7_p3_diag_route_two_{tag}_truth"
    return out, ["study", "wp5_route_two", "--out", f"results/{out}", "--strict",
                 "--set", f'wp5_route_two.configuration="{configuration}"',
                 "--set", "wp5_route_two.seeds=[1]", "--set", "wp5_route_two.truth_trace=true",
                 "--set", f"wp5_route_two.workers={workers}",
                 "--set", f'wp5_route_two.checkpoint="results/{out}/checkpoint.pkl"']


FIX_PREFIX = "fx_"
FIX_SUFFIX = "_fix"
FIX_TRACKER = {"cusp_end": True}
FIX_TIER = {"name": "baseline", "tracker": FIX_TRACKER}


def fixed_command(stage: str, workers: int) -> tuple[str, list[str]]:
    """The folder name and arguments of a ``dp_`` stage with the tracker's ``cusp_end`` switch on, into the folder of the stage with ``_fix`` added."""
    base = dp_command(stage, workers)
    if base is None:
        raise SystemExit(f"{FIX_PREFIX}{stage}: only the dp_ stages have a fixed-tracker form")
    out, cmd = base
    new = out + FIX_SUFFIX
    cmd = [a.replace(f"results/{out}", f"results/{new}") for a in cmd]
    if cmd[1] == "trade_space":
        cmd += ["--set", f"trade_space.full.tracker={json.dumps(FIX_TRACKER)}"]
    else:
        cmd += ["--set", f"tiers.l3={json.dumps(FIX_TIER)}"]
    return new, cmd


def stage_command(stage: str, workers: int) -> tuple[str, list[str]]:
    """The folder name and the ``tss`` arguments of a stage."""
    if stage.startswith(FIX_PREFIX):
        return fixed_command(stage[len(FIX_PREFIX):], workers)
    dp = dp_command(stage, workers)
    if dp is not None:
        return dp
    if stage == "sweep":
        out = "wp7_p3_sweep"
        return out, ["study", "trade_space", "--out", f"results/{out}", "--strict",
                     "--set", 'trade_space.mode="full"', "--set", f"trade_space.full.workers={workers}"]
    if stage == "s40":
        out = "wp7_p3_sweep_40m_startrule"
        return out, ["study", "trade_space", "--out", f"results/{out}", "--strict",
                     "--set", 'trade_space.mode="full"', "--set", f"trade_space.full.workers={workers}",
                     "--set", f"trade_space.full.only={json.dumps(cells_40m())}",
                     "--set", f'trade_space.full.scene_dir="{SCENE_DIR}"']
    if stage == "s40_start":
        out = "wp7_p3_sweep_40m_startfinder"
        return out, ["study", "trade_space", "--out", f"results/{out}", "--strict",
                     "--set", 'trade_space.mode="full"', "--set", f"trade_space.full.workers={workers}",
                     "--set", f"trade_space.full.only={json.dumps(cells_40m())}",
                     "--set", f'trade_space.full.scene_dir="{SCENE_DIR}"',
                     "--set", f"trade_space.full.tracker={json.dumps(START_FINDER)}"]
    if stage == "sweep_defaults":      # the whole sweep again on the defaults of 29 Dec 2026, on the stored scene sets and seeds of wp7_p3_sweep
        out = "wp7_p3_sweep_defaults"
        return out, ["study", "trade_space", "--out", f"results/{out}", "--strict",
                     "--set", 'trade_space.mode="full"', "--set", f"trade_space.full.workers={workers}",
                     "--set", f'trade_space.full.scene_dir="{SCENE_DIR}"']
    if stage == "sweep_defaults2":     # the whole sweep again with ring_partner (30 Dec 2026), on the same scene sets and seeds
        out = "wp7_p3_sweep_defaults2"
        return out, ["study", "trade_space", "--out", f"results/{out}", "--strict",
                     "--set", 'trade_space.mode="full"', "--set", f"trade_space.full.workers={workers}",
                     "--set", f'trade_space.full.scene_dir="{SCENE_DIR}"']
    for m in (5, 10, 20):
        if stage == f"route{m}_defaults2":
            return c3_command("route", workers, f"wp7_a1_900km_{m}m", f"_{m}m_defaults2")
    if stage == "refine_borderline":   # 30 Dec 2026: the borderline cells again on 400 scenes each, the 100 stored scenes among them (same seed and draw)
        out = "wp7_p3_refine_borderline"
        return out, ["study", "trade_space", "--out", f"results/{out}", "--strict",
                     "--set", 'trade_space.mode="full"', "--set", f"trade_space.full.workers={workers}",
                     "--set", f"trade_space.full.only={json.dumps(cells_borderline())}",
                     "--set", "trade_space.full.total=400", "--set", "trade_space.full.extend_total=100",
                     "--set", f'trade_space.full.extends_dir="{SCENE_DIR}"']
    if stage == "sky_offset":          # 31 Dec 2026: the 32 crossed cells at 700 and 900 km with 2.4 dB more sky, paired with defaults2 (same scenes and seeds)
        out = "wp7_p3_sky_plus2p4db"
        return out, ["study", "trade_space", "--out", f"results/{out}", "--strict",
                     "--set", 'trade_space.mode="full"', "--set", f"trade_space.full.workers={workers}",
                     "--set", f"trade_space.full.only={json.dumps(cells_sky())}",
                     "--set", f'trade_space.full.scene_dir="{SCENE_DIR}"',
                     "--set", f"trade_space.full.sky_offset_db={SKY_OFFSET_DB}"]
    if stage == "power_1400":          # 31 Dec 2026: 1400 km, O1 solar minimum, 5/10/20 m at 2, 5 and 10 W, paired with the 1 W rows of defaults2
        out = "wp7_p3_power_1400km"
        return out, ["study", "trade_space", "--out", f"results/{out}", "--strict",
                     "--set", 'trade_space.mode="full"', "--set", f"trade_space.full.workers={workers}",
                     "--set", f"trade_space.full.only={json.dumps(cells_power_1400())}",
                     "--set", f"trade_space.full.power_w={json.dumps(list(POWER_1400_W))}",
                     "--set", f'trade_space.full.scene_dir="{SCENE_DIR}"']
    if stage == "sky_offset_400":      # the 17 borderline cells at 400 scenes (as refine_borderline) with the same offset
        out = "wp7_p3_sky_plus2p4db_400"
        return out, ["study", "trade_space", "--out", f"results/{out}", "--strict",
                     "--set", 'trade_space.mode="full"', "--set", f"trade_space.full.workers={workers}",
                     "--set", f"trade_space.full.only={json.dumps(cells_borderline())}",
                     "--set", "trade_space.full.total=400", "--set", "trade_space.full.extend_total=100",
                     "--set", f'trade_space.full.extends_dir="{SCENE_DIR}"',
                     "--set", f"trade_space.full.sky_offset_db={SKY_OFFSET_DB}"]
    if stage == "s40_defaults":
        out = "wp7_p3_sweep_40m_startdefaults"
        return out, ["study", "trade_space", "--out", f"results/{out}", "--strict",
                     "--set", 'trade_space.mode="full"', "--set", f"trade_space.full.workers={workers}",
                     "--set", f"trade_space.full.only={json.dumps(cells_40m())}",
                     "--set", f'trade_space.full.scene_dir="{SCENE_DIR}"']
    if stage == "route5_defaults":
        return c3_command("route", workers, CONFIGURATION_900, "_5m_defaults")
    for kind in ("walls", "route"):      # the C3 checks again with the defaults of 29 Dec 2026 (the older pins ran with the start rule off or on and the floor True)
        for m in (5, 10, 20):
            if stage == f"{kind}{m}_defaults" and (kind, m) != ("route", 5):
                return c3_command(kind, workers, f"wp7_a1_900km_{m}m", f"_{m}m_defaults")
    if stage in ("walls", "route"):
        return c3_command(stage, workers, CONFIGURATION_900, "")
    if stage == "walls5_rule":      # the 5 m check again with the start rule on (the 5 m pins ran with it off)
        return c3_command("walls", workers, CONFIGURATION_900, "_5m_rule")
    if stage == "route5_rule":
        return c3_command("route", workers, CONFIGURATION_900, "_5m_rule")
    if stage == "walls10_truth":
        return walls_truth_command(workers, "wp7_a1_900km_10m", "_10m")
    for m in (5, 10, 20):
        if stage == f"route{m}_truth":
            return route_truth_command(workers, f"wp7_a1_900km_{m}m", f"900km_{m}m")
    if stage == "route500_truth":
        return route_truth_command(workers, "leo_500km_single", "500km_5m")
    for kind in ("walls", "route"):
        for m in (10, 20):
            if stage == f"{kind}{m}":
                return c3_command(kind, workers, f"wp7_a1_900km_{m}m", f"_{m}m")
    raise ValueError(f"unknown stage {stage!r}")


ISIS_NE_DEFAULT = ROOT.parent / "Dissertation" / "ISISValidation" / "isis1_ne.asc"


def stage_env() -> dict[str, str]:
    """The environment of a stage: this tree's source first, and the ISIS-1 Ne file where the archive is not in the data cache."""
    env = {**os.environ, "PYTHONPATH": str(ROOT / "src")}
    if "TSS_ISIS_NE" not in env and ISIS_NE_DEFAULT.is_file():
        env["TSS_ISIS_NE"] = str(ISIS_NE_DEFAULT)
    return env


def keep_awake(on: bool) -> None:
    """Ask Windows not to sleep while this process runs; a no-op elsewhere."""
    if sys.platform == "win32":
        ctypes.windll.kernel32.SetThreadExecutionState(ES_CONTINUOUS | (ES_SYSTEM_REQUIRED if on else 0))


def write_state(folder: Path, stage: str, cmd: list[str], status: str, started: str, extra: str = "") -> None:
    folder.mkdir(parents=True, exist_ok=True)
    resume = f"python scripts/wp7_p3_run.py --stages {stage}"
    (folder / "RUN_STATE.md").write_text(
        f"# {folder.name}\n\nStage `{stage}`, {status}.  Started {started}.{extra}\n\nCommand:\n\n```\n"
        f"tss {' '.join(cmd)}\n```\n\nResume after a reboot or a stopped session (same tree, same commit, clean):\n\n```\n"
        f"conda activate tss\ncd {ROOT}\n{resume}\n```\n\nA finished stage holds the file DONE and is skipped.  "
        "Finished work is kept in cells_done (sweep), checkpoint.jsonl (walls) or checkpoint.pkl (route two).\n",
        encoding="utf-8")


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[1] if __doc__ else None)
    ap.add_argument("--stages", default="sweep,walls,route", help="comma-separated, run in the order given")
    ap.add_argument("--workers", type=int, default=18)
    ap.add_argument("--retries", type=int, default=0, help="run a stage that stopped again, up to this many more times, from what it kept")
    ap.add_argument("--keep-going", action="store_true", help="go on to the next stage when a stage still fails after its retries")
    args = ap.parse_args(argv)
    failed: list[str] = []
    tss = [sys.executable, "-c", "import sys; from tss.cli import main; sys.exit(main())"]
    keep_awake(True)
    try:
        for stage in [s.strip() for s in args.stages.split(",") if s.strip()]:
            name, cmd = stage_command(stage, args.workers)
            folder = RESULTS / name
            if (folder / "DONE").exists():
                print(f"[{stage}] finished earlier ({folder}), skipped", flush=True)
                continue
            started = time.strftime("%Y-%m-%d %H:%M:%S")
            write_state(folder, stage, cmd, "running", started)
            print(f"[{stage}] {started}: tss {' '.join(cmd)}", flush=True)
            t0 = time.perf_counter()
            code = 1
            for attempt in range(args.retries + 1):
                if attempt:
                    print(f"[{stage}] attempt {attempt + 1} of {args.retries + 1}, from what the stage kept", flush=True)
                code = subprocess.call(tss + cmd, cwd=ROOT, env=stage_env())
                if code == 0:
                    break
                print(f"[{stage}] exit code {code} at {time.strftime('%Y-%m-%d %H:%M:%S')}", flush=True)
            wall = (time.perf_counter() - t0) / 3600
            end = time.strftime("%Y-%m-%d %H:%M:%S")
            if code != 0:
                write_state(folder, stage, cmd, f"stopped with exit code {code} at {end}", started)
                print(f"[{stage}] exit code {code} after {wall:.2f} h; run this command again to resume", flush=True)
                if not args.keep_going:
                    return code
                failed.append(stage)
                continue
            (folder / "DONE").write_text(f"{end}\n", encoding="utf-8")
            write_state(folder, stage, cmd, f"finished {end} ({wall:.2f} h)", started)
            print(f"[{stage}] done in {wall:.2f} h", flush=True)
    finally:
        keep_awake(False)
    if failed:
        print(f"stages that failed: {', '.join(failed)}; run the same command again to resume them", flush=True)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
