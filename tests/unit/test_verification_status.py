"""The verification status file covers the catalogue and its outputs are current.

``config/requirements/verification_status.yaml`` is hand-written, one entry per
requirement of the catalogue.  These tests hold three things: every catalogue ID
has an entry and no other ID does; every status is in the vocabulary; and the
generated Markdown table is the one the file would produce now, so the table in
``docs/verification-status.md`` cannot drift from the file.
"""

from __future__ import annotations

import importlib.util

import pytest
import yaml

from tss.config import repo_root

REPO = repo_root()
STATUS = REPO / "config" / "requirements" / "verification_status.yaml"
CATALOG = REPO / "config" / "requirements" / "srm_catalog.yaml"
SCRIPT = REPO / "scripts" / "make_verification_table.py"


def _load(path):
    return yaml.safe_load(path.read_text(encoding="utf-8"))


def _script():
    spec = importlib.util.spec_from_file_location("make_verification_table", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_every_catalogue_requirement_has_a_status_and_nothing_else_does():
    catalog = _load(CATALOG)["requirements"]
    status = _load(STATUS)["requirements"]
    assert sorted(set(catalog) - set(status)) == []
    assert sorted(set(status) - set(catalog)) == []


def test_every_status_is_in_the_vocabulary_and_every_entry_is_complete():
    doc = _load(STATUS)
    vocabulary = set(doc["vocabulary"])
    for rid, entry in doc["requirements"].items():
        assert entry["status"] in vocabulary, rid
        for key in ("route", "evidence", "open"):
            assert isinstance(entry[key], str), (rid, key)
        assert entry["route"].strip(), rid
        # An entry that says something is open or partial must say what.
        if entry["status"] in ("partial", "open", "outside"):
            assert entry["open"].strip(), rid


def test_the_catalogue_revision_is_the_one_audited():
    assert _load(STATUS)["revision"] == _load(CATALOG)["revision"]


def test_the_markdown_table_is_current():
    module = _script()
    catalog, status, vocabulary = module.load()
    expected = module.render_markdown(catalog, status, vocabulary)
    assert (REPO / "docs" / "verification-status.md").read_text(encoding="utf-8") == expected


def test_the_latex_escaping_covers_the_characters_the_file_uses():
    module = _script()
    assert module._tex("wp6_p6c & 50 % of #1") == r"wp6\_\allowbreak{}p6c \& 50 \% of \#1"


def test_a_section_pointer_becomes_a_reference():
    module = _script()
    assert module._tex("see (TV sec:wp7c3).") == r"see (Section~\ref{sec:wp7c3})."


@pytest.mark.parametrize("status", ["verified", "partial", "through", "open", "declared", "outside"])
def test_the_script_labels_every_status(status):
    module = _script()
    assert status in module.LABEL and status in module.MEANING
