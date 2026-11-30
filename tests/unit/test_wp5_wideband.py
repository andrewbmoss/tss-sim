"""WP5 P4 step A3: the study ``wp5_wideband``, the wideband check at signal level.

Ported from the screen ``Plans/wp5_screening/wideband_check.py`` (D8, 2026-11-24), whose numbers
these tests hold the port to.  The study itself runs in a minute or two.
"""

from __future__ import annotations

import math

import numpy as np
import pytest

from tss.studies import STUDIES
from tss.studies import wp5_wideband as X


def test_the_study_is_registered():
    assert STUDIES["wp5_wideband"].status == "implemented"


def test_unknown_keys_are_refused():
    with pytest.raises(ValueError, match="unknown wp5_wideband keys"):
        X.settings({"wp5_wideband": {"nonsense": 1}})


def test_the_stationary_phase_echo_agrees_with_the_frequency_domain_sum():
    """The screen's check 0: 0.048 degrees."""
    assert np.degrees(X.check0()) < 0.1


def test_the_port_reproduces_a_row_of_the_screen_s_table():
    """``wideband_check.csv`` of 2026-11-24: free space, 2 MHz, 5 kHz, 500 km, -550 m/s."""
    v, f_eff, _, _ = X.drift_case(2.0e6, 5.0e3, 0.0, -550.0, 500e3)
    assert v["exact_conv_centre"] + 550.0 == pytest.approx(0.10069152805567683, rel=1e-5)
    assert v["exact_conv_eff"] + 550.0 == pytest.approx(0.0001286754093143827, rel=1e-3)
    assert f_eff / 1e6 == pytest.approx(1.9996343168139141, rel=1e-9)


def test_in_free_space_the_narrowband_model_follows_the_exact_echo_when_converted_at_the_effective_frequency():
    v, f_eff, _, _ = X.drift_case(5.0e6, 150e3, 0.0, 550.0, 500e3)
    assert abs(v["nbphase_eff_conv_eff"] - v["exact_conv_eff"]) < 1e-6
    assert abs(v["exact_conv_eff"] - 550.0) < 0.01
    assert 4.9e6 < f_eff < 5.1e6


def test_converting_at_the_sub_band_centre_costs_the_screen_s_error():
    """Condition 2: at 5 MHz and 150 kHz in the reference plasma the centre conversion errs by 2.7 m/s at 550 m/s (screen: 2.67)."""
    v, _, _, _ = X.drift_case(5.0e6, 150e3, 1.5e6, 550.0, 1000e3)
    assert abs(v["exact_conv_centre"] - 550.0) == pytest.approx(2.67, abs=0.15)  # screen: 2.67 at fN 1.5 MHz
    assert abs(v["exact_conv_eff"] - 550.0) < 0.01


def test_the_group_path_construction_is_wrong_by_the_screen_s_rate_in_plasma():
    """Condition 1: the stepped construction with the group delay reads 54 m/s too high at 5 MHz, 550 m/s."""
    v, _, _, _ = X.drift_case(5.0e6, 150e3, 1.5e6, 550.0, 1000e3)
    assert abs(v["nbgroup_conv_centre"] - v["exact_conv_centre"]) == pytest.approx(54.4, abs=1.0)


def test_the_phase_path_model_error_is_the_screen_s_at_3_mhz_in_the_reference_plasma():
    worst = max(abs(X.drift_case(3.0e6, 150e3, 1.5e6, rdot, r0)[0]["nbphase_eff_conv_eff"]
                    - X.drift_case(3.0e6, 150e3, 1.5e6, rdot, r0)[0]["exact_conv_eff"]) * 550.0 / abs(rdot)
                for rdot in (-550.0, 550.0) for r0 in (500e3, 1000e3))
    assert worst == pytest.approx(0.0186, abs=0.003)  # screen column (4)


def test_the_widest_sub_band_is_the_widest_inside_the_limit_at_every_larger_width_too():
    rows = [{"case": "c", "fc_mhz": 3.0, "b_khz": b, "r0_km": 500.0, "rdot_mps": 550.0, "model_err_nbphase_eff": e}
            for b, e in ((10.0, 0.01), (100.0, 0.1), (500.0, 0.4), (1000.0, 0.9))]
    table = X.widest_subband(rows, ("model_err_nbphase_eff",), limit_mps=0.5)
    assert table == [{"case": "c", "fc_mhz": 3.0, "column": "model_err_nbphase_eff", "widest_khz": 500.0}]
    assert X.widest_subband(rows, ("model_err_nbphase_eff",), limit_mps=0.001)[0]["widest_khz"] == 0.0


def test_the_ionogram_step_geometry_follows_the_exact_echo_within_a_metre():
    rows = X.ionogram_case(1.5e6, 1000.0, 500e3)
    assert rows and max(abs(r["d_step_m"]) for r in rows) < 1.0
    assert max(abs(r["d_sweepfrozen_m"]) for r in rows) > 1000.0  # the analytic tier's frozen geometry


@pytest.mark.slow
def test_the_tier_reads_a_large_drift_along_the_phase_path_and_at_the_effective_frequency():
    """Noise free, 5 MHz, 300 m/s: the screen's two wrong constructions would read 29 and 1.5 m/s off."""
    row = X.signal_read(5.0, 0.5, 300.0)
    assert math.isfinite(row["read_mps"]) and abs(row["err_mps"]) < 0.05
    assert abs(row["group_path_error_mps"]) > 20.0 and abs(row["centre_conversion_error_mps"]) > 0.5
    assert abs(row["err_mps"]) < 0.1 * abs(row["centre_conversion_error_mps"])
