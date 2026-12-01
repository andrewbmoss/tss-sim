"""WP5 P4 step A1: the study ``wp5_tilt_map``, the tilt map at signal level.

The layout is the plan's (``Plans/WP5_P4_plan.md`` in the Dissertation, step A1): the 11
points of TV Table ``c3tiltallow`` at zero tilt for sigma and availability, and tilted
facets at the link SNR for the bias law.  These tests run single small jobs; the study
itself takes hours.
"""

from __future__ import annotations

import csv
import gzip
import math
from pathlib import Path

import numpy as np
import pytest

from tss.studies import STUDIES
from tss.studies import route_one_tilt_map as TM
from tss.studies import wp5_route_one as W
from tss.studies import wp5_tilt_map as T

FAST_POINT = (10.0, 0.8)


def test_the_study_is_registered():
    assert STUDIES["wp5_tilt_map"].status == "implemented"


def test_the_points_are_the_rows_of_tv_table_c3tiltallow_with_mu_f_0p2_taken_at_0p25():
    assert T.POINTS == ((3.0, 0.8), (3.0, 0.5), (3.0, 0.25), (5.0, 0.8), (5.0, 0.5), (5.0, 0.25),
                        (10.0, 0.8), (10.0, 0.5), (10.0, 0.25), (20.0, 0.8), (20.0, 0.5))


def test_every_point_and_tilt_builds_a_facet_the_plate_model_accepts():
    """mu_f = 0.2 is inside the plate model's guard (mu^2 > 0.05); the points must clear it at every tilt."""
    from tss.registry import build

    for f, m in T.POINTS:
        for a in (0.0, 3.0):
            setup = W.scene_setup(T.scene(f, m, a))
            tier = build("l1", "facet", facets=[setup.facet], **setup.l1_kwargs)
            assert tier.facets and setup.t_s.size > 20


def test_the_default_layout_is_the_planned_one():
    s = T.settings({})
    work = T.jobs(s)
    count = {b: sum(j.block == b for j in work) for b in T.BLOCKS}
    assert count == {"sigma": 11 * 4 * 100, "tilt": 11 * 3 * 2 * 50}
    assert len({j.job_id for j in work}) == len(work)
    assert s.levels == (10.0, "link") and s.tilt_levels == ("link",)
    assert s.tau_c_s == (None, 0.1, 0.5, 1.0) and s.tilt_tau_c_s == (None, 0.5)
    assert s.tilts_deg == (0.3, 1.0, 3.0) and s.estimators == W.ESTIMATORS
    assert s.oscillator_main == W.Settings().oscillator_main


def test_unknown_keys_are_refused():
    with pytest.raises(ValueError, match="unknown wp5_tilt_map keys"):
        T.settings({"wp5_tilt_map": {"nonsense": 1}})


def test_the_scene_of_a_point_is_a_plasma_facet_at_the_reference_profile():
    sc = T.scene(5.0, 0.5, 1.0)
    assert sc.group == "T_tilt_map" and sc.echo_class_truth == "compact_facet"
    assert sc.medium == "plasma" and sc.f_mhz == 5.0 and sc.mu_facet == 0.5
    assert sc.tilt_deg == 1.0 and sc.drift_mps == 25.0 and sc.plate_m == 2.0e3
    assert T.scene(5.0, 0.5, 1.0).scene_id == sc.scene_id != T.scene(5.0, 0.5, 0.0).scene_id
    assert T.parse_scene_id(sc.scene_id) == (5.0, 0.5, 1.0)


@pytest.mark.parametrize("f_mhz, mu_f, tilt", [(10.0, 0.8, 1.0), (3.0, 0.5, 0.3), (5.0, 0.25, 1.0)])
def test_the_setup_carries_the_bias_law(f_mhz, mu_f, tilt):
    """The predicted bias of the setup is TV's v_s mu_f sin(a) / mu_sat (signed: the drift reads low)."""
    setup = W.scene_setup(T.scene(f_mhz, mu_f, tilt))
    prof = TM.PROFILES["ref_1p5MHz"]
    mu_s = float(np.sqrt(prof.mu_squared(f_mhz * 1e6, 0.0)))
    assert abs(setup.bias_mps) == pytest.approx(TM.tilt_bias_mps(tilt, mu_f, mu_s), rel=0.01)
    assert setup.truth_mps == 25.0


def test_a_tilted_facet_reads_the_bias_noise_free():
    """The map point through L1 and the bare receiver, no noise: error over predicted bias within 1 %."""
    from tss.l3_signal.drift import DriftProcessing

    sc = T.scene(*FAST_POINT, 1.0)
    got = W._straight(W.scene_setup(sc))
    prod = DriftProcessing(prior=W._prior("plasma"), estimator="joint_fading").process_sequence(got["base"])
    j = W._facet_echo(prod, 2.0 * got["sweep"].k_f_hz_per_s * float(prod.products["range_beat_m"][0]) / W.C_LIGHT,
                      got["sweep"].k_f_hz_per_s)
    assert j is not None
    err = float(prod.products["drift_mps"][j]) - 25.0
    assert err / got["setup"].bias_mps == pytest.approx(1.0, abs=0.01)


def test_a_job_has_the_study_s_rows_and_names_its_block():
    s = T.settings({"wp5_tilt_map": {"estimators": ["joint_fading"], "levels": ["link"], "tau_c_s": [None]}})
    key = T.scene(*FAST_POINT, 0.0).scene_id
    cache = {key: T.prepare(key, s)}
    rows = T.run_job(T.Job("sigma", key, 0, tau_c_s=None), s, cache)
    assert rows and all(r["block"] == "sigma" for r in rows)
    assert {r["scene_id"] for r in rows} == {key} and {r["estimator"] for r in rows} == {"joint_fading"}
    assert {r["level_db"] for r in rows} == {"link"}
    assert set(rows[0]) == set(W.ROW_FIELDS)


# --- the table builder, on synthetic rows --------------------------------------------------


def _row(scene_id: str, err: float, formed: bool = True, **extra) -> dict:
    base = {"block": "sigma", "scene_id": scene_id, "group": "T_tilt_map",
            "echo_class_truth": "compact_facet", "medium": "plasma", "f_mhz": 5.0, "level_db": "link",
            "tau_c_s": math.nan, "oscillator": "threshold", "halo": "none", "halo_ratio": math.nan,
            "h_assumed_km": math.nan, "seed": 0, "estimator": "joint_fading", "echo_id": "e0",
            "facet_echo": True, "detected": True, "formed": formed, "echo_class": "compact_facet",
            "truth_mps": 25.0, "bias_mps": 0.0, "drift_mps": 25.0 + err if formed else math.nan,
            "err_mps": err if formed else math.nan, "param_err_mps": math.nan, "drift_sigma_mps": 1.0,
            "drift_pinned_mps": math.nan, "slope_ratio": 1.0, "peak_contrast": 10.0,
            "far_power_over_noise": 1.0, "edge_power_over_noise": 1.0, "tau_c_fit_s": math.nan,
            "snr_db": 30.0, "range_m": 5e5, "blanked_fraction": 0.1, "n_sweeps": 200, "w_s": 1.0,
            "p_group_m": 5e5, "mu_sat": 0.9537, "flags": ""}
    return {**base, **extra}


def test_the_allowance_is_the_parameter_level_formula_fed_with_the_measured_sigma():
    for lin in (False, True):
        got = T.allowance_deg(50.0, 7.0, mu_f=0.5, mu_sat=0.9537, linear=lin)
        assert got == pytest.approx(TM.tilt_allowance_deg(50.0, 7.0, 0.5, 0.9537, linear=lin))
    assert T.allowance_deg(50.0, 60.0, mu_f=0.5, mu_sat=0.9537, linear=True) == 0.0
    assert math.isnan(T.allowance_deg(50.0, math.nan, mu_f=0.5, mu_sat=0.9537, linear=False))


def test_sigma_with_and_without_the_outliers_and_the_68th_percentile():
    sid = T.scene(5.0, 0.5, 0.0).scene_id
    errs = [1.0, -1.0, 2.0, -2.0, 1.0, -1.0, 2.0, -2.0, 1.0, 300.0]  # one outlier
    stats = T.sigma_stats([_row(sid, e) for e in errs], bound_mps=2.0)
    assert stats["n"] == 10 and stats["formed"] == 10 and stats["availability"] == 1.0
    assert stats["rms_mps"] == pytest.approx(math.sqrt(np.mean(np.square(errs))))
    assert stats["outlier_share"] == pytest.approx(0.1)
    assert stats["rms_inlier_mps"] == pytest.approx(math.sqrt(np.mean(np.square(errs[:-1]))))
    assert stats["p68_abs_mps"] == pytest.approx(float(np.percentile(np.abs(errs), 68)))


def test_availability_counts_the_echoes_that_did_not_form():
    sid = T.scene(5.0, 0.5, 0.0).scene_id
    rows = [_row(sid, 1.0)] * 3 + [_row(sid, math.nan, formed=False)] * 7
    stats = T.sigma_stats(rows, bound_mps=2.0)
    assert stats["availability"] == pytest.approx(0.3) and stats["formed"] == 3 and stats["n"] == 10
    assert math.isnan(T.sigma_stats([_row(sid, math.nan, formed=False)] * 4, bound_mps=2.0)["rms_mps"])


def test_the_tilt_check_compares_the_measured_error_with_bias_in_quadrature_with_sigma():
    sid0, sid1 = T.scene(5.0, 0.5, 0.0).scene_id, T.scene(5.0, 0.5, 1.0).scene_id
    pred = 25.0  # stand-in bias
    r0 = [_row(sid0, e) for e in (3.0, -3.0, 3.0, -3.0)]
    r1 = [_row(sid1, -pred + e, bias_mps=-pred) for e in (3.0, -3.0, 3.0, -3.0)]
    check = T.tilt_check(r0 + r1)
    assert len(check) == 1
    c = check[0]
    assert c["tilt_deg"] == 1.0 and c["mean_err_over_bias"] == pytest.approx(1.0)
    assert c["rms_mps"] == pytest.approx(math.hypot(pred, 3.0))
    assert c["predicted_rms_mps"] == pytest.approx(math.hypot(pred, 3.0))


# --- the two checks against the pinned references (step A1) -------------------------------------

REFERENCE = Path(__file__).resolve().parents[2] / "data" / "reference"


def _reference_rows(folder: str, name: str, scene_id: str) -> dict[str, list[dict]]:
    """Link-level, no-fading facet rows of one scene of a pinned echo file, by estimator."""
    out: dict[str, list[dict]] = {}
    with gzip.open(REFERENCE / folder / name, "rt", encoding="utf-8", newline="") as fh:
        for r in csv.DictReader(fh):
            if (r["scene_id"] == scene_id and r["facet_echo"] == "True" and r["level_db"] == "link"
                    and r["tau_c_s"] == "nan" and r["oscillator"] == "threshold" and r["halo"] == "none"
                    and r["block"] in ("monte_carlo", "sigma")):
                out.setdefault(r["estimator"], []).append(r)
    return out


def _stats(rows: list[dict]) -> tuple[int, float, float]:
    formed = [r for r in rows if r["formed"] == "True"]
    err = np.array([float(r["err_mps"]) for r in formed])
    sig = [float(r["drift_sigma_mps"]) for r in formed if r["drift_sigma_mps"] != "nan"]
    return len(formed), float(np.sqrt(np.mean(err**2))), float(np.median(sig)) if sig else math.nan


@pytest.mark.parametrize("env, point", [("5MHz_mu0.5", "5MHz_mu0.5"), ("10MHz_mu0.8", "10MHz_mu0.8")])
def test_the_zero_tilt_rows_reproduce_the_m3_rows_at_5_and_10_mhz(env, point):
    """The tilt map's untilted scene is M3's (``A_plasma_..._x0_v25``): same window, same bounds, same scatter.

    The M3 reference compared is ``wp5_route_one_follow`` (the following gate, the drift tier's default
    since 2026-11-28, as the tilt map runs it).  The seeds draw other noise, so the check is statistical:
    the formed counts agree, the Cramer-Rao bound agrees within 3 %, and the RMS within 25 % (the
    sampling error of an RMS over 100 draws is about 7 %).  At 3 MHz the same holds within about 10 %.
    """
    m3 = _reference_rows("wp5_route_one_follow", "wp5_route_one_echoes.csv.gz", f"A_plasma_{env}_x0_v25")
    tm = _reference_rows("wp5_tilt_map", "wp5_tilt_map_echoes.csv.gz", f"T_plasma_{point}_t0_v25")
    assert set(m3) == set(tm) == {"pinned", "joint", "joint_fading"}
    for est in m3:
        n_m3, rms_m3, sig_m3 = _stats(m3[est])
        n_tm, rms_tm, sig_tm = _stats(tm[est])
        assert (n_m3, n_tm) == (100, 100)
        assert rms_tm == pytest.approx(rms_m3, rel=0.25)
        if est != "pinned":
            assert sig_tm == pytest.approx(sig_m3, rel=0.03)


def test_the_table_builder_reproduces_tab_c3tiltallow_s_parameter_level_budget():
    """``allowance_deg`` fed with ``route_one_tilt_map_credit``'s sigma columns gives that study's allowances."""
    path = REFERENCE / "route_one_tilt_map_credit" / "route_one_tilt_map_grid.csv"
    with open(path, encoding="utf-8", newline="") as fh:
        rows = list(csv.DictReader(line for line in fh if not line.startswith("#")))
    assert len(rows) > 100
    checked = 0
    for r in rows:
        for lim_name, lim in (("goal", 50.0), ("thr", 100.0)):
            for comb, lin in (("rss", False), ("lin", True)):
                for case in ("none", "fading"):
                    got = T.allowance_deg(lim, float(r[f"sigma_{case}_mps"]), mu_f=float(r["mu_facet"]),
                                          mu_sat=float(r["mu_sat"]), linear=lin)
                    assert got == pytest.approx(float(r[f"allow_{lim_name}_{comb}_{case}_deg"]), abs=1e-4, nan_ok=True)
                    checked += 1
    assert checked == len(rows) * 8
