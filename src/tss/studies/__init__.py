"""Layer: support
WP: WP0, WP3, WP5, WP7, WP8, WP12
Claims: C1, C2, C3, C4, C5
Status: partial
Requirements: -

The study registry, the study runner and the campaign runner.

A study is a named, reproducible campaign that produces a result the
dissertation cites.  It is not a script that happens to live in the repository.
The difference is that a study runs from a stored configuration, writes its
outputs and a run manifest into one timestamped directory, and is addressable by
name from the command line:

    tss study list
    tss study link_budget
    tss study min_frequency --set grid.alt_step_m=10000

Section 4.2 of the proposal promises that every figure is regenerable from a
stored configuration by the same driver that produces the corresponding table.
That promise is why the study is the driver: the table and the figure read the
same stored result, and :mod:`tss.figures` loads what a study wrote rather than
recomputing anything.  A number recomputed at plotting time is not the number
that was scored.

WHAT EVERY STUDY WRITES
-----------------------
Into ``results/<study>/<timestamp>/``:

    manifest.json   provenance, via :class:`tss.provenance.Manifest`
    summary.md      the short prose result, with its caveats
    *.csv, *.npz    the tables the dissertation cites

and ``results/<study>/latest.json``, a small pointer record naming the most
recent run directory and its headline numbers.  The pointer exists because the
figure registry declares its inputs as ``results/<study>/*.json`` and a reader
looking for the current answer should not have to sort timestamps by hand.

STATUS IS PART OF THE DESCRIPTOR
--------------------------------
``implemented`` means the study runs and its result is citable.  ``partial``
means it runs but bounds the answer rather than settling it, which is the honest
description of :mod:`tss.studies.sky_noise`.  ``stub`` means it raises
:class:`NotImplementedError` naming the work package that will fill it in.
Stubs are registered rather than omitted, so that a reader who asks for one is
told which work package owns it, not that no such study exists.  The
``doppler_separation`` stub, which described the superseded up and down
pairing design of C3, was retired on 2026-11-24 (WP5 decision D9).

EXIT STATUS
-----------
:func:`run_study` and :func:`run_campaign` return a process exit status rather
than raising, because :mod:`tss.cli` hands it straight to the shell:

    0   the study ran and wrote its outputs
    1   a campaign scored ``fail`` on at least one threshold requirement, or a
        study reports a failed result (jobs or passes that raised): its
        ``manifest.json`` then has ``error`` set and ``latest.json`` is not moved
    2   the study is a stub; the message names the work package
    3   the study could not run for want of an input, such as an uncached
        archive; the message names the file and the command that fetches it
    4   no study of that name is registered
    5   the working tree is dirty or its git state is unknown, and ``--strict``
        was given
    6   the study raised an unexpected exception; the run directory keeps
        whatever it wrote, plus a ``manifest.json`` whose ``error`` records the
        exception and its traceback, and ``latest.json`` is not moved
    7   ``--out`` names a pinned result under ``data/reference/``, which a run
        never writes into

Those are distinguished rather than collapsed because they call for different
actions, and a nightly job that reruns the study set should be able to tell a
missing archive from a failed requirement.
"""

from __future__ import annotations

import json
import sys
import traceback
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, TextIO

__all__ = [
    "Study",
    "StudyResult",
    "STUDIES",
    "register_study",
    "available_studies",
    "run_study",
    "run_campaign",
    "results_root",
    "StudyInputMissing",
    "base_config",
    "sweep_from_config",
    "campaign_grids",
    "platform_for",
    "instrument_config",
    "build_instrument",
]


class StudyInputMissing(RuntimeError):
    """A study cannot run because an input it needs is not on this machine.

    Raised rather than returned so that a study body can give up at the point it
    discovers the problem.  :func:`run_study` turns it into exit status 3 and
    prints the message, which must name the missing file and the command that
    produces it.
    """


@dataclass
class StudyResult:
    """What one study produced.

    Attributes
    ----------
    outputs
        Files written, in the order they were written.  Copied into the
        manifest.
    summary
        Markdown body for ``summary.md``.  The runner adds the heading and the
        provenance footer, so a study writes the result and its caveats and
        nothing else.
    metrics
        Headline numbers, JSON-serialisable.  These go into ``latest.json`` and
        are what a later figure or a citation check reads.
    exit_code
        Non-zero when the study ran but its result should be treated as a
        failure.  A study that simply could not run raises instead.
    """

    outputs: list[Path] = field(default_factory=list)
    summary: str = ""
    metrics: dict[str, Any] = field(default_factory=dict)
    exit_code: int = 0


#: What a study callable is handed and what it must return.  The manifest is
#: passed in rather than returned so that a study can record the external files
#: it consumed at the moment it opens them.
StudyCallable = Callable[..., StudyResult]


@dataclass(frozen=True)
class Study:
    """One named study: what it answers, what it serves, and whether it works."""

    name: str
    description: str
    work_packages: tuple[str, ...]
    claims: tuple[str, ...]
    status: str                       # "implemented" | "partial" | "stub"
    run: StudyCallable
    requirements: tuple[str, ...] = ()
    blocked_on: str = ""              # the work package a stub waits on

    def as_dict(self) -> dict[str, Any]:
        return {
            "name": self.name,
            "description": self.description,
            "work_packages": list(self.work_packages),
            "claims": list(self.claims),
            "status": self.status,
            "requirements": list(self.requirements),
            "blocked_on": self.blocked_on,
        }


STUDIES: dict[str, Study] = {}

_STATUSES = ("implemented", "partial", "stub")


def register_study(
    name: str,
    *,
    description: str,
    work_packages: Sequence[str],
    claims: Sequence[str] = (),
    status: str = "stub",
    requirements: Sequence[str] = (),
    blocked_on: str = "",
) -> Callable[[StudyCallable], StudyCallable]:
    """Register a study.  Used as a decorator on the study's ``run`` function.

    ``work_packages`` and ``status`` are required rather than optional.  A study
    whose work package is not recorded cannot be placed against the plan in
    ``docs/work-packages.md``, and a study whose status is not recorded invites a
    reader to take a stub for a result.
    """
    if status not in _STATUSES:
        raise ValueError(f"status must be one of {_STATUSES}, got {status!r}")
    if not work_packages:
        raise ValueError(f"study {name!r} must name at least one work package")

    def _decorate(fn: StudyCallable) -> StudyCallable:
        if name in STUDIES:
            raise ValueError(f"study {name!r} is already registered")
        STUDIES[name] = Study(
            name=name,
            description=description,
            work_packages=tuple(work_packages),
            claims=tuple(claims),
            status=status,
            run=fn,
            requirements=tuple(requirements),
            blocked_on=blocked_on,
        )
        return fn

    return _decorate


def available_studies() -> dict[str, dict[str, Any]]:
    """Every registered study, for ``tss study list`` and for tests."""
    return {name: study.as_dict() for name, study in sorted(STUDIES.items())}


def results_root() -> Path:
    """``results/`` under the repository root."""
    from tss.config import repo_root

    return repo_root() / "results"


def _timestamp() -> str:
    return datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")


def base_config(overrides: Sequence[str]) -> dict[str, Any]:
    """``config/default.yaml`` with the command-line overrides applied.

    A study is not a campaign: it does not name a tier for every layer and it is
    not validated against the campaign schema.  It still resolves its numbers
    from the stored defaults rather than from literals in its own source, so that
    ``--set`` reaches a study the same way it reaches a campaign and the resolved
    mapping can be hashed into the manifest.
    """
    from tss.config import apply_overrides, apply_simulator_preset, config_dir, load_yaml

    path = config_dir() / "default.yaml"
    config = load_yaml(path) if path.exists() else {}
    config = apply_overrides(config, overrides)
    return apply_simulator_preset(config) if config.get("simulator_preset") else config


def _unmatched_text(unmatched: Sequence[str], stream: TextIO) -> str:
    """Report ``--set`` keys that created a key, and return a manifest note (code review M-05)."""
    if not unmatched:
        return ""
    text = "  --set created keys absent from the configuration: " + "; ".join(unmatched) + "."
    print(f"warning:{text}  A misspelt key changes nothing.", file=stream)
    return text


def _unmatched_note(overrides: Sequence[str], stream: TextIO) -> str:
    from tss.config import config_dir, load_yaml, unmatched_overrides

    path = config_dir() / "default.yaml"
    defaults = load_yaml(path) if path.exists() else {}
    return _unmatched_text(unmatched_overrides(defaults, overrides), stream)


def _print_study_table(stream: TextIO) -> None:
    for name, record in available_studies().items():
        marker = {"implemented": "  ", "partial": "~ ", "stub": "* "}[record["status"]]
        wps = ",".join(record["work_packages"])
        claims = ",".join(record["claims"]) or "-"
        print(f"{marker}{name:20s} {wps:16s} {claims:10s} {record['description']}",
              file=stream)
    print(
        "\n~ bounds the answer rather than settling it.  "
        "* is a stub; the message names the work package that owns it.",
        file=stream,
    )


def record_settings_seeds(
    manifest: Any, config: Mapping[str, Any], name: str, metrics: Mapping[str, Any] | None = None
) -> None:
    """Put every seed the study's configuration block and its metrics name into ``manifest.seeds``.

    Looked at: the study's block of ``config`` and the top level (and an ``options`` mapping) of the
    metrics the study returns, for keys with ``seed`` in the name and an integer or a list of
    integers as the value.  They are recorded as ``settings.<key>`` and ``metrics.<key>`` unless the
    study named the role itself.  A study that draws from a seed that neither shows (a module
    constant) records it in ``manifest.seeds`` itself (code review L-06).
    """
    def _take(prefix: str, source: Any) -> None:
        if not isinstance(source, Mapping):
            return
        for key, value in source.items():
            if "seed" not in str(key).lower() or isinstance(value, bool):
                continue
            if isinstance(value, (int, list, tuple)):
                manifest.seeds.setdefault(f"{prefix}.{key}", list(value) if isinstance(value, tuple) else value)

    _take("settings", config.get(name))
    if metrics:
        _take("metrics", metrics)
        _take("metrics", metrics.get("options"))


def run_study(
    name: str,
    out: str | Path | None = None,
    overrides: Sequence[str] = (),
    strict: bool = False,
    *,
    stream: TextIO | None = None,
) -> int:
    """Run one named study and return a process exit status.

    ``name`` of ``"list"`` prints the registry and returns 0, which is how a
    reader finds out what exists without reading this package.
    """
    out_stream = stream if stream is not None else sys.stdout

    if name == "list":
        _print_study_table(out_stream)
        return 0

    study = STUDIES.get(name)
    if study is None:
        known = ", ".join(sorted(STUDIES)) or "nothing"
        print(
            f"no study named {name!r}; registered: {known}.  "
            "Run `tss study list` for what each one answers.",
            file=out_stream,
        )
        return 4

    from tss.provenance import Manifest, check_clean, check_not_pinned

    try:
        check_clean(strict=strict)
    except RuntimeError as exc:
        print(str(exc), file=out_stream)
        return 5

    config = base_config(overrides)
    override_note = _unmatched_note(overrides, out_stream)
    out_dir = Path(out) if out is not None else results_root() / name / _timestamp()
    try:
        check_not_pinned(out_dir)
    except RuntimeError as exc:
        print(str(exc), file=out_stream)
        return 7
    out_dir.mkdir(parents=True, exist_ok=True)

    manifest = Manifest(
        study=name,
        config=config,
        notes=study.description + override_note,
        tiers={
            "status": study.status,
            "work_packages": list(study.work_packages),
            "claims": list(study.claims),
        },
        seed=int(config.get("seed", 0)),
    )

    try:
        result = study.run(out_dir, config=config, manifest=manifest)
        record_settings_seeds(manifest, config, name, result.metrics)
    except NotImplementedError as exc:
        _remove_if_empty(out_dir)
        print(f"study {name!r} is a stub.\n  {exc}", file=out_stream)
        return 2
    except StudyInputMissing as exc:
        _remove_if_empty(out_dir)
        print(f"study {name!r} cannot run here.\n  {exc}", file=out_stream)
        return 3
    except Exception as exc:  # noqa: BLE001 - recorded, not swallowed (code review F13)
        # Anything else is a defect in the study.  Record it where the partial
        # outputs are, so the directory never looks like a result without saying
        # it is not one, and leave the latest.json pointer where it was.
        manifest.error = {
            "type": type(exc).__name__,
            "message": str(exc),
            "traceback": traceback.format_exc(),
        }
        record_settings_seeds(manifest, config, name)
        manifest.outputs = sorted(str(p) for p in out_dir.rglob("*") if p.is_file())
        manifest_path = manifest.write(out_dir)
        print(
            f"study {name!r} failed: {type(exc).__name__}: {exc}\n"
            f"  the traceback is in {manifest_path}",
            file=out_stream,
        )
        return 6

    summary_path = _write_summary(out_dir, study, result)
    result.outputs.append(summary_path)
    manifest.outputs = [str(p) for p in result.outputs]
    if result.exit_code != 0:
        # The study ran but reports that its result is a failure (jobs that did
        # not complete, rows that could not be computed).  Say so in the manifest
        # and leave latest.json where it was, so that a figure never reads it
        # (code review M-09).
        manifest.error = {
            "type": "StudyReportedFailure",
            "message": f"the study returned exit code {result.exit_code}; see summary.md",
            "metrics": result.metrics,
        }
        manifest_path = manifest.write(out_dir)
        print(
            f"{study.name} [{study.status}] reports a failed result (exit code {result.exit_code}); "
            f"latest.json was not moved.  Outputs are in {out_dir}",
            file=out_stream,
        )
        return result.exit_code
    manifest_path = manifest.write(out_dir)
    _write_pointer(name, out_dir, study, result, manifest_path)

    print(
        f"{study.name} [{study.status}] wrote {len(result.outputs)} file(s) to {out_dir}",
        file=out_stream,
    )
    for path in result.outputs:
        print(f"  {path}", file=out_stream)
    return result.exit_code


def _remove_if_empty(directory: Path) -> None:
    """Take back the directory a study never wrote into.

    A stub that left an empty timestamped directory behind would make the
    results tree look like it holds a result.
    """
    try:
        if directory.is_dir() and not any(directory.iterdir()):
            directory.rmdir()
    except OSError:
        pass


def _write_summary(out_dir: Path, study: Study, result: StudyResult) -> Path:
    """Write ``summary.md``: the heading, the study's own prose, the footer."""
    created = datetime.now(timezone.utc).isoformat(timespec="seconds")
    lines = [
        f"# {study.name}",
        "",
        study.description,
        "",
        f"Status: **{study.status}**.  "
        f"Work packages: {', '.join(study.work_packages)}.  "
        f"Claims: {', '.join(study.claims) or 'none stated'}.  "
        f"Requirements: {', '.join(study.requirements) or 'none stated'}.",
        "",
        result.summary.strip(),
        "",
        "---",
        "",
        f"Run {created}.  Provenance is in `manifest.json` next to this file.  "
        f"Rerunning `tss study {study.name}` from the same commit and the same "
        "configuration reproduces it.",
        "",
    ]
    path = out_dir / "summary.md"
    path.write_text("\n".join(lines), encoding="utf-8")
    return path


def _write_pointer(
    name: str,
    out_dir: Path,
    study: Study,
    result: StudyResult,
    manifest_path: Path,
) -> Path:
    """Write ``results/<study>/latest.json``.

    Only written when the run directory sits under ``results/<study>/``, which is
    the default.  A run directed elsewhere with ``--out`` is somebody's scratch
    run and must not move the pointer the figures read.
    """
    payload = {
        "study": name,
        "status": study.status,
        "run_directory": str(out_dir),
        "manifest": str(manifest_path),
        "outputs": [str(p) for p in result.outputs],
        "metrics": result.metrics,
        "work_packages": list(study.work_packages),
        "claims": list(study.claims),
    }
    default_parent = results_root() / name
    pointer = (
        default_parent / "latest.json"
        if _same_directory(out_dir.parent, default_parent)
        else out_dir / "latest.json"
    )
    pointer.parent.mkdir(parents=True, exist_ok=True)
    pointer.write_text(json.dumps(payload, indent=2, default=str), encoding="utf-8")
    return pointer


def _same_directory(left: Path, right: Path) -> bool:
    """True when two paths name the same directory, without requiring both exist."""
    try:
        return left.resolve() == right.resolve()
    except OSError:
        return str(left) == str(right)


# ---------------------------------------------------------------------------
# Campaigns
# ---------------------------------------------------------------------------


def sweep_from_config(
    config: Mapping[str, Any], stream: TextIO
) -> tuple[Any, dict[str, Any]]:
    """Build the :class:`~tss.interfaces.SweepSchedule` a campaign asks for.

    The default block is the A1 stepped sweep, whose duration follows from its
    step law (159 steps of 26.8 ms, 4.26 s) and whose period of zero means that
    duration.  A stated block can still be internally inconsistent: a uniform
    sweep of 0.33 to 20 MHz at 5.6 MHz/s takes 3.5125 s, and the earlier default
    stated a period of 3.3 s against it, which is the INS-07 goal rather than a
    sweep duration.
    :func:`tss.l3_signal.base.sweep_duration_s` refuses such a schedule, because
    the alternative is a silently truncated sweep and a silently wrong range
    scale.

    Rather than refuse the run, the driver lengthens the period to the duration
    the band and the rate actually require, prints what it did, and records both
    numbers in the manifest.  The period sets how often a sweep repeats and not
    the range scale, so lengthening it changes the ionogram cadence and nothing
    else, and the cadence is then scored against INS-07 as the number the run
    actually achieved.  A campaign that wants the stated cadence has to state a
    faster ``k_f_hz_per_s`` or a narrower band, which is a design decision and
    not something a driver should make silently.
    """
    from tss import sweep_law
    from tss.interfaces import SweepSchedule

    block = dict(config.get("sweep", {}))
    f_start = float(block.get("f_start_hz", 3.3e5))
    f_stop = float(block.get("f_stop_hz", 2.0e7))
    period = float(block.get("sweep_period_s", 0.0) or 0.0)
    stepped = float(block.get("step_dwell_s", 0.0) or 0.0) > 0.0
    if stepped:
        # The A1 stepped law of Requirements Rev G.  Its rate is the peak step
        # rate and its duration is n_steps * step_dwell_s; see tss.sweep_law.
        from tss.l2_instrument.waveform import schedule_from_config

        law = schedule_from_config({**block, "f_start_hz": f_start, "f_stop_hz": f_stop,
                                    "sweep_period_s": 0.0})
        k_f = float(law.k_f_hz_per_s)
        required = sweep_law.active_duration_s(law)
    else:
        k_f = float(block.get("k_f_hz_per_s", 5.6e6))
        required = abs(f_stop - f_start) / abs(k_f)

    notes: dict[str, Any] = {
        "sweep_law": "stepped" if stepped else "uniform",
        "sweep_duration_s": required,
        "sweep_period_requested_s": period,
        "sweep_period_used_s": period,
        "sweep_period_extended": False,
    }
    if period > 0.0 and required > period * (1.0 + 1e-9):
        print(
            f"  sweep.sweep_period_s is {period:g} s but the band needs "
            f"{required:.4g} s at {k_f:g} Hz/s; the driver is using "
            f"{required:.4g} s and recording both.",
            file=stream,
        )
        period = required
        notes["sweep_period_used_s"] = period
        notes["sweep_period_extended"] = True

    if period <= 0.0:
        period = required
        notes["sweep_period_used_s"] = period
    schedule = SweepSchedule(
        f_start_hz=f_start,
        f_stop_hz=f_stop,
        k_f_hz_per_s=k_f,
        sweep_period_s=period,
        direction=int(block.get("direction", 1)),
        nonlinearity_ppm=float(block.get("nonlinearity_ppm", 0.0)),
        step_dwell_s=float(block.get("step_dwell_s", 0.0) or 0.0) if stepped else 0.0,
        step_fraction=float(block.get("step_fraction", 0.05)) if stepped else 0.0,
        step_cap_hz=float(block.get("step_cap_hz", 150.0e3)) if stepped else 0.0,
        narrow_lo_hz=float(block.get("narrow_lo_hz", 0.0) or 0.0) if stepped else 0.0,
        narrow_hi_hz=float(block.get("narrow_hi_hz", 0.0) or 0.0) if stepped else 0.0,
        narrow_cap_hz=float(block.get("narrow_cap_hz", 0.0) or 0.0) if stepped else 0.0,
    )
    if stepped:
        notes["n_steps"] = sweep_law.step_count(schedule)
        notes["peak_rate_hz_per_s"] = k_f
    return schedule, notes


def campaign_grids(config: Mapping[str, Any]) -> tuple[Any, Any]:
    """The altitude and sounding-frequency grids, from the ``grid`` block.

    ``n_freq`` is read from the same block and defaults to 128.  It is the one
    quantity the campaign schema does not already carry, and a coarse grid is
    what makes the smoke campaign fast enough to run inside a test.
    """
    import numpy as np

    grid = dict(config.get("grid", {}))
    alt = np.arange(
        float(grid.get("alt_min_m", 9.0e4)),
        float(grid.get("alt_max_m", 2.0e6)) + 1.0,
        float(grid.get("alt_step_m", 5.0e3)),
    )
    sweep = dict(config.get("sweep", {}))
    if float(sweep.get("step_dwell_s", 0.0) or 0.0) > 0.0:
        # A stepped sweep sounds one frequency per step, at the step centre,
        # so the echo grid is the step centres and n_freq does not apply.
        from tss import sweep_law
        from tss.l2_instrument.waveform import schedule_from_config

        law = schedule_from_config({
            **sweep,
            "f_start_hz": float(sweep.get("f_start_hz", 3.3e5)),
            "f_stop_hz": float(sweep.get("f_stop_hz", 2.0e7)),
            "sweep_period_s": 0.0,
        })
        return alt, sweep_law.step_centres_hz(law)
    freq = np.linspace(
        float(sweep.get("f_start_hz", 3.3e5)),
        float(sweep.get("f_stop_hz", 2.0e7)),
        max(int(grid.get("n_freq", 128)), 2),
    )
    return alt, freq


def platform_for(configuration: Mapping[str, Any], epoch: str) -> Any:
    """Platform state for one configuration, velocity included.

    The velocity comes from :func:`tss.platform.orbits.platform_state_at`, which
    computes it analytically from the orbit rather than by differencing two
    positions.  C3 rests on the platform motion being large and precisely known,
    so a campaign that handed L1 a state with no velocity would be quietly
    removing the thing the principal contribution is about.
    """
    from tss.platform.orbits import CircularOrbit, platform_state_at

    orbit_block = dict(configuration.get("orbit", {}))
    orbit = CircularOrbit(
        altitude=float(orbit_block.get("altitude_m", 5.0e5)),
        inclination_deg=float(orbit_block.get("inclination_deg", 97.4)),
        name=str(configuration.get("name", "")),
    )
    return platform_state_at(orbit, 0.0, epoch=epoch)


def instrument_config(
    config: Mapping[str, Any], configuration: Mapping[str, Any] | None = None
) -> dict[str, Any]:
    """The instrument one configuration flies, as an instrument mapping.

    The campaign's ``instrument`` file (``config/instrument/...``) with the
    configuration's overrides applied, after the run configuration's own
    ``instrument_overrides`` (blocks of the file, merged key by key):

    * ``antenna_length_m`` sets the antenna length.  A stated
      ``radiation_efficiency_db`` belongs to the antenna it was stated for, so
      when the length changes it is dropped and the ShortDipole physical model
      is used instead.  The change is recorded under
      ``configuration_overrides`` and reaches the run manifest.
    * ``vector_receive`` sets the receive channels to ``antenna_count`` (three
      for the C5 configuration).

    Until 2026-10-17 no campaign read the instrument file at all.
    """
    import copy

    from tss.config import deep_merge, load_yaml, resolve_path

    ref = config.get("instrument")
    cfg: dict[str, Any] = copy.deepcopy(load_yaml(resolve_path(str(ref)))) if ref else {}
    if config.get("instrument_overrides"):
        cfg = deep_merge(cfg, config["instrument_overrides"])
    if not configuration:
        return cfg
    notes: list[str] = list(cfg.get("configuration_overrides", []) or [])
    antenna = dict(cfg.get("antenna", {}))
    length = configuration.get("antenna_length_m")
    if length is not None:
        stated_length = antenna.get("length_m")
        if stated_length is not None and float(length) != float(stated_length):
            if antenna.get("radiation_efficiency_db") is not None:
                notes.append(
                    f"antenna length {float(stated_length):g} m -> {float(length):g} m: the "
                    f"stated radiation_efficiency_db ({float(antenna['radiation_efficiency_db']):g}"
                    " dB) belongs to the stated antenna and is replaced by the ShortDipole "
                    "physical model"
                )
                antenna.pop("radiation_efficiency_db")
            else:
                notes.append(f"antenna length {float(stated_length):g} m -> {float(length):g} m")
        antenna["length_m"] = float(length)
    cfg["antenna"] = antenna
    if configuration.get("vector_receive"):
        receiver = dict(cfg.get("receiver", {}))
        receiver["channels"] = int(configuration.get("antenna_count", 3))
        cfg["receiver"] = receiver
        notes.append(f"vector receive: {receiver['channels']} channels")
    cfg["name"] = f"{cfg.get('name', 'instrument')}/{configuration.get('name', '')}"
    cfg["configuration_overrides"] = notes
    return cfg


def build_instrument(
    spec: Any, config: Mapping[str, Any], configuration: Mapping[str, Any] | None = None
) -> Any:
    """The L2 tier for one configuration, built from the instrument file.

    ``spec`` is the campaign's ``tiers.l2`` entry.  A tier class with a
    ``from_config`` classmethod is built from :func:`instrument_config`, with
    any keyword arguments in ``spec`` applied on top; any other tier is built
    from ``spec`` alone, as before.
    """
    from tss.registry import build, tier_class

    name = spec if isinstance(spec, str) else spec["name"]
    kwargs = {} if isinstance(spec, str) else {k: v for k, v in spec.items() if k != "name"}
    cls = tier_class("l2", name)
    if hasattr(cls, "from_config"):
        return cls.from_config(instrument_config(config, configuration), **kwargs)
    return build("l2", name, **kwargs)


def run_campaign(
    campaign: str,
    out: str | Path | None = None,
    overrides: Sequence[str] = (),
    strict: bool = False,
    *,
    stream: TextIO | None = None,
) -> int:
    """Run every configuration of a campaign through L0 to L5.

    Loads the campaign with :func:`tss.config.load_campaign`, builds the tiers it
    names with :func:`tss.pipeline.build_tiers`, runs each named configuration
    through a :class:`tss.pipeline.Pipeline`, renders each
    :class:`~tss.interfaces.Assessment` with :mod:`tss.l5_assessment.report`, and
    writes one combined manifest for the campaign alongside the per-configuration
    outputs.

    Returns non-zero if any configuration scored ``fail`` on a threshold
    requirement.  A requirement that was not evaluated is not a failure and is
    not counted as one; it is reported in the per-configuration table, which is
    where ``docs/architecture.md`` says an unevaluated requirement belongs.

    ``strict`` refuses a dirty working tree.  A campaign whose own configuration
    sets ``run.strict_provenance`` is treated as though ``--strict`` had been
    given, because that flag exists to mark a campaign whose output is destined
    for the dissertation.
    """
    import numpy as np

    from tss.config import load_campaign, load_yaml, resolve_path
    from tss.l5_assessment.report import to_dict, write_report
    from tss.pipeline import Pipeline, build_tiers
    from tss.provenance import Manifest, check_clean, check_not_pinned

    out_stream = stream if stream is not None else sys.stdout

    loaded = load_campaign(campaign, overrides)
    config = loaded.config
    publication = bool(config.get("run", {}).get("strict_provenance", False))
    try:
        check_clean(strict=strict or publication)
    except RuntimeError as exc:
        print(str(exc), file=out_stream)
        return 5

    out_dir = Path(out) if out is not None else results_root() / loaded.name / _timestamp()
    try:
        check_not_pinned(out_dir)
    except RuntimeError as exc:
        print(str(exc), file=out_stream)
        return 7
    out_dir.mkdir(parents=True, exist_ok=True)

    # Every layer but L2 is the same for every configuration.  L2 is the
    # instrument, and the instrument differs by configuration (antenna length,
    # receive channels), so it is built per configuration from the instrument
    # file.  The pipeline's generator depends only on the seed and the
    # configuration name, so a pipeline per configuration draws the same noise
    # one shared pipeline would.
    shared = build_tiers({k: v for k, v in loaded.tiers.items() if k != "l2"})
    keep = bool(config.get("run", {}).get("keep_intermediates", True))
    described: dict[str, Any] = {}
    # WP4 Phase 1: the clutter generator, on unless the configuration's
    # ``clutter`` block turns it off (``--set clutter.enabled=false``).
    from tss.l1_propagation.clutter import ClutterGenerator

    clutter = ClutterGenerator.from_config(config.get("clutter"))

    sweep, sweep_notes = sweep_from_config(config, out_stream)
    alt_m, freq_hz = campaign_grids(config)
    epoch = str(config.get("epoch", "2026-01-01T12:00:00Z"))

    outputs: list[Path] = []
    failures: dict[str, list[str]] = {}
    summaries: dict[str, Any] = {}

    for name in loaded.configurations:
        configuration = load_yaml(resolve_path(name, subdir="configurations"))
        pipeline = Pipeline(
            {**shared, "l2": build_instrument(loaded.tiers["l2"], config, configuration)},
            seed=loaded.seed,
            keep_intermediates=keep,
            clutter=clutter,
            uncertainty=config.get("uncertainty"),
            peak=config.get("peak"),
            depletion=config.get("depletion"),
        )
        described[name] = pipeline.describe()
        result = pipeline.run_configuration(
            name,
            platform=platform_for(configuration, epoch),
            sweep=sweep,
            freq_hz=freq_hz,
            alt_m=alt_m,
            epoch=epoch,
        )
        assessment = result.assessment
        if assessment is None:
            failures[name] = ["the pipeline returned no assessment"]
            continue

        text_path, json_path = write_report(assessment, out_dir, stem=name)
        outputs.extend([text_path, json_path])

        if result.ionogram is not None:
            npz = out_dir / f"{name}_ionogram.npz"
            np.savez_compressed(
                npz,
                freq_hz=result.ionogram.freq_hz,
                virtual_range_m=result.ionogram.virtual_range_m,
                snr_db=result.ionogram.snr_db,
                modes=np.asarray([str(m) for m in result.ionogram.modes]),
            )
            outputs.append(npz)

        record = to_dict(assessment)
        summaries[name] = {
            "summary": record["summary"],
            "timing_s": result.timing_s,
            "source": assessment.source,
            # Which optional hooks the run found (code review F5): a missing one
            # leaves requirements not evaluated, and this says why.
            "hooks": result.flags.get("hooks"),
        }
        failed = sorted(
            rid for rid, entry in assessment.requirements.items()
            if entry.get("verdict") == "fail"
        )
        if failed:
            failures[name] = failed

        counts = record["summary"]
        print(
            f"  {name:28s} {counts['goal']} goal, {counts['threshold']} threshold, "
            f"{counts['fail']} fail, {counts['not_evaluated']} not evaluated",
            file=out_stream,
        )

    tiers_record = dict(next(iter(described.values()))) if described else {}
    tiers_record["l2_by_configuration"] = {n: d.get("l2") for n, d in described.items()}
    tiers_record.update(sweep_notes)
    manifest = Manifest(
        study=f"campaign/{loaded.name}",
        configuration=", ".join(loaded.configurations),
        config=dict(config),
        tiers=tiers_record,
        seed=loaded.seed,
        notes=(
            f"Campaign {loaded.name} from {loaded.source}.  "
            f"{len(loaded.configurations)} configuration(s), "
            f"{freq_hz.size} sounding frequencies, {alt_m.size} altitudes."
            + _unmatched_text(loaded.unmatched_overrides, out_stream)
        ),
    )

    campaign_json = out_dir / "campaign.json"
    campaign_json.write_text(
        json.dumps(
            {
                "campaign": loaded.name,
                "configurations": list(loaded.configurations),
                "per_configuration": summaries,
                "failures": failures,
            },
            indent=2,
            default=str,
        ),
        encoding="utf-8",
    )
    outputs.append(campaign_json)
    manifest.outputs = [str(p) for p in outputs]
    manifest.write(out_dir)

    print(f"campaign {loaded.name} wrote to {out_dir}", file=out_stream)
    if failures:
        for name, ids in sorted(failures.items()):
            print(f"  {name}: failed {', '.join(ids)}", file=out_stream)
        return 1
    return 0


# Importing the study modules registers them.  Each one is numpy-only at module
# scope; pandas, scipy, matplotlib, docx and openpyxl are imported inside the
# functions that need them, so `import tss.studies` stays cheap.
from tss.studies import (  # noqa: E402,F401
    antenna_scale,
    aoa_options,
    c3_verify,
    chartier_fig2_vertical,
    data_volume,
    field_aligned_verify,
    field_inversion,
    fmcw_acceptance,
    franklin_maclean_check,
    isis1_retrieval,
    isis_validation,
    isr_echo_census,
    isr_no_echo,
    leakage_budget,
    leakage_receive_chain,
    leakage_residual,
    link_budget,
    min_frequency,
    oblique_a2,
    oblique_a3,
    oblique_a5,
    oblique_b2,
    ox_jump_sort,
    reference_echo,
    route_one,
    route_one_multifreq,
    route_one_tilt_map,
    route_two,
    route_two_network,
    sky_noise,
    sky_noise_bracket,
    sw03_mislabel,
    topside_bottomside_link,
    topside_bottomside_link_isr,
    topside_bottomside_link_sim,
    topside_bottomside_link_tec,
    trade_space,
    transcription,
    wp2_p1_iri3d_lateral,
    wp2_raytrace_v2,
    wp4_campaign,
    wp4_dispersion,
    wp5_campaign,
    wp5_cross_track,
    wp5_halo_fading,
    wp5_ins09,
    wp5_multifreq,
    wp5_null_scan,
    wp5_route_one,
    wp5_route_two,
    wp5_route_two_facets,
    wp5_route_two_parameter,
    wp5_route_two_walls,
    wp5_route_two_walls_exit,
    wp5_sheet,
    wp5_tilt_map,
    wp5_tilt_orbit,
    wp5_wideband,
    wp6_bias,
    wp6_budget,
    wp6_campaign,
    wp6_coverage,
    wp6_depletion,
    wp6_f0,
    wp6_f0_threshold,
    wp6_f4_stage_b,
    wp6_field_error,
    wp6_field_model_budget,
    wp6_first_lamina,
    wp6_first_lamina_budget,
    wp6_late_start,
    wp6_low_start,
    wp6_mc,
    wp6_p4_lateral,
    wp6_peak,
    wp6_scaled_f2,
    wp6_sigma_calibration,
    wp6_start_fix,
    wp6_start_unseen,
    wp6_tilt_sweep,
    wp6_uncertainty,
    wp9_bench,
    wp12_akr_availability,
    wp12_band_edge_working,
    wp12_isis_noise_bands,
    wp12_wind_sky_floor,
    zawdie_absorption,
    zawdie_absorption_field,
)
