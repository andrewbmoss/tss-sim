"""Unit tests for the propagated uncertainty of the lamination inversion (WP6 Phase 1a).

Three things are held here, in the order of ``Plans/WP6_P1_plan.md`` section 5:

* the covariance built from it, exact on a profile that really is piecewise
  linear in plasma frequency against height, and zero for zero input;
* the query helper that returns the height, and its sigma, at a requested
  plasma frequency, and the density sigma;
* the composition after an L4 tier, behind a switch that is off by default.

The Jacobian they are built on is tested in ``test_lamination_jacobian.py``.  The
field-free case is linear, so everything about it is exact to round-off.
"""

from __future__ import annotations

import numpy as np
import pytest

from tss.constants import density_from_plasma_frequency, plasma_frequency
from tss.interfaces import DensityProfile, Ionogram, PlatformState
from tss.l1_propagation.lamination import (
    constant_field,
    lamina_thicknesses_m,
    lamination_jacobian,
    lamination_matrix,
    virtual_range_from_laminae_m,
    virtual_range_from_laminae_magnetoionic_m,
)
from tss.l4_retrieval import error_budget as eb
from tss.l4_retrieval.lamination import LaminationRetrieval

ALT_S = 5.0e5
F0 = 1.5e6
F_H = 1.0e6
THETA = np.radians(40.0)


def _grid(n: int = 40) -> tuple[np.ndarray, np.ndarray]:
    """Sounding frequencies 4 % apart above F0 and lamina thicknesses of 3 to 12 km."""
    f = F0 * 1.04 ** np.arange(1, n + 1)
    t = 3.0e3 + 9.0e3 * np.abs(np.sin(0.7 * np.arange(n) + 0.3))
    return f, t


def _field_free_case(n: int = 40):
    f, t = _grid(n)
    return f, t, virtual_range_from_laminae_m(t, f, F0)


def _magnetoionic_case(n: int = 40):
    f, t = _grid(n)
    field = constant_field(F_H, THETA)
    return f, t, virtual_range_from_laminae_magnetoionic_m(t, f, F0, ALT_S, field), field


def _central(fun, x0: float, step: float) -> np.ndarray:
    return (fun(x0 + step) - fun(x0 - step)) / (2.0 * step)


# ---------------------------------------------------------------------------
# The covariance
# ---------------------------------------------------------------------------


def test_propagated_thickness_covariance_is_exact_for_a_piecewise_linear_profile():
    f, t, r = _field_free_case()
    sig = np.linspace(200.0, 400.0, f.size)
    c_t = eb.propagate_covariance(np.diag(sig**2), f, F0)
    g_inv = np.linalg.inv(lamination_matrix(f, F0))
    np.testing.assert_allclose(c_t, g_inv @ np.diag(sig**2) @ g_inv.T, rtol=1e-9, atol=1e-6)
    # exactness: the linear map reproduces a perturbed inversion, not just a formula
    dr = np.random.default_rng(1).normal(0.0, 1.0, f.size) * sig
    d_t = lamina_thicknesses_m(r + dr, f, F0) - t
    np.testing.assert_allclose(d_t, g_inv @ dr, rtol=1e-8, atol=1e-6)
    # the starting-value term, with the data needed to form it
    c_both = eb.propagate_covariance(np.diag(sig**2), f, F0, f_start_sigma_hz=5.0e3, virtual_range_m=r)
    j0 = lamination_jacobian(r, f, F0, wrt=("f0",))["f0"]
    np.testing.assert_allclose(c_both - c_t, 25.0e6 * np.outer(j0, j0), rtol=1e-8, atol=1e-6)


def test_the_starting_value_term_needs_the_ranges():
    f, _, _ = _field_free_case(6)
    with pytest.raises(ValueError, match="virtual_range_m"):
        eb.propagate_covariance(np.eye(6), f, F0, f_start_sigma_hz=1.0e3)


def test_a_zero_sigma_input_gives_zero_covariance():
    f, _, r = _field_free_case(10)
    c = eb.propagate_covariance(np.zeros((10, 10)), f, F0, f_start_sigma_hz=0.0, virtual_range_m=r)
    assert np.all(c == 0.0)


def test_height_covariance_is_the_cumulative_sum_of_the_thickness_covariance():
    f, _, r = _field_free_case(16)
    c_r = np.diag(np.full(16, 300.0**2))
    c_t = eb.propagate_covariance(c_r, f, F0, f_start_sigma_hz=4.0e3, virtual_range_m=r)
    c_z = eb.height_covariance_m2(c_r, f, F0, f_start_sigma_hz=4.0e3, virtual_range_m=r)
    tri = np.tril(np.ones((16, 16)))
    np.testing.assert_allclose(c_z, tri @ c_t @ tri.T, rtol=1e-10)
    assert np.allclose(c_z, c_z.T)
    assert np.min(np.linalg.eigvalsh(c_z)) >= -1e-9 * np.max(np.linalg.eigvalsh(c_z))
    # dense: an early error displaces everything below it, so the levels are correlated
    corr = c_z / np.sqrt(np.outer(np.diag(c_z), np.diag(c_z)))
    assert corr[0, -1] > 0.1


# ---------------------------------------------------------------------------
# The range sigma
# ---------------------------------------------------------------------------


def _ionogram(f, r, *, sigma=None, method="trace_floor", f_n=F0 * 0.99, **flags) -> Ionogram:
    base: dict = {"tracker": {"priors": {"f_n_hz": f_n, "f_n_method": method}}}
    if sigma is not None:
        base["range_sigma_m"] = np.broadcast_to(np.asarray(sigma, float), (f.size,)).reshape(-1, 1).tolist()
    base.update(flags)
    return Ionogram(freq_hz=f, virtual_range_m=r[:, None], snr_db=np.full((f.size, 1), 25.0),
                    modes=("O",), flags=base)


def test_range_covariance_reads_the_trackers_sigma_and_scales_it():
    f, _, r = _field_free_case(12)
    sig = np.linspace(100.0, 300.0, 12)
    ion = _ionogram(f, r, sigma=sig)
    np.testing.assert_allclose(np.diag(eb.range_covariance_m2(ion)), sig**2)
    np.testing.assert_allclose(np.diag(eb.range_covariance_m2(ion, scale=2.0)), 4.0 * sig**2)
    c = eb.range_covariance_m2(ion)
    assert np.all(c == np.diag(np.diag(c))), "diagonal until the calibration finds correlated residuals"


def test_range_covariance_follows_the_traced_points_only():
    f, _, r = _field_free_case(12)
    r = r.copy()
    r[[2, 7]] = np.nan
    sig = np.arange(12.0) * 10.0 + 100.0
    ion = _ionogram(f, r, sigma=sig)
    keep = np.isfinite(r)
    np.testing.assert_allclose(np.diag(eb.range_covariance_m2(ion)), sig[keep] ** 2)


def test_range_covariance_without_a_sigma_flag_uses_the_cell_and_otherwise_refuses():
    f, _, r = _field_free_case(8)
    ion = _ionogram(f, r)
    np.testing.assert_allclose(np.diag(eb.range_covariance_m2(ion, range_resolution_m=1.0e3)), 1.0e6 / 12.0)
    with pytest.raises(ValueError, match="sigma"):
        eb.range_covariance_m2(ion)


# ---------------------------------------------------------------------------
# The query helper and the density sigma
# ---------------------------------------------------------------------------


def _profile_with_cov(n: int = 12) -> DensityProfile:
    alt = np.linspace(3.0e5, 5.0e5, n)
    f_n = F0 * np.exp((5.0e5 - alt) / 1.6e5)
    x = alt - alt.mean()
    cov = 400.0**2 * np.exp(-np.abs(x[:, None] - x[None, :]) / 6.0e4) + 50.0**2 * np.eye(n)
    return DensityProfile(alt_m=alt, ne=density_from_plasma_frequency(f_n),
                          alt_sigma_m=np.sqrt(np.diag(cov)), alt_cov_m2=cov)


def test_the_query_returns_the_profiles_own_height_at_a_profile_frequency():
    p = _profile_with_cov()
    f_n = plasma_frequency(p.ne)
    for k in (0, 3, len(f_n) - 1):
        z, s = eb.height_at_plasma_frequency_m(p, f_n[k])
        assert z == pytest.approx(p.alt_m[k], abs=1e-6)
        assert s == pytest.approx(p.alt_sigma_m[k], rel=1e-9)


def test_the_query_interpolates_linearly_in_plasma_frequency_and_is_nan_outside():
    p = _profile_with_cov()
    f_n = plasma_frequency(p.ne)
    k = 4
    mid = 0.3 * f_n[k] + 0.7 * f_n[k + 1]
    z, s = eb.height_at_plasma_frequency_m(p, mid)
    assert z == pytest.approx(0.3 * p.alt_m[k] + 0.7 * p.alt_m[k + 1])
    w = np.zeros(len(f_n))
    w[k], w[k + 1] = 0.3, 0.7
    assert s == pytest.approx(np.sqrt(w @ p.alt_cov_m2 @ w))
    z_out, s_out = eb.height_at_plasma_frequency_m(p, np.array([f_n.min() * 0.9, f_n.max() * 1.1]))
    assert np.all(np.isnan(z_out)) and np.all(np.isnan(s_out))


def test_the_query_covariance_between_levels_is_symmetric_and_positive_semidefinite():
    p = _profile_with_cov()
    f_n = plasma_frequency(p.ne)
    req = np.array([f_n[2], 0.5 * (f_n[5] + f_n[6]), f_n[9]])
    z, c = eb.height_covariance_at_plasma_frequencies_m(p, req)
    assert z.shape == (3,) and c.shape == (3, 3)
    assert np.allclose(c, c.T)
    assert np.min(np.linalg.eigvalsh(c)) >= -1e-9
    # the covariance of two levels is the cross term of the profile's own, so the
    # heights at neighbouring frequencies are correlated, which is the reason
    # route two reads a covariance and not a diagonal
    assert c[0, 1] != 0.0


def test_the_query_without_a_covariance_has_no_sigma():
    p = _profile_with_cov()
    bare = DensityProfile(alt_m=p.alt_m, ne=p.ne)
    z, s = eb.height_at_plasma_frequency_m(bare, plasma_frequency(p.ne[3]))
    assert z == pytest.approx(p.alt_m[3], abs=1e-6) and np.isnan(s)


def test_density_sigma_is_the_density_gradient_times_the_height_sigma():
    alt = np.linspace(3.0e5, 5.0e5, 400)
    scale = 6.0e4
    ne = 1.0e12 * np.exp((alt - 5.0e5) / scale)
    sig_h = np.full(alt.size, 150.0)
    out = eb.density_sigma_m3(alt, ne, sig_h)
    exact = ne / scale * 150.0
    assert np.max(np.abs(out[1:-1] / exact[1:-1] - 1.0)) < 1e-3
    assert np.all(out >= 0.0)


# ---------------------------------------------------------------------------
# Composition after an L4 tier
# ---------------------------------------------------------------------------


def _platform() -> PlatformState:
    return PlatformState(alt_m=ALT_S, lat_deg=10.0, lon_deg=20.0, velocity_ned_mps=np.array([7600.0, 0.0, 0.0]),
                         epoch="2026-01-01T00:00:00Z")


@pytest.mark.parametrize("magnetoionic", [False, True])
def test_with_uncertainty_fills_the_profile_and_leaves_the_input_alone(magnetoionic):
    if magnetoionic:
        f, _, r, field = _magnetoionic_case(30)
    else:
        f, _, r = _field_free_case(30)
        field = None
    ion = _ionogram(f, r, sigma=250.0, method="trace_floor", f_n=F0 * 0.985)
    tier = LaminationRetrieval(magnetoionic=magnetoionic, field=field)
    prof = tier.invert(ion, _platform())
    assert prof.alt_cov_m2 is None and prof.alt_sigma_m is None
    out = eb.with_uncertainty(prof, ion, _platform(), l4=tier)
    assert prof.alt_cov_m2 is None, "the input is not modified"
    n = prof.alt_m.size
    assert out.alt_cov_m2.shape == (n, n)
    np.testing.assert_allclose(out.alt_cov_m2, out.alt_cov_m2.T, rtol=1e-9)
    np.testing.assert_allclose(out.alt_sigma_m, np.sqrt(np.diag(out.alt_cov_m2)), rtol=1e-12)
    # profile order is ascending altitude, so the spacecraft point is last and exact
    assert out.alt_m[-1] == pytest.approx(ALT_S)
    assert out.alt_sigma_m[-1] == 0.0 and np.all(out.alt_cov_m2[-1, :] == 0.0)
    assert np.all(out.alt_sigma_m[:-1] > 0.0)
    assert np.all(out.ne_sigma >= 0.0) and np.all(np.isfinite(out.ne_sigma))
    u = out.flags["uncertainty"]
    assert u["random_only"] is True and u["sounding_frequencies"] == "exact"
    assert u["f0_sigma_hz"] > 0.0 and u["starting_value"] == "onboard"
    assert out.flags["geometry"]["spacecraft_alt_m"] == ALT_S
    # dense: the levels share the starting-value error and the earlier range errors
    corr = out.alt_cov_m2[:-1, :-1] / np.outer(out.alt_sigma_m[:-1], out.alt_sigma_m[:-1])
    assert np.count_nonzero(np.abs(corr - np.eye(n - 1)) > 1e-3) > (n - 1)


def test_with_uncertainty_matches_the_covariance_terms_and_their_sum():
    f, _, r, field = _magnetoionic_case(24)
    ion = _ionogram(f, r, sigma=300.0, f_n=F0 * 0.99)
    tier = LaminationRetrieval(magnetoionic=True, field=field)
    prof = tier.invert(ion, _platform())
    out = eb.with_uncertainty(prof, ion, _platform(), l4=tier)
    terms = eb.covariance_terms(prof, ion, _platform(), l4=tier)
    assert set(terms) == {"range", "f0", "field"}
    assert np.all(terms["field"] == 0.0), "no field uncertainty until WP6 P3"
    np.testing.assert_allclose(terms["range"] + terms["f0"] + terms["field"], out.alt_cov_m2, rtol=1e-9, atol=1e-6)
    for c in terms.values():
        assert c.shape == out.alt_cov_m2.shape


def test_a_profile_with_no_trace_gets_no_sigma():
    f, _, r = _field_free_case(8)
    ion = _ionogram(f, np.full_like(r, np.nan), sigma=100.0)
    tier = LaminationRetrieval()
    prof = tier.invert(ion, _platform())
    assert prof.flags["no_trace"]
    out = eb.with_uncertainty(prof, ion, _platform(), l4=tier)
    assert out.alt_cov_m2 is None and out.alt_sigma_m is None and out.ne_sigma is None


def test_an_in_situ_start_has_no_starting_value_term_unless_one_is_given():
    f, _, r = _field_free_case(16)
    ion = _ionogram(f, r, sigma=200.0)
    tier = LaminationRetrieval(start_plasma_hz=F0)
    prof = tier.invert(ion, _platform())
    out = eb.with_uncertainty(prof, ion, _platform(), l4=tier)
    assert out.flags["uncertainty"]["f0_sigma_hz"] == 0.0
    assert np.all(eb.covariance_terms(prof, ion, _platform(), l4=tier)["f0"] == 0.0)
    out2 = eb.with_uncertainty(prof, ion, _platform(), l4=tier, f0_sigma_frac=0.005)
    assert out2.flags["uncertainty"]["f0_sigma_hz"] == pytest.approx(0.005 * F0)
    assert out2.alt_sigma_m[0] > out.alt_sigma_m[0]


def test_the_starting_sigma_rules():
    f, _, r = _field_free_case(16)
    ion = _ionogram(f, r, sigma=200.0)
    step = f[1] - f[0]
    assert eb.starting_value_sigma_hz(ion, F0 * 0.99, "onboard", rule="half_step") == pytest.approx(0.5 * (f[1] - f[0]), rel=0.1)
    uniform = eb.starting_value_sigma_hz(ion, F0 * 0.99, "onboard", rule="uniform")
    assert uniform == pytest.approx(step / np.sqrt(12.0), rel=0.1)
    assert eb.starting_value_sigma_hz(ion, F0, "in_situ") == 0.0
    assert eb.starting_value_sigma_hz(ion, F0, "truth") == 0.0
    with pytest.raises(ValueError, match="rule"):
        eb.starting_value_sigma_hz(ion, F0, "onboard", rule="nonsense")


def test_bias_budget_is_still_phase_1b():
    with pytest.raises(NotImplementedError, match="WP6"):
        eb.bias_budget_m(None, None)


def test_the_uncertainty_flags_carry_the_sigma_of_each_term():
    """The per-term sigmas (profile order) are recorded so that a study can split
    the budget without forming the Jacobian a second time."""
    f, _, r, field = _magnetoionic_case(20)
    ion = _ionogram(f, r, sigma=300.0, f_n=F0 * 0.99)
    tier = LaminationRetrieval(magnetoionic=True, field=field)
    prof = tier.invert(ion, _platform())
    out = eb.with_uncertainty(prof, ion, _platform(), l4=tier)
    terms = eb.covariance_terms(prof, ion, _platform(), l4=tier)
    got = out.flags["uncertainty"]["sigma_terms_m"]
    assert set(got) == {"range", "f0", "field"}
    for name, c in terms.items():
        np.testing.assert_allclose(got[name], np.sqrt(np.clip(np.diag(c), 0.0, None)), rtol=1e-12)
    total = np.sqrt(np.asarray(got["range"]) ** 2 + np.asarray(got["f0"]) ** 2 + np.asarray(got["field"]) ** 2)
    np.testing.assert_allclose(total, out.alt_sigma_m, rtol=1e-9)


# ---------------------------------------------------------------------------
# The starting value by quadrature over its bounded interval (WP6 Phase 1b)
# ---------------------------------------------------------------------------


def _quadrature_case(n: int = 24):
    f, _, r = _field_free_case(n)
    ion = _ionogram(f, r, sigma=300.0, f_n=f[0] - 0.5 * (f[1] - f[0]))
    tier = LaminationRetrieval()
    prof = tier.invert(ion, _platform())
    return f, r, ion, tier, prof


def test_the_quadrature_matches_a_dense_monte_carlo_over_the_uniform_interval():
    f, r, ion, tier, prof = _quadrature_case()
    f0 = prof.flags["start_plasma_hz"]
    half = 0.5 * (f[1] - f[0])
    rng = np.random.default_rng(11)
    draws = rng.uniform(f0 - half, min(f0 + half, f[0] * (1 - 1e-9)), 6000)
    zs = np.array([ALT_S - np.cumsum(lamina_thicknesses_m(r, f, d)) for d in draws])
    mc = np.std(zs, axis=0, ddof=1)
    out = eb.with_uncertainty(prof, ion, _platform(), l4=tier, f0_method="uniform_quadrature", f0_rule="uniform")
    got = np.asarray(out.flags["uncertainty"]["sigma_terms_m"]["f0"])[:-1][::-1]   # the soundings, lowest frequency first
    assert np.max(np.abs(got / mc - 1.0)) < 0.03
    assert out.flags["uncertainty"]["f0_method"] == "uniform_quadrature"


def test_a_narrow_interval_gives_the_linear_sigma():
    f, r, ion, tier, prof = _quadrature_case()
    f0 = prof.flags["start_plasma_hz"]
    width = 2.0e-4 * f0
    lin = eb.with_uncertainty(prof, ion, _platform(), l4=tier, f0_sigma_hz=width / np.sqrt(12.0))
    quad = eb.with_uncertainty(prof, ion, _platform(), l4=tier, f0_method="uniform_quadrature", f0_half_width_hz=0.5 * width)
    a = np.asarray(lin.flags["uncertainty"]["sigma_terms_m"]["f0"])
    b = np.asarray(quad.flags["uncertainty"]["sigma_terms_m"]["f0"])
    np.testing.assert_allclose(b, a, rtol=2e-3)


def test_the_interval_is_clipped_below_the_first_sounding():
    f, r, ion, tier, prof = _quadrature_case()
    f0 = prof.flags["start_plasma_hz"]
    out = eb.with_uncertainty(prof, ion, _platform(), l4=tier, f0_method="uniform_quadrature",
                              f0_half_width_hz=10.0 * (f[0] - f0))
    u = out.flags["uncertainty"]
    assert u["f0_interval_hz"][1] < f[0] and u["f0_interval_hz"][0] == pytest.approx(f0 - 10.0 * (f[0] - f0))
    assert np.all(np.isfinite(out.alt_sigma_m))


def test_the_quadrature_reports_the_shift_of_the_mean_height():
    f, r, ion, tier, prof = _quadrature_case()
    out = eb.with_uncertainty(prof, ion, _platform(), l4=tier, f0_method="uniform_quadrature")
    shift = np.asarray(out.flags["uncertainty"]["f0_mean_shift_m"])
    assert shift.shape == out.alt_m.shape and np.all(np.isfinite(shift))
    assert shift[-1] == 0.0, "the spacecraft point does not move"


def test_an_unknown_f0_method_is_refused():
    f, r, ion, tier, prof = _quadrature_case()
    with pytest.raises(ValueError, match="f0_method"):
        eb.with_uncertainty(prof, ion, _platform(), l4=tier, f0_method="nonsense")


def test_the_normal_quadrature_matches_a_truncated_normal_monte_carlo():
    """A start as wide as the first lamina: a normal sigma of the half step, cut off at the first sounding."""
    f, r, ion, tier, prof = _quadrature_case()
    f0 = prof.flags["start_plasma_hz"]
    sigma = 0.5 * (f[1] - f[0])
    rng = np.random.default_rng(5)
    d = rng.normal(f0, sigma, 20000)
    d = d[(d < f[0] * (1 - 1e-9)) & (d > 0.05 * f0)]
    zs = np.array([ALT_S - np.cumsum(lamina_thicknesses_m(r, f, v)) for v in d[:6000]])
    mc = np.std(zs, axis=0, ddof=1)
    out = eb.with_uncertainty(prof, ion, _platform(), l4=tier, f0_method="normal_quadrature", f0_sigma_hz=sigma)
    got = np.asarray(out.flags["uncertainty"]["sigma_terms_m"]["f0"])[:-1][::-1]
    assert np.max(np.abs(got / mc - 1.0)) < 0.04
    lin = eb.with_uncertainty(prof, ion, _platform(), l4=tier, f0_sigma_hz=sigma)
    lin_sigma = np.asarray(lin.flags["uncertainty"]["sigma_terms_m"]["f0"])[:-1][::-1]
    assert np.median(lin_sigma / mc) > 1.1, "the derivative overstates a start this wide"


def test_the_normal_quadrature_of_a_small_sigma_is_the_linear_one():
    f, r, ion, tier, prof = _quadrature_case()
    f0 = prof.flags["start_plasma_hz"]
    sigma = 1.0e-4 * f0
    lin = eb.with_uncertainty(prof, ion, _platform(), l4=tier, f0_sigma_hz=sigma)
    quad = eb.with_uncertainty(prof, ion, _platform(), l4=tier, f0_method="normal_quadrature", f0_sigma_hz=sigma)
    np.testing.assert_allclose(quad.flags["uncertainty"]["sigma_terms_m"]["f0"],
                               lin.flags["uncertainty"]["sigma_terms_m"]["f0"], rtol=3e-3)
