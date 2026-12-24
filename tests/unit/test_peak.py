"""Coverage to the peak: NmF2, hmF2 and the topside scale height from a retrieved profile (WP6 Phase 2).

``tss.l4_retrieval.peak.complete_to_peak`` takes the measured profile of an L4 tier and the
tracker's report in the ionogram flags and returns the profile completed to the peak by a model,
with the completed points masked, and a :class:`PeakEstimate`.  Decision D3 B (Andrew, 6 December
2026): the L3 tracker and every L3 sample are untouched; NmF2 comes from the foF2 of the cusp fit
(the ground echo as a cross-check and a fall-back), hmF2 and the scale height from a fit of the
alpha-Chapman layer to the retrieved heights, and the spread against a parabolic layer is a model
error added to the sigma.

The exact cases are the plan's exit test: an exact alpha-Chapman profile, and the exact
field-free trace of one inverted by the lamination tier on a fine grid, recover NmF2 to 1e-3 and
hmF2 to 0.1 km.
"""

from __future__ import annotations

import math

import numpy as np
import pytest
from scipy.integrate import quad
from scipy.optimize import brentq

from tss.constants import density_from_plasma_frequency, plasma_frequency
from tss.interfaces import DensityProfile, Ionogram, IonosphereState, PlatformState
from tss.l0_ionosphere.chapman import chapman_density
from tss.l4_retrieval.peak import PeakEstimate, complete_to_peak

NM = 1.2e12
HM = 300.0e3
HP = 120.0e3          # plasma scale height of the topside (the density e-fold), the Chapman tier's convention
H_S = 600.0e3


def _profile(*, gap_m: float = 60.0e3, hp: float = HP, nm: float = NM, hm: float = HM, n: int = 40,
             top_m: float = 550.0e3, sigma_m: float | None = 200.0, flags: dict | None = None) -> DensityProfile:
    alt = np.linspace(hm + gap_m, top_m, n)
    ne = chapman_density(alt, nm, hm, hp)
    sig = None if sigma_m is None else np.full(n, float(sigma_m))
    cov = None if sig is None else np.diag(sig**2)
    return DensityProfile(alt_m=alt, ne=ne, alt_sigma_m=sig, alt_cov_m2=cov, ne_sigma=None,
                          flags={"magnetoionic": True, **(flags or {})}, source="test")


def _cusp(fo_hz: float, *, rms_m: float = 120.0) -> dict:
    return {"fo_hz": float(fo_hz), "a_m": 50.0e3, "b_m": 200.0e3, "rms_m": float(rms_m), "n": 8, "n_dropped": 0}


def _ionogram(*, cusp: dict | None, ground_fo_hz: float | None = None) -> Ionogram:
    f = np.linspace(0.5e6, 12.0e6, 120)
    tracker = {"cusp": cusp, "ground": {"branches": [], "fo_from_ground_hz": ground_fo_hz, "n_columns": 0}}
    return Ionogram(freq_hz=f, virtual_range_m=np.full((f.size, 2), np.nan), snr_db=np.full((f.size, 2), np.nan),
                    modes=("O", "X"), flags={"tracker": tracker})


def _fo(nm: float = NM) -> float:
    return float(plasma_frequency(nm))


# -- exact cases ---------------------------------------------------------------------


@pytest.mark.parametrize("hm,hp,gap", [(300.0e3, 120.0e3, 60.0e3), (260.0e3, 80.0e3, 25.0e3),
                                       (420.0e3, 180.0e3, 120.0e3), (300.0e3, 110.0e3, 5.0e3)])
def test_an_exact_alpha_chapman_profile_gives_the_peak_to_the_plan_tolerance(hm, hp, gap):
    prof = _profile(gap_m=gap, hp=hp, hm=hm)
    _, est = complete_to_peak(prof, _ionogram(cusp=_cusp(_fo())))
    assert est.nmf2 == pytest.approx(NM, rel=1e-3)
    assert abs(est.hmf2_m - hm) < 100.0
    assert est.scale_height_m == pytest.approx(hp, rel=0.02)
    assert est.source == "cusp"


def test_the_peak_comes_from_the_profile_alone_when_there_is_no_foF2_and_is_flagged():
    prof = _profile(gap_m=40.0e3)
    comp, est = complete_to_peak(prof, _ionogram(cusp=None, ground_fo_hz=None))
    assert est.source == "none" and est.flags["fo_available"] is False
    assert est.nmf2 == pytest.approx(NM, rel=1e-2) and abs(est.hmf2_m - HM) < 1.0e3
    assert est.nmf2_sigma > 0.0 and est.hmf2_sigma_m > 0.0


def _exact_trace(freq_hz: np.ndarray, nm: float, hm: float, hp: float, h_s: float) -> np.ndarray:
    """The field-free group range of an alpha-Chapman topside from a sounder at ``h_s``, by quadrature."""
    out = np.empty(freq_hz.size)
    for k, f in enumerate(freq_hz):
        n_r = float(density_from_plasma_frequency(f))
        h_r = brentq(lambda h, n_r=n_r: float(chapman_density(h, nm, hm, hp)) - n_r, hm + 1.0, h_s, xtol=1e-6)

        def g(s: float, h_r: float = h_r, f: float = float(f)) -> float:
            fn2 = float(plasma_frequency(chapman_density(h_r + s * s, nm, hm, hp))) ** 2
            return 2.0 * s / float(np.sqrt(max(1.0 - fn2 / f**2, 1e-300)))

        out[k] = quad(g, 0.0, float(np.sqrt(h_s - h_r)), epsabs=1e-3, epsrel=1e-10, limit=200)[0]
    return out


@pytest.mark.parametrize("hp", [80.0e3, 150.0e3])
def test_an_exact_chapman_trace_inverted_on_a_fine_grid_gives_the_peak(hp):
    from tss.l4_retrieval import LaminationRetrieval

    f0 = float(plasma_frequency(chapman_density(H_S, NM, HM, hp)))
    fo = _fo()
    freq = f0 * (fo * 0.9 / f0) ** (np.linspace(0.0, 1.0, 700)[1:])        # up to 0.9 foF2: a gap to the peak
    vr = _exact_trace(freq, NM, HM, hp, H_S)
    ion = Ionogram(freq_hz=freq, virtual_range_m=vr[:, None], snr_db=np.full((freq.size, 1), 30.0),
                   modes=("O",), flags={"tracker": {"cusp": _cusp(fo), "ground": {"fo_from_ground_hz": None}}})
    plat = PlatformState(alt_m=H_S, lat_deg=0.0, lon_deg=0.0, velocity_ned_mps=np.zeros(3), epoch="2026-01-01T00:00:00Z")
    measured = LaminationRetrieval(start_plasma_hz=f0).invert(ion, plat)
    assert measured.alt_m.min() > HM + 10.0e3, "the case has a gap to close"
    _, est = complete_to_peak(measured, ion)
    assert est.nmf2 == pytest.approx(NM, rel=1e-3)
    assert abs(est.hmf2_m - HM) < 100.0


def test_a_parabolic_layer_is_recovered_by_the_parabolic_model():
    ym = 90.0e3
    alt = np.linspace(HM + 20.0e3, HM + 0.97 * ym, 20)
    ne = NM * (1.0 - ((alt - HM) / ym) ** 2)
    prof = DensityProfile(alt_m=alt, ne=ne, alt_sigma_m=np.full(20, 150.0), alt_cov_m2=np.diag(np.full(20, 150.0**2)),
                          flags={"magnetoionic": True})
    _, est = complete_to_peak(prof, _ionogram(cusp=_cusp(_fo())), model="parabolic")
    assert est.nmf2 == pytest.approx(NM, rel=1e-3)
    assert abs(est.hmf2_m - HM) < 100.0
    assert est.flags["model"] == "parabolic"


def test_an_unknown_model_or_source_is_refused():
    with pytest.raises(ValueError):
        complete_to_peak(_profile(), _ionogram(cusp=_cusp(_fo())), model="gauss")
    with pytest.raises(ValueError):
        complete_to_peak(_profile(), _ionogram(cusp=_cusp(_fo())), fo_source="radar")


# -- where foF2 comes from -------------------------------------------------------------


def test_the_cusp_foF2_is_used_first_and_the_ground_echo_is_the_cross_check():
    ion = _ionogram(cusp=_cusp(_fo()), ground_fo_hz=_fo() * 1.01)
    _, est = complete_to_peak(_profile(), ion)
    assert est.source == "cusp"
    assert est.flags["fo_cusp_hz"] == pytest.approx(_fo()) and est.flags["fo_ground_hz"] == pytest.approx(_fo() * 1.01)
    assert est.flags["fo_disagree"] is False


def test_a_disagreement_of_more_than_the_tolerance_is_flagged_not_hidden():
    ion = _ionogram(cusp=_cusp(_fo()), ground_fo_hz=_fo() * 1.08)
    _, est = complete_to_peak(_profile(), ion)
    assert est.flags["fo_disagree"] is True
    assert est.flags["fo_disagreement_fraction"] == pytest.approx(0.08, abs=1e-6)
    assert est.source == "cusp", "the cusp stays the source"
    plain = complete_to_peak(_profile(), _ionogram(cusp=_cusp(_fo())))[1]
    assert est.nmf2_sigma > plain.nmf2_sigma, "the disagreement widens the sigma"


def test_the_ground_echo_is_the_source_when_the_cusp_fit_is_missing():
    _, est = complete_to_peak(_profile(), _ionogram(cusp=None, ground_fo_hz=_fo()))
    assert est.source == "ground" and est.flags["fallback"] == "cusp_missing"
    assert est.nmf2 == pytest.approx(NM, rel=1e-3)


def test_a_cusp_fit_over_the_rms_floor_is_not_trusted():
    ion = _ionogram(cusp=_cusp(_fo() * 1.2, rms_m=9.0e3), ground_fo_hz=_fo())
    _, est = complete_to_peak(_profile(), ion, cusp_rms_max_m=3.0e3)
    assert est.source == "ground" and est.flags["fallback"] == "cusp_rms"
    assert est.flags["cusp_rms_m"] == pytest.approx(9.0e3)
    _, kept = complete_to_peak(_profile(), ion, cusp_rms_max_m=20.0e3)
    assert kept.source == "cusp"


def test_the_ground_echo_can_be_asked_for_first():
    ion = _ionogram(cusp=_cusp(_fo() * 1.03), ground_fo_hz=_fo())
    _, est = complete_to_peak(_profile(), ion, fo_source="ground")
    assert est.source == "ground" and est.nmf2 == pytest.approx(NM, rel=1e-3)


# -- the uncertainty --------------------------------------------------------------------


def test_the_nmf2_sigma_follows_the_foF2_sigma_far_from_the_peak_and_the_profile_tightens_it_near_it():
    far = complete_to_peak(_profile(gap_m=170.0e3, top_m=560.0e3), _ionogram(cusp=_cusp(_fo())), spread_weight=0.0)[1]
    near = complete_to_peak(_profile(gap_m=5.0e3), _ionogram(cusp=_cusp(_fo())), spread_weight=0.0)[1]
    from_fo = 2.0 * far.nmf2 * far.flags["fo_sigma_hz"] / far.flags["fo_used_hz"]
    assert far.flags["fo_sigma_hz"] > 0.0 and far.nmf2_sigma == pytest.approx(from_fo, rel=0.35)
    assert near.nmf2_sigma < 0.5 * from_fo, "the heights near the peak pin its density"


def test_the_profile_overrules_a_wrong_foF2_where_it_reaches_the_peak():
    """Near the peak the heights move 30 km for a 5 per cent change of NmF2, so the profile decides."""
    near = _profile(gap_m=2.0e3, n=50)
    _, est = complete_to_peak(near, _ionogram(cusp=_cusp(_fo() * 1.09)))        # foF2 9 per cent high: NmF2 19 per cent
    assert est.nmf2 == pytest.approx(NM, rel=0.03) and abs(est.hmf2_m - HM) < 6.0e3
    assert est.flags["nmf2_fo"] == pytest.approx(NM * 1.09**2, rel=1e-6), "the foF2's own density is kept in the flags"


def test_the_hmF2_sigma_grows_with_the_gap():
    ion = _ionogram(cusp=_cusp(_fo()))
    s = [complete_to_peak(_profile(gap_m=g), ion)[1].hmf2_sigma_m for g in (10.0e3, 60.0e3, 130.0e3)]
    assert s[0] < s[1] < s[2]


def test_the_model_spread_is_in_the_sigma():
    _, est = complete_to_peak(_profile(gap_m=100.0e3), _ionogram(cusp=_cusp(_fo())))
    spread = est.flags["model_spread_hmf2_m"]
    assert spread > 0.0
    assert est.hmf2_sigma_m >= spread and est.hmf2_sigma_m >= est.flags["fit_sigma_hmf2_m"]
    assert est.hmf2_sigma_m == pytest.approx(float(np.hypot(spread, est.flags["fit_sigma_hmf2_m"])), rel=1e-6)


def test_a_common_height_error_in_the_covariance_reaches_the_hmF2_sigma():
    """A shift common to every height (the starting frequency's) moves hmF2 one for one, so it sets a floor under the sigma."""
    base = _profile(gap_m=60.0e3)
    n = base.alt_m.size
    common = np.full(n, 600.0)
    cov = np.diag(np.full(n, 200.0**2)) + np.outer(common, common)
    corr = DensityProfile(alt_m=base.alt_m, ne=base.ne, alt_sigma_m=np.sqrt(np.diag(cov)), alt_cov_m2=cov, flags=base.flags)
    ion = _ionogram(cusp=_cusp(_fo()))
    with_common = complete_to_peak(corr, ion)[1].flags["fit_sigma_hmf2_m"]
    without = complete_to_peak(base, ion)[1].flags["fit_sigma_hmf2_m"]
    assert np.sqrt(with_common**2 - without**2) > 400.0, "the common 600 m is in the sigma, beside the part the foF2 prior sets"


def test_the_total_sigma_is_each_points_sigma_and_the_starting_frequency_term_is_common_to_all():
    n = 40
    base = _profile(gap_m=60.0e3)
    ion = _ionogram(cusp=_cusp(_fo()))
    tot = {**base.flags, "alt_sigma_total_m": np.full(n, 1500.0).tolist()}
    biased = DensityProfile(alt_m=base.alt_m, ne=base.ne, alt_sigma_m=base.alt_sigma_m, alt_cov_m2=base.alt_cov_m2, flags=tot)
    with_total = complete_to_peak(biased, ion)[1].flags["fit_sigma_hmf2_m"]
    without = complete_to_peak(base, ion)[1].flags["fit_sigma_hmf2_m"]
    assert np.sqrt(with_total**2 - without**2) > 900.0
    # the same total, but all of it the common starting-frequency term: it moves hmF2 one for one
    common = {**tot, "uncertainty": {"sigma_terms_m": {"f0": np.full(n, 1500.0).tolist()}}}
    shared = DensityProfile(alt_m=base.alt_m, ne=base.ne, alt_sigma_m=base.alt_sigma_m, alt_cov_m2=base.alt_cov_m2, flags=common)
    s_common = complete_to_peak(shared, ion)[1].flags["fit_sigma_hmf2_m"]
    assert s_common == pytest.approx(1500.0, abs=250.0) or (s_common > 1200.0 and s_common < with_total)


def test_a_starting_frequency_sigma_of_the_wrong_length_is_refused_not_skipped():
    n = 40
    base = _profile(gap_m=60.0e3)
    ion = _ionogram(cusp=_cusp(_fo()))
    flags = {**base.flags, "alt_sigma_total_m": np.full(n, 1500.0).tolist(),
             "uncertainty": {"sigma_terms_m": {"f0": np.full(n - 3, 1500.0).tolist()}}}
    bad = DensityProfile(alt_m=base.alt_m, ne=base.ne, alt_sigma_m=base.alt_sigma_m, alt_cov_m2=base.alt_cov_m2, flags=flags)
    with pytest.raises(ValueError, match="f0"):
        complete_to_peak(bad, ion)


def test_noisy_heights_scatter_the_estimate_by_about_its_sigma():
    ion = _ionogram(cusp=_cusp(_fo()))
    rng = np.random.default_rng(12)
    errs, sigmas = [], []
    for _ in range(60):
        p = _profile(gap_m=50.0e3, sigma_m=250.0)
        noisy = DensityProfile(alt_m=p.alt_m + rng.normal(0.0, 250.0, p.alt_m.size), ne=p.ne, alt_sigma_m=p.alt_sigma_m,
                               alt_cov_m2=p.alt_cov_m2, flags=p.flags)
        _, est = complete_to_peak(noisy, ion)
        errs.append(est.hmf2_m - HM)
        sigmas.append(est.flags["fit_sigma_hmf2_m"])
    assert 0.3 * float(np.median(sigmas)) < np.std(errs) < 1.3 * float(np.median(sigmas)), "the sigma is not optimistic and not far too wide"
    assert abs(np.mean(errs)) < 0.5 * np.std(errs) + 100.0


# -- the gap ----------------------------------------------------------------------------


def test_the_gap_is_reported_in_metres_and_in_scale_heights():
    _, est = complete_to_peak(_profile(gap_m=60.0e3), _ionogram(cusp=_cusp(_fo())))
    assert est.flags["gap_m"] == pytest.approx(60.0e3, abs=300.0)
    assert est.flags["gap_scale_heights"] == pytest.approx(est.flags["gap_m"] / est.scale_height_m, rel=1e-6)
    assert est.flags["reaches_peak"] is False


def test_a_large_gap_is_still_estimated_and_flagged_not_withheld():
    comp, est = complete_to_peak(_profile(gap_m=180.0e3, top_m=560.0e3), _ionogram(cusp=_cusp(_fo())))
    assert np.isfinite([est.nmf2, est.hmf2_m, est.scale_height_m, est.hmf2_sigma_m]).all()
    assert est.flags["gap_scale_heights"] > 1.0 and est.flags["large_gap"] is True
    assert est.flags["status"] == "estimated"
    assert comp.alt_m.size > 40


def test_a_profile_that_reaches_the_peak_says_so():
    prof = _profile(gap_m=1.0e3, n=50)
    _, est = complete_to_peak(prof, _ionogram(cusp=_cusp(_fo())))
    assert est.flags["reaches_peak"] is True and est.flags["gap_m"] < 2.0e3


# -- the completed profile -----------------------------------------------------------------


def test_the_completed_profile_adds_masked_model_points_between_the_peak_and_the_measured_ones():
    prof = _profile(gap_m=60.0e3)
    comp, est = complete_to_peak(prof, _ionogram(cusp=_cusp(_fo())))
    mask = np.asarray(comp.flags["model_derived"], dtype=bool)
    assert mask.size == comp.alt_m.size == comp.ne.size and mask.any() and not mask.all()
    assert np.all(np.diff(comp.alt_m) > 0.0), "altitude stays ascending"
    assert np.array_equal(comp.alt_m[~mask], prof.alt_m) and np.array_equal(comp.ne[~mask], prof.ne)
    assert comp.alt_m[mask].min() == pytest.approx(est.hmf2_m, abs=1.0)
    assert comp.alt_m[mask].max() < prof.alt_m.min()
    assert comp.ne[mask].max() == pytest.approx(est.nmf2, rel=1e-3)
    assert comp.flags["peak"]["hmf2_m"] == est.hmf2_m
    assert comp.alt_cov_m2 is None, "the covariance of the measured part is not extended over the model"


def test_the_model_points_carry_a_sigma_that_is_not_the_measured_one():
    comp, _ = complete_to_peak(_profile(gap_m=60.0e3), _ionogram(cusp=_cusp(_fo())))
    mask = np.asarray(comp.flags["model_derived"], dtype=bool)
    assert comp.alt_sigma_m is not None and np.all(np.isfinite(comp.alt_sigma_m[mask])) and np.all(comp.alt_sigma_m[mask] > 0.0)
    assert comp.alt_sigma_m[mask].max() > comp.alt_sigma_m[~mask].max()


def test_the_input_profile_is_not_modified():
    prof = _profile(gap_m=60.0e3)
    alt, ne = prof.alt_m.copy(), prof.ne.copy()
    complete_to_peak(prof, _ionogram(cusp=_cusp(_fo())))
    assert np.array_equal(prof.alt_m, alt) and np.array_equal(prof.ne, ne) and "peak" not in prof.flags


def test_a_profile_with_no_trace_gets_no_estimate_and_no_exception():
    empty = DensityProfile(alt_m=np.empty(0), ne=np.empty(0), flags={"no_trace": True})
    comp, est = complete_to_peak(empty, _ionogram(cusp=_cusp(_fo())))
    assert est.flags["status"] == "no_estimate" and np.isnan(est.hmf2_m) and np.isnan(est.nmf2_sigma)
    assert comp.alt_m.size == 0


def test_too_few_points_to_fit_is_a_flagged_non_estimate():
    prof = DensityProfile(alt_m=np.array([400.0e3, 420.0e3]), ne=np.array([8.0e11, 7.0e11]), flags={"magnetoionic": True})
    _, est = complete_to_peak(prof, _ionogram(cusp=_cusp(_fo())))
    assert est.flags["status"] == "no_estimate" and est.flags["reason"]


def test_the_estimate_serialises():
    _, est = complete_to_peak(_profile(), _ionogram(cusp=_cusp(_fo())))
    d = est.as_dict()
    assert isinstance(est, PeakEstimate) and d["hmf2_m"] == est.hmf2_m and d["source"] == "cusp"
    import json

    json.dumps(d)


def test_the_truth_state_used_by_the_scorer_is_a_valid_alpha_chapman():
    """Guards the helper the L5 tests share: the Chapman tier's peak is where ``chapman_density`` puts it."""
    alt = np.linspace(150.0e3, 600.0e3, 4000)
    st = IonosphereState(alt_m=alt, ne=chapman_density(alt, NM, HM, HP), lat_deg=0.0, lon_deg=0.0, epoch="x", source="t")
    assert abs(alt[int(np.argmax(st.ne))] - HM) < 200.0


def test_degrees_of_freedom_count_the_prior_residual_and_the_three_parameters():
    from tss.l4_retrieval import peak as pk

    p = _profile(gap_m=60.0e3)
    a, ne = np.asarray(p.alt_m, dtype=float), np.asarray(p.ne, dtype=float)
    chol = np.eye(a.size) * 500.0
    nm = float(ne.max()) * 1.05
    with_prior = pk._fit("chapman", a, ne, chol, prior=(math.log(nm), 0.05))
    without = pk._fit("chapman", a, ne, chol, prior=None)
    assert with_prior["dof"] == a.size + 1 - 3 and without["dof"] == a.size - 3


# -- the upper bound on NmF2 (the foF2 ceiling test) --------------------------------------


def test_nmf2_is_bounded_above_by_the_window_level_and_the_bound_can_be_lifted():
    """A profile that ends far below the peak cannot take a foF2 above twice its highest level, unless ``nm_max_factor`` is raised."""
    prof = _profile(gap_m=120.0e3, hp=40.0e3, top_m=455.0e3, n=30)
    ig = _ionogram(cusp=_cusp(_fo()))
    top_level = float(np.max(prof.ne))
    assert NM > 4.0 * top_level
    _, default = complete_to_peak(prof, ig)
    _, explicit = complete_to_peak(prof, ig, nm_max_factor=4.0)
    assert default.nmf2 == explicit.nmf2 and default.hmf2_m == explicit.hmf2_m
    assert default.nmf2 <= 4.0 * top_level * (1.0 + 1e-9) and default.flags["fit_at_bound"]
    _, wide = complete_to_peak(prof, ig, nm_max_factor=1000.0)
    assert wide.nmf2 > 4.0 * top_level
