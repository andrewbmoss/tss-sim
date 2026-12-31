"""The field-included Zawdie absorption: limits of the complete index and a run on the pinned profiles."""

from __future__ import annotations

import numpy as np
import pytest

from tss.constants import plasma_frequency
from tss.l1_propagation.absorption import absorption_coefficient
from tss.l1_propagation.magnetoionic import appleton_hartree, refractive_index_squared
from tss.studies.zawdie_absorption_field import (
    NEPER_TO_DB,
    field_angle_rad,
    integration_grid,
    x_mode_db_per_km,
)

F_HZ = 5.0e6


def test_without_a_field_the_x_wave_absorbs_as_the_field_free_coefficient():
    ne = np.array([1.0e9, 1.0e10, 5.0e10, 1.0e11])
    nu = np.array([3.0e6, 1.0e5, 2.0e4, 5.0e3])
    got = x_mode_db_per_km(np.zeros(4), ne, nu, np.zeros(4), np.full(4, 0.6))
    want = absorption_coefficient(F_HZ, ne, nu) * 1000.0 * NEPER_TO_DB
    assert np.allclose(got, want, rtol=1e-9)


@pytest.mark.parametrize("theta_deg", [0.0, 37.0, 90.0])
def test_without_collisions_the_complete_index_is_the_collisionless_x_index(theta_deg):
    x = np.array([0.05, 0.2, 0.4, 0.6])
    f_ce = 1.3e6
    ne = x * (F_HZ / (plasma_frequency(1.0)))**2
    n = appleton_hartree(F_HZ, plasma_frequency(ne), f_ce, np.radians(theta_deg), 0.0, "X")
    want = refractive_index_squared(x, f_ce / F_HZ, np.radians(theta_deg), "X")
    assert np.allclose(np.real(n) ** 2, want, rtol=1e-9)
    assert np.allclose(np.imag(n), 0.0, atol=1e-12)


def test_the_field_raises_the_x_wave_absorption_where_the_wave_is_not_near_its_cutoff():
    ne = np.array([2.0e10])
    nu = np.array([5.0e4])
    free = x_mode_db_per_km(np.zeros(1), ne, nu, np.zeros(1), np.zeros(1))
    with_field = x_mode_db_per_km(np.zeros(1), ne, nu, np.array([37.0e-6]), np.radians([37.0]))
    assert with_field[0] > free[0]


def test_the_field_angle_is_the_angle_from_the_vertical():
    b_ned = np.array([[0.0, 1.0], [0.0, 0.0], [1.0, 1.0]])   # straight down; 45 degrees from the vertical
    assert np.allclose(np.degrees(field_angle_rad(b_ned)), [0.0, 45.0])


def test_the_grid_clusters_toward_the_cutoff_and_ends_on_it():
    g = integration_grid(65.0, 130.0)
    assert g[0] == 65.0 and g[-1] == 130.0 and np.all(np.diff(g) > 0)
    assert (g > 129.9).sum() > 50
