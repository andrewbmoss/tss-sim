"""Layer: tests
WP: WP7
Claims: C2
Status: implemented
Requirements: SCI-05, SCI-07

``trade_space.full.tracker``: tracker options for every cell of the full sweep (the 40 m rerun with the start rules on).
"""

from __future__ import annotations

import copy

from tss.studies import trade_space as ts


def test_with_tracker_sets_the_options_and_leaves_the_config_alone():
    cfg = {"tiers": {"l3": {"name": "baseline", "tracker": {"streak_snr_db": 6.0}}, "l5": "standard"}}
    before = copy.deepcopy(cfg)
    out = ts.with_tracker(cfg, {"ring_zero": True, "start_agree": True})
    assert out["tiers"]["l3"]["tracker"] == {"streak_snr_db": 6.0, "ring_zero": True, "start_agree": True}
    assert out["tiers"]["l5"] == "standard" and cfg == before


def test_with_tracker_takes_a_bare_tier_name_and_no_options_changes_nothing():
    out = ts.with_tracker({"tiers": {"l3": "baseline"}}, {"ring_zero": True})
    assert out["tiers"]["l3"] == {"name": "baseline", "tracker": {"ring_zero": True}}
    cfg = {"tiers": {"l3": "baseline"}}
    assert ts.with_tracker(cfg, {}) is cfg and ts.with_tracker(cfg, None) is cfg
