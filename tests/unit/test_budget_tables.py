"""WP6 Phase 6a: the budget tables for WP7 (``tss.l4_retrieval.budget_tables``, study ``wp6_budget``)."""

from __future__ import annotations

import csv
import types
from pathlib import Path

import numpy as np
import pytest

from tss.l4_retrieval import budget_tables as bt
from tss.l4_retrieval import error_budget as eb

REPO = Path(__file__).resolve().parents[2]
PIN = REPO / "data" / "reference" / "wp6_budget"


def _levels(n: int = 10, *, sigma: float = 100.0, lateral: float | None = 300.0, fn0_mhz: float = 1.0) -> dict[str, np.ndarray]:
    lv = {
        "alt_m": np.linspace(3e5, 5e5, n), "ne": np.full(n, 1e11), "ne_sigma": np.full(n, 2e9),
        "plasma_freq_hz": np.linspace(fn0_mhz, fn0_mhz + 9.0, n) * 1e6,
        "alt_sigma_m": np.full(n, sigma), "sigma_range_m": np.full(n, 0.6 * sigma), "sigma_f0_m": np.full(n, 0.8 * sigma),
        "height_error_m": np.full(n, -50.0),
    }
    for t in eb.BIAS_TERMS:
        lv[f"bias_{t}_m"] = np.zeros(n)
    lv["bias_lamina_law_m"] = np.full(n, 964.0)
    lv["bias_leading_edge_m"] = np.full(n, -30.0)
    lv["bias_lateral_gradient_m"] = np.full(n, lateral) if lateral is not None else np.full(n, np.nan)
    return lv


def _run(i: int, case: str, clutter: str, *, fn_hz: float = 2.0e6, sci05: float = 0.03, sci07: float = 5e3) -> dict:
    return {"run_id": f"chapman:{case}:{i}:{clutter}", "case": case, "clutter": clutter, "fn_sat_true_hz": fn_hz,
            "sci05": sci05, "sci07_m": sci07}


def test_the_bands_are_those_of_isis1_retrieval_with_the_lowest_split_at_the_band_edge():
    from tss.studies import isis1_retrieval as iso

    assert bt.FN_BANDS_MHZ[1:] == ((0.33, 1.5),) + tuple(iso.FN_BANDS[1:])
    assert bt.FN_BANDS_MHZ[0] == (0.0, 0.33) and iso.FN_BANDS[0] == (0.0, 1.5)
    assert bt.band_of(0.2) == "0-0.33 MHz"
    assert bt.band_of(0.5) == "0.33-1.5 MHz" and bt.band_of(2.0) == "1.5-2.5 MHz"
    assert bt.band_of(3.0) == "2.5-4 MHz" and bt.band_of(7.0) == ">= 4 MHz"
    assert bt.band_of(1.5) == "1.5-2.5 MHz"      # the lower edge belongs to the band above


def test_configuration_names_follow_the_config_files():
    assert bt.configuration_name(900, 5) == "wp7_a1_900km_5m"
    assert bt.configuration_name(1400.0, 40.0, "A1") == "wp7_a1_1400km_40m"
    for name in ("wp7_a1_900km_5m", "wp7_a1_1400km_40m"):
        assert (REPO / "config" / "configurations" / f"{name}.yaml").exists()


def test_the_thresholds_are_the_requirements():
    import yaml

    req = yaml.safe_load((REPO / "config" / "requirements" / "requirements.yaml").read_text(encoding="utf-8"))
    r = req["requirements"] if "requirements" in req else req
    assert r["SCI-05"]["threshold"] == bt.SCI05_THRESHOLD
    assert r["SCI-07"]["threshold"] == bt.SCI07_THRESHOLD_M


def test_a_cell_reports_medians_and_ninetieth_percentiles():
    lv = _levels(20, sigma=100.0)
    lv["alt_sigma_m"] = np.arange(1.0, 21.0) * 10.0
    row = bt.cell_row([_run(1, "a", "on")], [lv], [None])
    assert row["n_runs"] == 1 and row["n_points"] == 20
    assert row["sigma_h_random_m"] == pytest.approx(np.median(lv["alt_sigma_m"]))
    assert row["sigma_h_random_m_p90"] == pytest.approx(np.percentile(lv["alt_sigma_m"], 90))
    assert row["sigma_ne_rel"] == pytest.approx(0.02)
    assert row["share_sci05_threshold"] == 1.0


def test_every_term_has_a_state_and_the_switched_off_ones_say_so():
    row = bt.cell_row([_run(1, "a", "on")], [_levels()], [None])
    for t in eb.BIAS_TERMS:
        assert f"{t}_state" in row and f"{t}_median_m" in row
    assert row["lateral_gradient_state"] == "off_default"
    assert row["field_model_state"] == "on" and row["first_lamina_state"] == "on"
    assert row["first_lamina_median_m"] == 0.0           # zero is a value here, and the state says it was evaluated
    nan_row = bt.cell_row([_run(1, "a", "on")], [_levels(lateral=None)], [None])
    assert nan_row["lateral_gradient_state"] == "not_evaluated"
    assert np.isnan(nan_row["lateral_gradient_median_m"])


def test_the_total_sigma_adds_the_terms_in_quadrature_and_the_lateral_term_is_separable():
    lv = _levels(8, sigma=100.0, lateral=300.0)
    row = bt.cell_row([_run(1, "a", "on")], [lv], [None])
    quad_no_lat = 100.0**2 + 964.0**2 + 30.0**2
    assert row["sigma_h_total_no_lateral_m"] == pytest.approx(np.sqrt(quad_no_lat))
    assert row["sigma_h_total_m"] == pytest.approx(np.sqrt(quad_no_lat + 300.0**2))


def test_the_predicted_bias_is_the_sum_of_the_signed_terms_only():
    lv = _levels()
    row = bt.cell_row([_run(1, "a", "on")], [lv], [None])
    # leading edge -30 is signed; the lamina law (964), field model and lateral are magnitudes
    assert row["bias_predicted_m"] == pytest.approx(-30.0)
    assert row["bias_measured_mean_m"] == pytest.approx(-50.0)


def test_a_row_says_how_many_runs_close_sci05():
    runs = [_run(1, "a", "on", sci05=0.03), _run(2, "a", "on", sci05=218.0), _run(3, "a", "on", sci05=0.14), _run(4, "a", "on", sci05=0.16)]
    row = bt.cell_row(runs, [_levels() for _ in runs], [None] * 4)
    assert row["share_sci05_threshold"] == 0.5
    runs[0]["sci07_m"] = 3.6e5
    assert bt.cell_row(runs, [_levels() for _ in runs], [None] * 4)["share_sci07_threshold"] == 0.75


def test_cells_by_case_and_by_both_band_cuts():
    runs, lv = [], {}
    for i, (case, fn) in enumerate((("a", 1.0e6), ("b", 3.0e6))):
        for cl in ("on", "off"):
            r = _run(i, case, cl, fn_hz=fn)
            runs.append(r)
            lv[r["run_id"]] = _levels(10, fn0_mhz=fn / 1e6)
    rows = bt.build_rows("cfg", runs, lv)
    by = {(r["basis"], r["cell"], r["clutter"]): r for r in rows}
    assert by[("case", "a", "on")]["n_runs"] == 1 and by[("case", "all", "all")]["n_runs"] == 4
    assert by[("spacecraft_fn_band", "0.33-1.5 MHz", "on")]["n_runs"] == 1       # only run a
    assert by[("spacecraft_fn_band", "2.5-4 MHz", "on")]["n_runs"] == 1          # only run b
    assert ("spacecraft_fn_band", "1.5-2.5 MHz", "on") not in by                  # empty cells are not written
    # level band: the points of case a run from 1 to 10 MHz, b from 3 to 12 MHz
    lb = by[("level_fn_band", "0.33-1.5 MHz", "on")]
    assert lb["n_runs"] == 1 and 1 <= lb["n_points"] <= 2
    assert all(r["configuration"] == "cfg" for r in rows)
    total_points = sum(r["n_points"] for r in rows if r["basis"] == "level_fn_band" and r["clutter"] == "all")
    assert total_points == 40                                                      # the bands partition the points


def _write_table(folder: Path, rows: list[dict]) -> None:
    folder.mkdir(parents=True, exist_ok=True)
    cols: list[str] = []
    for r in rows:
        cols += [k for k in r if k not in cols]
    with (folder / "wp6_budget_table.csv").open("w", newline="", encoding="utf-8") as fh:
        wr = csv.DictWriter(fh, fieldnames=cols)
        wr.writeheader()
        wr.writerows(rows)


def _toy_folder(tmp_path: Path) -> Path:
    runs = [_run(1, "a", "on")]
    lv = {runs[0]["run_id"]: _levels()}
    rows = bt.build_rows("wp7_a1_900km_5m", runs, lv) + bt.build_rows("wp7_a1_900km_10m", runs, lv)
    _write_table(tmp_path, rows)
    return tmp_path


def test_budget_table_returns_one_configuration_by_name_or_by_mapping(tmp_path):
    folder = _toy_folder(tmp_path)
    by_name = eb.budget_table("wp7_a1_900km_5m", folder=folder)
    by_map = eb.budget_table({"altitude_km": 900, "antenna_length_m": 5.0}, folder=folder)
    assert set(by_name["configuration"]) == {"wp7_a1_900km_5m"}
    assert by_name.equals(by_map)
    assert set(by_name["basis"]) == {"case", "spacecraft_fn_band", "level_fn_band"}
    only_case = eb.budget_table("wp7_a1_900km_5m", folder=folder, basis="case")
    assert set(only_case["basis"]) == {"case"}


def test_the_two_tables_hold_their_own_columns(tmp_path):
    folder = _toy_folder(tmp_path)
    rnd = eb.budget_table("wp7_a1_900km_5m", folder=folder, table="random")
    bias = eb.budget_table("wp7_a1_900km_5m", folder=folder, table="bias")
    assert "sigma_h_random_m" in rnd.columns and "sigma_ne_rel" in rnd.columns
    assert not any(c.startswith(("bias_", "lateral_gradient")) for c in rnd.columns)
    for t in eb.BIAS_TERMS:
        assert f"{t}_median_m" in bias.columns and f"{t}_state" in bias.columns
    assert "sigma_h_random_m" not in bias.columns and "sigma_h_total_m" in bias.columns
    for df in (rnd, bias):
        assert {"configuration", "basis", "cell", "clutter", "n_runs", "share_sci05_threshold"} <= set(df.columns)
    with pytest.raises(ValueError):
        eb.budget_table("wp7_a1_900km_5m", folder=folder, table="both")


def test_a_configuration_that_was_not_tabulated_is_refused_not_interpolated(tmp_path):
    folder = _toy_folder(tmp_path)
    with pytest.raises(KeyError) as err:
        eb.budget_table({"altitude_km": 900, "antenna_length_m": 7.0}, folder=folder)
    assert "wp7_a1_900km_5m" in str(err.value)                    # it names what exists
    with pytest.raises(KeyError):
        eb.budget_table({"altitude_km": 900, "antenna_length_m": 5.0, "sweep": "A2"}, folder=folder)
    assert bt.covered_configurations(folder) == ["wp7_a1_900km_10m", "wp7_a1_900km_5m"]


def test_a_missing_folder_says_which_study_makes_it(tmp_path):
    with pytest.raises(FileNotFoundError, match="wp6_budget"):
        eb.budget_table("wp7_a1_900km_5m", folder=tmp_path / "nowhere")


def test_the_levels_hook_keeps_every_term_and_marks_a_missing_one_nan():
    from tss.studies import wp6_budget as study

    flags = {"bias_budget_levels_m": {"lamina_law": np.full(4, 964.0), "leading_edge": np.full(4, -30.0)}}
    res = types.SimpleNamespace(retrieved=types.SimpleNamespace(alt_m=np.zeros(4), flags=flags))
    out = study.extra_levels(res, {}, None)
    assert set(out) == {f"bias_{t}_m" for t in eb.BIAS_TERMS}
    assert np.all(out["bias_lamina_law_m"] == 964.0)
    assert np.all(np.isnan(out["bias_lateral_gradient_m"]))


def test_the_grid_is_the_wp7_one_and_every_configuration_has_a_file():
    from tss.studies import wp6_budget as study

    assert len(study.GRID) == 8
    assert study.GRID[0] == "wp7_a1_900km_5m" and study.GRID[-1] == "wp7_a1_1400km_40m"
    from tss.config import load_yaml, resolve_path

    for name in (*study.GRID, study.CONTROL):
        conf = load_yaml(resolve_path(name, subdir="configurations"))
        assert conf["orbit"]["altitude_m"] in (5.0e5, 9.0e5, 1.4e6)
        assert conf["antenna_length_m"] in (5.0, 10.0, 20.0, 40.0)
    assert study.UNCERTAINTY["lateral_offset"] and study.UNCERTAINTY["first_lamina"] and study.UNCERTAINTY["field_model"]


def test_the_study_is_registered_and_records_its_seeds():
    from tss.studies import STUDIES

    s = STUDIES["wp6_budget"]
    assert "WP7" in s.work_packages and "WP6" in s.work_packages


# -- the pinned folder (skipped until it exists) -----------------------------------------


@pytest.mark.skipif(not (PIN / "wp6_budget_table.csv").exists(), reason="data/reference/wp6_budget is not pinned yet")
class TestThePin:
    def test_all_nine_configurations_are_tabulated(self):
        got = bt.covered_configurations(PIN)
        assert len(got) == 9 and "leo_500km_single" in got
        assert {bt.configuration_name(h, a) for h in (900, 1400) for a in (5, 10, 20, 40)} <= set(got)

    def test_every_row_names_its_configuration_and_every_term_its_state(self):
        for name in bt.covered_configurations(PIN):
            df = eb.budget_table(name, folder=PIN, table="bias")
            assert (df["configuration"] == name).all()
            assert (df["lateral_gradient_state"] == "off_default").all()
            for t in eb.BIAS_TERMS:
                assert df[f"{t}_state"].isin(["on", "off_default", "not_evaluated"]).all()

    def test_the_control_has_the_sigma_of_the_pinned_coverage_run(self):
        import json

        info = json.loads((PIN / "wp6_budget.json").read_text(encoding="utf-8"))
        assert info["control"]["available"] and info["control"]["points_matched"] == info["control"]["points_run"]
        diff = info["control"]["largest_absolute_difference"]
        assert diff["alt_sigma_m"] < 0.01 and diff["height_error_m"] < 1.0       # metres; rounding of the pinned csv
        assert max(v for k, v in info["control"]["largest_relative_difference"].items() if k != "height_error_m") < 1e-4

    def test_a2_and_an_off_grid_antenna_are_refused(self):
        with pytest.raises(KeyError):
            eb.budget_table({"altitude_km": 900, "antenna_length_m": 5, "sweep": "A2"}, folder=PIN)
        with pytest.raises(KeyError):
            eb.budget_table({"altitude_km": 900, "antenna_length_m": 7}, folder=PIN)


P6C = REPO / "data" / "reference" / "wp6_p6c_budget"
P6D = REPO / "data" / "reference" / "wp6_p6d_budget"


def test_the_default_folder_is_the_newest_pin_that_exists():
    got = bt.default_folder()
    assert got.name == next(n for n in bt.PINNED_FOLDERS if (REPO / "data" / "reference" / n / "wp6_budget_table.csv").exists())
    assert bt.PINNED_FOLDERS[0] == "wp6_startdefaults_budget" and bt.PINNED_FOLDERS[-1] == "wp6_budget"


@pytest.mark.skipif(not (P6D / "wp6_budget_bias.csv").exists() or not (P6C / "wp6_budget_bias.csv").exists(),
                    reason="the wp6_p6c and wp6_p6d budget pins are not on this machine")
def test_p6d_is_p6c_with_the_lateral_term_at_ten_degrees():
    """The repin of 26 December 2026 changed the default tilt of the lateral bound from 1 to 10 degrees and nothing else in the bias table."""
    import math

    import pandas as pd

    from tss.l4_retrieval.lateral_offset import DEFAULT_TILT_DEG

    old, new = pd.read_csv(P6C / "wp6_budget_bias.csv"), pd.read_csv(P6D / "wp6_budget_bias.csv")
    assert len(old) == len(new) and DEFAULT_TILT_DEG == 10.0
    ratio = math.tan(math.radians(10.0)) / math.tan(math.radians(1.0))
    ok = old["lateral_gradient_median_m"] > 0
    assert (new.loc[ok, "lateral_gradient_median_m"] / old.loc[ok, "lateral_gradient_median_m"]).between(ratio - 1e-6, ratio + 1e-6).all()
    for col in ("lamina_law_median_m", "field_model_median_m", "starting_value_median_m", "bias_predicted_m", "sigma_h_total_no_lateral_m"):
        assert (new[col].fillna(0) - old[col].fillna(0)).abs().max() < 1e-6, col
