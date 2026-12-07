"""The study of the first-lamina term on the pinned coverage runs (WP6 first-lamina plan, step 2)."""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pytest

from tss.l4_retrieval.first_lamina import first_lamina_bias_m, load_first_lamina_table
from tss.studies import wp6_first_lamina_budget as s

REPO = Path(__file__).resolve().parents[2]


def _levels(f0: float, f1: float) -> dict[str, np.ndarray]:
    pf = np.array([f0, f1, 1.1 * f1, 1.3 * f1])
    return {"plasma_freq_hz": pf, "height_error_m": np.zeros(4)}


def test_the_term_is_laid_below_the_spacecraft_point_only():
    t = load_first_lamina_table()
    lv, ratio, term = s.with_term(_levels(1.0e6, 1.6e6), 1.0e6, t, shape="h500", level_rule="first_level")
    assert ratio == pytest.approx(1.6) and term == pytest.approx(first_lamina_bias_m(1.6, t)[0])
    assert lv["bias_first_lamina_m"][0] == 0.0 and np.all(lv["bias_first_lamina_m"][1:] == term)


def test_off_and_under_1p1_the_term_is_zero():
    t = load_first_lamina_table()
    assert np.all(s.with_term(_levels(1.0e6, 1.6e6), 1.0e6, t, shape=None, level_rule=None)[0]["bias_first_lamina_m"] == 0.0)
    assert np.all(s.with_term(_levels(1.0e6, 1.08e6), 1.0e6, t, shape="h500", level_rule="first_level")[0]["bias_first_lamina_m"] == 0.0)


@pytest.mark.slow
def test_off_reproduces_the_pinned_coverage():
    folder = REPO / "data" / "reference" / s.PINNED
    res = s.evaluate(s.load_runs(folder), load_first_lamina_table())
    pinned = json.loads((folder / "wp6_coverage.json").read_text(encoding="utf-8"))["table"]
    for cell in s.CELLS:
        for k in ("n", "within_1", "within_2", "mean_predicted_bias_m"):
            assert res["cases"]["off"][cell][k] == pinned[f"{s.VARIANT}|{cell}"][k]
