"""Code review M-02: settings that change a result appear in ``describe()``."""

from __future__ import annotations

import json

import tss  # noqa: F401  (registers the tiers)
from tss.l2_instrument.fading import FadingModel
from tss.registry import build


def test_the_baseline_instrument_describes_its_fading_and_thermal_noise():
    off = build("l2", "baseline").describe()
    on = build("l2", "baseline", fading=FadingModel(tau_i_s=None, k_factor=float("inf"))).describe()
    assert off["fading"] is None and on["fading"]["k_factor"] == float("inf")
    assert off != on
    assert build("l2", "baseline", thermal_noise=False).describe()["thermal_noise"] is False
    json.dumps(on, allow_nan=True)


def test_the_drift_tier_describes_its_rough_patch_rule_and_sheet_branch():
    from tss.l3_signal.novel.sheet_branch import SheetBranch

    default = build("l3", "drift").describe()
    assert default["rough_patch"] == {"far_max": 0.0383, "edge_max": 0.0276}
    assert default["sheet_branch"] is None
    assert build("l3", "drift", rough_patch=None).describe()["rough_patch"] is None
    branch = SheetBranch(dip_deg=70.0, heading_deg=10.0)
    described = build("l3", "drift", sheet_branch=branch).describe()["sheet_branch"]
    assert described["dip_deg"] == 70.0 and described["profile"] is None
    json.dumps(described)


def test_the_ionogram_tier_describes_the_rate_search_looks():
    rate = build("l3", "baseline", dispersion="rate_search").describe()
    assert rate["rate_search_effective_looks"] > 0
    assert build("l3", "baseline", dispersion="blocks").describe()["rate_search_effective_looks"] is None
