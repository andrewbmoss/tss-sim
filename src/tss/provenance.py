"""Layer: support
WP: WP0
Claims: none
Status: implemented
Requirements: none

Run manifests.

The proposal promises that every figure is regenerable from a stored
configuration by the same driver that produces the corresponding table.  That
promise is only worth anything if each result carries enough information to
reproduce it, so every run writes a manifest next to its outputs.

A manifest records the git commit, whether the working tree was dirty, the
resolved configuration and its hash, the tier implementations selected, the RNG
seed, the package versions, and the external data files consumed with their
checksums.  A result whose manifest says the tree was dirty is a result that
cannot be reproduced, and :func:`check_clean` exists so a campaign intended for
publication can refuse to run in that state.
"""

from __future__ import annotations

import getpass
import hashlib
import json
import platform
import socket
import subprocess
import sys
from collections.abc import Mapping
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

__all__ = [
    "Manifest", "check_clean", "check_not_pinned", "config_hash", "file_digest", "git_state",
]


def config_hash(config: Mapping[str, Any]) -> str:
    """Stable SHA-256 over a configuration mapping."""
    blob = json.dumps(config, sort_keys=True, default=str).encode("utf-8")
    return hashlib.sha256(blob).hexdigest()


def file_digest(path: str | Path, chunk: int = 1 << 20) -> str:
    """SHA-256 of a file, for recording which external data a run consumed."""
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        while block := fh.read(chunk):
            h.update(block)
    return h.hexdigest()


def git_state(repo: str | Path | None = None) -> dict[str, Any]:
    """Return the commit, branch and dirty flag, or a reason they are unknown."""
    cwd = str(repo) if repo is not None else str(Path(__file__).resolve().parents[2])
    def _run(*args: str, strip: bool = True) -> str | None:
        try:
            out = subprocess.check_output(
                ["git", *args], cwd=cwd, stderr=subprocess.DEVNULL, text=True
            )
        except (OSError, subprocess.CalledProcessError):
            return None
        # ``git status --porcelain`` lines start with a status column that can
        # be a space, so only the trailing end may be stripped there.
        return out.strip() if strip else out.rstrip()

    commit = _run("rev-parse", "HEAD")
    if commit is None:
        return {"commit": None, "branch": None, "dirty": None,
                "note": "not a git working tree, or git is not on PATH"}
    status = _run("status", "--porcelain", strip=False)
    if status is None:
        # The commit is known but the tree state is not.  This must not read
        # as clean, so ``dirty`` is None and ``check_clean`` refuses it.
        return {"commit": commit, "branch": _run("rev-parse", "--abbrev-ref", "HEAD"),
                "dirty": None, "dirty_files": [],
                "note": "git status failed, so whether the tree is clean is unknown"}
    return {
        "commit": commit,
        "branch": _run("rev-parse", "--abbrev-ref", "HEAD"),
        "dirty": bool(status),
        "dirty_files": [line[3:] for line in status.splitlines()][:50],
    }


def resume_key(repo: str | Path | None = None) -> str:
    """What a resumable study compares before it reuses parts from an earlier run.

    The commit on a clean tree, so the key of a pinned (strict, clean) run is the commit alone,
    as it always was.  On a dirty tree the key adds a short hash of the uncommitted diff and the
    names of the dirty files, so an exploratory run resumed after an edit does not reuse parts
    made by the older code (code review L-05).  ``"None"`` where git is not available, as before.
    """
    import hashlib

    state = git_state(repo)
    commit = str(state.get("commit"))
    if state.get("commit") is None or (not state.get("dirty") and state.get("dirty") is not None):
        return commit
    cwd = str(repo) if repo is not None else str(Path(__file__).resolve().parents[2])
    try:
        diff = subprocess.check_output(["git", "diff", "HEAD"], cwd=cwd, stderr=subprocess.DEVNULL)
    except (OSError, subprocess.CalledProcessError):
        diff = b"unreadable"
    names = "\n".join(sorted(state.get("dirty_files") or [])).encode()
    return f"{commit}+dirty:{hashlib.sha1(diff + b'|' + names).hexdigest()[:12]}"


@dataclass
class Manifest:
    """Everything needed to reproduce one run.

    ``seed`` is the campaign seed, ``config["seed"]``, from which the pipeline
    derives its generators.  ``seeds`` holds every other seed a study draws
    from, by role (for instance ``{"leakage": 0, "receive": [1, 2, 3]}``).  A
    study that seeds a generator itself names the seed as a module constant or
    an option and records it here, so the manifest alone reproduces the run
    (code review F9).

    ``error`` is ``None`` for a run that finished.  A study that raised an
    unexpected exception still gets a manifest, with ``error`` holding the
    exception's type, message and traceback (code review F13).
    """

    study: str
    configuration: str = ""
    config: Mapping[str, Any] = field(default_factory=dict)
    tiers: Mapping[str, Any] = field(default_factory=dict)
    seed: int | None = None
    seeds: dict[str, Any] = field(default_factory=dict)
    inputs: list[dict[str, str]] = field(default_factory=list)
    outputs: list[str] = field(default_factory=list)
    notes: str = ""
    error: dict[str, str] | None = None

    created_utc: str = field(
        default_factory=lambda: datetime.now(timezone.utc).isoformat(timespec="seconds")
    )
    git: Mapping[str, Any] = field(default_factory=git_state)
    environment: Mapping[str, Any] = field(
        default_factory=lambda: {
            "python": sys.version.split()[0],
            "platform": platform.platform(),
            "host": socket.gethostname(),
            "user": getpass.getuser(),
        }
    )

    def add_input(self, path: str | Path, role: str = "") -> None:
        """Record an external data file and its checksum."""
        p = Path(path)
        self.inputs.append(
            {"path": str(p), "role": role,
             "sha256": file_digest(p) if p.is_file() else "",
             "bytes": str(p.stat().st_size) if p.is_file() else ""}
        )

    def write(self, directory: str | Path, filename: str = "manifest.json") -> Path:
        """Write the manifest as JSON and return the path."""
        directory = Path(directory)
        directory.mkdir(parents=True, exist_ok=True)
        payload = asdict(self)
        payload["config_sha256"] = config_hash(self.config)
        out = directory / filename
        out.write_text(json.dumps(payload, indent=2, sort_keys=True, default=str))
        return out


def check_clean(repo: str | Path | None = None, *, strict: bool = True) -> None:
    """Raise if the working tree is dirty, or if its state cannot be determined.

    Campaigns whose output is destined for the dissertation call this with
    ``strict=True``.  Exploratory runs pass ``strict=False`` and get a manifest
    that honestly records the tree as dirty.  A strict run also refuses when git
    is not on the path, the code is not in a working tree (an installed copy) or
    ``git status`` fails, because the manifest would then record no commit and
    could not be reproduced.
    """
    state = git_state(repo)
    if not strict:
        return
    if state.get("dirty") is None:
        reason = state.get("note") or "the git state could not be read"
        raise RuntimeError(
            "refusing to run a publication campaign without a known git state; "
            f"{reason}"
        )
    if state.get("dirty"):
        files = ", ".join(state.get("dirty_files", [])[:5])
        raise RuntimeError(
            "refusing to run a publication campaign from a dirty working tree; "
            f"uncommitted: {files}"
        )


def check_not_pinned(out_dir: str | Path, repo: str | Path | None = None) -> None:
    """Raise if ``out_dir`` is, or is inside, a pinned reference result.

    The results in ``data/reference/`` are checked in and pinned, and a run
    must not write into one (tss-sim CLAUDE.md rule 3).  A rerun goes to a new
    folder.  A folder under ``data/reference/`` that does not exist yet is a new
    pin and is allowed.  A top-level folder there that holds anything, whether
    tracked by git or not, is a pin, and so is ``data/reference`` itself.
    """
    root = Path(repo) if repo is not None else Path(__file__).resolve().parents[2]
    reference = (root / "data" / "reference").resolve()
    target = Path(out_dir).resolve()
    if target != reference and reference not in target.parents:
        return
    if target == reference:
        pin = reference
    else:
        pin = reference / target.relative_to(reference).parts[0]
    if pin.is_dir() and any(pin.iterdir()):
        raise RuntimeError(
            f"refusing to write into the pinned reference result {pin.relative_to(root).as_posix()}; "
            "a rerun goes to a new folder (tss-sim CLAUDE.md, rule 3)"
        )
