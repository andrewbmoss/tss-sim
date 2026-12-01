"""WP5 P4 step A1, orbit spot checks: the study ``wp5_tilt_orbit`` and the orbit tilt parameter.

The study runs a few jobs on three orbit scenes; these tests run no job.  The noise-free orbit
read is checked on one scene (marked slow).
"""

from __future__ import annotations

import math

import pytest

from tss.studies import STUDIES
from tss.studies import wp5_route_one as W
from tss.studies import wp5_tilt_orbit as O


def test_the_study_is_registered():
    assert STUDIES["wp5_tilt_orbit"].status == "implemented"


def test_the_default_layout():
    s = O.settings({})
    work = O.jobs(s)
    assert len(work) == len(s.environments) * len(s.tilts_deg) * len(s.tau_c_s) * s.seeds
    assert len({j.job_id for j in work}) == len(work)
    assert s.tilts_deg == (1.0,) and s.levels == ("link",)
    assert {j.scene_id for j in work} == {O.scene_id(e, 1.0) for e in s.environments}


def test_unknown_keys_and_environments_are_refused():
    with pytest.raises(ValueError, match="unknown wp5_tilt_orbit keys"):
        O.settings({"wp5_tilt_orbit": {"nonsense": 1}})
    with pytest.raises(ValueError, match="unknown orbit environments"):
        O.settings({"wp5_tilt_orbit": {"environments": ["nope"]}})


def test_the_orbit_key_round_trips_and_zero_tilt_is_the_m3_name():
    assert W.orbit_key("plasma_5MHz_mu0.5") == "plasma_5MHz_mu0.5"
    assert W.orbit_key("plasma_5MHz_mu0.5", 1.0) == "plasma_5MHz_mu0.5_t1"
    for env in W.ORBIT_ENVIRONMENTS:
        for tilt in (0.0, 0.5, 1.0, 3.0):
            assert W.parse_orbit_key(W.orbit_key(env, tilt)) == (env, tilt)
    assert O.scene_id("plasma_5MHz_mu0.5", 0.0) == "O_plasma_5MHz_mu0.5"


def test_zero_tilt_leaves_the_m3_orbit_scene_unchanged_and_tilt_sets_the_bias_law():
    from tss.studies import c3_verify as cv

    env_name = "plasma_5MHz_mu0.5"
    flat = W._orbit(env_name)
    assert flat["setup"].scene_id == "O_" + env_name and flat["setup"].bias_mps == 0.0
    assert "tilt_deg" not in flat["setup"].facet
    tilted = W._orbit(env_name, 1.0)
    env = {e.name: e for e in cv.ENVIRONMENTS}[env_name]
    assert tilted["setup"].facet["tilt_deg"] == 1.0
    assert tilted["setup"].bias_mps == pytest.approx(cv.predicted_tilt_bias_mps(env, math.radians(1.0)))
    assert tilted["setup"].bias_mps != 0.0


def _row(sid, err, *, tau=math.nan, est="joint_fading", formed=True, bias=10.0):
    return {"scene_id": sid, "tau_c_s": tau, "level_db": "link", "estimator": est, "formed": formed,
            "facet_echo": True, "err_mps": err if formed else math.nan, "bias_mps": bias}


def test_the_table_gives_the_error_over_the_bias_and_the_noise_free_ratio():
    sid = O.scene_id("plasma_5MHz_mu0.5", 1.0)
    rows = [_row(sid, e) for e in (8.0, 9.0, 10.0)] + [_row(sid, 0.0, formed=False)]
    table = O.orbit_table(rows, {sid: 9.0})
    assert len(table) == 1
    t = table[0]
    assert (t["environment"], t["tilt_deg"], t["tau_c_s"]) == ("plasma_5MHz_mu0.5", 1.0, "none")
    assert t["n"] == 4 and t["formed"] == 3 and t["availability"] == pytest.approx(0.75)
    assert t["straight_bias_mps"] == pytest.approx(10.0) and t["mean_err_over_bias"] == pytest.approx(0.9)
    assert t["noise_free_over_bias"] == pytest.approx(0.9)


@pytest.mark.slow
def test_the_noise_free_orbit_read_is_within_fifteen_percent_of_the_straight_track_law():
    from tss.l3_signal.drift import DriftProcessing

    got = W._orbit("plasma_5MHz_mu0.5", 1.0)
    prod = DriftProcessing(prior=W._prior("plasma", 200.0e3, "assumed")).process_sequence(got["base"])
    assert len(prod.echo_id)
    import numpy as np

    j = int(np.argmax(prod.flags["detection"]["excess_db"]))
    ratio = (float(prod.products["drift_mps"][j]) - got["setup"].truth_mps) / got["setup"].bias_mps
    assert 0.85 < ratio < 1.0
