"""Layer: tests
WP: WP6
Claims: C2
Status: implemented
Requirements: SCI-05

The ``wp6_budget`` figure reads the pinned budget table (Phase 6a) and draws the random sigma and the share of runs at
SCI-05 against antenna length for the 900 and 1400 km configurations.
"""

from __future__ import annotations

import pytest

PIN = "data/reference/wp6_startdefaults_budget/wp6_budget_table.csv"


def test_the_figure_is_registered_against_its_pin():
    from tss.figures import figures

    record = figures.FIGURES["wp6_budget"]
    assert record.status == "implemented"
    assert record.inputs == (PIN,)


def test_the_series_are_the_all_cases_clutter_on_rows():
    from tss.config import repo_root
    from tss.figures import figures

    if not (repo_root() / PIN).exists():
        pytest.skip("the wp6_budget pin is not on this machine")
    got = figures.budget_series(figures.read_table(repo_root() / PIN))
    assert set(got) == {900, 1400, "control"}
    assert [a for a, *_ in got[900]] == [5, 10, 20, 40] and [a for a, *_ in got[1400]] == [5, 10, 20, 40]
    # (antenna, random sigma_h in m, share of runs at SCI-05): the values of the pin (`wp6_startdefaults_budget`, 30 December 2026; the 900 km 5 m sigma_h was 3575 m in `wp6_p6d_budget`)
    assert got[900][0][2] == pytest.approx(2 / 3, abs=1e-3) and got[900][0][1] == pytest.approx(3531, abs=1)
    assert got[1400][1][2] == pytest.approx(0.33, abs=0.005)
    assert got["control"][2] == pytest.approx(1.0)


def test_the_figure_draws_both_formats(tmp_path):
    from tss.config import repo_root
    from tss.figures import figures

    if not (repo_root() / PIN).exists():
        pytest.skip("the wp6_budget pin is not on this machine")
    paths = figures.FIGURES["wp6_budget"].draw(tmp_path)
    assert {p.suffix for p in paths} == {".pdf", ".png"} and all(p.stat().st_size > 1000 for p in paths)
