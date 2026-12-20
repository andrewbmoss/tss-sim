"""Code review fixes to the link budget (M-13, A-M02)."""

from __future__ import annotations

import pytest


def test_feed_loss_refers_the_antenna_and_feed_noise_to_the_lna(monkeypatch):
    """Code review M-13: with the signal at the LNA, ``T_sys = L T_ant + (1 - L) T_phys + T_rx``."""
    from tss.l2_instrument.linkbudget import T0_REF, SounderConfig, link_budget, undb

    base = SounderConfig()
    lossy = SounderConfig(feed_loss_db=-3.0)
    a, b = link_budget(5e6, base), link_budget(5e6, lossy)
    l_feed = undb(-3.0)
    t_phys = lossy.rx_antenna.physical_temperature
    t_rx = (undb(lossy.rx_noise_figure_db) - 1.0) * T0_REF
    assert b.system_temperature_k == pytest.approx(l_feed * b.antenna_temperature_k + (1.0 - l_feed) * t_phys + t_rx)
    assert a.system_temperature_k == pytest.approx(a.antenna_temperature_k + t_rx)    # no feed loss: unchanged


def test_a_tabulated_profile_has_a_peak_height_and_runs_through_the_budget():
    """Code review A-M02: ``reflection_height`` reads ``profile.hmf2``, which a tabulated profile now has."""
    import numpy as np

    from tss.l2_instrument.linkbudget import IonosphereProfile, TabulatedProfile, reflection_height

    h = np.linspace(100e3, 900e3, 801)
    chap = IonosphereProfile()
    tab = TabulatedProfile(h=h, ne_arr=np.asarray(chap.ne(h)), te_arr=np.full_like(h, 1500.0))
    assert tab.hmf2 == pytest.approx(chap.hmf2, abs=1e3)
    assert reflection_height(2e6, tab, 600e3) is not None
