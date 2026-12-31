"""The calibrated range sigma (WP6 Phase 1b, plan section 4.4).

The tracker's per-sample sigma is a formula (cell, SNR); the calibration study
compares each sample with the truth virtual range and finds a scale per class
(quality group and SNR band), a median residual per class (a bias, carried to
the bias table) and the lag-1 correlation of the residuals along the trace.
This module holds the classes, the table that the study writes and the covariance
that reads it.
"""

from __future__ import annotations

import numpy as np
import pytest

from tss.interfaces import Ionogram
from tss.l4_retrieval import error_budget as eb
from tss.l4_retrieval import range_sigma as rs


def test_the_quality_group_follows_the_priority_of_the_bits():
    g = rs.quality_group
    assert g(0) == "clean" and g(32) == "low_confidence" and g(1) == "track_only"
    assert g(2) == "blended" and g(4) == "spread" and g(8) == "cusp" and g(16) == "over_span"
    assert g(6) == "spread", "spread outranks blended"
    assert g(33) == "track_only" and g(36) == "spread" and g(8 | 4 | 32) == "cusp"
    assert g(float("nan")) == "unknown" and g(-1) == "unknown"


def test_the_snr_bands_have_round_edges():
    b = rs.snr_band
    assert b(5.0) == "snr<15" and b(15.0) == "15-25" and b(24.99) == "15-25"
    assert b(25.0) == "25-35" and b(35.0) == "snr>=35" and b(float("nan")) == "unknown"


def _cal() -> rs.RangeCalibration:
    return rs.RangeCalibration(
        scale_by_class={"clean|25-35": 5.0},
        scale_by_group={"clean": 6.0, "spread": 9.0},
        scale_global=7.0,
        bias_by_group={"clean": -3000.0},
        rho=0.0,
        provenance={"study": "test"},
    )


def test_the_scale_falls_back_from_class_to_group_to_global():
    q = np.array([0.0, 0.0, 4.0, 32.0, np.nan])
    snr = np.array([30.0, 10.0, 30.0, 30.0, 30.0])
    np.testing.assert_allclose(_cal().scales(q, snr), [5.0, 6.0, 9.0, 7.0, 7.0])


def test_the_table_round_trips_through_yaml(tmp_path):
    p = tmp_path / "cal.yaml"
    rs.write_calibration(_cal(), p)
    back = rs.load_calibration(p)
    assert back.scale_by_class == _cal().scale_by_class and back.scale_global == 7.0
    assert back.bias_by_group == {"clean": -3000.0} and back.provenance["study"] == "test"


def _ion(n: int = 6, quality=None, snr=25.0, sigma=400.0) -> Ionogram:
    f = 1.0e6 * 1.05 ** np.arange(n)
    return Ionogram(
        freq_hz=f, virtual_range_m=(1.0e5 + 1.0e4 * np.arange(n))[:, None], snr_db=np.full((n, 1), snr), modes=("O",),
        flags={"range_sigma_m": np.full((n, 1), sigma).tolist(),
               "sample_quality": np.asarray(quality if quality is not None else np.zeros(n))[:, None].tolist()},
    )


def test_the_covariance_uses_the_class_scale_of_each_sample():
    ion = _ion(quality=[0, 0, 4, 0, 0, 0])
    c = eb.range_covariance_m2(ion, calibration=_cal())
    np.testing.assert_allclose(np.diag(c), (np.array([5, 5, 9, 5, 5, 5]) * 400.0) ** 2)
    assert np.all(c == np.diag(np.diag(c)))


def test_a_lag_one_correlation_builds_a_banded_covariance():
    ion = _ion(8)
    c = eb.range_covariance_m2(ion, calibration=_cal(), rho=0.5)
    s = np.sqrt(np.diag(c))
    np.testing.assert_allclose(c[0, 1], 0.5 * s[0] * s[1])
    np.testing.assert_allclose(c[0, 3], 0.5**3 * s[0] * s[3])
    assert np.min(np.linalg.eigvalsh(c)) > 0.0
    with pytest.raises(ValueError, match="rho"):
        eb.range_covariance_m2(ion, rho=1.0)


def test_the_default_is_the_uncalibrated_sigma_of_the_tracker():
    ion = _ion(sigma=400.0)
    np.testing.assert_allclose(np.diag(eb.range_covariance_m2(ion)), 400.0**2)


def _magneto_pieces(n: int = 20):
    from tss.l1_propagation.lamination import (
        constant_field,
        virtual_range_from_laminae_magnetoionic_m,
    )
    from tss.l4_retrieval.lamination import LaminationRetrieval

    f0 = 1.5e6
    f = f0 * 1.04 ** np.arange(1, n + 1)
    t = 3.0e3 + 9.0e3 * np.abs(np.sin(0.7 * np.arange(n) + 0.3))
    field = constant_field(1.0e6, np.radians(40.0))
    r = virtual_range_from_laminae_magnetoionic_m(t, f, f0, 5.0e5, field)
    ion = Ionogram(freq_hz=f, virtual_range_m=r[:, None], snr_db=np.full((n, 1), 25.0), modes=("O",),
                   flags={"range_sigma_m": np.full((n, 1), 400.0).tolist(), "sample_quality": np.zeros((n, 1)).tolist(),
                          "tracker": {"priors": {"f_n_hz": f0 * 0.99, "f_n_method": "trace_floor"}}})
    from tss.interfaces import PlatformState

    pl = PlatformState(alt_m=5.0e5, lat_deg=0.0, lon_deg=0.0, velocity_ned_mps=np.array([7600.0, 0.0, 0.0]),
                       epoch="2026-01-01T00:00:00Z")
    tier = LaminationRetrieval(magnetoionic=True, field=field)
    return tier.invert(ion, pl), ion, pl, tier


def test_with_uncertainty_takes_the_calibration_and_records_it():
    prof, ion, pl, tier = _magneto_pieces()
    plain = eb.with_uncertainty(prof, ion, pl, l4=tier)
    cal = rs.RangeCalibration(scale_global=5.0, scale_by_group={"clean": 5.0}, provenance={"study": "test"})
    out = eb.with_uncertainty(prof, ion, pl, l4=tier, calibration=cal)
    assert out.flags["uncertainty"]["range_calibration"] == {"study": "test"}
    t_plain = np.asarray(plain.flags["uncertainty"]["sigma_terms_m"]["range"])
    t_cal = np.asarray(out.flags["uncertainty"]["sigma_terms_m"]["range"])
    np.testing.assert_allclose(t_cal, 5.0 * t_plain, rtol=1e-9)
    np.testing.assert_allclose(out.flags["uncertainty"]["sigma_terms_m"]["f0"], plain.flags["uncertainty"]["sigma_terms_m"]["f0"])
    assert plain.flags["uncertainty"]["range_calibration"] is None


def test_a_correlated_range_error_widens_the_height_sigma():
    prof, ion, pl, tier = _magneto_pieces()
    cal = rs.RangeCalibration(scale_global=1.0, rho=0.0)
    corr = rs.RangeCalibration(scale_global=1.0, rho=0.6)
    a = eb.with_uncertainty(prof, ion, pl, l4=tier, calibration=cal)
    b = eb.with_uncertainty(prof, ion, pl, l4=tier, calibration=corr)
    assert np.all(np.asarray(b.alt_cov_m2).diagonal() >= 0.0)
    assert not np.allclose(a.alt_cov_m2, b.alt_cov_m2)
    assert b.flags["uncertainty"]["range_rho"] == 0.6


def test_the_default_table_path_is_under_config():
    assert rs.default_calibration_path().parts[-2:] == ("uncertainty", "range_sigma.yaml")


def test_the_installed_table_is_the_calibration_study_output():
    """config/uncertainty/range_sigma.yaml is generated by wp6_sigma_calibration and never edited by hand."""
    cal = rs.load_calibration()
    assert cal.provenance["study"] == "wp6_sigma_calibration" and cal.provenance["input"].startswith("data/reference/")
    assert cal.scale_global > 1.0 and cal.scale_by_group["clean"] > 1.0
    assert 0.0 <= cal.rho < 1.0
    assert "clean" in cal.bias_by_group
    # the same table as the reference run's output, byte for byte
    from pathlib import Path

    ref = Path(__file__).resolve().parents[2] / "data" / "reference" / "wp6_startdefaults_sigma_calibration" / "range_sigma.yaml"
    assert ref.read_text(encoding="utf-8") == rs.default_calibration_path().read_text(encoding="utf-8")
