"""Code review M-07: every module's metadata block is complete and cites requirements that exist.

``CONTRIBUTING.md`` says the docstring of every module opens with a block of
``Layer``, ``WP``, ``Claims``, ``Status`` and ``Requirements``.  A requirement
that was renumbered in the SRM (``INS-01`` became ``INS-01a`` and ``INS-01b`` in
Rev G) and not in the code leaves the traceability from file to requirement
silently stale, which this test catches.
"""

from __future__ import annotations

import ast
import re
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[2]
SRC = ROOT / "src" / "tss"
FIELDS = ("Layer", "WP", "Claims", "Status", "Requirements")
#: First word of ``Status``; anything after it is a note.
STATUSES = {"implemented", "partial", "stub", "superseded"}
REQUIREMENT_ID = re.compile(r"\b(?:SCI|INS|MIS|SW)-\d+[a-z]?\b")


def _catalogue_ids() -> set[str]:
    text = (ROOT / "config" / "requirements" / "srm_catalog.yaml").read_text(encoding="utf-8")
    data = yaml.safe_load(text)
    return set(data["requirements"]) if "requirements" in data else {k for k in data if REQUIREMENT_ID.fullmatch(str(k))}


def _blocks() -> list[tuple[str, dict[str, str]]]:
    out = []
    for path in sorted(SRC.rglob("*.py")):
        doc = ast.get_docstring(ast.parse(path.read_text(encoding="utf-8")))
        found: dict[str, str] = {}
        for line in (doc or "").splitlines():
            m = re.match(r"(Layer|WP|Claims|Status|Requirements):\s*(.*)$", line)
            if m and m.group(1) not in found:
                found[m.group(1)] = m.group(2).strip()
        out.append((path.relative_to(SRC).as_posix(), found))
    return out


BLOCKS = _blocks()
#: Package markers with no content of their own.
EXEMPT = {"__init__.py"}


@pytest.mark.parametrize("name,block", [b for b in BLOCKS if b[0] not in EXEMPT], ids=lambda v: v if isinstance(v, str) else "")
def test_the_metadata_block_is_complete(name, block):
    missing = [f for f in FIELDS if f not in block]
    assert not missing, f"{name}: the metadata block lacks {missing}"
    first = re.split(r"[\s,;.(]+", block["Status"].strip().lower())[0]
    assert first in STATUSES, f"{name}: Status {block['Status']!r} does not start with one of {sorted(STATUSES)}"


def test_every_cited_requirement_exists_in_the_catalogue():
    ids = _catalogue_ids()
    assert ids, "the catalogue holds no requirement ids"
    bad = {}
    for name, block in BLOCKS:
        for rid in REQUIREMENT_ID.findall(block.get("Requirements", "")):
            if rid not in ids:
                bad.setdefault(name, []).append(rid)
    assert not bad, f"requirement ids that are not in srm_catalog.yaml: {bad}"
