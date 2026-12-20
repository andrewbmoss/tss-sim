"""The minimum on depletion crossings in L4 (WP6 P5): detect, segment, withhold."""

from __future__ import annotations

import numpy as np
import pytest

from tss.constants import density_from_plasma_frequency
from tss.interfaces import DensityProfile, Ionogram
from tss.l4_retrieval import depletion as d

F0 = 2.0e6
FREQ = F0 + 0.1e6 + 0.15e6 * np.arange(20)


def _ionogram(range_m: np.ndarray, *, f_n_prior: float | None = F0) -> Ionogram:
    r = np.asarray(range_m, dtype=float)[:, None]
    flags = {"tracker": {"priors": {"f_n_hz": f_n_prior}}}
    return Ionogram(freq_hz=FREQ.copy(), virtual_range_m=r, snr_db=np.full(r.shape, 20.0), modes=("O",), flags=flags)


def _level() -> np.ndarray:
    return 8.0e4 + 1.0e5 * (FREQ - FREQ[0]) / 1.0e6          # 100 km per MHz


def test_a_rising_trace_that_starts_at_the_spacecraft_is_left_alone():
    got = d.trace_signatures(FREQ, _level(), f0_hz=F0)
    assert not got["detected"] and got["signatures"] == []
    assert not d.detect_depletion_crossing(_ionogram(_level())).any()


def test_a_trace_that_starts_late_is_wholly_suspect():
    r = _level()
    r[:4] = np.nan                                            # first echo 0.7 MHz above f0
    got = d.trace_signatures(FREQ, r, f0_hz=F0)
    assert got["signatures"] == ["late_start"] and got["first_affected"] == 4
    mask = d.detect_depletion_crossing(_ionogram(r))
    np.testing.assert_array_equal(mask, np.isfinite(r))


def test_a_flat_stretch_after_a_step_marks_the_trace_from_the_step():
    r = _level()
    r[8:13] = r[8] + 6.0e4 + 500.0 * np.arange(5)             # a jump of 75 km, then 3 km per MHz
    r[13:] += 6.0e4
    got = d.trace_signatures(FREQ, r, f0_hz=F0)
    assert "flat" in got["signatures"] and got["first_affected"] == 8
    mask = d.detect_depletion_crossing(_ionogram(r))
    assert not mask[:8].any() and mask[8:].all()
    assert d.segment_trace(_ionogram(r), mask) == [(0, 8)]


def test_a_flat_stretch_with_no_step_before_it_marks_everything():
    r = _level()
    r[10:15] = r[10] - 1.0e3 * np.arange(5)
    r[15:] = r[14] + 1.5e4 * np.arange(1, 6)
    got = d.trace_signatures(FREQ, r, f0_hz=F0)
    assert got["detected"] and got["first_affected"] == 0


def test_without_a_starting_value_the_late_start_is_not_judged():
    r = _level()
    r[:4] = np.nan
    assert not d.trace_signatures(FREQ, r, f0_hz=None)["detected"]


def _profile(**flags) -> DensityProfile:
    f_n = np.concatenate(([F0], FREQ))[::-1]
    alt = np.linspace(3.0e5, 5.0e5, f_n.size)
    cov = np.diag(np.arange(1.0, f_n.size + 1.0))
    return DensityProfile(alt_m=alt, ne=density_from_plasma_frequency(f_n), alt_sigma_m=np.sqrt(np.diag(cov)), alt_cov_m2=cov,
                          flags={"start_plasma_hz": F0, "n_nonpositive_laminae": 0, **flags})


def test_a_clean_profile_keeps_every_level_and_says_it_was_looked_at():
    p = _profile()
    out = d.screen_depletion(p, _ionogram(_level()))
    np.testing.assert_array_equal(out.alt_m, p.alt_m)
    assert out.flags["depletion"]["detected"] is False and out.flags["depletion"]["withheld_levels"] == 0


def test_the_levels_from_the_crossing_down_are_withheld_not_passed_on():
    r = _level()
    r[8:13] = r[8] + 6.0e4 + 500.0 * np.arange(5)
    r[13:] += 6.0e4
    p = _profile()
    out = d.screen_depletion(p, _ionogram(r))
    rec = out.flags["depletion"]
    assert rec["detected"] and rec["affected_from_hz"] == pytest.approx(FREQ[8])
    assert out.alt_m.size == 9 and rec["withheld_levels"] == p.alt_m.size - 9    # f0 and eight levels
    assert out.alt_cov_m2.shape == (9, 9) and out.alt_sigma_m.size == 9
    assert rec["gap"].startswith("nothing below")
    assert out.flags["lowest_retrieved_alt_m"] == pytest.approx(out.alt_m.min())


def test_a_non_positive_lamina_is_a_signature_too():
    out = d.screen_depletion(_profile(n_nonpositive_laminae=1), _ionogram(_level()))
    assert out.flags["depletion"]["signatures"] == ["non_positive_lamina"]
    assert out.alt_m.size == 1                                                   # only the spacecraft's point


def test_no_trace_is_passed_through():
    p = DensityProfile(alt_m=np.empty(0), ne=np.empty(0), flags={"no_trace": True})
    assert d.screen_depletion(p, _ionogram(np.full(FREQ.size, np.nan))) is p


def test_inversion_across_a_crossing_stays_with_wp10():
    with pytest.raises(NotImplementedError, match="WP10"):
        d.invert_across_depletion(None, None)
    with pytest.raises(NotImplementedError, match="WP10"):
        d.detect_depletion_crossing(_ionogram(_level()), aoa_threshold_deg=10.0)


def test_the_pipeline_screens_only_when_the_campaign_says_so():
    from tss.config import load_yaml, resolve_path
    from tss.pipeline import Pipeline, build_tiers

    config = load_yaml(resolve_path("default"))
    tiers = build_tiers(config["tiers"])
    assert Pipeline(tiers).depletion_enabled is False
    on = Pipeline(tiers, depletion={"enabled": True, "late_hz": 5.0e5})
    assert on.depletion_enabled and on.depletion == {"late_hz": 5.0e5}
    assert on.describe()["depletion"] == {"enabled": True, "late_hz": 5.0e5}
    assert "depletion" not in Pipeline(tiers).describe()


def test_a_second_reading_is_judged_in_place_of_the_trace():
    clean, p = _level(), _profile()
    reading = clean.copy()
    reading[:4] = np.nan                                      # the second reading starts late; the trace does not
    out = d.screen_depletion(p, _ionogram(clean), reading=reading)
    assert out.flags["depletion"]["signatures"] == ["late_start"] and out.flags["depletion"]["reading"] == "second"
    assert d.screen_depletion(p, _ionogram(clean)).flags["depletion"]["reading"] == "trace"
    assert not d.screen_depletion(p, _ionogram(reading), reading=clean).flags["depletion"]["detected"]


def test_the_flat_stretch_window_can_be_set():
    r = _level()
    r[10:13] = r[10]                                          # three flat points
    assert not d.trace_signatures(FREQ, r, f0_hz=F0, window=4)["detected"]
    assert d.trace_signatures(FREQ, r, f0_hz=F0, window=3)["detected"]


def test_the_pipeline_reads_the_trace_unless_told_to_read_again():
    from tss.config import load_yaml, resolve_path
    from tss.pipeline import Pipeline, build_tiers

    tiers = build_tiers(load_yaml(resolve_path("default"))["tiers"])
    assert Pipeline(tiers, depletion={"enabled": True}).depletion_reader == "trace"
    on = Pipeline(tiers, depletion={"enabled": True, "reader": "second"})
    assert on.depletion_reader == "second" and on.depletion == {}
    assert on.describe()["depletion"] == {"enabled": True, "reader": "second"}
    with pytest.raises(ValueError, match="reader"):
        Pipeline(tiers, depletion={"enabled": True, "reader": "other"})


def test_a_second_reading_that_suspects_everything_withholds_every_level_of_the_trace():
    r = _level()
    reading = r.copy()
    reading[:6] = np.nan                                      # late start: the trace itself was read from column 0
    out = d.screen_depletion(_profile(), _ionogram(r), reading=reading)
    assert out.flags["depletion"]["signatures"] == ["late_start"]
    assert out.flags["depletion"]["affected_from_hz"] == pytest.approx(FREQ[0])
    assert out.alt_m.size == 1                                # only the spacecraft's point


def test_the_per_level_terms_of_the_budget_are_cut_with_the_levels():
    """Code review B-M02: ``sigma_terms_m`` follows the kept levels, so the peak fit still sees the common f0 term."""
    r = _level()
    r[8:13] = r[8] + 6.0e4 + 500.0 * np.arange(5)
    r[13:] += 6.0e4
    p = _profile()
    n = p.alt_m.size
    terms = {"f0": np.arange(float(n)).tolist(), "range": (10.0 * np.arange(float(n))).tolist()}
    p.flags["uncertainty"] = {"sigma_terms_m": terms, "model": "kept as it was"}
    out = d.screen_depletion(p, _ionogram(r))
    kept = out.alt_m.size
    assert kept == 9
    cut = out.flags["uncertainty"]["sigma_terms_m"]
    assert len(cut["f0"]) == kept and len(cut["range"]) == kept
    assert out.flags["uncertainty"]["model"] == "kept as it was"
    assert len(p.flags["uncertainty"]["sigma_terms_m"]["f0"]) == n       # the input is not changed
