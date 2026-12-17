"""WP5 P4 step B1 (decision D4, 2026-12-01): the ROUGH_PATCH_SUSPECT flag of the drift tier.

A flag, not a rejection: it is off unless the tier is given a :class:`RoughPatchRule`, it never declines an echo and
it changes no number the tier makes.  It reads two measures that the tier records for every echo, the power away from
the peak and the peak contrast, each normalised by the echo's own SNR so that one threshold serves every SNR.
"""

from __future__ import annotations

import math

import numpy as np
import pytest

from tss import sweep_law
from tss.interfaces import PlatformState
from tss.l1_propagation import plate_echo as pe
from tss.l2_instrument.baseline import BaselineInstrument
from tss.l3_signal.drift import DriftProcessing, OnboardPrior, RoughPatchRule, rough_patch_measures
from tss.pipeline import Pipeline
from tss.registry import build

F = 5.0e6
DEPTH = pe.ExponentialTopside().depth_for_mu(F, 0.5)
FACET = {"id": "f1", "depth_m": DEPTH, "drift_mps": 25.0}
PRIOR = OnboardPrior.exponential(f_n_sat_hz=1.5e6, scale_height_m=200e3, ref_alt_m=600e3, source="truth")


def test_the_measures_are_shares_of_the_peak_with_the_noise_taken_out():
    """Far power: its excess over the noise, as a share of the peak.  Edge: the larger window end, less the noise."""
    field_var = 0.02  # 17 dB per sweep
    far, edge = rough_patch_measures(far_power_over_noise=1.0 + 0.30 / field_var, peak_contrast=1.0 / (0.05 + field_var),
                                     field_var=field_var)
    assert far == pytest.approx(0.30)
    assert edge == pytest.approx(0.05)


def test_the_measures_do_not_depend_on_the_snr_for_a_given_echo():
    """The same signal at two SNRs gives the same shares (this is what normalising by SNR is for)."""
    for var in (0.01, 0.1):
        far, edge = rough_patch_measures(far_power_over_noise=1.0 + 0.2 / var, peak_contrast=1.0 / (0.1 + var),
                                         field_var=var)
        assert far == pytest.approx(0.2) and edge == pytest.approx(0.1)


def test_no_far_samples_leaves_that_measure_blank_and_the_other_decides():
    far, edge = rough_patch_measures(far_power_over_noise=math.nan, peak_contrast=1.0 / 0.3, field_var=0.0)
    assert math.isnan(far) and edge == pytest.approx(0.3)
    rule = RoughPatchRule(far_max=0.1, edge_max=0.1)
    assert rule.suspect(far, edge)
    assert not rule.suspect(math.nan, 0.05)
    assert rule.suspect(0.2, 0.0)
    assert not rule.suspect(0.05, 0.05)
    assert not rule.suspect(math.nan, math.nan)


def test_a_rule_needs_nonnegative_thresholds():
    with pytest.raises(ValueError, match="threshold"):
        RoughPatchRule(far_max=-0.1, edge_max=0.1)
    with pytest.raises(ValueError, match="threshold"):
        RoughPatchRule(far_max=0.1, edge_max=math.nan)


def test_a_rule_that_records_only_never_flags():
    rule = RoughPatchRule.record_only()
    assert not rule.suspect(10.0, 10.0)


def _sequence(facet, n=91):
    tiers = {"l0": build("l0", "chapman"), "l1": build("l1", "facet", facets=[facet]),
             "l2": BaselineInstrument(quantise=False, thermal_noise=False)}
    t = sweep_law.drift_mode_times(n, t0_s=-(n // 2) / 45 - 1 / 90)
    plats = [PlatformState(alt_m=600e3, lat_deg=0.0, lon_deg=0.0) for _ in t]
    return Pipeline(tiers, seed=11).run_sequence("d", sweep=sweep_law.drift_mode(F), t_s=t, platforms=plats,
                                                  alt_m=np.linspace(100e3, 600e3, 101),
                                                  epoch="2026-01-01T12:00:00Z").sequence


@pytest.fixture(scope="module")
def sequences():
    halo = {**FACET, "halo": {"k": 3.0, "ratio": 2.0, "n_points": 60, "seed": 2}}  # forms a drift of 77 m/s
    alone = {**FACET, "halo": {"k": 0.0, "ratio": 2.0, "n_points": 60, "seed": 1}}  # the contrast test declines it
    return {"clean": _sequence(FACET), "patch": _sequence(halo), "declined": _sequence(alone)}


def test_without_the_option_the_tier_is_as_it_was(sequences):
    """With ``rough_patch=None`` (the default until the re-baseline freeze of 16 December 2026): no new product, no
    flag, and the same numbers as with the rule on."""
    seq = sequences["clean"]
    plain = DriftProcessing(prior=PRIOR, rough_patch=None).process_sequence(seq)
    ruled = DriftProcessing(prior=PRIOR, rough_patch=RoughPatchRule.record_only()).process_sequence(seq)
    assert "rough_far_fraction" not in plain.products and "rough_edge_fraction" not in plain.products
    assert all("ROUGH_PATCH_SUSPECT" not in f for f in plain.flags["echo_flags"])
    assert "rough_far_fraction" in ruled.products and "rough_edge_fraction" in ruled.products
    for name in plain.products:
        a, b = np.asarray(plain.products[name]), np.asarray(ruled.products[name])
        if a.dtype.kind in "fc":
            np.testing.assert_array_equal(a, b)
        else:
            assert list(a) == list(b)


def test_a_clean_facet_is_not_flagged_and_a_facet_in_a_halo_is(sequences):
    rule = RoughPatchRule(far_max=0.05, edge_max=0.05)
    clean = DriftProcessing(prior=PRIOR, rough_patch=rule).process_sequence(sequences["clean"])
    patch = DriftProcessing(prior=PRIOR, rough_patch=rule).process_sequence(sequences["patch"])
    assert not any("ROUGH_PATCH_SUSPECT" in f for f in clean.flags["echo_flags"])
    assert clean.products["rough_edge_fraction"][0] < 0.05
    assert any("ROUGH_PATCH_SUSPECT" in f for f in patch.flags["echo_flags"])
    assert math.isfinite(float(patch.products["drift_mps"][0]))  # flagged, and still read


def test_the_flag_does_not_decline_the_echo(sequences):
    """A flag, not a rejection: a flagged echo that formed a drift still has it."""
    rule = RoughPatchRule(far_max=0.0, edge_max=0.0)  # everything with a measure is flagged
    got = DriftProcessing(prior=PRIOR, rough_patch=rule).process_sequence(sequences["patch"])
    base = DriftProcessing(prior=PRIOR).process_sequence(sequences["patch"])
    np.testing.assert_array_equal(np.asarray(got.products["drift_mps"], dtype=float),
                                  np.asarray(base.products["drift_mps"], dtype=float))
    assert list(got.products["echo_class"]) == list(base.products["echo_class"])


def test_an_echo_that_forms_no_drift_is_not_flagged(sequences):
    """The flag speaks about a drift that was formed; a declined echo carries a decline, not a suspicion."""
    rule = RoughPatchRule(far_max=0.0, edge_max=0.0)
    got = DriftProcessing(prior=PRIOR, rough_patch=rule).process_sequence(sequences["declined"])
    assert not math.isfinite(float(got.products["drift_mps"][0]))
    assert all("ROUGH_PATCH_SUSPECT" not in f for f in got.flags["echo_flags"])
