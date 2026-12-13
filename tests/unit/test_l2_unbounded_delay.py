"""An echo with an unbounded delay is ignored, and leaves the record as it would be without it."""

from __future__ import annotations

from dataclasses import replace

import numpy as np

from tss import sweep_law
from tss.config import load_yaml, resolve_path
from tss.constants import C_LIGHT
from tss.interfaces import EchoSet
from tss.l2_instrument import baseline
from tss.studies import wp6_depletion


def _echoes(delays_s):
    n = len(delays_s)
    return EchoSet(
        freq_hz=np.array([5.0e6 + 0.5e6 * i for i in range(n)]), mode=np.array(["O"] * n, dtype=object),
        group_delay_s=np.array(delays_s, dtype=float), amplitude_db=np.full(n, -80.0),
        absorption_db=np.zeros(n), flags=np.array([""] * n, dtype=object), source="test",
    )


def _record(echoes):
    # The baseline instrument as configured: its oscillator noise makes the impairment draw, whose size followed
    # the longest delay.
    cfg = load_yaml(resolve_path("instrument/baseline_6u.yaml"))
    inst = baseline.BaselineInstrument.from_config(cfg)
    sweep = sweep_law.stepped_schedule(4.0e6, 7.0e6, 0.0268)
    return inst.receive(echoes, sweep, np.random.default_rng(3))


def test_an_unbounded_delay_leaves_every_sample_as_it_was():
    near = 2.0 * 600e3 / C_LIGHT
    both = _echoes([near, 18653.0])
    alone = replace(both, **{k: getattr(both, k)[:1] for k in
                             ("freq_hz", "mode", "group_delay_s", "amplitude_db", "absorption_db", "flags")})
    a, b = _record(both), _record(alone)
    assert np.array_equal(a.samples, b.samples)
    assert a.flags["rows_delay_unbounded"] == 1
    assert "rows_delay_unbounded" not in b.flags
    assert a.flags["max_beat_frequency_hz"] == b.flags["max_beat_frequency_hz"]


def test_the_bound_is_the_one_the_depletion_studies_already_used():
    # They drop such echoes before the receiver, so the bound changes none of their records.  Their longest kept
    # delay is 1,876 s.
    assert baseline.MAX_ECHO_DELAY_S == wp6_depletion.MAX_ECHO_DELAY_S > 1876.0
