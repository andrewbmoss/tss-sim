"""Layer: tests
WP: WP6
Claims: C2
Status: implemented
Requirements: SCI-18

The ``wp6_tilt_sweep`` figure reads the pinned tilt sweep and draws the total height sigma and its coverage against the tilt.
"""

from __future__ import annotations

import pytest

PIN = "data/reference/wp6_startdefaults_tilt_sweep/wp6_tilt_sweep.csv"


def test_the_figure_is_registered_against_its_pin():
    from tss.figures import figures

    record = figures.FIGURES["wp6_tilt_sweep"]
    assert record.status == "implemented" and record.inputs == (PIN,)


def test_the_series_are_sorted_by_tilt_for_one_clutter_setting():
    from tss.figures import figures

    rows = [
        {"configuration": "a", "clutter": "on", "tilt_deg": "5.0", "total_median_m": "20", "within_1sigma": "0.6"},
        {"configuration": "a", "clutter": "on", "tilt_deg": "0.0", "total_median_m": "10", "within_1sigma": "0.5"},
        {"configuration": "a", "clutter": "off", "tilt_deg": "0.0", "total_median_m": "99", "within_1sigma": "0.1"},
    ]
    assert figures.tilt_series(rows) == {"a": [(0.0, 10.0, 0.5), (5.0, 20.0, 0.6)]}


def test_the_figure_draws_both_formats(tmp_path):
    from tss.config import repo_root
    from tss.figures import figures

    if not (repo_root() / PIN).exists():
        pytest.skip("the wp6_tilt_sweep pin is not on this machine")
    paths = figures.FIGURES["wp6_tilt_sweep"].draw(tmp_path)
    assert {p.suffix for p in paths} == {".pdf", ".png"} and all(p.stat().st_size > 1000 for p in paths)
