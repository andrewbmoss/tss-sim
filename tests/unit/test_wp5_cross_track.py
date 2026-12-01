"""WP5 P4 step A2: the study ``wp5_cross_track``, the cross-track null at signal level.

The layout is the plan's (``Plans/WP5_P4_plan.md`` in the Dissertation, step A2): three plasma
facets at 0, 0.1, 0.3, 1 and 3 degrees of cross-track tilt, alone and with 0.5 degrees along
track, noise free and at the link SNR.  These tests run single small jobs; the study takes hours.
"""

from __future__ import annotations

import math

import pytest

from tss.studies import STUDIES
from tss.studies import wp5_cross_track as X
from tss.studies import wp5_route_one as W


def test_the_study_is_registered():
    assert STUDIES["wp5_cross_track"].status == "implemented"


def test_the_default_layout_is_the_planned_one():
    s = X.settings({})
    work = X.jobs(s)
    cases = len(s.points) * len(s.along_deg) * len(s.cross_deg)
    assert (len(s.points), s.along_deg, s.cross_deg) == (3, (0.0, 0.5), (0.0, 0.1, 0.3, 1.0, 3.0))
    count = {b: sum(j.block == b for j in work) for b in X.BLOCKS}
    assert count == {"free": cases, "link": cases * s.seeds}
    assert len({j.job_id for j in work}) == len(work)
    assert s.levels == ("link",) and s.tau_c_s == (None,)


def test_unknown_keys_are_refused():
    with pytest.raises(ValueError, match="unknown wp5_cross_track keys"):
        X.settings({"wp5_cross_track": {"nonsense": 1}})


def test_the_scene_id_round_trips():
    sid = X.scene_id(5.0, 0.5, 0.5, 0.3)
    assert X.parse_scene_id(sid) == (5.0, 0.5, 0.5, 0.3)
    assert len({X.scene_id(5.0, 0.5, a, c) for a in (0.0, 0.5) for c in (0.0, 0.1, 0.3)}) == 6
    with pytest.raises(ValueError, match="not a wp5_cross_track scene"):
        X.parse_scene_id("T_plasma_5MHz_mu0.5_t0_v25")


def test_the_setup_is_a_three_dimensional_plate_with_the_cross_track_tilt():
    from tss.registry import build

    setup = X.setup(5.0, 0.5, 0.5, 1.0)
    assert setup.facet["cross_tilt_deg"] == 1.0 and setup.facet["tilt_deg"] == 0.5
    assert setup.facet["width_m"] == setup.facet["length_m"] == 2.0e3
    assert setup.l1_kwargs["plate_model"] == "3d" and setup.scene_id == X.scene_id(5.0, 0.5, 0.5, 1.0)
    tier = build("l1", "facet", facets=[setup.facet], **setup.l1_kwargs)
    assert tier.plate_model == "3d" and tier.facets
    # The along-track bias law is the along-track tilt's alone.
    assert X.setup(5.0, 0.5, 0.5, 0.0).bias_mps == pytest.approx(setup.bias_mps)
    assert X.setup(5.0, 0.5, 0.0, 1.0).bias_mps == 0.0


# --- the table builder, on synthetic rows ---------------------------------------------------


def _row(sid: str, err: float, *, level="link", est="joint_fading", formed=True, slope=1.0, flags="", seed=0):
    return {"scene_id": sid, "level_db": level, "estimator": est, "formed": formed, "facet_echo": True,
            "err_mps": err if formed else math.nan, "slope_ratio": slope if formed else math.nan,
            "flags": flags, "seed": seed, "tau_c_s": math.nan, "snr_db": 10.0}


def test_the_table_gives_the_shift_per_degree_and_the_ratio_to_the_along_track_sensitivity():
    rows = []
    for a, c, err in ((0.0, 0.0, 0.0), (0.5, 0.0, -5.0), (0.0, 1.0, 0.1), (0.0, 3.0, 0.3), (0.5, 1.0, -4.9)):
        rows.append(_row(X.scene_id(5.0, 0.5, a, c), err, level="none"))
    table = X.cross_table(rows)
    by = {(t["along_deg"], t["cross_deg"]): t for t in table}
    assert by[(0.0, 1.0)]["shift_mps"] == pytest.approx(0.1)
    assert by[(0.0, 1.0)]["shift_per_deg_mps"] == pytest.approx(0.1)
    assert by[(0.0, 3.0)]["shift_per_deg_mps"] == pytest.approx(0.1)
    assert by[(0.0, 1.0)]["along_sensitivity_mps_per_deg"] == pytest.approx(-10.0)
    assert by[(0.0, 1.0)]["sensitivity_ratio"] == pytest.approx(-0.01)
    assert by[(0.5, 1.0)]["shift_mps"] == pytest.approx(0.1)  # relative to its own zero cross-track case
    assert (0.0, 0.0) in by and by[(0.0, 0.0)]["shift_mps"] == 0.0


def test_the_table_counts_availability_slope_ratio_declines_and_gives_a_standard_error():
    base, tilted = X.scene_id(5.0, 0.5, 0.0, 0.0), X.scene_id(5.0, 0.5, 0.0, 1.0)
    rows = [_row(base, e, seed=i) for i, e in enumerate((1.0, -1.0, 1.0, -1.0))]
    rows += [_row(tilted, e, seed=i, slope=0.9, flags="DECLINED: extended reflector" if i == 0 else "")
             for i, e in enumerate((3.0, 1.0, 3.0, 1.0))]
    rows += [_row(tilted, math.nan, formed=False, seed=9)]
    table = {(t["along_deg"], t["cross_deg"]): t for t in X.cross_table(rows)}
    t = table[(0.0, 1.0)]
    assert t["n"] == 5 and t["formed"] == 4 and t["availability"] == pytest.approx(0.8)
    assert t["mean_err_mps"] == pytest.approx(2.0) and t["shift_mps"] == pytest.approx(2.0)
    assert t["slope_ratio_mean"] == pytest.approx(0.9) and t["declined_share"] == pytest.approx(0.2)
    sd = math.sqrt(4.0 / 3.0)  # sample SD of (3, 1, 3, 1) and of (1, -1, 1, -1)
    assert t["shift_se_mps"] == pytest.approx(math.sqrt(sd**2 / 4 + sd**2 / 4))
    assert math.isnan(table[(0.0, 0.0)]["shift_se_mps"]) or table[(0.0, 0.0)]["shift_mps"] == 0.0


@pytest.mark.slow
def test_a_three_dimensional_plate_without_cross_track_tilt_reads_what_the_two_dimensional_plate_reads():
    """The flat limit, noise free, at 3 MHz (a coarse plate): the drift error agrees within 0.05 m/s."""
    import dataclasses

    from tss.l3_signal.drift import DriftProcessing

    def err(setup):
        got = W._straight(setup)
        prod = DriftProcessing(prior=W._prior("plasma"), estimator="joint_fading").process_sequence(got["base"])
        k = got["sweep"].k_f_hz_per_s
        j = W._facet_echo(prod, 2.0 * k * float(prod.products["range_beat_m"][0]) / W.C_LIGHT, k)
        assert j is not None
        return float(prod.products["drift_mps"][j]) - 25.0

    three = X.setup(3.0, 0.5, 0.0, 0.0)
    two = dataclasses.replace(three, l1_kwargs={}, facet={k: v for k, v in three.facet.items()
                                                          if k not in ("width_m", "cross_tilt_deg")})
    assert abs(err(three) - err(two)) < 0.05
