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
``walls10``, ``route10``, ``walls20``, ``route20``   the C3 checks at 900 km with the 10 m and the 20 m antenna
            (``wp7_a1_900km_10m``, ``wp7_a1_900km_20m``): walls about 21 minutes and route two about 38 minutes each.

    python scripts/wp7_p3_run.py                    # sweep, walls and route, in that order
    python scripts/wp7_p3_run.py --stages s40,walls10,route10,walls20,route20
    python scripts/wp7_p3_run.py --stages walls     # one of them
    python scripts/wp7_p3_run.py --workers 16       # fewer workers when the PC is busy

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
START_FINDER = {"ring_zero": True, "start_agree": True}


def cells_40m() -> list[str]:
    """The 16 crossed 40 m cells of the sweep."""
    return [f"wp7_a1_{h}km_40m_{c}_{sol}" for h in (500, 700, 900, 1400) for c in ("o1", "o2") for sol in ("min", "max")]


def c3_command(kind: str, workers: int, configuration: str, tag: str) -> tuple[str, list[str]]:
    """The folder name and arguments of the walls or the route-two check of ``configuration``."""
    if kind == "walls":
        out = f"wp7_p3_c3_walls_900km{tag}"
        return out, ["study", "wp5_route_two_walls", "--out", f"results/{out}", "--strict",
                     "--set", f'wp5_route_two_walls.configuration="{configuration}"',
                     "--set", 'wp5_route_two_walls.profiles=["eq_evening_max"]',
                     "--set", "wp5_route_two_walls.seeds=40", "--set", "wp5_route_two_walls.headline_seeds=40",
                     "--set", f"wp5_route_two_walls.processes={workers}",
                     "--set", f'wp5_route_two_walls.checkpoint="results/{out}/checkpoint.jsonl"']
    out = f"wp7_p3_c3_route_two_900km{tag}"
    return out, ["study", "wp5_route_two", "--out", f"results/{out}", "--strict",
                 "--set", f'wp5_route_two.configuration="{configuration}"',
                 "--set", f"wp5_route_two.seeds={json.dumps(ROUTE_SEEDS)}",
                 "--set", f"wp5_route_two.workers={workers}",
                 "--set", f'wp5_route_two.checkpoint="results/{out}/checkpoint.pkl"']


def stage_command(stage: str, workers: int) -> tuple[str, list[str]]:
    """The folder name and the ``tss`` arguments of a stage."""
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
    if stage in ("walls", "route"):
        return c3_command(stage, workers, CONFIGURATION_900, "")
    for kind in ("walls", "route"):
        for m in (10, 20):
            if stage == f"{kind}{m}":
                return c3_command(kind, workers, f"wp7_a1_900km_{m}m", f"_{m}m")
    raise ValueError(f"unknown stage {stage!r}")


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
    args = ap.parse_args(argv)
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
            code = subprocess.call(tss + cmd, cwd=ROOT, env={**os.environ, "PYTHONPATH": str(ROOT / "src")})
            wall = (time.perf_counter() - t0) / 3600
            end = time.strftime("%Y-%m-%d %H:%M:%S")
            if code != 0:
                write_state(folder, stage, cmd, f"stopped with exit code {code} at {end}", started)
                print(f"[{stage}] exit code {code} after {wall:.2f} h; run this command again to resume", flush=True)
                return code
            (folder / "DONE").write_text(f"{end}\n", encoding="utf-8")
            write_state(folder, stage, cmd, f"finished {end} ({wall:.2f} h)", started)
            print(f"[{stage}] done in {wall:.2f} h", flush=True)
    finally:
        keep_awake(False)
    return 0


if __name__ == "__main__":
    sys.exit(main())
