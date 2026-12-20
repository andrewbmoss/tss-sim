"""Layer: studies
WP: WP5
Claims: C3
Status: implemented
Requirements: none

The small pieces every resumable, parallel study repeats: an atomic JSON write, a pickle built once,
and the key that says whether parts from an earlier run may be reused.  They were copied into eight
studies (code review L-05); the studies keep their own job and part names and use these.
"""

from __future__ import annotations

import json
import os
import pickle
from collections.abc import Callable, Mapping
from pathlib import Path
from typing import Any

__all__ = ["write_json", "save_pickle_once", "resume_key", "record_seeds"]


def write_json(path: Path, value: Any) -> None:
    """Write ``value`` as JSON through a temporary file, so a stopped run leaves no half-written part."""
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(value), encoding="utf-8")
    os.replace(tmp, path)


def save_pickle_once(path: Path, build: Callable[[], Any]) -> None:
    """Pickle ``build()`` to ``path`` unless it is there already (atomic; a worker may be restarted)."""
    if not path.exists():
        tmp = path.with_suffix(".tmp")
        tmp.write_bytes(pickle.dumps(build()))
        os.replace(tmp, path)


def resume_key() -> str:
    """The commit, with a hash of the uncommitted changes when the tree is dirty (see ``provenance``)."""
    from tss.provenance import resume_key as _key

    return _key()


def record_seeds(manifest: Any, *sources: Mapping[str, Any]) -> None:
    """Record every integer or list-of-integer entry with ``seed`` in its key into ``manifest.seeds``.

    ``sources`` are the mappings a study works from (its settings as a dict, or a result with a
    ``settings`` or ``options`` entry, which is read as well).  A key the study recorded itself is
    kept (code review L-06).
    """
    for src in sources:
        for part in (src, src.get("settings"), src.get("options")):
            if not isinstance(part, Mapping):
                continue
            for key, value in part.items():
                if "seed" in str(key).lower() and not isinstance(value, bool) and isinstance(value, (int, list, tuple)):
                    manifest.seeds.setdefault(str(key), list(value) if isinstance(value, tuple) else value)
