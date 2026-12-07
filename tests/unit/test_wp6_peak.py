"""The ``wp6_peak`` study (WP6 Phase 2): its registration, its per-run columns and the re-estimation from stored inputs.

The chain itself is exercised by ``test_peak_pipeline`` (slow); here a run's objects are built by hand so the
columns and the stored inputs are held to what the peak step produced.
"""

from __future__ import annotations

import json
from types import SimpleNamespace

import numpy as np
import pytest

from tss.constants import plasma_frequency
from tss.interfaces import DensityProfile, Ionogram, IonosphereState
from tss.l0_ionosphere.chapman import chapman_density
from tss.l4_retrieval.peak import attach_peak
from tss.studies import STUDIES
from tss.studies import wp6_peak as wp

NM, HM, HP = 1.2e12, 300.0e3, 120.0e3


def _res(*, with_cov: bool = True):
    alt = np.linspace(HM + 59.0e3, 550.0e3, 40)
    sig = np.full(40, 220.0)
    prof = DensityProfile(alt_m=alt, ne=chapman_density(alt, NM, HM, HP), alt_sigma_m=sig,
                          alt_cov_m2=np.diag(sig**2) if with_cov else None,
                          flags={"magnetoionic": True, "alt_sigma_total_m": np.full(40, 400.0).tolist(),
                                 "uncertainty": {"sigma_terms_m": {"f0": np.full(40, 150.0).tolist()}}})
    f = np.linspace(0.5e6, 12.0e6, 120)
    tracker = {"cusp": {"fo_hz": float(plasma_frequency(NM)) * 1.004, "rms_m": 300.0, "a_m": 0.0, "b_m": 1.0, "n": 8, "n_dropped": 1},
               "ground": {"fo_from_ground_hz": float(plasma_frequency(NM)) * 0.99}}
    ion = Ionogram(freq_hz=f, virtual_range_m=np.full((120, 2), np.nan), snr_db=np.full((120, 2), np.nan), modes=("O", "X"),
                   flags={"tracker": tracker})
    ta = np.arange(90.0e3, 2.0e6, 2.0e3)
    truth = IonosphereState(alt_m=ta, ne=chapman_density(ta, NM, HM, HP), lat_deg=40.0, lon_deg=0.0, epoch="x", source="t",
                            extra={"plasma_scale_height_km": HP / 1e3})
    return SimpleNamespace(retrieved=attach_peak(prof, ion), truth=truth, ionogram=ion)


def test_the_study_is_registered_for_wp6_and_sci_01():
    s = STUDIES["wp6_peak"]
    assert s.work_packages == ("WP6",) and "SCI-01" in s.requirements and s.status == "implemented"


def test_a_run_row_carries_the_truth_the_estimate_and_the_l5_numbers():
    row = wp.peak_row(_res())
    assert row["peak_status"] == "estimated" and row["peak_source"] == "cusp"
    assert row["hmf2_true_m"] == pytest.approx(HM, abs=2.0e3) and row["nmf2_true"] == pytest.approx(NM, rel=1e-3)
    assert row["hmf2_error_m"] == pytest.approx(row["hmf2_est_m"] - row["hmf2_true_m"])
    assert row["nmf2_error_fractional"] == pytest.approx(row["nmf2_est"] / row["nmf2_true"] - 1.0)
    assert row["fo_cusp_hz"] / row["fo_true_hz"] == pytest.approx(1.004, rel=1e-6) and row["cusp_n_dropped"] == 1.0
    assert row["coverage_gap_m"] == pytest.approx(59.0e3, abs=2.1e3) and row["peak_estimate_delivered"] is True
    assert row["scale_height_true_m"] == pytest.approx(HP)


def test_the_stored_inputs_redo_the_estimate_exactly():
    res = _res()
    inp = wp.peak_inputs(res, "chapman:x:1:on")
    json.dumps(inp)
    again = wp.reestimate(inp)
    first = res.retrieved.flags["peak"]
    for k in ("nmf2", "hmf2_m", "scale_height_m", "hmf2_sigma_m", "nmf2_sigma"):
        assert again[k] == pytest.approx(first[k], rel=1e-9)
    assert len(inp["alt_m"]) == 24 and np.asarray(inp["alt_cov_m2"]).shape == (24, 24)
    assert inp["truth"]["hmf2_m"] == pytest.approx(HM, abs=2.0e3)


def test_other_settings_can_be_tried_on_the_stored_inputs():
    inp = wp.peak_inputs(_res(), "x")
    ground = wp.reestimate(inp, fo_source="ground")
    assert ground["source"] == "ground" and ground["nmf2"] == pytest.approx(NM, rel=0.03)
    assert ground["flags"]["nmf2_fo"] == pytest.approx(NM * 0.99**2, rel=1e-6)
    assert wp.reestimate(inp, model="parabolic")["flags"]["model"] == "parabolic"
    assert wp.reestimate(inp, n_fit=8)["flags"]["n_fit"] == 8


def test_the_exit_verdict_reads_the_two_medians_against_the_plan_targets():
    rows = [{"peak_status": "estimated", "hmf2_error_m": e, "nmf2_error_fractional": n, "hmf2_zscore": 0.5, "nmf2_zscore": 0.5,
             "hmf2_sigma_m": 5e3, "nmf2_sigma": 1e10, "nmf2_est": 1e12, "coverage_gap_m": 30e3, "gap_scale_heights": 0.3,
             "peak_scale_height_error_fractional": 0.0, "peak_source": "cusp", "fo_disagree": False, "large_gap": False}
            for e, n in ((5.0e3, 0.02), (-15.0e3, -0.05), (30.0e3, 0.2))]
    v = wp.exit_verdict(rows)
    assert v["hmf2_abs_median_m"] == pytest.approx(15.0e3) and v["hmf2_met"] is True
    assert v["nmf2_abs_median"] == pytest.approx(0.05) and v["nmf2_met"] is True
    rows[0]["hmf2_error_m"] = 25.0e3
    assert wp.exit_verdict(rows)["hmf2_met"] is False
