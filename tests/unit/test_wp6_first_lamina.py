"""Layer: tests
WP: WP6
Claims: C2
Status: implemented
Requirements: SCI-07

The helpers of ``wp6_first_lamina`` (plan step 1: measure how far the first lamina's linear law is exposed).
"""

from __future__ import annotations

import math

import numpy as np
import pytest

from tss.studies import wp6_first_lamina as fl


def test_ratio_summary_shares_and_quartiles() -> None:
    r = np.array([1.0, 1.1, 1.3, 1.7, 2.1, 3.0, np.nan])
    s = fl.ratio_summary(r)
    assert s["n"] == 6                                   # the NaN is not a run with a ratio
    assert s["median"] == pytest.approx(1.5)
    assert s["share_ge"] == {"1.2": pytest.approx(4 / 6), "1.6": pytest.approx(3 / 6), "2.0": pytest.approx(2 / 6)}
    assert s["q1"] <= s["median"] <= s["q3"]


def test_ratio_summary_empty() -> None:
    s = fl.ratio_summary(np.array([np.nan]))
    assert s["n"] == 0 and math.isnan(s["median"])
    assert all(math.isnan(v) for v in s["share_ge"].values())


def test_band_labels_and_index() -> None:
    assert fl.band_labels() == ["under 1.2", "1.2 to 1.6", "1.6 to 2.0", "2.0 or more"]
    idx = fl.band_index(np.array([1.0, 1.2, 1.59, 1.6, 1.99, 2.0, 9.0, np.nan]))
    assert idx.tolist() == [0, 1, 1, 2, 2, 3, 3, -1]


def test_by_band_medians() -> None:
    ratio = np.array([1.0, 1.1, 1.3, 1.5, 1.7, 2.5])
    value = np.array([1.0, 3.0, 10.0, 20.0, 80.0, 500.0])
    rows = fl.by_band(ratio, value)
    assert [r["n"] for r in rows] == [2, 2, 1, 1]
    assert rows[0]["median"] == pytest.approx(2.0)
    assert rows[1]["median"] == pytest.approx(15.0)
    assert rows[3]["median"] == 500.0
    assert rows[1]["label"] == "1.2 to 1.6"


def test_by_band_skips_non_finite_values() -> None:
    rows = fl.by_band(np.array([1.0, 1.1, 2.5]), np.array([1.0, np.nan, 7.0]))
    assert rows[0]["n"] == 1 and rows[0]["median"] == 1.0
    assert rows[1]["n"] == 0 and math.isnan(rows[1]["median"])


def test_first_echo_ratio() -> None:
    f = np.array([1.0, 1.1, 1.2, 1.5, 2.0]) * 1e6
    assert fl.first_echo_ratio(f, 1.05e6) == pytest.approx(1.1 / 1.05)
    assert math.isnan(fl.first_echo_ratio(f, 3.0e6))     # no echo above the start
    assert fl.first_echo_ratio(f, 1.0e6) == pytest.approx(1.1)   # an echo at the start itself is not above it


def test_lowest_echoes_removed_keeps_from_the_target() -> None:
    f = np.linspace(1.0e6, 3.0e6, 21)
    kept = fl.lowest_echoes_removed(f, 1.0e6, 1.6)
    assert kept.min() >= 1.6e6 - 1.0 and kept.max() == f.max()
    assert fl.lowest_echoes_removed(f, 1.0e6, 1.0).size == f.size - 1   # the start itself is no echo
    assert fl.lowest_echoes_removed(f, 1.0e6, 10.0).size == 0


def test_f1_from_levels_skips_the_spacecraft_point() -> None:
    # levels as the campaign writes them: the top point is the spacecraft at the start frequency
    alt = np.array([300e3, 400e3, 480e3, 492e3, 500e3])
    pf = np.array([9.0e6, 7.5e6, 6.9e6, 6.8e6, 6.6e6])
    assert fl.f1_from_levels(pf, alt, f0_hz=6.6e6) == pytest.approx(6.8e6)
    assert math.isnan(fl.f1_from_levels(np.array([6.6e6]), np.array([5e5]), f0_hz=6.6e6))


def test_height_errors_of_levels() -> None:
    alt = np.array([300e3, 400e3, 480e3, 492e3, 500e3])
    err = np.array([-5.0, 20.0, 40.0, 90.0, 1800.0])
    pf = np.array([9.0e6, 7.5e6, 6.9e6, 6.8e6, 6.6e6])
    first, deep, med = fl.level_errors(alt, pf, err, f0_hz=6.6e6)
    assert first == 90.0                       # the level at f1, just under the spacecraft point
    assert deep == -5.0                        # the lowest retrieved level
    assert med == pytest.approx(30.0)          # the median over the levels below the spacecraft point


def test_exponential_state_has_the_stated_start() -> None:
    st = fl.exponential_state(sat_alt_m=5.0e5, f_sat_hz=1.0e6, scale_height_m=1.5e5, lat_deg=40.0, lon_deg=0.0)
    from tss.l1_propagation.base import plasma_frequency_at

    assert float(plasma_frequency_at(st, 5.0e5)) == pytest.approx(1.0e6, rel=1e-3)
    assert np.all(np.asarray(st.ne)[1:] <= np.asarray(st.ne)[:-1] * (1 + 1e-12))
    # the density scale height: ne falls by e over one scale height
    ne = np.asarray(st.ne)
    alt = np.asarray(st.alt_m)
    a, b = np.searchsorted(alt, 3.5e5), np.searchsorted(alt, 5.0e5)
    assert ne[a] / ne[b] == pytest.approx(math.exp(1.5e5 / 1.5e5), rel=2e-2)


def test_synthetic_case_near_one_has_a_short_first_lamina() -> None:
    """With the first echo at the grid point just above the start the first lamina is a step long, and its error is small."""
    rows = fl.synthetic_case("exp_800km", ratios=(1.0,), step_fraction=0.02)
    assert len(rows) == 1
    r = rows[0]
    assert 1.0 < r["ratio_actual"] < 1.05
    assert abs(r["err_first_m"]) < 100.0


def test_synthetic_case_error_grows_with_the_ratio() -> None:
    rows = fl.synthetic_case("exp_800km", ratios=(1.0, 2.0, 3.0), step_fraction=0.05)
    e = [abs(r["err_median_m"]) for r in rows]
    assert e[0] < e[1] < e[2]
    s = [np.sign(r["err_median_m"]) for r in rows[1:]]
    assert s[0] == s[1] != 0.0                      # one-signed, as the plan says


def _write_gz_csv(path, header, rows) -> None:
    import csv
    import gzip

    with gzip.open(path, "wt", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(header)
        w.writerows(rows)


def test_pinned_runs_reads_f1_from_the_levels(tmp_path) -> None:
    """A campaign folder with one run: the spacecraft point at f0 and levels below it."""
    import csv

    camp = tmp_path / "trk_both_campaign"
    camp.mkdir()
    cols = ["run_id", "case", "clutter", "set", "stratum", "fn_band", "fn_sat_true_hz", "f0_hz", "no_trace"]
    with (camp / "wp6_campaign_runs.csv").open("w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(cols)
        w.writerow(["chapman:smoke:1:on", "smoke", "on", "chapman", "", "", 2.0e6, 2.0e6, "False"])
    lv = [("chapman:smoke:1:on", k, a, 1.0, pf, 1.0, 1.0, 1.0, 1.0, t, e)
          for k, (a, pf, t, e) in enumerate([(5.0e5, 2.0e6, 5.0e5, 0.0), (4.9e5, 3.0e6, 4.9e5, 500.0), (4.0e5, 4.0e6, 4.0e5, 100.0)])]
    _write_gz_csv(camp / "wp6_campaign_levels.csv.gz",
                  ["run_id", "level", "alt_m", "ne", "plasma_freq_hz", "alt_sigma_m", "sigma_range_m", "sigma_f0_m", "ne_sigma",
                   "truth_alt_m", "height_error_m"], lv)
    rows = fl.pinned_runs(tmp_path)
    assert len(rows) == 1
    r = rows[0]
    assert r["f1_hz"] == pytest.approx(3.0e6) and r["ratio_true"] == pytest.approx(1.5)
    assert r["err_first_m"] == 500.0 and r["err_deep_m"] == 100.0 and r["phase2"] is False


def test_exposure_tables_groups_by_set_and_clutter() -> None:
    rows = [{"set": "isis1", "clutter": "on", "case": "x", "stratum": "low/day/high_sun", "phase2": True, "f0_true_hz": 1.0e6,
             "ratio_true": 1.0 + 0.4 * i, "ratio_used": 1.0, "err_first_m": 10.0 * i, "err_deep_m": 5.0 * i, "err_median_m": 1.0 * i}
            for i in range(4)]
    t = fl.exposure_tables(rows)
    g = t["isis1 / clutter on"]
    assert g["n_runs"] == 4 and g["ratio_true"]["share_ge"]["1.6"] == pytest.approx(0.5)
    assert "isis1 / f_N at spacecraft under 1.5 MHz" in t and "Phase 2 runs (wp6_peak, clutter on)" in t


def test_topist_comparison_reads_the_passes_and_clamps_under_the_curve(tmp_path) -> None:
    import csv

    folder = tmp_path / "wp6_scaled_f2"
    folder.mkdir()
    with (folder / "wp6_scaled_f2_passes.csv").open("w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["variant", "error", "first_over_fn", "dh_median_km"])
        for v in ("as_scaled", "roundtrip"):
            w.writerow([v, "", 1.01, 5.0])
            w.writerow([v, "", 1.8, 50.0])
    syn = [{"profile": "exp_1400km_wide", "grid": "topist", "status": "ok", "ratio_actual": a, "err_median_m": b}
           for a, b in ((1.03, 100.0), (2.0, 20_000.0), (3.0, 60_000.0))]
    t = fl.topist_comparison(tmp_path, syn)
    assert t["available"]
    rt = t["roundtrip"]
    assert rt["synthetic_at_the_pass_ratio_by_band"][0]["median"] == pytest.approx(0.1)     # clamped to the curve's baseline
    assert rt["measured_by_band"][2]["median"] == pytest.approx(50.0)
    assert fl.topist_comparison(tmp_path / "none", syn) == {"available": False}


def test_synthetic_rows_carry_the_grid_label_and_step() -> None:
    r = fl.synthetic_case("exp_800km", ratios=(1.0,), step_fraction=0.02, grid="fine")[0]
    assert r["grid"] == "fine" and r["step_fraction"] == 0.02
