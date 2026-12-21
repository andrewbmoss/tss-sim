"""Layer: scripts
WP: WP5
Claims: C2
Status: implemented
Requirements: SCI-05, SCI-07

Pin the Chapman runs of the chosen tracker candidate, made again on the current simulator (A-L11, 21 December 2026).

``test_tracker_freeze.py`` checks that the tracker defaults reproduce the scored Chapman runs of the chosen candidate,
``relaxed060_low``, one run at a time.  Those rows are pinned in ``wp5_tracker_choice_full_relaxed060_low``, which was made before
the lamination field iteration moved the scores by 1e-6 to 1e-5 relative.  The full pin holds every ISIS-1 record as well and
takes about 4.1 h on 18 workers, and it is the cited record of the choice, so it stays as it is.  This script runs the same
candidate on the 60 Chapman runs (and the first ISIS-1 record, so the file has the same layout) and pins the rows in a new folder.

    python scripts/pin_tracker_choice_slice.py            # on a clean claude/ branch; commits and pushes the pin
"""

from __future__ import annotations

import argparse
import gzip
import importlib.util
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
NAME = "relaxed060_low"
FOLDER = REPO / "data" / "reference" / "wp5_rebaseline_tracker_choice_slice_relaxed060_low"


def git(*args: str) -> str:
    return subprocess.run(["git", *args], cwd=REPO, check=True, capture_output=True, text=True).stdout.strip()


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[1])
    ap.add_argument("--workers", type=int, default=max((os.cpu_count() or 2) - 2, 1))
    ap.add_argument("--work", type=Path, default=REPO / "results" / "tracker_slice")
    args = ap.parse_args()
    if not git("branch", "--show-current").startswith("claude/"):
        ap.error("run this on a claude/ branch, since the pin is committed")
    if git("status", "--porcelain"):
        ap.error("the tree is not clean; a strict run needs a committed tree")
    if FOLDER.exists():
        ap.error(f"{FOLDER.relative_to(REPO).as_posix()} exists; a pin is never replaced")

    sys.path.insert(0, str(REPO / "src"))
    spec = importlib.util.spec_from_file_location("score_tracker_candidates", REPO / "scripts" / "score_tracker_candidates.py")
    script = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(script)

    if args.work.exists():
        shutil.rmtree(args.work)
    env = {**os.environ, "PYTHONPATH": str(REPO / "src"), "OMP_NUM_THREADS": "1", "MKL_NUM_THREADS": "1",
           "OPENBLAS_NUM_THREADS": "1"}
    cmd = [sys.executable, str(REPO / "scripts" / "score_tracker_candidates.py"), "full", str(args.work),
           "--candidates", NAME, "--records", "0", "--workers", str(args.workers)]
    subprocess.run(cmd, cwd=REPO, env=env, check=True)
    rows = (args.work / "full" / f"{NAME}.jsonl").read_text(encoding="utf-8").splitlines()
    chapman = [r for r in rows if json.loads(r)["job"][1] == "chapman"]
    errors = [r for r in rows if json.loads(r)["row"].get("error")]
    if len(chapman) != 60 or errors:
        raise SystemExit(f"expected 60 Chapman rows and no errors, got {len(chapman)} and {len(errors)} errors")

    from tss.provenance import Manifest

    FOLDER.mkdir(parents=True)
    with gzip.open(FOLDER / f"{NAME}.jsonl.gz", "wt", encoding="utf-8") as fh:
        fh.write("\n".join(rows) + "\n")
    manifest = Manifest(
        study="score_tracker_candidates:slice",
        config={NAME: {"candidate": script.CANDIDATES[NAME]}},
        seeds={"chapman": "the seeds of the pinned M2 folders", "isis1_noise": "record index + 1"},
        outputs=[f"{NAME}.jsonl.gz"],
        notes=f"scripts/pin_tracker_choice_slice.py: scripts/score_tracker_candidates.py full, candidate {NAME}, "
              f"{args.workers} workers, records 0 only; strict: the tree was clean when the run began.",
    )
    manifest.add_input(REPO / "data" / "reference" / "wp5_tracker_choice_full_relaxed060_low" / "manifest.json", "the full pin it replaces for the test")
    manifest.write(FOLDER)
    (FOLDER / "note.md").write_text(
        "# Tracker choice: the Chapman runs of `relaxed060_low` on the simulator after A-L11 (21 December 2026)\n\n"
        "The 60 Chapman jobs (30 profile-seed pairs, clutter on and off) and ISIS-1 record 0, with the same candidate and the "
        "same job names as `wp5_tracker_choice_full_relaxed060_low`, which stays the cited record of the choice.  Made by "
        "`scripts/pin_tracker_choice_slice.py` for `test_tracker_freeze.py`.  The scores differ from the full pin by 1e-6 to "
        "1e-5 relative, the effect of iterating the lamina field to a fixed point (A-L11).\n", encoding="utf-8")
    rel = FOLDER.relative_to(REPO).as_posix()
    git("add", "--", rel)
    git("commit", "-q", "-m", f"data: pin {FOLDER.name}",
        "-m", "scripts/pin_tracker_choice_slice.py, strict.  The Chapman rows of the chosen tracker candidate after A-L11, "
              "for test_tracker_freeze.\n\nRefs: WP5, C2, SCI-05, SCI-07\nCo-Authored-By: Claude Sonnet 5.5 <noreply@anthropic.com>")
    pushed = subprocess.run(["git", "push", "-u", "origin", "HEAD"], cwd=REPO, capture_output=True, text=True, timeout=300)
    print("pinned" + ("" if pushed.returncode == 0 else f"; the push failed: {pushed.stderr.strip()[-300:]}"))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
