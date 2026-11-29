"""Route-one tilt map: closed forms and one forward-model spot check."""

from __future__ import annotations

import numpy as np
import pytest

from tss.studies import route_one as r1
from tss.studies import route_one_tilt_map as tm


def test_bias_is_vs_sin_tilt_scaled_by_index_ratio():
    assert tm.tilt_bias_mps(1.0, 0.5, 1.0) == pytest.approx(0.5 * 7600.0 * np.sin(np.radians(1.0)))
    assert tm.tilt_bias_mps(1.0, 0.9, 0.9) == pytest.approx(7600.0 * np.sin(np.radians(1.0)))


def test_allowance_inverts_the_bias():
    a = tm.tilt_allowance_deg(50.0, 10.0, 0.5, 0.95, linear=True)
    assert tm.tilt_bias_mps(a, 0.5, 0.95) + 10.0 == pytest.approx(50.0)
    assert tm.tilt_allowance_deg(50.0, 60.0, 0.5, 0.95, linear=True) == 0.0
    assert np.isnan(tm.tilt_allowance_deg(50.0, float("nan"), 0.5, 0.95, linear=True))


def test_group_path_reduces_to_depth_without_plasma():
    vac = tm.ExponentialTopside(f_n_sat_hz=1.0, scale_height_m=1e9)
    assert tm.vertical_group_path_m(vac, 5e6, 400e3) == pytest.approx(400e3, rel=1e-9)


def test_nyquist_limit_falls_with_frequency():
    prof = tm.PROFILES["ref_1p5MHz"]
    lim = []
    for f in (5e6, 20e6):
        mu_s = float(np.sqrt(prof.mu_squared(f, 0.0)))
        pg = tm.vertical_group_path_m(prof, f, prof.depth_for_mu(f, 0.5))
        lim.append(tm._nyquist_tilt_deg(f, mu_s, pg))
    assert lim[0] > lim[1] > 0.0


def test_the_residual_is_interpolated_between_measurements_and_scaled_above_them():
    measured = {3.0: 0.03, 5.0: 0.05, 10.0: 0.10}
    assert r1.shared_oscillator_at(5.0, measured) == pytest.approx(0.05)
    assert r1.shared_oscillator_at(7.5, measured) == pytest.approx(0.075)
    assert r1.shared_oscillator_at(20.0, measured) == pytest.approx(0.20)
    assert r1.shared_oscillator_at(2.0, measured) == pytest.approx(0.03)


def test_the_random_budget_is_the_shared_reference_total(monkeypatch):
    monkeypatch.setattr(tm, "PROFILES", {"ref_1p5MHz": tm.PROFILES["ref_1p5MHz"]})
    monkeypatch.setattr(tm, "FREQUENCIES_MHZ", (7.5,))
    monkeypatch.setattr(tm, "MU_FACET", (0.5,))
    residuals = r1.shared_oscillator_residuals(r1.oscillator_check_csv())
    (g,) = tm._grid(40, 1, residuals)
    assert g.oscillator_shared_mps == pytest.approx(r1.shared_oscillator_at(7.5, residuals))
    row = r1.route_one_budget(7.5e6, g.group_path_km * 1e3, f_n_sat_hz=1.5e6, n_trials=40, seed=1 + 7,
                              oscillator_shared_mps=g.oscillator_shared_mps)
    assert g.sigma_none_mps == pytest.approx(row.total_shared_mps)
    assert g.sigma_none_mps < row.total_mps - 1.0

