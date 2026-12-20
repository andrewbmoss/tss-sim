"""Code review B-M01, B-M02 and B-M04."""

from __future__ import annotations

import numpy as np
import pytest

from tss.l3_signal.tracker import TrackerSettings, settings_from


@pytest.mark.parametrize("preset", ["current", "legacy", "pre_freeze"])
def test_settings_from_a_preset_equals_the_preset(preset):
    """B-M01: ``rise_relaxed`` and the other preset-dependent fields resolve as the constructor resolves them."""
    assert settings_from(preset=preset) == TrackerSettings(preset=preset)


def test_settings_from_refuses_an_unknown_key():
    with pytest.raises(TypeError, match="unknown tracker setting"):
        settings_from(no_such_setting=1)


def test_a_stretched_truth_reports_the_stretched_scale_height():
    """B-M04: ``thickness_factor`` multiplies ``plasma_scale_height_km`` as it multiplies the layer."""
    from tss.l0_ionosphere.chapman import ChapmanIonosphere
    from tss.l0_ionosphere.translated import TranslatedTruth

    alt = np.linspace(200e3, 700e3, 101)
    inner = ChapmanIonosphere()
    h0 = inner.state_at(0.0, 0.0, "2026-01-01T00:00:00Z", alt).extra["plasma_scale_height_km"]
    plain = TranslatedTruth(inner)
    stretched = TranslatedTruth(inner, thickness_factor=1.5)
    assert stretched.state_at(0.0, 0.0, "2026-01-01T00:00:00Z", alt).extra["plasma_scale_height_km"] == pytest.approx(1.5 * h0)
    assert plain.state_at(0.0, 0.0, "2026-01-01T00:00:00Z", alt).extra["plasma_scale_height_km"] == pytest.approx(h0)
