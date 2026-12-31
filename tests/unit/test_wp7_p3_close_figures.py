"""Layer: tests
WP: WP7
Claims: C2
Status: implemented
Requirements: SCI-05, SCI-07, INS-10

The three WP7 close-out figures (`wp7_p3_surfaces`, `wp7_p3_slices`, `wp7_p3_ins10`) draw numbers from the pin
`data/reference/wp7_p3_sweep_defaults2`.  The numbers they plot are checked against that pin: 42 of the 64 crossed cells close, the
900 km 5 m O1 minimum SCI-07 share is 0.779, the INS-10 median of 900 km 10 m is 8.3 dB, and the 5 m slice shares are 0.337 and 0.535
at 0.1 and 0.25 W.  Each figure draws in both formats.
"""

from __future__ import annotations

import pytest

PIN = "data/reference/wp7_p3_sweep_defaults2"
NAMES = ("wp7_p3_surfaces", "wp7_p3_slices", "wp7_p3_ins10")


def _rows(name):
    from tss.config import repo_root
    from tss.figures import figures

    path = repo_root() / PIN / name
    if not path.exists():
        pytest.skip("the pin wp7_p3_sweep_defaults2 is not on this machine")
    return figures.read_table(path)


@pytest.mark.parametrize("name", NAMES)
def test_the_figure_is_registered_as_implemented_and_reads_the_defaults2_pin(name):
    from tss.figures import figures

    record = figures.FIGURES[name]
    assert record.status == "implemented" and all(p.startswith(PIN) for p in record.inputs)


def test_the_lower_bound_is_the_first_element_of_the_interval():
    from tss.figures import figures

    assert figures.wp7_ci_lower("[0.96, 1.0]") == 0.96


def test_a_cell_that_closes_on_the_point_share_only_gets_no_dot():
    from tss.figures import figures

    row = {"sci05_share_threshold": "0.99", "sci07_share_threshold": "0.97", "label": "closes at threshold where evaluated (11 of 21)",
           "sci05_ci_threshold": "[0.96, 1.0]", "sci07_ci_threshold": "[0.93, 0.99]"}
    assert figures.wp7_surface_cell(row) == (0.97, True, False)
    assert figures.wp7_surface_cell({**row, "sci07_ci_threshold": "[0.95, 0.99]"})[2] is True
    assert figures.wp7_surface_cell({**row, "label": "does not close"})[1:] == (False, False)


def test_the_surfaces_count_42_of_64_closing_cells_and_the_900_km_5_m_share():
    from tss.figures import figures

    cells = figures.wp7_crossed_cells(_rows("trade_space_cells.csv"), [])
    assert len(cells) == 64
    got = [figures.wp7_surface_cell(r) for r in cells.values()]
    assert sum(g[1] for g in got) == 42 and sum(g[2] for g in got) == 30
    share, closes, _ = figures.wp7_surface_cell(cells[(900, 5, "O1", "min")])
    assert share == pytest.approx(0.779, abs=5.0e-4) and not closes
    assert min(g[0] for g in got) >= 0.6


def test_the_slices_hold_the_crossed_cell_and_the_5_m_power_values():
    from tss.figures import figures

    rows = _rows("trade_space_cells.csv")
    power = figures.wp7_slice_series(rows, 5, "power_w")
    assert [p[0] for p in power] == [0.1, 0.25, 0.5, 1.0]
    assert power[0][1] == pytest.approx(0.337, abs=5.0e-4) and power[1][1] == pytest.approx(0.535, abs=5.0e-4)
    assert power[3][1] == pytest.approx(0.779, abs=5.0e-4)
    assert all(lo < share < hi for _x, share, lo, hi in power)
    dwell = figures.wp7_slice_series(rows, 20, "dwell_ms")
    assert [d[0] for d in dwell] == [13.4, 26.8, 40.2]
    assert dwell[1][1] == power_20_crossed(rows)


def power_20_crossed(rows):
    from tss.figures import figures

    return figures.wp7_slice_series(rows, 20, "power_w")[-1][1]


def test_the_ins10_median_of_900_km_10_m_is_8_3_db():
    from tss.figures import figures

    cells = figures.wp7_crossed_cells(_rows("trade_space_cells.csv"), [])
    series = figures.wp7_ins10_series(cells, _rows("trade_space_records.csv"), 10)
    assert [p[0] for p in series] == [500, 700, 900, 1400]
    assert series[2][1] == pytest.approx(8.3, abs=0.05)
    assert all(0.0 <= p[2] <= 1.0 for p in series)


@pytest.mark.parametrize("name", NAMES)
def test_the_figure_draws_both_formats(name, tmp_path):
    from tss.config import repo_root
    from tss.figures import figures

    if not all((repo_root() / p).exists() for p in figures.FIGURES[name].inputs):
        pytest.skip("the pin of this figure is not on this machine")
    paths = figures.FIGURES[name].draw(tmp_path)
    assert {p.suffix for p in paths} == {".pdf", ".png"} and all(p.stat().st_size > 1000 for p in paths)
