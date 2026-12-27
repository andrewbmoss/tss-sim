"""Phase A5 of the oblique-echo plan: what the arrival-angle goal of SCI-25 asks of a vector receive."""

from __future__ import annotations

import math

from tss.studies import oblique_a5 as a5


def test_required_sigma_is_a_third_of_the_angle_beyond_the_tilt_allowance():
    assert math.isclose(a5.required_sigma_deg(40.0), (40.0 - a5.TILT_ALLOW_DEG) / a5.K_SIGMA)
    assert a5.required_sigma_deg(40.0) > a5.required_sigma_deg(20.0) > 0.0


def test_snr_needed_falls_as_the_allowed_sigma_grows_and_is_30_db_at_the_bound():
    assert math.isclose(a5.snr_for_sigma_db(2.0, 2.0), 30.0)
    assert a5.snr_for_sigma_db(4.0, 2.0) < a5.snr_for_sigma_db(2.0, 2.0)
    assert math.isclose(a5.snr_for_sigma_db(1.0, 2.0) - a5.snr_for_sigma_db(2.0, 2.0), 20.0 * math.log10(2.0))
