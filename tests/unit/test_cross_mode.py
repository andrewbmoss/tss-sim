"""The cross-mode test (``tss.l4_retrieval.cross_mode``): the X trace the O-only profile predicts against the observed one.

Traces come from the forward model of the whole-ionogram fit, so the physics is not tested, only what the check does with a given trace:
it passes clean traces and real structure, reports a stray part of the O trace, and says that it cannot check when the X trace is too poor
to read or when the profile used the X trace.
"""

from __future__ import annotations

import dataclasses
import math

import numpy as np
import pytest

from tss.constants import density_from_plasma_frequency
from tss.interfaces import Ionogram, PlatformState
from tss.l4_retrieval import MagnetoionicLaminationRetrieval
from tss.l4_retrieval import lamination as lam
from tss.l4_retrieval import whole_fit as wf
from tss.l4_retrieval.cross_mode import DEFAULTS, cross_mode_check

FLD = lam.constant_field(1.0e6, math.radians(30.0))
H_SAT = 1400.0e3
F0 = 1.5e6
FO = 8.0e6
NM = float(density_from_plasma_frequency(FO))
HM = 300.0e3
NE_SAT = float(density_from_plasma_frequency(F0))
PLAT = PlatformState(alt_m=H_SAT, lat_deg=0.0, lon_deg=0.0, epoch="2000-01-01T00:00:00Z")


def _ne_of_h(ledge: float = 0.0):
    lay = wf._chapman_layer(np.array([math.log(NM), HM / 1e3, 0.3]), NE_SAT, H_SAT)
    h0 = float(lay.height_of_ne(np.array([0.2 * NM]))[0])

    def ne(h):
        h = np.asarray(h, dtype=float)
        return lay.ne_of_h(h) * np.exp(ledge * np.exp(-0.5 * ((h - h0) / 25.0e3) ** 2))

    return ne


def _ionogram(*, ledge: float = 0.0, stray: bool = False, x: bool = True, x_noise_m: float = 4.0e3, seed: int = 1) -> Ionogram:
    ne = _ne_of_h(ledge)
    f = np.arange(1.6e6, 9.2e6, 0.05e6)
    rng = np.random.default_rng(seed)
    ro = wf.forward_range_profile_m(f, "O", ne, HM, H_SAT, FLD)
    rx = wf.forward_range_profile_m(f, "X", ne, HM, H_SAT, FLD)
    ro = np.where(f <= 0.9 * FO, ro, np.nan)
    if stray:
        seg = (f >= 0.45 * FO) & (f <= 0.6 * FO)
        ro = np.where(seg, ro * 1.15, ro)
    rx = np.where(f >= 1.2 * F0, rx, np.nan) if x else np.full(f.shape, np.nan)
    vr = np.stack([ro + rng.normal(0.0, 4.0e3, f.size), rx + rng.normal(0.0, x_noise_m, f.size)], axis=1)
    flags = {"range_sigma_m": np.full(f.size, 4.3e3), "tracker": {"priors": {"f_n_hz": F0}, "cusp": {"fo_hz": FO}}}
    return Ionogram(freq_hz=f, virtual_range_m=vr, snr_db=np.full(vr.shape, np.nan), modes=("O", "X"), flags=flags)


def _profile(ion: Ionogram):
    ion_o = Ionogram(freq_hz=ion.freq_hz, virtual_range_m=ion.virtual_range_m[:, :1], snr_db=np.full((ion.freq_hz.size, 1), np.nan),
                     modes=("O",), flags=ion.flags)
    return MagnetoionicLaminationRetrieval(field=FLD).invert(ion_o, PLAT)


def test_clean_traces_are_consistent():
    ion = _ionogram()
    res = cross_mode_check(ion, _profile(ion), PLAT, FLD)
    assert res.verdict == "consistent", res
    assert res.n_compared >= DEFAULTS["min_samples"]
    assert res.median_abs_km < 10.0


def test_real_structure_is_consistent():
    ion = _ionogram(ledge=0.1)
    res = cross_mode_check(ion, _profile(ion), PLAT, FLD)
    assert res.verdict == "consistent", res
    assert res.bands == []


def test_a_stray_part_of_the_o_trace_is_inconsistent_and_located():
    ion = _ionogram(stray=True)
    res = cross_mode_check(ion, _profile(ion), PLAT, FLD)
    assert res.verdict == "inconsistent", res
    assert res.bands
    assert max(b["f_hi_hz"] for b in res.bands) >= 0.4 * FO


def test_a_profile_that_used_the_x_trace_cannot_test_it():
    ion = _ionogram()
    prof = _profile(ion)
    used = dataclasses.replace(prof, flags={**(prof.flags or {}), "x_trace_used": True})
    res = cross_mode_check(ion, used, PLAT, FLD)
    assert res.verdict == "cannot_check"
    assert "X trace" in res.reason


def test_a_scattered_x_trace_is_not_reported_as_a_fault():
    ion = _ionogram(x_noise_m=80.0e3)
    res = cross_mode_check(ion, _profile(ion), PLAT, FLD)
    assert res.verdict == "cannot_check"
    assert "scattered" in res.reason


def test_too_few_x_samples_cannot_be_checked():
    ion = _ionogram(x=False)
    res = cross_mode_check(ion, _profile(ion), PLAT, FLD)
    assert res.verdict == "cannot_check"


def test_unknown_settings_are_refused():
    ion = _ionogram()
    with pytest.raises(ValueError, match="unknown settings"):
        cross_mode_check(ion, _profile(ion), PLAT, FLD, nope=1)
