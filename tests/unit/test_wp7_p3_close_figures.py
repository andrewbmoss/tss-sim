"""Layer: tests
WP: WP7
Claims: C2
Status: implemented
Requirements: SCI-05, SCI-07, INS-10

The WP7 close-out figures (`wp7_p3_surfaces`, `wp7_p3_slices`, `wp7_p3_ins10`) and the closing map of the glance set draw numbers from the final
WP7 state: the pin `data/reference/wp7_p3_sweep_defaults2` with its 17 borderline crossed cells replaced by their 400-scene rows of
`data/reference/wp7_p3_refine_borderline`.  The numbers they plot are checked against that state: 41 of the 64 crossed cells close and 39
close with a Wilson lower bound of 0.95 on both shares (by antenna 5, 10, 20, 40 m: closing 9, 11, 11, 10, firm 9, 11, 10, 9; by altitude 500,
700, 900, 1400 km: closing 16, 15, 10, 0, firm 16, 14, 9, 0), the INS-10 shares and medians are those of the refined cells, the 900 km 5 m O1
minimum SCI-07 share is 0.779, and the 5 m slice shares are 0.337 and 0.535 at 0.1 and 0.25 W.  Each figure draws in both formats.
"""


from __future__ import annotations

import pytest

PIN = "data/reference/wp7_p3_sweep_defaults2"
REFINE = "data/reference/wp7_p3_refine_borderline"
NAMES = ("wp7_p3_surfaces", "wp7_p3_slices", "wp7_p3_ins10")


def _rows(name):
    from tss.config import repo_root
    from tss.figures import figures

    path = repo_root() / PIN / name
    if not path.exists() or not (repo_root() / REFINE / name).exists():
        pytest.skip("the pins wp7_p3_sweep_defaults2 and wp7_p3_refine_borderline are not both on this machine")
    return figures.read_table(path)


def _final():
    from tss.figures import figures

    _rows("trade_space_cells.csv")
    return figures.wp7_final_cells()


@pytest.mark.parametrize("name", NAMES)
def test_the_figure_is_registered_as_implemented_and_reads_the_defaults2_and_refine_pins(name):
    from tss.figures import figures

    record = figures.FIGURES[name]
    assert record.status == "implemented" and all(p.startswith((PIN, REFINE)) for p in record.inputs)
    assert any(p.startswith(PIN) for p in record.inputs) and any(p.startswith(REFINE) for p in record.inputs)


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


def test_the_final_state_counts_41_closing_and_39_firm_cells_of_64():
    from tss.figures import figures

    cells = figures.wp7_crossed_cells(_final(), [])
    assert len(cells) == 64
    got = {k: figures.wp7_surface_cell(r) for k, r in cells.items()}
    assert sum(g[1] for g in got.values()) == 41 and sum(g[2] for g in got.values()) == 39
    for ant, closing, firm in ((5, 9, 9), (10, 11, 11), (20, 11, 10), (40, 10, 9)):
        assert sum(g[1] for k, g in got.items() if k[1] == ant) == closing, ant
        assert sum(g[2] for k, g in got.items() if k[1] == ant) == firm, ant
    for alt, closing, firm in ((500, 16, 16), (700, 15, 14), (900, 10, 9), (1400, 0, 0)):
        assert sum(g[1] for k, g in got.items() if k[0] == alt) == closing, alt
        assert sum(g[2] for k, g in got.items() if k[0] == alt) == firm, alt
    assert min(g[0] for g in got.values()) >= 0.6


def test_the_defaults2_pin_alone_still_counts_42_closing_and_30_firm_cells():
    from tss.figures import figures

    got = [figures.wp7_surface_cell(r) for r in figures.wp7_crossed_cells(_rows("trade_space_cells.csv"), []).values()]
    assert sum(g[1] for g in got) == 42 and sum(g[2] for g in got) == 30


def test_the_refined_rows_replace_exactly_the_17_borderline_cells_and_nothing_else():
    from tss.config import repo_root
    from tss.figures import figures

    base = {r["cell"]: r for r in _rows("trade_space_cells.csv")}
    refined = {r["cell"]: r for r in figures.read_table(repo_root() / REFINE / "trade_space_cells.csv")}
    final = {r["cell"]: r for r in _final()}
    assert len(refined) == 17 and set(final) == set(base)
    for cell, row in final.items():
        assert row == (refined[cell] if cell in refined else base[cell])
    assert all(base[c]["slice"] == "False" and base[c]["scenes"] == "100" and final[c]["scenes"] == "400" for c in refined)


def test_the_final_records_hold_the_refined_rows_of_the_17_cells_and_the_defaults2_rows_of_the_rest():
    from tss.config import repo_root
    from tss.figures import figures

    _rows("trade_space_cells.csv")
    old = figures.read_table(repo_root() / PIN / "trade_space_records.csv")
    new = figures.read_table(repo_root() / REFINE / "trade_space_records.csv")
    final = figures.wp7_final_records()
    cells = {r["cell"] for r in new}
    assert len(cells) == 17 and len(final) == len(old)
    assert [r for r in final if r["cell"] not in cells] == [r for r in old if r["cell"] not in cells]
    assert sorted(map(str, (r for r in final if r["cell"] in cells))) == sorted(map(str, new))


def test_the_o3_pairs_are_remade_from_the_final_cells_and_reproduce_the_stored_pairs_on_defaults2():
    from tss.config import repo_root
    from tss.figures import figures

    stored = figures.read_table(repo_root() / PIN / "trade_space_o3.csv") if _rows("trade_space_cells.csv") else []
    rebuilt = figures.wp7_o3_pairs(_rows("trade_space_cells.csv"))
    assert rebuilt == [{k: r[k] for k in rebuilt[0]} for r in stored]
    final = figures.wp7_final_o3()
    assert len(final) == 32
    assert sum(r["closes"] == "True" for r in final) == 19 and sum(r["closes"] == "True" for r in rebuilt) == 20


def test_the_slices_hold_the_crossed_cell_and_the_5_m_power_values():
    from tss.figures import figures

    rows = _final()
    power = figures.wp7_slice_series(rows, 5, "power_w")
    assert [p[0] for p in power] == [0.1, 0.25, 0.5, 1.0]
    assert power[0][1] == pytest.approx(0.337, abs=5.0e-4) and power[1][1] == pytest.approx(0.535, abs=5.0e-4)
    assert power[3][1] == pytest.approx(0.779, abs=5.0e-4)
    assert all(lo < share < hi for _x, share, lo, hi in power)
    dwell = figures.wp7_slice_series(rows, 20, "dwell_ms")
    assert [d[0] for d in dwell] == [13.4, 26.8, 40.2]
    assert dwell[1][1] == power_20_crossed(rows)
    # the 20 m crossed point is the 400-scene row (SCI-07 0.924), the other 20 m points stay at 100 scenes
    assert power_20_crossed(rows) == pytest.approx(0.924, abs=5.0e-4)


def power_20_crossed(rows):
    from tss.figures import figures

    return figures.wp7_slice_series(rows, 20, "power_w")[-1][1]


#: INS-10 at O1, solar minimum, antennas 5, 10, 20, 40 m: the share at or above 10 dB and the median level in dB, per altitude.
INS10_SHARE = {500: (0.84, 0.96, 0.99, 0.97), 700: (0.35, 0.79, 0.87, 0.88), 900: (0.03, 0.35, 0.73, 0.76), 1400: (0.00, 0.00, 0.21, 0.27)}
INS10_MEDIAN = {700: (8.3, 15.1, 17.8, 16.2), 900: (2.8, 8.8, 12.8, 13.3)}


def test_the_ins10_shares_and_medians_are_those_of_the_final_state():
    from tss.figures import figures

    cells = figures.wp7_crossed_cells(_final(), [])
    records = figures.wp7_final_records()
    series = {ant: figures.wp7_ins10_series(cells, records, ant) for ant in (5, 10, 20, 40)}
    for pts in series.values():
        assert [p[0] for p in pts] == [500, 700, 900, 1400]
        assert all(0.0 <= p[2] <= 1.0 for p in pts)
    for k, alt in enumerate((500, 700, 900, 1400)):
        got = tuple(series[ant][k][2] for ant in (5, 10, 20, 40))
        assert got == pytest.approx(INS10_SHARE[alt], abs=0.006), alt
        if alt in INS10_MEDIAN:
            assert tuple(series[ant][k][1] for ant in (5, 10, 20, 40)) == pytest.approx(INS10_MEDIAN[alt], abs=0.06), alt


@pytest.mark.parametrize("name", NAMES)
def test_the_figure_draws_both_formats(name, tmp_path):
    from tss.config import repo_root
    from tss.figures import figures

    if not all((repo_root() / p).exists() for p in figures.FIGURES[name].inputs):
        pytest.skip("the pin of this figure is not on this machine")
    paths = figures.FIGURES[name].draw(tmp_path)
    assert {p.suffix for p in paths} == {".pdf", ".png"} and all(p.stat().st_size > 1000 for p in paths)
