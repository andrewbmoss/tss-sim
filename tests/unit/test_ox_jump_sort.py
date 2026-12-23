"""Layer: tests
WP: WP6
Claims: C2
Status: implemented
Requirements: SCI-01

The jump-sorting study: the truth kinds against two hand-scaled traces, the shares of TOPIST's O samples, the summary, and a run
on two synthetic radar-set files.
"""

from __future__ import annotations

import csv
import math

import numpy as np
from tests.unit.test_isr_echo_census import _os2

from tss.l3_signal.ox_jumps import Jump
from tss.provenance import file_digest
from tss.studies import ox_jump_sort as sort


def _jump(fa, ra, fb, rb):
    return Jump(0, 1, fa * 1e6, fb * 1e6, ra * 1e3, rb * 1e3, "ox", False, {})


def test_truth_kind_names_where_a_jump_goes():
    f = np.linspace(2.0, 6.0, 20)
    f_o, r_o = f, np.full(20, 1200.0)
    f_x, r_x = f, np.full(20, 1300.0)
    assert sort.truth_kind(f_o, r_o, f_x, r_x, _jump(3.0, 1200.0, 3.1, 1300.0)) == "o_x"
    assert sort.truth_kind(f_o, r_o, f_x, r_x, _jump(3.0, 1300.0, 3.1, 1200.0)) == "o_x"
    assert sort.truth_kind(f_o, r_o, f_x, r_x, _jump(3.0, 1200.0, 3.1, 1215.0)) == "same"
    assert sort.truth_kind(f_o, r_o, f_x, r_x, _jump(3.0, 1200.0, 3.1, 2000.0)) == "one_end"
    assert sort.truth_kind(f_o, r_o, f_x, r_x, _jump(3.0, 900.0, 3.1, 2000.0)) == "neither"
    assert sort.truth_kind(f_o, r_o, f_x, r_x, _jump(8.0, 1200.0, 8.1, 1300.0)) == "neither"      # above both traces


def test_topist_shares_split_found_on_x_and_missed():
    freq = np.arange(2.0e6, 6.0e6 + 1, 0.1e6)
    f_t = np.array([2.5, 3.0, 3.5, 4.0])
    r_t = np.full(4, 1200.0)
    f_x, r_x = np.array([2.0, 6.0]), np.array([1300.0, 1300.0])
    tr = np.full((freq.size, 2), np.nan)
    for f, r in zip(f_t, (1200.0e3, 1300.0e3, np.nan, 2000.0e3), strict=True):
        tr[int(np.argmin(np.abs(freq - f * 1e6))), 0] = r
    s = sort.topist_shares(freq, tr, f_t, r_t, f_x, r_x)
    assert (s["found"], s["on_x"], s["missed"]) == (0.25, 0.25, 0.5)


def test_run_on_synthetic_files(tmp_path):
    from tss.provenance import Manifest

    data = tmp_path / "data"
    data.mkdir()
    cases = []
    for name, echo in (("1978134T000000_a_isis2_tops_avg.os2bin", True), ("1978134T000100_a_isis2_tops_avg.os2bin", False)):
        _os2(data / name, echo=echo)
        cases.append({"satellite": "isis2", "file": name, "station_dir": "a", "year": "1978", "sha256": file_digest(data / name),
                      "radar": "Millstone", "distance_km": "100", "time_utc": "1978-05-14T00:00:00", "experiment_url": "",
                      "radar_nmf2_m3": "6.0e11", "echo_end_mhz": "7.0" if echo else ""})
    table = tmp_path / "cases.csv"
    with table.open("w", newline="", encoding="utf-8") as fh:
        wr = csv.DictWriter(fh, fieldnames=list(cases[0]))
        wr.writeheader()
        wr.writerows(cases)
    out = tmp_path / "out"
    out.mkdir()
    config = {"ox_jump_sort": {"sets": ["radar"], "cases": str(table), "radar_data_dir": str(data), "workers": 1}}
    result = sort.run(out, config=config, manifest=Manifest(study="ox_jump_sort", config=config, notes="", tiers={}, seed=0))
    assert result.metrics["n_failed"] == 0 and result.metrics["n_no_frequencies"] == 0
    assert result.metrics["radar/n_passes"] == 2
    with (out / "passes.csv").open(newline="", encoding="utf-8") as fh:
        rows = list(csv.DictReader(fh))
    assert [r["case"] for r in rows] == [c["file"] for c in cases]
    assert math.isclose(float(rows[0]["echo_top_mhz"]), 7.0)
    assert math.isnan(float(rows[1]["echo_top_mhz"]))
    # with no hand-read echo end the second file has no jump inside an echo
    assert int(rows[1]["n_jumps_in_echo"]) == 0
