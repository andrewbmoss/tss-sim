"""WP5 Phase 5: the ionogram-mode part of INS-09 in L3 and L5.

The single sweep carries range and Doppler together.  The ephemeris gives the
closing speed at zero layer tilt, so that part of the bias can be predicted and,
on request, removed.  What a tilted layer adds is unknown to the processor and
is carried as a bound for a stated tilt.
"""

from __future__ import annotations

import json

import numpy as np
import pytest

from tss import sweep_law
from tss.constants import C_LIGHT
from tss.interfaces import EchoSet, Ionogram, PlatformState, SweepSchedule
from tss.l1_propagation.doppler import apparent_range_bias_m, doppler_shift_hz
from tss.l2_instrument.baseline import BaselineInstrument
from tss.l2_instrument.impairments import TransmitImpairments
from tss.l3_signal import BaselineSignalProcessing
from tss.l5_assessment.scoring import ionogram_metrics

K_F = 5.6e6
RANGE_M = 4.0e5


def _sweep(direction: int = 1) -> SweepSchedule:
    return sweep_law.stepped_schedule(2.0e6, 1.2e7, 26.8e-3, direction=direction)


def _platform(v_down_mps: float = 0.0, v_north_mps: float = 7600.0) -> PlatformState:
    return PlatformState(alt_m=8.0e5, lat_deg=0.0, lon_deg=0.0,
                         velocity_ned_mps=np.array([v_north_mps, 0.0, v_down_mps]))


def _record(v_closing_mps: float, sweep: SweepSchedule | None = None):
    """One noise-free L2 record of an echo near RANGE_M, one row per step, closing at ``v_closing_mps``.

    The range differs from step to step by up to 3 km, so that the range bins do not round
    every column the same way.
    """
    sweep = sweep or _sweep()
    f = np.asarray(sweep_law.step_centres_hz(sweep), dtype=float)
    r = RANGE_M + 3.0e3 * ((np.arange(f.size) * 0.618) % 1.0)
    echoes = EchoSet(
        freq_hz=f, mode=np.array(["O"] * f.size, dtype=object),
        group_delay_s=2.0 * r / C_LIGHT,
        amplitude_db=np.full(f.size, -100.0), absorption_db=np.zeros(f.size),
        doppler_hz=np.asarray(doppler_shift_hz(v_closing_mps, f)),
    )
    l2 = BaselineInstrument(quantise=False, thermal_noise=False,
                            impairments=TransmitImpairments(doppler=True))
    return l2.receive(echoes, sweep, np.random.default_rng(0))


def _l3(**kw) -> BaselineSignalProcessing:
    # fine range bins and no rate search: the shift under test is a few km, and a noise-free record
    return BaselineSignalProcessing(**{"extractor": "legacy", "n_frequencies": 24, "pad_factor": 16,
                                       "dispersion": "none", "ionogram_doppler": "off", **kw})


def _rates(freq_hz: np.ndarray, sweep: SweepSchedule) -> np.ndarray:
    return np.asarray(sweep_law.rate_hz_per_s(sweep, sweep_law.time_at_frequency_s(sweep, freq_hz)))


# -- the switch off ---------------------------------------------------------------


def test_the_default_is_the_correction_since_the_freeze_of_16_december_2026():
    assert BaselineSignalProcessing().ionogram_doppler == "correct"


def test_with_the_switch_off_the_doppler_fields_stay_empty_and_the_manifest_is_unchanged():
    ion = _l3().form_ionogram(_record(100.0), _platform(100.0))
    assert ion.doppler_mps is None and ion.residual_range_bias_m is None
    assert "residual_range_bias_cell_m" not in ion.flags
    record = _l3().describe()
    assert "ionogram_doppler" not in record and "doppler_tilt_bound_deg" not in record


def test_an_unknown_setting_is_refused():
    with pytest.raises(ValueError, match="ionogram_doppler"):
        _l3(ionogram_doppler="yes")


# -- the estimate ----------------------------------------------------------------


def test_the_estimate_leaves_the_ranges_alone_and_states_the_bias_left():
    signal, plat = _record(120.0), _platform(120.0)
    off = _l3().form_ionogram(signal, plat)
    on = _l3(ionogram_doppler="estimate").form_ionogram(signal, plat)
    np.testing.assert_array_equal(on.virtual_range_m, off.virtual_range_m)
    seen = np.isfinite(on.virtual_range_m[:, 0])
    assert seen.sum() >= 20
    np.testing.assert_allclose(on.doppler_mps[seen], 120.0)
    k = _rates(on.freq_hz[seen], signal.sweep)
    zero_tilt = np.abs(np.asarray(apparent_range_bias_m(120.0, on.freq_hz[seen], k)))
    tilt = np.abs(np.asarray(apparent_range_bias_m(7600.0 * np.sin(np.radians(5.0)), on.freq_hz[seen], k)))
    np.testing.assert_allclose(on.residual_range_bias_m[seen], zero_tilt + tilt, rtol=1e-12)
    assert on.flags["doppler_processing"]["mode"] == "estimate"
    assert on.flags["doppler_processing"]["tilt_bound_deg"] == 5.0
    json.dumps(on.flags["doppler_processing"])


def test_the_cell_is_the_unwindowed_resolution_of_one_dwell():
    """INS-09 counts in cells of c / (2 K_i T_dwell): 1.0 km above 3 MHz (requirements.yaml)."""
    ion = _l3(ionogram_doppler="estimate").form_ionogram(_record(0.0), _platform())
    cell = np.asarray(ion.flags["residual_range_bias_cell_m"])
    k = _rates(ion.freq_hz, _sweep())
    np.testing.assert_allclose(cell, C_LIGHT / (2.0 * k * 26.8e-3))
    assert np.median(cell) == pytest.approx(999.0, abs=2.0)


def test_the_correction_removes_the_ephemeris_term_and_leaves_the_tilt_bound():
    signal, plat = _record(120.0), _platform(120.0)
    off = _l3().form_ionogram(signal, plat)
    on = _l3(ionogram_doppler="correct", doppler_tilt_bound_deg=2.0).form_ionogram(signal, plat)
    seen = np.isfinite(off.virtual_range_m[:, 0])
    k = _rates(off.freq_hz[seen], signal.sweep)
    bias = np.asarray(apparent_range_bias_m(120.0, off.freq_hz[seen], k))
    np.testing.assert_allclose(on.virtual_range_m[seen, 0], off.virtual_range_m[seen, 0] - bias)
    tilt = np.abs(np.asarray(apparent_range_bias_m(7600.0 * np.sin(np.radians(2.0)), off.freq_hz[seen], k)))
    np.testing.assert_allclose(on.residual_range_bias_m[seen], tilt, rtol=1e-12)


def test_an_unseen_column_has_no_residual_and_no_velocity():
    ion = _l3(ionogram_doppler="estimate", exclude_below_m=1.0e7).form_ionogram(_record(0.0), _platform())
    assert np.all(np.isnan(ion.residual_range_bias_m)) and np.all(np.isnan(ion.doppler_mps))


def test_without_an_ephemeris_nothing_is_claimed():
    ion = _l3(ionogram_doppler="estimate").form_ionogram(_record(0.0), None)
    assert ion.doppler_mps is None and ion.residual_range_bias_m is None


@pytest.mark.parametrize("velocity_mps", [2000.0, -2000.0])
def test_the_predicted_bias_matches_the_injected_velocity_to_one_percent(velocity_mps):
    """The range shift L2 and L3 produce for a moving echo is the predicted one, so the
    corrected ranges return to the static record's."""
    l3 = dict(n_frequencies=200)     # as many columns as the sweep has steps to give
    still = _l3(**l3).form_ionogram(_record(0.0), _platform())
    moving = _l3(**l3).form_ionogram(_record(velocity_mps), _platform(velocity_mps))
    fixed = _l3(ionogram_doppler="correct", **l3).form_ionogram(_record(velocity_mps), _platform(velocity_mps))
    seen = (np.isfinite(still.virtual_range_m[:, 0]) & np.isfinite(moving.virtual_range_m[:, 0])
            & (still.freq_hz > 3.2e6) & (still.freq_hz < 1.18e7))   # the last step is clipped, so slower
    assert seen.sum() >= 40
    f = still.freq_hz[seen]
    predicted = np.asarray(apparent_range_bias_m(velocity_mps, f, _rates(f, _sweep())))
    measured = moving.virtual_range_m[seen, 0] - still.virtual_range_m[seen, 0]
    ratio = np.sum(measured * predicted) / np.sum(predicted**2)
    assert ratio == pytest.approx(1.0, abs=0.01)
    left = fixed.virtual_range_m[seen, 0] - still.virtual_range_m[seen, 0]
    assert np.sqrt(np.mean(left**2)) < 0.02 * np.sqrt(np.mean(predicted**2))


# -- L5 --------------------------------------------------------------------------


def _ion(residual, cell=None) -> Ionogram:
    flags = {"range_resolution_m": 5000.0}
    if cell is not None:
        flags["residual_range_bias_cell_m"] = cell
    return Ionogram(freq_hz=np.array([2.0e6, 1.0e7]), virtual_range_m=np.full((2, 1), 4.0e5),
                    snr_db=np.full((2, 1), 30.0), modes=("O",), flags=flags,
                    residual_range_bias_m=np.asarray(residual, dtype=float))


def test_each_sample_is_counted_in_its_own_cell():
    metrics = ionogram_metrics(_ion([1500.0, 1800.0], cell=[3000.0, 1000.0]))
    assert metrics["residual_range_bias_cells"] == pytest.approx(1.8)


def test_without_per_sample_cells_the_reported_resolution_is_used():
    assert ionogram_metrics(_ion([1500.0, np.nan]))["residual_range_bias_cells"] == pytest.approx(0.3)


def test_a_predicted_doppler_is_not_counted_as_a_resolved_one():
    """The field is filled from the ephemeris, so L5 must not read it as a measurement."""
    ion = _l3(ionogram_doppler="estimate").form_ionogram(_record(400.0), _platform(400.0))
    assert ion.doppler_mps is not None
    assert ionogram_metrics(ion)["doppler_resolved"] is False


def test_a_sample_whose_bound_is_over_its_cell_is_flagged():
    """``CELL_EXCEEDED`` of the drift-mode contract (docs/drift-mode.md, section 8)."""
    ion = _l3(ionogram_doppler="estimate").form_ionogram(_record(400.0), _platform(400.0))
    over = np.asarray(ion.flags["residual_range_bias_cell_exceeded"], dtype=bool)
    residual = np.asarray(ion.residual_range_bias_m, dtype=float)
    cell = np.asarray(ion.flags["residual_range_bias_cell_m"], dtype=float)
    np.testing.assert_array_equal(over, np.isfinite(residual) & (residual > cell))
    assert over.any() and not over.all()
