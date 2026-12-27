"""Layer: tests
WP: WP7
Claims: C2, C3
Status: implemented
Requirements: SCI-05, SCI-07, SCI-23

The three WP7 P3 figures read pinned results: they are registered against their pins, the helpers count the closing cells
and read the C3 summaries correctly, and each figure draws in both formats when the pins are on this machine.
"""

from __future__ import annotations

import pytest

NAMES = ("wp7_p3_closing", "wp7_p3_40m_startrule", "wp7_p3_c3_900km")


@pytest.mark.parametrize("name", NAMES)
def test_the_figure_is_registered_as_implemented_with_inputs(name):
    from tss.figures import figures

    record = figures.FIGURES[name]
    assert record.status == "implemented" and record.inputs


def _cell(alt, ant, label, **extra):
    row = {"slice": "False", "orbit_class": "O1", "solar": "min", "altitude_km": str(alt), "antenna_length_m": str(ant), "label": label}
    row.update(extra)
    return row


def test_the_rerun_replaces_its_own_cells_and_the_closing_cells_are_counted_by_altitude_and_antenna():
    from tss.figures import figures

    sweep = [_cell(500, 40, "does not close"), _cell(500, 5, "closes at threshold where evaluated (11 of 21)"),
             _cell(500, 5, "x", slice="True")]
    rerun = [_cell(500, 40, "closes at threshold where evaluated (11 of 21)")]
    cells = figures.wp7_crossed_cells(sweep, rerun)
    assert len(cells) == 2
    assert figures.wp7_closing_counts(cells) == {(500, 40): 1, (500, 5): 1}


def test_the_chapman_cells_are_not_crossed_cells():
    from tss.figures import figures

    assert figures.wp7_crossed_cells([_cell(500, 5, "x", orbit_class="chapman")], []) == {}


def test_the_route_two_and_walls_readers_pick_the_right_rows():
    from tss.figures import figures

    route = {"pairs": [{"case": "shift", "start": "tracker", "dt_s": 120.0, "sigma_w_robust_mps": 3.0},
                       {"case": "shift", "start": "tracker", "dt_s": 60.0, "sigma_w_robust_mps": 9.0},
                       {"case": "shift", "start": "truth", "dt_s": 60.0, "sigma_w_robust_mps": 7.0}]}
    assert figures.wp7_route_two_series(route, "tracker") == [(60.0, 9.0), (120.0, 3.0)]
    walls = {"pairs": [{"profile": "eq_evening_max", "config": "trace", "rule": "change", "kind": "rigid", "dt_min": 8.7, "std_mps": 189.0}]}
    assert figures.wp7_walls_drift(walls, "change", 8.7) == 189.0
    with pytest.raises(KeyError):
        figures.wp7_walls_drift(walls, "blind", 8.7)


@pytest.mark.parametrize("name", NAMES)
def test_the_figure_draws_both_formats(name, tmp_path):
    from tss.config import repo_root
    from tss.figures import figures

    if not all((repo_root() / p).exists() for p in figures.FIGURES[name].inputs):
        pytest.skip("a pin of this figure is not on this machine")
    paths = figures.FIGURES[name].draw(tmp_path)
    assert {p.suffix for p in paths} == {".pdf", ".png"} and all(p.stat().st_size > 1000 for p in paths)
