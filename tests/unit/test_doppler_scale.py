"""WP5 P4 step A3: the Doppler-scale model of a moving echo, ``s(t - tau(t))``, in ``doppler.py``.

The platform sits in plasma and moves at range rate ``Rdot``.  The phase of the echo follows the
phase path and its envelope the group path (Budden 1961, eq. 10.14).  Both come from one
function, so ``tau_g = (1 / 2 pi) dPhi / df`` is a test of the pair, and the free-space and the
narrowband limits must follow from them.
"""

from __future__ import annotations

import numpy as np
import pytest

from tss.constants import C_LIGHT
from tss.l1_propagation import doppler as D

FN = 1.5e6


def _mu(f, fn=FN):
    return np.sqrt(1.0 - (fn / f) ** 2)


def test_the_phase_is_the_phase_path_of_the_receiver_in_plasma():
    f, t, r0, rdot = 3.0e6, 0.4, 500e3, 300.0
    got = D.doppler_scale_phase(f, t, r0, rdot, f_n_sat_hz=FN)
    assert got == pytest.approx(4.0 * np.pi * f / C_LIGHT * (r0 + _mu(f) * rdot * t), rel=1e-12)


def test_in_free_space_the_phase_is_the_carrier_through_the_delay():
    f, t, r0, rdot = 5.0e6, 0.7, 800e3, -400.0
    tau = 2.0 * (r0 + rdot * t) / C_LIGHT
    assert D.doppler_scale_phase(f, t, r0, rdot) == pytest.approx(2.0 * np.pi * f * tau, rel=1e-12)
    assert D.doppler_scale_group_delay_s(f, t, r0, rdot) == pytest.approx(tau, rel=1e-12)


@pytest.mark.parametrize("f", [2.0e6, 3.0e6, 5.0e6, 10.0e6])
def test_the_group_delay_is_the_frequency_derivative_of_the_phase(f):
    t, r0, rdot = 0.9, 600e3, 450.0
    h = 1.0
    d_phi = (D.doppler_scale_phase(f + h, t, r0, rdot, f_n_sat_hz=FN)
             - D.doppler_scale_phase(f - h, t, r0, rdot, f_n_sat_hz=FN)) / (2.0 * h)
    assert D.doppler_scale_group_delay_s(f, t, r0, rdot, f_n_sat_hz=FN) == pytest.approx(
        d_phi / (2.0 * np.pi), rel=1e-6)


def test_the_phase_rate_is_the_two_way_doppler_shift_with_the_refractive_index_at_the_platform():
    f, r0, rdot = 4.0e6, 500e3, 250.0
    h = 1e-3
    rate = (D.doppler_scale_phase(f, h, r0, rdot, f_n_sat_hz=FN)
            - D.doppler_scale_phase(f, -h, r0, rdot, f_n_sat_hz=FN)) / (2.0 * h) / (2.0 * np.pi)
    f_d = float(D.doppler_shift_hz(-rdot, f, mu_sat=_mu(f)))  # closing velocity is minus the range rate
    assert rate == pytest.approx(-f_d, rel=1e-9)


def test_the_group_delay_is_longer_than_the_phase_delay_for_a_receding_echo_in_plasma():
    """The envelope moves at the group path ``Rdot / mu``, the carrier at the phase path ``mu Rdot``."""
    f, t, r0, rdot = 3.0e6, 1.0, 500e3, 500.0
    phase_delay = D.doppler_scale_phase(f, t, r0, rdot, f_n_sat_hz=FN) / (2.0 * np.pi * f)
    assert D.doppler_scale_group_delay_s(f, t, r0, rdot, f_n_sat_hz=FN) > phase_delay


def test_a_frequency_at_or_below_the_platform_plasma_frequency_is_refused():
    with pytest.raises(ValueError, match="above the plasma frequency"):
        D.doppler_scale_phase(1.4e6, 0.0, 500e3, 100.0, f_n_sat_hz=FN)
