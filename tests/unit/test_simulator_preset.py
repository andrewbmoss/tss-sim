"""The simulator preset of the WP5 re-baseline, and the instrument overrides it goes through."""

from __future__ import annotations

import pytest

from tss.config import ConfigError, apply_simulator_preset, load_campaign
from tss.studies import base_config, instrument_config


def _switches(config):
    jitter = config["clutter"]["plasma_resonances"]["row_jitter"]
    return jitter, bool(instrument_config(config)["transmit_impairments"]["doppler"])


def test_the_defaults_are_the_rebaseline_simulator_since_the_freeze_of_16_december_2026():
    config = base_config([])
    assert _switches(config) == (1.0, True)
    assert "simulator_preset" not in config
    assert _switches(base_config(["simulator_preset=legacy"])) == (0.0, False)


def test_a_preset_named_on_the_command_line_sets_both_switches():
    assert _switches(base_config(["simulator_preset=rebaseline"])) == (1.0, True)
    assert _switches(base_config(["simulator_preset=legacy", "clutter.plasma_resonances.row_jitter=1"])) == (0.0, False)
    assert _switches(load_campaign("baseline", ["simulator_preset=rebaseline"]).config) == (1.0, True)


def test_the_override_reaches_one_key_of_one_block():
    config = base_config(["instrument_overrides.transmit_impairments.doppler=true"])
    block = instrument_config(config)["transmit_impairments"]
    plain = instrument_config(base_config([]))["transmit_impairments"]
    assert block == {**plain, "doppler": True}


def test_applying_a_preset_leaves_the_input_alone_and_refuses_an_unknown_name():
    config = base_config(["simulator_preset=legacy"])
    apply_simulator_preset(config, "rebaseline")
    assert _switches(config) == (0.0, False)
    with pytest.raises(ConfigError, match="simulator_preset"):
        apply_simulator_preset(config, "new")
