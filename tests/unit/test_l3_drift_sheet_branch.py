"""WP5 P4 step B3 (decision D2, 2026-12-01): the field-aligned branch of the drift tier.

Off by default.  With a :class:`SheetBranch` the tier accepts an echo that route one declined as extended when its
Doppler slope is the sheet's closed form, and reads its line-of-sight drift with the field-aligned estimator.
"""

from __future__ import annotations

import math

import numpy as np
import pytest

from tss.l3_signal.drift import DriftProcessing
from tss.l3_signal.novel.sheet_branch import SheetBranch, accepts, sheet_slope_ratio
from tss.studies import wp5_route_one as W
from tss.studies.wp5_campaign import SCENES

SCENE = {s.scene_id: s for s in SCENES}


def test_the_closed_form_slope_is_the_one_section_19_measured():
    """Dip 10 degrees (R_c 2310 km), 500 km above: the measured ratios 0.175, 0.22 to 0.23, 0.56 to 0.58."""
    h, rc = 500e3, 2310e3
    assert sheet_slope_ratio(0.0, h, rc) == pytest.approx(0.178, abs=0.005)
    assert sheet_slope_ratio(15.0, h, rc) == pytest.approx(0.235, abs=0.01)
    assert sheet_slope_ratio(45.0, h, rc) == pytest.approx(0.589, abs=0.02)
    assert sheet_slope_ratio(90.0, h, rc) == pytest.approx(1.0)


def test_the_branch_takes_the_dipole_curvature_of_its_dip():
    b = SheetBranch(dip_deg=10.0, heading_deg=0.0)
    assert 1.0e6 < b.curvature_radius_m() < 5.0e6
    assert b.predicted_ratio(500e3) == pytest.approx(sheet_slope_ratio(0.0, 500e3, b.curvature_radius_m()))


def test_acceptance_is_a_band_about_the_prediction():
    b = SheetBranch(dip_deg=10.0, heading_deg=0.0)
    r = b.predicted_ratio(500e3)
    assert accepts(b, r, 500e3) and accepts(b, 1.15 * r, 500e3)
    assert not accepts(b, 0.0, 500e3) and not accepts(b, 1.0, 500e3) and not accepts(b, math.nan, 500e3)


def test_a_branch_needs_a_positive_tolerance():
    with pytest.raises(ValueError, match="slope_tolerance"):
        SheetBranch(dip_deg=10.0, heading_deg=0.0, slope_tolerance=0.0)


@pytest.fixture(scope="module")
def sheet_sequences():
    out = {}
    for sid in ("S_free_dip10_psi0_phi5", "S_free_dip10_psi15_phi5", "C_free_5MHz_500km_t0_v25"):
        setup = W.scene_setup(SCENE[sid])
        out[sid] = (setup, W._straight(setup)["base"])
    return out


def _tier(setup, branch=None):
    return DriftProcessing(prior=W._prior(setup.medium), sheet_branch=branch)


def test_without_the_branch_the_sheet_is_declined_as_before(sheet_sequences):
    setup, seq = sheet_sequences["S_free_dip10_psi0_phi5"]
    prod = _tier(setup).process_sequence(seq)
    assert list(prod.products["echo_class"]) == ["extended"]
    assert not np.isfinite(float(prod.products["drift_mps"][0]))
    assert all("SHEET_BRANCH" not in f for flags in prod.flags["echo_flags"] for f in flags)


def test_with_the_branch_a_meridional_sheet_is_read_at_the_given_rotation(sheet_sequences):
    """Noise free, phi given: the TV's 0.38 m/s (free space, ``field_aligned_verify``)."""
    setup, seq = sheet_sequences["S_free_dip10_psi0_phi5"]
    branch = SheetBranch(dip_deg=10.0, heading_deg=0.0, phi_deg=5.0)
    prod = _tier(setup, branch).process_sequence(seq)
    assert prod.products["echo_class"][0] == "field_aligned_sheet"
    assert any(f.startswith("SHEET_BRANCH") for f in prod.flags["echo_flags"][0])
    assert prod.products["drift_mps"][0] == pytest.approx(setup.truth_mps, abs=0.5)


def test_phi_assumed_zero_leaves_the_second_order_error_on_a_meridional_track(sheet_sequences):
    """v_s sin(I) (1 - cos(phi)): 5.0 m/s at a dip of 10 degrees and phi of 5 degrees (TV Table c3sheet)."""
    setup, seq = sheet_sequences["S_free_dip10_psi0_phi5"]
    branch = SheetBranch(dip_deg=10.0, heading_deg=0.0, phi_deg=0.0, start_rotation_deg=5.0)
    prod = _tier(setup, branch).process_sequence(seq)
    err = float(prod.products["drift_mps"][0]) - setup.truth_mps
    assert abs(err) == pytest.approx(5.0, abs=0.6)


def test_off_the_meridian_phi_assumed_zero_is_first_order(sheet_sequences):
    """v_s sin(psi) sin(phi), about 167 m/s at 15 degrees and phi of 5 degrees."""
    setup, seq = sheet_sequences["S_free_dip10_psi15_phi5"]
    branch = SheetBranch(dip_deg=10.0, heading_deg=15.0, phi_deg=0.0, start_rotation_deg=5.0)
    prod = _tier(setup, branch).process_sequence(seq)
    err = float(prod.products["drift_mps"][0]) - setup.truth_mps
    assert 150.0 < abs(err) < 190.0


def test_a_branch_at_the_wrong_heading_does_not_accept_the_sheet(sheet_sequences):
    setup, seq = sheet_sequences["S_free_dip10_psi0_phi5"]
    branch = SheetBranch(dip_deg=10.0, heading_deg=45.0, phi_deg=5.0)
    prod = _tier(setup, branch).process_sequence(seq)
    assert prod.products["echo_class"][0] == "extended"


def test_an_extended_plate_is_not_accepted_as_a_sheet(sheet_sequences):
    """The 80 km tapered plate's Doppler does not sweep (slope near 0), a sheet's does."""
    setup, seq = sheet_sequences["C_free_5MHz_500km_t0_v25"]
    for heading in (0.0, 15.0, 45.0):
        prod = _tier(setup, SheetBranch(dip_deg=10.0, heading_deg=heading)).process_sequence(seq)
        assert all(c != "field_aligned_sheet" for c in prod.products["echo_class"])


def test_a_compact_facet_is_left_to_route_one():
    """A facet route one accepts never goes to the branch."""
    setup = W.scene_setup(SCENE["A_free_5MHz_500km_x0_v25"])
    seq = W._straight(setup)["base"]
    plain = DriftProcessing(prior=W._prior(setup.medium)).process_sequence(seq)
    branched = _tier(setup, SheetBranch(dip_deg=10.0, heading_deg=90.0)).process_sequence(seq)
    np.testing.assert_array_equal(np.asarray(plain.products["drift_mps"], dtype=float),
                                  np.asarray(branched.products["drift_mps"], dtype=float))
    assert list(plain.products["echo_class"]) == list(branched.products["echo_class"]) == ["compact_facet"]


# ---- the closed form of the error from the rotation about B (TV Table c3sheet), and what it gives ----

from tss.l3_signal.novel.sheet_branch import (  # noqa: E402
    phi_accuracy_deg,
    phi_error_mps,
    phi_max_deg,
)


@pytest.mark.parametrize(("dip", "phi", "want"), [(10.0, 5.0, 5.0), (10.0, 10.0, 20.0), (30.0, 5.0, 14.5),
                                                  (30.0, 10.0, 57.7), (0.0, 10.0, 0.0)])
def test_on_a_meridional_track_the_error_of_phi_assumed_zero_is_second_order(dip, phi, want):
    """TV Table c3sheet: v_s sin(I) (1 - cos(phi))."""
    assert abs(phi_error_mps(dip, 0.0, phi)) == pytest.approx(want, abs=0.06)


def test_off_the_meridian_it_is_first_order():
    """TV Table c3sheet: -167 m/s at 15 degrees and phi of 5 degrees (dip 10), -465 m/s at 45 degrees."""
    assert phi_error_mps(10.0, 15.0, 5.0) == pytest.approx(-167.0, abs=3.0)
    assert phi_error_mps(10.0, 45.0, 5.0) == pytest.approx(-465.0, abs=8.0)


def test_phi_max_is_the_rotation_that_uses_up_the_limit():
    for dip, heading in ((10.0, 0.0), (30.0, 0.0), (10.0, 2.0), (10.0, 5.0)):
        phi = phi_max_deg(dip, heading, 50.0)
        worst = max(abs(phi_error_mps(dip, heading, phi)), abs(phi_error_mps(dip, heading, -phi)))
        assert worst == pytest.approx(50.0, rel=2e-3)
    assert phi_max_deg(0.0, 0.0, 50.0) == math.inf  # at the dip equator on the meridian phi does nothing
    assert phi_max_deg(10.0, 15.0, 50.0) == pytest.approx(1.47, abs=0.05)
    assert phi_max_deg(10.0, 0.0, 50.0) > phi_max_deg(10.0, 0.0, 20.0)
    # Off the meridian the first-order term takes over and the window narrows with the heading.
    assert phi_max_deg(10.0, 15.0, 50.0) < phi_max_deg(10.0, 5.0, 50.0) < phi_max_deg(10.0, 2.0, 50.0)


def test_the_angle_accuracy_needed_falls_as_the_track_leaves_the_meridian():
    near = phi_accuracy_deg(10.0, 2.0, 5.0, 50.0)
    far = phi_accuracy_deg(10.0, 15.0, 5.0, 50.0)
    assert far < near
    assert far == pytest.approx(50.0 / (7600.0 * math.sin(math.radians(15.0)) * math.cos(math.radians(5.0))
                                        * math.pi / 180.0), rel=0.15)


def test_an_estimator_that_cannot_read_a_noisy_sheet_declines_it_with_a_flag(sheet_sequences, monkeypatch):
    """Found in the B3 run: at some noise draws the Doppler history was empty and the tier raised.  A flag instead."""
    from tss.l3_signal import drift

    def fail(*args, **kwargs):
        raise ValueError("zero-size array to reduction operation maximum which has no identity")

    monkeypatch.setattr(drift, "estimate_sheet_drift", fail)
    setup, seq = sheet_sequences["S_free_dip10_psi0_phi5"]
    prod = _tier(setup, SheetBranch(dip_deg=10.0, heading_deg=0.0, phi_deg=5.0)).process_sequence(seq)
    assert prod.products["echo_class"][0] == "extended"
    assert not np.isfinite(float(prod.products["drift_mps"][0]))
    assert any(f.startswith("SHEET_BRANCH_FAILED") for f in prod.flags["echo_flags"][0])
