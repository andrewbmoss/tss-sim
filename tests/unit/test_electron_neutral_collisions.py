"""The optional Schunk and Nagy electron-neutral collision frequency (Zawdie et al. 2017, Eqs. 23 to 28)."""

from __future__ import annotations

import math

import numpy as np
import pytest

from tss.constants import collision_frequency
from tss.constants import electron_neutral_collision_frequency as nu_en


def test_each_species_matches_its_printed_polynomial_at_1000_k():
    te = 1000.0
    root = math.sqrt(te)
    # n(species) = 1e9 cm^-3 in each case; the expected values are the printed equations written out.
    assert nu_en(te, n_n2=1e9) == pytest.approx(2.33e-11 * 1e9 * (1 - 1.21e-4 * te) * te)
    assert nu_en(te, n_o2=1e9) == pytest.approx(1.82e-10 * 1e9 * (1 + 3.6e-2 * root) * root)
    assert nu_en(te, n_o=1e9) == pytest.approx(8.9e-11 * 1e9 * (1 + 5.7e-4 * te) * root)
    assert nu_en(te, n_he=1e9) == pytest.approx(4.6e-10 * 1e9 * root)
    assert nu_en(te, n_h=1e9) == pytest.approx(4.5e-9 * 1e9 * (1 - 1.35e-4 * te) * root)


def test_the_n2_term_is_linear_in_te_and_the_others_go_as_its_root():
    low, high = 200.0, 800.0
    assert nu_en(high, n_he=1e9) / nu_en(low, n_he=1e9) == pytest.approx(2.0)            # sqrt(4)
    n2 = nu_en(high, n_n2=1e9) / nu_en(low, n_n2=1e9)
    assert n2 == pytest.approx((high / low) * (1 - 1.21e-4 * high) / (1 - 1.21e-4 * low))


def test_the_terms_add_and_arrays_broadcast():
    te = np.array([300.0, 600.0, 1200.0])
    total = nu_en(te, 1e10, 2e9, 5e9, 1e6, 1e4)
    parts = (nu_en(te, n_n2=1e10) + nu_en(te, n_o2=2e9) + nu_en(te, n_o=5e9) + nu_en(te, n_he=1e6) + nu_en(te, n_h=1e4))
    assert np.allclose(total, parts, rtol=1e-12)
    assert total.shape == (3,)


def test_no_neutrals_gives_zero_and_the_default_collision_frequency_is_unchanged():
    assert nu_en(500.0) == 0.0
    # The Coulomb term alone, as before: 54.5 n[cm^-3] / Te^1.5 with n = 1e11 m^-3 and Te = 1000 K.
    assert collision_frequency(1e11, 1000.0) == pytest.approx(54.5 * 1e5 / 1000.0 ** 1.5)
