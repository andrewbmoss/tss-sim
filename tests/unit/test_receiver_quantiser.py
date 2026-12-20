"""The quantiser limits to the largest code of its mid-tread grid (code review A-L07)."""

from __future__ import annotations

import numpy as np
import pytest

from tss.l2_instrument.receiver import Receiver


def test_a_saturated_sample_is_limited_to_the_largest_code_not_to_a_value_between_codes():
    r = Receiver(n_bits=4, full_scale_dbm=0.0)
    clip_w = 1.0e-3
    fs = np.sqrt(clip_w)
    step = 2.0 * fs / 2**4
    q = r.quantise(np.array([10.0 * fs, -10.0 * fs, 0.9 * fs]), clip_w)
    assert q.real[0] == pytest.approx(fs - step) and q.real[1] == pytest.approx(-(fs - step))
    codes = q.real / step
    assert np.allclose(codes, np.round(codes)), "every output is a code of the grid"
