"""The tracker fixes of 2026-12-03: the range an echo reports, the smear correction and the start check.

WP6 Phase 1b found the clean samples read 3.6 km short of the truth virtual range
(the leading edge on the near skirt of the window's lobe, and the smear over a
dwell) and the onboard start rare gross errors.  Both fixes are on by default
since 5 December 2026 (Andrew); ``preset="legacy"`` gives back the P4 reading
that made the references of before then.
"""

from __future__ import annotations

from types import SimpleNamespace

import numpy as np
import pytest

from tss.l3_signal import tracker as tk

C = 299_792_458.0
K_F = 5.6e6          # Hz/s
T_S = 0.01           # s, the coherent block
PAD = 8
N = 1024


def _column(range_m: float, *, smear_m: float = 0.0, snr_db: float = 30.0) -> tuple[np.ndarray, np.ndarray, int]:
    """A Hann-windowed, zero-padded range spectrum of one echo (no noise), and its peak index.

    ``smear_m``: the echo's range moves linearly by this much over the block,
    centred on ``range_m`` (an uncompressed dispersive echo).
    """
    fs = N / T_S
    t = (np.arange(N) - 0.5 * (N - 1)) / fs
    r_t = range_m + smear_m * t / T_S
    beat = 2.0 * K_F * r_t / C
    phase = 2.0 * np.pi * np.cumsum(beat) / fs
    x = np.exp(1j * phase) * np.hanning(N)
    spec = np.abs(np.fft.fft(x, N * PAD))[: N * PAD // 2] / np.sum(np.hanning(N))
    pw = 20.0 * np.log10(np.maximum(spec, 1e-12)) + snr_db
    rng = np.arange(pw.size) * (fs / (N * PAD)) * C / (2.0 * K_F)
    return rng, pw, int(np.argmax(pw))


def _cell() -> float:
    return 1.5 * C / (2.0 * K_F * T_S)


def _run(rng: np.ndarray, pw: np.ndarray, k: int, policy: str) -> float:
    start = int(np.flatnonzero(pw > pw[k] - 40.0)[0])
    stop = int(np.flatnonzero(pw > pw[k] - 40.0)[-1]) + 1
    return tk.echo_range_m(rng, pw, start, k, stop, policy)


def test_the_defaults_carry_both_fixes():
    s = tk.TrackerSettings()
    assert s.edge_policy == "centroid" and s.dispersion_correction and s.f0_check
    assert (s.f0_check_steps, s.f0_offset_steps, s.centroid_db) == (12.0, 0.65, 6.0)
    with pytest.raises(ValueError, match="edge_policy"):
        tk.TrackerSettings(edge_policy="middle")


def test_the_legacy_preset_gives_back_the_p4_reading():
    s = tk.TrackerSettings(preset="legacy")
    assert s.edge_policy == "leading_edge" and not s.dispersion_correction and not s.f0_check
    # the other fields are untouched, and the legacy values may be repeated
    assert s.blend_policy == tk.TrackerSettings().blend_policy
    assert tk.TrackerSettings(preset="legacy", f0_check=False).f0_check is False
    with pytest.raises(ValueError, match="preset 'legacy'"):
        tk.TrackerSettings(preset="legacy", edge_policy="peak")
    with pytest.raises(ValueError, match="preset"):
        tk.TrackerSettings(preset="p3")


def test_the_leading_edge_reads_short_of_a_point_echo_and_the_peak_and_centroid_do_not():
    r0 = 400.0e3 + 0.37 * _cell()
    rng, pw, k = _column(r0)
    cell = _cell()
    lead = _run(rng, pw, k, "leading_edge")
    half = _run(rng, pw, k, "half_power")
    assert r0 - lead > 0.5 * cell                 # most of a lobe half-width short
    assert 0.0 < r0 - half < r0 - lead
    for policy in ("peak", "centroid"):
        assert abs(_run(rng, pw, k, policy) - r0) < 0.03 * cell


@pytest.mark.parametrize("cells", [2.0, 6.0, 15.0])
def test_a_smeared_echo_moves_the_edge_short_and_the_correction_puts_it_back(cells):
    cell = _cell()
    r0 = 600.0e3
    smear = cells * cell
    rng0, pw0, k0 = _column(r0)
    rng1, pw1, k1 = _column(r0, smear_m=smear)
    for policy in ("leading_edge", "half_power"):
        point = _run(rng0, pw0, k0, policy)
        smeared = _run(rng1, pw1, k1, policy)
        if cells >= 6.0:
            assert point - smeared > 0.05 * smear
        slope = smear / (K_F * T_S)                 # the trace slope that gives this smear
        corr = tk.smear_correction_m(slope, K_F, T_S, 0.0, cell_m=cell, policy=policy, cap_m=1.0e6)
        assert abs(smeared + corr - point) < 0.1 * cell
    for policy in ("peak", "centroid"):            # a linear smear does not move them
        assert abs(_run(rng1, pw1, k1, policy) - r0) < 0.1 * cell


def test_the_smear_correction_counts_only_what_the_rate_search_left():
    cell = _cell()
    slope = 0.4                                     # m per Hz: 6 cells over the block
    full = tk.smear_correction_m(slope, K_F, T_S, 0.0, cell_m=cell)
    assert full > 0.0
    assert tk.smear_correction_m(-slope, K_F, T_S, 0.0, cell_m=cell) == pytest.approx(full)
    gamma = slope * 2.0 * K_F**2 / C               # the rate that compresses it exactly
    assert tk.smear_correction_m(slope, K_F, T_S, gamma, cell_m=cell) == pytest.approx(0.0, abs=1e-6)
    assert 0.0 < tk.smear_correction_m(slope, K_F, T_S, 0.5 * gamma, cell_m=cell) < full
    assert tk.smear_correction_m(100.0, K_F, T_S, 0.0, cell_m=cell, cap_m=5.0e3) == 5.0e3
    assert tk.smear_correction_m(float("nan"), K_F, T_S, cell_m=cell) == 0.0
    assert tk.smear_correction_m(slope, K_F, T_S, cell_m=cell, policy="centroid") == 0.0
    assert tk.smear_correction_m(slope, K_F, T_S, cell_m=cell, window="blackman") == 0.0


def test_the_echo_lag_is_the_slope_times_the_sweep_over_the_delay():
    # 190 km on a slope of 78 km/MHz at 5.6 MHz/s: the echo left 7.1 kHz lower, 0.55 km short
    lag = tk.echo_lag_m(0.078, 5.6e6, 190.0e3)
    assert lag == pytest.approx(0.078 * 5.6e6 * 2.0 * 190.0e3 / C)
    assert 500.0 < lag < 600.0
    assert tk.echo_lag_m(-0.078, 5.6e6, 190.0e3) == pytest.approx(-lag)
    assert tk.echo_lag_m(float("nan"), 5.6e6, 190.0e3) == 0.0


def test_the_dwell_is_read_from_the_spectrum_axes():
    fs = N / T_S
    beat = np.arange(N * PAD // 2) * fs / (N * PAD)
    sp = SimpleNamespace(beat_hz=beat, range_m=beat * C / (2.0 * K_F), bin_spacing_m=fs / (N * PAD) * C / (2.0 * K_F),
                         range_resolution_m=1.5 * C / (2.0 * K_F * T_S), enbw_bins=1.5)
    k_f, t_s = tk.dwell_of(sp)
    assert k_f == pytest.approx(K_F) and t_s == pytest.approx(T_S)


def _pri(f_n, method, floor=float("nan")):
    return {"f_n_hz": f_n, "f_n_method": method, "trace_floor_hz": floor, "f_h_hz": 1.0e6, "f_x_hz": 0.0}


FREQ = 1.0e6 * 1.04 ** np.arange(40)                # 4 % steps, as A1


def _o_from(j: int) -> np.ndarray:
    r = np.full(FREQ.size, np.nan)
    r[j:] = 300.0e3
    return r


def test_a_start_at_or_above_the_lowest_o_sample_becomes_that_sample_less_the_offset():
    s = tk.TrackerSettings(f0_check=True, f0_offset_steps=0.65)
    j = 10
    step = 2.0 * tk._step_halfwidths(FREQ)[j]
    out = tk.check_start(_pri(FREQ[j] + 1.0, "trace_floor", FREQ[j] - 0.5 * step), FREQ, _o_from(j), s)
    assert out["f_n_hz"] == pytest.approx(FREQ[j] - 0.65 * step)
    assert out["f_n_method"] == "lowest_o_offset" and out["f0_check"] == "above_lowest_o"
    assert out["f_n_unchecked_method"] == "trace_floor"
    assert out["f_x_hz"] > out["f_n_hz"]


def test_a_single_resonance_far_below_the_floor_is_refused_and_a_resonance_pair_is_not():
    s = tk.TrackerSettings(f0_check=True, f0_check_steps=10.0)
    j = 30
    floor = FREQ[j] - 0.5 * 2.0 * tk._step_halfwidths(FREQ)[j]
    far = FREQ[5]                                    # about 25 steps under
    out = tk.check_start(_pri(far, "resonance", floor), FREQ, _o_from(j), s)
    assert out["f_n_hz"] == pytest.approx(floor) and out["f0_check"] == "far_below_floor"
    kept = tk.check_start(_pri(far, "resonance_pair", floor), FREQ, _o_from(j), s)
    assert kept["f_n_hz"] == far and kept["f0_check"] == "kept"
    near = tk.check_start(_pri(FREQ[25], "trace_start", floor), FREQ, _o_from(j), s)
    assert near["f_n_hz"] == FREQ[25]


def test_without_a_floor_a_far_start_falls_back_on_the_lowest_o_sample():
    s = tk.TrackerSettings(f0_check=True, f0_check_steps=10.0, f0_offset_steps=0.5)
    j = 30
    step = 2.0 * tk._step_halfwidths(FREQ)[j]
    out = tk.check_start(_pri(FREQ[2], "trace_start"), FREQ, _o_from(j), s)
    assert out["f_n_hz"] == pytest.approx(FREQ[j] - 0.5 * step) and out["f0_check"] == "far_below_lowest_o"
