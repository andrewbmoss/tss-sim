"""Code review A-H01: switching fading on leaves the other random draws as they were.

``Generator.spawn`` advances the parent's child counter, so a fading stream that
was spawned shifted the oscillator, leakage and canceller streams of every later
record.  A unit-gain fading model must therefore give the same samples as none.
"""

from __future__ import annotations

import numpy as np

from tss import sweep_law
from tss.interfaces import EchoSet
from tss.l2_instrument.baseline import BaselineInstrument
from tss.l2_instrument.fading import FadingModel
from tss.l2_instrument.impairments import TransmitImpairments
from tss.l2_instrument.oscillator import Oscillator


def _echo() -> EchoSet:
    return EchoSet(
        freq_hz=np.array([5.0e6]), mode=np.array(["O"], dtype=object),
        group_delay_s=np.array([3.3e-3]), amplitude_db=np.array([-100.0]),
        absorption_db=np.array([0.0]), flags=np.array(["facet:a"], dtype=object),
        doppler_hz=np.array([0.0]),
    )


def _samples(fading, n=4, seed=7):
    impairments = TransmitImpairments(oscillator=Oscillator(), phase_noise_floor_dbc_hz=-120.0)
    inst = BaselineInstrument(quantise=False, thermal_noise=False, impairments=impairments, fading=fading)
    rng = np.random.default_rng(np.random.SeedSequence(seed))
    records = inst.receive_sequence([_echo() for _ in range(n)], sweep_law.drift_mode(5.0e6),
                                    sweep_law.drift_mode_times(n), rng)
    return np.vstack([r.samples[0] for r in records])


def test_unit_gain_fading_gives_the_samples_of_no_fading():
    assert np.array_equal(_samples(None), _samples(FadingModel(tau_i_s=None)))


def test_fading_does_not_advance_the_generator_it_is_given():
    counts = []
    for fading in (None, FadingModel(tau_i_s=None)):
        inst = BaselineInstrument(quantise=False, thermal_noise=False, fading=fading)
        rng = np.random.default_rng(np.random.SeedSequence(3))
        inst.receive_sequence([_echo() for _ in range(2)], sweep_law.drift_mode(5.0e6),
                              sweep_law.drift_mode_times(2), rng)
        counts.append(rng.bit_generator.seed_seq.n_children_spawned)
    assert counts[0] == counts[1]


def test_the_fading_stream_is_reproducible_and_depends_on_the_seed():
    from tss.l2_instrument.baseline import _FADING_STREAM_KEY, _keyed_stream

    a = _keyed_stream(np.random.default_rng(np.random.SeedSequence(5)), _FADING_STREAM_KEY).standard_normal(4)
    b = _keyed_stream(np.random.default_rng(np.random.SeedSequence(5)), _FADING_STREAM_KEY).standard_normal(4)
    c = _keyed_stream(np.random.default_rng(np.random.SeedSequence(6)), _FADING_STREAM_KEY).standard_normal(4)
    assert np.array_equal(a, b) and not np.array_equal(a, c)
    # and it is not the first spawned child
    first = np.random.default_rng(np.random.SeedSequence(5)).spawn(1)[0].standard_normal(4)
    assert not np.array_equal(a, first)
