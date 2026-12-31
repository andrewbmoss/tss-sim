"""Unit tests for the verification harness.

The harness is tested, not the physics.  What matters is that it reports
honestly: a check whose subject is not written must come back ``not_run`` with
the work package named, a check that could run but for a missing MATLAB must
come back ``skipped``, and neither may ever come back ``pass``.  A harness that
turned an unwritten algorithm into a silent pass would make every verification
report worthless, and it would do so invisibly.

``run_verification`` is also tested for the property that its exit status alone
is not evidence: a run in which nothing ran and nothing failed returns zero, so
the summary line has to say how many checks actually ran.
"""

from __future__ import annotations

import io
import json

import pytest

from tss.verify import (
    LEVELS,
    VERDICTS,
    CheckResult,
    NotRun,
    Skipped,
    registered,
    render_markdown,
    run_all,
    run_level,
    run_verification,
    summarise,
    write_report,
)


def test_all_four_levels_have_registered_checks():
    """A level with no checks is a level that cannot report anything."""
    names = registered()
    assert set(names) == set(LEVELS)
    for level in LEVELS:
        assert names[level], f"{level} has no registered checks"


def test_v1_checks_actually_run_and_pass():
    """The closed-form cases are real checks, not placeholders.

    If none of V1 passed, the harness would be reporting an empty suite as a
    clean one.
    """
    results = run_level("V1")
    verdicts = [r.verdict for r in results]
    assert verdicts.count("pass") >= 8
    assert "fail" not in verdicts


def test_no_check_reports_an_unknown_verdict():
    for records in run_all().values():
        for record in records:
            assert record.verdict in VERDICTS


def test_unwritten_physics_reports_not_run_and_never_pass():
    """The property the whole harness exists for.

    A check with no tier or no study yet must say so, name the work package, and must not
    pass.  The NeQuick 2 comparison has no second topside tier to compare against.
    """
    by_name = {r.name: r for r in run_level("V1") + run_level("V2") + run_level("V3")}
    for name, wp in (
        ("iri2020_vs_nequick2", "WP1"),
    ):
        record = by_name[name]
        assert record.verdict == "not_run"
        assert wp in record.reason



def test_the_v2_raytrace_check_reads_the_pinned_study_and_applies_the_single_rule():
    """The pinned wp2_raytrace_v2 reference is checked in, so the check runs here without MATLAB.

    The rule is Andrew's of 24 December 2026: within one range cell or one A1 frequency step.
    """
    record = {r.name: r for r in run_level("V2")}["analytic_vs_raytrace_group_delay"]
    assert record.verdict == "pass"
    assert record.observed == 1.0 and record.tolerance == 1.0
    assert "disagree on whether there is an echo" in record.detail


def test_the_v3_checks_for_barry_and_poole_read_the_acceptance_pin():
    """WP4 P5 reproduced them, and the pinned study is checked in, so they run without MATLAB.

    Barry's three simulated items are reproduced.  Two of Poole's paper 1 items are
    reproduced with a difference explained (A5a, A6), which is ``partial`` and not ``pass``.
    """
    by_name = {r.name: r for r in run_level("V3")}
    assert by_name["barry_1971_chirp_range_resolution"].verdict == "pass"
    assert by_name["barry_1971_chirp_range_resolution"].observed == 1.0
    poole = by_name["poole_1985_ionogram_formation"]
    assert poole.verdict == "partial"
    assert "A5a" in poole.detail and "A6" in poole.detail
    assert by_name["poole_evans_1985_first_results"].verdict == "pass"


def test_the_v1_and_v2_checks_for_the_chain_the_leakage_and_the_drift_read_their_pins():
    """WP8 P2: four checks that were not_run now read pinned WP3 and WP5 results."""
    v1 = {r.name: r for r in run_level("V1")}
    snr = v1["l2_l3_snr_consistency"]
    assert snr.verdict == "pass"
    assert snr.observed < snr.tolerance == 1.5
    assert {r.name: r for r in run_level("V2")}["linkbudget_vs_sample_receiver"].observed == snr.observed
    leak = v1["leakage_cancellation_meets_ins24"]
    assert leak.verdict == "pass"
    assert leak.observed >= leak.tolerance == 10.0
    assert "Without a canceller" in leak.detail
    drift = v1["c3_estimator_recovers_truth_velocity"]
    assert drift.verdict == "pass"
    assert drift.observed == drift.tolerance
    assert "tilted" in drift.detail


def test_the_franklin_maclean_check_reads_its_pin_and_is_partial():
    """Two measured end points agree by construction; Table I at 2 MHz and the 0.1 MHz guess do not."""
    record = {r.name: r for r in run_level("V3")}["franklin_maclean_1969_sky_noise"]
    assert record.verdict == "partial"
    assert record.observed == 0.6
    assert "Table I, 2 MHz -3.4 dB" in record.detail
    assert "by construction" in record.detail


def test_the_chartier_check_reads_its_pin_and_is_partial():
    """The tier agrees with the independent tracer at every echo; the paper's by-eye readings differ, cause not isolated."""
    record = {r.name: r for r in run_level("V3")}["chartier_2022_propagation"]
    assert record.verdict == "partial"
    assert "3 of 8 items reproduced" in record.detail
    assert "cause not isolated" in record.detail and "explained" not in record.detail
    assert "oblique links not simulated" in record.detail


def test_the_acceptance_verdict_is_partial_for_an_explained_difference_and_fail_for_a_miss():
    from tss.verify.levels import _acceptance_verdict

    ok = {"item": "A1", "outcome": "reproduced"}
    explained = {"item": "A2", "outcome": "difference explained"}
    miss = {"item": "A3", "outcome": "not reproduced"}
    hardware = {"item": "A4", "outcome": "not simulated"}
    assert _acceptance_verdict([ok, hardware], "q")["verdict"] == "pass"
    assert _acceptance_verdict([ok, explained], "q")["verdict"] == "partial"
    assert _acceptance_verdict([ok, explained, miss], "q")["verdict"] == "fail"
    assert _acceptance_verdict([ok, hardware], "q")["observed"] == 1.0
    differs = {"item": "A5", "outcome": "differs, cause not isolated"}
    assert _acceptance_verdict([ok, differs], "q")["verdict"] == "partial"
    assert "cause not isolated" in _acceptance_verdict([ok, differs], "q")["detail"]
    assert _acceptance_verdict([ok, differs, miss], "q")["verdict"] == "fail"


def test_the_v4_isis1_check_reads_the_pinned_retrieval_and_says_what_it_does_not_cover():
    record = {r.name: r for r in run_level("V4")}["isis1_profile_comparison"]
    assert record.verdict == "pass"
    assert "7790 records" in record.detail
    assert "SCI-01" in record.detail


def test_the_v4_peak_check_is_partial_because_hmf2_misses_its_target_on_isis1():
    """The ISIS-1 truth peak is IRI's, and the hmF2 median is 46 km against a 20 km target (SCI-01, an open risk)."""
    record = {r.name: r for r in run_level("V4")}["isis1_peak_comparison"]
    assert record.verdict == "partial"
    assert 20.0 < record.observed < 100.0
    assert "not met" in record.detail and "IRI" in record.detail


def test_the_v4_profile_check_names_the_pin_it_read():
    record = {r.name: r for r in run_level("V4")}["isis1_profile_comparison"]
    assert "Pin: wp6_" in record.detail


def test_every_not_run_and_skipped_check_carries_a_reason():
    """A verdict without a reason gives the reader nothing to act on."""
    for records in run_all().values():
        for record in records:
            if record.verdict in ("not_run", "skipped"):
                assert record.reason, f"{record.level}/{record.name} has no reason"


def test_missing_external_dependency_is_skipped_not_not_run(monkeypatch):
    """The two are different and the difference is the point.

    A skipped check might pass on another machine.  A not-run check will not
    pass anywhere until its work package lands.  Collapsing them would let the
    codebase's real coverage hide behind an absent MATLAB install.

    The MATLAB output is taken away for the test: once ``data/reference/wp8_transcription`` is pinned, or when
    MATLAB has written its working file on this machine, the check runs.
    """
    from tss.studies import transcription as tr

    monkeypatch.setattr(tr, "load_matlab_output", lambda: None)
    by_name = {r.name: r for r in run_level("V2")}
    assert by_name["python_matlab_transcription"].verdict == "skipped"
    assert "MATLAB" in by_name["python_matlab_transcription"].reason


def test_v3_registers_all_five_replications():
    """Barry, Poole, Zawdie, Franklin and MacLean, Chartier."""
    names = registered("V3")["V3"]
    for stem in ("barry", "poole", "zawdie", "franklin", "chartier"):
        assert any(stem in name for name in names), f"no V3 check mentions {stem}"


def test_v4_records_the_permanent_limitation_as_a_check():
    """The archive cannot validate the FMCW half, and the report says so.

    Registering it as a check rather than leaving it in the document means the
    limitation appears in every verification report, where a reader of the
    report will actually see it.
    """
    by_name = {r.name: r for r in run_level("V4")}
    record = by_name["fmcw_half_not_reachable_from_archive"]
    assert record.verdict == "not_run"
    assert "pulse sounders" in record.reason


def test_a_check_that_raises_unexpectedly_is_a_failure_not_a_skip():
    """A crashing check has found something and must not be excused."""
    from tss.verify.levels import _Registration, _run_one

    def _boom():
        raise ZeroDivisionError("division by zero")

    record = _run_one(_Registration(level="V1", name="boom", fn=_boom))
    assert record.verdict == "fail"
    assert "ZeroDivisionError" in record.detail


def test_not_run_and_skipped_are_distinguished_by_exception_type():
    from tss.verify.levels import _Registration, _run_one

    not_run = _run_one(
        _Registration(level="V1", name="a", fn=lambda: (_ for _ in ()).throw(NotRun("WP9: no bench")))
    )
    skipped = _run_one(
        _Registration(level="V1", name="b", fn=lambda: (_ for _ in ()).throw(Skipped("no MATLAB")))
    )
    assert not_run.verdict == "not_run"
    assert skipped.verdict == "skipped"


def test_a_stubs_own_message_becomes_the_reason():
    """A check written against a stub reports the work package automatically.

    It starts passing or failing honestly the moment the algorithm lands, with
    no change to the check.
    """
    from tss.verify.levels import _Registration, _run_one

    def _calls_a_stub():
        from tss.l3_signal import robust_trace_extract

        robust_trace_extract([])

    record = _run_one(_Registration(level="V1", name="stubby", fn=_calls_a_stub))
    assert record.verdict == "not_run"
    assert "WP4" in record.reason


def test_run_verification_returns_zero_exactly_when_nothing_failed():
    """And prints how many checks actually ran, because the status alone is not evidence.

    The Zawdie replication fails against the paper (WP8, 26 December 2026), so the status is nonzero while
    its pin is in place.  The property is that the status follows the verdicts.
    """
    buffer = io.StringIO()
    status = run_verification("all", write=False, stream=buffer)
    output = buffer.getvalue()
    any_failed = any(r.verdict == "fail" for level in LEVELS for r in run_level(level))
    assert (status != 0) == any_failed
    assert "actually ran" in output
    assert "not run" in output


def test_run_verification_rejects_an_unknown_level():
    with pytest.raises(ValueError, match="unknown verification level"):
        run_verification("V9", stream=io.StringIO())


def test_summary_keeps_zero_counts():
    counts = summarise({level: [] for level in LEVELS})
    assert set(counts) == set(VERDICTS)
    assert all(value == 0 for value in counts.values())


def test_report_says_when_it_is_weak():
    """``docs/verification.md`` requires a report with many skips to say so.

    Built from a synthetic result set in which almost nothing ran, so the test
    does not depend on how much of the real suite happens to be written today.
    """
    results = {
        "V1": [CheckResult("V1", "ok", "pass")],
        "V2": [CheckResult("V2", "a", "not_run", reason="WP2")],
        "V3": [CheckResult("V3", "b", "not_run", reason="WP8")],
        "V4": [CheckResult("V4", "c", "skipped", reason="no cache")],
    }
    markdown = render_markdown(results)
    assert "weak report" in markdown
    assert "Only 1 of 4 checks actually ran" in markdown


def test_report_writes_json_and_markdown():
    """Both renderings land under the given directory and the JSON parses."""
    import tempfile
    from pathlib import Path

    results = run_all()
    with tempfile.TemporaryDirectory() as directory:
        json_path, md_path = write_report(results, directory)
        assert json_path.exists() and md_path.exists()
        payload = json.loads(json_path.read_text(encoding="utf-8"))
        assert set(payload["levels"]) == set(LEVELS)
        assert payload["total_checks"] == sum(len(v) for v in results.values())
        assert "Verification report" in Path(md_path).read_text(encoding="utf-8")


def test_report_lists_every_registered_check():
    """Nothing is omitted for brevity.  The report is the full registry."""
    results = run_all()
    markdown = render_markdown(results)
    for _level, names in registered().items():
        for name in names:
            assert f"`{name}`" in markdown


def test_the_zawdie_check_reads_its_pin_when_there_is_one_and_never_passes_a_missing_one():
    """Before the pin exists the check is not_run; after it, the verdict follows the pinned items and names the pin."""
    from tss.config import repo_root

    record = {r.name: r for r in run_level("V3")}["zawdie_2017_hf_absorption"]
    if (repo_root() / "data" / "reference" / "wp8_zawdie_absorption" / "zawdie_absorption.json").is_file():
        assert record.verdict in ("pass", "partial", "fail")
        assert "wp8_zawdie_absorption" in record.detail
    else:
        assert record.verdict == "not_run"


def test_the_zawdie_check_reports_the_field_result_beside_the_field_free_verdict():
    from tss.verify.levels import _v3_zawdie_2017

    out = _v3_zawdie_2017()
    assert out["verdict"] == "fail"          # the verdict stays on the field-free pin
    assert "wp8_zawdie_absorption_field" in out["detail"]
    assert "day total 29.0 dB" in out["detail"]
