"""The ``wp6_scaled_f2`` study (WP6, scaled-F2 test on ISIS-2): selection, the ionogram built from a TOPIST trace,
the TOPIST-consistency rule and the per-pass comparison.

Everything here reads the one real TOPIST file in ``tests/fixtures/topist`` (and copies of it with a field changed);
nothing touches the network.  The inversion itself is tested elsewhere; here the inputs it is given, the rule that
chooses the passes and the numbers that are compared are held to what the study says they are.
"""

from __future__ import annotations

import dataclasses
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pytest

from tss.data import spdf_topist as tp
from tss.interfaces import DensityProfile
from tss.studies import STUDIES
from tss.studies import wp6_scaled_f2 as sf

FIXTURE = Path(__file__).resolve().parents[1] / "fixtures" / "topist" / "1976081T205850_ott_isis2_topist_avg_bin.asc"


@pytest.fixture(scope="module")
def rec() -> tp.TopistRecord:
    return tp.read_topist(FIXTURE)


def test_the_study_is_registered_for_wp6_and_c2():
    s = STUDIES["wp6_scaled_f2"]
    assert s.work_packages == ("WP6",) and "C2" in s.claims and "SCI-01" in s.requirements


# -- the selection rule -----------------------------------------------------------------------------


def test_the_fixture_pass_is_selected_and_the_rule_says_so(rec):
    ok, why = sf.selectable(rec)
    assert ok and why == "selected"


@pytest.mark.parametrize(
    ("change", "reason"),
    [
        ({"conclusion_code": 73}, "conclusion_code"),
        ({"conclusion_code": 51}, "conclusion_code"),
        ({"quality": 1}, "quality"),
        ({"fof2_mhz": 0.0}, "no_scaled_peak"),
        ({"hmf2_km": 0.0}, "no_scaled_peak"),
        ({"cutoffs_mhz": (0.5, 0.0, 1.0, 1.2)}, "no_cutoff_at_satellite"),
        ({"fof2_mhz": 0.5}, "foF2_below_cutoff"),
    ],
)
def test_a_pass_that_breaks_the_rule_is_refused_with_the_reason(rec, change, reason):
    ok, why = sf.selectable(dataclasses.replace(rec, **change))
    assert not ok and why == reason


def test_too_few_o_points_is_refused(rec):
    few = dataclasses.replace(rec, o_range_km=np.where(np.arange(rec.o_range_km.size) < 5, rec.o_range_km, 0.0))
    ok, why = sf.selectable(few)
    assert not ok and why == "o_points"


def test_quality_2_is_accepted_and_the_minimum_is_a_setting(rec):
    q2 = dataclasses.replace(rec, quality=2)
    assert sf.selectable(q2)[0] and not sf.selectable(q2, min_quality=3)[0]


# -- classes ------------------------------------------------------------------------------------------


def test_the_class_is_latitude_band_by_light(rec):
    c = sf.classify(rec)
    assert c["lat_band"] in ("low", "mid", "high") and c["light"] in ("day", "twilight", "night")
    assert sf.classify(dataclasses.replace(rec, lat_deg=10.0, zenith_deg=40.0)) == {"lat_band": "low", "light": "day"}
    assert sf.classify(dataclasses.replace(rec, lat_deg=-70.0, zenith_deg=120.0)) == {"lat_band": "high", "light": "night"}
    assert sf.classify(dataclasses.replace(rec, lat_deg=45.0, zenith_deg=95.0)) == {"lat_band": "mid", "light": "twilight"}


# -- the ionogram built from a TOPIST trace -------------------------------------------------------------


def test_the_ionogram_carries_the_o_trace_on_topists_own_frequency_grid(rec):
    ion = sf.build_ionogram(rec)
    f, r = rec.o_trace_mhz_km
    assert np.array_equal(ion.freq_hz, rec.freq_mhz * 1e6)
    o = ion.virtual_range_m[:, 0]
    assert np.isfinite(o).sum() == f.size
    assert np.allclose(np.sort(ion.freq_hz[np.isfinite(o)]), f * 1e6)
    assert np.allclose(np.sort(o[np.isfinite(o)]), np.sort(r) * 1e3)
    assert ion.modes == ("O", "X")


def test_the_x_trace_goes_in_the_x_column(rec):
    ion = sf.build_ionogram(rec)
    f, r = rec.x_trace_mhz_km
    assert np.isfinite(ion.virtual_range_m[:, 1]).sum() == f.size


def test_the_tracker_flags_carry_the_start_and_the_cusp_and_a_range_sigma(rec):
    ion = sf.build_ionogram(rec)
    tr = ion.flags["tracker"]
    assert tr["priors"]["f_n_hz"] == pytest.approx(rec.f_n_mhz * 1e6)
    assert tr["cusp"]["fo_hz"] == pytest.approx(rec.fof2_mhz * 1e6)
    sig = np.asarray(ion.flags["range_sigma_m"])
    assert sig.shape == ion.freq_hz.shape and np.all(sig >= 15.0e3 / np.sqrt(12.0) - 1e-9)


def test_without_the_scaled_foF2_the_cusp_is_left_out(rec):
    ion = sf.build_ionogram(rec, fo_prior=False)
    assert "cusp" not in ion.flags["tracker"] and ion.flags["tracker"]["priors"]["f_n_hz"] > 0.0


def test_a_mask_drops_samples_from_the_trace(rec):
    f, _ = rec.o_trace_mhz_km
    keep = np.ones(f.size, dtype=bool)
    keep[:3] = False
    ion = sf.build_ionogram(rec, keep=keep)
    assert np.isfinite(ion.virtual_range_m[:, 0]).sum() == f.size - 3


def test_the_platform_is_the_satellite_at_its_height_and_time(rec):
    p = sf.platform_for(rec)
    assert p.alt_m == pytest.approx(rec.sat_alt_km * 1e3) and p.lat_deg == pytest.approx(rec.lat_deg)
    assert p.epoch == "1976-03-21T20:58:50Z"


# -- TOPIST's own fit as a check on its trace ----------------------------------------------------------------


def test_the_range_the_toppist_profile_implies_matches_its_trace_beyond_the_first_points(rec):
    f, r = rec.o_trace_mhz_km
    implied = sf.implied_trace_km(rec)
    assert implied.shape == r.shape
    res = implied - r
    assert abs(np.median(res)) < 15.0
    assert res[0] > 100.0, "the first point, 982 km at 1.258 MHz, is one TOPIST's own function does not reproduce"


def test_the_consistency_mask_drops_the_samples_the_fit_does_not_reproduce(rec):
    keep = sf.consistent_mask(rec)
    f, r = rec.o_trace_mhz_km
    assert keep.shape == r.shape and not keep[0]
    assert keep.mean() > 0.85, "only a small part of the trace is dropped"
    assert keep[len(keep) // 2:].all() or keep[len(keep) // 2:].mean() > 0.9


def test_the_mask_never_drops_a_trace_that_the_fit_reproduces(rec):
    _, r = rec.o_trace_mhz_km
    implied = sf.implied_trace_km(rec)
    o = rec.o_range_km.copy()
    o[o > 0.0] = np.where(np.isfinite(implied), implied, r)
    assert sf.consistent_mask(dataclasses.replace(rec, o_range_km=o)).all()


# -- the comparison ---------------------------------------------------------------------------------------------


def _profile_from_topist(rec, shift_m: float = 0.0, sigma_m: float = 5.0e3) -> DensityProfile:
    from tss.constants import density_from_plasma_frequency

    f, h = rec.true_height_mhz_km
    n = f.size
    return DensityProfile(alt_m=h * 1e3 + shift_m, ne=density_from_plasma_frequency(f * 1e6), alt_sigma_m=np.full(n, sigma_m),
                          flags={"alt_sigma_total_m": np.full(n, sigma_m).tolist()})


def test_a_profile_equal_to_topists_has_no_difference(rec):
    d = sf.profile_difference(_profile_from_topist(rec), rec)
    assert d["n"] > 100 and d["dh_median_km"] == pytest.approx(0.0, abs=1e-6) and d["dh_rms_km"] == pytest.approx(0.0, abs=1e-6)
    assert d["within_1sigma"] == d["n"] and d["within_2sigma"] == d["n"]


def test_a_shifted_profile_is_read_as_the_shift_and_counted_against_its_sigma(rec):
    d = sf.profile_difference(_profile_from_topist(rec, shift_m=12.0e3, sigma_m=5.0e3), rec)
    assert d["dh_median_km"] == pytest.approx(12.0) and d["within_1sigma"] == 0 and d["within_2sigma"] == 0
    d3 = sf.profile_difference(_profile_from_topist(rec, shift_m=12.0e3, sigma_m=8.0e3), rec)
    assert d3["within_1sigma"] == 0 and d3["within_2sigma"] == d3["n"]


def test_the_difference_is_taken_only_where_topists_profile_exists(rec):
    f, _ = rec.true_height_mhz_km
    wide = _profile_from_topist(rec)
    d = sf.profile_difference(wide, rec)
    assert d["n"] == f.size


def test_quartiles_and_coverage_helpers():
    q = sf.quartiles([1.0, 2.0, 3.0, 4.0, 5.0])
    assert q == {"n": 5, "q1": 2.0, "median": 3.0, "q3": 4.0}
    assert sf.quartiles([])["n"] == 0 and np.isnan(sf.quartiles([])["median"])
    assert sf.coverage([0.5, 1.5, 2.5, float("nan")]) == {"n": 3, "within_1sigma": pytest.approx(1 / 3), "within_2sigma": pytest.approx(2 / 3)}


# -- one pass through the whole path (the inversion is real, the uncertainty switch is off for speed) ----------------


def test_one_pass_gives_a_row_with_the_toppist_scaled_values_and_ours(rec):
    row = sf.run_pass(FIXTURE, variant="as_scaled", uncertainty=False)
    assert row["error"] == "" and row["variant"] == "as_scaled"
    assert row["hmf2_topist_km"] == pytest.approx(rec.hmf2_km) and row["fof2_topist_mhz"] == pytest.approx(rec.fof2_mhz)
    assert np.isfinite(row["hmf2_ours_km"]) and row["n_profile_points"] > 100
    assert row["lat_band"] and row["light"] and row["quality"] == rec.quality


def test_the_free_variant_does_not_use_the_scaled_foF2(rec):
    row = sf.run_pass(FIXTURE, variant="free_fo", uncertainty=False)
    assert row["peak_source"] in ("none", "ground") and row["error"] == ""


def test_the_study_runs_on_a_directory_of_files_and_writes_its_tables(tmp_path):
    from types import SimpleNamespace

    manifest = SimpleNamespace(seeds={}, add_input=lambda *a, **k: None, notes=[])
    res = sf.run(tmp_path, config={"wp6_scaled_f2": {"data_dir": str(FIXTURE.parent), "uncertainty": False, "workers": 1,
                                                    "variants": ["as_scaled"], "tracker": False}}, manifest=manifest)
    names = {p.name for p in res.outputs}
    assert {"wp6_scaled_f2_selection.csv", "wp6_scaled_f2_passes.csv", "wp6_scaled_f2.json"} <= names
    assert "1976081T205850" in (tmp_path / "wp6_scaled_f2_selection.csv").read_text()
    assert res.summary


# -- Stage B helpers ----------------------------------------------------------------------------------------------------


def test_trace_agreement_counts_samples_within_a_cell_in_either_mode(rec):
    f_t, r_t = rec.o_trace_mhz_km
    freq = rec.freq_mhz * 1e6
    tr = np.full((freq.size, 2), np.nan)
    i = np.searchsorted(freq, f_t * 1e6)
    on_o, on_x = np.arange(f_t.size) % 4 == 0, np.arange(f_t.size) % 4 == 1
    tr[i[on_o], 0] = r_t[on_o] * 1e3 + 5.0e3            # 5 km off, in the O column
    tr[i[on_x], 1] = r_t[on_x] * 1e3 - 10.0e3           # 10 km off, in the X column
    a = sf.trace_agreement(freq, tr, rec)
    n = f_t.size
    assert a["n_topist_o"] == n and a["n_tracked_o"] == on_o.sum() and a["n_tracked_x"] == on_x.sum()
    assert a["o_within_cell"] == pytest.approx(on_o.sum() / n) and a["either_within_cell"] == pytest.approx((on_o.sum() + on_x.sum()) / n)
    assert a["o_diff_median_km"] == pytest.approx(5.0) and a["o_abs_diff_median_km"] == pytest.approx(5.0)


def test_a_tracked_trace_that_is_off_by_more_than_a_cell_is_not_counted(rec):
    f_t, r_t = rec.o_trace_mhz_km
    freq = rec.freq_mhz * 1e6
    tr = np.full((freq.size, 2), np.nan)
    tr[np.searchsorted(freq, f_t * 1e6), 0] = r_t * 1e3 + 40.0e3
    a = sf.trace_agreement(freq, tr, rec)
    assert a["o_within_cell"] == 0.0 and a["o_diff_median_km"] == pytest.approx(40.0)


def test_stage_b_takes_the_first_selected_pass_of_each_class_in_name_order(rec):
    mk = lambda lat, z: dataclasses.replace(rec, lat_deg=lat, zenith_deg=z)  # noqa: E731
    recs = {"b.asc": mk(10.0, 30.0), "a.asc": mk(10.0, 40.0), "c.asc": mk(45.0, 120.0), "d.asc": mk(80.0, 30.0)}
    got = sf.first_of_each_class([Path(n) for n in recs], recs)
    assert [p.name for p in got] == ["a.asc", "c.asc", "d.asc"]


def test_the_scan_line_lookup_takes_the_nearest_line_on_either_side(rec):
    """TOPIST's frequencies sit a hundredth of a per cent either side of the scan lines, so the line below a sample is as
    often the right one as the line above it (the first lookup only looked up, and counted about half as off the grid)."""
    f_t, r_t = rec.o_trace_mhz_km
    up = np.arange(f_t.size) % 2 == 0
    freq = f_t * 1e6 * np.where(up, 1.0 - 2.0e-4, 1.0 + 2.0e-4)     # the line is below (above) the sample
    order = np.argsort(freq)
    freq, f_s, r_s = freq[order], f_t[order], r_t[order]
    idx = sf.nearest_line(freq, f_s * 1e6)
    assert np.array_equal(idx, np.arange(f_s.size))
    assert list(sf.nearest_line(freq, [freq[0] * 0.98, freq[-1] * 1.02])) == [-1, -1]   # 2 % outside the sweep: no line
    tr = np.full((freq.size, 2), np.nan)
    tr[:, 0] = r_s * 1e3 + 3.0e3
    a = sf.trace_agreement(freq, tr, SimpleNamespace(o_trace_mhz_km=(f_s, r_s)))
    assert a["n_on_grid"] == f_s.size and a["o_within_cell"] == pytest.approx(1.0)


def test_the_lamina_law_key_defaults_to_the_retrievals_law_and_linear_f_changes_the_profile():
    assert sf.DEFAULTS["lamina_law"] is None             # the retrieval's default, Jackson's since 25 December 2026
    a = sf.run_pass(FIXTURE, variant="roundtrip", uncertainty=False)
    b = sf.run_pass(FIXTURE, variant="roundtrip", uncertainty=False, lamina_law="jackson")
    c = sf.run_pass(FIXTURE, variant="roundtrip", uncertainty=False, lamina_law="linear_f")
    assert a["error"] == "" and b["error"] == "" and c["error"] == ""
    assert a["dh_rms_km"] == b["dh_rms_km"]
    assert a["dh_rms_km"] != c["dh_rms_km"]
