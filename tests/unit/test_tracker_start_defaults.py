"""Layer: tests
WP: WP7
Claims: C2
Status: implemented
Requirements: SCI-05, SCI-07

The start rules that are the tracker defaults since 29 December 2026 (Andrew): ``ring_zero`` and ``start_agree`` on,
``start_support_floor`` off.  The earlier presets and the real-ISIS adapter keep the tracker they were run with.
"""

from __future__ import annotations

import pytest

from tss.l3_signal import isis_tracking as it
from tss.l3_signal import tracker as tr

NEW = {"ring_zero": True, "start_agree": True, "start_support_floor": False}
EARLIER = {"ring_zero": False, "start_agree": False, "start_support_floor": True}


def test_the_defaults_are_the_new_start_rules_and_the_ox_gap_rule():
    s = tr.TrackerSettings()
    assert {k: getattr(s, k) for k in NEW} == NEW
    assert s.start_support is True and s.ox_gap is True       # the O-to-X gap rule is a default too (29 December 2026)


def test_the_default_record_carries_the_new_rules():
    rec = tr.settings_record(tr.TrackerSettings())
    assert rec["ring_zero"] is True and rec["start_agree"] is True and rec["start_support_floor"] is False
    assert rec["ring_zero_m"] == 22.0e3 and rec["start_agree_columns"] == 3.0
    assert rec["ox_gap"] is True


@pytest.mark.parametrize("preset", ["legacy", "start_fix", "pre_freeze"])
def test_the_earlier_presets_restore_the_earlier_start_rules(preset):
    s = tr.TrackerSettings(preset=preset)
    assert {k: getattr(s, k) for k in EARLIER} == EARLIER
    rec = tr.settings_record(s)
    assert not any(k.startswith(("ring_zero", "start_agree", "start_support_floor")) for k in rec)


@pytest.mark.parametrize("preset", ["current", "low_start"])
def test_the_current_presets_take_the_new_defaults(preset):
    s = tr.TrackerSettings(preset=preset)
    assert {k: getattr(s, k) for k in NEW} == NEW


def test_the_real_isis_settings_keep_the_earlier_start_rules():
    s = tr.settings_from(**it.ISIS_SETTINGS)
    assert {k: getattr(s, k) for k in EARLIER} == EARLIER
