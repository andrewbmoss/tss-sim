"""The whole-ionogram fit (``tss.l4_retrieval.whole_fit``): the forward model, the recovery of a known layer, and the comparison.

The forward model is checked against the two existing ones (the O lamination and the tracker's X prediction).  The fit is
checked on traces made by the same forward model from a known layer, which tests the fitting and the forms and not the physics.
"""

from __future__ import annotations

import math

import numpy as np
import pytest

from tss.constants import density_from_plasma_frequency
from tss.interfaces import DensityProfile, Ionogram, PlatformState
from tss.l1_propagation.lamination import virtual_range_from_laminae_magnetoionic_m
from tss.l4_retrieval import lamination as lam
from tss.l4_retrieval import whole_fit as wf

FLD = lam.constant_field(1.0e6, math.radians(30.0))
H_SAT = 1400.0e3
F0 = 1.5e6
FO = 8.0e6
NM = float(density_from_plasma_frequency(FO))
HM = 300.0e3
A = 0.3
NE_SAT = float(density_from_plasma_frequency(F0))
PLAT = PlatformState(alt_m=H_SAT, lat_deg=0.0, lon_deg=0.0, epoch="2000-01-01T00:00:00Z")


def _layer():
    return wf._chapman_layer(np.array([math.log(NM), HM / 1e3, A]), NE_SAT, H_SAT)


def _ionogram(o_reach: float, *, x: bool = True, sigma_m: float = 4.0e3, seed: int = 1, cusp_frac: float = 1.03) -> Ionogram:
    lay = _layer()
    f = np.arange(1.6e6, 9.2e6, 0.05e6)
    rng = np.random.default_rng(seed)
    ro = wf.forward_range_profile_m(f, "O", lay.ne_of_h, HM, H_SAT, FLD)
    rx = wf.forward_range_profile_m(f, "X", lay.ne_of_h, HM, H_SAT, FLD)
    ro = np.where(f <= o_reach * FO, ro, np.nan)
    rx = np.where(f >= 1.2 * F0, rx, np.nan) if x else np.full(f.shape, np.nan)
    vr = np.stack([ro + rng.normal(0.0, sigma_m, f.size), rx + rng.normal(0.0, sigma_m, f.size)], axis=1)
    flags = {"range_sigma_m": np.full(f.size, 4.3e3),
             "tracker": {"priors": {"f_n_hz": F0}, "cusp": {"fo_hz": FO * cusp_frac}}}
    return Ionogram(freq_hz=f, virtual_range_m=vr, snr_db=np.full(vr.shape, np.nan), modes=("O", "X"), flags=flags)


def test_the_layer_passes_through_the_spacecraft_density():
    lay = _layer()
    assert lay.ne_of_h(np.array([H_SAT]))[0] == pytest.approx(NE_SAT, rel=1e-9)
    assert lay.ne_of_h(np.array([HM - 50e3]))[0] == pytest.approx(NM, rel=1e-12)
    h = lay.height_of_ne(np.array([NE_SAT, 0.5 * NM]))
    assert h[0] == pytest.approx(H_SAT, abs=1.0)
    assert lay.ne_of_h(h[1:])[0] == pytest.approx(0.5 * NM, rel=1e-6)


def test_forward_o_matches_the_lamination_of_a_fine_profile():
    lay = _layer()
    f = np.linspace(1.6e6, 7.5e6, 30)
    got = wf.forward_range_profile_m(f, "O", lay.ne_of_h, HM, H_SAT, FLD)
    fine = F0 + (7.6e6 - F0) * np.linspace(0.0, 1.0, 2001)[1:] ** 2
    h_e = lay.height_of_ne(density_from_plasma_frequency(np.concatenate(([F0], fine))))
    v = virtual_range_from_laminae_magnetoionic_m(np.abs(np.diff(h_e)), fine, F0, H_SAT, FLD)
    assert np.max(np.abs(np.interp(f, fine, v) - got)) < 200.0      # 0.2 km


def test_forward_x_matches_the_trackers_prediction_in_the_middle_of_the_band():
    from tss.l3_signal.tracker import predict_x_range_m

    lay = _layer()
    fine = F0 + (7.6e6 - F0) * np.linspace(0.0, 1.0, 2001)[1:] ** 2
    h_e = lay.height_of_ne(density_from_plasma_frequency(np.concatenate(([F0], fine))))
    v = virtual_range_from_laminae_magnetoionic_m(np.abs(np.diff(h_e)), fine, F0, H_SAT, FLD)
    fo_t = np.linspace(F0 * 1.002, 7.9e6, 80)
    fx = np.linspace(4.0e6, 7.5e6, 12)
    ref = predict_x_range_m(fo_t, np.interp(fo_t, fine, v), F0, H_SAT, FLD, fx)
    got = wf.forward_range_profile_m(fx, "X", lay.ne_of_h, HM, H_SAT, FLD)
    assert np.all(np.isfinite(ref)) and np.all(np.isfinite(got))
    assert np.max(np.abs(got - ref)) < 6.0e3


def test_no_echo_above_the_cutoff():
    lay = _layer()
    out = wf.forward_range_profile_m(np.array([0.5 * F0, 9.5e6]), "O", lay.ne_of_h, HM, H_SAT, FLD)
    assert np.all(np.isnan(out))          # below the spacecraft's plasma frequency, and above foF2


def test_recovers_a_known_layer_from_o_and_x_with_the_o_trace_ending_at_half_of_fof2():
    ion = _ionogram(0.5)
    fit = wf.fit_whole_ionogram(ion, PLAT, FLD, families=("chebyshev",), hm_starts_km=(250.0, 400.0))
    assert fit.status == "fitted"
    assert fit.hmf2_m == pytest.approx(HM, abs=10.0e3)
    assert fit.nmf2 == pytest.approx(NM, rel=0.03)
    assert fit.flags["n_samples"]["X"] > fit.flags["n_samples"]["O"]
    assert fit.flags["chi2_per_dof"] < 2.0


def test_the_chapman_form_recovers_a_chapman_layer_and_the_spread_is_small():
    ion = _ionogram(0.5)
    fit = wf.fit_whole_ionogram(ion, PLAT, FLD, hm_starts_km=(250.0, 400.0), a_starts=(0.0, 0.5))
    assert fit.flags["families"]["chapman"]["hmf2_m"] == pytest.approx(HM, abs=5.0e3)
    assert fit.flags["model_spread_hmf2_m"] < 25.0e3
    assert fit.hmf2_sigma_m >= fit.flags["model_spread_hmf2_m"]


def test_the_x_trace_narrows_the_peak_when_the_o_trace_stops_far_below_it():
    ion = _ionogram(0.4)
    both = wf.fit_whole_ionogram(ion, PLAT, FLD, families=("chebyshev",), hm_starts_km=(250.0, 400.0))
    o_only = wf.fit_whole_ionogram(ion, PLAT, FLD, families=("chebyshev",), modes=("O",), hm_starts_km=(250.0, 400.0))
    assert both.hmf2_sigma_m < o_only.hmf2_sigma_m or not math.isfinite(o_only.hmf2_sigma_m)
    assert abs(both.hmf2_m - HM) < 15.0e3


def test_a_settings_error_and_too_few_samples_are_reported_not_hidden():
    ion = _ionogram(0.5)
    with pytest.raises(ValueError):
        wf.fit_whole_ionogram(ion, PLAT, FLD, no_such_setting=1)
    with pytest.raises(ValueError):
        wf.fit_whole_ionogram(ion, PLAT, FLD, families=("nonsense",))
    few = Ionogram(freq_hz=ion.freq_hz, virtual_range_m=np.full(ion.virtual_range_m.shape, np.nan), snr_db=ion.snr_db,
                   modes=ion.modes, flags=ion.flags)
    fit = wf.fit_whole_ionogram(few, PLAT, FLD)
    assert fit.status == "no_fit" and "samples" in fit.flags["reason"]


def _layered_from(shift_m: float) -> DensityProfile:
    """A layered-style profile: the true layer's heights at a few densities, all moved by ``shift_m``."""
    lay = _layer()
    ne = NM * np.array([0.05, 0.1, 0.2, 0.35, 0.5, 0.65])
    alt = lay.height_of_ne(ne) + shift_m
    o = np.argsort(alt)
    return DensityProfile(alt_m=alt[o], ne=ne[o], alt_sigma_m=np.full(alt.size, 5.0e3), flags={})


def test_the_comparison_agrees_with_the_truth_and_flags_a_shifted_profile():
    fit = wf.fit_whole_ionogram(_ionogram(0.5), PLAT, FLD, families=("chebyshev",), hm_starts_km=(250.0, 400.0))
    same = wf.compare_with_layered(fit, _layered_from(0.0))
    assert same["verdict"] == "agree" and same["n_flagged"] == 0
    moved = wf.compare_with_layered(fit, _layered_from(-80.0e3))
    assert moved["verdict"] == "differ" and moved["n_flagged"] > 0
    assert moved["median_dh_km"] == pytest.approx(80.0, abs=15.0)


def test_a_fit_that_does_not_explain_the_traces_is_not_a_verdict_on_the_layered_result():
    ion = _ionogram(0.5)
    vr = np.array(ion.virtual_range_m)
    vr[:, 1] = vr[:, 1] + 300.0e3 * np.sin(np.arange(vr.shape[0]) / 3.0)          # an X trace no smooth layer can follow
    bad = Ionogram(freq_hz=ion.freq_hz, virtual_range_m=vr, snr_db=ion.snr_db, modes=ion.modes, flags=ion.flags)
    fit = wf.fit_whole_ionogram(bad, PLAT, FLD, families=("chebyshev",), hm_starts_km=(250.0, 400.0))
    assert fit.flags["chi2_per_dof"] > 4.0
    assert wf.compare_with_layered(fit, _layered_from(-80.0e3))["verdict"] == "fit_poor"


def test_the_fit_without_a_prior_still_runs_and_reports_that_it_had_none():
    fit = wf.fit_whole_ionogram(_ionogram(0.5), PLAT, FLD, families=("chebyshev",), fo_prior=False, hm_starts_km=(250.0, 400.0))
    assert fit.status == "fitted" and fit.flags["fo_prior"] is False
