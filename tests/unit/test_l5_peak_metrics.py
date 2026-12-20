"""NmF2, hmF2 and the coverage gap in L5, and SCI-01 (WP6 Phase 2).

The metrics are computed from hand-built profiles against a truth whose peak is known, so a
failure here is the scorer and not the retrieval.  ``nmf2_error_fractional`` and ``hmf2_error_m``
are signed (estimate less truth).  ``coverage_gap_m`` is the lowest measured point above the true
hmF2, from the measured part of the profile only.  SCI-01 is scored as a capability, like SCI-18
(``peak_estimate_delivered``: an NmF2, an hmF2 and a scale height, each with a sigma); the errors
are reported and not scored (Andrew, 6 December 2026).  The completed segment of a profile is
model-derived and must not enter the span scores.
"""

from __future__ import annotations

import numpy as np
import pytest

from tss.interfaces import DensityProfile, IonosphereState
from tss.l0_ionosphere.chapman import chapman_density
from tss.l4_retrieval.peak import complete_to_peak
from tss.l5_assessment.requirements_check import CARRY_IN_ERRORS, check_requirements
from tss.l5_assessment.scoring import measured_part, profile_metrics

NM, HM, HP = 1.2e12, 300.0e3, 120.0e3


def _truth() -> IonosphereState:
    alt = np.arange(90.0e3, 2.0e6, 2.0e3)
    return IonosphereState(alt_m=alt, ne=chapman_density(alt, NM, HM, HP), lat_deg=40.0, lon_deg=0.0,
                           epoch="2026-01-01T12:00:00Z", source="chapman")


def _peak(**kw) -> dict:
    d = {"nmf2": NM, "nmf2_sigma": 0.05 * NM, "hmf2_m": HM, "hmf2_sigma_m": 8.0e3, "scale_height_m": HP,
         "scale_height_sigma_m": 10.0e3, "source": "cusp", "flags": {"status": "estimated"}}
    d.update(kw)
    return d


def _measured(lowest_m: float = HM + 59.0e3, n: int = 30, peak: dict | None = None, **flags) -> DensityProfile:
    alt = np.linspace(lowest_m, 560.0e3, n)
    f = {"magnetoionic": True, **flags}
    if peak is not None:
        f["peak"] = peak
    return DensityProfile(alt_m=alt, ne=chapman_density(alt, NM, HM, HP), flags=f)


def test_the_errors_are_signed_estimate_less_truth():
    m = profile_metrics(_measured(peak=_peak(nmf2=1.1 * NM, hmf2_m=HM - 12.0e3)), _truth())
    assert m["nmf2_error_fractional"] == pytest.approx(0.1, abs=1e-6)
    assert m["hmf2_error_m"] == pytest.approx(-12.0e3, abs=300.0)       # the truth grid is 2 km


def test_the_truth_peak_is_read_off_the_truth_state():
    m = profile_metrics(_measured(peak=_peak()), _truth())
    assert abs(m["hmf2_error_m"]) < 300.0 and abs(m["nmf2_error_fractional"]) < 1e-3


def test_the_coverage_gap_is_the_lowest_measured_point_above_the_true_peak():
    assert profile_metrics(_measured(lowest_m=HM + 59.0e3), _truth())["coverage_gap_m"] == pytest.approx(59.0e3, abs=300.0)
    assert profile_metrics(_measured(lowest_m=HM + 59.0e3, peak=_peak()), _truth())["coverage_gap_m"] == pytest.approx(59.0e3, abs=300.0)


def test_a_profile_that_reaches_the_peak_has_no_gap():
    assert profile_metrics(_measured(lowest_m=HM - 5.0e3), _truth())["coverage_gap_m"] == 0.0


def test_the_gap_and_the_peak_errors_are_none_without_what_they_need():
    m = profile_metrics(_measured(), _truth())
    assert m["nmf2_error_fractional"] is None and m["hmf2_error_m"] is None and m["peak_estimate_delivered"] is None
    empty = profile_metrics(DensityProfile(alt_m=np.empty(0), ne=np.empty(0), flags={}), _truth())
    assert empty["coverage_gap_m"] is None


def test_an_estimate_with_no_value_is_not_an_error_of_zero():
    nan = _peak(hmf2_m=float("nan"), nmf2=float("nan"), flags={"status": "no_estimate"})
    m = profile_metrics(_measured(peak=nan), _truth())
    assert m["nmf2_error_fractional"] is None and m["hmf2_error_m"] is None and m["peak_estimate_delivered"] is False


@pytest.mark.parametrize("break_it", [{"nmf2_sigma": float("nan")}, {"hmf2_sigma_m": float("nan")},
                                      {"scale_height_m": float("nan")}, {"scale_height_sigma_m": float("nan")},
                                      {"hmf2_sigma_m": 0.0}])
def test_the_estimate_is_delivered_only_with_all_three_quantities_and_their_sigmas(break_it):
    assert profile_metrics(_measured(peak=_peak()), _truth())["peak_estimate_delivered"] is True
    assert profile_metrics(_measured(peak=_peak(**break_it)), _truth())["peak_estimate_delivered"] is False


def test_the_scale_height_and_the_gap_in_scale_heights_are_carried():
    m = profile_metrics(_measured(peak=_peak(flags={"status": "estimated", "gap_scale_heights": 0.5})), _truth())
    assert m["peak_scale_height_error_fractional"] is None or isinstance(m["peak_scale_height_error_fractional"], float)
    assert m["peak_gap_scale_heights"] == pytest.approx(0.5)


def test_hmf2_error_against_its_own_sigma_is_carried_as_a_z_score():
    m = profile_metrics(_measured(peak=_peak(hmf2_m=HM + 16.0e3, hmf2_sigma_m=8.0e3)), _truth())
    assert m["hmf2_zscore"] == pytest.approx(2.0, abs=0.05)
    assert m["nmf2_zscore"] == pytest.approx(0.0, abs=0.05)


# -- SCI-01 --------------------------------------------------------------------------------


def _req(delivered, *, scorable=True):
    metrics: dict = {}
    if scorable is not None:
        metrics["profile_scorable"] = scorable
    if delivered is not None:
        metrics["peak_estimate_delivered"] = delivered
    return check_requirements(metrics)["SCI-01"]


def test_sci_01_passes_when_the_estimate_is_delivered():
    r = _req(True)
    assert r["verdict"] == "goal" and r["metric"] == "peak_estimate_delivered"


def test_sci_01_fails_when_the_estimate_cannot_be_made():
    assert _req(False)["verdict"] == "fail"


def test_sci_01_is_not_evaluated_without_a_peak_and_says_why():
    r = _req(None)
    assert r["verdict"] == "not_evaluated" and r["reason"]


def test_sci_01_is_not_evaluated_for_a_field_inconsistent_inversion():
    assert _req(True, scorable=False)["verdict"] == "not_evaluated"


def test_sci_01_is_a_scored_bool_requirement_of_wp6():
    from tss.requirements import load_requirements

    r = load_requirements()
    assert r["SCI-01"].sense == "bool" and "WP6" in r["SCI-01"].work_packages
    assert "WP6" in r["SCI-07"].work_packages and "WP4" in r["SCI-07"].work_packages


def test_the_peak_numbers_are_carried_in_the_errors_not_scored():
    from tss.l5_assessment.requirements_check import METRIC_FOR_REQUIREMENT

    names = {"nmf2_error_fractional", "hmf2_error_m", "coverage_gap_m"}
    assert names <= set(CARRY_IN_ERRORS)
    assert not names & set(METRIC_FOR_REQUIREMENT.values())


# -- the completed segment is not scored --------------------------------------------------------


def _numbers(m: dict) -> dict:
    return {k: v for k, v in m.items() if isinstance(v, (int, float)) and not isinstance(v, bool) and v is not None
            and not k.startswith(("nmf2", "hmf2", "peak_"))}


def test_the_completed_segment_does_not_enter_the_span_scores():
    from tss.constants import plasma_frequency
    from tss.interfaces import Ionogram

    meas = _measured(lowest_m=HM + 60.0e3, n=30)
    sig = np.full(30, 150.0)
    meas = DensityProfile(alt_m=meas.alt_m, ne=meas.ne, alt_sigma_m=sig, alt_cov_m2=np.diag(sig**2), ne_sigma=0.01 * meas.ne,
                          flags={**meas.flags, "alt_sigma_total_m": [200.0] * 30})
    ion = Ionogram(freq_hz=np.linspace(1e6, 10e6, 10), virtual_range_m=np.full((10, 2), np.nan), snr_db=np.full((10, 2), np.nan),
                   modes=("O", "X"), flags={"tracker": {"cusp": {"fo_hz": float(plasma_frequency(NM)), "rms_m": 100.0, "n": 8,
                                                                    "n_dropped": 0, "a_m": 0.0, "b_m": 1.0}}})
    comp, est = complete_to_peak(meas, ion)
    assert np.asarray(comp.flags["model_derived"]).any()
    a, b = profile_metrics(meas, _truth()), profile_metrics(comp, _truth())
    na, nb = _numbers(a), _numbers(b)
    assert na.keys() == nb.keys() and len(na) > 10
    assert all(na[k] == nb[k] or (np.isnan(na[k]) and np.isnan(nb[k])) for k in na)
    assert a["coverage_gap_m"] == b["coverage_gap_m"] == pytest.approx(60.0e3, abs=300.0)
    assert b["nmf2_error_fractional"] is not None and abs(b["hmf2_error_m"]) < 5.0e3


def test_measured_part_cuts_every_array_that_follows_the_points():
    n = 12
    mask = np.zeros(n, dtype=bool)
    mask[:4] = True
    p = DensityProfile(alt_m=np.linspace(300.0e3, 500.0e3, n), ne=np.linspace(1.0e12, 1.0e11, n),
                       ne_sigma=np.full(n, 1.0e9), alt_sigma_m=np.full(n, 100.0), alt_cov_m2=np.eye(n),
                       flags={"model_derived": mask.tolist(), "alt_sigma_total_m": np.arange(n, dtype=float).tolist(),
                              "kept": "x"})
    q = measured_part(p)
    assert q.alt_m.size == q.ne.size == q.ne_sigma.size == q.alt_sigma_m.size == n - 4
    assert q.alt_cov_m2.shape == (n - 4, n - 4)
    assert q.flags["alt_sigma_total_m"] == list(range(4, n)) and q.flags["kept"] == "x"
    assert measured_part(DensityProfile(alt_m=p.alt_m, ne=p.ne)).alt_m.size == n, "no mask, nothing cut"


def test_measured_part_also_cuts_the_per_term_sigmas_one_level_down():
    n = 12
    mask = np.zeros(n, dtype=bool)
    mask[:4] = True
    terms = {"f0": np.arange(n, dtype=float).tolist(), "other": 3.0}
    p = DensityProfile(alt_m=np.linspace(300.0e3, 500.0e3, n), ne=np.linspace(1.0e12, 1.0e11, n),
                       flags={"model_derived": mask.tolist(), "uncertainty": {"sigma_terms_m": terms, "k": 1}})
    q = measured_part(p)
    assert q.flags["uncertainty"]["sigma_terms_m"]["f0"] == list(range(4, n))
    assert q.flags["uncertainty"]["sigma_terms_m"]["other"] == 3.0 and q.flags["uncertainty"]["k"] == 1
    assert p.flags["uncertainty"]["sigma_terms_m"]["f0"] == list(range(n)), "the input is not changed"
