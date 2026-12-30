"""Layer: scripts
WP: WP6
Claims: C2
Status: implemented
Requirements: SCI-01, SCI-05, SCI-07, SCI-18, SCI-23, INS-09

Run and pin the WP6 P6b rerun, unattended: every chain result that moves with the three changes since the WP5 re-baseline pins.

The changes are the peak fit's 8 levels (``n_fit``, 22 December 2026), the trace-end cut (``trace_end``, 23 December) and Jackson's
lamina law as the default of the magnetoionic inversion (Andrew, 24 December).  The pins go to ``data/reference/wp6_p6b_<step>``,
beside the ``wp5_rebaseline_*`` folders, which are not touched (a pin is never replaced).  The run is the one of
``scripts/pin_rebaseline.py`` (same runner, same rules: ``--strict`` on a clean claude/ branch, a step whose folder is committed is
skipped, one retry, the dependants of a failed step skipped, a commit and a push after each pin) with these differences:

* Three steps first make the tables of Jackson's law from strict runs (``law_first_lamina``, ``law_field_model``, ``law_bias``) and
  install them in ``config/uncertainty/*_laws.yaml``.  They do not depend on the tracker and the chain reads them.
* ``wp6_budget`` (the P6a tables for WP7) is a step.
* The C3 drift studies, the sheet, the tilt-orbit map and the ``lam_*`` slices are not in the list: they form no ionogram with the chain.

    python scripts/pin_p6b.py                  # the whole list, on a clean claude/ branch
    python scripts/pin_p6b.py --list           # the steps, in order, with the estimated time of each
    python scripts/pin_p6b.py --rehearse       # every step, much reduced; pins, installs and commits nothing
    python scripts/pin_p6b.py --only campaign,bias

Progress is in ``results/p6b/status.log``.
"""

from __future__ import annotations

import argparse
import os
import shutil
import subprocess
import sys
import time
from dataclasses import dataclass, field
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import pin_rebaseline as pr  # noqa: E402  (the runner's own helpers; its PREFIX is set below)

TAG = os.environ.get("TSS_PIN_TAG", "p6b")
"""``p6b`` pins to ``wp6_p6b_<step>``.  ``TSS_PIN_TAG=p6c`` pins the steps of ``--only`` to ``wp6_p6c_<step>`` (the rerun for the starting-value
cut-off of 26 December 2026): the M2 references stay the p6b ones, which do not depend on the sigma, and a pin is never replaced."""
PREFIX = f"wp6_{TAG}_"
pr.PREFIX = PREFIX
REPO = pr.REPO
REF = pr.REF
CFG = REPO / "config" / "uncertainty"


@dataclass(frozen=True)
class Step:
    name: str
    study: str
    limit_h: float                       # the step is stopped after this long
    est_min: float                       # the estimate of the wall time on 18 workers, minutes (--list only)
    sets: tuple[str, ...] = ()
    needs: tuple[str, ...] = ()
    install: str | None = None           # a file of the output copied to config/uncertainty/
    after: tuple[str, ...] = ()          # a command (argv after "python") run on the pinned folder; its output files are added to the commit
    adds: tuple[str, ...] = ()           # repo-relative files the command writes
    small: tuple[str, ...] = field(default=())   # added by --rehearse


def ref(step: str) -> str:
    return f"data/reference/{PREFIX}{step}"


M2 = "wp6_campaign.m2_reference=wp6_p6b_m2"
FEW = ("wp6_campaign.isis_sample=4", "wp6_campaign.seeds=[1]")
ONE_CASE = ("seeds=1", "headline_seeds=1", "shift_cases=0")
LAW = "jackson"

STEPS: tuple[Step, ...] = (
    # Tables of the default law.  Synthetic and exact traces, so they do not wait for the tracker.
    Step("law_first_lamina", "wp6_first_lamina", 1, 5, (f"wp6_first_lamina.lamina_law={LAW}",), (), None,
         ("scripts/make_first_lamina_table.py", "--law", LAW, "--reference", "{folder}"),
         ("config/uncertainty/first_lamina_laws.yaml",)),
    Step("law_field_model", "wp6_field_error", 1, 5, (f"wp6_field_error.lamina_law={LAW}",), (), None,
         ("scripts/make_field_model_table.py", "--law", LAW, "--reference", "{folder}"),
         ("config/uncertainty/field_model_laws.yaml",)),
    # The chain, in the order of pin_rebaseline.py.
    Step("m2_chapman_on", "wp4_campaign", 1, 5, ("wp4_campaign.clutter=on",), small=("wp4_campaign.seeds=[1]",)),
    Step("m2_chapman_off", "wp4_campaign", 1, 5, ("wp4_campaign.clutter=off",), small=("wp4_campaign.seeds=[1]",)),
    Step("campaign", "wp6_campaign", 2, 15, (M2,), small=FEW),
    Step("sigma_calibration", "wp6_sigma_calibration", 0.5, 2, (f"wp6_sigma_calibration.input={ref('campaign')}",),
         ("campaign",), "range_sigma.yaml"),
    Step("bias", "wp6_bias", 1, 20, (f"wp6_bias.baseline={ref('campaign')}",), ("campaign", "sigma_calibration"), "bias.yaml"),
    Step("coverage", "wp6_coverage", 2, 25, (M2,), ("sigma_calibration", "bias"), small=FEW),
    Step("coverage_terms_off", "wp6_coverage", 2, 25,
         (M2, "wp6_coverage.uncertainty.first_lamina=false", "wp6_coverage.uncertainty.field_model=false"),
         ("sigma_calibration", "bias"), small=FEW),
    Step("mc", "wp6_mc", 2, 20, (), ("sigma_calibration",), small=("wp6_mc.draws=3",)),
    Step("f0", "wp6_f0", 2, 30, (f"wp6_f0.input={ref('campaign')}",), ("campaign", "sigma_calibration", "bias"),
         small=("wp6_f0.pairs_per_offset=2",)),
    Step("peak_chapman", "wp6_peak", 1, 2, ("wp6_campaign.isis_sample=0",), ("sigma_calibration", "bias"),
         small=("wp6_campaign.seeds=[1]",)),
    Step("peak_isis1", "wp6_peak", 2, 15, (), ("sigma_calibration", "bias"), small=FEW),
    Step("first_lamina", "wp6_first_lamina", 1, 5,
         tuple(f"wp6_first_lamina.pinned.{k}={PREFIX}{k}" for k in ("campaign", "peak_chapman", "peak_isis1")),
         ("campaign", "peak_chapman", "peak_isis1")),
    Step("first_lamina_budget", "wp6_first_lamina_budget", 0.5, 3,
         (f"wp6_first_lamina_budget.coverage={PREFIX}coverage_terms_off",), ("coverage_terms_off",)),
    Step("field_model_budget", "wp6_field_model_budget", 0.5, 3,
         (f"wp6_field_model_budget.coverage={PREFIX}coverage_terms_off",), ("coverage_terms_off",)),
    Step("ins09", "wp5_ins09", 1, 10, (), ("sigma_calibration", "bias"),
         small=("wp5_ins09.seeds=[1]", "wp5_ins09.tilts_deg=[0.0]")),
    Step("depletion_trace", "wp6_depletion", 2, 15, (), ("sigma_calibration", "bias"),
         small=("wp6_depletion.dev_per_profile=1", "wp6_depletion.test_per_profile=1")),
    Step("depletion_reader", "wp6_depletion", 2, 15,
         ("wp6_depletion.reader=second", "wp6_depletion.test_seed=404", "wp6_depletion.test_per_profile=40",
          "wp6_depletion.dev_per_profile=0"), ("sigma_calibration", "bias"), small=("wp6_depletion.test_per_profile=1",)),
    Step("field_inversion", "field_inversion", 1, 5, (), ("sigma_calibration", "bias"), small=("field_inversion.seeds=[1]",)),
    Step("scaled_f2", "wp6_scaled_f2", 1, 3, (), ("sigma_calibration", "bias"), small=("wp6_scaled_f2.max_passes=3",)),
    Step("budget", "wp6_budget", 1, 15, (f"wp6_budget.control_reference={PREFIX}coverage",), ("coverage",),
         small=("wp6_budget.configurations=[\"leo_500km_single\"]", "wp6_budget.seeds=[1]")),
    # The long ones last, the ISIS-1 run first because the P6b scores read it.
    Step("m2_isis1", "isis1_retrieval", 14, 290,
         ("isis1_retrieval.checkpoint={work}/m2_isis1_rows.jsonl", "isis1_retrieval.workers=18"),
         ("sigma_calibration", "bias"), small=("isis1_retrieval.sample=4",)),
    Step("route_two", "wp5_route_two", 5, 90, (), ("sigma_calibration", "bias"),
         small=("wp5_route_two.seeds=[1]", 'wp5_route_two.profiles=["smoke"]', "wp5_route_two.dts_s=[60.0]")),
    Step("walls", "wp5_route_two_walls", 9, 170, (), ("sigma_calibration", "bias"),
         small=tuple(f"wp5_route_two_walls.{k}" for k in ONE_CASE)),
    Step("walls_exit", "wp5_route_two_walls_exit", 16, 310,
         ("wp5_route_two_walls_exit.checkpoint={work}/walls_exit_rows.jsonl",), ("sigma_calibration", "bias"),
         small=tuple(f"wp5_route_two_walls_exit.{k}" for k in ONE_CASE)),
)

# The step that is a script, not a study: the lamina-law bias magnitudes (exact traces; minutes).  Run first, committed with its commit.
BIAS_SCRIPT = ("scripts/make_lamina_law_bias_table.py",)
BIAS_FILE = "config/uncertainty/bias_laws.yaml"


def to_runner(step: Step) -> pr.Step:
    """The runner's own Step, for its ``run_study`` (the fields it reads)."""
    return pr.Step(step.name, step.study, step.limit_h, step.sets, step.needs, step.install, step.small)


def pin(step: Step, work: Path) -> None:
    """Copy the output to its folder, run the step's table command, install, commit and push."""
    folder = REF / f"{PREFIX}{step.name}"
    if pr.git("ls-files", "--", folder.relative_to(REPO).as_posix()):
        raise RuntimeError(f"{folder.relative_to(REPO).as_posix()} holds committed files; refusing to replace a pin")
    if folder.exists():
        shutil.rmtree(folder)
    skip = shutil.ignore_patterns("*.log", "*.jsonl", "__pycache__", "cache", "parts", "progress.json")
    shutil.copytree(work / step.name, folder, ignore=skip)
    paths = [folder.relative_to(REPO).as_posix()]
    if step.install:
        target = CFG / step.install
        shutil.copyfile(folder / step.install, target)
        paths.append(target.relative_to(REPO).as_posix())
    if step.after:
        cmd = [sys.executable, *[a.replace("{folder}", str(folder)) for a in step.after]]
        subprocess.run(cmd, cwd=REPO, env=pr.environment(), check=True, capture_output=True, text=True)
        paths += list(step.adds)
    pr.git("add", "--", *paths)
    body = f"tss study {step.study}, --strict, as step {step.name} of scripts/pin_p6b.py."
    if step.install:
        body += f"  Installs config/uncertainty/{step.install}."
    if step.adds:
        body += "  Writes " + ", ".join(step.adds) + "."
    body += ("\n\nThe TV is not edited here; what it cites from this study is listed with the comparison of the rerun.\n\n"
             "Refs: WP6, C2\nCo-Authored-By: Claude Sonnet 5.5 <noreply@anthropic.com>\n"
             "Claude-Session: https://claude.ai/code/session_01V5taq13H5kxk1A6w9dN3Dp")
    pr.git("commit", "-q", "-m", f"data: pin {PREFIX}{step.name}", "-m", body)
    pushed = subprocess.run(["git", "push", "-u", "origin", "HEAD"], cwd=REPO, capture_output=True, text=True, timeout=300)
    if pushed.returncode != 0:
        pr.say(WORK, f"  {step.name}: pinned locally, the push failed: {pushed.stderr.strip()[-300:]}")


def pinned(step: Step) -> bool:
    return bool(pr.git("ls-files", "--", f"{ref(step.name)}/manifest.json"))


def bias_laws_done() -> bool:
    return "p6b" in (REPO / BIAS_FILE).read_text(encoding="utf-8")[:2000]


def run_bias_laws(rehearse: bool) -> str | None:
    """``make_lamina_law_bias_table.py`` into ``bias_laws.yaml`` (exact traces, minutes); a rehearsal writes to results/."""
    out = (WORK / "bias_laws_rehearsal.yaml") if rehearse else (REPO / BIAS_FILE)
    cmd = [sys.executable, *BIAS_SCRIPT, "--out", str(out)]
    done = subprocess.run(cmd, cwd=REPO, env=pr.environment(), capture_output=True, text=True)
    (WORK / "logs" / "law_bias.log").write_text(done.stdout + done.stderr, encoding="utf-8")
    if done.returncode != 0:
        return f"exit code {done.returncode}"
    if not rehearse:
        text = out.read_text(encoding="utf-8")
        out.write_text(text.replace("provenance:", "provenance:\n  rerun: p6b (scripts/pin_p6b.py, step law_bias)", 1), encoding="utf-8")
        pr.git("add", "--", BIAS_FILE)
        pr.git("commit", "-q", "-m", "data: remake config/uncertainty/bias_laws.yaml for the p6b rerun",
               "-m", "make_lamina_law_bias_table.py on the clean tree of the rerun, step law_bias of scripts/pin_p6b.py.\n\n"
               "Refs: WP6, C2\nCo-Authored-By: Claude Sonnet 5.5 <noreply@anthropic.com>\n"
               "Claude-Session: https://claude.ai/code/session_01V5taq13H5kxk1A6w9dN3Dp")
        subprocess.run(["git", "push", "-u", "origin", "HEAD"], cwd=REPO, capture_output=True, text=True, timeout=300)
    return None


def listing() -> None:
    total = 0.0
    print(f"{'step':24} {'study':28} {'est. min':>9}   needs")
    for s in STEPS:
        total += s.est_min
        print(f"{s.name:24} {s.study:28} {s.est_min:9.0f}   {', '.join(s.needs)}")
    print(f"{'law_bias (script)':24} {'make_lamina_law_bias_table':28} {5:9.0f}")
    total += 5
    print(f"total about {total / 60:.1f} h, steps run one after another")


WORK = REPO / "results" / TAG


def main() -> int:
    global WORK
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[1])
    ap.add_argument("--rehearse", action="store_true")
    ap.add_argument("--list", action="store_true")
    ap.add_argument("--only", default="", help="comma-separated step names")
    args = ap.parse_args()
    if args.list:
        listing()
        return 0
    only = {s for s in args.only.split(",") if s}
    names = {s.name for s in STEPS} | {"law_bias"}
    if only - names:
        ap.error(f"unknown steps {sorted(only - names)}")
    WORK = REPO / "results" / (f"{TAG}_rehearsal" if args.rehearse else TAG)
    (WORK / "logs").mkdir(parents=True, exist_ok=True)
    if not args.rehearse:
        branch = pr.git("branch", "--show-current")
        if not branch.startswith("claude/"):
            ap.error(f"on branch {branch!r}; the pins are committed, so run this on a claude/ branch")
        if pr.git("status", "--porcelain"):
            ap.error("the tree is not clean; strict runs need a committed tree")
    pr.say(WORK, f"start{' (rehearsal)' if args.rehearse else ''} at {pr.git('rev-parse', '--short', 'HEAD')}")
    failed: set[str] = set()

    if not only or "law_bias" in only:
        t0 = time.time()
        if not args.rehearse and bias_laws_done():
            pr.say(WORK, "law_bias: already made, skipped")
        else:
            pr.say(WORK, "law_bias: started")
            wrong = run_bias_laws(args.rehearse)
            pr.say(WORK, f"law_bias: {'FAILED (' + wrong + ')' if wrong else 'done'} in {(time.time() - t0) / 60:.1f} min")
            if wrong:
                failed.add("law_bias")

    for step in STEPS:
        if only and step.name not in only:
            continue
        if not args.rehearse:
            if pinned(step):
                pr.say(WORK, f"{step.name}: already pinned, skipped")
                continue
            missing = [n for n in step.needs if not pinned(next(s for s in STEPS if s.name == n))]
            if missing:
                pr.say(WORK, f"{step.name}: skipped, it needs {', '.join(missing)}")
                failed.add(step.name)
                continue
        for attempt in (1, 2):
            t0 = time.time()
            pr.say(WORK, f"{step.name}: started{'' if attempt == 1 else ', second try'}")
            wrong = pr.run_study(to_runner(step), WORK, args.rehearse)
            minutes = (time.time() - t0) / 60
            if wrong is None:
                if not args.rehearse:
                    try:
                        pin(step, WORK)
                    except Exception as err:  # noqa: BLE001 - one bad pin must not end the run; the tree is put back for the next strict step
                        pr.say(WORK, f"{step.name}: the pin failed ({type(err).__name__}: {str(err)[-300:]}); the tree is restored")
                        pr.git("reset", "-q", "--hard", "HEAD", check=False)
                        pr.git("clean", "-fdq", "--", f"data/reference/{PREFIX}{step.name}", check=False)
                        failed.add(step.name)
                        break
                pr.say(WORK, f"{step.name}: {'ran' if args.rehearse else 'pinned'} in {minutes:.1f} min")
                break
            pr.say(WORK, f"{step.name}: FAILED after {minutes:.1f} min ({wrong}); log in logs/{step.name}.log")
            if args.rehearse:
                failed.add(step.name)
                break
        else:
            failed.add(step.name)
    pr.say(WORK, "finished" + (f", not done: {', '.join(sorted(failed))}" if failed else ", all steps done"))
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
