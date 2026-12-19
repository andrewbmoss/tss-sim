"""Code review M-10: thresholds written into code agree with ``requirements.yaml``.

``docs/requirements-traceability.md`` says no threshold is written into a tier,
a study or a figure script.  A few are, because a module constant is read at
import and the study pins its result.  This test ties each such copy to the
requirement file, so a threshold that moves in a new SRM revision (G4 may move
SCI-23 or MIS-10) fails here until the copy is updated on purpose, with the
pinned results it affects named.
"""

from __future__ import annotations

import importlib

import pytest

from tss.requirements import load_requirements

#: (module, attribute, requirement ID, "threshold" or "goal", relative tolerance)
COPIES = (
    ("tss.l2_instrument.leakage", "INS23_THRESHOLD_DB", "INS-23", "threshold", 0.0),
    ("tss.l2_instrument.leakage", "INS24_MARGIN_DB", "INS-24", "threshold", 0.0),
    ("tss.l2_instrument.oscillator", "INS26_ALLAN_THRESHOLD", "INS-26", "threshold", 0.0),
    ("tss.l2_instrument.oscillator", "INS26_ALLAN_GOAL", "INS-26", "goal", 0.0),
    # route_one derives its threshold as 2 * 10 * sqrt(0.75) / c, 0.4 per cent under 5.8e-8.
    ("tss.studies.route_one", "INS26_THRESHOLD", "INS-26", "threshold", 0.005),
    ("tss.studies.route_one", "INS26_GOAL", "INS-26", "goal", 0.0),
    ("tss.studies.wp5_route_two_walls", "THRESHOLD_MPS", "SCI-23", "threshold", 0.0),
    ("tss.studies.wp5_route_two_walls", "GOAL_MPS", "SCI-23", "goal", 0.0),
    ("tss.studies.route_two_network", "THRESH_DRIFT", "SCI-23", "threshold", 0.0),
    ("tss.studies.route_two_network", "GOAL_DRIFT", "SCI-23", "goal", 0.0),
    ("tss.studies.wp6_first_lamina", "SCI05_THRESHOLD", "SCI-05", "threshold", 0.0),
    ("tss.studies.wp6_first_lamina", "SCI07_THRESHOLD_M", "SCI-07", "threshold", 0.0),
    ("tss.studies.wp6_low_start", "SCI05_LIMIT", "SCI-05", "threshold", 0.0),
    ("tss.studies.wp6_low_start", "SCI07_LIMIT_M", "SCI-07", "threshold", 0.0),
    ("tss.studies.wp6_start_fix", "SCI05_LIMIT", "SCI-05", "threshold", 0.0),
    ("tss.studies.wp6_start_fix", "SCI07_LIMIT_M", "SCI-07", "threshold", 0.0),
    ("tss.studies.min_frequency", "INS01A_THRESHOLD_HZ", "INS-01a", "threshold", 0.0),
    ("tss.studies.reference_echo", "INS11_DR_DB", "INS-11", "threshold", 0.0),
    ("tss.studies.leakage_receive_chain", "INS11_DR_DB", "INS-11", "threshold", 0.0),
    ("tss.l2_instrument.reference_echo", "INS10_SNR_DB", "INS-10", "threshold", 0.0),
    ("tss.studies.leakage_budget", "INS10_SNR_DB", "INS-10", "threshold", 0.0),
    ("tss.studies.leakage_budget", "INS24_MARGIN_DB", "INS-24", "threshold", 0.0),
    ("tss.studies.leakage_residual", "INS24_MARGIN_DB", "INS-24", "threshold", 0.0),
)

#: (module, attribute, requirement ID): a ``{"goal": g, "threshold": t}`` mapping.
MAPPINGS = (
    ("tss.studies.aoa_options", "SCI15", "SCI-15"),
    ("tss.studies.field_aligned_verify", "SCI15", "SCI-15"),
    ("tss.studies.route_one_tilt_map", "SCI15", "SCI-15"),
)


@pytest.fixture(scope="module")
def requirements():
    return load_requirements()


@pytest.mark.parametrize("module,attribute,rid,which,rel", COPIES)
def test_a_threshold_written_in_code_matches_the_requirement_file(
    requirements, module, attribute, rid, which, rel
):
    value = getattr(importlib.import_module(module), attribute)
    expected = getattr(requirements[rid], which)
    assert value == pytest.approx(expected, rel=rel, abs=0.0), (
        f"{module}.{attribute} is {value!r} but {rid} {which} in requirements.yaml is {expected!r}; "
        "update the copy, and the pinned results that used it, on purpose"
    )


@pytest.mark.parametrize("module,attribute,rid", MAPPINGS)
def test_a_goal_and_threshold_pair_written_in_code_matches(requirements, module, attribute, rid):
    pair = getattr(importlib.import_module(module), attribute)
    assert pair["threshold"] == requirements[rid].threshold
    assert pair["goal"] == requirements[rid].goal


def test_the_ins02_crossovers_follow_the_requirement_laws(requirements):
    """INS-02 is ``min(f, 150 kHz / 0.05)`` for the threshold and ``/ 0.025`` for the goal."""
    from tss.l5_assessment.scoring import INS02_GOAL_STEP_CROSSOVER_HZ, INS02_STEP_CROSSOVER_HZ

    req = requirements["INS-02"]
    assert INS02_STEP_CROSSOVER_HZ == pytest.approx(150.0e3 / req.threshold)
    assert INS02_GOAL_STEP_CROSSOVER_HZ == pytest.approx(150.0e3 / req.goal)


def test_mis10_window_is_the_one_route_two_was_checked_against(requirements):
    """MIS-10 is not scored, so its window is only in the text of the requirement file.

    ``route_two.MIS10_DT_S`` is 4.4 minutes, the lower edge before the Rev H
    amendment of 2026-12-18 (now 6.6 to 10 minutes).  The pinned route_two
    geometry uses it.  When the MIS-10 window changes again, this fails so that
    the study, its pinned results and the Technical Volume table that cites them
    are reviewed together.
    """
    from tss.studies.route_two import MIS10_DT_S

    reason = requirements.not_scored_records()["MIS-10"]["reason"]
    assert "6.6 to 10 minutes" in " ".join(reason.split()), (
        "the MIS-10 window changed in requirements.yaml; review route_two.MIS10_DT_S"
    )
    assert MIS10_DT_S == 264.0
