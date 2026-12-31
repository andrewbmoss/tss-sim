"""Layer: L2
WP: WP8
Claims: C1
Status: implemented
Requirements: INS-10

The Python half of the V2 transcription check: the fixtures are current, the comparison finds a difference that is put
in, and a MATLAB output that equals the reference agrees.  The MATLAB half needs MATLAB and runs on the PC.
"""

from __future__ import annotations

import copy
import json

import pytest

from tss.studies import transcription as tr


@pytest.fixture(scope="module")
def reference():
    cases = tr.build_cases()
    return cases, json.loads(json.dumps(tr.evaluate_reference(cases)))


def test_the_checked_in_fixtures_match_the_reference(reference) -> None:
    """Changing the reference without regenerating the fixtures is a defect (docs/matlab-python-bridge.md)."""
    cases, ref = reference
    paths = tr.repo_paths()
    assert json.loads(paths["cases"].read_text(encoding="utf-8")) == json.loads(json.dumps(cases))
    # Not an exact equality: the fixture was written on another machine, and numpy's maths library differs from this
    # one in the last bit or two of some floats.  The comparison is the one made against MATLAB, at the same RTOL.
    assert tr.fixture_is_current(json.loads(paths["python"].read_text(encoding="utf-8")), ref)


def test_a_matlab_output_equal_to_the_reference_agrees_everywhere(reference) -> None:
    _, ref = reference
    rows = tr.compare(ref, tr.as_matlab_output(ref))
    assert rows and all(r["outcome"] == "agrees" for r in rows)


def test_a_difference_of_one_part_in_a_billion_is_found_and_named(reference) -> None:
    _, ref = reference
    bad = tr.as_matlab_output(copy.deepcopy(ref))
    bad["link"]["feed_loss_3db"]["sys_temp_k"][4] *= 1.0 + 1.0e-9
    rows = {r["quantity"]: r for r in tr.compare(ref, bad)}
    assert rows["link[feed_loss_3db].system_temperature_k"] is not None
    assert tr.summarise(list(rows.values()))["differ"] == 1
    assert rows["link[feed_loss_3db].system_temperature_k"]["outcome"] == "differs"


def test_a_nan_on_one_side_only_is_a_difference(reference) -> None:
    _, ref = reference
    bad = tr.as_matlab_output(copy.deepcopy(ref))
    bad["link"]["reference"]["snr_db"][5] = None
    assert any(r["outcome"] == "differs" and r["nan_mismatch"] for r in tr.compare(ref, bad))


def test_a_changed_status_is_a_difference(reference) -> None:
    _, ref = reference
    bad = tr.as_matlab_output(copy.deepcopy(ref))
    bad["link"]["reference"]["status"][0] = "ok" if ref["link"]["reference"]["status"][0] != "ok" else "penetrates"
    assert any(r["quantity"] == "link[reference].status" and r["outcome"] == "differs" for r in tr.compare(ref, bad))


def test_the_cases_reach_every_status_and_a_feed_loss(reference) -> None:
    _, ref = reference
    statuses = {s for block in ref["link"].values() for s in block["status"]}
    assert statuses == {"ok", "evanescent", "penetrates"}
    assert any(c["cfg"]["feed_loss_db"] < 0 for c in tr.build_cases()["link"])


def test_a_float_that_differs_in_the_last_bit_is_current_and_a_changed_reference_is_not(reference) -> None:
    _, ref = reference
    noisy = copy.deepcopy(ref)
    noisy["link"]["reference"]["snr_db"][5] *= 1.0 + 1.0e-15
    assert tr.fixture_is_current(noisy, ref)
    changed = copy.deepcopy(ref)
    changed["link"]["reference"]["snr_db"][5] += 0.01
    assert not tr.fixture_is_current(changed, ref)
