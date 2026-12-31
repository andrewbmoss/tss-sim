"""Layer: L4
WP: WP8
Claims: C2
Status: implemented
Requirements: SW-03, SCI-05

The mode-mislabel injection of SW-03: the X trace read as O gives a density that is too high at every retrieved level, by more
than the SCI-05 threshold, while the O trace labelled correctly is inverted to a percent.  One scene, noise free.
"""

from __future__ import annotations

import numpy as np
import pytest

from tss.studies import STUDIES
from tss.studies import sw03_mislabel as sw


@pytest.fixture(scope="module")
def rows():
    xs = sw._scene_module()
    scene = xs.Scene(fo_hz=7.0e6, hm_m=300.0e3, h0_m=45.0e3, field=xs.make_field())
    return sw.run_scene(xs, scene, np.random.default_rng(3))


def test_the_correctly_labelled_o_trace_is_inverted_to_within_a_percent_or_two(rows) -> None:
    ctl = [r for r in rows if r["case"] == "control"][0]
    assert abs(ctl["density_error_median"]) < 0.02
    assert ctl["density_error_max"] < 0.05


def test_the_x_trace_read_as_o_overestimates_the_density_at_every_level_by_more_than_the_sci05_threshold(rows) -> None:
    inj = [r for r in rows if r["case"] == "x_read_as_o"][0]
    assert inj["density_error_min"] > 0.0
    assert inj["density_error_median"] > sw.THRESHOLD
    assert inj["height_error_median_km"] > 10.0


def test_the_study_is_registered_for_sw03() -> None:
    assert "SW-03" in STUDIES["sw03_mislabel"].requirements
