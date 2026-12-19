"""Code review F13: a study that raises unexpectedly still leaves a manifest.

Before the fix only ``NotImplementedError`` (exit 2) and ``StudyInputMissing``
(exit 3) were caught; anything else escaped :func:`tss.studies.run_study` and left
a run directory with partial outputs and no manifest saying what happened.
"""

from __future__ import annotations

import io
import json

import pytest

from tss.studies import STUDIES, StudyResult, register_study, run_study

_NAME = "_test_raises_unexpectedly"


@pytest.fixture
def failing_study():
    @register_study(_NAME, description="raises after writing one file", work_packages=["WP0"],
                    status="implemented")
    def _run(out_dir, *, config, manifest):
        (out_dir / "partial.csv").write_text("a,b\n1,2\n", encoding="utf-8")
        raise ZeroDivisionError("the denominator was empty")

    yield _NAME
    STUDIES.pop(_NAME, None)


def test_an_unexpected_exception_returns_exit_6(failing_study, tmp_path):
    out = io.StringIO()
    assert run_study(failing_study, out=tmp_path / "run", stream=out) == 6
    text = out.getvalue()
    assert "ZeroDivisionError" in text and "the denominator was empty" in text
    assert "manifest.json" in text


def test_the_failed_run_still_writes_a_manifest_with_the_error(failing_study, tmp_path):
    run_dir = tmp_path / "run"
    run_study(failing_study, out=run_dir, stream=io.StringIO())
    data = json.loads((run_dir / "manifest.json").read_text())
    assert data["error"]["type"] == "ZeroDivisionError"
    assert data["error"]["message"] == "the denominator was empty"
    assert "Traceback" in data["error"]["traceback"]
    assert any(p.endswith("partial.csv") for p in data["outputs"])


def test_a_failed_run_does_not_move_the_latest_pointer(failing_study, tmp_path):
    run_dir = tmp_path / "run"
    run_study(failing_study, out=run_dir, stream=io.StringIO())
    assert not (run_dir / "latest.json").exists()
    assert not (run_dir / "summary.md").exists()


def test_a_successful_run_records_no_error(tmp_path):
    @register_study("_test_succeeds", description="ok", work_packages=["WP0"], status="implemented")
    def _run(out_dir, *, config, manifest):
        return StudyResult(summary="fine")

    try:
        assert run_study("_test_succeeds", out=tmp_path / "ok", stream=io.StringIO()) == 0
        data = json.loads((tmp_path / "ok" / "manifest.json").read_text())
        assert data["error"] is None
    finally:
        STUDIES.pop("_test_succeeds", None)


def test_a_study_that_reports_a_failed_result_records_it_and_keeps_the_pointer(tmp_path):
    """Code review M-09: exit code 1 from a study sets ``manifest.error`` and leaves ``latest.json`` alone."""
    @register_study("_test_reports_failure", description="jobs failed", work_packages=["WP0"],
                    status="implemented")
    def _run(out_dir, *, config, manifest):
        return StudyResult(summary="2 of 9 jobs failed", metrics={"n_failed": 2}, exit_code=1)

    run_dir = tmp_path / "run"
    try:
        out = io.StringIO()
        assert run_study("_test_reports_failure", out=run_dir, stream=out) == 1
        assert "latest.json was not moved" in out.getvalue()
        data = json.loads((run_dir / "manifest.json").read_text())
        assert data["error"]["type"] == "StudyReportedFailure"
        assert data["error"]["metrics"] == {"n_failed": 2}
        assert not (run_dir / "latest.json").exists()
    finally:
        STUDIES.pop("_test_reports_failure", None)


def test_a_misspelt_set_key_is_reported_and_recorded(tmp_path):
    """Code review M-05: ``--set`` on a key the defaults lack warns and reaches the manifest notes."""
    @register_study("_test_override", description="ok", work_packages=["WP0"], status="implemented")
    def _run(out_dir, *, config, manifest):
        return StudyResult(summary="fine")

    try:
        out = io.StringIO()
        code = run_study("_test_override", out=tmp_path / "run", overrides=["no_such_block.k=1", "seed=3"],
                         stream=out)
        assert code == 0
        assert "no_such_block.k" in out.getvalue() and "seed" not in out.getvalue().split("warning:")[1].split("\n")[0]
        notes = json.loads((tmp_path / "run" / "manifest.json").read_text())["notes"]
        assert "no_such_block.k (no key 'no_such_block')" in notes
    finally:
        STUDIES.pop("_test_override", None)
