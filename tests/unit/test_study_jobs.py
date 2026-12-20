"""The shared pieces of the resumable studies (code review L-05)."""

from __future__ import annotations

import json
import pickle
import subprocess

from tss.provenance import resume_key
from tss.studies import jobs


def _git(repo, *args):
    subprocess.run(["git", *args], cwd=repo, check=True, capture_output=True,
                   env={"GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@example.invalid",
                        "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@example.invalid", "PATH": "/usr/bin:/bin"})


def test_the_resume_key_is_the_commit_on_a_clean_tree_and_changes_with_an_edit(tmp_path):
    _git(tmp_path, "init", "-q")
    f = tmp_path / "a.txt"
    f.write_text("one\n")
    _git(tmp_path, "add", "a.txt")
    _git(tmp_path, "commit", "-q", "-m", "first")
    commit = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=tmp_path, text=True).strip()
    assert resume_key(tmp_path) == commit
    f.write_text("two\n")
    k1 = resume_key(tmp_path)
    assert k1.startswith(commit + "+dirty:") and k1 == resume_key(tmp_path), "the same edit gives the same key"
    f.write_text("three\n")
    assert resume_key(tmp_path) != k1, "a further edit gives another key, so old parts are not reused"


def test_the_resume_key_outside_a_repository_is_none_as_before(tmp_path):
    assert resume_key(tmp_path / "nowhere") == "None"


def test_write_json_and_save_pickle_once_are_atomic_and_build_once(tmp_path):
    jobs.write_json(tmp_path / "p.json", {"a": [1, 2]})
    assert json.loads((tmp_path / "p.json").read_text()) == {"a": [1, 2]}
    assert not list(tmp_path.glob("*.tmp"))
    calls = []
    path = tmp_path / "c.pkl"
    for _ in range(2):
        jobs.save_pickle_once(path, lambda: calls.append(1) or {"x": 3})
    assert calls == [1] and pickle.loads(path.read_bytes()) == {"x": 3}
