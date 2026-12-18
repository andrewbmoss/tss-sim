"""WP5 Phase 5: the INS-09 bias check by an up and a down sweep (``novel/sweep_pairing``)."""

from __future__ import annotations

import numpy as np
import pytest

from tss import sweep_law
from tss.interfaces import Ionogram, IonosphereState, PlatformState
from tss.l1_propagation.doppler import apparent_range_bias_m, residual_bias_second_order_m
from tss.l3_signal.novel import sweep_pairing as sp

F = np.linspace(2.0e6, 1.1e7, 10)
R = np.linspace(2.0e5, 5.0e5, 10)


def _sweeps():
    return tuple(sweep_law.stepped_schedule(2.0e6, 1.2e7, 26.8e-3, direction=d) for d in (1, -1))


def _rates(sweep, f=F):
    return np.asarray(sweep_law.rate_hz_per_s(sweep, sweep_law.time_at_frequency_s(sweep, f)))


def _ion(ranges_m, f=F, modes=("O",)) -> Ionogram:
    r = np.asarray(ranges_m, dtype=float)
    r = r[:, None] if r.ndim == 1 else r
    return Ionogram(freq_hz=np.asarray(f, dtype=float), virtual_range_m=r,
                    snr_db=np.full(r.shape, 30.0), modes=modes, flags={})


def _pair(v_up, v_down, ranges=R, **kw):
    """The two ionograms a flat echo gives when it closes at ``v_up`` and then ``v_down``."""
    up_sweep, down_sweep = _sweeps()
    up = ranges + np.asarray(apparent_range_bias_m(v_up, F, _rates(up_sweep), direction=1))
    down = ranges + np.asarray(apparent_range_bias_m(v_down, F, _rates(down_sweep), direction=-1))
    return sp.pair_sweeps(_ion(up), _ion(down), sweep_up=up_sweep, sweep_down=down_sweep, **kw)


def test_the_half_sum_is_exact_for_a_constant_velocity():
    pair = _pair(300.0, 300.0)
    np.testing.assert_allclose(pair.range_m[:, 0], R, rtol=1e-12)
    np.testing.assert_allclose(pair.range_rate_mps[:, 0], -300.0, rtol=1e-9)
    up_sweep, _ = _sweeps()
    np.testing.assert_allclose(pair.half_difference_m[:, 0],
                               apparent_range_bias_m(300.0, F, _rates(up_sweep)), rtol=1e-9)


def test_the_two_visits_of_a_frequency_are_between_zero_and_two_periods_apart():
    up_sweep, _ = _sweeps()
    pair = _pair(0.0, 0.0)
    period = up_sweep.sweep_period_s
    assert np.all(pair.separation_s >= 0.0) and np.all(pair.separation_s <= 2.0 * period)
    assert np.all(np.diff(pair.separation_s) < 0.0), "largest at the bottom of the band"
    edge = sp.visit_separation_s(np.array([2.0e6, 1.2e7]), *_sweeps())
    assert edge[0] == pytest.approx(2.0 * period, rel=0.02) and edge[1] == pytest.approx(0.0, abs=0.06)


def test_the_second_order_residual_matches_the_closed_form():
    """With an acceleration a the half-sum is off by exactly the bound of the doppler module."""
    a = 2.0
    sep = sp.visit_separation_s(F, *_sweeps())
    pair = _pair(300.0, 300.0 + a * sep, acceleration_mps2=a)
    k = _rates(_sweeps()[0])
    expect = np.array([float(residual_bias_second_order_m(a, f, ki, t)) for f, ki, t in zip(F, k, sep, strict=True)])
    np.testing.assert_allclose(pair.residual_m[:, 0], expect, rtol=1e-9)
    np.testing.assert_allclose(pair.range_m[:, 0] - R, expect, rtol=1e-6, atol=1e-6)
    np.testing.assert_allclose(sp.residual_bias_cells(pair, 1000.0)[:, 0], np.abs(expect) / 1000.0)


def test_a_bias_over_one_cell_is_flagged():
    pair = _pair(600.0, 600.0)
    cell = pair.cell_m
    np.testing.assert_array_equal(pair.flagged[:, 0], np.abs(pair.half_difference_m[:, 0]) > cell)
    assert pair.flagged[-1, 0] and not pair.flagged[0, 0]


def test_a_column_that_cannot_be_the_same_echo_is_not_paired():
    up_sweep, down_sweep = _sweeps()
    up, down = R.copy(), R.copy()
    down[4] += 8.0e4     # the other magnetoionic trace
    down[7] = np.nan
    pair = sp.pair_sweeps(_ion(up), _ion(down), sweep_up=up_sweep, sweep_down=down_sweep)
    assert np.isnan(pair.range_m[[4, 7], 0]).all() and not pair.flagged[[4, 7], 0].any()
    assert np.isfinite(np.delete(pair.range_m[:, 0], [4, 7])).all()


def test_columns_are_matched_by_frequency_and_modes_by_name():
    up_sweep, down_sweep = _sweeps()
    two = np.stack([R, R + 3.0e4], axis=1)
    up = _ion(two, modes=("O", "X"))
    down = _ion(two[::-1, ::-1], f=F[::-1], modes=("X", "O"))
    pair = sp.pair_sweeps(up, down, sweep_up=up_sweep, sweep_down=down_sweep)
    assert tuple(pair.modes) == ("O", "X")
    np.testing.assert_allclose(pair.range_m, two)


def test_the_members_must_be_one_up_and_one_down():
    up_sweep, _ = _sweeps()
    with pytest.raises(ValueError, match="down"):
        sp.pair_sweeps(_ion(R), _ion(R), sweep_up=up_sweep, sweep_down=up_sweep)


# -- the two-sweep record from the sequence path --------------------------------------------


def test_a_two_sweep_record_from_run_sequence_recovers_the_injected_velocity():
    """Full chain with noise and the tracker.  The down sweep needs its columns in ascending
    frequency and the echo-lag correction with its sign reversed, or the half-difference is
    several times the Doppler bias."""
    from tss.pipeline import Pipeline, build_tiers

    tiers = build_tiers({"l0": "chapman", "l1": "analytic", "l2": "baseline",
                         "l3": {"name": "baseline", "ionogram_doppler": "off"}})   # the Doppler in the pairing is its own
    sweeps = _sweeps()
    period = sweeps[0].sweep_period_s
    plat = PlatformState(alt_m=8.0e5, lat_deg=0.0, lon_deg=0.0, velocity_ned_mps=np.array([7600.0, 0.0, 400.0]),
                         epoch="2026-01-01T12:00:00Z")
    alt_m = np.arange(9.0e4, 2.0e6, 5.0e3)
    pipe = Pipeline(tiers, seed=1, keep_intermediates=True)
    freq = np.asarray(sweep_law.step_centres_hz(sweeps[0]))     # one echo row per step
    res = pipe.run_sequence("pair", sweep=list(sweeps), t_s=np.array([0.0, period]), platforms=[plat, plat],
                            alt_m=alt_m, epoch=plat.epoch, freq_hz=freq)
    up_rec, down_rec = res.sequence.records
    assert up_rec.sweep.direction == 1 and down_rec.sweep.direction == -1
    up, down = (tiers["l3"].form_ionogram(r, plat) for r in (up_rec, down_rec))
    pair = sp.pair_sweeps(up, down, sweep_up=up_rec.sweep, sweep_down=down_rec.sweep)
    ok = np.isfinite(pair.range_rate_mps[:, 0]) & (pair.freq_hz > 3.0e6)
    assert ok.sum() >= 5
    assert np.median(pair.range_rate_mps[ok, 0]) == pytest.approx(-400.0, rel=0.15)


def test_one_sweep_for_every_record_is_still_accepted():
    """``run_sequence`` with a single schedule is what it was."""
    from tss.l2_instrument.baseline import BaselineInstrument
    from tss.l2_instrument.impairments import TransmitImpairments
    from tss.l2_instrument.oscillator import Oscillator
    from tss.registry import build

    sweep = sweep_law.drift_mode(5.0e6)
    t = sweep_law.drift_mode_times(3)
    tier = build("l1", "facet", facets=[{"id": "f1", "depth_m": 2.0e5}])
    st = IonosphereState(alt_m=np.linspace(1e5, 6e5, 11), ne=np.full(11, 1e10))
    sets = [tier.echoes(st, PlatformState(alt_m=6e5, lat_deg=0, lon_deg=0, t_s=x), np.array([5.0e6]),
                        np.random.default_rng(0)) for x in t]
    l2 = BaselineInstrument(quantise=False, impairments=TransmitImpairments(oscillator=Oscillator(), doppler=True))
    one = l2.receive_sequence(sets, sweep, t, np.random.default_rng(4))
    each = l2.receive_sequence(sets, [sweep] * 3, t, np.random.default_rng(4))
    for a, b in zip(one, each, strict=True):
        np.testing.assert_array_equal(a.samples, b.samples)
    with pytest.raises(ValueError, match="sweep"):
        l2.receive_sequence(sets, [sweep] * 2, t, np.random.default_rng(4))
