"""Layer: scripts
WP: WP5
Claims: C2, C3
Status: implemented
Requirements: SCI-05, SCI-07, SCI-18, SCI-23, INS-09

Run and pin the WP5 re-baseline, unattended (Dissertation ``Plans/WP5_rebaseline_plan.md``, steps 7 and 8).

Each step is a ``tss study`` run with ``--strict``.  When it succeeds its output is copied to a new folder
``data/reference/wp5_rebaseline_<step>``, the calibration and bias tables are installed where the step says so, and
the result is committed, which leaves the tree clean for the next strict run.  The branch is pushed after each pin.

The run can be stopped and started again: a step whose folder is committed is skipped, and the ISIS-1 retrieval
resumes from its checkpoint.  A step that fails is tried once more.  If it fails again, the steps that need it are
skipped and the rest go on.  Progress is in ``results/rebaseline/status.log``.

    python scripts/pin_rebaseline.py                 # the whole block, on a clean claude/ branch
    python scripts/pin_rebaseline.py --rehearse      # every step, much reduced; pins, installs and commits nothing
    python scripts/pin_rebaseline.py --only p6a,walls
"""

from __future__ import annotations

import argparse
import datetime as dt
import os
import shutil
import subprocess
import sys
import time
from dataclasses import dataclass, field
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
REF = REPO / "data" / "reference"
PREFIX = "wp5_rebaseline_"


def ref(step: str) -> str:
    return f"data/reference/{PREFIX}{step}"


@dataclass(frozen=True)
class Step:
    name: str
    study: str
    limit_h: float                       # the step is stopped after this long
    sets: tuple[str, ...] = ()
    needs: tuple[str, ...] = ()
    install: str | None = None           # a file of the output copied to config/uncertainty/
    small: tuple[str, ...] = field(default=())   # added by --rehearse


M2 = f"wp6_campaign.m2_reference={PREFIX}m2"
FEW = ("wp6_campaign.isis_sample=4", "wp6_campaign.seeds=[1]")
ONE_CASE = ("seeds=1", "headline_seeds=1", "shift_cases=0")

STEPS: tuple[Step, ...] = (
    Step("m2_chapman_on", "wp4_campaign", 1, ("wp4_campaign.clutter=on",), small=("wp4_campaign.seeds=[1]",)),
    Step("m2_chapman_off", "wp4_campaign", 1, ("wp4_campaign.clutter=off",), small=("wp4_campaign.seeds=[1]",)),
    Step("campaign", "wp6_campaign", 2, (M2,), small=FEW),
    Step("sigma_calibration", "wp6_sigma_calibration", 0.5, (f"wp6_sigma_calibration.input={ref('campaign')}",),
         ("campaign",), "range_sigma.yaml"),
    Step("bias", "wp6_bias", 1, (f"wp6_bias.baseline={ref('campaign')}",), ("campaign", "sigma_calibration"),
         "bias.yaml"),
    Step("coverage", "wp6_coverage", 2, (M2,), ("sigma_calibration", "bias"), small=FEW),
    Step("coverage_terms_off", "wp6_coverage", 2,
         (M2, "wp6_coverage.uncertainty.first_lamina=false", "wp6_coverage.uncertainty.field_model=false"),
         ("sigma_calibration", "bias"), small=FEW),
    Step("mc", "wp6_mc", 2, (), ("sigma_calibration",), small=("wp6_mc.draws=3",)),
    Step("f0", "wp6_f0", 2, (f"wp6_f0.input={ref('campaign')}",), ("campaign", "sigma_calibration", "bias"),
         small=("wp6_f0.pairs_per_offset=2",)),
    Step("peak_chapman", "wp6_peak", 1, ("wp6_campaign.isis_sample=0",), ("sigma_calibration", "bias"),
         small=("wp6_campaign.seeds=[1]",)),
    Step("peak_isis1", "wp6_peak", 2, (), ("sigma_calibration", "bias"), small=FEW),
    Step("first_lamina", "wp6_first_lamina", 1,
         tuple(f"wp6_first_lamina.pinned.{k}={PREFIX}{k}" for k in ("campaign", "peak_chapman", "peak_isis1")),
         ("campaign", "peak_chapman", "peak_isis1")),
    Step("first_lamina_budget", "wp6_first_lamina_budget", 0.5,
         (f"wp6_first_lamina_budget.coverage={PREFIX}coverage_terms_off",), ("coverage_terms_off",)),
    Step("field_model_budget", "wp6_field_model_budget", 0.5,
         (f"wp6_field_model_budget.coverage={PREFIX}coverage_terms_off",), ("coverage_terms_off",)),
    Step("m2_isis1", "isis1_retrieval", 12,
         ("isis1_retrieval.checkpoint={work}/m2_isis1_rows.jsonl", "isis1_retrieval.workers=18"),
         small=("isis1_retrieval.sample=4",)),
    Step("ins09", "wp5_ins09", 1, (), ("sigma_calibration", "bias"),
         small=("wp5_ins09.seeds=[1]", "wp5_ins09.tilts_deg=[0.0]")),
    Step("depletion_trace", "wp6_depletion", 2, (), ("sigma_calibration", "bias"),
         small=("wp6_depletion.dev_per_profile=1", "wp6_depletion.test_per_profile=1")),
    Step("depletion_reader", "wp6_depletion", 2,
         ("wp6_depletion.reader=second", "wp6_depletion.test_seed=404", "wp6_depletion.test_per_profile=40",
          "wp6_depletion.dev_per_profile=0"), ("sigma_calibration", "bias"),
         small=("wp6_depletion.test_per_profile=1",)),
    Step("route_two", "wp5_route_two", 5, (), ("sigma_calibration", "bias"),
         small=("wp5_route_two.seeds=[1]", 'wp5_route_two.profiles=["smoke"]', "wp5_route_two.dts_s=[60.0]")),
    Step("walls", "wp5_route_two_walls", 9, (), ("sigma_calibration", "bias"),
         small=tuple(f"wp5_route_two_walls.{k}" for k in ONE_CASE)),
    Step("field_inversion", "field_inversion", 1, (), ("sigma_calibration", "bias"),
         small=("field_inversion.seeds=[1]",)),
    Step("scaled_f2", "wp6_scaled_f2", 1, (), ("sigma_calibration", "bias"), small=("wp6_scaled_f2.max_passes=3",)),
    Step("tilt_orbit", "wp5_tilt_orbit", 4, ("wp5_tilt_orbit.processes=18",), small=("wp5_tilt_orbit.seeds=1",)),
    Step("sheet", "wp5_sheet", 8, ("wp5_sheet.processes=9",), small=("wp5_sheet.seeds=1", "wp5_sheet.halo_draws=1")),
    # The sheet again after the shared constants (20 December 2026): the mean Earth radius of tss.constants in sheet_echo and the
    # platform's orbit for the meridian share.  A new folder, because a pin is never replaced.
    Step("sheet_constants", "wp5_sheet", 8, ("wp5_sheet.processes=9",),
         small=("wp5_sheet.seeds=1", "wp5_sheet.halo_draws=1")),
    # The references that tests reproduce one run of, made again after the lamination field iteration (A-L11) and the keyed fading
    # stream (A-H01).  Each is the same study as the older pin it replaces for its test, on the current simulator, in a new folder.
    # The campaigns are 860 runs each (about 15 min on 18 workers); the other two are minutes.
    Step("lam_legacy_campaign", "wp6_campaign", 2,
         ('tiers.l3={"name":"baseline","tracker":{"preset":"legacy"}}',), small=FEW),
    Step("lam_both_campaign", "wp6_campaign", 2,
         ('tiers.l3={"name":"baseline","tracker":{"preset":"pre_freeze","uh_start":false}}',), small=FEW),
    Step("lam_start_fix_campaign", "wp6_campaign", 2,
         ('tiers.l3={"name":"baseline","tracker":{"preset":"pre_freeze"}}',), small=FEW),
    Step("lam_phase0_baseline", "wp4_campaign", 1,
         ('tiers.l3={"name":"baseline","detector":"fixed","dispersion":"none","extractor":"legacy"}', "clutter.enabled=false"),
         small=('wp4_campaign.profiles=["smoke"]', "wp4_campaign.seeds=[1]")),
    Step("lam_route_one_halo_slice", "wp5_route_one", 1,
         ('wp5_route_one.blocks=["monte_carlo"]', 'wp5_route_one.mc_scenes=["A_free_5MHz_500km_x0_v25"]',
          "wp5_route_one.seeds=1", 'wp5_route_one.levels=[10.0,"link"]', "wp5_route_one.processes=4"),
         small=("wp5_route_one.tau_c_s=[0.5]",)),
    Step("walls_exit", "wp5_route_two_walls_exit", 16, (), ("sigma_calibration", "bias"),
         small=tuple(f"wp5_route_two_walls_exit.{k}" for k in ONE_CASE)),
)


def say(work: Path, text: str) -> None:
    line = f"{dt.datetime.now():%Y-%m-%d %H:%M:%S}  {text}"
    print(line, flush=True)
    with (work / "status.log").open("a", encoding="utf-8") as fh:
        fh.write(line + "\n")


def git(*args: str, check: bool = True) -> str:
    done = subprocess.run(["git", *args], cwd=REPO, check=check, capture_output=True, text=True)
    return done.stdout.strip()


def environment() -> dict[str, str]:
    env = dict(os.environ)
    env.update({"PYTHONPATH": str(REPO / "src"), "PYTHONDONTWRITEBYTECODE": "1", "OMP_NUM_THREADS": "1",
                "MKL_NUM_THREADS": "1", "OPENBLAS_NUM_THREADS": "1"})
    env.setdefault("TSS_DATA_CACHE", str(REPO / "data" / "external"))
    env.setdefault("TSS_ISIS_NE", str(REPO.parent / "Dissertation" / "ISISValidation" / "isis1_ne.asc"))
    return env


def run_study(step: Step, work: Path, rehearse: bool) -> str | None:
    """Run one step's study into ``work/<name>``.  Returns None, or what went wrong."""
    out = work / step.name
    if out.exists():
        shutil.rmtree(out)
    sets = [s.replace("{work}", work.as_posix()) for s in step.sets]
    if rehearse:
        # nothing is pinned in a rehearsal, so the steps read their own default inputs
        sets = [s for s in sets if PREFIX not in s and "checkpoint" not in s] + list(step.small)
    cmd = [sys.executable, "-m", "tss.cli", "study", step.study, "--out", str(out)]
    if not rehearse:
        cmd.append("--strict")
    for s in sets:
        cmd += ["--set", s]
    with (work / "logs" / f"{step.name}.log").open("a", encoding="utf-8") as log:
        log.write(" ".join(cmd) + "\n")
        log.flush()
        proc = subprocess.Popen(cmd, cwd=REPO, env=environment(), stdout=log, stderr=subprocess.STDOUT)
        try:
            code = proc.wait(timeout=step.limit_h * 3600)
        except subprocess.TimeoutExpired:
            if os.name == "nt":      # the study's workers too
                subprocess.run(["taskkill", "/T", "/F", "/PID", str(proc.pid)], capture_output=True)
            else:
                proc.kill()
            proc.wait()
            return f"stopped at its limit of {step.limit_h:g} h"
    if code != 0:
        return f"exit code {code}"
    if not (out / "manifest.json").exists():
        return "no manifest.json in the output"
    return None


def pin(step: Step, work: Path) -> None:
    folder = REF / f"{PREFIX}{step.name}"
    if git("ls-files", "--", folder.relative_to(REPO).as_posix()):
        # A pin is never replaced from here (CLAUDE.md rule 3).  `pinned` skips a
        # step whose manifest is committed, so this stops a folder that holds
        # other committed files, or a manifest that was removed from the index.
        raise RuntimeError(f"{folder.relative_to(REPO).as_posix()} holds committed files; refusing to replace a pin")
    if folder.exists():
        shutil.rmtree(folder)
    # Resume state (cache, parts, progress) is not part of a pin.
    skip = shutil.ignore_patterns("*.log", "*.jsonl", "__pycache__", "cache", "parts", "progress.json")
    shutil.copytree(work / step.name, folder, ignore=skip)
    paths = [folder.relative_to(REPO).as_posix()]
    if step.install:
        target = REPO / "config" / "uncertainty" / step.install
        shutil.copyfile(folder / step.install, target)
        paths.append(target.relative_to(REPO).as_posix())
    git("add", "--", *paths)
    body = f"tss study {step.study}, --strict, as step {step.name} of scripts/pin_rebaseline.py."
    if step.install:
        body += f"  Installs config/uncertainty/{step.install}."
    body += ("\n\nThe TV is not edited here; what it cites from this study is listed for step 9 of the plan.\n\n"
             "Refs: WP5, C2, C3\nCo-Authored-By: Claude Sonnet 5.5 <noreply@anthropic.com>")
    if os.environ.get("TSS_PIN_SESSION"):                    # a trailer for the session that ran it, when the caller names one
        body += f"\nClaude-Session: {os.environ['TSS_PIN_SESSION']}"
    git("commit", "-q", "-m", f"data: pin {PREFIX}{step.name}", "-m", body)
    pushed = subprocess.run(["git", "push", "-u", "origin", "HEAD"], cwd=REPO, capture_output=True, text=True,
                            timeout=300)
    if pushed.returncode != 0:
        say(work, f"  {step.name}: pinned locally, the push failed: {pushed.stderr.strip()[-300:]}")


def pinned(step: Step) -> bool:
    return bool(git("ls-files", "--", f"{ref(step.name)}/manifest.json"))


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[1])
    ap.add_argument("--rehearse", action="store_true")
    ap.add_argument("--only", default="", help="comma-separated step names")
    args = ap.parse_args()
    only = {s for s in args.only.split(",") if s}
    unknown = only - {s.name for s in STEPS}
    if unknown:
        ap.error(f"unknown steps {sorted(unknown)}")
    work = REPO / "results" / ("rebaseline_rehearsal" if args.rehearse else "rebaseline")
    (work / "logs").mkdir(parents=True, exist_ok=True)
    if not args.rehearse:
        branch = git("branch", "--show-current")
        if not branch.startswith("claude/"):
            ap.error(f"on branch {branch!r}; the pins are committed, so run this on a claude/ branch")
        if git("status", "--porcelain"):
            ap.error("the tree is not clean; strict runs need a committed tree")
    say(work, f"start{' (rehearsal)' if args.rehearse else ''} at {git('rev-parse', '--short', 'HEAD')}")
    failed: set[str] = set()
    for step in STEPS:
        if only and step.name not in only:
            continue
        if not args.rehearse:
            if pinned(step):
                say(work, f"{step.name}: already pinned, skipped")
                continue
            missing = [n for n in step.needs
                       if not pinned(next(s for s in STEPS if s.name == n))]
            if missing:
                say(work, f"{step.name}: skipped, it needs {', '.join(missing)}")
                failed.add(step.name)
                continue
        for attempt in (1, 2):
            t0 = time.time()
            say(work, f"{step.name}: started{'' if attempt == 1 else ', second try'}")
            wrong = run_study(step, work, args.rehearse)
            minutes = (time.time() - t0) / 60
            if wrong is None:
                if not args.rehearse:
                    pin(step, work)
                say(work, f"{step.name}: {'ran' if args.rehearse else 'pinned'} in {minutes:.1f} min")
                break
            say(work, f"{step.name}: FAILED after {minutes:.1f} min ({wrong}); log in logs/{step.name}.log")
            if args.rehearse:
                failed.add(step.name)
                break
        else:
            failed.add(step.name)
    say(work, "finished" + (f", not done: {', '.join(sorted(failed))}" if failed else ", all steps done"))
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
