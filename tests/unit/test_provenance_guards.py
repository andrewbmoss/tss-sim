"""Code review H-01 and M-01: the guards that keep a cited run reproducible.

``--strict`` must refuse when the git state is unknown, not only when the tree
is dirty, and a run must never write into a pinned folder of ``data/reference``.
"""

from __future__ import annotations

import shutil
import subprocess

import pytest

from tss.provenance import check_clean, check_not_pinned, git_state

needs_git = pytest.mark.skipif(shutil.which("git") is None, reason="git is not on PATH")


def _git(repo, *args):
    subprocess.run(
        ["git", "-c", "user.name=t", "-c", "user.email=t@example.invalid", *args],
        cwd=repo, check=True, capture_output=True,
    )


def _repo(tmp_path):
    repo = tmp_path / "repo"
    repo.mkdir()
    _git(repo, "init", "-q")
    (repo / "a.txt").write_text("one\n")
    _git(repo, "add", "a.txt")
    _git(repo, "commit", "-q", "-m", "first")
    return repo


@needs_git
def test_strict_refuses_when_the_tree_is_not_a_git_working_tree(tmp_path):
    bare = tmp_path / "not_a_repo"
    bare.mkdir()
    assert git_state(bare)["dirty"] is None
    with pytest.raises(RuntimeError, match="git state"):
        check_clean(bare, strict=True)
    check_clean(bare, strict=False)


def test_strict_refuses_when_git_is_not_on_the_path(tmp_path, monkeypatch):
    def boom(*a, **k):
        raise FileNotFoundError("git")

    monkeypatch.setattr(subprocess, "check_output", boom)
    state = git_state(tmp_path)
    assert state["commit"] is None and state["dirty"] is None
    with pytest.raises(RuntimeError, match="git state"):
        check_clean(tmp_path, strict=True)


@needs_git
def test_strict_passes_a_clean_tree_and_refuses_a_dirty_one(tmp_path):
    repo = _repo(tmp_path)
    assert git_state(repo)["dirty"] is False
    check_clean(repo, strict=True)
    (repo / "a.txt").write_text("two\n")
    with pytest.raises(RuntimeError, match="dirty"):
        check_clean(repo, strict=True)
    check_clean(repo, strict=False)


@needs_git
def test_dirty_files_keep_their_whole_names(tmp_path):
    """``git status --porcelain`` starts with a space for an unstaged edit."""
    repo = _repo(tmp_path)
    (repo / "a.txt").write_text("two\n")
    (repo / "new.txt").write_text("x\n")
    assert sorted(git_state(repo)["dirty_files"]) == ["a.txt", "new.txt"]


def _tree(tmp_path):
    reference = tmp_path / "data" / "reference"
    (reference / "pinned").mkdir(parents=True)
    (reference / "pinned" / "manifest.json").write_text("{}")
    (reference / "empty").mkdir()
    return tmp_path


def test_a_pinned_folder_is_never_a_run_directory(tmp_path):
    root = _tree(tmp_path)
    for target in ("pinned", "pinned/sub", "pinned/new_file_dir"):
        with pytest.raises(RuntimeError, match="pinned"):
            check_not_pinned(root / "data" / "reference" / target, repo=root)
    with pytest.raises(RuntimeError, match="pinned"):
        check_not_pinned(root / "data" / "reference", repo=root)


def test_a_new_folder_and_the_results_folder_are_allowed(tmp_path):
    root = _tree(tmp_path)
    check_not_pinned(root / "data" / "reference" / "a_new_pin", repo=root)
    check_not_pinned(root / "data" / "reference" / "empty", repo=root)
    check_not_pinned(root / "results" / "x" / "20261219", repo=root)
    check_not_pinned(root / "data" / "other", repo=root)


def test_the_study_driver_refuses_an_out_inside_a_pin(tmp_path, capsys):
    from tss.config import repo_root
    from tss.studies import STUDIES, run_study

    reference = repo_root() / "data" / "reference"
    pins = sorted(p for p in reference.iterdir() if p.is_dir() and any(p.iterdir()))
    if not pins or not STUDIES:
        pytest.skip("no pinned reference result in this checkout")
    name = sorted(STUDIES)[0]
    before = sorted(p.name for p in pins[0].iterdir())
    assert run_study(name, out=pins[0]) == 7
    assert sorted(p.name for p in pins[0].iterdir()) == before
