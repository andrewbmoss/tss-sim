"""The WP5 P5 exit study, ``wp5_ins09``: the injected tilt and the counting."""

from __future__ import annotations

import io

import numpy as np
import pytest

from tss.constants import density_from_plasma_frequency
from tss.figures import regenerate
from tss.interfaces import IonosphereState, PlatformState
from tss.l1_propagation.doppler import doppler_shift_hz
from tss.registry import build
from tss.studies import wp5_ins09 as s


def _state():
    alt = np.arange(9.0e4, 1.0e6, 5.0e3)
    ne = density_from_plasma_frequency(6.0e6) * np.exp(-(((alt - 3.0e5) / 1.0e5) ** 2))
    return IonosphereState(alt_m=alt, ne=ne, te=np.full(alt.shape, 1500.0))


def test_a_tilt_adds_the_horizontal_speed_to_the_echo_and_leaves_the_ephemeris_alone():
    l1 = build("l1", "analytic")
    plat = PlatformState(alt_m=8.0e5, lat_deg=0.0, lon_deg=0.0, velocity_ned_mps=np.array([7600.0, 0.0, 0.0]))
    f = np.array([3.0e6, 5.0e6])
    flat = l1.echoes(_state(), plat, f, np.random.default_rng(0))
    tilted = s.TiltedEchoes(l1, 5.0).echoes(_state(), plat, f, np.random.default_rng(0))
    np.testing.assert_array_equal(tilted.group_delay_s, flat.group_delay_s)
    assert np.all(flat.doppler_hz[np.isfinite(flat.doppler_hz)] == 0.0)
    v = 7600.0 * np.sin(np.radians(5.0))
    ok = np.isfinite(tilted.doppler_hz)
    mu_one = np.asarray(doppler_shift_hz(v, tilted.freq_hz[ok]))
    assert ok.any() and np.all(tilted.doppler_hz[ok] > 0.0) and np.all(tilted.doppler_hz[ok] <= mu_one + 1e-9)
    np.testing.assert_allclose(tilted.doppler_hz[ok], mu_one, rtol=0.05)
    assert np.all(plat.velocity_ned_mps == [7600.0, 0.0, 0.0])
    down = s.TiltedEchoes(l1, -5.0).echoes(_state(), plat, f, np.random.default_rng(0))
    np.testing.assert_allclose(down.doppler_hz[ok], -tilted.doppler_hz[ok])


def test_the_frequency_up_to_which_a_tilt_stays_inside_one_cell():
    """bias <= cell reduces to f <= c / (2 T_dwell v_h sin(tilt)), whatever the step's rate."""
    f = s.one_cell_frequency_hz(5.0, v_horizontal_mps=7613.0, dwell_s=0.0268)
    assert f == pytest.approx(8.43e6, rel=0.01)
    assert s.one_cell_frequency_hz(0.0, v_horizontal_mps=7613.0, dwell_s=0.0268) == np.inf


def test_the_summary_counts_samples_within_one_cell():
    rows = [
        {"profile": "a", "seed": 1, "tilt_deg": 0.0, "freq_hz": 3.0e6, "cell_m": 1000.0, "residual_m": 0.0,
         "shift_m": 0.0, "paired": True, "flagged": False},
        {"profile": "a", "seed": 1, "tilt_deg": 5.0, "freq_hz": 1.0e7, "cell_m": 1000.0, "residual_m": 1180.0,
         "shift_m": 500.0, "paired": True, "flagged": True},
        {"profile": "a", "seed": 1, "tilt_deg": 5.0, "freq_hz": 3.0e6, "cell_m": 1000.0, "residual_m": 350.0,
         "shift_m": float("nan"), "paired": False, "flagged": False},
    ]
    out = s.summarise(rows)
    assert out["n_samples"] == 3 and out["fraction_within_one_cell"] == pytest.approx(2.0 / 3.0)
    assert out["n_measured"] == 2 and out["fraction_measured_within_one_cell"] == 1.0
    assert out["by_tilt"]["5.0"]["fraction_within_one_cell"] == 0.5
    assert out["by_profile_at_max_tilt"]["a"]["n_samples"] == 2
    assert out["pairing"] == {"n_over": 1, "flagged_of_over": 1.0, "n_within": 1, "flagged_of_within": 0.0}


def test_the_measured_shift_is_set_against_the_predicted_one():
    """The median of measured over predicted, taken where the prediction is large enough to read."""
    base = {"profile": "a", "seed": 1, "tilt_deg": 5.0, "freq_hz": 8.0e6, "cell_m": 1000.0,
            "paired": False, "flagged": False}
    rows = [{**base, "residual_m": 500.0, "predicted_shift_m": -500.0, "shift_m": -450.0},
            {**base, "residual_m": 800.0, "predicted_shift_m": 800.0, "shift_m": 800.0},
            {**base, "residual_m": 900.0, "predicted_shift_m": -900.0, "shift_m": -9000.0},
            {**base, "residual_m": 10.0, "predicted_shift_m": -10.0, "shift_m": 400.0}]
    out = s.summarise(rows)
    assert out["median_measured_over_predicted"] == pytest.approx(1.0)


def test_the_noise_control_and_the_pair_are_set_beside_the_shift():
    """The control is the same scene and tilt 0 with other noise; the half difference of a pair is the up bias."""
    base = {"profile": "a", "seed": 1, "freq_hz": 8.0e6, "cell_m": 1000.0, "flagged": False}
    rows = [{**base, "tilt_deg": 0.0, "residual_m": 0.0, "predicted_shift_m": 0.0, "shift_m": 0.0,
             "control_shift_m": 300.0, "paired": True, "half_difference_m": 90.0},
            {**base, "tilt_deg": 5.0, "residual_m": 800.0, "predicted_shift_m": -800.0, "shift_m": -760.0,
             "control_shift_m": 4000.0, "paired": True, "half_difference_m": -600.0},
            {**base, "tilt_deg": 5.0, "residual_m": 700.0, "predicted_shift_m": -700.0, "shift_m": -700.0,
             "control_shift_m": float("nan"), "paired": False, "half_difference_m": float("nan")}]
    out = s.summarise(rows)
    # the control does not depend on the tilt, so it is counted once, on the zero-tilt rows
    assert out["n_control"] == 1 and out["fraction_control_within_one_cell"] == 1.0
    assert out["median_half_difference_over_predicted"] == pytest.approx(0.75)


def test_the_figure_draws_from_the_reference_run(tmp_path):
    """``wp5_ins09`` reads ``data/reference/wp5_rebaseline_ins09/wp5_ins09_samples.csv`` and draws both formats."""
    pytest.importorskip("matplotlib")
    out = tmp_path / "figures"
    assert regenerate("wp5_ins09", out, stream=io.StringIO()) == 0
    for ext in ("pdf", "png"):
        assert (out / f"wp5_ins09.{ext}").stat().st_size > 1000


def test_the_figure_reports_a_missing_table(tmp_path):
    pytest.importorskip("matplotlib")
    said = io.StringIO()
    assert regenerate("wp5_ins09", tmp_path / "out", stream=said, source=tmp_path / "absent.csv") == 3
    assert "absent.csv" in said.getvalue()
